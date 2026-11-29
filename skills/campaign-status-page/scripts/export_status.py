#!/usr/bin/env python3
"""Export a read-only status snapshot of a multi-agent Lean campaign as JSON.

Portable export of graph, worker, event and integration status.
Defaults use the generic campaign/ directory; every source path is configurable.

Usage:
  export_status.py OUT.json [--repo DIR] [--graph TSV] [--work DIR] [--events FILE]
                   [--areas A,B,...] [--area-column COL | --area-from-prefix SEP]
                   [--status-column COL] [--target-column COL]
                   [--landed-status S,...] [--direct-status S,...] [--open-status S,...]
                   [--branch REF] [--landing-prefixes P,...] [--input-note TEXT]
                   [--routes-column COL] [--edges GLOB] [--frontier MD] [--ready-filter CMD]
                   [--done-status S,...] [--lean-root DIR,...]

Writes {"rows": [...], "meta": [...]} where each row has a `kind`
(summary, area, node, task, event, landing). Reads the repository only;
the single file written is OUT.json. Standard library only.
"""
import argparse
import csv
import json
import os
import re
import glob
import shlex
import subprocess
import sys
import time
from datetime import datetime

REVIEW_RE = re.compile(r"^review$")
ROUND_RE = re.compile(r"^round(\d+)$")


def split_list(s):
    return [x.strip() for x in (s or "").split(",") if x.strip()]


def parse_args():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("out", help="output JSON path")
    p.add_argument("--repo", default=".", help="git repository root (default: current directory)")
    p.add_argument("--graph", help="graph TSV (default: REPO/campaign/graph/GRAPH.tsv)")
    p.add_argument("--work", help="work directory with task dirs (default: REPO/campaign/work)")
    p.add_argument("--events", help="events log, one '<time> <text>' per line (default: WORK/loop.events)")
    p.add_argument("--areas", default="auto",
                   help="comma-separated area order, or 'auto' to take areas from the graph in first-seen order "
                        "(default: auto)")
    p.add_argument("--area-column", default="area", help="graph column naming the area (default: area)")
    p.add_argument("--area-from-prefix", metavar="SEP",
                   help="if the graph has no area column, use the node_id prefix before SEP (e.g. '.')")
    p.add_argument("--status-column", default="status")
    p.add_argument("--target-column", default="lean_target",
                   help="column whose non-empty value means the node has a Lean target ('' to disable)")
    p.add_argument("--title-column", default="title")
    p.add_argument("--deps-column", default="depends_on",
                   help="column with ';'-separated node ids the node depends on ('' to disable)")
    p.add_argument("--landed-status", default="LANDED")
    p.add_argument("--direct-status", default="DIRECT")
    p.add_argument("--open-status", default="OPEN")
    p.add_argument("--branch", default="HEAD", help="git ref whose log gives landings (default: HEAD)")
    p.add_argument("--landing-prefixes", default="prove:,plans(,decompose:",
                   help="comma-separated commit-subject prefixes counted as landings")
    p.add_argument("--landings", type=int, default=25, help="number of landings to keep")
    p.add_argument("--event-lines", type=int, default=40, help="number of trailing event lines to keep")
    p.add_argument("--review-model", default="")
    p.add_argument("--prove-model", default="")
    p.add_argument("--input-note", help="text for the meta 'Input' entry")
    p.add_argument("--routes-column", default="routes",
                   help="column with ';'-separated alternative route nodes; one done route suffices ('' to disable)")
    p.add_argument("--edges", default="campaign/plans/*/EDGES*.tsv",
                   help="glob (relative to REPO) of ordering-only edge TSVs with columns consumer, dependency; "
                        "their edges, already merged into the deps column, are exported as `order` ('' to disable)")
    p.add_argument("--frontier",
                   help="Markdown file listing ready nodes as '### <id>' headings under '## Ready tasks' "
                        "(default: REPO/campaign/graph/FRONTIER.md if it exists; '' to compute "
                        "readiness from the graph instead)")
    p.add_argument("--ready-filter",
                   help="command reading candidate ids on stdin and printing the dispatchable ones on stdout, "
                        "'held <id>: <reason>' on stderr (default: disabled; pass an explicit command to enable)")
    p.add_argument("--done-status", default="LANDED,DIRECT",
                   help="statuses that satisfy a dependency when computing readiness (default: LANDED,DIRECT)")
    p.add_argument("--lean-root",
                   help="comma-separated Lean source roots counted for lean_lines/lean_modules (each ROOT.lean and "
                        "ROOT/**/*.lean); default: the lean_lib names in REPO's lakefile, else every tracked *.lean "
                        "outside .lake; '' to disable")
    p.add_argument("--include-exporter-source", action="store_true", help="include this exporter source in JSON metadata")
    a = p.parse_args()
    a.repo = os.path.abspath(a.repo)
    campaign = os.path.join(a.repo, "campaign")
    resolve = lambda path: os.path.abspath(os.path.join(a.repo, path))
    a.graph = resolve(a.graph or os.path.join(campaign, "graph", "GRAPH.tsv"))
    a.work = resolve(a.work or os.path.join(campaign, "work"))
    a.events = resolve(a.events or os.path.join(a.work, "loop.events"))
    if a.frontier is None:
        f = os.path.join(campaign, "graph", "FRONTIER.md")
        a.frontier = f if os.path.isfile(f) else ""
    elif a.frontier:
        a.frontier = resolve(a.frontier)
    if a.ready_filter is None:
        a.ready_filter = ""
    return a


