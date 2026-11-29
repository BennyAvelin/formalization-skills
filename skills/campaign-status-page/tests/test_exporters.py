import csv
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
SKILL = ROOT / "skills/campaign-status-page"


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "campaign/graph").mkdir(parents=True)
        (self.root / "campaign/work").mkdir()
        self.graph = self.root / "campaign/graph/GRAPH.tsv"
        self.out = self.root / "status.json"

    def tearDown(self):
        self.tmp.cleanup()

    def write_graph(self, rows):
        with self.graph.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["node_id", "area", "status", "depends_on",
                                                  "routes", "lean_target", "statement_source"],
                                    delimiter="\t")
            writer.writeheader()
            for row in rows:
                writer.writerow(dict(area="Example", lean_target="True", **row))

    def status(self, *extra):
        command = [sys.executable, str(SKILL / "scripts/export_status.py"), str(self.out),
                   "--repo", str(self.root), "--landing-prefixes", "", "--lean-root", "", *extra]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(self.out.read_text())

    def node(self, data, key):
        return next(r for r in data["rows"] if r.get("node_id") == key)

    def test_unknown_dependency_cannot_make_a_node_ready(self):
        self.write_graph([dict(node_id="target", status="OPEN", depends_on="missing")])
        data = self.status()
        self.assertEqual(self.node(data, "target")["deps"], "missing")
        self.assertEqual(self.node(data, "target")["ready"], "no")

    def test_one_completed_route_suffices_and_missing_route_is_retained(self):
        self.write_graph([dict(node_id="route", status="LANDED"),
                          dict(node_id="target", status="OPEN", routes="missing;route")])
        data = self.status()
        self.assertEqual(self.node(data, "target")["routes"], "missing;route")
        self.assertEqual(self.node(data, "target")["ready"], "yes")

    def test_assumptions_are_not_done_by_default(self):
        self.write_graph([dict(node_id="assumption", status="ASSUMED"),
                          dict(node_id="target", status="OPEN", depends_on="assumption")])
        self.assertEqual(self.node(self.status(), "target")["ready"], "no")
        self.assertEqual(self.node(self.status("--done-status", "LANDED,DIRECT,ASSUMED"), "target")["ready"], "yes")

    def test_custom_statuses_export_normalized_display_categories(self):
        self.write_graph([dict(node_id="lib", status="available"),
                          dict(node_id="proved", status="DONE"),
                          dict(node_id="next", status="waiting", depends_on="lib;proved")])
        data = self.status("--landed-status", "DONE", "--direct-status", "available", "--open-status", "waiting")
        self.assertEqual(self.node(data, "lib")["category"], "direct")
        self.assertEqual(self.node(data, "proved")["category"], "landed")
        self.assertEqual(self.node(data, "next")["category"], "open_targeted")
        self.assertEqual(self.node(data, "next")["ready"], "yes")

    def test_frontier_stops_at_the_next_section_and_checks_dependencies(self):
        self.write_graph([dict(node_id="ready", status="OPEN"),
                          dict(node_id="blocked", status="OPEN"),
                          dict(node_id="stale", status="OPEN", depends_on="missing")])
        (self.root / "campaign/graph/FRONTIER.md").write_text(
            "## Ready tasks\n### ready\n### stale\n## Blocked tasks\n### blocked\n")
        data = self.status()
        self.assertEqual(self.node(data, "ready")["ready"], "yes")
        self.assertEqual(self.node(data, "blocked")["ready"], "no")
        self.assertEqual(self.node(data, "stale")["ready"], "no")

    def test_selected_folder_cannot_export_parent_repository_history(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        (self.root / "public.txt").write_text("fixture\n")
        subprocess.run(["git", "-C", str(self.root), "add", "public.txt"], check=True)
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=Demo", "-c", "user.email=demo@example.invalid",
                        "commit", "-qm", "prove: OUTER_REPOSITORY_RECORD"], check=True)
        child = self.root / "child"
        (child / "campaign/graph").mkdir(parents=True)
        (child / "campaign/graph/GRAPH.tsv").write_text("node_id\tstatus\nx\tOPEN\n")
        out = child / "status.json"
        result = subprocess.run([sys.executable, str(SKILL / "scripts/export_status.py"),
                                 str(out), "--repo", str(child)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("OUTER_REPOSITORY_RECORD", out.read_text())
        summary = next(r for r in json.loads(out.read_text())["rows"] if r["kind"] == "summary")
        self.assertIsNone(summary["lean_lines"])

    def test_failed_ownership_filter_does_not_release_work(self):
        self.write_graph([dict(node_id="target", status="OPEN")])
        script = self.root / "filter.py"
        script.write_text("raise SystemExit(2)\n")
        data = self.status("--ready-filter", f"{sys.executable} {script}")
        self.assertEqual(self.node(data, "target")["ready"], "no")
        self.assertIn("failed", self.node(data, "target")["hold"])

    def test_local_filter_is_not_autoexecuted_and_metadata_is_minimal(self):
        self.write_graph([dict(node_id="target", status="OPEN")])
        marker = self.root / "executed"
        (self.root / "campaign/work/owner_free.py").write_text(
            f"from pathlib import Path\nPath({str(marker)!r}).touch()\n")
        data = self.status()
        self.assertFalse(marker.exists())
        self.assertNotIn(str(self.root), json.dumps(data))
        self.assertNotIn("import argparse", json.dumps(data))
        self.assertEqual(self.node(data, "target")["ready"], "yes")

    def test_duplicate_ids_are_rejected(self):
        self.write_graph([dict(node_id="x", status="OPEN"), dict(node_id="x", status="OPEN")])
        result = subprocess.run([sys.executable, str(SKILL / "scripts/export_status.py"),
                                 str(self.out), "--repo", str(self.root)], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.out.exists())

    def test_statement_export_reads_only_the_selected_source_root(self):
        with tempfile.TemporaryDirectory() as other:
            secret = Path(other) / "private.tex"
            secret.write_text("NEVER_EXPORT_THIS\n")
            self.write_graph([dict(node_id="x", status="OPEN", statement_source=f"{secret}@L1-L1")])
            result = subprocess.run([sys.executable, str(SKILL / "scripts/export_statements.py"),
                                     str(self.out), "--graph", str(self.graph),
                                     "--source-root", str(self.root)], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("NEVER_EXPORT_THIS", result.stdout + result.stderr)
            self.assertFalse(self.out.exists())

    def test_statements_preserve_the_actual_lean_target_without_embedding_code(self):
        (self.root / "note.tex").write_text("\\begin{lemma}\\label{lem:x}A test statement.\\end{lemma}\n")
        self.write_graph([dict(node_id="x", status="OPEN", statement_source="note.tex#lem:x@L1-L1")])
        result = subprocess.run([sys.executable, str(SKILL / "scripts/export_statements.py"),
                                 str(self.out), "--graph", str(self.graph),
                                 "--source-root", str(self.root)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(self.out.read_text())
        self.assertEqual(data["rows"][0]["lean"], "True")
        self.assertIn("A test statement", data["rows"][0]["tex"])
        self.assertNotIn("import argparse", json.dumps(data))

    def test_demo_uses_synthetic_data_and_refuses_to_overwrite_existing_files(self):
        out = self.root / "demo"
        command = [sys.executable, str(ROOT / "scripts/build_monitoring_demo.py"), "--out", str(out)]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads((out / "status.json").read_text())
        summary = next(r for r in data["rows"] if r["kind"] == "summary")
        self.assertEqual(summary["nodes"], 9)
        self.assertEqual(summary["running"], 2)
        self.assertEqual(summary["ready"], 1)
        self.assertNotIn(str(self.root), (out / "demo-data.js").read_text())
        before = (out / "status.json").read_bytes()
        again = subprocess.run(command, capture_output=True, text=True)
        self.assertNotEqual(again.returncode, 0)
        self.assertEqual((out / "status.json").read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
