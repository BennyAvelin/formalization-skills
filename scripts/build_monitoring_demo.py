#!/usr/bin/env python3
"""Build a local monitoring example from invented campaign records."""
import argparse
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills/campaign-status-page"


def build(out):
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("choose an empty output directory")
    with tempfile.TemporaryDirectory(prefix="campaign-example-") as tmp:
        repo = Path(tmp)
        graph = repo / "campaign/graph/GRAPH.tsv"
        graph.parent.mkdir(parents=True)
        work = repo / "campaign/work"
        work.mkdir()
        nodes = [
            ("std:identity", "Foundations", "DIRECT", "", "", "A standard identity"),
            ("lem:sum", "Foundations", "LANDED", "std:identity", "", "A sum identity"),
            ("lem:bound", "Core", "LANDED", "lem:sum", "", "A useful bound"),
            ("lem:rewrite", "Core", "OPEN", "lem:sum", "", "Rewrite the expression"),
            ("lem:step", "Main", "OPEN", "lem:rewrite;lem:bound", "", "The main estimate"),
            ("lem:alternative", "Main", "OPEN", "lem:bound", "", "An alternative argument"),
            ("thm:main", "Main", "OPEN", "lem:bound", "lem:step;lem:alternative", "The final theorem"),
            ("input:reference", "Foundations", "ASSUMED", "", "", "A cited input to inspect"),
            ("lem:next", "Core", "OPEN", "lem:bound", "", "A ready task"),
        ]
        cols = ["node_id", "area", "status", "depends_on", "routes", "title", "lean_target",
                "statement_source", "source_hypotheses", "source_conclusion"]
        with graph.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=cols, delimiter="\t")
            writer.writeheader()
            for nid, area, status, deps, routes, title in nodes:
                writer.writerow(dict(node_id=nid, area=area, status=status, depends_on=deps,
                                     routes=routes, title=title, lean_target="∀ n : Nat, n + 0 = n",
                                     source_hypotheses="n is a natural number",
                                     source_conclusion="Adding zero leaves n unchanged"))
        for task, minutes in [("lem:rewrite", 47), ("lem:alternative/review", 19)]:
            d = work / task
            d.mkdir(parents=True)
            f = d / "run.sh"
            f.write_text("# Synthetic running-worker marker; never executed.\n")
            import os
            os.utime(f, (time.time() - minutes * 60,) * 2)
        (work / "loop.events").write_text(
            "12:00 Review accepted for the bound\n12:10 Started the rewriting lemma\n12:15 Waiting for a decision on the alternative proof\n")
        for area, status in [("Foundations", "DONE"), ("Core", "DONE"), ("Main", "PARTIAL")]:
            d = work / ("plan." + area)
            d.mkdir()
            (d / "STATUS.json").write_text(json.dumps({"status": status}))
        subprocess.run([sys.executable, str(SKILL / "scripts/export_status.py"), str(out / "status.json"),
                        "--repo", str(repo), "--landing-prefixes", "", "--lean-root", "",
                        "--input-note", "Synthetic campaign for demonstration"], check=True)
        subprocess.run([sys.executable, str(SKILL / "scripts/export_statements.py"), str(out / "statements.json"),
                        "--graph", str(graph), "--source-root", str(repo)], check=True)
    questions = [{"id": "decision-1", "asked_at": "2026-01-01T12:00:00Z",
                  "question": "Which proof should we try next?",
                  "context": "The graph has a short direct route and a route using an existing lemma.",
                  "options": ["Use the existing lemma", "Try the direct proof"],
                  "status": "open", "answer": "", "answered_at": ""}]
    (out / "questions.json").write_text(json.dumps(questions, indent=2) + "\n")
    data = {"status": json.loads((out / "status.json").read_text()),
            "statements": json.loads((out / "statements.json").read_text()), "questions": questions}
    # Escape a closing HTML tag if text is ever embedded in an HTML wrapper.
    (out / "demo-data.js").write_text("window.demoCampaign = " + json.dumps(data).replace("<", "\\u003c") + ";\n")
    shutil.copyfile(SKILL / "assets/local/index.html", out / "index.html")
    return out / "index.html"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(build(args.out))
