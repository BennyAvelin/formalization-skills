#!/usr/bin/env python3
"""Export the human-readable statement of every proof-graph node as JSON.

Usage: statements_export.py [options] OUT.json

For each row of the graph TSV writes one row
  {node_id, title, kind, source, tex, tex_from, hypotheses, quantifiers,
   conclusion, lean, lean_file}
into {"rows": [...], "meta": [...]} (atomically). `tex` is the LaTeX cited by
the statement-source column (`path#label@La-Lb`, path relative to --source-root),
trimmed to the theorem-like environment it contains and capped at --tex-cap
bytes. A row whose source is not a file citation but another node id (a helper
of that node) gets tex "" and tex_from = that node id, so the page can show the
parent's statement without duplicating it. `lean` is the target column (the
exact declaration the node must prove), capped at --lean-cap bytes.
Reads source files inside the selected source root only.
Use --graph and the column options for a different campaign layout.
"""
import argparse
import csv
import json
import os
import re
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))

ENVS = ("theorem", "proposition", "lemma", "corollary", "definition", "assumption",
        "claim", "remark", "equation", "equation*", "align", "align*", "gather", "gather*",
        "multline", "multline*", "enumerate", "itemize")
THM_ENVS = ENVS[:8]
SRC_RE = re.compile(r"^([^#@]+?)(?:#([^@]*))?(?:@L(\d+)(?:-L(\d+))?)?$")


def strip_comments(line):
    out, i = [], 0
    while i < len(line):
        c = line[i]
        if c == "\\" and i + 1 < len(line):
            out.append(line[i:i + 2]); i += 2; continue
        if c == "%":
            break
        out.append(c); i += 1
    return "".join(out).rstrip()


def trim(text, label):
    """Keep the theorem-like environment holding `label` (or the first one), else the text."""
    def blocks(envs):
        pat = re.compile(r"\\begin\{(" + "|".join(re.escape(e) for e in envs) + r")\}")
        for m in pat.finditer(text):
            end = text.find("\\end{" + m.group(1) + "}", m.end())
            if end >= 0:
                yield text[m.start():end + len("\\end{" + m.group(1) + "}")]
    has = lambda b: bool(label) and ("\\label{" + label + "}") in b
    thm = list(blocks(THM_ENVS))
    for b in thm:
        if has(b):
            return b
    if thm:
        return thm[0]
    for b in blocks(ENVS):
        if has(b):
            return text  # a display inside running text: keep the cited sentence around it
    return text


DEF_RE = re.compile(r"\\(newcommand|renewcommand|providecommand|DeclareMathOperator)(\*?)\s*\{?\\([A-Za-z]+)\}?\s*(?:\[(\d)\])?\s*\{")
DEFAULT_MACROS = {"\\fint": "\\mathop{\u2a0d}\\nolimits", "\\eqsim": "\\mathrel{\u2242}"}


def braced(text, i):
    """Text of the brace group whose '{' is at text[i-1]; returns (body, end index) or (None, i)."""
    depth, j = 1, i
    while j < len(text):
        c = text[j]
        if c == "\\":
            j += 2; continue
        depth += (c == "{") - (c == "}")
        if depth == 0:
            return text[i:j], j + 1
        j += 1
    return None, i


def preamble_macros(texts):
    """Macro map {"\\R": "\\mathbb R", ...} from the sources' \\newcommand and \\DeclareMathOperator lines."""
    out = {}
    for text in texts:
        for m in DEF_RE.finditer(text):
            body, _ = braced(text, m.end())
            name = "\\" + m.group(3)
            if body is None or name in out or m.group(3) == "refname":
                continue
            if m.group(1) == "DeclareMathOperator":
                body = "\\operatorname" + m.group(2) + "{" + body + "}"
            out[name] = body
    return out


