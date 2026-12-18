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
MAIL = "info@prextour.com"
SITE = "https://www.prextour.com/"
CRUISE = SITE + "yurt-disi-turlari/cruise-turlari"
JAPAN = SITE + "vizesiz-turlar/japonya-kore-turlari"
EXCL = SITE + "yurt-disi-turlari/exclusive-yurt-disi-turlari"
ELITE = SITE + "prex-elite"   # 18.12.2026 yayına giren PREX Elite sayfası
UYGUN = SITE + "yurt-disi-turlari/uygun-fiyatli-turlar"   # ECO -> Uygun Fiyatlı Turlar
OZEL = SITE + "yurt-disi-turlari/egzotik-turlar"   # Balayı -> Egzotik Turlar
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
# 18.12.2026: kartlar Uzak Doğu (çok satılan) / Vizesiz / Avrupa (erken rezervasyon) oldu
UZAK = SITE + "yurt-disi-turlari/uzak-dogu-turlari"
VIZESIZ = SITE + "vizesiz-turlar/tum-vizesiz-turlar"
AVRUPA = SITE + "yurt-disi-turlari/avrupa-turlari"
for a, b in [
    ('<div class="ki">🌊</div>\n<div class="kt">Akdeniz Cruise Turu</div>\n<p class="kd">7 gece 8 gün · İtalya · Yunanistan · Hırvatistan · Her şey dahil kabinler.</p>',
     '<div class="ki">🏯</div>\n<div class="kt">Uzak Doğu Turları</div>\n<p class="kd">Japonya · Kore · Çin · Tayland · Vietnam · Bali · Rehberli turlar.</p>'),
    ('<div class="kb yeni">✨ Yeni Sezon</div>\n<div class="ki">🌸</div>\n<div class="kt">Japonya Sakura Turu</div>\n<p class="kd">Japonya\'nın kiraz çiçeği sezonu · Tokyo · Kyoto · Osaka · Exclusive program.</p>',
     '<div class="kb yeni">🛂 Vizesiz</div>\n<div class="ki">🌍</div>\n<div class="kt">Vizesiz Turlar</div>\n<p class="kd">Vize derdi olmadan · Tayland · Bali · Fas · Balkanlar · Kapıda ve e-vizeli rotalar.</p>'),
    ('<div class="ki">🏝️</div>\n<div class="kt">Kıbrıs Paketi</div>\n<p class="kd">Vizesiz · 5 gece 6 gün · 4-5 yıldızlı otel · Aile, çift ve grup paketleri.</p>',
     '<div class="ki">🏰</div>\n<div class="kt">Avrupa Turları</div>\n<p class="kd">İtalya · Fransa · İspanya · Orta Avrupa · Benelüks · Erken kayıtla yerinizi ayırtın.</p>'),
]:
    assert s.count(a) == 1, a[:40]
    s = s.replace(a, b)
camp = [
    ("Uzak Doğu Turları", "Güncel fiyat ve tarihler <small>Uzak Doğu turlarında</small>", "Uzak Doğu Turlarını Gör →", UZAK),
    ("Vizesiz Turlar", "Güncel fiyat ve tarihler <small>vizesiz turlarda</small>", "Vizesiz Turları Gör →", VIZESIZ),
    ("Avrupa Turları", "Erken rezervasyon <small>Avrupa turlarında</small>", "Avrupa Turlarını Gör →", AVRUPA),
]
it = iter(camp)
def camp_sub(m):
    name, kf, label, href = next(it)
    ext = ' target="_blank" rel="noopener"'
    return (f'<div class="kf">{kf}</div>\n<a class="kc" href="{href}"{ext}>{label}</a>')
s = re.sub(r'<div class="kf">€ [^<]*<small>/ kişi başı</small></div>\s*<a class="kc" href="[^"]*"[^>]*>WhatsApp ile Sor →</a>', camp_sub, s)

# 4) Sezon kartları: sitedeki ilgili kategori sayfaları (cruise doğrudan cruise turları)
tak = [SITE + "yurt-disi-turlari/yunanistan-turlari", SITE + "yurt-disi-turlari/italya-turlari", JAPAN, CRUISE]
it2 = iter(tak)
def tak_sub(m):
    return f'<a class="tak-cta" href="{next(it2)}" target="_blank" rel="noopener">Güncel Turları Gör →</a>'
