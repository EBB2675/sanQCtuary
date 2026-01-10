from pathlib import Path

import pytest

from app.parsers.cube import cube_stats, parse_cube


def test_parse_cube() -> None:
    path = Path(__file__).parent / "fixtures" / "small.cube"
    cube = parse_cube(path)
    assert cube.values.shape == (2, 2, 2)
    stats = cube_stats(cube.values)
    assert stats["max"] == pytest.approx(0.8, rel=1e-6)
