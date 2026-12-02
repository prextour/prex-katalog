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
    # Sitedeki liste kartı ve JSON-LD aynı değeri kullanır (offers.price + priceCurrency); katalog da BUNU gösterir.
    # baseAdult sayfanın taban fiyatıdır, kartla aynı olmayabilir (tarih/kampanya) ve para birimi sembolle gelir.
    off = ld.get("offers") or {}
    if isinstance(off, list): off = off[0] if off else {}
    base = float(pm.group(1)) if pm else 0.0
    try: price = float(off.get("price") or 0)
    except Exception: price = 0.0
    cur = (off.get("priceCurrency") or "").upper()
    if not cur:
        sm_ = re.search(r"currency:\s*'([^']*)'", h); cur = {"€": "EUR", "$": "USD", "£": "GBP", "₺": "TRY"}.get(sm_.group(1) if sm_ else "", "EUR")
    if price <= 0: price = base
    return {
        "slug": url.rsplit("/", 1)[-1],
        "title": ld["name"],
        "desc": ld.get("description", ""),
        "image": ld.get("image", ""),
        "destination": (ld.get("location") or {}).get("name", "") or facts.get("Varış (tur yeri)", ""),
        "price": round(price, 2), "cur": cur, "base": base,
        "dates": dates,
        "duration": facts.get("Süre", ""),
        "departure": facts.get("Kalkış noktası", ""),
        "option": facts.get("Seçenek", ""),
        "code": facts.get("Tur Kodu", ""),
        "places": places,
        "metaTitle": html.unescape(og.group(1)).replace(" | PREXTOUR", "") if og else "",
    }


def fetch_rates(tours=()):
    """Liste kartlarından TL kuru çıkarır: {'EUR': x, 'USD': y} (1 birim kaç TL). Sıralama/filtre için; gösterilen fiyatı etkilemez."""
    import statistics
    r = {}
    for path in ("/yurt-disi-turlari/egzotik-turlar", "/yurt-disi-turlari/avrupa-turlari", "/yurt-disi-turlari"):
        h = get(BASE + path) or ""
        for p, tr, c in re.findall(r'data-price="([\d.]+)"\s+data-price-try="([\d.]+)"\s+data-price-currency="(\w+)"', h):
            if float(p) > 0: r.setdefault(c.upper(), []).append(float(tr) / float(p))
    rates = {c: round(statistics.median(v), 4) for c, v in r.items() if v}
    # listede görünmeyen para birimleri: TRY = 1; diğerleri o birimdeki bir turun sayfasındaki "≈ N ₺" ipucundan
    for c in {x.get("cur") for x in tours} - set(rates) - {None, ""}:
        if c == "TRY": rates["TRY"] = 1.0; continue
        for x in [y for y in tours if y.get("cur") == c][:5]:
            h = get(BASE + "/turlar/" + x["slug"]) or get(BASE + "/" + x["slug"]) or ""
            m = re.search(r'data-cta-start-price="([\d.]+)"', h); tl = re.search(r"≈\s*([\d.]+)\s*₺", h)
            if m and tl and float(m.group(1)) > 0:
                rates[c] = round(float(tl.group(1).replace(".", "")) / float(m.group(1)), 4); break
    return rates

CAT_RE = re.compile(r"^/(yurt-disi-turlari|vizesiz-turlar|temalara-gore-turlar|yurt-ici-turlar)/([^/]+)$")
CATS_OUT = Path(__file__).parent / "data" / "cats.json"


def fetch_cats(sm):
    """Sitenin kategori sayfalarından {kategori_slug: [tur_slug, ...]} üyeliğini çıkarır (karşılaştırma aracının kategori düğmeleri için)."""
    paths = sorted({m.group(0) for u in re.findall(r"<loc>([^<]+)</loc>", sm) for m in [CAT_RE.match(u.replace(BASE, ""))] if m})

    def one(p):
        seen = []
        for page in range(1, 13):
            h = get(BASE + p + (f"?page={page}" if page > 1 else ""))
            if h is None:
                return None
            new = []
            for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
                try:
                    j = json.loads(m)
                except Exception:
                    continue
                items = []
                for node in (j if isinstance(j, list) else [j]):
                    if not isinstance(node, dict):
                        continue
                    items += node.get("itemListElement") or []
                    for g in (node.get("@graph") or []):
                        if isinstance(g, dict):
                            items += g.get("itemListElement") or []
                for e in items:
                    if not isinstance(e, dict):
                        continue
                    u = e.get("url") or ((e.get("item") or {}).get("url") if isinstance(e.get("item"), dict) else None)
                    if u:
                        sl = u.rstrip("/").rsplit("/", 1)[-1]
                        if sl not in seen and sl not in new:
                            new.append(sl)
            if not new:
                break
            seen += new
        return seen

    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(one, paths))
    out = {p.rsplit("/", 1)[-1]: r for p, r in zip(paths, res) if r}
    bad = sum(1 for r in res if r is None)
    print(f"kategori: {len(out)} okundu, {bad} hata", file=sys.stderr)
    return out, bad



