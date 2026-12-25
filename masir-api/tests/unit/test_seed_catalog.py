"""The starter catalogue names real skills and says honestly what it knows."""

import importlib
import sys
from pathlib import Path
from urllib.parse import urlsplit

SCRIPTS = Path(__file__).parents[2] / "scripts"


def test_every_row_can_be_seeded(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.syspath_prepend(str(SCRIPTS))
    seed = importlib.import_module("seed_catalog")
    known = (SCRIPTS / "seed_roles.py").read_text()
    rows = list(seed.rows())
    addresses = [fields["url"] for _, _, fields, _ in rows]
    assert len(set(addresses)) == len(addresses)
    persian = [row for row in rows if row[2]["language"] == "fa"]
    assert len(persian) > 60
    for _, website, fields, taught in rows:
        assert urlsplit(fields["url"]).scheme == urlsplit(website).scheme == "https"
        assert taught
        assert all(f'"{skill}"' in known for skill in taught), taught
    assert all(fields["last_checked"] for _, _, fields, _ in persian)
    sys.modules.pop("seed_catalog", None)