def is_running(d):
    return (os.path.isfile(os.path.join(d, "run.sh"))
            and not os.path.exists(os.path.join(d, "exit")))


def read_nodes(a):
    csv.field_size_limit(10**9)
    rows = []
    with open(a.graph, newline="", encoding="utf-8") as f:
        raw = list(csv.DictReader(f, delimiter="\t"))
    node_ids = [r.get("node_id", "") or "" for r in raw]
    if any(not n.strip() for n in node_ids) or len(set(node_ids)) != len(node_ids):
        raise ValueError("graph node IDs must be nonempty and unique")
    for r in raw:
        nid = r.get("node_id", "") or ""
        deps = [d.strip() for d in (r.get(a.deps_column) or "").split(";")] if a.deps_column else []
        area = r.get(a.area_column)
        if area is None and a.area_from_prefix:
            area = nid.split(a.area_from_prefix, 1)[0]
        tgt = (r.get(a.target_column) or "").strip() if a.target_column else ""
        routes = [d.strip() for d in (r.get(a.routes_column) or "").split(";")] if a.routes_column else []
        rows.append({
            "kind": "node",
            "node_id": nid,
            "area": area or "",
            "status": r.get(a.status_column, "") or "",
            "targeted": "yes" if tgt else "no",
            "title": (r.get(a.title_column) or "")[:120],
            "deps": ";".join(d for d in deps if d),
            "routes": ";".join(d for d in routes if d),
            "running": "no",
        })
    return rows


def task_node(rel):
    """Graph node a worker run belongs to: the task dir's name, without a decomp. prefix."""
    top = rel.split("/")[0]
    if top.startswith("plan."):
        return None
    return top[len("decomp."):] if top.startswith("decomp.") else top


def plan_state(a, area):
    d = os.path.join(a.work, "plan." + area)
    status, rnd, running = "", 1, "no"
    if not os.path.isdir(d):
        return status, rnd, running
    try:
        with open(os.path.join(d, "STATUS.json"), encoding="utf-8") as f:
            status = str(json.load(f).get("status", ""))
    except (OSError, ValueError, AttributeError):
        pass
    newest = None
    for name in os.listdir(d):
        m = ROUND_RE.match(name)
        if m and os.path.isdir(os.path.join(d, name)) and int(m.group(1)) >= rnd:
            rnd, newest = int(m.group(1)), os.path.join(d, name)
    check = [newest if newest else d, os.path.join(d, "review")]
    if any(c and os.path.isdir(c) and is_running(c) for c in check):
        running = "yes"
    return status, rnd, running


def area_order(a, nodes):
    if a.areas and a.areas != "auto":
        return split_list(a.areas)
    seen = []
    for n in nodes:
        if n["area"] and n["area"] not in seen:
            seen.append(n["area"])
    return seen


def read_areas(a, nodes, S):
    out = []
    for ar in area_order(a, nodes):
        ns = [n for n in nodes if n["area"] == ar]
        if not ns:
            continue
        status, rnd, running = plan_state(a, ar)
        out.append({
            "kind": "area", "area": ar, "nodes": len(ns),
            "landed": sum(n["status"] in S["landed"] for n in ns),
            "direct": sum(n["status"] in S["direct"] for n in ns),
            "targeted": sum(n["targeted"] == "yes" for n in ns),
            "open": sum(n["status"] in S["open"] for n in ns),
            "plan_status": status, "plan_round": rnd, "plan_running": running,
        })
    return out


def role_of(rel):
    top = rel.split("/")[0]
    last = rel.split("/")[-1]
    if "/" in rel and REVIEW_RE.match(last):
        return "planreview" if top.startswith("plan.") else "review"
    if top.startswith("plan."):
        return "plan"
    if top.startswith("decomp."):
        return "decompose"
    return "prove"


