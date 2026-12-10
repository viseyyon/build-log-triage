# build-log-triage

**Rank the likely root causes in a CI / firmware build log — in one command, with zero dependencies.**

You paste a failed build log, it tells you *what actually broke* and *what to do about it*, with the exact evidence lines. No install, no config, no account. One file of standard-library Python.

```bash
# from a file
python3 triage.py build.log

# straight off a build
make 2>&1 | python3 triage.py

# machine-readable
python3 triage.py build.log --json
```

Example:

```
build-log-triage  ·  2,184 lines scanned
------------------------------------------------

1. Out of memory / killed  [critical, 1 hit]
   fix: The build host ran out of RAM. Lower parallelism (make -jN), add swap, or split the link step.
   L1803: Killed

2. Linker error  [error, 2 hits]
   fix: A symbol or library is missing or duplicated at link time. Check link order and the -l/-L flags.
   L1771: /usr/bin/ld: cannot find -lssl
```

## What it catches

Out-of-memory, disk-full, linker errors, missing headers/dependencies, compiler errors, test failures, timeouts/hangs, network/download failures, permission errors, and flaky-retry patterns — ranked by severity and how early in the build they appear, because the first real failure is usually the one that matters.

## Why

Most build failures are read by scrolling thousands of lines looking for the first `error:`. That is slow, and in embedded / firmware / RDK pipelines the real cause is often an OOM, a linker issue or a flaky test buried far from the line that finally says "Error 1". This triages it in a second so you fix the cause, not a cascade.

## Install

There is nothing to install. Copy `triage.py` anywhere Python 3 runs. Works on Linux, macOS and in any CI runner.

## Extend it

The signature library is a plain list near the top of `triage.py` — add a regex, a label, a severity and a one-line fix, and it is in. PRs with new signatures (especially embedded/firmware toolchain errors) are welcome.

## License

MIT — use it, fork it, ship it.

---

### This is the free, single-log taste

`build-log-triage` reads one log by its text. The teams we work with run this problem at fleet scale: **automated root-cause analysis across every build and every device**, correlated to the commit that introduced the failure, with a proposed fix — not a regex over one file, but a system that learns your stack.

That is what [**Viseyyon Technologies**](https://viseyyon.in) builds: AI for CI/CD, firmware validation and root-cause analysis in CPE and embedded R&D.

- **Automated RCA at scale** → [viseyyon.in](https://viseyyon.in)
- Have a build problem this tool only scratches? → [get in touch](https://viseyyon.in/#contact)

Built by Viseyyon. If this saved you a scroll, a ⭐ helps other engineers find it.