def sitemap(waits=(30, 60, 120, 240, 300)):
    """Site haritasını al; site geçici olarak yanıt vermezse ~12 dk boyunca yeniden dene."""
    for w in (*waits, None):
        sm = get(BASE + "/sitemap.xml")
        if sm and "<loc>" in sm:
            return sm
        if w is None:
            sys.exit("HATA: site haritası alınamadı; önceki katalog verisi korunuyor.")
        print(f"site haritası alınamadı, {w} sn sonra yeniden denenecek", file=sys.stderr)
        time.sleep(w)


def main():
    """Artımlı: sitemap'te lastmod'u değişmeyen turlar önbellekten gelir. Varsayılan: tüm tur sayfaları her gün yenilenir (fiyatlar güncel kalsın); --inc ile artımlı."""
    full = "--inc" not in sys.argv   # fiyat değişince lastmod değişmeyebiliyor: varsayılan HER ZAMAN tam yenileme
    old, skip = {}, {}
    if OUT.exists():
        old = {t["slug"]: t for t in json.loads(OUT.read_text())["tours"]}
    if SKIP.exists():
        skip = json.loads(SKIP.read_text())          # tur olmayan sayfalar: {slug: lastmod}
    sm = sitemap()
    ents = [(u, lm) for u, lm in re.findall(r"<loc>([^<]+)</loc>\s*<lastmod>([^<]*)</lastmod>", sm) if u.rstrip("/") != BASE]
    slug_of = lambda u: u.rsplit("/", 1)[-1]
    # skip yalnız TUR OLMAYAN sayfalar içindir; bilinen bir tur geçici bir hatayla skip'e düşse bile her zaman yeniden denenir
    # (aksi halde eski fiyat sessizce kalıcı olurdu)
    todo = [u for u, lm in ents if (full or old.get(slug_of(u), {}).get("lastmod") != lm) and (skip.get(slug_of(u)) != lm or slug_of(u) in old)]
    print(f"{len(ents)} url, {len(todo)} yenilenecek ({'tam' if full else 'artımlı'})", file=sys.stderr)
    lm_of = dict(ents)
    with ThreadPoolExecutor(4) as ex:                    # 10 paralel istekte site tur yerine genel liste sayfası dönebiliyor
        res = list(ex.map(parse, todo))
    # indirme hatası (None) VEYA bilinen bir tur için "tur değil" (False = site yoğunken liste sayfası döndü): sırayla yeniden dene
    failed = [u for u, r in zip(todo, res) if r is None or (r is False and slug_of(u) in old)]
    res2 = {}
    for u in failed:
        for _ in range(3):
            r2 = parse(u)
            if r2: break
            time.sleep(1.5)
        res2[u] = r2
    res = [res2.get(u, r) if (u in res2 and res2[u]) else r for u, r in zip(todo, res)]
    res2 = {}
    fresh, new_skip = {}, dict(skip)
    for u, r in zip(todo, res):
        r = res2.get(u) if r is None else r
        if r and r["price"] > 0:
            r["lastmod"] = lm_of[u]; fresh[slug_of(u)] = r
    new_skip.update({slug_of(u): lm_of[u] for u, r in zip(todo, res) if r is False and slug_of(u) not in old})
    for s in list(new_skip):
        if s in old: del new_skip[s]                  # eski sürümün hatalı skip kayıtlarını temizle
    tours = []
    for u, lm in ents:
        r = fresh.get(slug_of(u)) or old.get(slug_of(u))   # hata olursa eski kayıt korunur
        if r and r["price"] > 0:
            tours.append(r)
    stale = [slug_of(u) for u in todo if slug_of(u) in old and slug_of(u) not in fresh]
    print(f"yenilenemeyen (eski fiyatla kalan) tur: {len(stale)}", file=sys.stderr)
    if full and len(stale) > 0.03 * max(len(tours), 1):
        sys.exit(f"{len(stale)} tur yenilenemedi (eski fiyat kalacaktı); önceki veri korunuyor, workflow başarısız sayılsın.")
    if old and len(tours) < 0.7 * len(old):
        sys.exit("Çok az tur okundu, önceki veri korunuyor.")
    SKIP.write_text(json.dumps(new_skip))
    rates = fetch_rates(tours)
    if not rates and OUT.exists():
        rates = json.loads(OUT.read_text()).get("rates", {})   # kur alınamazsa eski kurlar korunur
    OUT.write_text(json.dumps({"generated": time.strftime("%Y-%m-%dT%H:%M:%S"), "rates": rates, "tours": tours}, ensure_ascii=False))
    print(f"{len(tours)} tur yazıldı", file=sys.stderr)
    try:
        cats, bad = fetch_cats(sm)
        prev = json.loads(CATS_OUT.read_text()) if CATS_OUT.exists() else {}
        if cats and bad <= 0.1 * max(len(cats), 1) and len(cats) >= 0.8 * len(prev):
            CATS_OUT.write_text(json.dumps(cats, ensure_ascii=False, separators=(",", ":")))
        else:
            print("kategori okuması eksik, önceki cats.json korunuyor", file=sys.stderr)
    except Exception as ex:
        print("kategori okuması başarısız:", ex, file=sys.stderr)


if __name__ == "__main__":
    main()
