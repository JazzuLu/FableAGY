#!/usr/bin/env python3
"""Antigravity Fable5 findings ledger for review-and-repair gates."""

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

OPEN_STATUSES = {"open"}
BLOCKING_STATUSES = {"open", "blocked"}
TERMINAL_STATUSES = {"resolved", "rejected"}
SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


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


def load_findings() -> dict[str, Any]:
    try:
        data = read_json(FINDINGS_FILE, "findings ledger")
    except FileNotFoundError:
        return {"created": now(), "findings": []}
    data.setdefault("findings", [])
    return data


def save_findings(data: dict[str, Any]) -> None:
    data["updated"] = now()
    write_json(FINDINGS_FILE, data)


def load_goals() -> dict[str, Any] | None:
    try:
        return read_json(GOALS_FILE, "goal plan")
    except FileNotFoundError:
        return None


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


def active_goal_id() -> str:
    goals = load_goals()
    if goals is None:
        return ""
    active = [goal for goal in goals.get("goals", []) if goal.get("status") == "in_progress"]
    if len(active) != 1:
        return ""
    return str(active[0].get("id", ""))


def next_finding_id(findings: list[dict[str, Any]]) -> str:
    max_seen = 0
    for finding in findings:
        match = re.fullmatch(r"F(\d+)", str(finding.get("id", "")))
        if match:
            max_seen = max(max_seen, int(match.group(1)))
    return f"F{max_seen + 1:03d}"


def get_finding(data: dict[str, Any], finding_id: str) -> dict[str, Any]:
    for finding in data["findings"]:
        if finding.get("id") == finding_id:
            return finding
    sys.exit(f"agy-fable5: unknown finding id {finding_id}.")


def require_text(value: str, label: str) -> str:
    text = value.strip()
    if not text:
        sys.exit(f"agy-fable5: {label} must be non-empty.")
    return text


