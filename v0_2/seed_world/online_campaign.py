"""Resumable ten-job formal campaign for the online random-walk bridge.

The campaign is an **operational** layer. It changes nothing scientific: it derives the job
matrix from the registered configuration, drives ten independent single-job formal runs
through the same canonical path (``online_formal.run_formal_job``, normally in its own
process), records durable state, and stops on the first failure.

The matrix is exactly the registered arms × the registered replicates, in **replicate-major**
order with the arms in their registered order::

    replicate 0: v01_derived, v02_binocular
    replicate 1: v01_derived, v02_binocular
    ...                                        (ten unique jobs)

**Durability and recovery.** The campaign directory is keyed by the protocol version, the
protocol hash and the runner commit, so a campaign can only ever be reopened by an identical
executable and scientific identity. Every attempt gets its own directory that is never
overwritten or reused. A job counts as complete only when its completion marker parses *and*
the validators pass again — the existence of a directory, or even of a marker, is never
enough. An interrupted or corrupted attempt is preserved as evidence and marked
``invalid_or_incomplete``; a retry uses a **new** attempt directory and the **same registered
seed**. Nothing is ever resumed from a partial checkpoint.

**Concurrency.** A lease-based lock with a heartbeat prevents two processes from driving the
same campaign. A stale lease (a disconnected runtime) is detected by its heartbeat age and can
be taken over — the takeover is recorded in the lock file and destroys no evidence.

**What the campaign index may contain** (protocol §11.3, §11.6): status, arm, replicate,
attempt, paths, hashes, duration, memory, selected checkpoint, completeness validation and
provenance. It must never contain a shared score, a shared loss, or a v0.1-versus-v0.2
conclusion, and this module provides no code that could build one.
"""

from __future__ import annotations

import datetime
import json
import os
import socket
import subprocess
import sys
import time
import uuid
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence

from seed_world import online_config as cfg
from seed_world import online_formal as FORMAL
from seed_world import online_run as ORUN

CAMPAIGN_MANIFEST_NAME: str = "campaign_manifest.json"
CAMPAIGN_STATUS_NAME: str = "campaign_status.json"
CAMPAIGN_LOCK_NAME: str = "campaign.lock"
SMOKE_SUBDIR: str = "engineering_smoke"
FORMAL_SUBDIR: str = "formal"
ENVIRONMENT_SUBDIR: str = "environment"

#: A lease is considered stale once its heartbeat is older than this (seconds).
DEFAULT_LEASE_SECONDS: int = 1800

STATUS_PENDING = "pending"
STATUS_COMPLETE = "complete"
STATUS_INVALID = "invalid_or_incomplete"
STATUS_FAILED = "failed"


class CampaignError(RuntimeError):
    """The campaign refused to start, continue, or reopen."""


class CampaignLocked(CampaignError):
    """Another live process holds the campaign lease."""


def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _stamp() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


# ---------------------------------------------------------------------------
# Atomic JSON.
# ---------------------------------------------------------------------------

