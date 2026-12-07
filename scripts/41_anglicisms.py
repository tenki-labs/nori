"""NORI v2.2: anglicism density of model outputs against native text.

Counts loanwords, calques, English orthography and English subordinate-clause
word order per 1000 words (see scripts/anglicisms.py) for every model folder
under an outputs directory, and for the native reference corpora. Reports
the densities and the anglicism score in [0, 1] (1.0 = no more anglicisms
than native text).

This is a diagnostic next to the five NORI axes. It does not enter the NORI
score, so v2.1 scores stay comparable.

Usage:
  python scripts/41_anglicisms.py --lang nb [--outputs-dir data/outputs] [--card std]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _repro import project_root  # noqa: E402
import anglicisms as A  # noqa: E402

ROOT = project_root()


def native_counts(lang: str) -> tuple[A.AnglicismCounts, dict]:
    files = {"nb": ["data/reference/wikipedia_no.jsonl", "data/reference/modern_nb.jsonl",
                    "data/contemporary/contemporary_nb.jsonl"],
             "nn": ["data/reference/wikipedia_nn.jsonl", "data/reference/modern_nn.jsonl",
                    "data/contemporary/contemporary_nn.jsonl"]}[lang]
    per_src = {}
    allc = []
    for f in files:
        p = ROOT / f
        if not p.exists():
            continue
        cs = []
        for line in p.open(encoding="utf-8"):
            try:
                cs.append(A.count(json.loads(line)["text"]))
            except Exception:  # noqa: BLE001
                continue
        m = A.merge(cs)
        per_src[p.stem] = m.as_dict()
        allc.append(m)
    return A.merge(allc), per_src


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=("nb", "nn"), default="nb")
    ap.add_argument("--outputs-dir", default=None)
    ap.add_argument("--card", default="std")
    ap.add_argument("--hits", action="store_true", help="list matched spans per model")
    args = ap.parse_args()
    out_dir = Path(args.outputs_dir) if args.outputs_dir else ROOT / "data" / (
        "outputs" if args.lang == "nb" else "outputs_nn")
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir
    native, per_src = native_counts(args.lang)
    res = {"lang": args.lang, "native": native.as_dict(), "native_by_source": per_src, "models": {}}
    rows = []
    for d in sorted(p for p in out_dir.iterdir() if p.is_dir()):
        cs, hits = [], []
        for f in sorted(d.glob("*.txt")):
            t = f.read_text(encoding="utf-8")
            if "[GENERATION ERROR" in t or len(t) < 50:
                continue
            c = A.count(t, keep_hits=args.hits)
            cs.append(c)
            hits += [(f.stem, k, s) for k, s in c.hits]
        if not cs:
            continue
        m = A.merge(cs)
        sc = A.score(m, native)
        entry = m.as_dict()
        entry["anglicism_score"] = round(sc, 3)
        if args.hits:
            entry["hits"] = hits
        res["models"][d.name] = entry
        rows.append((d.name, entry))
    name = f"anglicisms_{args.lang}_{args.card}"
    (ROOT / "results" / f"{name}.json").write_text(json.dumps(res, indent=2, ensure_ascii=False),
                                                     encoding="utf-8")
    md = [f"# NORI anglicism density ({args.lang}, {args.card})\n",
          f"Native reference: {native.as_dict()['anglicism_per_1k']} per 1000 words "
          f"({native.n_words} words).\n",
          "| Model | anglicisms/1k | loan | calque | ortho | order | score |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    for n, e in rows:
        md.append(f"| {n} | {e['anglicism_per_1k']:.2f} | {e['loan_per_1k']:.2f} | {e['calque_per_1k']:.2f} | "
                  f"{e['ortho_per_1k']:.2f} | {e['order_per_1k']:.2f} | {e['anglicism_score']:.3f} |")
    (ROOT / "results" / f"{name}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
