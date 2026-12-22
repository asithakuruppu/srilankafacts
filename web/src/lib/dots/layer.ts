import type { CustomLayerInterface, CustomRenderMethodInput, Map as MapLibreMap } from "maplibre-gl";

import { densityLut, DENSITY_RAMP, type Rgb } from "@/lib/dots/colors";
import { loadDotPart, ORIGIN, splitByDistrict, type DotIndex, type DotPart } from "@/lib/dots/data";

export type DotLook = {
  theme: "light" | "dark";
  /** Raise each dot to a peak by how many people it holds. */
  spikes: boolean;
  /** Colour per GN index from the area map; null colours dots by how crowded they are. */
  byGn: (Rgb | null)[] | null;
  /** What to do with a GN the area map has no colour for. */
  missing: "grey" | "hide";
  /** Gold for the dots that pass, violet for the rest: a people class or one GN index. */
  spotlight?: { minClass: number } | { gn: number } | null;
};

/** Zoom from which the finer (district) files are drawn. */
const DETAIL_FROM = 10;
/** Approximate cell widths in degrees of the two resolutions. */
const CELL_DEGREES = { overview: 0.0034, detail: 0.00129 };

const VERTEX = `#version 300 es
in vec2 a_position; in float a_value; in vec3 a_from; in vec3 a_to; in float a_end; in float a_show;
uniform mat4 u_matrix; uniform float u_size, u_mix, u_intro, u_height, u_vary;
out vec3 v_color; out float v_alpha;
void main() {
  float seed = fract(sin(dot(a_position, vec2(12.9898, 78.233)) * 43758.5453));
  float t = clamp(u_intro * 1.6 - seed * 0.6, 0.0, 1.0);
  t = 1.0 - pow(1.0 - t, 3.0);
  vec2 drift = (1.0 - t) * 0.004 * vec2(sin(seed * 40.0), cos(seed * 71.0));
  float height = u_height * pow(a_value, 3.2) * a_end * t;
  gl_Position = u_matrix * vec4(a_position + drift, height, 1.0);
  // Zoomed in, a more crowded cell gets a larger dot, whatever its colour shows.
  gl_PointSize = u_size * mix(1.0, 0.25 + 0.85 * a_value, u_vary);
  v_color = mix(a_from, a_to, u_mix);
  v_alpha = t * a_show;
}`;

const FRAGMENT = `#version 300 es
precision mediump float;
in vec3 v_color; in float v_alpha; uniform float u_alpha, u_round; out vec4 color;
void main() {
  // Once dots are big enough to see, draw them round so they read as dots, not as a fill.
  if (u_round > 0.5 && distance(gl_PointCoord, vec2(0.5)) > 0.5) discard;
  float a = u_alpha * v_alpha; color = vec4(v_color * a, a);
}`;

type Gpu = {
  vao: WebGLVertexArrayObject;
  lines: WebGLVertexArrayObject;
  from: WebGLBuffer;
  to: WebGLBuffer;
  show: WebGLBuffer;
  colors: Uint8Array;
  buffers: WebGLBuffer[];
};

type Part = { data: DotPart; gpu: Gpu | null; dirty: boolean };

export type DotLayer = CustomLayerInterface & {
  setLook: (look: DotLook) => void;
};

