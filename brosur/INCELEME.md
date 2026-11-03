# PREXTOUR dijital broşür — inceleme (V1 → V2)

V1: `PREXTOUR-BROSCHURE-V1-orijinal.html` · V2: `PREXTOUR-BROSCHURE-V2.html` · V2'yi üreten betik: `make_v2.py` + `v2.css`

## V2'de düzeltilenler (test edildi: masaüstü 1440 px, mobil 390 px)

| # | Sorun (V1) | V2 |
|---|---|---|
| 1 | Yazıların çoğu 6,5–8,5 px (83 öğe 10,5 px altındaydı) | Hepsi en az 10–11 px; masaüstünde 10 px altı kalmadı (bir e-posta bağlantısı 8,5 px'ti, o da düzeltildi) |
| 2 | Hero'daki "TÜRSAB · 100.000+ Mutlu Müşteri" ve footer metni neredeyse görünmezdi (%18–28 opaklık) | Okunur tonlara çıkarıldı |
| 3 | Mobilde sayfa 32 px yana taşıyordu (dekoratif `orb` daireleri) | Taşma giderildi (sayfa genişliği = ekran genişliği) |
| 4 | "E-posta Gönderin" ve iletişim e-postası bozuktu: Cloudflare e-posta gizleme betiği başka alan adında çalışmıyor, ekranda `[email protected]` görünüyordu | Gerçek `mailto:info@prex.com.tr` bağlantıları |
| 5 | Blog kartlarındaki "Devamını Oku →" aslında WhatsApp'a gidiyordu (yazı yok) | "Bu konuda bilgi alın →" (dürüst etiket) |
| 6 | Destinasyon kartları (Kıbrıs, Avrupa, Uzak Doğu, Orta Doğu, Tümü) tıklanamıyordu | Kartın tamamı bağlantı: Avrupa/Uzak Doğu/Orta Doğu/Tümü → katalog, Kıbrıs → WhatsApp |
| 7 | Sezon kartlarında "Bilgi Al →" hep aynı genel WhatsApp mesajı | Yunanistan, İtalya, Japonya → katalogda o destinasyonun filtreli sayfası; Cruise → konulu WhatsApp |
| 8 | Kampanya kartlarında WhatsApp bağlantısı mesajsızdı | Her kart kendi adıyla mesaj açıyor |
| 9 | Katalog bağlantısı yoktu | Menüde "Katalog", program bölümünde ve iletişimde "Online Tur Kataloğu" düğmeleri |
| 10 | "PRΞX ELITE" rozetinde Ξ harfi yazıya biniyordu | Aralık düzeltildi |
| 11 | JS yoksa / yazdırınca / hareket azaltılmışsa içerik görünmüyordu (kaydırınca beliren animasyon) | Güvenli varsayılan: bu durumlarda içerik açık |
| 12 | Başlık, açıklama ve WhatsApp mesajlarında Yunan harfi "Ξ" (aramada "prex tour" eşleşmez) | Başlık/meta/mesajlarda "Prex" / "PREXTOUR"; görsel marka dokunuşu gövdede korundu |
| 13 | © 2025 | Otomatik güncel yıl |
| 14 | Paylaşım önizlemesi (OG) ve favicon yoktu | Eklendi (katalogla aynı görsel ve ikon) |

## Sizin karar vermeniz gerekenler (dokunmadım)

1. **Fiyatlar eski/tutarsız.** Broşürde Japonya "€2.490'dan"; katalogda en düşük Japonya & Kore turu 2.197 €. İtalya broşürde yok ama katalogda 349 €'dan başlıyor. Öneri: kampanya kartlarındaki sabit fiyatı kaldırıp "Güncel fiyatlar katalogda" yazmak ya da fiyatı katalog verisinden otomatik çekmek.
2. **Müşteri yorumları.** "✓ Doğrulanmış Müşteri" ve "100.000+ mutlu müşteri" ifadeleri gerçek ve belgelenebilir değilse reklam mevzuatı açısından risk taşır. Gerçek yorumlar (Google/Tripadvisor) ile değiştirmenizi öneririm.
3. **Referanslar görseli.** Tek bir düz resim; kenarları gri/beyaz lekeli, üst satırdaki logolar kırpılmış. Düzeltmek için tek tek logo dosyaları gerekiyor (kendi grid'imize dizeriz).
4. **Blog yazıları.** Üç kart var ama yazı yok. Prextour.com'da gerçek blog yazıları varsa bağlantılarını verin, kartlara bağlayalım; yoksa bölümü kaldırmak daha iyi.
5. **Cruise ve Kıbrıs katalogda yok.** Şu an WhatsApp'a gidiyor. Katalogda görünmeleri için Acentigo'ya turların eklenmesi gerekir.
6. **Barındırma.** Broşür şu an prexmice.com'da duruyor ama PREXTOUR markası. Katalog yayına girince `katalog.prextour.com/brosur/` altında yayınlamayı öneririm (aynı Pages projesi, ek maliyet yok). Bağlantıların çalışması için önce katalog alan adı açılmalı.
7. **Marka yazımı.** "PrΞx" (Yunan harfi) gövde metninde kaldı; kopyala-yapıştır ve ekran okuyucuda bozuk çıkar. İsterseniz tüm gövde metnini "Prex" yaparız, logo görseli aynı kalır.

## Öneriler (yeni fikirler)

- **QR kod:** Katalog sayfasına ve broşüre QR; fuar/basılı materyalde kullanılabilir.
- **PDF sürümü:** Broşürü yazdırılabilir PDF olarak da sunmak (V2 yazdırmada artık içerik gösteriyor).
- **Acente sürümü:** Katalogdaki acente modundaki gibi kendi logosuyla broşür.
- **Hakkımızda bağlantısı:** Ana siteden broşüre değil, kısa ve temiz bir "Hakkımızda" sayfasına gitmek; broşürü "Katalog / Broşür" menüsüne koymak daha doğal.
- **Dosya boyutu (2,9 MB):** Görseller dosyanın içine gömülü. Ayrı WebP dosyalarına çıkarmak ilk açılışı hızlandırır.
- **Analitik:** Aynı GTM kapsayıcısı eklenirse broşürden WhatsApp/katalog tıklamaları ölçülür.

## Test notu

Canlı bağlantıları (katalog adresi) henüz tıklayarak denemedim: `katalog.prextour.com` DNS kaydı beklemede. Katalog tarafında `#dest=...` filtre bağlantılarının çalıştığını kendi katalog kodunda doğruladım (adres parametresi okunuyor), ama canlı sayfada denenmedi.

---
## V3 güncellemesi (2026-11-03)

- **Sabit fiyatlar kaldırıldı.** Kampanya kartlarında "€699'dan / €2.490'dan / €390'dan" yok. Japonya kartı katalogdaki Japonya & Kore sayfasına, Cruise ve Kıbrıs kartları (katalogda yok) konulu WhatsApp mesajına gidiyor.
- **Blog:** üç kart prextour.com/blog'daki gerçek yazılarla değişti (Sakura mevsiminde Japonya, Tayland'a ne zaman gidilir, Ürdün'de gezilecek yerler); "Devamını Oku" artık gerçek yazıya, "Tüm blog yazıları" blog sayfasına gidiyor. Kaynak: `blog-posts.json`.
- **Yorumlar:** gerçek olduğu teyit edildi, olduğu gibi bırakıldı.
- **Referanslar:** sonraya bırakıldı (tek tek logo dosyaları gerekiyor).
- **Ξ harfi:** Hakkımızda sayfasından öğrendiğimiz üzere logonun felsefesi (üç çizgi = güven, kalite, deneyim). Gövde metninde bilerek korundu; yalnızca başlık/meta/WhatsApp mesajlarında ASCII "Prex" kullanıldı (arama ve paylaşım için).
- **Yayın adresi:** `https://katalog.prextour.com/brosur/` (katalog projesiyle aynı yerde, `public/brosur/index.html`). Üretim: `python3 make_v2.py` (V1 + `v2.css` + `blog-posts.json` → V3 ve public kopyası).
- **Hakkımızda:** yeni tasarım `https://katalog.prextour.com/hakkimizda/` (`public/hakkimizda/index.html`), siteden alınan metinlerle; ISO ve TÜRSAB bilgileri, iki marka, destinasyonlar (katalog bağlantılı), hizmetler, neden PREX.
- **Katalog verisinde görsel hatası:** "Phuket & Pattaya & Bangkok Turu Rotası (7 Gece)" turunun öne çıkan görseli bir katedral (Tayland değil). Acentigo'da görseli değiştirmek gerekir.
