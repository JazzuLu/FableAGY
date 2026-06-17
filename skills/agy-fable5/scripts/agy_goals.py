#!/usr/bin/env python3
"""Antigravity Fable5 goal ledger with evidence checkpoints and a final verification gate."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

STATE_DIR = Path(".agy-fable5")
GOALS_FILE = STATE_DIR / "goals.json"
FINDINGS_FILE = STATE_DIR / "findings.json"
LEDGER_FILE = STATE_DIR / "ledger.jsonl"
OPEN_STATUSES = {"pending", "in_progress"}
INCOMPLETE_TERMINAL_STATUSES = {"failed", "blocked"}
BLOCKING_FINDING_STATUSES = {"open", "blocked"}
BLOCKING_SEVERITIES = {"medium", "high", "critical"}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def safe_stamp() -> str:
    return now().replace(":", "").replace("+", "Z")


def read_json(path: Path, label: str) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        sys.exit(
            f"agy-fable5: {label} is not valid JSON "
            f"({path}:{exc.lineno}:{exc.colno}: {exc.msg})."
        )


def write_json(path: Path, data: dict[str, Any]) -> None:
    STATE_DIR.mkdir(exist_ok=True)
    try:
        original_mode = os.stat(path).st_mode & 0o777
    except FileNotFoundError:
        try:
            current_umask = os.umask(0)
            os.umask(current_umask)
            original_mode = 0o666 & ~current_umask
        except Exception:
            original_mode = 0o644

    fd, temp_path = tempfile.mkstemp(dir=STATE_DIR, prefix=path.name + ".tmp")
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.chmod(temp_path, original_mode)
        os.replace(temp_path, path)
    except Exception as exc:
        try:
            os.close(fd)
        except OSError:
            pass
        if os.path.exists(temp_path):
            try:
                os.unlink(temp_path)
            except OSError:
                pass
        raise exc


def append_event(event: str, **fields: Any) -> None:
    STATE_DIR.mkdir(exist_ok=True)
    record = {"ts": now(), "event": event, **fields}
    with LEDGER_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def load_plan() -> dict[str, Any]:
    try:
        return read_json(GOALS_FILE, "goal plan")
    except FileNotFoundError:
        sys.exit("agy-fable5: no goal plan. Run `create` from the repo root first.")


def normalize_goal_id(goal_id: str, goals_data: dict[str, Any] | None) -> str:
    if not goal_id or not goals_data:
        return goal_id
    goal_id_clean = goal_id.strip().upper()
    for goal in goals_data.get("goals", []):
        g_id = goal.get("id", "").upper()
        if g_id == goal_id_clean:
            return str(goal.get("id"))
    match = re.fullmatch(r"(?:GOAL|STORY|G)?\s*(\d+)", goal_id_clean)
    if match:
        val = int(match.group(1))
        for goal in goals_data.get("goals", []):
            match_g = re.search(r"\d+", goal.get("id", "").upper())
            if match_g and int(match_g.group(0)) == val:
                return str(goal.get("id"))
    sys.exit(f"agy-fable5: goal '{goal_id}' does not exist in the active plan.")


def parse_goal(raw: str, index: int) -> dict[str, Any]:
    if "::" not in raw:
        sys.exit(f"agy-fable5: goal {index} must use 'title::objective' format.")
    title, objective = raw.split("::", 1)
    title = title.strip()
    objective = objective.strip()
    if not title or not objective:
        sys.exit(f"agy-fable5: goal {index} needs both title and objective.")
    return {
        "id": f"G{index:03d}",
        "title": title,
        "objective": objective,
        "status": "pending",
        "evidence": "",
        "verify_cmd": "",
        "verify_evidence": "",
    }


def incomplete_terminal_summary(goals: list[dict[str, Any]]) -> str:
    counts = {
        status: sum(1 for goal in goals if goal["status"] == status)
        for status in sorted(INCOMPLETE_TERMINAL_STATUSES)
    }
    return ", ".join(f"{count} {status}" for status, count in counts.items() if count)


def terminal_incomplete_goals(goals: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [goal for goal in goals if goal["status"] in INCOMPLETE_TERMINAL_STATUSES]


def archive_findings_for_force() -> None:
    if not FINDINGS_FILE.exists():
        return
    archive_path = STATE_DIR / f"findings.{safe_stamp()}.archive.json"
    FINDINGS_FILE.replace(archive_path)
    append_event(
        "findings_archived",
        reason="goals_create_force",
        path=str(archive_path),
    )


def blocking_findings(goal_id: str | None = None, strict: bool = False) -> list[dict[str, Any]]:
    if not FINDINGS_FILE.exists():
        return []
    data = read_json(FINDINGS_FILE, "findings ledger")
    blocking_severities = {"low", "medium", "high", "critical"} if strict else {"medium", "high", "critical"}
    return [
        finding
        for finding in data.get("findings", [])
        if finding.get("status") in BLOCKING_FINDING_STATUSES
        and finding.get("severity", "medium").lower() in blocking_severities
        and (goal_id is None or str(finding.get("goal", "")).upper().strip() == str(goal_id).upper().strip())
    ]


def cmd_create(args: argparse.Namespace) -> None:
    if GOALS_FILE.exists() and not args.force:
        sys.exit("agy-fable5: plan already exists. Use `status` or replace it with --force.")
    goals = [parse_goal(raw, index) for index, raw in enumerate(args.goal, 1)]
    if not goals:
        sys.exit("agy-fable5: at least one --goal is required.")
    if args.force:
        archive_findings_for_force()
    plan = {"brief": args.brief, "created": now(), "goals": goals}
    write_json(GOALS_FILE, plan)
    append_event("plan_created", brief=args.brief, count=len(goals))
    print(f"agy-fable5: plan created with {len(goals)} stories")
    for goal in goals:
        print(f"  {goal['id']} {goal['title']}: {goal['objective']}")


def cmd_next(_: argparse.Namespace) -> None:
    plan = load_plan()
    active = [goal for goal in plan["goals"] if goal["status"] == "in_progress"]
    if active:
        goal = active[0]
    else:
        incomplete = terminal_incomplete_goals(plan["goals"])
        if incomplete:
            goal = incomplete[0]
            previous_status = goal["status"]
            goal["status"] = "in_progress"
            write_json(GOALS_FILE, plan)
            append_event(
                "story_reopened",
                id=goal["id"],
                title=goal["title"],
                previous_status=previous_status,
            )
            print(f"Reopened {goal['id']} from {previous_status}.")
        else:
            pending = [goal for goal in plan["goals"] if goal["status"] == "pending"]
            if not pending:
                print("agy-fable5: all stories complete")
                return
            goal = pending[0]
            goal["status"] = "in_progress"
            write_json(GOALS_FILE, plan)
            append_event("story_started", id=goal["id"], title=goal["title"])

    is_final = goal["id"] == plan["goals"][-1]["id"]
    print(f"=== agy-fable5 handoff: {goal['id']} {goal['title']}")
    print(f"Objective: {goal['objective']}")
    print("Rule: work this story only and produce concrete evidence.")
    command = (
        f"agy-fable5 goals checkpoint --id {goal['id']} --status complete "
        '--evidence "<evidence>"'
    )
    if is_final:
        print("Final story: completion requires --verify-cmd and --verify-evidence.")
        command += ' --verify-cmd "<command>" --verify-evidence "<result>"'
    print(f"On completion: {command}")


def cmd_checkpoint(args: argparse.Namespace) -> None:
    plan = load_plan()
    goal_id = normalize_goal_id(args.id, plan)
    goal = next((item for item in plan["goals"] if item["id"] == goal_id), None)
    if goal is None:
        sys.exit(f"agy-fable5: unknown goal id {args.id}.")
    if goal["status"] != "in_progress":
        sys.exit(f"agy-fable5: {goal_id} is {goal['status']}; activate it with `next` first.")

    evidence = args.evidence.strip()
    verify_cmd = args.verify_cmd.strip()
    verify_evidence = args.verify_evidence.strip()
    if args.status == "complete":
        if not evidence:
            sys.exit("agy-fable5: complete checkpoints require non-empty --evidence.")
        
        is_final = goal["id"] == plan["goals"][-1]["id"]
        if is_final:
            if not (verify_cmd and verify_evidence):
                sys.exit("agy-fable5: final story requires --verify-cmd and --verify-evidence.")
            findings = blocking_findings(strict=args.strict)
            if findings:
                ids = ", ".join(str(finding.get("id", "?")) for finding in findings)
                sys.exit(
                    "agy-fable5: final story requires findings gate; "
                    f"{len(findings)} blocking findings remain ({ids})."
                )
        else:
            goal_findings = blocking_findings(goal_id=goal["id"], strict=args.strict)
            if goal_findings:
                ids = ", ".join(str(finding.get("id", "?")) for finding in goal_findings)
                sys.exit(
                    f"agy-fable5: goal {goal['id']} requires findings gate; "
                    f"{len(goal_findings)} blocking findings remain for this goal ({ids})."
                )

    goal["status"] = args.status
    goal["evidence"] = evidence
    goal["verify_cmd"] = verify_cmd
    goal["verify_evidence"] = verify_evidence
    write_json(GOALS_FILE, plan)
    append_event(
        "checkpoint",
        id=goal["id"],
        status=args.status,
        evidence=evidence,
        verify_cmd=verify_cmd,
        verify_evidence=verify_evidence,
    )
    remaining = [item for item in plan["goals"] if item["status"] in OPEN_STATUSES]
    print(f"agy-fable5: {goal['id']} -> {args.status}")
    if terminal_incomplete_goals(plan["goals"]):
        summary = incomplete_terminal_summary(plan["goals"])
        print(f"agy-fable5: plan is not complete; {summary}.")
        if remaining:
            print(f"agy-fable5: {len(remaining)} open stories remain blocked.")
    elif remaining:
        print(f"agy-fable5: {len(remaining)} stories left")
    else:
        print("agy-fable5: all stories complete")


def cmd_status(_: argparse.Namespace) -> None:
    plan = load_plan()
    done = sum(1 for goal in plan["goals"] if goal["status"] == "complete")
    print(f"agy-fable5: {done}/{len(plan['goals'])} complete - {plan['brief']}")
    markers = {
        "complete": "done",
        "in_progress": "active",
        "pending": "pending",
        "failed": "failed",
        "blocked": "blocked",
    }
    for goal in plan["goals"]:
        marker = markers.get(goal["status"], goal["status"])
        print(f"  {goal['id']} [{marker}] {goal['title']}")
        if goal.get("evidence"):
            print(f"    evidence: {goal['evidence']}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="agy-fable5 goals")
    sub = parser.add_subparsers(dest="command", required=True)

    create = sub.add_parser("create")
    create.add_argument("--brief", required=True)
    create.add_argument("--goal", action="append", default=[])
    create.add_argument("--force", action="store_true")

    sub.add_parser("next")

    checkpoint = sub.add_parser("checkpoint")
    checkpoint.add_argument("--id", required=True)
    checkpoint.add_argument("--status", required=True, choices=["complete", "failed", "blocked"])
    checkpoint.add_argument("--evidence", default="")
    checkpoint.add_argument("--verify-cmd", dest="verify_cmd", default="")
    checkpoint.add_argument("--verify-evidence", dest="verify_evidence", default="")
    checkpoint.add_argument("--strict", action="store_true", help="Fail checkpoint even on low severity findings.")

    sub.add_parser("status")
    return parser


def run_with_lock(lock_path: Path, func, *args, **kwargs) -> Any:
    import time
    try:
        import fcntl
    except ImportError:
        try:
            import msvcrt
        except ImportError:
            return func(*args, **kwargs)
        else:
            lock_file = open(lock_path, "a", encoding="utf-8")
            start_time = time.time()
            while True:
                try:
                    msvcrt.locking(lock_file.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    if time.time() - start_time > 5.0:
                        sys.exit("agy-fable5: timeout waiting for database lock. Another agent session might be active.")
                    time.sleep(0.1)
            try:
                return func(*args, **kwargs)
            finally:
                try:
                    lock_file.seek(0)
                    msvcrt.locking(lock_file.fileno(), msvcrt.LK_UNLCK, 1)
                except OSError:
                    pass
                  # Ignore errors on unlock
                lock_file.close()
    else:
        lock_file = open(lock_path, "a", encoding="utf-8")
        start_time = time.time()
        while True:
            try:
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.time() - start_time > 5.0:
                    sys.exit("agy-fable5: timeout waiting for database lock. Another agent session might be active.")
                time.sleep(0.1)
        try:
            return func(*args, **kwargs)
        finally:
            try:
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
            except OSError:
                pass
            lock_file.close()


def main() -> int:
    args = build_parser().parse_args()
    handlers = {
        "create": cmd_create,
        "next": cmd_next,
        "checkpoint": cmd_checkpoint,
        "status": cmd_status,
    }

    STATE_DIR.mkdir(exist_ok=True)
    lock_path = STATE_DIR / "fable5.lock"
    run_with_lock(lock_path, handlers[args.command], args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
