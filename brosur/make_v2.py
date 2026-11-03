#!/usr/bin/env python3
"""V1 broşürden V3 üretir (base64 görseller korunur). Çalıştır: python3 make_v2.py"""
import re, urllib.parse
import hashlib, base64, shutil
from pathlib import Path

SRC = Path(__file__).parent / "PREXTOUR-BROSCHURE-V1-orijinal.html"
OUT = Path(__file__).parent / "PREXTOUR-BROSCHURE-V3.html"
POSTS = Path(__file__).parent / "blog-posts.json"
PUBLIC = Path(__file__).parent.parent / "public" / "brosur" / "index.html"
CAT = "https://katalog.prextour.com/"
MAIL = "info@prex.com.tr"
WA = "https://wa.me/905383407739"
def wa(t): return WA + "?text=" + urllib.parse.quote(t)
def cat(dest=None): return CAT + ("#dest=" + urllib.parse.quote(dest) if dest else "")

s = SRC.read_text(encoding="utf8")

# 1) Marka adı: metin/SEO/WhatsApp mesajlarında ASCII "Prex" (Ξ yalnızca görsel dokunuş olarak kalsın)
s = s.replace("PrΞx Tour — Premium", "Prex Tour — Premium")
s = s.replace("<title>PrΞx Tour | Premium Seyahat — Exclusive, ECO &amp; Elite</title>", "<title>PREXTOUR | Premium Seyahat — Exclusive, ECO &amp; Elite</title>")
s = s.replace("Merhaba%2C%20PrΞx%20Tour%20hakkında%20bilgi%20almak%20istiyorum.", urllib.parse.quote("Merhaba, Prex Tour hakkında bilgi almak istiyorum."))
s = s.replace("Hac%20ve%20Umre%20hakkında%20bilgi%20almak%20istiyorum.", urllib.parse.quote("Hac ve Umre hakkında bilgi almak istiyorum."))
s = re.sub(r'alt="PrΞx Tour([^"]*)"', r'alt="PREXTOUR\1"', s)

# 2) Bozuk e-posta (Cloudflare gizleme dışarıda çalışmıyor): gerçek mailto
s = re.sub(r'<a [^>]*class="__cf_email__"[^>]*>.*?</a>', f'<a href="mailto:{MAIL}">{MAIL}</a>', s, flags=re.S)
s = re.sub(r'<a class="btn-t" href="/cdn-cgi/l/email-protection[^"]*">', f'<a class="btn-t" href="mailto:{MAIL}">', s)
s = re.sub(r'<a href="/cdn-cgi/l/email-protection"[^>]*>.*?</a>', f'<a href="mailto:{MAIL}">{MAIL}</a>', s, flags=re.S)
s = re.sub(r'<span class="__cf_email__"[^>]*>.*?</span>', MAIL, s, flags=re.S)
s = re.sub(r'<script data-cfasync="false" src="/cdn-cgi/scripts/[^"]*"></script>', '', s)

# 3) Kampanya kartları: sabit fiyat kaldırıldı -> katalog / WhatsApp
camp = [
    ("Akdeniz Cruise Turu", "Güncel fiyat için <small>WhatsApp'tan sorun</small>", "WhatsApp ile Sor →", wa("Akdeniz Cruise Turu hakkında güncel fiyat ve tarih bilgisi almak istiyorum.")),
    ("Japonya Sakura Turu", "Güncel fiyat ve tarihler <small>katalogda</small>", "Katalogda Gör →", cat("Japonya & Kore")),
    ("Kıbrıs Paketi", "Güncel fiyat için <small>WhatsApp'tan sorun</small>", "WhatsApp ile Sor →", wa("Kıbrıs Paketi hakkında güncel fiyat ve tarih bilgisi almak istiyorum.")),
]
it = iter(camp)
def camp_sub(m):
    name, kf, label, href = next(it)
    ext = ' target="_blank" rel="noopener"'
    return (f'<div class="kf">{kf}</div>\n<a class="kc" href="{href}"{ext}>{label}</a>')
s = re.sub(r'<div class="kf">€ [^<]*<small>/ kişi başı</small></div>\s*<a class="kc" href="[^"]*"[^>]*>WhatsApp ile Sor →</a>', camp_sub, s)

