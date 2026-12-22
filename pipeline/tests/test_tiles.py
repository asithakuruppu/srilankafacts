import json
import struct
import zlib

import numpy as np
from pmtiles.reader import MemorySource, Reader

from slf import tiles
from slf.atlas import build_tiles


def decode(png: bytes) -> np.ndarray:
    width, height = struct.unpack(">II", png[16:24])
    start = png.index(b"IDAT")
    length = struct.unpack(">I", png[start - 4 : start])[0]
    raw = zlib.decompress(png[start + 4 : start + 4 + length])
    return np.frombuffer(raw, np.uint8).reshape(height, width + 1)[:, 1:]


def test_png_keeps_class_values():
    array = np.arange(256, dtype=np.uint8).reshape(16, 16)
    assert (decode(tiles.encode_png(array)) == array).all()


def test_majority_ignores_no_data_unless_all_empty():
    array = np.array([[10, 10, 0, 0], [20, 0, 0, 0], [0, 80, 30, 40], [0, 0, 40, 30]], np.uint8)
    out = tiles.majority_downsample(array)
    assert out[0, 0] == 10 and out[0, 1] == 0 and out[1, 0] == 80
    assert out[1, 1] in (30, 40)  # a tie takes one of the tied classes


def test_split_tiles_leaves_out_empty_ones():
    array = np.zeros((512, 512), np.uint8)
    array[300, 10] = 10
    out = tiles.split_tiles(array, 12, 4, 6)
    assert list(out) == [(12, 4, 7)]


def test_region_splits_to_stay_under_the_limit(tmp_path):
    rng = np.random.default_rng(1)
    made = {
        (12, x, y): tiles.encode_png(rng.integers(1, 255, (256, 256), dtype=np.uint8))
        for x in (0, 7)
        for y in (0, 7)
    }
    out = tiles.write_region(tmp_path, made, 9, 0, 0, {}, limit=100_000)
    assert [(r["z"], r["x"], r["y"]) for r in out] == [
        (10, 0, 0),
        (10, 0, 1),
        (10, 1, 0),
        (10, 1, 1),
    ]
    assert all(r["bytes"] <= 100_000 for r in out)
    reader = Reader(MemorySource((tmp_path / out[0]["file"]).read_bytes()))
    assert reader.get(12, 0, 0) == made[(12, 0, 0)]


def test_public_bundle_leaves_out_tiles_without_rights(tmp_path):
    folder = tmp_path / "tiles" / "unknown-set"
    folder.mkdir(parents=True)
    (folder / "overview.pmtiles").write_bytes(b"x")
    (folder / "tileset.json").write_text(
        json.dumps({"id": "unknown-set", "dataset_id": "none", "indicators": {"a": ["tree"]}})
    )
    private = build_tiles(tmp_path / "tiles", None, tmp_path / "private")
    public = build_tiles(tmp_path / "tiles", None, tmp_path / "public", public=True)
    assert private["tilesets"] == ["unknown-set"]
    assert public["tilesets"] == [] and "unknown-set" in public["left_out"]
    assert not (tmp_path / "public" / "tiles").exists()


def test_every_tileset_indicator_is_a_real_indicator():
    from slf.spatial.layers import SPECS

    for spec in tiles.TILESETS.values():
        unknown = [i for i in spec.indicators if i not in SPECS]
        assert not unknown, f"{spec.id}: {unknown}"


def test_value_codes_round_trip_and_keep_no_data():
    values = np.array([[0.0, 50.0, 100.0, 200.0, np.nan]], np.float32)
    codes = tiles.encode_values(values, 0, 100)
    assert codes.tolist() == [[1, 128, 255, 255, 0]]
    assert abs(tiles.decode_values(codes, 0, 100)[0, 1] - 50) < 0.2


def test_mean_downsample_skips_no_data():
    array = np.array([[10, 20, 0, 0], [0, 30, 0, 0]], np.uint8)
    assert tiles.mean_downsample(array).tolist() == [[20, 0]]
