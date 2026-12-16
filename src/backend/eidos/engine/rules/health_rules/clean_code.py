"""
Health rules: clean_code.

Rules: see __all__
"""

from __future__ import annotations

from eidos.engine.graph.graph_builder import CodeGraph
from eidos.engine.graph.models import SymbolInfo, SymbolKind
from eidos.engine.rules.code_health import HealthConfig, RuleCategory, Severity, SymbolRule

__all__ = [
    "LongMethodRule",
    "LongClassRule",
    "TooManyParametersRule",
    "EmptyMethodRule",
    "ConstructorOverInjectionRule",
    "VoidAbuseRule",
    "StaticAbuseRule",
    "MutablePublicStateRule",
]

_METHODS = (SymbolKind.METHOD, SymbolKind.CONSTRUCTOR)
_CLASSES = (SymbolKind.CLASS, SymbolKind.STRUCT)
_VOID_TYPES = {"void", "", "None", "unit", "()", "Unit"}


def _lines(symbol: SymbolInfo) -> int:
    return symbol.end_line - symbol.start_line + 1


class _CleanCodeRule(SymbolRule):
    category = RuleCategory.CLEAN_CODE
    severity = Severity.WARNING


class LongMethodRule(_CleanCodeRule):
    rule_id = "CC001"
    rule_name = "long_method"
    description = "Method exceeds maximum line count"
    kinds = _METHODS
    suggestion = "Extract smaller helper methods to improve readability"

    def verdict(self, symbol: SymbolInfo, graph: CodeGraph, config: HealthConfig) -> str | None:
        lines = _lines(symbol)
        if lines <= config.max_method_lines:
            return None
        return f"Method is {lines} lines (max {config.max_method_lines})"


class LongClassRule(_CleanCodeRule):
    rule_id = "CC002"
    rule_name = "long_class"
    description = "Class/struct exceeds maximum line count"
    kinds = _CLASSES
    suggestion = "Split into smaller, focused classes (SRP)"

    def verdict(self, symbol: SymbolInfo, graph: CodeGraph, config: HealthConfig) -> str | None:
        lines = _lines(symbol)
        if lines <= config.max_class_lines:
            return None
        return f"Class is {lines} lines (max {config.max_class_lines})"


class TooManyParametersRule(_CleanCodeRule):
    rule_id = "CC003"
    rule_name = "too_many_parameters"
    description = "Method has too many parameters"
    kinds = _METHODS
    suggestion = "Group related parameters into a config/options object"

    def verdict(self, symbol: SymbolInfo, graph: CodeGraph, config: HealthConfig) -> str | None:
        count = len(symbol.parameters)
        if count <= config.max_parameters:
            return None
        return f"Method has {count} parameters (max {config.max_parameters})"


class EmptyMethodRule(_CleanCodeRule):
    rule_id = "CC004"
    rule_name = "empty_method"
    severity = Severity.INFO
    description = "Method body appears empty (1-2 lines)"
    kinds = _METHODS
    suggestion = "Remove dead code or add a TODO comment"

    def verdict(self, symbol: SymbolInfo, graph: CodeGraph, config: HealthConfig) -> str | None:
        return "Method body appears empty or trivial" if _lines(symbol) <= 2 else None


class ConstructorOverInjectionRule(_CleanCodeRule):
    rule_id = "CC005"
    rule_name = "constructor_over_injection"
    description = "Constructor has too many parameters (dependency over-injection)"
    kinds = (SymbolKind.CONSTRUCTOR,)
    suggestion = "Use a builder pattern or split into focused services"

    def verdict(self, symbol: SymbolInfo, graph: CodeGraph, config: HealthConfig) -> str | None:
        count = len(symbol.parameters)
        return f"Constructor has {count} parameters (max 4)" if count > 4 else None


class _ShareOfMethods(_CleanCodeRule):
    """A class of which more than a share of the methods are of one sort."""

    severity = Severity.INFO
    kinds = _CLASSES
    limit: float
    wording: str

    def counts(self, method: SymbolInfo) -> bool:
        raise NotImplementedError

    def verdict(self, symbol: SymbolInfo, graph: CodeGraph, config: HealthConfig) -> str | None:
        members = (graph.symbols.get(c) for c in graph.get_children(symbol.fq_name))
        methods = [m for m in members if m and m.kind == SymbolKind.METHOD]
        if len(methods) < 4:
            return None
        found = sum(1 for m in methods if self.counts(m))
        if found / len(methods) <= self.limit:
            return None
        return f"{found}/{len(methods)} methods {self.wording} ({found / len(methods):.0%})"


class VoidAbuseRule(_ShareOfMethods):
    rule_id = "CC006"
    rule_name = "void_abuse"
    description = "Class has >70% void methods (side-effect heavy, hard to test)"
    limit, wording = 0.7, "return void"
    suggestion = "Return results instead of mutating state; improves testability"

    def counts(self, method: SymbolInfo) -> bool:
        return method.return_type in _VOID_TYPES


class StaticAbuseRule(_ShareOfMethods):
    rule_id = "CC007"
    rule_name = "static_abuse"
    description = "Class has >50% static methods (may indicate missing OOP design)"
    limit, wording = 0.5, "are static"
    suggestion = "Consider instance methods with dependency injection"

    def counts(self, method: SymbolInfo) -> bool:
        return "static" in method.modifiers


def _is_public_field(symbol: SymbolInfo) -> bool:
    public = "public" in symbol.modifiers or "pub" in symbol.modifiers
    return symbol.kind == SymbolKind.FIELD and public


class MutablePublicStateRule(_CleanCodeRule):
    rule_id = "CC008"
    rule_name = "mutable_public_state"
    description = "Class exposes many public mutable fields (encapsulation violation)"
    kinds = _CLASSES
    suggestion = "Use private fields with accessor methods (encapsulation)"

    def verdict(self, symbol: SymbolInfo, graph: CodeGraph, config: HealthConfig) -> str | None:
        members = (graph.symbols.get(c) for c in graph.get_children(symbol.fq_name))
        count = sum(1 for m in members if m and _is_public_field(m))
        return f"Class has {count} public fields" if count >= 5 else None
