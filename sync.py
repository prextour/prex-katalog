#!/usr/bin/env python3
"""prextour.com sitemap -> data/raw.json (her kalkış = bir kayıt). Gece cron ile çalıştırılır."""
import gzip, json, re, sys, html, time, urllib.request
from datetime import date
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE = "https://www.prextour.com"
OUT = Path(__file__).parent / "data" / "raw.json"
SKIP = Path(__file__).parent / "data" / "skip.json"
UA = {"User-Agent": "Mozilla/5.0 (PrexKatalogSync)", "Accept-Encoding": "gzip"}


def get(url, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                b = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    b = gzip.decompress(b)
                return b.decode("utf8", "replace")
        except Exception:
            time.sleep(1.5 * (i + 1))
    return None


def parse(url):
    h = get(url)
    if not h:
        return None            # indirme hatası
    ld = None
    for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
        try:
            j = json.loads(m)
        except Exception:
            continue
        if j.get("@type") == "Product":
            ld = j
    if not ld:
        return False           # tur sayfası değil
    pm = re.search(r"baseAdult:\s*parseFloat\('([\d.]+)'\)", h)
    dm = re.search(r"dates:\s*(\[\{.*?\}\]),\s*//", h, re.S)
    dates = []
    if dm:
        try:
            dates = [
                {"start": d["start_date"], "end": d.get("trip_end_date") or d["end_date"], "code": d.get("date_code")}
                for d in json.loads(dm.group(1))
            ]
        except Exception:
            pass
    facts = {k.strip(): html.unescape(v.strip()) for k, v in re.findall(
        r'class="td-fact-label">([^<]+)</span>\s*<span class="td-fact-value">([^<]+)', h)}
    og = re.search(r'<meta property="og:title" content="([^"]*)', h)
    places = [html.unescape(p.strip()) for p in re.findall(r'class="td-place-chip"[^>]*>(?:\s*<[^>]+>)*\s*([^<]+)', h)]
    price = float(pm.group(1)) if pm else float(ld["offers"]["price"])
    return {
        "slug": url.rsplit("/", 1)[-1],
        "title": ld["name"],
        "desc": ld.get("description", ""),
        "image": ld.get("image", ""),
        "destination": (ld.get("location") or {}).get("name", "") or facts.get("Varış (tur yeri)", ""),
        "price": price,
        "dates": dates,
        "duration": facts.get("Süre", ""),
        "departure": facts.get("Kalkış noktası", ""),
        "option": facts.get("Seçenek", ""),
        "code": facts.get("Tur Kodu", ""),
        "places": places,
        "metaTitle": html.unescape(og.group(1)).replace(" | PREXTOUR", "") if og else "",
    }


def main():
    """Artımlı: sitemap'te lastmod'u değişmeyen turlar önbellekten gelir. Pazar günü veya --full ile hepsi yenilenir."""
    full = "--full" in sys.argv or date.today().weekday() == 6
    old, skip = {}, {}
    if OUT.exists():
        old = {t["slug"]: t for t in json.loads(OUT.read_text())["tours"]}
    if SKIP.exists() and not full:
        skip = json.loads(SKIP.read_text())          # tur olmayan sayfalar: {slug: lastmod}
    sm = get(BASE + "/sitemap.xml")
    ents = [(u, lm) for u, lm in re.findall(r"<loc>([^<]+)</loc>\s*<lastmod>([^<]*)</lastmod>", sm) if u.rstrip("/") != BASE]
    slug_of = lambda u: u.rsplit("/", 1)[-1]
    todo = [u for u, lm in ents if (full or old.get(slug_of(u), {}).get("lastmod") != lm) and skip.get(slug_of(u)) != lm]
    print(f"{len(ents)} url, {len(todo)} yenilenecek ({'tam' if full else 'artımlı'})", file=sys.stderr)
    lm_of = dict(ents)
    with ThreadPoolExecutor(10) as ex:
        res = list(ex.map(parse, todo))
    failed = [u for u, r in zip(todo, res) if r is None]      # yalnız indirme hataları
    res2 = {u: parse(u) for u in failed}                # bir tur daha, sırayla
    fresh, new_skip = {}, dict(skip)
    for u, r in zip(todo, res):
        r = res2.get(u) if r is None else r
        if r and r["price"] > 0:
            r["lastmod"] = lm_of[u]; fresh[slug_of(u)] = r
    new_skip.update({slug_of(u): lm_of[u] for u, r in zip(todo, res) if r is False})
    tours = []
    for u, lm in ents:
        r = fresh.get(slug_of(u)) or old.get(slug_of(u))   # hata olursa eski kayıt korunur
        if r and r["price"] > 0:
            tours.append(r)
    if old and len(tours) < 0.7 * len(old):
        sys.exit("Çok az tur okundu, önceki veri korunuyor.")
    SKIP.write_text(json.dumps(new_skip))
    OUT.write_text(json.dumps({"generated": time.strftime("%Y-%m-%dT%H:%M:%S"), "tours": tours}, ensure_ascii=False))
    print(f"{len(tours)} tur yazıldı", file=sys.stderr)


if __name__ == "__main__":
    main()
