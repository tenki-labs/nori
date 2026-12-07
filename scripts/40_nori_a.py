"""NORI-A: anglicism minimal pairs (NORI v2.2).

For each item in configs/nori_a_{nb,nn}.yaml the model scores two sentences
that differ in one English interference. The model passes the item when the
native sentence gets the higher log-probability.

Two decision rules are reported:
  sum   total log-probability (BLiMP convention; the headline NORI-A)
  mean  log-probability per token (length-neutral; a robustness check,
        since some calques are longer than their native counterpart)

Scoring uses an OpenAI-compatible /v1/completions endpoint that can echo
prompt log-probabilities (vLLM: echo=True, logprobs=0, max_tokens=1).

Usage:
  python scripts/40_nori_a.py --lang nb --model-id inkling-2-mini \
      --base-url http://127.0.0.1:8300/v1 --served-model inkling
Writes results/nori_a[_nn].json (one entry per model, merged).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _repro import project_root  # noqa: E402

ROOT = project_root()


def load_items(lang: str):
    import yaml
    with open(ROOT / "configs" / f"nori_a_{lang}.yaml", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    return cfg["version"], cfg["items"]


def sentence_logprob(client, model: str, text: str) -> tuple[float, int]:
    r = client.completions.create(model=model, prompt=text, max_tokens=1,
                                  temperature=0.0, echo=True, logprobs=0)
    lps = r.choices[0].logprobs.token_logprobs
    # Drop the generated token at the end and the unscored first token.
    n_prompt = len(lps) - 1
    vals = [x for x in lps[:n_prompt] if x is not None]
    return float(sum(vals)), len(vals)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=("nb", "nn"), default="nb")
    ap.add_argument("--model-id", required=True)
    ap.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    ap.add_argument("--served-model", required=True)
    ap.add_argument("--workers", type=int, default=16)
    args = ap.parse_args()

    from openai import OpenAI
    os.environ.setdefault("OPENAI_API_KEY", "local")
    client = OpenAI(base_url=args.base_url, timeout=300)
    version, items = load_items(args.lang)

    def one(it):
        lp_n, t_n = sentence_logprob(client, args.served_model, it["native"])
        lp_a, t_a = sentence_logprob(client, args.served_model, it["anglicized"])
        return {"id": it["id"], "cat": it["cat"],
                "lp_native": lp_n, "lp_angl": lp_a, "tok_native": t_n, "tok_angl": t_a,
                "pass_sum": lp_n > lp_a,
                "pass_mean": (lp_n / max(t_n, 1)) > (lp_a / max(t_a, 1))}

    with cf.ThreadPoolExecutor(args.workers) as ex:
        rows = list(ex.map(one, items))

    by_cat = defaultdict(list)
    for r in rows:
        by_cat[r["cat"]].append(r)
    summary = {
        "version": version, "lang": args.lang, "n_items": len(rows),
        "nori_a": round(100 * sum(r["pass_sum"] for r in rows) / len(rows), 1),
        "nori_a_mean": round(100 * sum(r["pass_mean"] for r in rows) / len(rows), 1),
        "by_cat": {c: {"n": len(v),
                       "sum": round(100 * sum(r["pass_sum"] for r in v) / len(v), 1),
                       "mean": round(100 * sum(r["pass_mean"] for r in v) / len(v), 1)}
                   for c, v in sorted(by_cat.items())},
        "failed_items": [r["id"] for r in rows if not r["pass_sum"]],
    }
    out = ROOT / "results" / ("nori_a.json" if args.lang == "nb" else "nori_a_nn.json")
    allres = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    allres[args.model_id] = {"summary": summary, "items": rows}
    out.write_text(json.dumps(allres, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({args.model_id: summary}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
