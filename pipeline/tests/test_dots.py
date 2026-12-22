import numpy as np
import pandas as pd

from slf import dots


def test_every_cell_with_people_stays_visible() -> None:
    out = dots.classes(np.array([0.001, 1.0, 1500.0, 9e9]), 1500.0)
    assert out[0] == 1
    assert out[-2] == 255 and out[-1] == 255
    assert out[0] < out[1] < out[2]


def test_pack_orders_by_class_and_keeps_the_gn_with_its_dot() -> None:
    frame = pd.DataFrame(
        {
            "geography_id": ["B", "A"],
            "h3": ["89611cba167ffff", "89611cba16fffff"],
            "value": [900.0, 2.0],
        }
    )
    data = dots.pack(frame, {"A": 0, "B": 1}, 1500.0)
    assert len(data) == 2 * 7
    x, y, gn = (np.frombuffer(data, "<u2", 2, offset) for offset in (0, 4, 8))
    value = np.frombuffer(data, "u1", 2, 12)
    assert list(gn) == [0, 1]
    assert value[0] < value[1]
    lon = dots.BOX[0] + x / 65535 * (dots.BOX[2] - dots.BOX[0])
    lat = dots.BOX[1] + y / 65535 * (dots.BOX[3] - dots.BOX[1])
    assert np.all((lon > 79.8) & (lon < 80.0)) and np.all((lat > 6.8) & (lat < 7.0))


def test_half_land_share_counts_the_most_crowded_cells() -> None:
    assert dots.half_land_share(np.array([50.0, 30.0, 10.0, 10.0]), 1.0, 10.0) == 10.0
