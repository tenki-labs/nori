# NORI v2.2: contemporary reference, NORI-X and anglicism measures

v2.2 is additive. The v2.1.1 benchmark (prompts, reference, scoring) is
unchanged, and v2.1.1 scores stay comparable. Every v2.2 number is reported
next to the old one, never in its place.

## What is new

| Part | What it measures | Files |
|---|---|---|
| Contemporary baseline | The five NORI axes against present-day native prose (2025–2026), not only Wikipedia and literature | `data/contemporary/`, `scripts/02_crawl_regjeringen.py`, `scripts/01_build_contemporary.py`, `10_compute_baseline.py --contemporary`, `30_score.py --contemporary` |
| NORI-X | 25 more prompts per written standard in contemporary registers, scored exactly like NORI | `configs/prompts_ext.yaml`, `configs/prompts_ext_nn.yaml` |
| NORI-A | Preference for the native over the anglicized variant in minimal pairs (log-probability) | `configs/nori_a_nb.yaml` (150 pairs), `configs/nori_a_nn.yaml` (60 pairs), `scripts/40_nori_a.py` |
| Anglicism density | English loanwords, calques, English orthography and English word order per 1,000 words of generated text, against native prose | `scripts/anglicisms.py`, `scripts/41_anglicisms.py` |
| OpenAI-compatible runner | Generates NORI outputs through any `/v1/chat/completions` server (vLLM, llama.cpp, hosted APIs) | `scripts/22_run_openai.py` |

## Contemporary baseline

The v2.1 reference has two parts. Wikipedia is encyclopaedic, and the
Gutenberg part dates from 1886 to 1920. A model that writes good 2026
Norwegian is measured partly against the wrong target. v2.2 adds 904k words of
government prose from 2025 and 2026 (see [data card](../data/contemporary/README.md)).

The contemporary baseline is **Wikipedia plus the contemporary corpus**, and
Gutenberg is left out. It is written to
`results/baseline_native_contemporary[_nn].json`.

Score against it with `30_score.py --contemporary`, which writes a separate
scorecard. Use `--card NAME` so that the leaderboard scorecard is never
overwritten.

```bash
python scripts/02_crawl_regjeringen.py --out data/raw/regjeringen.jsonl \
    --urls data/contemporary/urls_nb.txt data/contemporary/urls_nn.txt
python scripts/01_build_contemporary.py data/raw/regjeringen.jsonl
python scripts/10_compute_baseline.py --contemporary --lang nb
python scripts/10_compute_baseline.py --contemporary --lang nn
python scripts/30_score.py --lang nb --contemporary --card nb_contemporary
```

## NORI-X: extension prompts

There are 25 prompts per written standard. They use the same length target
and decoding as the standard set (greedy, 512 new tokens) and are scored with
the same formula. The five registers are:

- `nx`: news reports;
- `of`: public-sector information;
- `em`: everyday digital writing (e-mail, messages, posts);
- `sk`: commentary on 2025–2026 topics;
- `af`: anglicism traps, meaning topics where English loanwords and calques come easily (tech, marketing, gaming, the workplace).

Outputs go to `data/outputs_ext/` and `data/outputs_ext_nn/` and are reported
as **NORI-X**. They are never merged into the NORI number.

```bash
python scripts/22_run_openai.py --lang nb --model-id MY_MODEL --base-url http://127.0.0.1:8000/v1 \
    --served-model MY_MODEL --prompts configs/prompts_ext.yaml --out-root data/outputs_ext
python scripts/30_score.py --lang nb --outputs-dir data/outputs_ext --card ext_nb
```

## NORI-A: anglicism minimal pairs

Each item is a pair of sentences that differ only in one English
interference. NORI-A has five categories:

| Category | nb | nn | Example (native / anglicized) |
|---|---:|---:|---|
| loan | 40 | 15 | *Fristen for å søke …* / *Deadlinen for å søke …* |
| calque | 40 | 15 | *Når det gjelder økonomien …* / *Når det kommer til økonomien …* |
| order | 25 | 10 | *Jeg vet at han ikke kommer …* / *Jeg vet at han kommer ikke …* |
| ortho | 25 | 10 | *Olas bil …* / *Ola's bil …* |
| compound | 20 | 10 | *sykepleiere i hjemmetjenesten* / *syke pleiere i hjemme tjenesten* |

A model passes an item when it gives the native sentence the higher total
log-probability, as in BLiMP's forced choice. **NORI-A** is the share of items
passed, from 0 to 100, overall and per category. The script also reports the
per-token mean rule as a diagnostic.

NORI-A needs log-probabilities. `40_nori_a.py` reads them from an
OpenAI-compatible `/v1/completions` endpoint with `echo=true, logprobs=0`
(vLLM supports this).

The pairs were written for NORI (CC-BY-4.0). The anglicized sentence is always
one a Norwegian writer could plausibly produce. Usages that are now
established in Norwegian are left out on purpose.

## Anglicism density

`anglicisms.py` counts the following in running text, per 1,000 words:

- English loanwords that have an established Norwegian equivalent (inflected forms included);
- calques (weighted: borderline ones such as *i forhold til* count 0.5);
- English orthography: apostrophe genitive, capitalized weekdays and months mid-sentence, “curly” quotes, decimal point, thousands comma, *Mr./Mrs.*;
- English word order in subordinate clauses (subordinator + subject + finite verb + sentence adverb).

`41_anglicisms.py` reports each model next to the native references
(Wikipedia, and contemporary when present). It gives a 0–1 score:
`1 / (1 + excess / tolerance)` with tolerance 1.0 per 1,000 words, where
excess is the rate above native.

This is a diagnostic. It is not part of the NORI score.

## Example (Inkling-2-Mini, reasoning effort none, greedy)

| | v2.1.1 baseline | v2.2 contemporary baseline |
|---|---:|---:|
| NORI (nb) | 40.1 | 48.9 |
| NORI-NN | 45.6 | 47.2 |
| NORI-X (nb) | 43.0 | 52.9 |
| NORI-X (nn) | 48.9 | 50.0 |

On the same model, NORI-A is 87.3 (nb) and 86.7 (nn). Anglicism density is
0.75 per 1,000 words, against 0.73 in native prose.

For this model on NB, the rise against the contemporary baseline comes mostly
from levelling (utjevning, 0.38 → 0.79) and partly from explicitation
(0.13 → 0.20). Normalization barely moves (0.20 → 0.21), and simplification
drops slightly (0.56 → 0.52).
