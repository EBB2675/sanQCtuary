from pathlib import Path

from app.parsers.xyz import parse_xyz


def test_parse_xyz() -> None:
    content = Path(__file__).parent / "fixtures" / "water.xyz"
    result = parse_xyz(content.read_text())
    assert len(result.atoms) == 3
    assert result.atoms[0]["element"] == "O"
