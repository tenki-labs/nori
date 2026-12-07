"""NORI v2.2: crawl the contemporary reference source (regjeringen.no).

Collects government articles (press releases, news, speeches, op-eds) published
2025-01-01 or later, in Bokmål and Nynorsk. Text only; photos, tables and
figure captions are not collected. License of the text: NLOD 2.0.

Politeness: the public sitemaps only, one request per second, an honest user
agent, nothing under paths that robots.txt disallows (query strings). Resumable:
URLs already in the output file are skipped.

Output: one JSON record per article (url, date, lang, type, creator, title,
license, source, text), the input format of 01_build_contemporary.py.

Usage:
  exact v2.2 corpus: python scripts/02_crawl_regjeringen.py --out data/raw/regjeringen.jsonl \
                       --urls data/contemporary/urls_nb.txt data/contemporary/urls_nn.txt
  (pages edited after December 2026 can differ; MANIFEST.json holds the v2.2 sha256)
  fresh crawl:       python scripts/02_crawl_regjeringen.py --out data/raw/regjeringen.jsonl [--max 3500]
"""
from __future__ import annotations

import argparse
import html
import json
import random
import re
import time
import urllib.request
from pathlib import Path

SITEMAPS = ("https://www.regjeringen.no/globalassets/sitemap/sitemap1.xml",
            "https://www.regjeringen.no/globalassets/sitemap/sitemap2.xml")
UA = "Mozilla/5.0 (compatible; NORI-contemporary-corpus/0.1; research benchmark)"
MIN_ID = 3060000  # article ids below this predate 2025


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")


def meta(h: str, name: str):
    m = re.search(r'<meta name="%s" content="([^"]*)"' % re.escape(name), h)
    return html.unescape(m.group(1)) if m else None


def block(h: str, cls: str) -> str:
    i = h.find('class="%s"' % cls)
    if i < 0:
        return ""
    i = h.find(">", i) + 1
    depth, j = 1, i
    for m in re.finditer(r"<(/?)div\b", h[i:]):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            j = i + m.start()
            break
    return h[i:j]


def to_text(fragment: str) -> str:
    fragment = re.sub(r"(?is)<(script|style|figure|figcaption|table)\b.*?</\1>", " ", fragment)
    fragment = re.sub(r"(?i)<br\s*/?>", "\n", fragment)
    fragment = re.sub(r"(?i)</(p|h[1-6]|li|blockquote)>", "\n\n", fragment)
    t = html.unescape(re.sub(r"<[^>]+>", " ", fragment))
    t = re.sub(r"[ \t ]+", " ", t)
    t = re.sub(r"\n\s*\n\s*(\n\s*)+", "\n\n", t)
    return "\n".join(l.strip() for l in t.split("\n")).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--max", type=int, default=3500, help="maximum number of pages to fetch")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--urls", nargs="*", default=None,
                    help="fetch exactly these URL lists (the v2.2 corpus) instead of the sitemaps")
    args = ap.parse_args()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    urls = []
    if args.urls:
        for f in args.urls:
            urls += [l.strip() for l in open(f, encoding="utf-8") if l.strip()]
        args.max = max(args.max, len(urls))
    else:
        for sm in SITEMAPS:
            x = fetch(sm)
            time.sleep(1)
            for loc, lm in re.findall(r"<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>", x):
                m = re.search(r"/no/aktuelt/[^/]+/id(\d+)/$", loc)
                if m and int(m.group(1)) >= MIN_ID and lm[:4] >= "2025":
                    urls.append(loc)
        random.seed(args.seed)
        random.shuffle(urls)
    done = set()
    if out.exists():
        done = {json.loads(l)["url"] for l in out.open(encoding="utf-8")}
    print(len(urls), "candidates,", len(done), "already fetched", flush=True)

    n = 0
    with out.open("a", encoding="utf-8") as fo:
        for u in urls:
            if u in done:
                continue
            if n >= args.max:
                break
            n += 1
            try:
                h = fetch(u)
            except Exception as e:  # noqa: BLE001
                print("ERR", u, e, flush=True)
                time.sleep(2)
                continue
            date = meta(h, "DC.Date") or ""
            lang = (meta(h, "DC.Language") or "")[:2]
            if date >= "2025-01-01" and lang in ("nb", "nn"):
                text = (to_text(block(h, "article-ingress")) + "\n\n" + to_text(block(h, "article-body"))).strip()
                rec = {"url": u, "date": date, "lang": lang, "type": meta(h, "DC.Type"),
                       "creator": meta(h, "DC.Creator"), "title": meta(h, "DC.Title"),
                       "license": "NLOD-2.0", "source": "regjeringen.no", "text": text}
                fo.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fo.flush()
            if n % 50 == 0:
                print(n, date, lang, flush=True)
            time.sleep(1)
    print("done,", n, "pages fetched", flush=True)


if __name__ == "__main__":
    main()