s = re.sub(r'<a class="tak-cta" href="[^"]*" target="_blank">Bilgi Al →</a>', tak_sub, s)
# 18.12.2026: sezon kartları yeniden: İlkbahar Japonya, Yaz İtalya, Sonbahar Bali, Kış Lapland (cruise çıktı)
TAK = [
    ("🌸", "İlkbahar", "🇯🇵 Japonya", "Sakura Dönemi Japonya Turları", "Kiraz çiçeği sezonu · Tokyo · Kyoto · Osaka", JAPAN),
    ("☀️", "Yaz", "🇮🇹 İtalya", "Roma · Floransa · Venedik", "Premium · Grup &amp; Bireysel", SITE + "yurt-disi-turlari/italya-turlari"),
    ("🍂", "Sonbahar", "🇮🇩 Bali", "Bali Turları", "Eylül–Ekim kuru sezon · Ubud · Tapınaklar · Plajlar", SITE + "vizesiz-turlar/bali-turlari"),
    ("❄️", "Kış", "🇫🇮 Lapland", "Kuzey Işıkları &amp; Lapland Turları", "Rovaniemi · Noel Baba Köyü · Finlandiya &amp; Norveç", SITE + "temalara-gore-turlar/kuzey-isiklari-lapland-turlari"),
]
_tak_html = '<div class="tak-g">\n' + "".join(
    f'<div class="tak-k rev d{n}">\n<div class="tak-sezon"><div class="tak-ico">{ic}</div><div class="tak-lbl">{lb}</div></div>\n'
    f'<div class="tak-body">\n<div class="tak-dest">{de}</div>\n<div class="tak-tur">{tu}</div>\n<div class="tak-det">{dt}</div>\n'
    f'<a class="tak-cta" href="{hr}" target="_blank" rel="noopener">Güncel Turları Gör →</a>\n</div>\n</div>\n'
    for n, (ic, lb, de, tu, dt, hr) in enumerate(TAK, 1)) + '</div>\n'
s, _n = re.subn(r'<div class="tak-g">.*?</div>\s*(?=<div class="rev" style="text-align:center;margin-top:36px;">)', lambda m: _tak_html, s, count=1, flags=re.S)
assert _n == 1, "sezon kartları bulunamadı"

# 5) Destinasyon kartları tıklanabilir (kartın tamamını kaplayan bağlantı)
# 18.12.2026: Kıbrıs kartı -> Vizesiz Turlar (tüm vizesiz turlar)
s, _n = re.subn(r'(<img alt="Kıbrıs Turları Vizesiz"[^>]*?src=")data:image/[a-z]+;base64,[A-Za-z0-9+/=]+',
    lambda m: m.group(1) + "gorsel/vizesiz.webp", s, count=1)
assert _n == 1, "Kıbrıs görseli bulunamadı"   # görsel: prextour.com tüm vizesiz turlar kapağı (Tayland tapınağı)
for a, b in [('<img alt="Kıbrıs Turları Vizesiz"', '<img alt="Vizesiz Turlar"'),
             ('<div class="bf">🇨🇾</div><div class="bt">Kıbrıs Turları</div>', '<div class="bf">🌍</div><div class="bt">Vizesiz Turlar</div>')]:
    assert s.count(a) == 1, a
    s = s.replace(a, b)
s, _n = re.subn(r'(<div class="bt">Vizesiz Turlar</div>\s*<p class="bd">)[^<]*(</p>\s*<div class="btag">)[^<]*(</div>)',
                r'\1Tayland, Bali, Japonya, Fas ve Balkanlar — vize derdi olmadan dünyanın dört bir yanına.\2✈ Vizesiz · Kapıda Vize · e-Vize\3', s, count=1)
