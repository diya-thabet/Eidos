"""An "error" is something measured or risky in the code itself, never a judgement about design.

A pipeline fails on errors. Design rules are opinions, and several rest on call links matched by
name, so they warn.
"""

from __future__ import annotations

from eidos.engine.rules.code_health import ALL_RULES, Severity


def test_only_measured_and_security_rules_are_errors_or_worse():
    loud = {
        rule.rule_id for rule in ALL_RULES if rule.severity in (Severity.ERROR, Severity.CRITICAL)
    }

    assert loud == {"CX005", "CX007", "SEC001", "SEC002"}