# 4) Sezon kartları: katalogda filtreli sayfaya (Yunanistan, İtalya, Japonya); cruise → WhatsApp
tak = [("Yunanistan & Adalar", None), ("İtalya", None), ("Japonya & Kore", None), (None, "Akdeniz Cruise Turları")]
it2 = iter(tak)
def tak_sub(m):
    dest, wtxt = next(it2)
    if dest:
        return f'<a class="tak-cta" href="{cat(dest)}" target="_blank" rel="noopener">Güncel Turları Gör →</a>'
    return f'<a class="tak-cta" href="{wa(wtxt + " hakkında bilgi almak istiyorum.")}" target="_blank" rel="noopener">Bilgi Al →</a>'
s = re.sub(r'<a class="tak-cta" href="[^"]*" target="_blank">Bilgi Al →</a>', tak_sub, s)

# 5) Destinasyon kartları tıklanabilir (kartın tamamını kaplayan bağlantı)
bk = [("Kıbrıs Turları", wa("Kıbrıs turları hakkında bilgi almak istiyorum.")),
      ("Avrupa Turları", cat("Çok Ülkeli Avrupa")),
      ("Uzak Doğu Turları", cat("Japonya & Kore")),
      ("Orta Doğu Turları", cat("Dubai & Körfez")),
      ("Tüm Destinasyonlar", cat())]
it3 = iter(bk)
def bk_sub(m):
    name, href = next(it3)
    return m.group(0) + f'<a class="bk-link" href="{href}" target="_blank" rel="noopener" aria-label="{name}"></a>'
s = re.sub(r'<div class="bk[^"]*">', bk_sub, s)

# 6) Blog: prextour.com/blog'daki gerçek yazılar
import html as _h, json as _j
posts = {p["url"].rsplit("/", 1)[-1]: p for p in _j.loads(POSTS.read_text(encoding="utf8"))}
pick = [("sakura-mevsiminde-japonya-turu-ne-zaman-gidilmeli", "Uzak Doğu", "ih280"),
        ("taylanda-ne-zaman-gidilir", "Uzak Doğu", "ih175"),
        ("urdunde-gezilecek-yerler", "Orta Doğu", "ih175")]
MON = ["Ocak","Şubat","Mart","Nisan","Mayıs","Haziran","Temmuz","Ağustos","Eylül","Ekim","Kasım","Aralık"]
def short(t, n=150):
    t = t.strip()
    if len(t) <= n: return t
    return t[:n].rsplit(" ", 1)[0].rstrip(",.;: ") + "…"
cards = ""
for i, (slug, cat_, ih) in enumerate(pick, 1):
    p = posts[slug]; y, m, d = p["date"].split("-")
    cards += (f'<div class="blk rev d{i}">\n<div class="iw {ih}"><img alt="{_h.escape(p["title"])}" src="{p["img"]}" loading="lazy"/></div>\n<div class="blb">\n'
              f'<div class="blm">📅 {int(d)} {MON[int(m)-1]} {y}</div>\n<div class="blc">{cat_}</div>\n<div class="blt">{_h.escape(p["title"])}</div>\n'
              f'<p class="bld">{_h.escape(short(p["ex"]))}</p>\n<a class="bla" href="{p["url"]}" target="_blank" rel="noopener">Devamını Oku →</a>\n</div>\n</div>\n')
s = re.sub(r'<div class="blog-g">.*?</div>\n</div>\n</div>\n<div class="s2"></div>',
           lambda m: '<div class="blog-g">\n' + cards + '</div>\n<div class="blog-all"><a class="bla" href="https://www.prextour.com/blog" target="_blank" rel="noopener">Tüm blog yazıları →</a></div>\n</div>\n</div>\n<div class="s2"></div>',
           s, count=1, flags=re.S)

# 7) Katalog bağlantıları: menü, program CTA'sı, iletişim
s = s.replace('<li><a href="#turlar">Turlar</a></li>', f'<li><a href="#turlar">Turlar</a></li>\n<li><a href="{CAT}" target="_blank" rel="noopener">Katalog</a></li>')
s = s.replace('<a class="btn-s" href="https://prextour.com" target="_blank">prextour.com</a>',
              f'<a class="btn-k" href="{CAT}" target="_blank" rel="noopener">Online Tur Kataloğu</a>\n<a class="btn-s" href="https://prextour.com" target="_blank" rel="noopener">prextour.com</a>')