assert _n == 1
bk = [("Vizesiz Turlar", SITE + "vizesiz-turlar/tum-vizesiz-turlar"),
      ("Avrupa Turları", SITE + "yurt-disi-turlari/avrupa-turlari"),
      ("Uzak Doğu Turları", SITE + "yurt-disi-turlari/uzak-dogu-turlari"),
      ("Orta Doğu Turları", SITE + "yurt-disi-turlari/orta-dogu-turlari"),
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
# Gelen UTM/gclid/fbclid parametrelerini prextour.com linklerine taşı: kısa linkle gelen ziyaretçi siteye geçince chatbot canlı izlemede kaynağıyla görünür.
# Gelen UTM yoksa broşür kendi etiketini koyar (chatbot kaynağı: PREXTOUR Broşür); TCMB vb. gelen UTM önceliklidir
UTM_JS = "<script>(function(){try{var q=new URLSearchParams(location.search),k=['utm_source','utm_medium','utm_campaign','utm_content','utm_term','gclid','fbclid'],p={},n=0;k.forEach(function(x){var v=q.get(x);if(v){p[x]=v;n++}});if(n)sessionStorage.setItem('prexUtm',JSON.stringify(p));else p=JSON.parse(sessionStorage.getItem('prexUtm')||'{}');var dflt=!Object.keys(p).length;if(dflt)p={utm_source:'brosur',utm_medium:'referral',utm_campaign:'prextour-brosur'};document.querySelectorAll('a[href*=\"prextour.com\"]').forEach(function(a){try{var u=new URL(a.href);if(!/(^|\\.)prextour\\.com$/.test(u.hostname)||u.hostname.indexOf('katalog.')===0)return;for(var x in p)if(!u.searchParams.has(x))u.searchParams.set(x,p[x]);if(dflt&&!u.searchParams.has('utm_content'))u.searchParams.set('utm_content',a.classList.contains('nlk')?'logo':a.classList.contains('sitef')?'tum-turlar':'icerik');a.href=u.toString()}catch(e){}})}catch(e){}})();</script>"
SITE_BTN = '<a class="sitef" href="https://www.prextour.com/" target="_blank" rel="noopener" aria-label="prextour.com sitesine git"><svg viewBox="0 0 24 24" fill="none" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.6 2.8 3.9 5.8 3.9 9s-1.3 6.2-3.9 9c-2.6-2.8-3.9-5.8-3.9-9S9.4 5.8 12 3z"/></svg>Tüm turlar <b>prextour.com</b></a>'
# Üst menü logosu prextour.com ana sayfasına gider
s, _n = re.subn(r'(<nav id="nav">\s*)(<img [^>]*class="nl"[^>]*/?>)', r'\1<a class="nlk" href="https://www.prextour.com/" target="_blank" rel="noopener" aria-label="prextour.com ana sayfa">\2</a>', s, count=1)
assert _n == 1, "nav logosu bulunamadı"
IG_BTN = '<a class="igf" href="https://www.instagram.com/prextour/" target="_blank" rel="noopener" aria-label="PREXTOUR Instagram"><svg viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4.2"/><circle cx="17.4" cy="6.6" r="1" fill="#fff" stroke="none"/></svg></a><div class="igb">Instagram\'da takip edin</div>'
s = s.replace("</body>", SITE_BTN + "\n" + IG_BTN + "\n" + UTM_JS + "\n</body>")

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

# 7b) Diğer tıklanabilir alanlar: hero çipleri, hizmet kartları, cruise rotaları, tadım turları
def chip(m):
    cls, lang, txt = m.group(1), m.group(2) or "", m.group(3)
    t = re.sub(r"<[^>]+>", "", txt).strip().upper()
    href = {"EXCLUSIVE": EXCL, "CRUISE": CRUISE, "BALAYI": OZEL, "ECO TURLAR": UYGUN, "PREMIUM": SITE + "populer-turlar"}.get(t)
    if "ELITE" in t: href = ELITE
    if not href: return m.group(0)
    ext = "" if href.startswith("#") else ' target="_blank" rel="noopener"'
    return f'<a class="{cls}"{lang} href="{href}"{ext}>{txt}</a>'
s = re.sub(r'<div class="(badge(?: enfix)?)"( lang="en")?>(.*?)</div>', chip, s, flags=re.S)

svc = iter([EXCL, UYGUN, OZEL, ELITE])
def svc_sub(m):
    href = next(svc)
    if not href: return m.group(0)
    ext = "" if href.startswith("#") else ' target="_blank" rel="noopener"'
    return m.group(0) + f'<a class="card-link" href="{href}"{ext} aria-label="Turları gör"></a>'
s = re.sub(r'<div class="tk rev d\d">', svc_sub, s)

# Elite bölümü sonuna sayfa bağlantısı
_e = '<div class="elq">"Konfor bir tercih değil, bir standart."</div>'
assert s.count(_e) == 1
s = s.replace(_e, _e + f'\n<a class="elcta" href="{ELITE}" target="_blank" rel="noopener">PREX Elite Sayfasını İnceleyin →</a>')

# 7b) Marka Ailesi kutuları (Tour, MICE, Fuar, Elite) — 11.12.2026
mk = iter([(SITE, "PREX Tour"), ("https://prexmice.com/", "PREX MICE"),
           ("https://prexmice.com/yurt-disi-fuar-gezisi-organizasyonu/", "PREX Fuar"), (ELITE, "PREX Elite")])
def mk_sub(m):
    href, ad = next(mk)
    ext = "" if href.startswith("#") else ' target="_blank" rel="noopener"'
    return m.group(0) + f'<a class="card-link" href="{href}"{ext} aria-label="{ad}"></a>'
s, nmk = re.subn(r'<div class="mk rev d\d">', mk_sub, s)
assert nmk == 4, f"Marka Ailesi kutuları: {nmk}"

s = s.replace('<li><div class="cd"></div>', f'<li><a class="li-link" href="{CRUISE}" target="_blank" rel="noopener" aria-label="Cruise turları"></a><div class="cd"></div>')

tad = iter([SITE + "yurt-disi-turlari/italya-turlari", SITE + "yurt-disi-turlari/uzak-dogu-turlari", SITE + "yurt-disi-turlari/dubai-turlari", SITE + "yurt-disi-turlari/benelux-paris-turlari"])
s = re.sub(r'<div class="tadk rev d\d">', lambda m: m.group(0) + f'<a class="card-link" href="{next(tad)}" target="_blank" rel="noopener" aria-label="Turları gör"></a>', s)

# 7b) Referanslar: tek görsel yerine prexmice medya kütüphanesindeki logolar (ref/rNN.webp)
REFD = Path(__file__).parent / "ref"
REFS = sorted(REFD.glob("r*.webp"))
ALTS = [l.split("|")[1] for l in (REFD / "list.txt").read_text(encoding="utf8").splitlines()]
grid = '<div class="reflogos rev">' + "".join(f'<img loading="lazy" decoding="async" alt="{ALTS[i]}" src="ref/{f.name}">' for i, f in enumerate(REFS)) + "</div>"
s, nref = re.subn(r'<img alt="[^"]*" class="ref-img rev" src="data:[^"]*"\s*/?>', grid, s)
assert nref == 1, "referans görseli bulunamadı"

# 7c) Elite logosu küçük
s = s.replace("max-width:min(560px,92%)", "max-width:min(300px,70%)")

# 7d) Metin düğümleri: Ξ -> üç düz çizgi (CSS), İngilizce sözcükler lang=en (büyük harfte İ yerine I)
XI = '<span class="prex-e" role="img" aria-label="E">E</span>'   # metin "E" (kopyala/ara/harf aralığı doğal), görünüm CSS ile üç ince çizgi
s = s.replace('<span aria-hidden="true" class="prex-e"></span>', XI)
EN = re.compile(r"\b(Cruise|CRUISE|Premium|PREMIUM|Exclusive|EXCLUSIVE|Elite|ELITE|Experience|Business|Concierge|Caribbean)\b")
parts = re.split(r"(<[^>]+>)", s); out = []; skip = 0
for p in parts:
    if p.startswith("<"):
        tl = p.lower()
        if tl.startswith(("<script", "<style", "<title")): skip += 1
        elif tl.startswith(("</script", "</style", "</title")): skip = max(0, skip - 1)
        out.append(p)
    elif skip or not p.strip():
        out.append(p)
    else:
        out.append(EN.sub(r'<span lang="en">\1</span>', p).replace("Ξ", XI))
s = "".join(out)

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
GOR = Path(__file__).parent / "gorsel"   # broşüre sonradan eklenen görseller (V1'de yok)
pub = re.sub(r'<img ([^>]*?)src="gorsel/', r'<img \1loading="lazy" decoding="async" src="img/', pub)
for f in GOR.glob("*.webp"): shutil.copy(f, IMG / f.name)
PUBLIC.parent.mkdir(parents=True, exist_ok=True)
RD = PUBLIC.parent / "ref"
if RD.exists(): shutil.rmtree(RD)
RD.mkdir()
for f in REFS: shutil.copy(f, RD / f.name)
PUBLIC.write_text(pub, encoding="utf8")
# tek dosyalık çevrimdışı sürüm (WhatsApp/e-posta ile göndermek için): görseller WebP base64
def inline(m):
    i = h2i[hashlib.md5(m.group(1).encode()).hexdigest()]
    return "data:image/webp;base64," + base64.b64encode((WEBP / f"{i:02d}.webp").read_bytes()).decode()
single = re.sub(r'data:image/[a-z+]+;base64,([A-Za-z0-9+/=]+)', inline, s)
single = re.sub(r'src="ref/(r\d+\.webp)"', lambda m: "src=\"data:image/webp;base64," + base64.b64encode((REFD / m.group(1)).read_bytes()).decode() + "\"", single)
single = re.sub(r'src="gorsel/([\w.-]+\.webp)"', lambda m: "src=\"data:image/webp;base64," + base64.b64encode((GOR / m.group(1)).read_bytes()).decode() + "\"", single)
OUT.write_text(single, encoding="utf8")
print("ayrı görsel:", len(used), "dosya,", sum((IMG / f"{i:02d}.webp").stat().st_size for i in used) // 1024, "KB | index.html:", PUBLIC.stat().st_size // 1024, "KB")
print("tek dosya sürüm:", OUT.name, round(OUT.stat().st_size / 1024), "KB")
