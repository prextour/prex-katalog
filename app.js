/* PREXTOUR Katalog — veri: data/tours.json (sync.py + build.py her gece üretir) */
(() => {
const CFG = {
  site: 'https://www.prextour.com',
  wa: '905383407739',
  agents: 'data/agents.json',          // {"KOD": "Acente Adı"} — şimdilik boş/örnek; ileride API'ye bağlanır
  pageSize: 24,
  analytics: 'GTM-PMPW69MR',          // GTM kapsayıcısı (içinde GA4 G-EJJNPCXTCY etiketi var); boşsa hiçbir şey yüklenmez. GA4 kimliği doğrudan da yazılabilir ama GTM ile birlikte kullanılmamalı (çift sayım)
};
const $ = (s, r = document) => r.querySelector(s);
const el = (h) => { const t = document.createElement('template'); t.innerHTML = h.trim(); return t.content.firstElementChild; };
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const norm = (s) => String(s || '').toLocaleLowerCase('tr').replace(/ı/g, 'i').replace(/ş/g, 's').replace(/ğ/g, 'g').replace(/ü/g, 'u').replace(/ö/g, 'o').replace(/ç/g, 'c').replace(/[^a-z0-9 ]+/g, ' ').replace(/\s+/g, ' ').trim();
const store = {
  get(k, d) { try { return JSON.parse(localStorage.getItem('prex.' + k)) ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem('prex.' + k, JSON.stringify(v)); } catch {} },
};
const MON = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık'];
const MON_S = ['Oca', 'Şub', 'Mar', 'Nis', 'May', 'Haz', 'Tem', 'Ağu', 'Eyl', 'Eki', 'Kas', 'Ara'];
const pd = (s) => { const [y, m, d] = s.split('-').map(Number); return { y, m, d }; };
const fdate = (s, long) => { const { y, m, d } = pd(s); return `${d} ${long ? MON[m - 1] : MON_S[m - 1]}${long ? ' ' + y : ''}`; };
const fmoney = (n) => n.toLocaleString('tr-TR', { minimumFractionDigits: Number.isInteger(n) ? 0 : 2, maximumFractionDigits: 2 });
// Fiyat sitedeki liste kartıyla AYNI değerdir ve turun kendi para biriminde gösterilir (EUR/USD...); pv() yalnız sıralama/filtre için EUR karşılığıdır.
const SYM = { EUR: '€', USD: '$', GBP: '£', TRY: '₺' };
const sym = (t) => SYM[t.cur || 'EUR'] || (t.cur || '€');
const pv = (t) => t.pe ?? t.price;
const money = (t) => fmoney(t.price) + ' ' + sym(t);
const tourUrl = (t, date) => `${CFG.site}/${t.id}${date ? '?tarih=' + date : ''}`;
const waLink = (txt) => `https://wa.me/${CFG.wa}?text=${encodeURIComponent(txt)}`;

/* ---------- analitik (yalnız izinle) ---------- */
let gaReady = false;
function loadAnalytics() {
  const id = CFG.analytics; if (!id || gaReady) return; gaReady = true;
  window.dataLayer = window.dataLayer || [];
  const s = document.createElement('script'); s.async = true;
  if (id.startsWith('GTM-')) {
    window.dataLayer.push({ 'gtm.start': Date.now(), event: 'gtm.js' }); s.src = 'https://www.googletagmanager.com/gtm.js?id=' + id;
  } else {
    window.gtag = function () { window.dataLayer.push(arguments); }; gtag('js', new Date()); gtag('config', id, { anonymize_ip: true });
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + id;
  }
  document.head.appendChild(s);
}
function track(name, params = {}) {
  if (!gaReady) return;
  if (CFG.analytics.startsWith('GTM-')) {
    if (params.ecommerce) window.dataLayer.push({ ecommerce: null });   // önceki ecommerce nesnesini temizle (GA4 önerisi)
    window.dataLayer.push({ event: name, ...params });
  } else window.gtag('event', name.replace(/^katalog_/, ''), params.ecommerce ? { ...params.ecommerce } : params);
}
function consentInit() {
  // 2026-11-25 (Ahmet): analitik onay beklemeden yüklenir; bant yalnız bilgilendirme (tek "Tamam").
  if (!CFG.analytics) return;
  loadAnalytics();
  const box = document.getElementById('consent');
  if (store.get('consent', null) === 'seen') return;
  box.hidden = false;
  document.getElementById('consYes').onclick = () => { store.set('consent', 'seen'); box.hidden = true; };
}

/* birleşik bölge filtreleri: #dest=Afrika & Orta Doğu gibi bağlantılar çalışır */
const GROUPS = { 'Afrika & Orta Doğu': ['Güney Afrika & Afrika', 'Kuzey Afrika', 'Mısır', 'Fas', 'Dubai & Körfez', 'Ürdün & Orta Doğu'] };

let ALL = [], BY = {};
const S = { q: '', dest: '', month: '', from: '', maxPrice: 0, nights: '', tags: new Set(), air: '', sort: 'date', view: 'grid', day: '', cal: '', shown: CFG.pageSize };
let fav = new Set(store.get('fav', []));
let cmp = new Set(store.get('cmp', []));
let agent = store.get('agent', null);
let list = [];

/* ---------- veri ---------- */
fetch('data/tours.json', { cache: 'no-cache' }).then(r => r.json()).then(init).catch(() => {
  $('#grid').innerHTML = '<p class="empty">Katalog verisi yüklenemedi. Lütfen sayfayı yenileyin.</p>';
});
$('#grid').innerHTML = Array(6).fill('<div class="sk"></div>').join('');

function init(data) {
  ALL = data.tours.map(t => ({ ...t, _s: norm([t.title, t.dest, t.city, t.from, t.air, t.places.join(' '), t.tags.join(' ')].join(' ')) }));
  ALL.forEach(t => BY[t.id] = t);
  fav = new Set([...fav].filter(id => BY[id])); cmp = new Set([...cmp].filter(id => BY[id]));
  const upd = new Date(data.generated);
  $('#updated').textContent = `Son güncelleme: ${upd.toLocaleString('tr-TR', { dateStyle: 'long', timeStyle: 'short' })}`;
  $('#waFab').href = waLink('Merhaba, tur kataloğunuzla ilgili bilgi almak istiyorum.');
  heroInit(); buildStatic(); readHash(); bindUI(); render(); openFromHash(); consentInit();
}

function heroInit() {
  const seen = new Set(), pics = [];
  for (const t of [...ALL].sort(() => Math.random() - .5)) { if (!seen.has(t.dest)) { seen.add(t.dest); pics.push(t.img); } if (pics.length === 8) break; }
  $('#heroBg').innerHTML = pics.map(u => `<i style="background-image:url('${esc(u)}')"></i>`).join('');
  const dep = ALL.reduce((a, t) => a + t.dates.length, 0);
  $('#stats').innerHTML = [[ALL.length, 'Tur programı'], [dep, 'Kalkış tarihi'], [new Set(ALL.map(t => t.dest)).size, 'Destinasyon'], [money(ALL.filter(t => (t.cur || 'EUR') !== 'TRY').reduce((a, t) => pv(t) < pv(a) ? t : a)), 'başlangıç fiyatı']]
    .map(([n, l]) => `<div><b>${n}</b><span>${l}</span></div>`).join('');
}

/* ---------- filtre mantığı ---------- */
function nightsOk(t) {
  const n = t.nights, v = S.nights; if (!v) return true;
  return v === '1-4' ? n <= 4 : v === '5-7' ? n >= 5 && n <= 7 : v === '8-10' ? n >= 8 && n <= 10 : n >= 11;
}
function match(t, skip = {}) {
  if (S.q) { const w = norm(S.q).split(' '); if (!w.every(x => t._s.includes(x))) return false; }
  if (!skip.dest && S.dest && !(GROUPS[S.dest] ? GROUPS[S.dest].includes(t.dest) : t.dest === S.dest)) return false;
  if (!skip.month && S.month && !t.dates.some(d => d.s.startsWith(S.month))) return false;
  if (S.from && t.from !== S.from) return false;
  if (S.maxPrice && pv(t) > S.maxPrice) return false;
  if (!nightsOk(t)) return false;
  if (S.air && t.air !== S.air) return false;
  for (const g of S.tags) if (!t.tags.includes(g)) return false;
  if (!skip.day && S.day && !t.dates.some(d => d.s === S.day)) return false;
  return true;
}
const sorters = {
  date: (a, b) => a.dates[0].s.localeCompare(b.dates[0].s) || pv(a) - pv(b),
  priceAsc: (a, b) => pv(a) - pv(b),
  priceDesc: (a, b) => pv(b) - pv(a),
  nights: (a, b) => a.nights - b.nights || pv(a) - pv(b),
  dates: (a, b) => b.dates.length - a.dates.length,
};
function nextDates(t) {
  let ds = t.dates;
  if (S.day) ds = ds.filter(d => d.s === S.day); else if (S.month) ds = ds.filter(d => d.s.startsWith(S.month));
  return ds.length ? ds : t.dates;
}

/* ---------- statik filtre öğeleri ---------- */
const FROM_ORDER = ['İstanbul', 'İstanbul Sabiha Gökçen', 'İzmir', 'Ankara', 'Antalya', 'Adana'];
function buildStatic() {
  const maxP = Math.ceil(Math.max(...ALL.map(pv)) / 250) * 250;
  const r = $('#fPrice'); r.max = maxP; r.min = 500; r.step = 50; r.value = maxP; r.dataset.max = maxP;
  const froms = [...new Set(ALL.map(t => t.from))].sort((a, b) => FROM_ORDER.indexOf(a) - FROM_ORDER.indexOf(b));
  $('#fFrom').innerHTML = chipHTML('from', '', 'Tümü') + froms.map(f => chipHTML('from', f, f, ALL.filter(t => t.from === f).length)).join('');
  $('#fNights').innerHTML = [['', 'Tümü'], ['1-4', '1-4 gece'], ['5-7', '5-7 gece'], ['8-10', '8-10 gece'], ['11+', '11+ gece']].map(([v, l]) => chipHTML('nights', v, l)).join('');
  const tags = [...new Set(ALL.flatMap(t => t.tags))].filter(x => x !== 'Vizesiz');
  $('#fTags').innerHTML = tags.map(g => chipHTML('tag', g, g, ALL.filter(t => t.tags.includes(g)).length)).join('');
  const airs = [...new Set(ALL.map(t => t.air).filter(Boolean))];
  $('#fAir').innerHTML = chipHTML('air', '', 'Tümü') + airs.map(a => chipHTML('air', a, a, ALL.filter(t => t.air === a).length)).join('');
}
const chipHTML = (k, v, l, n) => `<button type="button" class="chip" data-k="${k}" data-v="${esc(v)}">${esc(l)}${n != null ? `<small>${n}</small>` : ''}</button>`;

function drawChips() {
  const base = ALL.filter(t => match(t, { dest: 1 }));
  const dc = {}; base.forEach(t => dc[t.dest] = (dc[t.dest] || 0) + 1);
  const dests = Object.entries(dc).sort((a, b) => b[1] - a[1]);
  if (S.dest && !dc[S.dest] && !GROUPS[S.dest]) dests.push([S.dest, 0]);
  const grpChips = Object.entries(GROUPS).map(([g, list]) => chipHTML('dest', g, g, base.filter(t => list.includes(t.dest)).length)).join('');
  $('#destChips').innerHTML = chipHTML('dest', '', 'Tüm destinasyonlar', base.length) + grpChips + dests.map(([d, n]) => chipHTML('dest', d, d, n)).join('');
  const mb = ALL.filter(t => match(t, { month: 1 })), mc = {};
  mb.forEach(t => new Set(t.dates.map(d => d.s.slice(0, 7))).forEach(m => mc[m] = (mc[m] || 0) + 1));
  $('#monthChips').innerHTML = chipHTML('month', '', 'Her ay') + Object.keys(mc).sort().map(m => chipHTML('month', m, `${MON[+m.slice(5) - 1]} ${m.slice(2, 4)}`, mc[m])).join('');
  document.querySelectorAll('.chip').forEach(c => {
    const { k, v } = c.dataset;
    c.classList.toggle('on', k === 'tag' ? S.tags.has(v) : k === 'dest' ? S.dest === v : k === 'month' ? S.month === v : k === 'from' ? S.from === v : k === 'nights' ? S.nights === v : k === 'air' ? S.air === v : false);
  });
  const n = (S.from ? 1 : 0) + (S.nights ? 1 : 0) + (S.maxPrice ? 1 : 0) + S.tags.size + (S.air ? 1 : 0);
  $('#fCount').hidden = !n; $('#fCount').textContent = n;
}

/* ---------- liste ---------- */
function render() {
  list = ALL.filter(t => match(t)).sort(sorters[S.sort]);
  drawChips(); writeHash();
  const n = list.length, d = list.reduce((a, t) => a + nextDates(t).length, 0);
  $('#resultInfo').innerHTML = `<b>${n}</b> tur · ${d} kalkış` + (S.day ? ` · ${fdate(S.day, 1)}` : '');
  $('#empty').hidden = n > 0; $('#grid').hidden = false;
  $('#calView').hidden = S.view !== 'cal';
  document.querySelectorAll('.seg button').forEach(b => b.classList.toggle('on', b.dataset.view === S.view));
  if (S.view === 'cal') drawCal();
  const showGrid = S.view === 'grid' || S.day;
  $('#grid').hidden = !showGrid;
  $('#empty').hidden = !(showGrid && n === 0);
  $('#grid').innerHTML = ''; S.shown = CFG.pageSize; more();
  document.querySelectorAll('.sort select,#sort').forEach(s => s.value = S.sort);
}
function more() {
  const g = $('#grid'), from = g.children.length, to = Math.min(list.length, S.shown);
  const frag = document.createDocumentFragment();
  for (let i = from; i < to; i++) frag.appendChild(card(list[i], i - from));
  g.appendChild(frag);
}
const io = new IntersectionObserver(es => { if (es[0].isIntersecting && S.shown < list.length && !$('#grid').hidden) { S.shown += CFG.pageSize; more(); } }, { rootMargin: '600px' });
io.observe($('#sentinel'));

function card(t, i) {
  const ds = nextDates(t), show = ds.slice(0, 3), rest = ds.length - show.length;
  const c = el(`<article class="card" style="animation-delay:${Math.min(i, 8) * 40}ms">
    <button class="shot" data-open="${esc(t.id)}" aria-label="${esc(t.title)} detayı">
      <img src="${esc(t.img)}" alt="" loading="lazy" decoding="async">
      <span class="tag-dest">${esc(t.dest)}</span>${t.air ? `<span class="tag-air">${esc(t.air)}</span>` : ''}
      <span class="ribbons">${t.tags.filter(x => x !== 'Vizesiz').slice(0, 2).map(x => `<span>${esc(x)}</span>`).join('')}</span>
    </button>
    <button class="fav ${fav.has(t.id) ? 'on' : ''}" data-fav="${esc(t.id)}" aria-label="Seçimlerime ekle"><svg><use href="#i-heart"/></svg></button>
    <div class="cbody">
      <h3 class="ctitle" data-open="${esc(t.id)}">${esc(t.title)}</h3>
      <div class="facts">
        ${t.nights ? `<span><svg><use href="#i-moon"/></svg>${t.nights} gece / ${t.days} gün</span>` : ''}
        <span><svg><use href="#i-plane"/></svg>${esc(t.from)} çıkışlı</span>
        <span><svg><use href="#i-pin"/></svg>${t.dates.length} kalkış</span>
      </div>
      <div class="dates">${show.map(d => `<a class="dchip" target="_blank" rel="noopener" href="${tourUrl(t, d.s)}">${fdate(d.s)}</a>`).join('')}${rest > 0 ? `<button class="dchip more" data-open="${esc(t.id)}">+${rest} tarih</button>` : ''}</div>
      <div class="cfoot">
        <div class="price"><small>kişi başı</small><b>${fmoney(t.price)}<i>${sym(t)}</i></b></div>
        <div class="cact">
          <button class="cmpbtn ${cmp.has(t.id) ? 'on' : ''}" data-cmp="${esc(t.id)}" aria-label="Karşılaştır" title="Karşılaştır"><svg><use href="#i-compare"/></svg></button>
          <button class="go" data-open="${esc(t.id)}">İncele <svg><use href="#i-arrow"/></svg></button>
        </div>
      </div>
    </div></article>`);
  const im = c.querySelector('img'); im.onerror = () => im.remove();
  return c;
}

/* ---------- takvim ---------- */
function drawCal() {
  const months = [...new Set(ALL.filter(t => match(t, { month: 1, day: 1 })).flatMap(t => t.dates.map(d => d.s.slice(0, 7))))].sort();
  if (!months.length) { $('#calView').innerHTML = ''; return; }
  if (!months.includes(S.cal)) S.cal = S.month && months.includes(S.month) ? S.month : months[0];
  const [y, m] = S.cal.split('-').map(Number), idx = months.indexOf(S.cal);
  const cnt = {};
  ALL.filter(t => match(t, { month: 1, day: 1 })).forEach(t => t.dates.forEach(d => { if (d.s.startsWith(S.cal)) cnt[d.s] = (cnt[d.s] || 0) + 1; }));
  const first = (new Date(y, m - 1, 1).getDay() + 6) % 7, days = new Date(y, m, 0).getDate();
  let cells = ['Pzt', 'Sal', 'Çar', 'Per', 'Cum', 'Cmt', 'Paz'].map(d => `<div class="dow">${d}</div>`).join('');
  for (let i = 0; i < first; i++) cells += '<div class="day blank"></div>';
  for (let d = 1; d <= days; d++) {
    const k = `${S.cal}-${String(d).padStart(2, '0')}`, n = cnt[k];
    cells += n ? `<button class="day has ${S.day === k ? 'sel' : ''}" data-day="${k}"><span>${d}</span><b>${n} tur</b></button>` : `<div class="day"><span>${d}</span></div>`;
  }
  $('#calView').innerHTML = `<div class="calwrap"><div class="calhead"><button data-cal="-1" ${idx === 0 ? 'disabled' : ''} aria-label="Önceki ay">‹</button><h2>${MON[m - 1]} ${y}</h2><button data-cal="1" ${idx === months.length - 1 ? 'disabled' : ''} aria-label="Sonraki ay">›</button></div><div class="calgrid">${cells}</div></div>
  <p class="calhint">${S.day ? `<b>${fdate(S.day, 1)}</b> kalkışlı turlar aşağıda.` : 'Kalkış olan bir güne dokunun; o gün yola çıkan turlar listelenir.'}</p>`;
}

/* ---------- detay ---------- */
function openTour(id, push = true) {
  const t = BY[id]; if (!t) return;
  const dlg = $('#dlgTour');
  const dl = t.dates.map(d => `<a class="drow" target="_blank" rel="noopener" href="${tourUrl(t, d.s)}">${fdate(d.s, 1)}<span>${d.e && d.e !== d.s ? fdate(d.e) + ' dönüş' : ''}</span></a>`).join('');
  const msg = `Merhaba, "${t.title}" turu hakkında bilgi almak istiyorum. ${tourUrl(t)}`;
  $('#tourBody').innerHTML = `<button class="mx" data-close aria-label="Kapat">×</button>
  <div class="t-hero"><img src="${esc(t.img)}" alt=""><div><small>${esc(t.dest)}${t.air ? ' · ' + esc(t.air) : ''}</small><h2>${esc(t.title)}</h2></div></div>
  <div class="t-main"><div>
    ${t.desc ? `<h3>Genel bakış</h3><p class="desc">${esc(t.desc)}</p>` : ''}
    <div class="kv">
      <div><small>Süre</small><b>${t.nights ? `${t.nights} gece / ${t.days} gün` : '—'}</b></div>
      <div><small>Kalkış</small><b>${esc(t.from)}</b></div>
      <div><small>Konaklama</small><b>${esc(t.hotel || 'Program dahilinde')}</b></div>
      <div><small>Tur kodu</small><b>${esc(t.code)}</b></div>
    </div>
    ${t.places.length ? `<h3>Gezilecek yerler</h3><div class="places">${t.places.map(p => `<span>${esc(p)}</span>`).join('')}</div>` : ''}
    <p class="note">Gün gün program, dahil / hariç hizmetler ve rezervasyon için tur sayfasına geçin.</p>
  </div>
  <aside class="buy"><div class="price"><small>kişi başı, başlangıç</small><b>${fmoney(t.price)}<i>${sym(t)}</i></b></div>
    <h3 style="margin-top:18px;font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--mute)">${t.dates.length} kalkış tarihi</h3>
    <div class="dlist">${dl}</div>
    <div class="btns"><a class="go" target="_blank" rel="noopener" href="${tourUrl(t)}">Program ve rezervasyon <svg><use href="#i-arrow"/></svg></a>
      <a class="pill btn2" target="_blank" rel="noopener" href="${waLink(msg)}"><svg><use href="#i-wa"/></svg> WhatsApp ile sor</a></div>
    <div class="mini"><button data-fav="${esc(t.id)}"><svg><use href="#i-heart"/></svg><span>${fav.has(t.id) ? 'Seçimde' : 'Seçime ekle'}</span></button><button data-share="${esc(t.id)}"><svg><use href="#i-share"/></svg>Paylaş</button></div>
  </aside></div>`;
  if (!dlg.open) dlg.showModal();
  track('katalog_view_item', { ecommerce: { currency: t.cur || 'EUR', value: t.price, items: [{ item_id: t.id, item_name: t.title, item_category: t.dest, price: t.price, quantity: 1 }] } });
  if (push) history.replaceState(null, '', '#tur=' + id);
}
function openFromHash() { const m = location.hash.match(/tur=([^&]+)/); if (m) openTour(decodeURIComponent(m[1]), false); }

/* ---------- seçimler / teklif ---------- */
function agentBlock() {
  if (!agent) return '';
  return `<div class="agentbox"><b>Acente teklifi</b><label>Acente adı</label><input type="text" id="agName" value="${esc(agent.name || '')}" placeholder="Acente adınız">
  <label>Logo (teklif çıktısında görünür)</label><input type="file" id="agLogo" accept="image/*">${agent.logo ? `<img class="logo-prev" src="${agent.logo}" alt="">` : ''}</div>`;
}
function openFav() {
  const items = [...fav].map(id => BY[id]).filter(Boolean);
  const total = items.reduce((a, t) => a + pv(t), 0);
  $('#favBody').innerHTML = `<button class="mx" data-close aria-label="Kapat">×</button><div class="pad"><h2>Seçimlerim</h2>
  <p>${items.length ? 'Beğendiğiniz turlar; tek mesajda paylaşın veya teklif olarak yazdırın.' : 'Henüz tur seçmediniz. Kartlardaki kalp simgesiyle turları buraya ekleyin.'}</p>
  ${items.map(t => `<div class="favrow"><img src="${esc(t.img)}" alt=""><div><b>${esc(t.title)}</b><small>${esc(t.from)} · ${t.nights} gece · ${money(t)} den</small></div><button data-fav="${esc(t.id)}" aria-label="Kaldır">×</button></div>`).join('')}
  ${items.length ? `<div class="total"><span>${items.length} tur</span><span>${items.length ? money(items.reduce((a, t) => pv(t) < pv(a) ? t : a)) : ''} den</span></div>${agentBlock()}
  <div class="btns" style="margin-top:14px"><a class="pill gold" target="_blank" rel="noopener" href="${waLink(favMsg(items))}"><svg><use href="#i-wa"/></svg>WhatsApp ile gönder</a>
  <button class="pill btn2" data-copyfav><svg><use href="#i-share"/></svg>Listeyi kopyala</button>
  <button class="pill btn2" data-print><svg><use href="#i-print"/></svg>Teklifi yazdır / PDF</button></div>` : ''}</div>`;
  $('#dlgFav').showModal();
}
const favMsg = (items) => `Merhaba, şu turlar hakkında teklif almak istiyorum:\n\n` + items.map(t => `• ${t.title} — ${money(t)}'dan\n  ${tourUrl(t)}`).join('\n') + (agent?.name ? `\n\n${agent.name}` : '');
function printOffer() {
  const items = [...fav].map(id => BY[id]).filter(Boolean);
  const nm = agent?.name || 'PREXTOUR';
  $('#printSheet').innerHTML = `<div class="ps-head">${agent?.logo ? `<img src="${agent.logo}" alt="">` : `<img src="logo-prextour.png" alt="PREXTOUR" style="height:44px">`}<div style="text-align:right;font-size:12px">Tur teklifi<br>${new Date().toLocaleDateString('tr-TR')}</div></div>` +
    items.map(t => `<div class="ps-item"><img src="${esc(t.img)}" alt=""><div><h2>${esc(t.title)}</h2><p>${esc(t.from)} çıkışlı · ${t.nights} gece / ${t.days} gün · ${esc(t.hotel)}</p><p>Kalkışlar: ${t.dates.slice(0, 8).map(d => fdate(d.s, 1)).join(', ')}${t.dates.length > 8 ? '…' : ''}</p></div><b>${money(t)}</b></div>`).join('') +
    `<p class="ps-foot">Fiyatlar kişi başı, çift kişilik odada başlangıç fiyatıdır; kalkış tarihine göre değişebilir. Teklif bilgilendirme amaçlıdır.</p>`;
  setTimeout(() => window.print(), 250);
}

/* ---------- karşılaştırma ---------- */
function drawCmpBar() {
  $('#cmpBar').hidden = cmp.size === 0;
  $('#cmpTxt').textContent = `${cmp.size} tur seçildi` + (cmp.size < 2 ? ' · en az 2 seçin' : '');
  $('#cmpGo').disabled = cmp.size < 2; $('#cmpGo').style.opacity = cmp.size < 2 ? .5 : 1;
}
function openCmp() {
  const ts = [...cmp].map(id => BY[id]).filter(Boolean), minP = Math.min(...ts.map(pv));
  const row = (l, f) => `<tr><th>${l}</th>${ts.map(t => `<td>${f(t)}</td>`).join('')}</tr>`;
  $('#cmpBody').innerHTML = `<button class="mx" data-close aria-label="Kapat">×</button><div class="pad"><h2>Karşılaştır</h2><p>Seçtiğiniz turları yan yana görün.</p><div class="cmp-scroll"><table class="cmp-table">
  ${row('', t => `<img src="${esc(t.img)}" alt="">`)}${row('Tur', t => `<b>${esc(t.title)}</b>`)}
  ${row('Fiyat', t => `<span class="${pv(t) === minP ? 'best' : ''}">${money(t)}${pv(t) === minP ? ' · en uygun' : ''}</span>`)}
  ${row('Süre', t => `${t.nights} gece / ${t.days} gün`)}${row('Kalkış', t => esc(t.from))}${row('Konaklama', t => esc(t.hotel || '—'))}
  ${row('Havayolu', t => esc(t.air || '—'))}${row('Gezilecekler', t => esc(t.places.slice(0, 4).join(', ')))}
  ${row('En yakın tarihler', t => t.dates.slice(0, 3).map(d => fdate(d.s)).join(', '))}
  ${row('', t => `<a class="go" target="_blank" rel="noopener" href="${tourUrl(t)}">Tur sayfası</a>`)}
  </table></div></div>`;
  $('#dlgCmp').showModal();
}

/* ---------- acente ---------- */
function openAgent() {
  $('#agentBody').innerHTML = `<button class="mx" data-close aria-label="Kapat">×</button><div class="pad"><h2>Acente girişi</h2>
  ${agent ? `<p><b>${esc(agent.name || agent.code)}</b> olarak giriş yaptınız. Seçimlerim bölümünden kendi logonuzla teklif hazırlayabilirsiniz.</p><div class="btns"><button class="pill btn2" id="agOut">Çıkış yap</button></div>`
    : `<p>Acente kodunuzla giriş yapın; teklifleri kendi logonuz ve adınızla hazırlayın.</p><div class="codein"><input id="agCode" placeholder="ACENTE KODU" autocomplete="off"><button class="pill gold" id="agIn">Giriş</button></div><div class="err" id="agErr"></div>
    <p class="note">Acentemiz mi olmak istiyorsunuz? <a href="${waLink('Merhaba, acente olmak istiyorum.')}" target="_blank" rel="noopener">Bize yazın.</a></p>`}</div>`;
  $('#dlgAgent').showModal();
}
async function agentLogin() {
  const code = $('#agCode').value.trim().toUpperCase(); if (!code) return;
  let map = {}; try { map = await (await fetch(CFG.agents, { cache: 'no-cache' })).json(); } catch {}
  if (map[code]) { agent = { code, name: map[code], logo: '' }; store.set('agent', agent); agentUI(); $('#dlgAgent').close(); toast('Hoş geldiniz, ' + map[code]); }
  else $('#agErr').textContent = 'Kod tanınmadı. Kodunuzu kontrol edin.';
}
const agentUI = () => { $('#agentLabel').textContent = agent ? (agent.name || 'Acente') : 'Acente girişi'; };

/* ---------- ortak ---------- */
let tt; function toast(m) { const t = $('#toast'); t.textContent = m; t.classList.add('on'); clearTimeout(tt); tt = setTimeout(() => t.classList.remove('on'), 2200); }
function syncFav() {
  store.set('fav', [...fav]); const n = fav.size; $('#favCount').hidden = !n; $('#favCount').textContent = n;
  document.querySelectorAll('[data-fav]').forEach(b => { const on = fav.has(b.dataset.fav); b.classList.toggle('on', on); const s = b.querySelector('span'); if (s) s.textContent = on ? 'Seçimde' : 'Seçime ekle'; });
}
function toggleFav(id) { fav.has(id) ? fav.delete(id) : fav.add(id); syncFav(); if ($('#dlgFav').open) openFav(); }
function toggleCmp(id) {
  if (cmp.has(id)) cmp.delete(id); else { if (cmp.size >= 3) return toast('En fazla 3 tur karşılaştırılabilir'); cmp.add(id); }
  store.set('cmp', [...cmp]); drawCmpBar();
  document.querySelectorAll('[data-cmp]').forEach(b => b.classList.toggle('on', cmp.has(b.dataset.cmp)));
}
function writeHash() {
  if (location.hash.includes('tur=')) return;
  const p = new URLSearchParams(); if (S.q) p.set('q', S.q); if (S.dest) p.set('dest', S.dest); if (S.month) p.set('ay', S.month); if (S.sort !== 'date') p.set('sirala', S.sort); if (S.view !== 'grid') p.set('gorunum', S.view);
  history.replaceState(null, '', p.toString() ? '#' + p : location.pathname + location.search);
}
function readHash() {
  const p = new URLSearchParams(location.hash.slice(1));
  S.q = p.get('q') || ''; S.dest = p.get('dest') || ''; S.month = p.get('ay') || ''; S.sort = p.get('sirala') || 'date'; S.view = p.get('gorunum') || 'grid';
  $('#q').value = S.q;
}
function reset() {
  Object.assign(S, { q: '', dest: '', month: '', from: '', maxPrice: 0, nights: '', air: '', day: '' }); S.tags.clear();
  $('#q').value = ''; $('#fPrice').value = $('#fPrice').max; priceOut(); render();
}
const priceOut = () => { const r = $('#fPrice'); $('#priceOut').textContent = +r.value >= +r.max ? 'Sınırsız' : '≈ ' + fmoney(+r.value) + ' €'; };

/* ---------- olaylar ---------- */
function bindUI() {
  let qt; $('#q').addEventListener('input', e => { clearTimeout(qt); qt = setTimeout(() => { S.q = e.target.value; S.day = ''; render(); }, 160); });
  $('#sort').addEventListener('change', e => { S.sort = e.target.value; render(); });
  $('#q').addEventListener('change', e => { if (e.target.value) track('katalog_search', { search_term: e.target.value }); });
  $('#btnReset').onclick = reset;
  $('#btnFilters').onclick = () => { priceOut(); $('#dlgFilters').showModal(); };
  $('#fClear').onclick = () => { S.from = ''; S.nights = ''; S.air = ''; S.maxPrice = 0; S.tags.clear(); $('#fPrice').value = $('#fPrice').max; priceOut(); render(); };
  $('#fApply').onclick = () => $('#dlgFilters').close();
  $('#fPrice').addEventListener('input', e => { priceOut(); S.maxPrice = +e.target.value >= +e.target.max ? 0 : +e.target.value; render(); });
  $('#btnFav').onclick = openFav; $('#btnAgent').onclick = openAgent;
  $('#cmpGo').onclick = openCmp; $('#cmpClear').onclick = () => { cmp.clear(); store.set('cmp', []); drawCmpBar(); document.querySelectorAll('[data-cmp]').forEach(b => b.classList.remove('on')); };
  document.querySelectorAll('.seg button').forEach(b => b.onclick = () => { S.view = b.dataset.view; if (S.view === 'grid') S.day = ''; render(); });
  $('#dlgTour').addEventListener('close', () => { if (location.hash.includes('tur=')) history.replaceState(null, '', location.pathname + location.search); });
  document.querySelectorAll('dialog').forEach(d => d.addEventListener('click', e => { if (e.target === d) d.close(); }));
  agentUI(); syncFav(); drawCmpBar(); priceOut();

  document.addEventListener('click', async (e) => {
    const t = e.target.closest('[data-k],[data-open],[data-fav],[data-cmp],[data-day],[data-cal],[data-close],[data-share],[data-copyfav],[data-print],#agIn,#agOut');
    if (!t) return;
    const d = t.dataset;
    if (d.k) {
      const v = d.v;
      if (d.k === 'tag') S.tags.has(v) ? S.tags.delete(v) : S.tags.add(v);
      else if (d.k === 'dest') { S.dest = S.dest === v ? '' : v; S.day = ''; }
      else if (d.k === 'month') { S.month = S.month === v ? '' : v; S.day = ''; S.cal = ''; }
      else if (d.k === 'from') S.from = v; else if (d.k === 'nights') S.nights = v; else if (d.k === 'air') S.air = v;
      render();
    } else if (d.open) openTour(d.open);
    else if (d.fav) { e.preventDefault(); toggleFav(d.fav); }
    else if (d.cmp) toggleCmp(d.cmp);
    else if (d.day) { S.day = S.day === d.day ? '' : d.day; render(); if (S.day) $('#grid').scrollIntoView({ behavior: 'smooth', block: 'start' }); }
    else if (d.cal) { const ms = [...$('#calView').querySelectorAll('[data-cal]')]; const all = [...new Set(ALL.filter(x => match(x, { month: 1, day: 1 })).flatMap(x => x.dates.map(y => y.s.slice(0, 7))))].sort(); S.cal = all[Math.max(0, Math.min(all.length - 1, all.indexOf(S.cal) + +d.cal))]; S.day = ''; render(); }
    else if (t.hasAttribute('data-close')) t.closest('dialog').close();
    else if (d.share) {
      const x = BY[d.share], url = location.origin + location.pathname + '#tur=' + x.id;
      try { if (navigator.share) await navigator.share({ title: x.title, url }); else { await navigator.clipboard.writeText(url); toast('Bağlantı kopyalandı'); } } catch {}
    } else if (t.hasAttribute('data-copyfav')) { try { await navigator.clipboard.writeText(favMsg([...fav].map(i => BY[i]))); toast('Liste kopyalandı'); } catch { toast('Kopyalanamadı'); } }
    else if (t.hasAttribute('data-print')) printOffer();
    else if (t.id === 'agIn') agentLogin();
    else if (t.id === 'agOut') { agent = null; store.set('agent', null); agentUI(); $('#dlgAgent').close(); toast('Çıkış yapıldı'); }
  });
  document.addEventListener('change', (e) => {
    if (e.target.id === 'agName') { agent.name = e.target.value; store.set('agent', agent); agentUI(); }
    if (e.target.id === 'agLogo' && e.target.files[0]) {
      const f = e.target.files[0], r = new FileReader();
      r.onload = () => { const im = new Image(); im.onload = () => { const k = Math.min(1, 400 / im.width), c = document.createElement('canvas'); c.width = im.width * k; c.height = im.height * k; c.getContext('2d').drawImage(im, 0, 0, c.width, c.height); agent.logo = c.toDataURL('image/png'); store.set('agent', agent); openFav(); }; im.src = r.result; };
      r.readAsDataURL(f);
    }
  });
  document.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.id === 'agCode') agentLogin(); });
}
})();

/* topScroll: üst bar sabit, filtre barı altında yapışır */
(function topScroll(){const t=document.querySelector(".top");if(!t)return;const u=()=>{t.classList.toggle("scrolled",window.scrollY>30);document.documentElement.style.setProperty("--topH",t.offsetHeight+"px")};addEventListener("scroll",u,{passive:true});addEventListener("resize",u);u();})();
