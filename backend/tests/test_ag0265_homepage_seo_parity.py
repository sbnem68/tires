"""AG-0265 regression test: root SEO metadata stays aligned with the dual-audience homepage hero."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import seo  # noqa: E402


def test_root_seo_metadata_matches_homepage_all_in_promise(monkeypatch):
    monkeypatch.setattr(seo, "_base_url", lambda: "https://tires4today.ca")
    meta = seo.metadata_for_path(None, "/")
    assert meta["title"] == "Local tires, installed — one all-in price | Tires4Today"
    desc = meta["description"]
    for phrase in ("tires", "mounting", "balancing", "disposal", "taxes", "real stock"):
        assert phrase in desc
    assert "in Ontario" not in desc
