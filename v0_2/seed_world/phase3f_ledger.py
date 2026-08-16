"""The Emergence Ledger (Gate C), operative from Phase 3-F.

``INSTINCT.md`` wrote this discipline in 2026-07-07 as **deferred law**: it bites once there
is behaviour beyond the unbiased random walk to observe. Phase 3-F is that point, so Gate C
becomes operative here, and every reported behaviour must be classified into **exactly one**
origin:

    hard-coded world physics
    hard-coded instinct
    learned predictor / integrator / value / policy
    artifact or debugging intervention

(``INSTINCT.md``'s fifth origin, *inter-agent interaction*, is structurally empty in Phase
3-F: there is one agent. It is listed as empty rather than dropped, so a later reader can see
it was considered and not quietly deleted.)

    **If a behavior cannot be classified into exactly one origin, it cannot be claimed.**

Some rows are pre-registered before any result exists, because writing them afterwards is
exactly the retrofit-rationalization the ledger was invented to prevent:

* **hunger exists and creates pressure** — hard-coded instinct, forever;
* **food contact resolves hunger** — hard-coded world physics, forever;
* **food recognition** — potentially learned, claimable only if nothing preinstalled it;
* **searching behaviour** — potentially learned, claimable only if no preinstalled search
  routine exists;
* **route or obstacle behaviour** — potentially learned unless the implementation proves
  otherwise.

And one standing rule with no exceptions: **smoke behaviour is never evidence of emergence.**
A ledger attached to a smoke record carries ``claimable: false`` on every row.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence

from seed_world import phase3f_config as cfg
from seed_world.provenance import sha256_of

ORIGIN_PHYSICS: str = "hard_coded_world_physics"
ORIGIN_INSTINCT: str = "hard_coded_instinct"
ORIGIN_LEARNED: str = "learned_predictor_integrator_value_policy"
ORIGIN_ARTIFACT: str = "artifact_or_debugging_intervention"
ORIGIN_INTER_AGENT: str = "inter_agent_interaction"

ORIGINS = (ORIGIN_PHYSICS, ORIGIN_INSTINCT, ORIGIN_LEARNED, ORIGIN_ARTIFACT)
#: Present, empty, and named so its absence is visible rather than silent.
EMPTY_ORIGINS = (ORIGIN_INTER_AGENT,)


class LedgerError(RuntimeError):
    """A behaviour could not be classified into exactly one origin."""


@dataclass(frozen=True)
class LedgerEntry:
    """One observed or observable behaviour, and the single origin it belongs to."""

    behavior: str
    origin: str
    evidence: str
    claimable: bool
    note: str = ""

    def as_record(self) -> Dict[str, Any]:
        return {"behavior": self.behavior, "origin": self.origin, "evidence": self.evidence,
                "claimable": bool(self.claimable), "note": self.note}


#: The rows fixed before any Phase 3-F result exists.
PRE_REGISTERED: tuple = (
    LedgerEntry(
        behavior="hunger exists and creates internal pressure",
        origin=ORIGIN_INSTINCT,
        evidence="declared in the hunger manifest; a bounded scalar with fixed dynamics",
        claimable=False,
        note="preinstalled by design; having a need is never claimed as emergent"),
    LedgerEntry(
        behavior="actual food contact resolves hunger",
        origin=ORIGIN_PHYSICS,
        evidence="the environment computes contact from privileged state; only the "
                 "resulting hunger change crosses into the agent's path",
        claimable=False,
        note="a hard-coded consequence, in the same place impenetrability lives"),
    LedgerEntry(
        behavior="the world is impenetrable and the body slides along surfaces",
        origin=ORIGIN_PHYSICS,
        evidence="the unchanged swept-disc collision core",
        claimable=False),
    LedgerEntry(
        behavior="unbiased random-walk locomotion",
        origin=ORIGIN_INSTINCT,
        evidence="policy.random_walk_action, unchanged since v0.1, consumes only its own RNG",
        claimable=False,
        note="the bootstrap mechanism and the baseline; never the final behaviour"),
    LedgerEntry(
        behavior="which perceptual histories correlate with resolution",
        origin=ORIGIN_LEARNED,
        evidence="V_drive fitted by TD(0) on the agent's own r_drive alone",
        claimable=True),
    LedgerEntry(
        behavior="food recognition",
        origin=ORIGIN_LEARNED,
        evidence="no food identity, kind label or marker exists in the agent-facing payload",
        claimable=True,
        note="claimable only because nothing preinstalled it"),
    LedgerEntry(
        behavior="searching behaviour",
        origin=ORIGIN_LEARNED,
        evidence="no preinstalled search routine exists in instinct or policy",
        claimable=True,
        note="'the agent searches' may be said only if it emerged from learned behaviour"),
    LedgerEntry(
        behavior="route and obstacle behaviour",
        origin=ORIGIN_LEARNED,
        evidence="no hard-coded action rule; no 'if wall ahead, turn'; no route, waypoint "
                 "or shortest-path information reaches the agent",
        claimable=True,
        note="potentially learned unless the implementation proves otherwise"),
    LedgerEntry(
        behavior="any advantage of temporal integration over instantaneous fusion",
        origin=ORIGIN_LEARNED,
        evidence="the stateless control performs learned two-eye fusion over the same "
                 "inputs at the same belief width and within 0.065% of the same parameter "
                 "count, so the contrast is temporal persistence and not capacity",
        claimable=True,
        note="claimable only since the 2026-08-17 capacity amendment; under the retired "
             "zero-parameter control the same advantage was explained equally well by "
             "~791k extra parameters"),
    LedgerEntry(
        behavior="the encoded field of view and what reaches the latent",
        origin=ORIGIN_ARTIFACT,
        evidence="a property of the Step Zero preprocessing, measured and recorded",
        claimable=False,
        note="a property of the measurement apparatus, not of the agent"),
    LedgerEntry(
        behavior="a forced resolution in the engineering smoke",
        origin=ORIGIN_ARTIFACT,
        evidence="the smoke's forced_resolution_step fixture, refused by every formal path",
        claimable=False,
        note="exists so the learning path can be exercised deterministically; never a result"),
)


def validate(entries: Sequence[LedgerEntry]) -> Dict[str, Any]:
    """Assert every entry names exactly one known origin, and no behaviour is duplicated."""
    seen: Dict[str, str] = {}
    for entry in entries:
        if entry.origin not in ORIGINS:
            raise LedgerError(
                f"{entry.behavior!r} claims origin {entry.origin!r}, which is not one of "
                f"{ORIGINS}. If a behaviour cannot be classified into exactly one origin, "
                "it cannot be claimed.")
        if entry.behavior in seen:
            raise LedgerError(
                f"{entry.behavior!r} appears twice, under {seen[entry.behavior]!r} and "
                f"{entry.origin!r}; exactly one origin means exactly one row")
        seen[entry.behavior] = entry.origin
    return {"n_entries": len(entries), "origins_used": sorted(set(seen.values())),
            "each_behavior_has_exactly_one_origin": True}


def build_ledger(*, record_kind: str, observed: Optional[Iterable[LedgerEntry]] = None
                 ) -> Dict[str, Any]:
    """The mandatory machine-readable and human-readable ledger for one result.

    ``record_kind`` decides whether anything may be claimed at all: a smoke ledger carries
    ``claimable: false`` on every row, because smoke behaviour is never evidence of emergence.
    """
    entries: List[LedgerEntry] = list(PRE_REGISTERED) + list(observed or ())
    validate(entries)
    is_smoke = record_kind == cfg.SMOKE_RECORD_KIND

    rows = []
    for e in entries:
        row = e.as_record()
        if is_smoke:
            row["claimable"] = False
            row["claimable_reason"] = "smoke behaviour is never evidence of emergence"
        rows.append(row)

    by_origin: Dict[str, List[str]] = {o: [] for o in ORIGINS}
    for e in entries:
        by_origin[e.origin].append(e.behavior)

    content = {
        "schema": "phase3f_emergence_ledger",
        "schema_version": cfg.SCHEMA_LEDGER,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "gate": "Gate C (INSTINCT.md, deferred discipline 1) — OPERATIVE from Phase 3-F",
        "record_kind": record_kind,
        "rule": ("if a behaviour cannot be classified into exactly one origin, it cannot be "
                 "claimed"),
        "origins": list(ORIGINS),
        "structurally_empty_origins": {o: [] for o in EMPTY_ORIGINS},
        "structurally_empty_reason": "Phase 3-F has one agent; a second agent is v0.4",
        "entries": rows,
        "by_origin": by_origin,
        "smoke_behaviour_is_never_evidence_of_emergence": True,
        "anything_claimable": bool(not is_smoke and any(r["claimable"] for r in rows)),
        "validation": validate(entries),
    }
    return {"content": content, "manifest_sha256": sha256_of(content)}


def render_text(ledger: Dict[str, Any]) -> str:
    """The human-readable form. Same content, readable without a JSON viewer."""
    c = ledger["content"]
    lines = [f"EMERGENCE LEDGER — {c['experiment_id']} ({c['record_kind']})",
             f"Gate: {c['gate']}", f"Rule: {c['rule']}", ""]
    for origin in c["origins"]:
        lines.append(f"[{origin}]")
        for row in c["entries"]:
            if row["origin"] != origin:
                continue
            mark = "claimable" if row["claimable"] else "NOT claimable"
            lines.append(f"  - {row['behavior']}  ({mark})")
            lines.append(f"      evidence: {row['evidence']}")
            if row.get("note"):
                lines.append(f"      note: {row['note']}")
        lines.append("")
    for origin, rows in c["structurally_empty_origins"].items():
        lines.append(f"[{origin}] — empty: {c['structurally_empty_reason']}")
    return "\n".join(lines)


__all__ = [
    "ORIGIN_PHYSICS", "ORIGIN_INSTINCT", "ORIGIN_LEARNED", "ORIGIN_ARTIFACT",
    "ORIGIN_INTER_AGENT", "ORIGINS", "EMPTY_ORIGINS", "LedgerError", "LedgerEntry",
    "PRE_REGISTERED", "validate", "build_ledger", "render_text",
]