def write_json_atomic(path: str, obj: Any) -> str:
    """Write JSON via a temporary file plus ``os.replace`` — never a partial file."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = f"{path}.tmp-{os.getpid()}-{uuid.uuid4().hex[:8]}"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, indent=1, sort_keys=True)
        fh.write("\n")
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)
    return path


def read_json(path: str) -> Optional[Dict[str, Any]]:
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


# ---------------------------------------------------------------------------
# The job matrix.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Job:
    """One formal job: exactly one arm and one registered replicate."""

    replicate: int
    arm: str

    @property
    def key(self) -> str:
        return f"replicate-{self.replicate}/{self.arm}"

    def as_record(self) -> Dict[str, Any]:
        return {"replicate": self.replicate, "arm": self.arm, "key": self.key}


def build_matrix(replicates: Sequence[int] = cfg.REPLICATES,
                 arms: Sequence[str] = cfg.ARMS) -> List[Job]:
    """The registered matrix, replicate-major, arms in registered order.

    Asserts uniqueness and the expected count so a configuration slip cannot silently
    shrink or duplicate the campaign.
    """
    jobs = [Job(replicate=int(r), arm=a) for r in replicates for a in arms]
    keys = [j.key for j in jobs]
    if len(set(keys)) != len(keys):
        raise CampaignError(f"duplicate jobs in the matrix: {keys}")
    expected = len(replicates) * len(arms)
    if len(jobs) != expected:
        raise CampaignError(f"matrix has {len(jobs)} jobs, expected {expected}")
    return jobs


# ---------------------------------------------------------------------------
# Campaign identity and directory.
# ---------------------------------------------------------------------------

def campaign_identity(runner_commit: str, *, encoder_param_sha256: Optional[str] = None
                      ) -> Dict[str, Any]:
    """The identity a campaign directory is bound to. Incompatible identities never merge."""
    from seed_world.encoder_guard import COMMITTED_ENCODER_PARAM_SHA256
    return {
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "protocol_sha256": ORUN.registered_protocol_sha256(),
        "runner_commit": runner_commit,
        "encoder_param_sha256": encoder_param_sha256 or COMMITTED_ENCODER_PARAM_SHA256,
    }


def campaign_dir_name(identity: Dict[str, Any]) -> str:
    return (f"{identity['protocol_version']}_{identity['protocol_sha256'][:8]}"
            f"_{identity['runner_commit'][:7]}")


def default_campaign_dir(drive_root: str, identity: Dict[str, Any]) -> str:
    return os.path.join(drive_root, "formal_campaign", campaign_dir_name(identity))


def attempt_dir(campaign_dir: str, job: Job, attempt: int, stamp: Optional[str] = None) -> str:
    return os.path.join(campaign_dir, FORMAL_SUBDIR, f"replicate-{job.replicate}", job.arm,
                        f"attempt-{attempt:03d}_{stamp or _stamp()}")


def existing_attempts(campaign_dir: str, job: Job) -> List[str]:
    base = os.path.join(campaign_dir, FORMAL_SUBDIR, f"replicate-{job.replicate}", job.arm)
    if not os.path.isdir(base):
        return []
    return sorted(os.path.join(base, d) for d in os.listdir(base)
                  if d.startswith("attempt-") and os.path.isdir(os.path.join(base, d)))


def next_attempt_number(campaign_dir: str, job: Job) -> int:
    return len(existing_attempts(campaign_dir, job)) + 1


# ---------------------------------------------------------------------------
# The lease lock.
# ---------------------------------------------------------------------------

class CampaignLock:
    """A lease with a heartbeat. Takes over a stale lease without destroying evidence."""

    def __init__(self, campaign_dir: str, *, lease_seconds: int = DEFAULT_LEASE_SECONDS,
                 owner: Optional[str] = None):
        self.path = os.path.join(campaign_dir, CAMPAIGN_LOCK_NAME)
        self.lease_seconds = int(lease_seconds)
        self.owner = owner or f"{socket.gethostname()}:{os.getpid()}:{uuid.uuid4().hex[:8]}"
        self._held = False

    # -- inspection ------------------------------------------------------------
    def read(self) -> Optional[Dict[str, Any]]:
        return read_json(self.path)

    def age_seconds(self, now: Optional[float] = None) -> Optional[float]:
        rec = self.read()
        if not rec:
            return None
        try:
            beat = datetime.datetime.fromisoformat(rec["heartbeat"])
        except (KeyError, ValueError):
            return None
        now_dt = datetime.datetime.now(datetime.timezone.utc) if now is None else \
            datetime.datetime.fromtimestamp(now, datetime.timezone.utc)
        return (now_dt - beat).total_seconds()

    def is_stale(self) -> bool:
        age = self.age_seconds()
        return age is None or age > self.lease_seconds

    # -- lifecycle -------------------------------------------------------------
    def acquire(self, *, takeover_stale: bool = True) -> Dict[str, Any]:
        rec = self.read()
        if rec and rec.get("state") == "held":
            if not self.is_stale():
                raise CampaignLocked(
                    f"campaign is locked by {rec.get('owner')} "
                    f"(heartbeat {self.age_seconds():.0f}s ago, lease {self.lease_seconds}s); "
                    "refusing to run two campaigns over the same directory")
            if not takeover_stale:
                raise CampaignLocked(f"stale lease held by {rec.get('owner')}")
        payload = {
            "state": "held",
            "owner": self.owner,
            "acquired": _utc_now(),
            "heartbeat": _utc_now(),
            "lease_seconds": self.lease_seconds,
            "took_over_from": (rec or {}).get("owner") if rec else None,
            "takeover_reason": ("stale lease" if rec and rec.get("state") == "held" else None),
            "previous_lease": rec,          # evidence is carried forward, never deleted
        }
        write_json_atomic(self.path, payload)
        self._held = True
        return payload

    def heartbeat(self) -> None:
        if not self._held:
            return
        rec = self.read() or {}
        rec.update({"state": "held", "owner": self.owner, "heartbeat": _utc_now()})
        write_json_atomic(self.path, rec)

    def release(self, state: str = "released") -> None:
        if not self._held:
            return
        rec = self.read() or {}
        rec.update({"state": state, "owner": self.owner, "released": _utc_now(),
                    "heartbeat": _utc_now()})
        write_json_atomic(self.path, rec)
        self._held = False

    def __enter__(self) -> "CampaignLock":
        self.acquire()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.release("released" if exc is None else "released_after_error")


# ---------------------------------------------------------------------------
# Opening a campaign.
# ---------------------------------------------------------------------------

def open_campaign(campaign_dir: str, identity: Dict[str, Any]) -> Dict[str, Any]:
    """Create the campaign manifest, or verify an existing one is the same campaign."""
    os.makedirs(campaign_dir, exist_ok=True)
    os.makedirs(os.path.join(campaign_dir, SMOKE_SUBDIR), exist_ok=True)
    os.makedirs(os.path.join(campaign_dir, FORMAL_SUBDIR), exist_ok=True)
    os.makedirs(os.path.join(campaign_dir, ENVIRONMENT_SUBDIR), exist_ok=True)

    path = os.path.join(campaign_dir, CAMPAIGN_MANIFEST_NAME)
    jobs = [j.as_record() for j in build_matrix()]
    existing = read_json(path)
    if existing is not None:
        prior = existing.get("identity", {})
        mismatched = {k: (prior.get(k), v) for k, v in identity.items() if prior.get(k) != v}
        if mismatched:
            raise CampaignError(
                "this directory holds a different campaign; refusing to merge incompatible "
                f"identities: {mismatched}")
        return existing

    manifest = {
        "schema": "online_campaign_manifest",
        "schema_version": "online-campaign-1.0",
        "identity": identity,
        "created": _utc_now(),
        "matrix": jobs,
        "n_jobs": len(jobs),
        "order_policy": ("replicate-major, arms in registered order; deterministic and "
                         "fixed for the life of the campaign"),
        "registered_settings": cfg.registered_settings(),
        "boundaries": {
            "no_cross_version_score": True,
            "no_shared_competence_coordinate": True,
            "no_early_stopping": True,
            "confirmatory_payload_opened": False,
            "smoke_is_never_a_formal_record": True,
        },
    }
    write_json_atomic(path, manifest)
    return manifest


# ---------------------------------------------------------------------------
# Scanning: what is done, what is pending, what is broken.
# ---------------------------------------------------------------------------

def scan_job(campaign_dir: str, job: Job) -> Dict[str, Any]:
    """Classify every attempt of one job. Revalidates apparently complete attempts."""
    attempts: List[Dict[str, Any]] = []
    complete_attempt: Optional[Dict[str, Any]] = None
    for path in existing_attempts(campaign_dir, job):
        verdict = FORMAL.job_is_complete(path, job.arm, job.replicate)
        rec = {
            "path": path,
            "attempt": os.path.basename(path),
            "status": STATUS_COMPLETE if verdict["complete"] else STATUS_INVALID,
            "reason": verdict["reason"],
        }
        if verdict["complete"]:
            marker = verdict["marker"]
            rec.update({
                "selected_step": marker.get("selected_step"),
                "selection_boundary_censored": marker.get("selection_boundary_censored"),
                "checkpoint_sha256": marker.get("checkpoint_sha256"),
                "wall_clock_seconds": marker.get("wall_clock_seconds"),
                "experiment_manifest_sha256": marker.get("experiment_manifest_sha256"),
                "encoder_param_sha256": marker.get("encoder_param_sha256"),
                "runner_commit": marker.get("runner_commit"),
            })
            complete_attempt = rec
        attempts.append(rec)
    return {
        **job.as_record(),
        "status": STATUS_COMPLETE if complete_attempt else
                  (STATUS_INVALID if attempts else STATUS_PENDING),
        "n_attempts": len(attempts),
        "attempts": attempts,
        "complete_attempt": complete_attempt,
    }


def scan_campaign(campaign_dir: str) -> Dict[str, Any]:
    """Full durable state: every job, every attempt, and what remains."""
    jobs = build_matrix()
    records = [scan_job(campaign_dir, j) for j in jobs]
    complete = [r for r in records if r["status"] == STATUS_COMPLETE]
    pending = [r for r in records if r["status"] != STATUS_COMPLETE]
    return {
        "schema": "online_campaign_status",
        "schema_version": "online-campaign-status-1.0",
        "updated": _utc_now(),
        "campaign_dir": campaign_dir,
        "n_jobs": len(records),
        "n_complete": len(complete),
        "n_pending": len(pending),
        "campaign_complete": not pending,
        "jobs": records,
        "pending_keys": [r["key"] for r in pending],
        "note": ("operational status only; it carries no shared score, no shared loss, and "
                 "no cross-version conclusion"),
    }


def save_status(campaign_dir: str, status: Dict[str, Any], **extra) -> str:
    payload = dict(status)
    payload.update(extra)
    return write_json_atomic(os.path.join(campaign_dir, CAMPAIGN_STATUS_NAME), payload)


# ---------------------------------------------------------------------------
# The default job runner: one independent subprocess per formal job.
# ---------------------------------------------------------------------------

def build_formal_argv(job: Job, out_dir: str, confirm: str, protocol_sha256: str,
                      *, runner: Optional[str] = None,
                      python: Optional[str] = None) -> List[str]:
    """The exact argv for one formal job. No flag can alter a scientific parameter."""
    runner = runner or os.path.join(ORUN._V0_2_ROOT, "tools", "run_online_bridge.py")
    return [python or sys.executable, runner, "formal",
            "--arm", job.arm,
            "--replicate", str(job.replicate),
            "--out-dir", out_dir,
            "--confirm", confirm,
            "--protocol-sha256", protocol_sha256]


def subprocess_job_runner(job: Job, out_dir: str, confirm: str, protocol_sha256: str,
                          *, log_path: Optional[str] = None,
                          cwd: Optional[str] = None,
                          on_line: Optional[Callable[[str], None]] = None) -> Dict[str, Any]:
    """Run one formal job in its **own process**, isolating memory and failures.

    Streams stdout to ``on_line`` (live display) and to ``log_path`` simultaneously.
    """
    argv = build_formal_argv(job, out_dir, confirm, protocol_sha256)
    t0 = time.time()
    log = open(log_path, "w", encoding="utf-8", newline="\n") if log_path else None
    try:
        proc = subprocess.Popen(argv, cwd=cwd or ORUN._V0_2_ROOT, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, bufsize=1)
        for line in proc.stdout:
            if on_line:
                on_line(line)
            if log:
                log.write(line)
                log.flush()
        proc.wait()
        code = proc.returncode
    finally:
        if log:
            log.close()
    return {"exit_code": code, "seconds": round(time.time() - t0, 3),
            "argv": argv, "log": log_path}


# ---------------------------------------------------------------------------
# The campaign.
# ---------------------------------------------------------------------------

def run_campaign(campaign_dir: str, *, confirm: str, protocol_sha256: str,
                 runner_commit: str,
                 job_runner: Callable[..., Dict[str, Any]] = subprocess_job_runner,
                 lease_seconds: int = DEFAULT_LEASE_SECONDS,
                 takeover_stale: bool = True,
                 on_line: Optional[Callable[[str], None]] = None,
                 encoder_param_sha256: Optional[str] = None) -> Dict[str, Any]:
    """Drive every pending job to completion, or stop at the first failure.

    Complete, revalidated jobs are skipped. Attempts are never reused. Nothing resumes from a
    partial checkpoint. No confirmation is requested between jobs.
    """
    # The same guard the single job applies, checked ONCE at campaign level and BEFORE any
    # material effect: an unauthorized campaign must not create a directory, a manifest, a
    # lock, or an attempt — let alone spawn a job that would only be refused downstream.
    ORUN.guard_formal(ORUN.RunConfig(mode=cfg.MODE_FORMAL), confirm=confirm,
                      protocol_sha256=protocol_sha256)

    identity = campaign_identity(runner_commit, encoder_param_sha256=encoder_param_sha256)
    manifest = open_campaign(campaign_dir, identity)
    lock = CampaignLock(campaign_dir, lease_seconds=lease_seconds)
    emit = on_line or (lambda line: print(line, end=""))

    with lock:
        status = scan_campaign(campaign_dir)
        save_status(campaign_dir, status, campaign_state="running",
                    manifest_identity=manifest["identity"])

        if status["campaign_complete"]:
            emit(f"[campaign] all {status['n_jobs']} jobs are complete and revalidated; "
                 "nothing to run\n")
            save_status(campaign_dir, status, campaign_state="complete",
                        manifest_identity=manifest["identity"])
            return status

        for job in build_matrix():
            record = next(r for r in status["jobs"] if r["key"] == job.key)
            if record["status"] == STATUS_COMPLETE:
                emit(f"[campaign] skip {job.key}: complete and revalidated\n")
                continue
            if record["n_attempts"]:
                emit(f"[campaign] {job.key}: {record['n_attempts']} earlier attempt(s) "
                     "preserved as evidence and marked invalid_or_incomplete; starting a new "
                     "attempt directory with the same registered seed\n")

            number = next_attempt_number(campaign_dir, job)
            out_dir = attempt_dir(campaign_dir, job, number)
            os.makedirs(out_dir, exist_ok=False)
            log_path = os.path.join(os.path.dirname(out_dir),
                                    f"{os.path.basename(out_dir)}.stdout.log")

            emit(f"\n[campaign] === {job.key} attempt {number} ===\n")
            lock.heartbeat()
            outcome = job_runner(job, out_dir, confirm, protocol_sha256,
                                 log_path=log_path, on_line=emit)
            lock.heartbeat()

            verdict = FORMAL.job_is_complete(out_dir, job.arm, job.replicate)
            status = scan_campaign(campaign_dir)

            if outcome.get("exit_code") != 0 or not verdict["complete"]:
                save_status(campaign_dir, status, campaign_state=STATUS_FAILED,
                            manifest_identity=manifest["identity"],
                            failure={"job": job.as_record(), "attempt_dir": out_dir,
                                     "exit_code": outcome.get("exit_code"),
                                     "reason": verdict.get("reason", ""),
                                     "log": log_path, "at": _utc_now(),
                                     "policy": ("all artifacts are preserved; subsequent jobs "
                                                "do not start; the experiment is not adapted "
                                                "to make it pass")})
                raise CampaignError(
                    f"{job.key} failed (exit {outcome.get('exit_code')}): "
                    f"{verdict.get('reason', '')}. Artifacts preserved at {out_dir}. "
                    "Subsequent jobs were not started.")

            save_status(campaign_dir, status, campaign_state="running",
                        manifest_identity=manifest["identity"])
            emit(f"[campaign] {job.key} complete in {outcome.get('seconds')}s "
                 f"-> {out_dir}\n")

        status = scan_campaign(campaign_dir)
        save_status(campaign_dir, status,
                    campaign_state="complete" if status["campaign_complete"] else "running",
                    manifest_identity=manifest["identity"])
        return status


def summary_table(status: Dict[str, Any]) -> str:
    """A plain operational table of all ten jobs. No metric is aggregated across arms."""
    rows = [f"{'job':28s} {'status':22s} {'att':>3s} {'sel':>5s} {'cens':>5s} "
            f"{'seconds':>9s}  checkpoint",
            "-" * 100]
    for r in status["jobs"]:
        c = r.get("complete_attempt") or {}
        rows.append(
            f"{r['key']:28s} {r['status']:22s} {r['n_attempts']:>3d} "
            f"{str(c.get('selected_step', '-')):>5s} "
            f"{str(c.get('selection_boundary_censored', '-')):>5s} "
            f"{str(c.get('wall_clock_seconds', '-')):>9s}  "
            f"{str(c.get('checkpoint_sha256', '-'))[:16]}")
    rows.append("-" * 100)
    rows.append(f"complete {status['n_complete']}/{status['n_jobs']}  "
                f"pending {status['n_pending']}")
    rows.append("Within-package facts only: no shared loss, no cross-version score, no "
                "competence comparison.")
    return "\n".join(rows)


__all__ = [
    "CAMPAIGN_MANIFEST_NAME", "CAMPAIGN_STATUS_NAME", "CAMPAIGN_LOCK_NAME",
    "SMOKE_SUBDIR", "FORMAL_SUBDIR", "ENVIRONMENT_SUBDIR", "DEFAULT_LEASE_SECONDS",
    "STATUS_PENDING", "STATUS_COMPLETE", "STATUS_INVALID", "STATUS_FAILED",
    "CampaignError", "CampaignLocked", "write_json_atomic", "read_json",
    "Job", "build_matrix", "campaign_identity", "campaign_dir_name", "default_campaign_dir",
    "attempt_dir", "existing_attempts", "next_attempt_number", "CampaignLock",
    "open_campaign", "scan_job", "scan_campaign", "save_status",
    "build_formal_argv", "subprocess_job_runner", "run_campaign", "summary_table",
]