def sort_findings(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(
        findings,
        key=lambda item: (
            SEVERITY_ORDER.get(str(item.get("severity", "medium")), 99),
            str(item.get("id", "")),
        ),
    )


def format_finding(finding: dict[str, Any]) -> str:
    goal = f" goal={finding['goal']}" if finding.get("goal") else ""
    location = f" location={finding['location']}" if finding.get("location") else ""
    return (
        f"{finding['id']} [{finding['status']}] {finding['severity']} "
        f"{finding['title']}{goal}{location}"
    )


def cmd_add(args: argparse.Namespace) -> None:
    data = load_findings()
    finding_id = next_finding_id(data["findings"])
    
    goals_data = load_goals()
    raw_goal = args.goal.strip() if args.goal is not None else active_goal_id()
    goal = normalize_goal_id(raw_goal, goals_data)
    
    title = require_text(args.title, "--title")
    evidence = require_text(args.evidence, "--evidence")

    # Validate that target goal is not complete
    if goals_data and goal:
        target_goal = next((g for g in goals_data.get("goals", []) if g.get("id") == goal), None)
        if target_goal and target_goal.get("status") == "complete":
            sys.exit(f"agy-fable5: goal {goal} is already complete. Reopen it before adding findings.")

    finding = {
        "id": finding_id,
        "goal": goal,
        "title": title,
        "severity": args.severity,
        "source": args.source,
        "status": "open",
        "location": args.location.strip(),
        "evidence": evidence,
        "resolution": "",
        "verify_cmd": "",
        "verify_evidence": "",
        "created": now(),
        "updated": "",
    }
    data["findings"].append(finding)
    save_findings(data)
    append_event(
        "finding_added",
        id=finding_id,
        goal=goal,
        severity=args.severity,
        source=args.source,
        title=finding["title"],
    )
    print(f"agy-fable5: added {finding_id}")
    print(format_finding(finding))


def cmd_list(args: argparse.Namespace) -> None:
    data = load_findings()
    findings = data["findings"]
    if args.status:
        findings = [finding for finding in findings if finding.get("status") == args.status]
    if args.goal:
        goals_data = load_goals()
        goal = normalize_goal_id(args.goal, goals_data)
        goal_upper = goal.upper().strip()
        findings = [finding for finding in findings if str(finding.get("goal", "")).upper().strip() == goal_upper]

    if not findings:
        print("agy-fable5: no findings")
        return

    for finding in sort_findings(findings):
        print(format_finding(finding))
        if args.verbose:
            print(f"  evidence: {finding.get('evidence', '')}")
            if finding.get("resolution"):
                print(f"  resolution: {finding['resolution']}")
            if finding.get("verify_cmd"):
                print(f"  verify_cmd: {finding['verify_cmd']}")
            if finding.get("verify_evidence"):
                print(f"  verify_evidence: {finding['verify_evidence']}")


def cmd_next(args: argparse.Namespace) -> None:
    data = load_findings()
    findings = [finding for finding in data["findings"] if finding.get("status") == "open"]
    if args.goal:
        goals_data = load_goals()
        goal = normalize_goal_id(args.goal, goals_data)
        goal_upper = goal.upper().strip()
        findings = [finding for finding in findings if str(finding.get("goal", "")).upper().strip() == goal_upper]
    if not findings:
        print("agy-fable5: no open findings")
        return

    finding = sort_findings(findings)[0]
    print(f"=== agy-fable5 finding: {finding['id']} {finding['title']}")
    print(f"Severity: {finding['severity']}")
    if finding.get("goal"):
        print(f"Goal: {finding['goal']}")
    if finding.get("location"):
        print(f"Location: {finding['location']}")
    print(f"Evidence: {finding['evidence']}")
    print(
        f"On resolution: agy-fable5 findings resolve --id {finding['id']} "
        '--evidence "<what changed>" --verify-evidence "<verification>"'
    )


def cmd_resolve(args: argparse.Namespace) -> None:
    data = load_findings()
    finding = get_finding(data, args.id)
    if finding["status"] not in {"open", "blocked"}:
        sys.exit(f"agy-fable5: {args.id} is {finding['status']}; reopen it first.")

    evidence = require_text(args.evidence, "--evidence")
    verify_evidence = require_text(args.verify_evidence, "--verify-evidence")
    finding["status"] = "resolved"
    finding["resolution"] = evidence
    finding["verify_cmd"] = args.verify_cmd.strip()
    finding["verify_evidence"] = verify_evidence
    finding["updated"] = now()
    save_findings(data)
    append_event(
        "finding_resolved",
        id=args.id,
        goal=finding.get("goal", ""),
        verify_cmd=finding["verify_cmd"],
        verify_evidence=finding["verify_evidence"],
    )
    print(f"agy-fable5: {args.id} -> resolved")


def cmd_reject(args: argparse.Namespace) -> None:
    data = load_findings()
    finding = get_finding(data, args.id)
    if finding["status"] in TERMINAL_STATUSES:
        sys.exit(f"agy-fable5: {args.id} is already {finding['status']}.")

    reason = require_text(args.reason, "--reason")
    finding["status"] = "rejected"
    finding["resolution"] = reason
    finding["updated"] = now()
    save_findings(data)
    append_event("finding_rejected", id=args.id, goal=finding.get("goal", ""), reason=reason)
    print(f"agy-fable5: {args.id} -> rejected")


def cmd_block(args: argparse.Namespace) -> None:
    data = load_findings()
    finding = get_finding(data, args.id)
    if finding["status"] in TERMINAL_STATUSES:
        sys.exit(f"agy-fable5: {args.id} is already {finding['status']}.")

    reason = require_text(args.reason, "--reason")
    finding["status"] = "blocked"
    finding["resolution"] = reason
    finding["updated"] = now()
    save_findings(data)
    append_event("finding_blocked", id=args.id, goal=finding.get("goal", ""), reason=reason)
    print(f"agy-fable5: {args.id} -> blocked")


def cmd_reopen(args: argparse.Namespace) -> None:
    data = load_findings()
    finding = get_finding(data, args.id)
    previous_status = finding["status"]
    finding["status"] = "open"
    finding["resolution"] = ""
    finding["verify_cmd"] = ""
    finding["verify_evidence"] = ""
    finding["updated"] = now()
    save_findings(data)
    append_event("finding_reopened", id=args.id, previous_status=previous_status)
    print(f"agy-fable5: {args.id} reopened from {previous_status}")


def cmd_gate(args: argparse.Namespace) -> None:
    data = load_findings()
    blocking_statuses = OPEN_STATUSES if args.allow_blocked else BLOCKING_STATUSES
    blocking_severities = {"low", "medium", "high", "critical"} if args.strict else {"medium", "high", "critical"}
    
    goals_data = load_goals()
    goal = normalize_goal_id(args.goal, goals_data) if args.goal else ""
    goal_upper = goal.upper().strip() if goal else ""
    
    blockers = []
    warnings = []
    for finding in data["findings"]:
        f_goal_upper = str(finding.get("goal", "")).upper().strip()
        if finding.get("status") in blocking_statuses and (not goal or f_goal_upper == goal_upper):
            sev = finding.get("severity", "medium").lower()
            if sev in blocking_severities:
                blockers.append(finding)
            else:
                warnings.append(finding)
                
    blockers = sort_findings(blockers)
    warnings = sort_findings(warnings)
    
    if warnings:
        print(f"agy-fable5: warnings; {len(warnings)} non-blocking findings remain:")
        for finding in warnings:
            print(f"  [warning] {format_finding(finding)}")
            
    if blockers:
        print(f"agy-fable5: findings gate failed; {len(blockers)} blocking findings remain")
        for finding in blockers:
            print(f"  {format_finding(finding)}")
        sys.exit(1)

    scope = f" for {goal}" if goal else ""
    print(f"agy-fable5: findings gate passed{scope}")


def cmd_status(_: argparse.Namespace) -> None:
    data = load_findings()
    counts = {
        status: sum(1 for finding in data["findings"] if finding.get("status") == status)
        for status in ["open", "blocked", "resolved", "rejected"]
    }
    summary = ", ".join(f"{count} {status}" for status, count in counts.items() if count)
    if not summary:
        summary = "0 findings"
    print(f"agy-fable5: {summary}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="agy-fable5 findings")
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add")
    add.add_argument("--title", required=True)
    add.add_argument("--evidence", required=True)
    add.add_argument("--severity", choices=["low", "medium", "high", "critical"], default="medium")
    add.add_argument(
        "--source",
        choices=["main", "subagent", "test", "user", "review", "command"],
        default="main",
    )
    add.add_argument("--goal", default=None)
    add.add_argument("--location", default="")

    list_cmd = sub.add_parser("list")
    list_cmd.add_argument("--status", choices=["open", "blocked", "resolved", "rejected"])
    list_cmd.add_argument("--goal", default="")
    list_cmd.add_argument("--verbose", action="store_true")

    next_cmd = sub.add_parser("next")
    next_cmd.add_argument("--goal", default="")

    resolve = sub.add_parser("resolve")
    resolve.add_argument("--id", required=True)
    resolve.add_argument("--evidence", required=True)
    resolve.add_argument("--verify-evidence", required=True)
    resolve.add_argument("--verify-cmd", dest="verify_cmd", default="")

    reject = sub.add_parser("reject")
    reject.add_argument("--id", required=True)
    reject.add_argument("--reason", required=True)

    block = sub.add_parser("block")
    block.add_argument("--id", required=True)
    block.add_argument("--reason", required=True)

    reopen = sub.add_parser("reopen")
    reopen.add_argument("--id", required=True)

    gate = sub.add_parser("gate")
    gate.add_argument("--goal", default="")
    gate.add_argument("--allow-blocked", action="store_true")
    gate.add_argument("--strict", action="store_true", help="Fail gate even on low severity findings.")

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
        "add": cmd_add,
        "list": cmd_list,
        "next": cmd_next,
        "resolve": cmd_resolve,
        "reject": cmd_reject,
        "block": cmd_block,
        "reopen": cmd_reopen,
        "gate": cmd_gate,
        "status": cmd_status,
    }

    STATE_DIR.mkdir(exist_ok=True)
    lock_path = STATE_DIR / "fable5.lock"
    run_with_lock(lock_path, handlers[args.command], args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
