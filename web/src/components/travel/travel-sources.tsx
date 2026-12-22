import type { TravelMeta } from "@/lib/travel/types";

const ASSUMPTION_LABELS: [string, string, (v: unknown) => string][] = [
  ["car_kmh_by_road_class", "Car speed by road class", (v) =>
    typeof v === "string"
      ? v
      : Object.entries(v as Record<string, number>)
          .map(([k, s]) => `${k.replace(/_/g, " ")} ${s} km/h`)
          .join(" · ")],
  ["speed_limit_kmh_outside_inside_towns", "Speed limits (outside / inside towns)", (v) =>
    Object.entries(v as Record<string, [number, number]>)
      .map(([k, [o, i]]) => `${k.replace(/_/g, " ")} ${o}/${i}`)
      .join(" · ")],
  ["speed_limit_source", "Where the limits come from", String],
  ["built_up_areas", "Inside a town", String],
  ["car_maxspeed", "Speed limits", String],
  ["traffic", "Traffic", String],
  ["bus_roads", "Buses run on", String],
  ["bus_share_of_car_speed", "Bus speed", (v) => `${Math.round(Number(v) * 100)}% of car speed`],
  ["bus_wait_min", "Wait for a bus", (v) => `${v} min each time`],
  ["rail_kmh_average", "Train speed", (v) => `${v} km/h on average, stops included`],
  ["rail_wait_min", "Wait for a train", (v) => `${v} min each time, at stations only`],
  ["walk_kmh", "Walking", (v) => `${v} km/h, on any road or path`],
  ["ferry_kmh", "Ferries", (v) => `${v} km/h`],
  ["ferry_wait_min", "Wait for a ferry", (v) => `${v} min`],
  ["off_network_walk", "Getting to the first road", String],
  ["timetables", "Timetables", String],
  ["departure_min", "Before the first flight", (v) => `${v} min (check-in and security)`],
  ["flight_time", "Flight time", String],
  ["taxi_min", "Taxi allowance per observed flight", (v) => `${v} min`],
  ["flight_rule_kmh", "Unobserved routes: speed", (v) => `${v} km/h over the great-circle distance`],
  ["flight_rule_fixed_min", "Unobserved routes: per flight, added", (v) => `${v} min`],
  ["connection_min", "Each connection", (v) => `${v} min`],
  ["arrival_min", "After landing", (v) => `${v} min`],
  ["ground_kmh", "Road from the arrival airport", (v) => `${v} km/h`],
  ["ground_detour_factor", "Road detour", (v) => `straight line × ${v}`],
  ["ground_max_km", "Longest road leg", (v) => `${v} km`],
];

const day = (stamp: string) => `${stamp.slice(0, 4)}-${stamp.slice(4, 6)}-${stamp.slice(6, 8)}`;

/** Every input, with licence, snapshot date and hash, and every assumption the model makes. */
export default function TravelSources({ meta }: { meta: TravelMeta }) {
  return (
    <section className="travel-sources" aria-labelledby="travel-sources-title">
      <h2 id="travel-sources-title">Sources and method</h2>
      <p className="finest-badge">
        <strong>Modelled, not measured.</strong> These are estimates from open road, rail and flight networks with the
        stated speeds and waits. They are not timetables or measured journey times. Sri Lanka has no open bus or rail
        timetable data (D-052), so public transport times are rough estimates. Car speeds include typical traffic as
        fitted to published trip times, but not the time of day; there is no service frequency.
      </p>
      {meta.calibration?.holdout?.n ? (
        <p>
          <strong>
            Car times checked against {meta.calibration.holdout.n} published trip times the fit did not use; typical error{" "}
            {Math.round(meta.calibration.holdout.median_abs_error_min ?? 0)} min
          </strong>{" "}
          (median; 9 in 10 within {Math.round(meta.calibration.holdout.p90_abs_error_min ?? 0)} min). Another{" "}
          {meta.calibration.fit.n} trips were used to fit the speeds. The trip times are travel-guide figures, claimed by
          their sources and not measured by us: <code>{meta.calibration.trips_source.split(" ")[0]}</code>.
        </p>
      ) : null}
      <h3>Data sources</h3>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th scope="col">Source</th>
              <th scope="col">Used for</th>
              <th scope="col">Licence</th>
              <th scope="col">Downloaded</th>
              <th scope="col">File (sha256)</th>
            </tr>
          </thead>
          <tbody>
            {meta.sources.map((s) => (
              <tr key={s.id}>
                <td>
                  <a href={s.landing} rel="noopener">
                    {s.title}
                  </a>
                  <br />
                  <span className="muted">{s.attribution}</span>
                </td>
                <td>{s.used_for}</td>
                <td>{s.licence}</td>
                <td>{day(s.retrieved_at)}</td>
                <td>
                  <a href={s.url} rel="noopener">
                    {s.url.split("/").pop()}
                  </a>{" "}
                  <code title={s.sha256}>{s.sha256.slice(0, 12)}</code>
                </td>
              </tr>
            ))}
            <tr>
              <td>
                <a href="https://docs.protomaps.com/basemaps/downloads" rel="noopener">
                  Protomaps basemap tiles for Sri Lanka
                </a>
                <br />
                <span className="muted">Protomaps © OpenStreetMap</span>
              </td>
              <td>Street map under the Sri Lanka map (OpenStreetMap option, labels on); drawn without its own labels</td>
              <td>ODbL 1.0</td>
              <td>2026-12-10 planet build</td>
              <td>
                <code>lk-z0-12.pmtiles</code>, <code>lk-z13.pmtiles</code>
              </td>
            </tr>
            <tr>
              <td>Sri Lanka Facts geography spine (UN OCHA COD-AB boundaries)</td>
              <td>Which cells are land; district outlines</td>
              <td>See the data page</td>
              <td>with the spine build</td>
              <td>
                <a href="/data">Data and licences</a>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p className="muted">
        Derived files from OpenStreetMap and OpenFlights are shared under the Open Database Licence (ODbL 1.0). They are
        kept in their own folder (<code>/release/travel/</code>) with this attribution.
      </p>
      <h3>Assumptions</h3>
      <dl className="travel-assumptions">
        {ASSUMPTION_LABELS.filter(([key]) => key in meta.assumptions).map(([key, label, fmt]) => (
          <div key={key}>
            <dt>{label}</dt>
            <dd>{fmt(meta.assumptions[key])}</dd>
          </div>
        ))}
      </dl>
      <h3>How fine this is</h3>
      <ul>
        <li>Sri Lanka: {meta.information_floor.lk}.</li>
        <li>World: {meta.information_floor.world}.</li>
        <li>
          Routing network: {meta.graph.nodes.toLocaleString("en")} junctions on main roads, railways and ferries. Minor
          roads count for the stretch from each 1 km cell to the main network.
        </li>
        <li>
          The place you click is never sent anywhere. The routes are worked out in this browser from the downloaded
          network.
        </li>
      </ul>
      <p>
        Full method: <a href="/methods#travel-time">Methods: travel time</a>.
      </p>
    </section>
  );
}
