"""NORI v2.2: build the contemporary reference corpus.

Input: a JSONL crawl of regjeringen.no articles (press releases, news,
speeches) published 2025-01-01 or later, one record per article with the
fields url, date, lang, type, title, text, as written by
scripts/02_crawl_regjeringen.py (public sitemaps, one page per second).

Cleaning: calendar entries and very short notices are dropped, and so are
lines with contact details (press contacts, phone numbers, e-mail). The
written standard is checked against the text itself, because the page
language tag is sometimes wrong. Exact duplicates are removed.

Output: data/contemporary/contemporary_{nb,nn}.jsonl, urls_{nb,nn}.txt (to refetch
the exact corpus) and MANIFEST.json. The texts are not committed; the URL lists
and MANIFEST (with sha256) are.
License of the text: NLOD 2.0 (Norwegian Licence for Open Government Data).

Usage: python scripts/01_build_contemporary.py path/to/regjeringen.jsonl
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _repro import project_root  # noqa: E402

ROOT = project_root()
OUT = ROOT / "data" / "contemporary"
KEEP_TYPES = {"Pressemelding", "Nyhet", "Taleartikkel", "Artikkel", "Tale", "Kronikk"}
WORD = re.compile(r"[\wÀ-ɏ]+")
NB = set("ikke jeg hva hvordan være fra bare hele mer mye nå også hvorfor hvem noen disse uten".split())
NN = set("ikkje eg kva korleis vere frå berre heile meir mykje no òg kvifor kven nokon desse utan".split())
CONTACT = re.compile(r"(pressekontakt|telefon|tlf\.|mobil:|\+47|\b\d{3} ?\d{2} ?\d{3}\b|@|e-post:|"
                     r"politisk rådgiv|kommunikasjonsrådgiv|kommunikasjonssjef)", re.I)


def clean(text: str) -> str:
    lines = [l.strip() for l in text.split("\n")]
    lines = [l for l in lines if l and not CONTACT.search(l)]
    return "\n\n".join(lines).strip()


def main():
    src = Path(sys.argv[1])
    OUT.mkdir(parents=True, exist_ok=True)
    seen = set()
    kept = {"nb": [], "nn": []}
    why = Counter()
    for line in src.open(encoding="utf-8"):
        r = json.loads(line)
        if r.get("type") not in KEEP_TYPES:
            why["type"] += 1
            continue
        t = clean(r["text"])
        w = [x.lower() for x in WORD.findall(t)]
        if len(w) < 150:
            why["short"] += 1
            continue
        nb, nn = sum(x in NB for x in w), sum(x in NN for x in w)
        lang = "nn" if nn > nb else "nb"
        if min(nb, nn) / max(nb + nn, 1) > 0.25:
            why["mixed"] += 1
            continue
        h = hashlib.sha1(t.encode()).hexdigest()
        if h in seen:
            why["dup"] += 1
            continue
        seen.add(h)
        kept[lang].append({"id": r["url"].rstrip("/").split("/")[-1], "url": r["url"], "date": r["date"],
                           "type": r["type"], "creator": r.get("creator"), "title": r.get("title"),
                           "license": "NLOD-2.0", "text": t})
        why["kept_" + lang] += 1
    manifest = {"source": "regjeringen.no (sitemap crawl, articles dated 2025-01-01 or later)",
                "license": "NLOD-2.0 (https://data.norge.no/nlod/no/2.0)",
                "types": sorted(KEEP_TYPES), "filter": dict(why)}
    for lang, rows in kept.items():
        rows.sort(key=lambda r: (r["date"], r["id"]))
        with (OUT / f"contemporary_{lang}.jsonl").open("w", encoding="utf-8", newline="\n") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        manifest[lang] = {"n_docs": len(rows),
                          "n_words": sum(len(WORD.findall(r["text"])) for r in rows),
                          "date_range": [rows[0]["date"], rows[-1]["date"]] if rows else None,
                          "sha256": hashlib.sha256((OUT / f"contemporary_{lang}.jsonl").read_bytes()).hexdigest()}
        (OUT / f"urls_{lang}.txt").write_text("".join(r["url"] + "\n" for r in rows), encoding="utf-8",
                                              newline="\n")
    (OUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                                       encoding="utf-8", newline="\n")
    print(json.dumps(manifest, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
