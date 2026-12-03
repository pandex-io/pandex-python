"""Pandex: official law and case law for AI agents and apps, over REST.

    from pandex import Pandex
    px = Pandex()  # key from PANDEX_API_KEY; free key: https://www.pandex.io/key
    px.search("right to erasure", jurisdiction="eu")
"""

from ._client import DEFAULT_BASE_URL, VERSION as __version__, AsyncPandex, Pandex, PandexError
from . import types

__all__ = ["Pandex", "AsyncPandex", "PandexError", "DEFAULT_BASE_URL", "types", "__version__"]