export function createDotLayer(index: DotIndex, initial: DotLook): DotLayer {
  let look = initial;
  let map: MapLibreMap | null = null;
  let context: WebGL2RenderingContext | null = null;
  let program: WebGLProgram | null = null;
  let ends: WebGLBuffer | null = null;
  const overview = new Map<string, Part>();
  const detail = new Map<string, Part | "loading">();
  const bounds = new Map<string, [number, number, number, number]>();
  let mixStart = 0;
  let introStart = 0;
  const reduced = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function paint(part: DotPart): { colors: Uint8Array; show: Uint8Array } {
    const colors = new Uint8Array(part.n * 3);
    const show = new Uint8Array(part.n).fill(255);
    const lut = densityLut(DENSITY_RAMP[look.theme]);
    const spot = look.spotlight;
    for (let i = 0; i < part.n; i += 1) {
      if (spot) {
        const lit = "gn" in spot ? part.gn[i] === spot.gn : part.value[i] >= spot.minClass;
        colors.set(lit ? [255, 214, 110] : [70, 58, 140], i * 3);
        continue;
      }
      if (!look.byGn) {
        const at = part.value[i] * 3;
        colors[i * 3] = lut[at];
        colors[i * 3 + 1] = lut[at + 1];
        colors[i * 3 + 2] = lut[at + 2];
        continue;
      }
      const chosen = look.byGn[part.gn[i]];
      if (!chosen && look.missing === "hide") {
        show[i] = 0;
      }
      const [r, g, b] = chosen ?? [110, 112, 125];
      colors[i * 3] = r;
      colors[i * 3 + 1] = g;
      colors[i * 3 + 2] = b;
    }
    return { colors, show };
  }

  function upload(gl: WebGL2RenderingContext, part: Part): Gpu {
    const { data } = part;
    const { colors, show } = paint(data);
    const make = (source: ArrayBufferView) => {
      const buffer = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
      gl.bufferData(gl.ARRAY_BUFFER, source, gl.STATIC_DRAW);
      return buffer;
    };
    const position = make(data.position);
    const value = make(data.value);
    const from = make(colors);
    const to = make(colors);
    const visible = make(show);
    const bind = (name: string, buffer: WebGLBuffer, size: number, type: number, divisor: number) => {
      const location = gl.getAttribLocation(program!, name);
      gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
      gl.enableVertexAttribArray(location);
      gl.vertexAttribPointer(location, size, type, type !== gl.FLOAT && name !== "a_end", 0, 0);
      gl.vertexAttribDivisor(location, divisor);
    };
    const array = (divisor: number) => {
      const vao = gl.createVertexArray();
      gl.bindVertexArray(vao);
      bind("a_position", position, 2, gl.FLOAT, divisor);
      bind("a_value", value, 1, gl.UNSIGNED_BYTE, divisor);
      bind("a_from", from, 3, gl.UNSIGNED_BYTE, divisor);
      bind("a_to", to, 3, gl.UNSIGNED_BYTE, divisor);
      bind("a_show", visible, 1, gl.UNSIGNED_BYTE, divisor);
      if (divisor) {
        bind("a_end", ends!, 1, gl.FLOAT, 0);
      } else {
        gl.vertexAttrib1f(gl.getAttribLocation(program!, "a_end"), 1);
      }
      gl.bindVertexArray(null);
      return vao;
    };
    part.dirty = false;
    return {
      vao: array(0),
      lines: array(1),
      from,
      to,
      show: visible,
      colors,
      buffers: [position, value, from, to, visible],
    };
  }

  function recolor(gl: WebGL2RenderingContext, part: Part) {
    const gpu = part.gpu!;
    const { colors, show } = paint(part.data);
    const write = (buffer: WebGLBuffer, source: Uint8Array) => {
      gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, source);
    };
    write(gpu.from, gpu.colors);
    write(gpu.to, colors);
    write(gpu.show, show);
    gpu.colors = colors;
    part.dirty = false;
  }

  async function loadOverview() {
    const whole = await loadDotPart("overview.bin", index.box);
    for (const [district, data] of splitByDistrict(whole, index.gn.id)) {
      overview.set(district, { data, gpu: null, dirty: false });
      let [w, s, e, n] = [Infinity, Infinity, -Infinity, -Infinity];
      for (let i = 0; i < data.n; i += 1) {
        const x = data.position[2 * i] + ORIGIN[0];
        const y = data.position[2 * i + 1] + ORIGIN[1];
        w = Math.min(w, x);
        e = Math.max(e, x);
        s = Math.min(s, y);
        n = Math.max(n, y);
      }
      bounds.set(district, [w, s, e, n]);
    }
    introStart = performance.now();
    map?.triggerRepaint();
  }

  /** Districts whose box meets the view; the box of a tilted view is generous, which is fine. */
  function inView(): Set<string> {
    const view = map!.getBounds();
    const west = (view.getWest() + 180) / 360;
    const east = (view.getEast() + 180) / 360;
    const y = (lat: number) => (1 - Math.asinh(Math.tan((lat * Math.PI) / 180)) / Math.PI) / 2;
    const top = y(view.getNorth());
    const bottom = y(view.getSouth());
    return new Set(
      [...bounds]
        .filter(([, [w, n, e, s]]) => w <= east && e >= west && n <= bottom && s >= top)
        .map(([district]) => district),
    );
  }

  function fetchDetail(district: string) {
    if (detail.has(district) || !index.districts[district]) {
      return;
    }
    detail.set(district, "loading");
    loadDotPart(`d/${district}.bin`, index.box)
      .then((data) => {
        detail.set(district, { data, gpu: null, dirty: false });
        map?.triggerRepaint();
      })
      .catch(() => detail.delete(district));
  }

  return {
    id: "population-dots",
    type: "custom",
    renderingMode: "2d",

    onAdd(added, gl) {
      map = added;
      context = gl as WebGL2RenderingContext;
      const g = context;
      const shader = (type: number, source: string) => {
        const made = g.createShader(type)!;
        g.shaderSource(made, source);
        g.compileShader(made);
        if (!g.getShaderParameter(made, g.COMPILE_STATUS)) {
          throw new Error(g.getShaderInfoLog(made) ?? "shader failed");
        }
        return made;
      };
      program = g.createProgram();
      g.attachShader(program, shader(g.VERTEX_SHADER, VERTEX));
      g.attachShader(program, shader(g.FRAGMENT_SHADER, FRAGMENT));
      g.linkProgram(program);
      ends = g.createBuffer();
      g.bindBuffer(g.ARRAY_BUFFER, ends);
      g.bufferData(g.ARRAY_BUFFER, new Float32Array([0, 1]), g.STATIC_DRAW);
      void loadOverview().catch((error) => console.error(error));
    },

    onRemove() {
      const g = context;
      if (g) {
        for (const part of [...overview.values(), ...detail.values()]) {
          if (part !== "loading" && part.gpu) {
            part.gpu.buffers.forEach((buffer) => g.deleteBuffer(buffer));
            g.deleteVertexArray(part.gpu.vao);
            g.deleteVertexArray(part.gpu.lines);
          }
        }
        g.deleteProgram(program);
        g.deleteBuffer(ends);
      }
      overview.clear();
      detail.clear();
      map = null;
      context = null;
    },

    setLook(next) {
      look = next;
      for (const part of [...overview.values(), ...detail.values()]) {
        if (part !== "loading" && part.gpu) {
          part.dirty = true;
        }
      }
      mixStart = performance.now();
      map?.triggerRepaint();
    },

    render(gl, args: CustomRenderMethodInput) {
      if (!map || !program || overview.size === 0) {
        return;
      }
      const g = gl as WebGL2RenderingContext;
      const zoom = map.getZoom();
      const ratio = window.devicePixelRatio || 1;
      const visible = zoom >= DETAIL_FROM ? inView() : null;
      visible?.forEach(fetchDetail);

      // mainMatrix takes Web Mercator 0..1; shift it to the origin in double precision.
      const main = args.defaultProjectionData.mainMatrix as ArrayLike<number>;
      const matrix = Array.from(main);
      for (let row = 0; row < 4; row += 1) {
        matrix[12 + row] = main[row] * ORIGIN[0] + main[4 + row] * ORIGIN[1] + main[12 + row];
      }

      const now = performance.now();
      const mix = reduced() ? 1 : Math.min(1, (now - mixStart) / 900);
      const intro = reduced() ? 1 : Math.min(1, (now - introStart) / 2000);
      const pixelsPerDegree = (512 * 2 ** zoom) / 360;
      const glowing = look.theme === "dark" && !look.byGn && !look.spikes && !look.spotlight;

      g.useProgram(program);
      g.enable(g.BLEND);
      g.blendFunc(g.ONE, glowing ? g.ONE : g.ONE_MINUS_SRC_ALPHA);
      g.disable(g.DEPTH_TEST);
      const uniform = (name: string) => g.getUniformLocation(program!, name);
      g.uniformMatrix4fv(uniform("u_matrix"), false, new Float32Array(matrix));
      g.uniform1f(uniform("u_mix"), mix);
      g.uniform1f(uniform("u_intro"), intro);
      // Peak height in Mercator units, kept in proportion to the screen as the map zooms.
      g.uniform1f(uniform("u_height"), look.spikes ? 130 / (512 * 2 ** zoom) : 0);

      for (const [district, coarse] of overview) {
        const fine = visible?.has(district) ? detail.get(district) : undefined;
        const useFine = fine !== undefined && fine !== "loading";
        const part = useFine ? fine : coarse;
        if (!part.gpu) {
          part.gpu = upload(g, part);
        } else if (part.dirty) {
          recolor(g, part);
        }
        const cell = CELL_DEGREES[useFine ? "detail" : "overview"] * pixelsPerDegree;
        const fade = Math.min(1, Math.max(0, (cell - 0.6) / 3));
        const soft = glowing ? (0.3 + 0.55 * fade) * Math.min(1, Math.max(0.45, zoom / 7.4)) : 0.6 + 0.35 * fade;
        // Small dots touch so the island reads as one; large ones keep a gap between them.
        const size = cell > 2 ? Math.max(1.9, cell * 0.66) : Math.max(1.3, cell * 1.15);
        g.uniform1f(uniform("u_size"), size * ratio);
        g.uniform1f(uniform("u_vary"), cell > 2 ? 1 : 0);
        g.uniform1f(uniform("u_round"), cell > 2 && !look.spikes ? 1 : 0);
        g.uniform1f(uniform("u_alpha"), look.spikes ? 0.22 : soft);
        if (look.spikes) {
          g.bindVertexArray(part.gpu.lines);
          g.drawArraysInstanced(g.LINES, 0, 2, part.data.n);
        } else {
          g.bindVertexArray(part.gpu.vao);
          g.drawArrays(g.POINTS, 0, part.data.n);
        }
      }
      g.bindVertexArray(null);
      if (mix < 1 || intro < 1) {
        map.triggerRepaint();
      }
    },
  };
}
