"""Shapes of the API's answers (see https://api.pandex.io/openapi.json)."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional, Tuple, TypedDict

Kind = Literal["legislation", "decision", "treaty"]
Mode = Literal["hybrid", "text", "meaning"]
Sort = Literal["relevance", "date", "date_asc", "cited"]
Direction = Literal["in", "out"]
Order = Literal["leading", "newest"]


class Hit(TypedDict, total=False):
    """A passage: an article of a law, a paragraph of a decision."""

    id: str
    element: str
    element_last: str
    title: str
    title_full: str
    path: str
    text: str
    cut: bool
    kind: str
    doc_type: str
    issuer: Optional[str]
    date: Optional[str]
    lang: str
    url: Optional[str]
    in_force: bool
    status: str
    valid_from: Optional[str]
    valid_to: Optional[str]
    since_at_least: bool
    cited_by: int
    cited_whole: Optional[int]
    quoted: bool
    by: str
    score: float
    sim: float


class SearchAnswer(TypedDict, total=False):
    hits: List[Hit]
    total: Optional[int]
    total_documents: Optional[int]
    total_of: Optional[str]
    offset: int
    next_offset: Optional[int]
    facets: Optional[Dict[str, Any]]
    note: Optional[str]
    ms: int


class Element(TypedDict, total=False):
    element: str
    label: str
    path: str
    text: str
    valid_from: Optional[str]
    valid_to: Optional[str]
    since_at_least: bool


class CiteLine(TypedDict, total=False):
    id: Optional[str]
    title: Optional[str]
    date: Optional[str]
    issuer: Optional[str]
    relation: str
    at: List[str]
    to: List[str]
    n: int
    cited_by: int
    among: Optional[int]
    quote: Optional[str]
    target: Optional[str]


class DocAnswer(TypedDict, total=False):
    id: str
    title: str
    kind: str
    doc_type: str
    issuer: Optional[str]
    date: Optional[str]
    lang: str
    languages: List[str]
    identifiers: List[str]
    url: Optional[str]
    in_force_from: Optional[str]
    in_force_to: Optional[str]
    held_from: Optional[str]
    versions: int
    cited_by: int
    elements: List[Element]
    leading: List[CiteLine]
    leading_total: int
    history: List[Tuple[Optional[str], Optional[str]]]
    history_wording: List[Optional[str]]
    next: Optional[str]
    note: Optional[str]


class OutlineLine(TypedDict, total=False):
    element: str
    kind: str
    label: str
    level: int
    count: int


class OutlineAnswer(TypedDict, total=False):
    id: str
    title: str
    lang: str
    lines: List[OutlineLine]
    note: Optional[str]


class CiteAnswer(TypedDict, total=False):
    id: str
    title: str
    element: Optional[str]
    direction: str
    total: int
    held: List[CiteLine]
    not_held: List[CiteLine]
    note: Optional[str]


# "from" is a Python keyword, so this one is written in the call form.
Change = TypedDict(
    "Change",
    {
        "id": str,
        "title": str,
        "short_title": Optional[str],
        "element": str,
        "label": str,
        "path": Optional[str],
        "lang": str,
        "change": str,
        "wording": Optional[str],
        "from": str,
        "to": Optional[str],
        "previous_from": Optional[str],
        "coming": bool,
    },
    total=False,
)


class ChangesAnswer(TypedDict, total=False):
    changes: List[Change]
    total: int
    offset: int
    since: Optional[str]
    until: Optional[str]
    held_from: Optional[str]
    as_of: Optional[str]
    note: Optional[str]


class Source(TypedDict, total=False):
    id: str
    name: str
    jurisdiction: str
    kind: str
    scope: str
    languages: List[str]
    documents: int
    passages: int
    vectors: int
    linked: Optional[float]
    parsed_at: Optional[str]
    reuse: Optional[Dict[str, Any]]

