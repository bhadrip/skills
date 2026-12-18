#!/usr/bin/env python3
"""Run one deadline-bound coordinator turn under a per-campaign POSIX lock."""

import argparse
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys


STATUSES = {"active", "paused", "blocked", "completed"}
TERMINATION_GRACE_SECONDS = 2


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--campaign", type=Path, required=True)
    parser.add_argument("--max-seconds", type=int, required=True)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    if args.max_seconds <= 0:
        parser.error("--max-seconds must be positive")
    if len(args.command) < 2 or args.command[0] != "--":
        parser.error("supply a command after --")
    args.command = args.command[1:]
    return args


def read_state(campaign):
    state = json.loads((campaign / "state.json").read_text(encoding="utf-8"))
    if not isinstance(state, dict) or state.get("status") not in STATUSES:
        raise ValueError("state.json needs a recognized status")
    deadline_text = state.get("deadline")
    if not isinstance(deadline_text, str):
        raise ValueError("state.json needs a deadline with an explicit time zone")
    if deadline_text.endswith("Z"):
        deadline_text = deadline_text[:-1] + "+00:00"
    deadline = datetime.fromisoformat(deadline_text)
    if deadline.tzinfo is None:
        raise ValueError("state.json deadline must have an explicit time zone")
    return state["status"], deadline


def signal_group(process, sig):
    try:
        os.killpg(process.pid, sig)
    except ProcessLookupError:
        pass


def terminate_group(process):
    signal_group(process, signal.SIGTERM)
    try:
        process.wait(timeout=TERMINATION_GRACE_SECONDS)
    except subprocess.TimeoutExpired:
        pass
    finally:
        signal_group(process, signal.SIGKILL)
    process.wait()


def interrupt(_signal, _frame):
    raise KeyboardInterrupt


def run_turn(command, lock, time_limit):
    # The child keeps the lock if the wrapper itself is abruptly killed.
    with subprocess.Popen(
        command,
        stdin=subprocess.DEVNULL,
        start_new_session=True,
        pass_fds=(lock.fileno(),),
    ) as process:
        try:
            result = process.wait(timeout=time_limit)
        except subprocess.TimeoutExpired:
            terminate_group(process)
            print("Coordinator turn timed out.", file=sys.stderr)
            return 124
        except KeyboardInterrupt:
            terminate_group(process)
            print("Coordinator turn interrupted.", file=sys.stderr)
            return 130
    return result if result >= 0 else 128 - result


def main(argv=None):
    args = parse_args(argv)
    try:
        with (args.campaign / ".coordinator.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                print("Another coordinator is active. Skipping this turn.")
                return 0
            status, deadline = read_state(args.campaign)
            if status != "active":
                print(f"Campaign is {status}. Skipping this turn.")
                return 0
            seconds_left = (deadline - datetime.now(timezone.utc)).total_seconds()
            if seconds_left <= 0:
                print("Campaign deadline has passed. Skipping this turn.")
                return 0
            return run_turn(args.command, lock, min(args.max_seconds, seconds_left))
    except (OSError, ValueError, TypeError) as exc:
        print(f"Coordinator could not start: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, interrupt)
    sys.exit(main())
