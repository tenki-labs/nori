# NORI changelog

All notable changes to this benchmark are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project follows
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.2.0] - 2026-12-07

This release is additive. Prompts, reference and scoring are unchanged from
v2.1.1, so **v2.1.1 scores stay comparable**. Everything new is reported
alongside the existing numbers. See [docs/NORI_v2.2.md](docs/NORI_v2.2.md).

### Added
- **Contemporary reference corpus:** regjeringen.no articles from 2025-01 to 2026-12, under NLOD 2.0.
  - Bokmål: 1,430 documents, 760k words. Nynorsk: 308 documents, 144k words.
  - `scripts/02_crawl_regjeringen.py` crawls it (public sitemaps, 1 page/s, `--urls` for an exact refetch), and `scripts/01_build_contemporary.py` cleans it (contact lines, short notices, mixed standard, duplicates).
  - `data/contemporary/` holds the URL lists, MANIFEST with sha256, and a data card. The texts themselves are not committed.
- **Contemporary baseline:** `10_compute_baseline.py --contemporary` builds it from Wikipedia plus the contemporary corpus, and `30_score.py --contemporary` scores against it.
- `30_score.py --outputs-dir` and `--card NAME` let extra scorecards be written without overwriting `scorecard.json`/`.md`.
- **NORI-X:** 25 extension prompts per written standard, in `configs/prompts_ext.yaml` and `configs/prompts_ext_nn.yaml`.
  - Registers: news, public information, everyday digital writing, 2025–2026 commentary, and anglicism traps.
  - Scored like NORI and reported separately.
- **NORI-A:** 150 Bokmål and 60 Nynorsk anglicism minimal pairs, covering loanwords, calques, word order, orthography and compounds.
  - They are scored by log-probability preference in `scripts/40_nori_a.py`.
- **Anglicism density:** `scripts/anglicisms.py` measures it in generated text against native prose, and `scripts/41_anglicisms.py` reports it.
- `scripts/22_run_openai.py`: a generation runner for OpenAI-compatible servers. Same system prompts and greedy decoding as `20_run_models.py`, and a reasoning block is stripped if present.

### Unchanged
- `configs/prompts.yaml`, `configs/prompts_nn.yaml`, the v2.1.1 baselines, `metrics.py` and the NORI formula.

## [2.1.1] - 2026-05-27

Restore the Project Gutenberg supplement to the NB native baseline, with
byte-verified Norwegian-language IDs and a hard content-language assertion
in the acquisition step. v2.1.0 disabled the branch as a safe stop-gap;
v2.1.1 is the proper fix.

### Added
- Eight byte-verified Norwegian-language PG IDs in `GUTENBERG_TEXTS`:
  - 30027 Hamsun, Sult
  - 43724 Hamsun, Markens grøde (Første del)
  - 43725 Hamsun, Markens grøde (Anden del)
  - 13041 Ibsen, Vildanden
  - 16665 Ibsen, Catilina
  - 15669 Ibsen, Fru Inger til Østråt
  - 32245 Undset, Jenny
  - 12844 Wergeland, Den engelske Lods
- `_assert_norwegian()` in `scripts/00_acquire_reference.py`. Runs at acquire
  time on every downloaded PG body. Counts the share of Norwegian function
  words (`er, og, det, paa/på, ikke/ikkje, han, var, til, jeg, eg, ein, ei,
  av, mig, ...`) vs English function words (`the, and, of, to, that, is, ...`)
  in the first 5000 tokens. Refuses to write the JSONL unless the Norwegian
  share is at least 4 percent and at least 4× the English share. Tuned
  against the verified panel (verified margins ranged from 8:1 to 23:1).
- Network-error narrowing in the URL retry loop: the `except` clause now
  catches `(URLError, HTTPError, TimeoutError, ConnectionError)` only, so
  a content-language assertion failure propagates up instead of being
  silently swallowed by the retry handler.

### Changed (native baseline statistics)
The corrected NB baseline now includes 181 Gutenberg chunks (373k words)
alongside 1,500 Wikipedia articles (670k words). Numbers in parentheses are
the v2.1.0 Wikipedia-only values.

  modal particles per 1k words: 3.27 (2.17)
  connectives per 1k words:     4.26 (4.34)
  mean sentence length:         10.63 (11.15)
  std sentence length:          9.95 (10.49)
  em-dash per 10k chars:        0.253 (0.19)
  MTTR-100:                     0.740 (0.742)
  V2 violation rate:            0.272 (0.284)
  compound integrity rate:      0.992 (0.992)