s = re.sub(r'(</svg> Tüm Programlar için WhatsApp\'tan Yazın</a>)',
           r'\1\n<a class="btn-kat" href="' + CAT + r'" target="_blank" rel="noopener">Güncel Tüm Turlar · Online Katalog →</a>', s, count=1)

# 8) Yıl
s = s.replace("© 2025 PrΞx Travel Group", '© <span id="yr">2026</span> Prex Travel Group')
s = s.replace("</body>", "<script>document.getElementById('yr').textContent=new Date().getFullYear();</script>\n</body>")

# 9) <head>: JS işareti, sosyal paylaşım, favicon
head_add = f'''<script>document.documentElement.classList.add('js')</script>
<meta name="theme-color" content="#0A2326">
<link rel="canonical" href="https://katalog.prextour.com/brosur/">
<meta property="og:url" content="https://katalog.prextour.com/brosur/">
<link rel="icon" type="image/png" sizes="32x32" href="{CAT}favicon-32.png">
<link rel="apple-touch-icon" href="{CAT}apple-touch-icon.png">
<meta property="og:type" content="website"><meta property="og:locale" content="tr_TR">
<meta property="og:title" content="PREXTOUR · Premium Seyahat">
<meta property="og:description" content="Premium, Exclusive ve ECO turlar, Cruise, Balayı, Hac-Umre. 22 yılı aşan tecrübe.">
<meta property="og:image" content="{CAT}og.jpg"><meta name="twitter:card" content="summary_large_image">
'''
s = s.replace("</head>", head_add + "<style id=\"v2\">" + Path(__file__).with_name("v2.css").read_text(encoding="utf8") + "</style>\n</head>", 1)

# 10) Görseller: WebP'ye çevrilmiş (webp/NN.webp, Chrome değil sharp ile üretildi) -> ayrı dosya + tembel yükleme
v1 = re.findall(r'data:image/[a-z+]+;base64,([A-Za-z0-9+/=]+)', SRC.read_text(encoding="utf8"))
h2i = {hashlib.md5(b.encode()).hexdigest(): i for i, b in enumerate(v1)}   # aynı logo 3 kez gömülüydü -> tek dosya
WEBP = Path(__file__).parent / "webp"
used = set()
def to_file(m):
    i = h2i[hashlib.md5(m.group(1).encode()).hexdigest()]; used.add(i); return f"img/{i:02d}.webp"
pub = re.sub(r'data:image/[a-z+]+;base64,([A-Za-z0-9+/=]+)', to_file, s)
EAGER = {1, max(i for i in h2i.values() if (WEBP / f"{i:02d}.webp").stat().st_size < 10000)}  # hero görseli + logo hemen yüklensin
def lazy(m):
    i = int(m.group(2))
    return m.group(0) if i in EAGER else f'<img {m.group(1)}loading="lazy" decoding="async" src="img/{m.group(2)}.webp"'
pub = re.sub(r'<img ([^>]*?)src="img/(\d+)\.webp"', lazy, pub)
pub = pub.replace("</head>", '<link rel="preload" as="image" href="img/01.webp">\n</head>', 1)
IMG = PUBLIC.parent / "img"
if IMG.exists(): shutil.rmtree(IMG)
IMG.mkdir(parents=True)
for i in sorted(used): shutil.copy(WEBP / f"{i:02d}.webp", IMG / f"{i:02d}.webp")
PUBLIC.parent.mkdir(parents=True, exist_ok=True)
PUBLIC.write_text(pub, encoding="utf8")
# tek dosyalık çevrimdışı sürüm (WhatsApp/e-posta ile göndermek için): görseller WebP base64
def inline(m):
    i = h2i[hashlib.md5(m.group(1).encode()).hexdigest()]
    return "data:image/webp;base64," + base64.b64encode((WEBP / f"{i:02d}.webp").read_bytes()).decode()
OUT.write_text(re.sub(r'data:image/[a-z+]+;base64,([A-Za-z0-9+/=]+)', inline, s), encoding="utf8")
print("ayrı görsel:", len(used), "dosya,", sum((IMG / f"{i:02d}.webp").stat().st_size for i in used) // 1024, "KB | index.html:", PUBLIC.stat().st_size // 1024, "KB")
print("tek dosya sürüm:", OUT.name, round(OUT.stat().st_size / 1024), "KB")
