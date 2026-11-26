#!/usr/bin/env python3
"""data/raw.json -> data/tours.json (kataloğun okuduğu dosya): destinasyon, havayolu, etiket türetir; geçmiş tarihleri eler."""
import json, re, time
from datetime import date
from pathlib import Path

D = Path(__file__).parent / "data"
raw = json.loads((D / "raw.json").read_text())
RATES = raw.get("rates") or {}
def pe(t):
    """Sıralama/filtre için EUR karşılığı (gösterilen fiyat değil). Kur yoksa fiyat olduğu gibi."""
    c = (t.get("cur") or "EUR").upper()
    if c == "EUR" or not RATES.get(c) or not RATES.get("EUR"): return round(t["price"], 2)
    return round(t["price"] * RATES[c] / RATES["EUR"], 2)

# (destinasyon, anahtar kelimeler) — ilk eşleşen kazanır; sıra önemli
DEST = [
    ("Japonya & Kore", ["japonya", "tokyo", "osaka", "kyoto", "kore", "seul", "seoul"]),
    ("Tayland", ["tayland", "phuket", "bangkok", "pattaya", "krabi", "puket"]),
    ("Vietnam & Kamboçya", ["vietnam", "saygon", "hanoi", "kamboçya", "kambocya", "angkor"]),
    ("Bali & Singapur", ["bali", "ubud", "singapur", "malezya", "kuala", "endonezya", "maldiv"]),
    ("Çin & Uzakdoğu", ["çin", "pekin", "şangay", "hong kong", "hongkong", "sri lanka", "hindistan", "nepal"]),
    ("Dubai & Körfez", ["dubai", "abu dhabi", "katar", "doha", "umman", "bahreyn", "birleşik arap"]),
    ("Mısır", ["mısır", "kahire", "sharm", "hurghada", "luksor"]),
    ("Fas", ["fas ", "fas,", "fas-", "casablanca", "marakeş", "marrakech", "fes "]),
    ("Güney Afrika & Afrika", ["güney afrika", "cape town", "zanzibar", "kenya", "tanzanya", "namibya", "afrika"]),
    ("Amerika", ["new york", "amerika", "orlando", "miami", "meksika", "küba", "kuba", "kanada", "peru", "patagonya", "brezilya", "sao paulo", "arjantin", "buenos"]),
    ("İzlanda & İskandinavya", ["izlanda", "rovaniemi", "laponya", "norveç", "isveç", "finlandiya", "danimarka", "kopenhag", "helsinki", "oslo", "stokholm", "iskandinav", "skandinav"]),
    ("Baltık", ["baltık", "baltik", "tallinn", "riga", "vilnius", "estonya", "letonya", "litvanya"]),
    ("Balkanlar", ["balkan", "belgrad", "saraybosna", "bosna", "sırbistan", "karadağ", "arnavutluk", "makedonya", "hırvatistan", "dubrovnik", "slovenya", "bulgaristan", "romanya", "tiran", "üsküp", "bükreş"]),
    ("Gürcistan & Azerbaycan", ["gürcistan", "tiflis", "bakü", "azerbaycan", "ermenistan", "batum"]),
    ("Orta Avrupa", ["orta avrupa", "prag", "viyana", "budapeşte", "polonya", "varşova", "krakow", "çekya", "slovakya", "bratislava"]),
    ("İngiltere & İrlanda", ["ingiltere", "britanya", "londra", "irlanda", "dublin", "iskoçya", "edinburgh"]),
    ("Benelüx", ["benelüx", "benelux", "amsterdam", "brüksel", "brugge", "hollanda", "belçika", "lüksemburg"]),
    ("Fransa", ["fransa", "paris", "disneyland", "nice", "provence", "fransız"]),
    ("Almanya & İsviçre", ["almanya", "stuttgart", "frankfurt", "münih", "berlin", "köln", "düsseldorf", "isviçre", "zürih", "basel", "cenevre", "alp", "avusturya"]),
    ("İspanya & Portekiz", ["ispanya", "endülüs", "barselona", "madrid", "portekiz", "porto", "lizbon", "sevilla", "valencia"]),
    ("İtalya", ["italya", "roma", "milano", "venedik", "napoli", "floransa", "sicilya", "amalfi", "catania", "palermo", "puglia", "bari", "cenova", "çizme", "toskana", "bologna", "malta"]),
    ("Yunanistan & Adalar", ["yunanistan", "atina", "santorini", "girit", "mikonos", "kıbrıs", "korfu", "selanik", "kavala"]),
    ("Orta Asya", ["özbekistan", "kazakistan", "kırgızistan", "taşkent", "semerkant", "türkmenistan", "tacikistan"]),
    ("Kuzey Afrika", ["tunus", "cezayir", "libya"]),
    ("Ürdün & Orta Doğu", ["ürdün", "petra", "amman", "umman", "lübnan", "israil", "kudüs"]),
    ("Rusya", ["moskova", "st. petersburg", "st.petersburg", "rusya"]),
]
EUROPE = {"Fransa", "İtalya", "İspanya & Portekiz", "Benelüx", "Almanya & İsviçre", "Orta Avrupa", "İngiltere & İrlanda",
          "Balkanlar", "Baltık", "Yunanistan & Adalar", "İzlanda & İskandinavya"}
