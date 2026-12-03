"""Calls the live API. Runs only with PANDEX_API_KEY set."""

import os

import pytest

from pandex import Pandex

pytestmark = pytest.mark.skipif(not os.environ.get("PANDEX_API_KEY"), reason="needs PANDEX_API_KEY")


def test_live():
    px = Pandex()
    hits = px.search("right to erasure personal data", jurisdiction="eu", limit=3)["hits"]
    assert any(h["id"].endswith("32016R0679") for h in hits)
    doc = px.document("Code civil", "1382", at="2015-01-01", cases=False)
    assert doc["elements"][0]["valid_to"] == "2016-10-01"
    assert px.citations("32016R0679", "art_17", limit=1)["total"] > 0
    assert px.outline("32016R0679", under="chp_iii", lang="en")["lines"]
    assert px.sources("lu")
