"""Writes src/pandex/_client.py: one spec, the sync and the async client, typed overloads."""

from pathlib import Path

O = "Optional"
METHODS = [
    ("search", "post", "SearchAnswer",
     "Find passages of legislation and court decisions: words, a question or a citation.",
     [("query", "str", None)],
     [("jurisdiction", "Optional[str]"), ("kind", "Optional[Kind]"), ("source", "Optional[str]"),
      ("court", "Optional[str]"), ("doc_type", "Optional[str]"), ("cites", "Optional[str]"),
      ("within", "Optional[str]"), ("at", "Optional[str]"), ("date_from", "Optional[str]"),
      ("date_to", "Optional[str]"), ("lang", "Optional[str]"), ("mode", "Optional[Mode]"),
      ("sort", "Optional[Sort]"), ("facets", "Optional[bool]"), ("limit", "Optional[int]"),
      ("offset", "Optional[int]"), ("max_tokens", "Optional[int]")]),
    ("document", "post", "DocAnswer",
     "Read a law, one article of it, or a decision in its official wording. ``at`` (YYYY-MM-DD) reads the text in force on that day.",
     [("id", "str", None), ("element", "Optional[str]", "None")],
     [("at", "Optional[str]"), ("history", "Optional[bool]"), ("cases", "Optional[bool]"),
      ("lang", "Optional[str]"), ("from_", "Optional[str]"), ("max_tokens", "Optional[int]")]),
    ("outline", "post", "OutlineAnswer",
     "The structure of a law: its parts, chapters and articles with their element ids.",
     [("id", "str", None)],
     [("under", "Optional[str]"), ("at", "Optional[str]"), ("lang", "Optional[str]"),
      ("max_tokens", "Optional[int]")]),
    ("citations", "post", "CiteAnswer",
     "What cites a document or one of its articles (leading ones first), or what it cites (``direction=\"out\"``).",
     [("id", "str", None), ("element", "Optional[str]", "None")],
     [("direction", "Optional[Direction]"), ("order", "Optional[Order]"), ("relation", "Optional[str]"),
      ("limit", "Optional[int]"), ("max_tokens", "Optional[int]")]),
    ("changes", "post", "ChangesAnswer",
     "What changed in a law, or in the laws of a source or a jurisdiction, newest first.",
     [("id", "Optional[str]", "None")],
     [("jurisdiction", "Optional[str]"), ("source", "Optional[str]"), ("since", "Optional[str]"),
      ("until", "Optional[str]"), ("typography", "Optional[bool]"), ("lang", "Optional[str]"),
      ("limit", "Optional[int]"), ("offset", "Optional[int]")]),
    ("sources", "get", "List[Source]",
     "The sources loaded per jurisdiction: what each holds, its languages, how many documents, as of which day.",
     [("jurisdiction", "Optional[str]", "None")], []),
]


def sig(pos, kw, text_t, text_default):
    parts = ["self"]
    for name, t, default in pos:
        parts.append(f"{name}: {t}" + (f" = {default}" if default else ""))
    parts.append("*")
    for name, t in kw:
        parts.append(f"{name}: {t} = None")
    parts.append(f"text: {text_t}" + (f" = {text_default}" if text_default else ""))
    return ",\n        ".join(parts)


def method(m, aio):
    name, verb, ret, doc, pos, kw = m
    a = "async " if aio else ""
    aw = "await " if aio else ""
    out = []
    for text_t, text_default, r in (("Literal[False]", "False", ret), ("Literal[True]", None, "str")):
        out.append(f"    @overload\n    {a}def {name}(\n        {sig(pos, kw, text_t, text_default)},\n    ) -> {r}: ...\n")
    out.append(f"    {a}def {name}(\n        {sig(pos, kw, 'bool', 'False')},\n    ) -> Union[{ret}, str]:")
    out.append(f'        """{doc}\n\n        ``text=True`` returns the answer written for a model to read (as the MCP tool gives it).\n        """')
    names = [p[0] for p in pos] + [k[0] for k in kw]
    args = ", ".join(f'"{"from" if n == "from_" else n}": {n}' for n in names)
    out.append(f"        args: Dict[str, Any] = {{{args}}}")
    out.append(f'        answer = {aw}self._call("{verb}", "{name}", args, text)')
    out.append(f'        return cast("Union[{ret}, str]", answer)\n')
    return "\n".join(out)


