# Contemporary reference corpus (NORI v2.2)

A second native reference for NORI: Norwegian government writing published
from January 2025 to December 2026, in Bokmål and Nynorsk. It answers the
limitation that the v2.1 reference (Wikipedia and Project Gutenberg) is
encyclopaedic or old, while models are asked to write contemporary prose.

| | Bokmål | Nynorsk |
|---|---:|---:|
| Documents | 1,430 | 308 |
| Words | 760k | 144k |
| Dates | 2025-01-07 to 2026-12-04 | 2025-01-15 to 2026-12-03 |

- **Source:** regjeringen.no, the government's news archive (`/no/aktuelt/`).
  - The types kept are press releases, news items, articles, speeches, speech articles and op-eds (Pressemelding, Nyhet, Artikkel, Tale, Taleartikkel, Kronikk).
  - Calendar entries are dropped.
- **License:** NLOD 2.0 (Norwegian Licence for Open Government Data), <https://data.norge.no/nlod/no/2.0>. Reuse requires attribution: "Contains data under the Norwegian licence for Open Government data (NLOD) distributed by regjeringen.no".
- **Collection:** `scripts/02_crawl_regjeringen.py` collects the text only, with no photos, tables or captions.
  - It reads the public sitemaps only and fetches one page per second with an honest user agent.
  - It never touches paths that robots.txt disallows.
- **Cleaning:** `scripts/01_build_contemporary.py` does the following:
  - drops lines with contact details (press contacts, phone numbers, e-mail addresses);
  - drops documents under 150 words;
  - assigns the written standard from the text itself (the page tag is sometimes wrong) and drops documents that mix the two;
  - drops exact duplicates.
- **What is committed:** `urls_nb.txt`, `urls_nn.txt` and `MANIFEST.json` (counts, filters, sha256 of each JSONL).
  - The texts themselves are not committed, the same as the Wikipedia reference.
  - Run `02_crawl_regjeringen.py --urls data/contemporary/urls_nb.txt data/contemporary/urls_nn.txt`, then `01_build_contemporary.py`, to rebuild them. Pages edited after December 2026 can change the sha256.

**Known biases.** This is official, edited prose. It is formal and has many
compounds and few modal particles. It covers public administration well and
everyday writing poorly. Nynorsk is about a sixth of the corpus, which mirrors
how often ministries use it. For these reasons the contemporary baseline
complements the v2.1 baseline and does not replace it. The two scores are
reported side by side.
