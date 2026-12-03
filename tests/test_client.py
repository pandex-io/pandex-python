import json

import httpx
import pytest

from pandex import AsyncPandex, Pandex, PandexError


def transport(seen):
    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.path == "/v1/document" and json.loads(request.content)["id"] == "missing":
            return httpx.Response(400, json={"error": "No document found"})
        if request.url.params.get("format") == "text":
            return httpx.Response(200, text="text answer")
        if request.url.path == "/v1/sources":
            return httpx.Response(200, json=[{"id": "lu.ca"}])
        return httpx.Response(200, json={"hits": []})

    return httpx.MockTransport(handle)


def test_body_key_and_text():
    seen = []
    px = Pandex("px_test", http_client=httpx.Client(transport=transport(seen)))
    px.search("erasure", jurisdiction="eu", limit=3)
    assert json.loads(seen[-1].content) == {"query": "erasure", "jurisdiction": "eu", "limit": 3}
    assert seen[-1].headers["authorization"] == "Bearer px_test"
    px.document("BGB", "823", at="2015-01-01", from_="art_824")
    assert json.loads(seen[-1].content) == {"id": "BGB", "element": "823", "at": "2015-01-01", "from": "art_824"}
    assert px.outline("BGB", text=True) == "text answer"
    assert px.sources("lu") == [{"id": "lu.ca"}]
    assert seen[-1].method == "GET" and seen[-1].url.params["jurisdiction"] == "lu"


def test_key_from_env(monkeypatch):
    monkeypatch.setenv("PANDEX_API_KEY", "px_env")
    seen = []
    Pandex(http_client=httpx.Client(transport=transport(seen))).changes("Awb")
    assert seen[-1].headers["authorization"] == "Bearer px_env"


def test_no_key(monkeypatch):
    monkeypatch.delenv("PANDEX_API_KEY", raising=False)
    seen = []
    Pandex(http_client=httpx.Client(transport=transport(seen))).citations("x")
    assert "authorization" not in seen[-1].headers


def test_error():
    px = Pandex("k", http_client=httpx.Client(transport=transport([])))
    with pytest.raises(PandexError) as e:
        px.document("missing")
    assert e.value.status == 400 and e.value.message == "No document found"


async def test_async():
    seen = []
    async with AsyncPandex("k", http_client=httpx.AsyncClient(transport=transport(seen))) as px:
        assert await px.search("x") == {"hits": []}
        assert await px.citations("x", "art_1", text=True) == "text answer"
    assert json.loads(seen[-1].content) == {"id": "x", "element": "art_1"}
