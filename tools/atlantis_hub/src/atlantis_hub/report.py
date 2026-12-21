"""Sweep log (sweep.jsonl) -> a markdown report."""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path


def write(jsonl, out_md, extra: dict) -> None:
    """extra: title, intro (markdown), sections (list of markdown blocks, added at the end)."""
    lines = [json.loads(x) for x in Path(jsonl).read_text(encoding="utf-8").splitlines() if x.strip()]
    latest = {}   # a later run of the same element replaces the earlier result
    for r in lines:
        if "result" in r:
            latest.pop((r["screen"], r["element"], r["kind"]), None)
            latest[(r["screen"], r["element"], r["kind"])] = r
    recs = list(latest.values())
    stops = [r["stopped"] for r in lines if "stopped" in r]
    per = defaultdict(Counter)
    names = {}
    for r in recs:
        per[r["screen"]][r["result"]] += 1
        names[r["screen"]] = r.get("screen_name", "")
    tot = Counter(r["result"] for r in recs)

    out = [f"# {extra.get('title', 'Sweep report')}", ""]
    if extra.get("intro"):
        out += [extra["intro"], ""]
    out += [f"**Total: {tot['pass']} pass, {tot['fail']} fail, {tot['skip']} skip**", ""]
    if stops:
        out += [f"Stopped early: {'; '.join(stops)}.", ""]
    out += ["| Screen | Pass | Fail | Skip |", "|---|---|---|---|"]
    out += [f"| {s} {names[s]} | {c['pass']} | {c['fail']} | {c['skip']} |" for s, c in sorted(per.items())]
    fails = [r for r in recs if r["result"] == "fail"]
    out += ["", f"## Failures ({len(fails)})", ""]
    for r in fails:
        out.append(f"- Screen {r['screen']} {r.get('screen_name', '')}, element #{r['element']} {r['kind']}, "
                   f"`{r['tag'] or '-'}` {r['address']}: {r['detail']}")
        if r.get("shot"):
            out.append(f"  ![{Path(r['shot']).stem}]({r['shot']})")
    if not fails:
        out.append("None.")
    skips = Counter(r["detail"] for r in recs if r["result"] == "skip")
    out += ["", f"## Skipped ({sum(skips.values())})", ""]
    out += [f"- {n} x {d}" for d, n in skips.most_common()] or ["None."]
    for sec in extra.get("sections", []):
        out += ["", sec]
    Path(out_md).write_text("\n".join(out) + "\n", encoding="utf-8")
