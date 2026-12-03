# Written by scripts/gen_client.py; edit that, then run it.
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

    @overload
    def search(
        self,
        query: str,
        *,
        jurisdiction: Optional[str] = None,
        kind: Optional[Kind] = None,
        source: Optional[str] = None,
        court: Optional[str] = None,
        doc_type: Optional[str] = None,
        cites: Optional[str] = None,
        within: Optional[str] = None,
        at: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        lang: Optional[str] = None,
        mode: Optional[Mode] = None,
        sort: Optional[Sort] = None,
        facets: Optional[bool] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        max_tokens: Optional[int] = None,
        text: Literal[False] = False,
    ) -> SearchAnswer: ...

    @overload
    def search(
        self,
        query: str,
        *,
        jurisdiction: Optional[str] = None,
        kind: Optional[Kind] = None,
        source: Optional[str] = None,
        court: Optional[str] = None,
        doc_type: Optional[str] = None,
        cites: Optional[str] = None,
        within: Optional[str] = None,
        at: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        lang: Optional[str] = None,
        mode: Optional[Mode] = None,
        sort: Optional[Sort] = None,
        facets: Optional[bool] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        max_tokens: Optional[int] = None,
        text: Literal[True],
    ) -> str: ...

    def search(
        self,
        query: str,
        *,
        jurisdiction: Optional[str] = None,
        kind: Optional[Kind] = None,
        source: Optional[str] = None,
        court: Optional[str] = None,
        doc_type: Optional[str] = None,
        cites: Optional[str] = None,
        within: Optional[str] = None,
        at: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        lang: Optional[str] = None,
        mode: Optional[Mode] = None,
        sort: Optional[Sort] = None,
        facets: Optional[bool] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        max_tokens: Optional[int] = None,
        text: bool = False,
    ) -> Union[SearchAnswer, str]:
        """Find passages of legislation and court decisions: words, a question or a citation.

        ``text=True`` returns the answer written for a model to read (as the MCP tool gives it).
        """
        args: Dict[str, Any] = {"query": query, "jurisdiction": jurisdiction, "kind": kind, "source": source, "court": court, "doc_type": doc_type, "cites": cites, "within": within, "at": at, "date_from": date_from, "date_to": date_to, "lang": lang, "mode": mode, "sort": sort, "facets": facets, "limit": limit, "offset": offset, "max_tokens": max_tokens}
        answer = self._call("post", "search", args, text)
        return cast("Union[SearchAnswer, str]", answer)

    @overload
    def document(
        self,
        id: str,
        element: Optional[str] = None,
        *,
        at: Optional[str] = None,
        history: Optional[bool] = None,
        cases: Optional[bool] = None,
        lang: Optional[str] = None,
        from_: Optional[str] = None,
        max_tokens: Optional[int] = None,
        text: Literal[False] = False,
    ) -> DocAnswer: ...

    @overload
    def document(
        self,
        id: str,
        element: Optional[str] = None,
        *,
        at: Optional[str] = None,
        history: Optional[bool] = None,
        cases: Optional[bool] = None,
        lang: Optional[str] = None,
        from_: Optional[str] = None,
        max_tokens: Optional[int] = None,
        text: Literal[True],
    ) -> str: ...

    def document(
        self,
        id: str,
        element: Optional[str] = None,
        *,
        at: Optional[str] = None,
        history: Optional[bool] = None,
        cases: Optional[bool] = None,
        lang: Optional[str] = None,
        from_: Optional[str] = None,
        max_tokens: Optional[int] = None,
        text: bool = False,
    ) -> Union[DocAnswer, str]:
        """Read a law, one article of it, or a decision in its official wording. ``at`` (YYYY-MM-DD) reads the text in force on that day.

        ``text=True`` returns the answer written for a model to read (as the MCP tool gives it).
        """
        args: Dict[str, Any] = {"id": id, "element": element, "at": at, "history": history, "cases": cases, "lang": lang, "from": from_, "max_tokens": max_tokens}
        answer = self._call("post", "document", args, text)
        return cast("Union[DocAnswer, str]", answer)

    @overload
    def outline(
        self,
        id: str,
        *,
        under: Optional[str] = None,
        at: Optional[str] = None,
        lang: Optional[str] = None,
        max_tokens: Optional[int] = None,
        text: Literal[False] = False,
    ) -> OutlineAnswer: ...

    @overload
    def outline(
        self,
        id: str,
        *,
        under: Optional[str] = None,
        at: Optional[str] = None,
        lang: Optional[str] = None,
        max_tokens: Optional[int] = None,
        text: Literal[True],
    ) -> str: ...

    def outline(
        self,
        id: str,
        *,
        under: Optional[str] = None,
        at: Optional[str] = None,
        lang: Optional[str] = None,
        max_tokens: Optional[int] = None,
        text: bool = False,
    ) -> Union[OutlineAnswer, str]:
        """The structure of a law: its parts, chapters and articles with their element ids.

        ``text=True`` returns the answer written for a model to read (as the MCP tool gives it).
        """
        args: Dict[str, Any] = {"id": id, "under": under, "at": at, "lang": lang, "max_tokens": max_tokens}
        answer = self._call("post", "outline", args, text)
        return cast("Union[OutlineAnswer, str]", answer)

    @overload
    def citations(
        self,
        id: str,
        element: Optional[str] = None,
        *,
        direction: Optional[Direction] = None,
        order: Optional[Order] = None,
        relation: Optional[str] = None,
        limit: Optional[int] = None,
        max_tokens: Optional[int] = None,
        text: Literal[False] = False,
    ) -> CiteAnswer: ...

    @overload
    def citations(
        self,
        id: str,
        element: Optional[str] = None,
        *,
        direction: Optional[Direction] = None,
        order: Optional[Order] = None,
        relation: Optional[str] = None,
        limit: Optional[int] = None,
        max_tokens: Optional[int] = None,
        text: Literal[True],
    ) -> str: ...

    def citations(
        self,
        id: str,
        element: Optional[str] = None,
        *,
        direction: Optional[Direction] = None,
        order: Optional[Order] = None,
        relation: Optional[str] = None,
        limit: Optional[int] = None,
        max_tokens: Optional[int] = None,
        text: bool = False,
    ) -> Union[CiteAnswer, str]:
        """What cites a document or one of its articles (leading ones first), or what it cites (``direction="out"``).

        ``text=True`` returns the answer written for a model to read (as the MCP tool gives it).
        """
        args: Dict[str, Any] = {"id": id, "element": element, "direction": direction, "order": order, "relation": relation, "limit": limit, "max_tokens": max_tokens}
        answer = self._call("post", "citations", args, text)
        return cast("Union[CiteAnswer, str]", answer)

    @overload
    def changes(
        self,
        id: Optional[str] = None,
        *,
        jurisdiction: Optional[str] = None,
        source: Optional[str] = None,
        since: Optional[str] = None,
        until: Optional[str] = None,
        typography: Optional[bool] = None,
        lang: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        text: Literal[False] = False,
    ) -> ChangesAnswer: ...

    @overload
    def changes(
        self,
        id: Optional[str] = None,
        *,
        jurisdiction: Optional[str] = None,
        source: Optional[str] = None,
        since: Optional[str] = None,
        until: Optional[str] = None,
        typography: Optional[bool] = None,
        lang: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        text: Literal[True],
    ) -> str: ...

    def changes(
        self,
        id: Optional[str] = None,
        *,
        jurisdiction: Optional[str] = None,
        source: Optional[str] = None,
        since: Optional[str] = None,
        until: Optional[str] = None,
        typography: Optional[bool] = None,
        lang: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        text: bool = False,
    ) -> Union[ChangesAnswer, str]:
        """What changed in a law, or in the laws of a source or a jurisdiction, newest first.

        ``text=True`` returns the answer written for a model to read (as the MCP tool gives it).
        """
        args: Dict[str, Any] = {"id": id, "jurisdiction": jurisdiction, "source": source, "since": since, "until": until, "typography": typography, "lang": lang, "limit": limit, "offset": offset}
        answer = self._call("post", "changes", args, text)
        return cast("Union[ChangesAnswer, str]", answer)

    @overload
    def sources(
        self,
        jurisdiction: Optional[str] = None,
        *,
        text: Literal[False] = False,
    ) -> List[Source]: ...

    @overload
    def sources(
        self,
        jurisdiction: Optional[str] = None,
        *,
        text: Literal[True],
    ) -> str: ...

    def sources(
        self,
        jurisdiction: Optional[str] = None,
        *,
        text: bool = False,
    ) -> Union[List[Source], str]:
        """The sources loaded per jurisdiction: what each holds, its languages, how many documents, as of which day.

        ``text=True`` returns the answer written for a model to read (as the MCP tool gives it).
        """
        args: Dict[str, Any] = {"jurisdiction": jurisdiction}
        answer = self._call("get", "sources", args, text)
        return cast("Union[List[Source], str]", answer)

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

    @overload
    async def search(
        self,
        query: str,
        *,
        jurisdiction: Optional[str] = None,
        kind: Optional[Kind] = None,
        source: Optional[str] = None,
        court: Optional[str] = None,
        doc_type: Optional[str] = None,
        cites: Optional[str] = None,
        within: Optional[str] = None,
        at: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        lang: Optional[str] = None,
        mode: Optional[Mode] = None,
        sort: Optional[Sort] = None,
        facets: Optional[bool] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        max_tokens: Optional[int] = None,
        text: Literal[False] = False,
    ) -> SearchAnswer: ...

    @overload
    async def search(
        self,
        query: str,
        *,
        jurisdiction: Optional[str] = None,
        kind: Optional[Kind] = None,
        source: Optional[str] = None,
        court: Optional[str] = None,
        doc_type: Optional[str] = None,
        cites: Optional[str] = None,
        within: Optional[str] = None,
        at: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        lang: Optional[str] = None,
        mode: Optional[Mode] = None,
        sort: Optional[Sort] = None,
        facets: Optional[bool] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        max_tokens: Optional[int] = None,
        text: Literal[True],
    ) -> str: ...

    async def search(
        self,
        query: str,
        *,
        jurisdiction: Optional[str] = None,
        kind: Optional[Kind] = None,
        source: Optional[str] = None,
        court: Optional[str] = None,
        doc_type: Optional[str] = None,
        cites: Optional[str] = None,
        within: Optional[str] = None,
        at: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        lang: Optional[str] = None,
        mode: Optional[Mode] = None,
        sort: Optional[Sort] = None,
        facets: Optional[bool] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        max_tokens: Optional[int] = None,
        text: bool = False,
    ) -> Union[SearchAnswer, str]:
        """Find passages of legislation and court decisions: words, a question or a citation.

        ``text=True`` returns the answer written for a model to read (as the MCP tool gives it).
        """
        args: Dict[str, Any] = {"query": query, "jurisdiction": jurisdiction, "kind": kind, "source": source, "court": court, "doc_type": doc_type, "cites": cites, "within": within, "at": at, "date_from": date_from, "date_to": date_to, "lang": lang, "mode": mode, "sort": sort, "facets": facets, "limit": limit, "offset": offset, "max_tokens": max_tokens}
        answer = await self._call("post", "search", args, text)
        return cast("Union[SearchAnswer, str]", answer)

    @overload
    async def document(
        self,
        id: str,
        element: Optional[str] = None,
        *,
        at: Optional[str] = None,
        history: Optional[bool] = None,
        cases: Optional[bool] = None,
        lang: Optional[str] = None,
        from_: Optional[str] = None,
        max_tokens: Optional[int] = None,
        text: Literal[False] = False,
    ) -> DocAnswer: ...

    @overload
    async def document(
        self,
        id: str,
        element: Optional[str] = None,
        *,
        at: Optional[str] = None,
        history: Optional[bool] = None,
        cases: Optional[bool] = None,
        lang: Optional[str] = None,
        from_: Optional[str] = None,
        max_tokens: Optional[int] = None,
        text: Literal[True],
    ) -> str: ...

    async def document(
        self,
        id: str,
        element: Optional[str] = None,
        *,
        at: Optional[str] = None,
        history: Optional[bool] = None,
        cases: Optional[bool] = None,
        lang: Optional[str] = None,
        from_: Optional[str] = None,
        max_tokens: Optional[int] = None,
        text: bool = False,
    ) -> Union[DocAnswer, str]:
        """Read a law, one article of it, or a decision in its official wording. ``at`` (YYYY-MM-DD) reads the text in force on that day.

        ``text=True`` returns the answer written for a model to read (as the MCP tool gives it).
        """
        args: Dict[str, Any] = {"id": id, "element": element, "at": at, "history": history, "cases": cases, "lang": lang, "from": from_, "max_tokens": max_tokens}
        answer = await self._call("post", "document", args, text)
        return cast("Union[DocAnswer, str]", answer)

    @overload
    async def outline(
        self,
        id: str,
        *,
        under: Optional[str] = None,
        at: Optional[str] = None,
        lang: Optional[str] = None,
        max_tokens: Optional[int] = None,
        text: Literal[False] = False,
    ) -> OutlineAnswer: ...

    @overload
    async def outline(
        self,
        id: str,
        *,
        under: Optional[str] = None,
        at: Optional[str] = None,
        lang: Optional[str] = None,
        max_tokens: Optional[int] = None,
        text: Literal[True],
    ) -> str: ...

    async def outline(
        self,
        id: str,
        *,
        under: Optional[str] = None,
        at: Optional[str] = None,
        lang: Optional[str] = None,
        max_tokens: Optional[int] = None,
        text: bool = False,
    ) -> Union[OutlineAnswer, str]:
        """The structure of a law: its parts, chapters and articles with their element ids.

        ``text=True`` returns the answer written for a model to read (as the MCP tool gives it).
        """
        args: Dict[str, Any] = {"id": id, "under": under, "at": at, "lang": lang, "max_tokens": max_tokens}
        answer = await self._call("post", "outline", args, text)
        return cast("Union[OutlineAnswer, str]", answer)

    @overload
    async def citations(
        self,
        id: str,
        element: Optional[str] = None,
        *,
        direction: Optional[Direction] = None,
        order: Optional[Order] = None,
        relation: Optional[str] = None,
        limit: Optional[int] = None,
        max_tokens: Optional[int] = None,
        text: Literal[False] = False,
    ) -> CiteAnswer: ...

    @overload
    async def citations(
        self,
        id: str,
        element: Optional[str] = None,
        *,
        direction: Optional[Direction] = None,
        order: Optional[Order] = None,
        relation: Optional[str] = None,
        limit: Optional[int] = None,
        max_tokens: Optional[int] = None,
        text: Literal[True],
    ) -> str: ...

    async def citations(
        self,
        id: str,
        element: Optional[str] = None,
        *,
        direction: Optional[Direction] = None,
        order: Optional[Order] = None,
        relation: Optional[str] = None,
        limit: Optional[int] = None,
        max_tokens: Optional[int] = None,
        text: bool = False,
    ) -> Union[CiteAnswer, str]:
        """What cites a document or one of its articles (leading ones first), or what it cites (``direction="out"``).

        ``text=True`` returns the answer written for a model to read (as the MCP tool gives it).
        """
        args: Dict[str, Any] = {"id": id, "element": element, "direction": direction, "order": order, "relation": relation, "limit": limit, "max_tokens": max_tokens}
        answer = await self._call("post", "citations", args, text)
        return cast("Union[CiteAnswer, str]", answer)

    @overload
    async def changes(
        self,
        id: Optional[str] = None,
        *,
        jurisdiction: Optional[str] = None,
        source: Optional[str] = None,
        since: Optional[str] = None,
        until: Optional[str] = None,
        typography: Optional[bool] = None,
        lang: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        text: Literal[False] = False,
    ) -> ChangesAnswer: ...

    @overload
    async def changes(
        self,
        id: Optional[str] = None,
        *,
        jurisdiction: Optional[str] = None,
        source: Optional[str] = None,
        since: Optional[str] = None,
        until: Optional[str] = None,
        typography: Optional[bool] = None,
        lang: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        text: Literal[True],
    ) -> str: ...

    async def changes(
        self,
        id: Optional[str] = None,
        *,
        jurisdiction: Optional[str] = None,
        source: Optional[str] = None,
        since: Optional[str] = None,
        until: Optional[str] = None,
        typography: Optional[bool] = None,
        lang: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        text: bool = False,
    ) -> Union[ChangesAnswer, str]:
        """What changed in a law, or in the laws of a source or a jurisdiction, newest first.

        ``text=True`` returns the answer written for a model to read (as the MCP tool gives it).
        """
        args: Dict[str, Any] = {"id": id, "jurisdiction": jurisdiction, "source": source, "since": since, "until": until, "typography": typography, "lang": lang, "limit": limit, "offset": offset}
        answer = await self._call("post", "changes", args, text)
        return cast("Union[ChangesAnswer, str]", answer)

    @overload
    async def sources(
        self,
        jurisdiction: Optional[str] = None,
        *,
        text: Literal[False] = False,
    ) -> List[Source]: ...

    @overload
    async def sources(
        self,
        jurisdiction: Optional[str] = None,
        *,
        text: Literal[True],
    ) -> str: ...

    async def sources(
        self,
        jurisdiction: Optional[str] = None,
        *,
        text: bool = False,
    ) -> Union[List[Source], str]:
        """The sources loaded per jurisdiction: what each holds, its languages, how many documents, as of which day.

        ``text=True`` returns the answer written for a model to read (as the MCP tool gives it).
        """
        args: Dict[str, Any] = {"jurisdiction": jurisdiction}
        answer = await self._call("get", "sources", args, text)
        return cast("Union[List[Source], str]", answer)
