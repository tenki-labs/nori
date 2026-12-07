"""Generate NORI outputs from any OpenAI-compatible chat endpoint (vLLM, SGLang,
llama.cpp server). Same prompts, system prompts and greedy settings as
20_run_models.py, so the outputs are scored exactly like the HF panel.

Usage:
  python scripts/22_run_openai.py --lang nb --model-id inkling-2-mini \
      --base-url http://127.0.0.1:8000/v1 --served-model inkling \
      [--prompts configs/prompts_ext.yaml] [--chat-template-kwargs '{"reasoning_effort":"none"}']

The key for the endpoint is read from OPENAI_API_KEY (local servers ignore it).
Outputs land in data/outputs[_nn]/<model_id>/<prompt_id>.txt plus meta.json.
Cached outputs are skipped, so an interrupted run resumes.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _repro import project_root  # noqa: E402

ROOT = project_root()

# Same text as SYSTEM_PROMPTS in 20_run_models.py (checked in tests).
SYSTEM_PROMPTS = {
    "nb": ("Du er en dyktig norsk skribent. Svar på norsk bokmål. "
           "Skriv naturlig, idiomatisk norsk i hverdagsregister, ikke "
           "stiv oversettelses-norsk. Unngå tankestreker (—) og "
           "særskriving av sammensatte ord."),
    "nn": ("Du er ein dyktig norsk skribent. Svar på nynorsk. "
           "Skriv naturleg, idiomatisk nynorsk i kvardagsregister, ikkje "
           "stiv omsetjings-norsk. Unngå tankestrekar (—) og "
           "særskriving av samansette ord."),
}


def load_prompts(lang: str, path: str | None):
    import yaml
    if path is None:
        path = ROOT / "configs" / ("prompts.yaml" if lang == "nb" else "prompts_nn.yaml")
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    return cfg["settings"], cfg["prompts"]


def strip_reasoning(txt: str) -> str:
    """Drop a leading think block if the server did not split it out."""
    if "<think>" in txt and "</think>" in txt:
        txt = txt.split("</think>", 1)[1]
    return txt.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=("nb", "nn"), default="nb")
    ap.add_argument("--model-id", required=True, help="leaderboard id / output folder")
    ap.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    ap.add_argument("--served-model", required=True, help="model name on the server")
    ap.add_argument("--prompts", default=None, help="alternative prompt yaml")
    ap.add_argument("--out-root", default=None, help="override output root folder")
    ap.add_argument("--chat-template-kwargs", default=None,
                    help="JSON passed as chat_template_kwargs (e.g. reasoning effort)")
    ap.add_argument("--max-tokens", type=int, default=None,
                    help="override decode.max_new_tokens (default from yaml)")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    from openai import OpenAI
    os.environ.setdefault("OPENAI_API_KEY", "local")
    client = OpenAI(base_url=args.base_url, timeout=900)

    settings, prompts = load_prompts(args.lang, args.prompts)
    dec = settings["decode"]
    max_tokens = args.max_tokens or dec["max_new_tokens"]
    if args.out_root:
        out_root = Path(args.out_root)
    else:
        out_root = ROOT / "data" / ("outputs" if args.lang == "nb" else "outputs_nn")
    out_dir = out_root / args.model_id
    out_dir.mkdir(parents=True, exist_ok=True)
    extra = {"repetition_penalty": dec.get("repetition_penalty", 1.0)}
    if args.chat_template_kwargs:
        extra["chat_template_kwargs"] = json.loads(args.chat_template_kwargs)

    def one(p):
        out_path = out_dir / f"{p['id']}.txt"
        if out_path.exists():
            return p["id"], None, 0.0, "cached"
        msgs = [{"role": "system", "content": SYSTEM_PROMPTS[args.lang]},
                {"role": "user", "content": p["text"]}]
        t0 = time.time()
        try:
            r = client.chat.completions.create(
                model=args.served_model, messages=msgs,
                temperature=0.0 if not dec.get("do_sample") else dec["temperature"],
                top_p=dec.get("top_p", 1.0), max_tokens=max_tokens, seed=42,
                extra_body=extra)
            txt = strip_reasoning(r.choices[0].message.content or "")
            finish = r.choices[0].finish_reason
        except Exception as e:  # noqa: BLE001
            txt, finish = f"[GENERATION ERROR: {type(e).__name__}: {e}]", "error"
        out_path.write_text(txt, encoding="utf-8")
        return p["id"], txt, time.time() - t0, finish

    meta = {"model_id": args.model_id, "served_model": args.served_model,
            "base_url": args.base_url, "lang": args.lang, "settings": settings,
            "max_tokens": max_tokens, "extra_body": extra,
            "prompts_file": str(args.prompts or "default"), "generations": []}
    with cf.ThreadPoolExecutor(args.workers) as ex:
        for pid, txt, el, fin in ex.map(one, prompts):
            n = len(txt) if txt else 0
            print(f"  {pid}: {fin} {n} chars {el:.1f}s", flush=True)
            meta["generations"].append({"prompt_id": pid, "elapsed_s": round(el, 1),
                                        "n_chars": n, "finish": fin})
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False),
                                       encoding="utf-8")
    print(f"done: {out_dir}")


if __name__ == "__main__":
    main()
