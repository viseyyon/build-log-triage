#!/usr/bin/env python3
"""
build-log-triage — rank the likely root causes in a CI / firmware build log.

Zero dependencies. Reads a log from a file or stdin, scans it against a library of
failure signatures (compiler, linker, out-of-memory, missing dependency, flaky
test, timeout, disk-full, permission, network), and prints a ranked root-cause
summary with the exact evidence lines.

    python3 triage.py build.log
    make 2>&1 | python3 triage.py
    python3 triage.py build.log --json

Made by Viseyyon Technologies (https://viseyyon.in). This is the free, single-log
taste of automated root-cause analysis. The full platform does this across every
build and device in a fleet, correlates failures to the commit that caused them,
and proposes the fix — see the README.
"""
import sys
import re
import json
import argparse

# Each signature: (id, human label, severity 1-3, compiled regex, hint).
# Ordered roughly specific -> general; scoring favours specific, early-stage causes.
SIGNATURES = [
    ("oom", "Out of memory / killed", 3,
     re.compile(r"\b(out of memory|cannot allocate memory|virtual memory exhausted|killed signal 9|oom-killer|std::bad_alloc|Killed\s*$)", re.I),
     "The build host ran out of RAM. Lower parallelism (make -jN), add swap, or split the link step."),
    ("disk", "Disk full", 3,
     re.compile(r"\b(no space left on device|disk quota exceeded|write error: no space)", re.I),
     "The build volume filled up. Clean artifacts/caches or grow the volume."),
    ("linker", "Linker error", 2,
     re.compile(r"(undefined reference to|cannot find -l\w+|multiple definition of|relocation truncated|ld returned \d+ exit|undefined symbol)", re.I),
     "A symbol or library is missing or duplicated at link time. Check link order and the -l/-L flags."),
    ("missing_dep", "Missing header / dependency", 2,
     re.compile(r"(fatal error: .*\.h: No such file|No such file or directory.*\.(h|hpp)|ModuleNotFoundError|cannot find module|package .* is not installed|command not found)", re.I),
     "A required header, module or tool is not present. Install the dependency or fix the include path."),
    ("compile", "Compiler error", 2,
     re.compile(r"(error: |fatal error: |\berror C\d{4}\b|syntax error|expected .* before|undeclared \(first use)", re.I),
     "Source failed to compile. Read the first compiler error; later ones are usually cascades."),
    ("test_fail", "Test failure", 2,
     re.compile(r"(\bFAILED\b|assertion failed|AssertionError|\d+ failing|tests? failed|FAIL:|✗ |✖ )", re.I),
     "A test failed. If it passes on retry it is flaky — quarantine it rather than disabling the suite."),
    ("timeout", "Timeout / hang", 2,
     re.compile(r"(timed out|timeout after|deadline exceeded|no output.*in .*minutes|killing stuck)", re.I),
     "A step exceeded its time budget. Look for a hang or a slow dependency, not just a short limit."),
    ("network", "Network / download failure", 1,
     re.compile(r"(could not resolve host|connection timed out|connection refused|TLS handshake|404 Not Found|failed to fetch|temporary failure in name resolution)", re.I),
     "A download or endpoint failed. Often transient — but a pinned/removed artifact needs a real fix."),
    ("permission", "Permission denied", 1,
     re.compile(r"(permission denied|operation not permitted|EACCES)", re.I),
     "A file or operation was blocked. Check ownership, mode, or that the step should run as this user."),
    ("flaky", "Likely flaky (passed on retry nearby)", 1,
     re.compile(r"(retrying|retry \d+/|attempt \d+ of|flaky)", re.I),
     "Retries in the log suggest nondeterminism. Chasing a flaky failure wastes the most engineer-hours."),
]


def scan(lines):
    hits = {}
    for n, line in enumerate(lines):
        for sig in SIGNATURES:
            sid, label, sev, rx, hint = sig
            if rx.search(line):
                h = hits.setdefault(sid, {"id": sid, "label": label, "severity": sev, "hint": hint, "count": 0, "evidence": []})
                h["count"] += 1
                if len(h["evidence"]) < 3:
                    h["evidence"].append({"line": n + 1, "text": line.strip()[:200]})
    # Score = severity * log(count) weighting, first occurrence as a tiebreak toward earlier causes.
    ranked = sorted(
        hits.values(),
        key=lambda h: (h["severity"] * (1 + min(h["count"], 20) ** 0.5), -h["evidence"][0]["line"]),
        reverse=True,
    )
    return ranked


def main():
    ap = argparse.ArgumentParser(description="Rank the likely root causes in a build/CI log.")
    ap.add_argument("logfile", nargs="?", help="Path to the log file (omit to read stdin).")
    ap.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    ap.add_argument("--top", type=int, default=5, help="How many causes to show (default 5).")
    args = ap.parse_args()

    if args.logfile:
        with open(args.logfile, "r", errors="replace") as f:
            lines = f.readlines()
    else:
        if sys.stdin.isatty():
            ap.error("no log given: pass a file or pipe a log on stdin")
        lines = sys.stdin.readlines()

    ranked = scan(lines)[: args.top]

    if args.json:
        print(json.dumps({"lines_scanned": len(lines), "causes": ranked}, indent=2))
        return 0 if not ranked else 1

    print(f"\nbuild-log-triage  ·  {len(lines)} lines scanned\n" + "-" * 48)
    if not ranked:
        print("No known failure signatures matched. If the build still failed, the")
        print("cause is not in this log's text — check the exit code and earlier steps.")
    else:
        for i, h in enumerate(ranked, 1):
            sev = {3: "critical", 2: "error", 1: "warning"}[h["severity"]]
            print(f"\n{i}. {h['label']}  [{sev}, {h['count']} hit{'s' if h['count'] != 1 else ''}]")
            print(f"   fix: {h['hint']}")
            for ev in h["evidence"]:
                print(f"   L{ev['line']}: {ev['text']}")
    print("\n" + "-" * 48)
    print("Triage one log, by text. Automated RCA across every build and device,")
    print("correlated to the commit that caused it, with a proposed fix:")
    print("  → https://viseyyon.in")
    return 0 if not ranked else 1


if __name__ == "__main__":
    sys.exit(main())
