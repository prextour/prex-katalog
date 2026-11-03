# PREXTOUR Katalog

Statik sayfa: `index.html` + `style.css` + `app.js`, veri `data/tours.json`.

## Güncelleme (her gece)
```
python3 sync.py && python3 build.py
```
- `sync.py`: prextour.com sitemap'inden tüm turların fiyat/tarih/özet bilgisini çeker (`data/raw.json`, ~8 dk).
- `build.py`: destinasyon/havayolu/etiket türetir, geçmiş tarihleri eler (`data/tours.json`).
- Cron örneği: `0 4 * * * cd /yol/katalog && python3 sync.py && python3 build.py`

## Acente girişi
`data/agents.json` içindeki `{"KOD": "Acente Adı"}` eşleşmesi. Şu an boş; gerçek doğrulama sunucu tarafına taşınmalı.

## Yayın
Kendi alan adından (aynı origin) servis edin; sitenin CSP'si başka alan adına fetch'i engeller.

## Yayın
Cloudflare Pages: derleme komutu `mkdir -p public/data && cp index.html style.css app.js _headers public/ && cp data/tours.json data/agents.json public/data/`, çıktı klasörü `public`. Veri GitHub Actions ile her gün güncellenir; her commit Pages’i yeniden yayınlar.