def cap(s, n):
    b = s.encode("utf-8")
    if len(b) <= n:
        return s, False
    return b[:n].decode("utf-8", "ignore").rstrip() + "\n…", True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    near = os.path.join(os.path.dirname(HERE), "graph", "GRAPH.tsv")
    ap.add_argument("--graph", default=near if os.path.isfile(near) else os.path.join("campaign", "graph", "GRAPH.tsv"),
                    help="graph TSV (default: ../graph/GRAPH.tsv next to this script if present, else "
                         "campaign/graph/GRAPH.tsv under the current directory)")
    ap.add_argument("--source-root", default=None,
                    help="root the statement paths are relative to (default: repository root, i.e. git toplevel above the graph)")
    ap.add_argument("--id-column", default="node_id")
    ap.add_argument("--source-column", default="statement_source")
    ap.add_argument("--title-column", default="title")
    ap.add_argument("--kind-column", default="kind")
    ap.add_argument("--hyp-column", default="source_hypotheses")
    ap.add_argument("--quant-column", default="source_quantifiers")
    ap.add_argument("--concl-column", default="source_conclusion")
    ap.add_argument("--target-column", default="lean_target", help="Lean declaration column ('' for none)")
    ap.add_argument("--file-column", default="owner_files", help="Lean file column ('' for none)")
    ap.add_argument("--tex-cap", type=int, default=4096)
    ap.add_argument("--lean-cap", type=int, default=6144)
    ap.add_argument("--macro", action="append", default=[], metavar="NAME=BODY",
                    help="extra or overriding TeX macro for the page's renderer, e.g. '\\\\R=\\\\mathbb R' (repeatable)")
    ap.add_argument("--include-exporter-source", action="store_true", help="include exporter source in JSON metadata")
    a = ap.parse_args()

    root = a.source_root
    if not root:
        d = os.path.dirname(os.path.abspath(a.graph))
        while d != os.path.dirname(d) and not os.path.exists(os.path.join(d, ".git")):
            d = os.path.dirname(d)
        root = d if os.path.exists(os.path.join(d, ".git")) else os.getcwd()

    root = os.path.realpath(root)
    csv.field_size_limit(10**9)
    with open(a.graph, newline="", encoding="utf-8") as f:
        graph = list(csv.DictReader(f, delimiter="\t"))
    ids = {r.get(a.id_column, "") for r in graph}
    cache = {}
    rows, n_tex, n_parent, n_lean, n_cut = [], 0, 0, 0, 0
    g = lambda r, c: (r.get(c) or "").strip() if c else ""
    for r in graph:
        nid = g(r, a.id_column)
        if not nid:
            continue
        src = g(r, a.source_column)
        tex, tex_from = "", ""
        m = SRC_RE.match(src) if src else None
        path = os.path.join(root, m.group(1)) if m else ""
        if path and os.path.commonpath([root, os.path.realpath(path)]) != root:
            raise ValueError("statement source escapes the selected source root")
        if m and m.group(3) and os.path.isfile(path):
            if path not in cache:
                with open(path, encoding="utf-8", errors="replace") as f:
                    cache[path] = f.read().split("\n")
            lines = cache[path]
            lo = int(m.group(3)); hi = int(m.group(4) or lo)
            body = "\n".join(strip_comments(x) for x in lines[lo - 1:hi])
            label = (m.group(2) or "")
            tex = trim(body, label).strip()
            tex = re.sub(r"\n{3,}", "\n\n", tex)
            tex, cut = cap(tex, a.tex_cap); n_cut += cut
            n_tex += bool(tex)
        elif src in ids and src != nid:
            tex_from = src; n_parent += 1
        elif src:
            base = src.split("#")[0].split("@")[0]
            if base in ids and base != nid:
                tex_from = base; n_parent += 1
        lean = (r.get(a.target_column) or "") if a.target_column else ""
        lean = lean.strip("\n")
        lean, _ = cap(lean, a.lean_cap)
        n_lean += bool(lean.strip())
        rows.append({
            "node_id": nid, "title": g(r, a.title_column), "kind": g(r, a.kind_column),
            "source": src, "tex": tex, "tex_from": tex_from,
            "hypotheses": g(r, a.hyp_column), "quantifiers": g(r, a.quant_column),
            "conclusion": g(r, a.concl_column),
            "lean": lean, "lean_file": g(r, a.file_column),
        })
    macros = preamble_macros("\n".join(v) for v in cache.values())
    for k, v in DEFAULT_MACROS.items():
        if k in macros and ("ooalign" in macros[k] or k not in macros):
            macros[k] = v
        macros.setdefault(k, v)
    for kv in a.macro:
        k, _, v = kv.partition("=")
        macros["\\" + k.lstrip("\\")] = v
    with open(os.path.abspath(__file__), encoding="utf-8") as f:
        code = f.read()
    meta = [
        {"label": "Exported", "value": datetime.now(timezone.utc).isoformat(timespec="seconds")},
        {"label": "Input", "value": "Campaign statements"},
        {"label": "Nodes", "value": str(len(rows))},
        {"label": "With source LaTeX", "value": str(n_tex)},
        {"label": "Helpers pointing at a parent statement", "value": str(n_parent)},
        {"label": "With a Lean target", "value": str(n_lean)},
        {"label": "TeX macros", "value": json.dumps(macros, ensure_ascii=False, sort_keys=True), "type": "code", "lang": "json"},

    ]
    if a.include_exporter_source:
        meta.append({"label": "Exporter", "value": code, "type": "code", "lang": "python"})
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"rows": rows, "meta": meta}, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, a.out)
    print(f"{a.out}: {os.path.getsize(a.out)} bytes; {len(rows)} nodes, tex {n_tex} (capped {n_cut}), "
          f"parent {n_parent}, none {len(rows) - n_tex - n_parent}, lean {n_lean}", file=sys.stderr)


if __name__ == "__main__":
    main()