HEAD = '''# Written by scripts/gen_client.py; edit that, then run it.
from __future__ import annotations

import os
from typing import Any, Dict, List, Literal, Optional, Union, cast, overload

import httpx

from .types import (
    ChangesAnswer,
    CiteAnswer,
    Direction,
    DocAnswer,
    Kind,
    Mode,
    Order,
    OutlineAnswer,
    SearchAnswer,
    Sort,
    Source,
)

__all__ = ["Pandex", "AsyncPandex", "PandexError", "DEFAULT_BASE_URL"]

DEFAULT_BASE_URL = "https://api.pandex.io"
VERSION = "0.1.0"


class PandexError(Exception):
    """The API refused a call. ``status`` is the HTTP status; ``message`` says what to pass instead.

    400: an argument is missing or wrong, or no text was found for an id.
    401: the key is not known or was switched off.
    429: the limit of the key (or of the address, without one) is reached.
    """

    def __init__(self, status: int, message: str, endpoint: str = "") -> None:
        super().__init__(f"{endpoint} {status}: {message}".strip())
        self.status = status
        self.message = message
        self.endpoint = endpoint


def _headers(api_key: Optional[str]) -> Dict[str, str]:
    h = {"User-Agent": f"pandex-python/{VERSION}"}
    key = api_key if api_key is not None else os.environ.get("PANDEX_API_KEY")
    if key:
        h["Authorization"] = f"Bearer {key}"
    return h


def _request(verb: str, endpoint: str, args: Dict[str, Any], text: bool) -> Dict[str, Any]:
    args = {k: v for k, v in args.items() if v is not None}
    params: Dict[str, Any] = {"format": "text"} if text else {}
    if verb == "get":
        return {"method": "GET", "url": f"/v1/{endpoint}", "params": {**args, **params}}
    return {"method": "POST", "url": f"/v1/{endpoint}", "params": params, "json": args}


def _answer(r: httpx.Response, endpoint: str, text: bool) -> Any:
    if r.status_code != 200:
        try:
            msg = r.json().get("error", r.text)
        except ValueError:
            msg = r.text
        raise PandexError(r.status_code, msg, endpoint)
    return r.text if text else r.json()


class Pandex:
    """Client for the Pandex API: official law and case law over REST.

    The key comes from ``api_key`` or the ``PANDEX_API_KEY`` environment variable
    (free key: https://www.pandex.io/key; without one, 50 calls a day per address).
    Every method returns the API's JSON as a typed dict, or with ``text=True`` the
    answer written for a model to read.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 60.0,
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        self._own = http_client is None
        self._http = http_client or httpx.Client(timeout=timeout)
        self._base = base_url.rstrip("/")
        self._headers = _headers(api_key)

    def close(self) -> None:
        if self._own:
            self._http.close()

    def __enter__(self) -> "Pandex":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def _call(self, verb: str, endpoint: str, args: Dict[str, Any], text: bool) -> Any:
        req = _request(verb, endpoint, args, text)
        req["url"] = self._base + req["url"]
        return _answer(self._http.request(headers=self._headers, **req), endpoint, text)

'''

AHEAD = '''
class AsyncPandex:
    """The async twin of :class:`Pandex`: the same methods, awaited."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 60.0,
        http_client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        self._own = http_client is None
        self._http = http_client or httpx.AsyncClient(timeout=timeout)
        self._base = base_url.rstrip("/")
        self._headers = _headers(api_key)

    async def aclose(self) -> None:
        if self._own:
            await self._http.aclose()

    async def __aenter__(self) -> "AsyncPandex":
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()

    async def _call(self, verb: str, endpoint: str, args: Dict[str, Any], text: bool) -> Any:
        req = _request(verb, endpoint, args, text)
        req["url"] = self._base + req["url"]
        return _answer(await self._http.request(headers=self._headers, **req), endpoint, text)

'''

src = HEAD + "\n".join(method(m, False) for m in METHODS) + AHEAD + "\n".join(method(m, True) for m in METHODS)
Path(__file__).resolve().parents[1].joinpath("src/pandex/_client.py").write_text(src.rstrip() + "\n")
