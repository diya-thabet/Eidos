"""
Adapter wrapping the existing C# parser to conform to :class:`LanguageParser`.
"""

from __future__ import annotations

from eidos.engine.graph.models import FileAnalysis
from eidos.engine.languages.base_parser import LanguageParser
from eidos.engine.languages.csharp_parser import parse_file as _cs_parse


class CSharpParser(LanguageParser):
    """Thin adapter around the original ``csharp_parser.parse_file``."""

    @property
    def language_id(self) -> str:
        return "csharp"

    def parse_file(self, source: bytes, file_path: str) -> FileAnalysis:
        return _cs_parse(source, file_path)
