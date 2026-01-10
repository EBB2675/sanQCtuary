from app.services.sanity_checks.checks import run_sanity_checks


def test_sanity_checks_empty() -> None:
    result = run_sanity_checks([], {}, [], [])
    assert result["cas"]["n_orbitals"] == 0
    assert result["info"]
