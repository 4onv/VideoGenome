"""Shared comparison and selection contract for the CLI, MCP and Studio.

A comparison is disposable. Recompute the available boards before opening a
template, so neither a stale tab nor edits to a JSON report can silently change
the shots a person saw. A selection is a design decision, never a gate approval.
"""
from __future__ import annotations

import hashlib
import json

from videogenome import concepts, direct, styles
from videogenome.compiler import ProductionError
from videogenome.requests import IDENTIFIER, object_schema, validate_request

PLANNING_VERSION = 1
COMPARE = object_schema(concepts.PARAMETERS, ("brief",))
_DIGEST = {"type": "string", "pattern": "^[0-9a-f]{64}$"}
CHOOSE = object_schema({
    **concepts.PARAMETERS, "arc": IDENTIFIER, "fingerprint": _DIGEST,
    "brief_sha256": _DIGEST, "comparison_id": _DIGEST,
}, ("brief", "arc", "look", "fingerprint", "brief_sha256", "comparison_id"))


def looks() -> dict:
    """Get swatches from the same registry as Studio's gallery."""
    result = {}
    for style in styles.discover().values():
        for impl in style.data["implementations"]:
            name = impl["preset"]
            if impl["recipe"] == "scene.directed-film" and name in direct.LOOKS:
                result.setdefault(name, {"title": style.data["title"], "style": style.id,
                                         "description": direct.LOOKS[name],
                                         "palette": style.data["look"]["palette"]})
    return result


def _comparison_id(plan: dict) -> str:
    # Bind the ordering, shot purposes, timing and delivery shape. A palette
    # or soundtrack change deliberately does not require a new story decision.
    timeline = [{key: item[key] for key in ("arc", "fingerprint", "shots", "frames", "seconds", "review_frames")}
                for item in plan["concepts"]]
    inputs = [PLANNING_VERSION, plan["brief_sha256"], plan["aspect"], plan["seconds"], plan["fps"], timeline]
    return hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()


def compare(brief: str, **options) -> dict:
    plan = concepts.compare(brief, **options)
    return {**plan, "version": PLANNING_VERSION, "comparison_id": _comparison_id(plan), "looks": looks()}


def _candidate(plan: dict, arc: str) -> dict:
    for candidate in plan["concepts"]:
        if candidate["arc"] == arc:
            return candidate
    raise ProductionError(f"Choose one of the compared story arcs: {', '.join(c['arc'] for c in plan['concepts'])}")


def select(*, brief: str, arc: str, fingerprint: str, comparison_id: str, brief_sha256: str,
           look: str, aspect: str = "9x16", seconds: float | None = None, energy: str = "product") -> tuple[dict, dict]:
    """Resolve a selection against the current catalog. No generation or writes."""
    if brief_sha256 != direct._digest(brief):
        raise ProductionError("The brief changed. Compare the stories again.")
    plan = concepts.compare(brief, seconds=seconds, aspect=aspect, look=look, energy=energy)
    if comparison_id != _comparison_id(plan):
        raise ProductionError("The shape, timing or story options changed. Compare the stories again.")
    chosen = _candidate(plan, arc)
    if chosen["fingerprint"] != fingerprint:
        raise ProductionError("This shot sequence does not match the selected story. Compare the stories again.")
    record = {
        "by": f"the story arc {arc}",
        "selection": {"version": PLANNING_VERSION, "comparison_id": comparison_id, "brief_sha256": brief_sha256,
                      "arc": arc, "fingerprint": fingerprint, "look": look, "energy": energy, "aspect": aspect,
                      "seconds": seconds, "frames": chosen["frames"], "fps": plan["fps"],
                      "recommended": plan["recommended"], "reviewed": False},
    }
    return chosen["storyboard"], record


def from_report(report: dict, brief: str, arc: str, *, look: str | None = None, energy: str | None = None,
                aspect: str | None = None, seconds: float | None = None) -> tuple[dict, dict]:
    """Resume a CLI comparison. Only built-in arc data can reach the compiler."""
    if report.get("version") != PLANNING_VERSION or not isinstance(report.get("concepts"), list):
        raise ProductionError("Expected a comparison produced by videogenome concepts.")
    if ((aspect is not None and aspect != report.get("aspect")) or
            (seconds is not None and seconds != report.get("seconds"))):
        raise ProductionError("To change shape or duration, compare the stories again.")
    try:
        # Never pass a serialized storyboard or path from a report to the renderer.
        candidate = _candidate(report, arc)
        board = candidate["storyboard"]
        if not isinstance(board, dict):
            raise ProductionError("The selected storyboard must be an object.")
        request = {"brief": brief, "arc": arc, "aspect": report["aspect"],
                   "comparison_id": report["comparison_id"], "brief_sha256": report["brief_sha256"],
                   "fingerprint": candidate["fingerprint"], "look": look if look is not None else board["look"],
                   "energy": energy if energy is not None else board["energy"]}
        if report["seconds"] is not None:
            request["seconds"] = report["seconds"]
        validate_request(request, CHOOSE)
        if _comparison_id(report) != request["comparison_id"]:
            raise ProductionError("The comparison has been edited. Compare the stories again.")
    except (KeyError, TypeError, RecursionError) as exc:
        raise ProductionError("Incomplete comparison file. Run videogenome concepts again.") from exc
    selected, record = select(**request)
    if selected != {**board, "look": selected["look"], "energy": selected["energy"]}:
        raise ProductionError("The storyboard has been edited. Use --storyboard for a custom story.")
    return selected, record