AIR = [("THY", ["thy", "türk hava", "türk hava", "turk hava"]), ("Pegasus", ["pegasus"]), ("SunExpress", ["sunexpress", "sun express"]),
       ("AJet", ["ajet", "anadolujet"]), ("Qatar", ["qatar"]), ("Emirates", ["emirates"]), ("Air Arabia", ["air arabia"]),
       ("Corendon", ["corendon"]), ("LOT", ["lot hava"]), ("Etihad", ["etihad"]), ("Lufthansa", ["lufthansa"])]
MONTHS = {"Ocak": 1, "Şubat": 2, "Mart": 3, "Nisan": 4, "Mayıs": 5, "Haziran": 6, "Temmuz": 7, "Ağustos": 8, "Eylül": 9, "Ekim": 10, "Kasım": 11, "Aralık": 12}
today = date.today().isoformat()


def low(s):
    return s.replace("İ", "i").replace("I", "ı").lower()


def pick_dest(t):
    for hay in (low(t["title"]), low(t["destination"]), low(" ".join(t["places"][:3]))):
        hits = [(name, sum(k in hay for k in kws)) for name, kws in DEST]
        hits = [h for h in hits if h[1]]
        if not hits:
            continue
        if len({h[0] for h in hits} & EUROPE) >= 2 and hay is not None and len(hits) >= 2 and "turu rotası" not in hay.split("(")[0][:0]:
            return "Çok Ülkeli Avrupa"
        return max(hits, key=lambda h: h[1])[0]
    return "Diğer"


def pick_air(t):
    hay = low(t["title"])
    for name, kws in AIR:
        if any(k in hay for k in kws):
            return name
    return ""


def clean_title(t):
    s = t["title"]
    s = re.sub(r"\s*\((?:[A-Z]{3}\s*[-–]\s*[A-Z]{3})\)\s*$", "", s)  # (BUD-BUD)
    s = re.sub(r"\s*-?\s*[A-Z]{3}\s*[-–]\s*[A-Z]{3}\s*$", "", s)
    s = re.sub(r"^(Dolu Dolu|Görkemli)\s+", "", s)
    return s.strip(" -;,")


def nights(dur):
    m = re.search(r"(\d+)\s*Gün\s*/\s*(\d+)\s*Gece", dur)
    return (int(m.group(2)), int(m.group(1))) if m else (0, 0)


CATS = {}
if (D / "cats.json").exists():
    CATS = json.loads((D / "cats.json").read_text())
cat_names = sorted(CATS)
cat_idx = {c: i for i, c in enumerate(cat_names)}
member = {}
for c, slugs in CATS.items():
    for sl in slugs:
        member.setdefault(sl, []).append(cat_idx[c])

out = []
for t in raw["tours"]:
    ds = [d for d in t["dates"] if d["start"] >= today]
    if not ds:
        continue
    n, g = nights(t["duration"])
    hay = low(t["title"])
    tags = []
    if "ekstra" in hay and "dahil" in hay or "tüm turlar dahil" in hay:
        tags.append("Ekstra turlar dahil")
    if "bayram" in hay: tags.append("Bayram")
    if "yılbaşı" in hay: tags.append("Yılbaşı")
    if "sömestr" in hay or "ara tatil" in hay: tags.append("Sömestr")
    if "direkt" in hay: tags.append("Direkt uçuş")
    if "vizesiz" in hay: tags.append("Vizesiz")
    dep = re.sub(r"\s*\(.*?\)", "", t["departure"]).replace(" Havalimanı", "").strip()
    out.append({
        "id": t["slug"], "title": clean_title(t), "name": t["title"], "c": sorted(member.get(t["slug"], [])), "dest": pick_dest(t), "city": t["destination"],
        "air": pick_air(t), "img": t["image"], "price": round(t["price"], 2), "cur": t.get("cur") or "EUR", "pe": pe(t), "nights": n, "days": g,
        "from": dep, "hotel": t["option"], "places": t["places"][:6], "desc": t["desc"], "tags": tags,
        "dates": sorted({d["start"]: {"s": d["start"], "e": d["end"]} for d in ds}.values(), key=lambda x: x["s"]), "code": t["code"],
    })
out.sort(key=lambda x: x["dates"][0]["s"])
(D / "tours.json").write_text(json.dumps({"generated": raw["generated"], "cats": cat_names, "tours": out}, ensure_ascii=False, separators=(",", ":")))
import collections
c = collections.Counter(t["dest"] for t in out)
print(len(out), "tur;", len(c), "destinasyon;", c.most_common(), sep="\n")
print("havayolu yok:", sum(1 for t in out if not t["air"]))
