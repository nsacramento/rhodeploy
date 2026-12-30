"""
Rho — daily check that every data source still works. GitHub runs this each morning
(.github/workflows/source-check.yml) and emails you only if a source fails twice, 10 minutes apart.

By hand:  python source_check.py
The sign-in service isn't checked here, so no Supabase details are needed on GitHub.
"""

import os
import sys
import time

from rho.modules import sources


def run(names=None):
    out = {}
    for name, fn in sources.CHECKS:
        if name == "Sign-in service" or (names is not None and name not in names):
            continue
        try:
            out[name] = (True, fn())
        except Exception as e:
            out[name] = (False, f"{type(e).__name__}: {e}")
    return out


def main():
    rows = run()
    bad = [n for n, (ok, _) in rows.items() if not ok]
    if bad:
        print("First try failed for:", ", ".join(bad), flush=True)
        time.sleep(int(os.environ.get("RETRY_WAIT_S", "600")))
        rows.update(run(bad))
        bad = [n for n in bad if not rows[n][0]]
    lines = [f"| {'Working' if ok else 'PROBLEM'} | {n} | {str(d).replace('|', '/')[:200]} |" for n, (ok, d) in rows.items()]
    report = "\n".join(["## Rho source check", "", f"**{len(bad)} of {len(rows)} sources have a problem: {', '.join(bad)}**" if bad else f"**All {len(rows)} sources are working.**", "", "| | Source | What came back |", "|---|---|---|", *lines])
    print(report)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as fh:
            fh.write(report + "\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