def read_tasks(a, now):
    out = []
    if not os.path.isdir(a.work):
        return out
    for top in sorted(os.listdir(a.work)):
        td = os.path.join(a.work, top)
        if not os.path.isdir(td):
            continue
        cands = [top]
        for sub in sorted(os.listdir(td)):
            if (ROUND_RE.match(sub) or REVIEW_RE.match(sub)) and os.path.isdir(os.path.join(td, sub)):
                cands.append(top + "/" + sub)
        for rel in cands:
            d = os.path.join(a.work, rel)
            if not is_running(d):
                continue
            role = role_of(rel)
            mins = int((now - os.path.getmtime(os.path.join(d, "run.sh"))) // 60)
            out.append({
                "kind": "task", "task": rel, "role": role, "minutes": mins,
                "model": a.review_model if role in ("review", "planreview", "decompose") else a.prove_model,
            })
    return out


def read_events(a):
    try:
        with open(a.events, encoding="utf-8", errors="replace") as f:
            lines = [l.rstrip("\n") for l in f if l.strip()]
    except OSError:
        return []
    out = []
    for l in lines[-a.event_lines:]:
        t, _, text = l.partition(" ")
        out.append({"kind": "event", "time": t, "text": text})
    return out


def is_repository_root(repo):
    try:
        result = subprocess.run(["git", "-C", repo, "rev-parse", "--show-toplevel"],
                                capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return False
    return os.path.realpath(result.stdout.strip()) == os.path.realpath(repo)


def read_landings(a):
    if not is_repository_root(a.repo):
        return []
    prefixes = tuple(split_list(a.landing_prefixes))
    if not prefixes:
        return []
    try:
        log = subprocess.run(
            ["git", "-C", a.repo, "log", a.branch, "--format=%h%x09%cI%x09%s", "-n", "200"],
            capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return []
    out = []
    for line in log.splitlines():
        parts = line.split("\t", 2)
        if len(parts) != 3:
            continue
        h, t, s = parts
        if s.startswith(prefixes):
            out.append({"kind": "landing", "commit": h, "time": t, "subject": s})
            if len(out) == a.landings:
                break
    return out


def lakefile_libs(repo):
    """lean_lib names declared in repo's lakefile.lean or lakefile.toml (empty if none)."""
    names = []
    try:
        with open(os.path.join(repo, "lakefile.lean"), encoding="utf-8") as f:
            names += re.findall(r"^\s*(?:@\[[^\]]*\]\s*)?lean_lib\s+«?([A-Za-z0-9_.']+)»?", f.read(), re.M)
    except OSError:
        pass
    try:
        with open(os.path.join(repo, "lakefile.toml"), encoding="utf-8") as f:
            for blk in re.split(r"^\s*\[\[", f.read(), flags=re.M)[1:]:
                if blk.startswith("lean_lib]]"):
                    m = re.search(r'^\s*name\s*=\s*"([^"]+)"', blk, re.M)
                    if m:
                        names.append(m.group(1))
    except OSError:
        pass
    return list(dict.fromkeys(names))


def lean_stats(a):
    """(total lines, file count) over git-tracked Lean sources; (None, None) when git fails or disabled."""
    if a.lean_root == "" or not is_repository_root(a.repo):
        return None, None
    roots = split_list(a.lean_root) if a.lean_root is not None else lakefile_libs(a.repo)
    spec = []
    for r in roots:
        r = r.rstrip("/").replace(".", "/") if not r.endswith(".lean") else r[:-5]
        spec += [r + ".lean", r + "/*.lean", r + "/**/*.lean"]
    if not spec:
        spec = ["*.lean", ":(exclude).lake", ":(exclude)**/.lake/**"]
    try:
        out = subprocess.run(["git", "-C", a.repo, "ls-files", "-z", "--"] + spec,
                             capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None, None
    files = sorted({f for f in out.decode("utf-8", "replace").split("\0") if f})
    lines = 0
    for f in files:
        try:
            with open(os.path.join(a.repo, f), "rb") as fh:
                lines += sum(1 for _ in fh)
        except OSError:
            pass
    return lines, len(files)


def ordering_edges(a):
    """consumer -> set of dependencies from the git-tracked edge TSVs matching --edges, read at HEAD."""
    out = {}
    if not a.edges or not is_repository_root(a.repo):
        return out
    paths = sorted(glob.glob(os.path.join(a.repo, a.edges)))
    for p in paths:
        rel = os.path.relpath(p, a.repo)
        r = subprocess.run(["git", "-C", a.repo, "show", "HEAD:" + rel], capture_output=True, text=True)
        if r.returncode:
            continue  # untracked (unreviewed) or git failed: not part of the graph
        for e in csv.DictReader(r.stdout.splitlines(), delimiter="\t"):
            c, d = (e.get("consumer") or "").strip(), (e.get("dependency") or "").strip()
            if c and d:
                out.setdefault(c, set()).add(d)
    return out


def frontier_ready(path):
    """Node ids under '## Ready tasks' in a frontier Markdown file, or None if unreadable."""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return None
    _, sep, rest = text.partition("## Ready tasks")
    return re.findall(r"^### (\S+)\s*$", re.split(r"^#{1,2}\s", rest, maxsplit=1, flags=re.M)[0], re.M) if sep else None


def mark_ready(a, nodes, S):
    """Set node `ready` (yes/no) and, for a node whose dependencies are met but that is still not
    dispatchable, `hold` (reason). Returns the ready count, or None when readiness is unknown.
    Candidates come from --frontier when given (the campaign's own ready list); otherwise a node is a
    candidate when it is open, has a target (if a target column is used), every dep is done and, if it
    has routes, one route is done. A candidate with a task directory in WORK is in flight; the rest go
    through --ready-filter (e.g. owner-file clashes)."""
    by = {n["node_id"]: n for n in nodes}
    done = S["landed"] | S["direct"] | set(split_list(a.done_status))
    eligible = []
    for n in nodes:
        if n["status"] not in S["open"] or (a.target_column and n["targeted"] != "yes"):
            continue
        if any(d not in by or by[d]["status"] not in done for d in n["deps"].split(";") if d):
            continue
        routes = [x for x in n["routes"].split(";") if x]
        if routes and not any(x in by and by[x]["status"] in done for x in routes):
            continue
        eligible.append(n["node_id"])
    if a.frontier:
        front = frontier_ready(a.frontier)
        if front is None:
            return None
        allowed = set(front)
        cands = [x for x in eligible if x in allowed]
    else:
        cands = eligible
    left = []
    for nid in cands:
        if os.path.isdir(os.path.join(a.work, nid)) or by[nid]["running"] == "yes":
            by[nid]["hold"] = "task already started"
        else:
            left.append(nid)
    free = set(left)
    if a.ready_filter and left:
        try:
            r = subprocess.run(shlex.split(a.ready_filter), input="\n".join(left) + "\n",
                               capture_output=True, text=True, timeout=60, cwd=a.repo)
            if r.returncode == 0:
                free = set(r.stdout.split()) & set(left)
                held = dict(m.groups() for m in (re.match(r"held (\S+): (.*)", l) for l in r.stderr.splitlines()) if m)
                for nid in left:
                    if nid not in free:
                        by[nid]["hold"] = "held: " + held.get(nid, "by the ready filter")
            else:
                free = set()
                for nid in left:
                    by[nid]["hold"] = "ready filter failed"
        except (OSError, subprocess.SubprocessError, ValueError):
            free = set()
            for nid in left:
                by[nid]["hold"] = "ready filter unavailable"
    for n in nodes:
        n["ready"] = "yes" if n["node_id"] in free else "no"
    return len(free)


def main():
    a = parse_args()
    S = {"landed": set(split_list(a.landed_status)),
         "direct": set(split_list(a.direct_status)),
         "open": set(split_list(a.open_status))}
    now = time.time()
    nodes = read_nodes(a)
    done = S["landed"] | S["direct"] | set(split_list(a.done_status))
    for n in nodes:
        status = n["status"]
        n["category"] = ("landed" if status in S["landed"] else
                         "direct" if status in S["direct"] else
                         "assumed" if status == "ASSUMED" else
                         "anchor" if status == "ANCHOR" else
                         "open_targeted" if n["targeted"] == "yes" else "open_untargeted")
        n["done"] = "yes" if status in done else "no"
    tasks = read_tasks(a, now)
    active = {task_node(t["task"]) for t in tasks}
    for n in nodes:
        if n["node_id"] in active:
            n["running"] = "yes"
    order = ordering_edges(a)
    for n in nodes:
        o = order.get(n["node_id"], set())
        n["order"] = ";".join(d for d in n["deps"].split(";") if d and d in o)
    ready = mark_ready(a, nodes, S)
    lean_lines, lean_modules = lean_stats(a)
    summary = {
        "kind": "summary", "nodes": len(nodes),
        "landed": sum(n["status"] in S["landed"] for n in nodes),
        "direct": sum(n["status"] in S["direct"] for n in nodes),
        "open": sum(n["status"] in S["open"] for n in nodes),
        "targeted": sum(n["targeted"] == "yes" for n in nodes),
        "running": len(tasks),
        "ready": ready,
        "lean_lines": lean_lines,
        "lean_modules": lean_modules,
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    rows = [summary] + read_areas(a, nodes, S) + nodes + tasks + read_events(a) + read_landings(a)
    meta = [{"label": "Input", "value": a.input_note or "Campaign snapshot"}]
    if a.include_exporter_source:
        with open(os.path.abspath(__file__), encoding="utf-8") as f:
            meta.append({"label": "Exporter", "value": f.read(), "type": "code", "lang": "python"})
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"rows": rows, "meta": meta}, f, ensure_ascii=False)
    os.replace(tmp, a.out)


if __name__ == "__main__":
    main()
