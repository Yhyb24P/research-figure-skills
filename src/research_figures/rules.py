"""Scoped journal policy resolution, freshness tracking, and rule evaluation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from .contracts import CAPABILITIES, FigureContract, JournalContext, RfigError
from .resources import iter_profiles


@dataclass
class RuleResult:
    rule_id: str
    status: str
    expected: Any
    observed: Any
    source_id: str
    verification_status: str


def profiles(root: Path | None = None) -> list[dict[str, Any]]:
    """Return profiles bundled with the installed Python distribution."""
    del root
    return list(iter_profiles())


def resolve_profile(
    root: Path | None, context: JournalContext, artifact_class: str = "data_visualization"
) -> dict[str, Any]:
    if context.profile_id:
        for profile in profiles(root):
            if profile["profile_id"] == context.profile_id:
                return profile
    candidates = []
    for profile in profiles(root):
        scope = profile["scope"]
        if (
            profile["publisher"] == context.publisher
            and profile["journal"] == context.journal
            and (
                scope["submission_phase"] == context.submission_phase
                or context.journal == "generic"
            )
        ):
            score = sum(
                [
                    scope["submission_phase"] == context.submission_phase,
                    scope.get("article_type") == context.article_type,
                    scope["artifact_class"] == artifact_class,
                ]
            )
            candidates.append((score, profile))
    if not candidates:
        raise RfigError("no scoped journal profile")
    return max(candidates, key=lambda x: x[0])[1]


def fresh(profile: dict[str, Any]) -> str:
    v = profile.get("verification", {})
    last = v.get("last_verified")
    ttl = int(v.get("stale_after_days", 90))
    if not last:
        return "UNVERIFIED"
    return (
        "STALE"
        if (datetime.now(UTC).date() - date.fromisoformat(str(last))).days > ttl
        else v.get("status", "UNVERIFIED")
    )


def policy_decision(profile: dict[str, Any], artifact: str, capability: str) -> str:
    if capability not in CAPABILITIES:
        raise RfigError("unknown capability")
    ai = profile.get("ai_policy", {})
    decision = ai.get(artifact, {}).get(capability, "UNKNOWN")
    if capability == "generative_image" and (
        decision == "UNKNOWN" or fresh(profile) in {"STALE", "UNVERIFIED"}
    ):
        return "BLOCKED"
    return decision


def _observe_property(contract: FigureContract, prop: str, profile: dict[str, Any]) -> Any:
    if prop == "export.width_mm":
        return contract.export.width_mm
    if prop == "export.height_mm":
        return contract.export.height_mm
    if prop == "export.dpi":
        return contract.export.dpi
    if prop == "export.formats":
        return list(contract.export.formats)
    if prop == "typography.panel_labels":
        declared = contract.layout.get("panel_label_case")
        if declared:
            return {"case": declared}
        # Derive default label casing from profile rule when not explicitly overridden.
        for rule in profile.get("rules", []):
            if rule.get("property") == "typography.panel_labels" and isinstance(
                rule.get("value"), dict
            ):
                return rule["value"]
        return {"case": "lowercase"}
    if prop == "axes.units":
        has_axis_labels = all(p.axes.get("x_label") and p.axes.get("y_label") for p in contract.panels)
        has_stat_units = bool(contract.statistics.get("units"))
        return has_axis_labels and (has_stat_units or len(contract.panels) > 0)
    if prop.startswith("ai.capability."):
        cap = prop.removeprefix("ai.capability.")
        return any(use.get("capability") == cap for use in contract.ai_usage)
    return None


def _evaluate_rule(op: str, observed: Any, expected: Any) -> str:
    if op == "manual":
        return "MANUAL_CHECK"
    if op == "in":
        return "PASS" if observed in expected else "FAIL"
    if op == "lte":
        return "PASS" if observed is not None and observed <= expected else "FAIL"
    if op == "gte":
        return "PASS" if observed is not None and observed >= expected else "FAIL"
    if op == "eq":
        return "PASS" if observed == expected else "FAIL"
    if op == "require":
        return "PASS" if bool(observed) is bool(expected) else "FAIL"
    if op == "forbid":
        # Observed True means the forbidden capability/behavior was requested.
        return "BLOCKED" if observed is True else "PASS"
    return "MANUAL_CHECK"


def policy_check(root: Path | None, contract: FigureContract) -> list[RuleResult]:
    profile = resolve_profile(root, contract.journal_context, contract.artifact_class)
    verification = fresh(profile)
    results: list[RuleResult] = []
    for rule in profile["rules"]:
        prop = rule["property"]
        observed = _observe_property(contract, prop, profile)
        status = _evaluate_rule(rule["operator"], observed, rule["value"])
        results.append(
            RuleResult(
                rule["rule_id"],
                status,
                rule["value"],
                observed,
                rule["source_id"],
                verification,
            )
        )
    for use in contract.ai_usage:
        decision = policy_decision(profile, contract.artifact_class, use["capability"])
        if decision in {"FORBID", "BLOCKED"}:
            results.append(
                RuleResult(
                    "AI-POLICY", "BLOCKED", decision, use["capability"], "policy", verification
                )
            )
    return results