The big mover is modal particles: native Norwegian literary prose uses them
at 12.4 per 1k words (vs 2.17 in Wikipedia), so the combined baseline rises
to 3.27. Borealis 27B emits 3.63/1k, which is now near-native rather than
1.7x overshoot.

### NB leaderboard movement v2.1.0 -> v2.1.1
- Borealis-27B Q4_K_M: 41.2 -> **43.8**
- Borealis-27B Q8_0: 43.5 -> **46.4** (now the highest-scoring Borealis configuration)
- Borealis-4B: 41.8 -> **43.6**
- Borealis-12B: 36.7 -> **39.1**
- gemma-4-e4b-it: 50.0 -> **50.8**
- hugin-2-gemma4-norsk: 45.6 -> **47.5**
- qwen35-4b-norsk-lora: 36.4 -> **46.7** (the Gutenberg-supplemented baseline restores this model's forenkling axis)
- borealis-27b-q2_k: 33.3 -> **34.0**

NN unchanged (NN baseline never included a Gutenberg supplement).

### Migration notes
- Anyone with a v2.1.0 baseline_native.json should regenerate with v2.1.1.
- v2.1.1 NB scores are not directly comparable to v2.1.0 NB scores. NN
  scores carry over unchanged across v2.1.0 and v2.1.1.

### Defence-in-depth followups still tracked
- Modern editorial NB corpus via bokhylla.no research license (would
  complement the Wikipedia + canonical literature baseline with a
  contemporary editorial register slice).
- Norwegian-language editions of Bjørnson, Lie, Kielland (not on PG
  in Norwegian; would need to source from no.wikisource.org or NB
  archives).

## [2.1.0] - 2026-05-26

Critical data-integrity fix. The five Project Gutenberg book IDs hard-coded in
`scripts/00_acquire_reference.py` did not point to Norwegian-language editions
of the named works; they resolved to entirely unrelated English, French, and
Greek texts. Every NORI v2.0.0 NB baseline computed by following the documented
pipeline was therefore ~42 percent non-Norwegian. The relative ordering of
models in the v2.0.0 leaderboard is preserved (every model was scored against
the same biased distribution), but absolute NB scores and the per-axis
interpretive numbers in the v2.0 README are not trustworthy. NN was not
affected: the Gutenberg branch never ran for the NN baseline.

Discovered by Javier de la Rosa (National Library of Norway), 2026-05-26,
while attempting to reproduce the NB baseline locally.

### Fixed (breaking for absolute NB scores)
- **Disabled the Gutenberg branch in `00_acquire_reference.py`** until verified
  Norwegian-language editions are sourced. The hard-coded ID list now resolves
  to actual contents:
  - 33012 -> Carnival by Compton Mackenzie (English)
  - 36205 -> The Murderess by Papadiamantis (Greek)
  - 28208 -> The Gospel Day by Charles Ebert Orr (English)
  - 31881 -> Cours de philosophie positive by Comte (French)
  - 28036 -> Public School Education by Müller (English)
  Either Project Gutenberg reassigned these IDs at some point or they were
  wrong from the v0.1 release. Either way the script now short-circuits with
  an explanatory message; `acquire_gutenberg()` returns an empty manifest and
  the rest of the pipeline runs against Wikipedia-only.
- **NB baseline is now Wikipedia-only** (1,500 articles, 670k words). The
  shipped `results/baseline_native.json` has been regenerated.
- **Re-scored the entire model panel against the corrected baseline.** Headline
  shifts: Borealis-27B Q4_K_M 36.4 -> 41.2, Hugin-2-Gemma4-norsk 40.7 -> 45.6,
  qwen35-4b-norsk-lora 48.1 -> 36.4. The contamination had been systematically
  flattering models that hit the (foreign-language-suppressed) native rates by
  accident.

### Changed (native baseline statistics)
The corrected Wikipedia-only NB baseline. Numbers in parentheses are the
v2.0.0 contaminated values; the contamination biased the baseline downward on
Norwegian-specific features.

  modal particles per 1k words: 2.17 (1.81)
  connectives per 1k words:     4.34 (3.62)
  mean sentence length:         11.15 (9.74)
  em-dash per 10k chars:        0.19 (0.114)
  MTTR-100:                     0.742 (0.720)
  V2 violation rate:            0.284 (0.297)
  compound integrity rate:      0.992 (0.993)

### Migration notes
- Anyone who computed a `baseline_native.json` with v2.0.0 should regenerate
  with v2.1.0. The v2.0.0 file is incompatible with the v2.1.0 score
  interpretation.
- The v2.0.0 README leaderboard rows have been updated in this release. The
  v2.0.0 figures should be considered withdrawn for the NB side. NN figures
  carry over unchanged.
- Submission outputs (`data/outputs/`, `data/outputs_nn/`) do not need to be
  regenerated. Only the baseline and the scorecard change; outputs are
  baseline-independent. Re-run `scripts/30_score.py --lang nb` to refresh
  scorecards.

### Defence-in-depth followups (tracked, not in v2.1.0)
- Source verified Norwegian-language editions for the Gutenberg branch
  (issue #10). Several classics on PG only exist as English translations;
  finding canonical NB or NN editions requires a careful PG search and
  byte-level content verification, not just an ID lookup.
- Add a content-language assertion to the acquisition step that fails loudly
  when a downloaded reference file isn't in the expected language (e.g.
  langdetect on the first 1k bytes against expected lang). Would have caught
  this bug at acquire time.

## [2.0.0] - 2026-05-11

Accuracy and scoring methodology overhaul. **NORI v2 scores are not comparable
to NORI v1.x scores.** The v1.0 leaderboard should be retired. The five-axis
framework is unchanged, but the underlying measurements were silently biased on
short LLM outputs and non-declarative sentences, leading to scoring artifacts
that this release removes.

### Changed (breaking)
- **Forenkling axis now uses MTTR-100, not MTTR-1000** (issue #2). The legacy
  metric fell back to plain TTR on documents under 1000 tokens, which fires on
  essentially every NORI-style 200 to 400 word output. The fallback conflated
  vocabulary diversity with document length, driving the simplification axis
  to artificially near-zero values for short outputs. MTTR-100 is well-defined
  at LLM output lengths and matches the standard window used in stylometry
  literature (Covington and McFall 2010). Tolerance retuned to 0.08.
  `mttr_1000` is retained as a deprecated diagnostic field.
- **V2 violation rate now filters to declarative main clauses only** (issue
  #1). Interrogatives, imperatives, exclamations, and sentence fragments no
  longer count toward the rate. V2 in Norwegian is a property of declarative
  main clauses, and counting non-declaratives as "violations" inflated the
  native baseline (Wiki 31 percent in v1.0 to ~12 percent in v2.0; NN 34
  percent to 17 percent), making the interferens axis reward models for
  producing only formal declarative prose.
- **Compound-integrity detection uses spaCy vocabulary lookup** (issue #6).
  The v1.x implementation flagged adjacent NOUN+NOUN bigrams against a
  hand-curated 30-prefix list, catching an estimated 5 to 10 percent of
  actual särskriving errors. The v2.0 detector checks the concatenation
  W1+W2 against the spaCy `nb_core_news_md` vocabulary (~50k known
  Norwegian word entries) and falls back to an expanded prefix list. This
  detects substantially more compound splits, including those a model
  produces from less common compound stems.

### Added
- `mttr_100` field on `TextMetrics` and `CorpusMetrics`, populated for every
  measurement.
- `--seeds 42,1337,2026` flag on `scripts/30_score.py` (issue #4). When the
  model output tree includes `data/outputs/<model_id>/seed_<N>/` subdirs,
  each seed is scored independently and the headline NORI score is reported
  as mean ± std across seeds. Submitters can opt in by providing multi-seed
  generations; legacy single-seed submissions continue to work unchanged.
- `--baseline-mapping configs/baseline_mapping.yaml` flag on
  `scripts/30_score.py` (issue #5). Maps prompt-id prefix to baseline source
  (wikipedia, gutenberg, or combined) so that each generation is scored
  against the matching register instead of the averaged distribution. The
  shipped example maps editorial/technical/argumentative prompts to the
  Wikipedia baseline and personal/narrative prompts to the Gutenberg
  baseline. Combined-baseline mode remains the default.
- `--human` flag on `scripts/30_score.py` (issue #3). Scores writers placed
  under `data/human_baseline{,_nn}/<author_id>/<prompt_id>.txt` against the
  same native distribution and writes `results/human_baseline{,_nn}.json`.
  Lets users anchor the leaderboard against a native ceiling. The shipped
  release does not include human-written outputs; the scoring path is ready
  for them.
- `tests/` directory with 14 unit tests covering the V2 declarative filter,
  the MTTR-100 metric, and the new vocabulary-backed compound detector.
  `make test` runs the suite without requiring pytest.

### Migration notes
- v1.0 leaderboard rows are deprecated. The README leaderboard has been
  re-scored against the v2.0 baseline. Comparing a v1.x score to a v2.0
  score is meaningless because three of the five axes use different
  measurements.
- The `mttr_1000` field is preserved for diagnostic purposes and continues
  to be populated, but it is no longer consulted by `score()`. External
  tooling that reads `mttr_1000` should migrate to `mttr_100`.

### Deferred (tracked, not in v2.0)
- Round-trip stability axis (issue #7), LLM-as-judge coherence column
  (issue #8), sampling-decode evaluation (issue #9). Tracked for v2.x.

## [1.0.0] - 2026-05-10

First stable release. Adds Nynorsk benchmark (**NORI-NN**) alongside the
Bokmaal benchmark (**NORI**), unified under a `--lang nb|nn` flag.

### Added (NORI v1.0)
- **NORI-NN**: Nynorsk variant of the benchmark. Same five-axis structure,
  with Nynorsk-specific lexicons for modal particles (jo, då, vel, nok,
  altså, sjølvsagt, ...), explicit connectives (av di, difor, dimed,
  soleis, ...), and subordinators (kva, kvifor, jamvel om, sidan, ...).
- Native Nynorsk reference baseline: 1,500 articles from Nynorsk Wikipedia
  (542k words, license CC-BY-SA-4.0).
- 25 standard Nynorsk prompts (`configs/prompts_nn.yaml`), translated from
  the Bokmaal set with care for register parity.
- `--lang nb|nn` flag on all scripts. Default is `nb` for backward
  compatibility with NORI v0.1.
- Separate output paths: `data/outputs/` for nb, `data/outputs_nn/` for nn.
- Separate scorecard files: `results/scorecard{,_nn}.{json,md}`.

### Changed
- `metrics.py` introduces a `LangPack` dataclass with `BOKMAAL` and
  `NYNORSK` instances. The structural metrics (em-dash, V2, compound
  integrity, sentence/word lengths, lexical diversity) remain
  language-agnostic and use the spaCy `nb_core_news_md` parser for both
  languages (no spaCy NN model exists; `nb` parses NN structure adequately
  for our root/constituent identification needs).
- Backwards-compatible aliases: old `MODAL_PARTICLES`, `EXPLICIT_CONNECTIVES`,
  `SUBORDINATORS` constants preserved as Bokmaal defaults.
  `NorskhetsScore` preserved as alias for `NoriScore`.

### NORI v1.0 baseline scorecards (Qwen 2.5 Instruct)

| | NORI (nb) | NORI-NN (nn) |
|---|---:|---:|
| qwen25-1_5b-instruct | 39.7 | 35.5 |
| qwen25-3b-instruct | 34.9 | 23.9 |

Both Qwen models score lower on NN than on NB. The 3B model drops by 11 points
(34.9 to 23.9), the 1.5B by 4 points (39.7 to 35.5). The 3B model's
NN modal-particle rate (0.15/1k) collapses against the native NN rate (2.79/1k),
indicating that the model fails to switch register away from BM defaults
even when prompted in NN.

### Known limitations carried over from v0.1
- V2-violation heuristic over-counts on imperatives, questions, fragments.
- No native-speaker calibration of axis tolerances yet.
- spaCy has no NN parser; we reuse the NB parser for NN structure.

## [0.1.0] - 2026-05-10

Initial public release. Bokmaal-only baseline with five axes and 25 prompts.

### Added
- Five-axis NORI scoring framework based on translation universals (Toury 1995,
  Baker 1996, Mauranen and Kujamaki 2004).
- Native Norwegian reference corpus: 1,500 Wikipedia articles plus five Project
  Gutenberg literary works (1.16M words total).
- Standard prompt set: 25 prompts across 5 registers (editorial, personal,
  technical, argumentative, letter).
- Reproducible pipeline (`make data | baseline | generate | score`).
- Initial leaderboard with Qwen 2.5 1.5B and 3B Instruct.
- Per-prompt and per-axis breakdowns in `results/scorecard.json`.
- Submission protocol via GitHub PR (see CONTRIBUTING.md).
- CI validation workflow that recomputes scores from submitted outputs.

### Known limitations (documented in README)
- V2-violation heuristic over-counts on imperatives, questions, fragments.
- Reference corpus has some translation drift in Wikipedia content.
- No native-speaker calibration of composite tolerances yet.
- Bokmaal only; nynorsk requires separate corpus.

## Planned for 0.2.0
- Filter V2-violation count to declarative main clauses only.
- Add a third reference subset of modern editorial Norwegian.
- Native-speaker calibration of axis tolerances (target n=200 judgments).
- Nynorsk variant (NORI-NN) with separate reference corpus.
