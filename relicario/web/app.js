'use strict';
const TOKEN = document.querySelector('meta[name=token]').content;
const $ = (s, r = document) => r.querySelector(s);
const main = $('#main');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const ICON = {
  play: '<path d="M8 5v14l11-7z"/>',
  pause: '<path d="M8 5v14M16 5v14"/>',
  video: '<rect x="3" y="5" width="13" height="14" rx="2"/><path d="m16 10 5-3v10l-5-3"/>',
  shot: '<rect x="6" y="2.5" width="12" height="19" rx="2"/><path d="M9 7h6v6H9z"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  bulb: '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.5c.7.7 1 1.5 1 2.5h6c0-1 .3-1.8 1-2.5A6 6 0 0 0 12 3z"/>',
  gear: '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1"/>',
  menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
  show: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m10 9 5 3-5 3z"/>',
  star: '<path d="m12 3.5 2.6 5.3 5.9.9-4.3 4.1 1 5.8-5.2-2.7-5.2 2.7 1-5.8-4.3-4.1 5.9-.9z"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/>',
  down: '<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>',
  up: '<path d="M12 20V9M7 14l5-5 5 5M5 4h14"/>',
  trash: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>',
  close: '<path d="M6 6l12 12M18 6 6 18"/>',
  left: '<path d="m15 5-7 7 7 7"/>', right: '<path d="m9 5 7 7-7 7"/>',
  folder: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
  file: '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/>',
  send: '<path d="M4 12h12M12 6l6 6-6 6"/><path d="M20 4v16"/>',
  restore: '<path d="M4 12a8 8 0 1 0 2.5-5.8L4 8.5"/><path d="M4 4v4.5h4.5"/>',
  open: '<path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
  cal: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
  aperture: '<circle cx="12" cy="12" r="9"/><path d="m9 3.5 6.5 11M21 10H8.5M18 19 12 8.5M6 20.5l6-10.5M3 14h12.5M6 4.5 12 15"/>',
  image: '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-5-5L5 21"/>',
  device: '<rect x="7" y="2.5" width="10" height="19" rx="2"/><path d="M11 18.5h2"/>',
  disk: '<rect x="3" y="6" width="18" height="12" rx="2"/><path d="M7 14h.01M11 14h6"/>',
  pin: '<path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
  edit: '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="m13.5 6.5 4 4"/>',
  album: '<rect x="3" y="3" width="11" height="11" rx="2"/><path d="M10 21h9a2 2 0 0 0 2-2v-9"/><path d="M7 17h8a2 2 0 0 0 2-2V7"/>',
  archive: '<rect x="3" y="4" width="18" height="5" rx="1"/><path d="M5 9v10h14V9M10 13h4"/>',
  lock: '<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
  text: '<path d="M4 6h16M4 12h16M4 18h10"/>',
  people: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><circle cx="17" cy="9" r="2.5"/><path d="M16 14.5a5 5 0 0 1 5.5 5"/>',
  move: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M10 13h6M13 10l3 3-3 3"/>',
};
const svg = (n, cls = '') => `<svg viewBox="0 0 24 24" class="${cls}">${ICON[n]}</svg>`;
const fmtSize = b => {
  if (b == null || b < 0) return '—';
  const u = ['B', 'KB', 'MB', 'GB', 'TB']; let i = 0;
  while (b >= 1024 && i < 4) { b /= 1024; i++; }
  return `${b.toLocaleString(LOCALE, { maximumFractionDigits: i && b < 10 ? 1 : 0 })} ${u[i]}`;
};
const dDay = new Intl.DateTimeFormat(LOCALE, { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' });
const dFull = new Intl.DateTimeFormat(LOCALE, { dateStyle: 'medium', timeStyle: 'short' });
const dBig = new Intl.DateTimeFormat(LOCALE, { day: 'numeric', month: 'short', year: 'numeric' });
const dSmall = new Intl.DateTimeFormat(LOCALE, { weekday: 'short', hour: '2-digit', minute: '2-digit', timeZoneName: 'longOffset' });
const fmtDate = t => t ? dFull.format(new Date(t * 1000)) : '—';
const fmtDur = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
const n = x => Number(x).toLocaleString(LOCALE);
const plural = (k, one, many) => `${n(k)} ${k === 1 ? one : many}`;
const withOne = name => name.replace(/(\.[^.]*)?$/, ' (1)$1');
const enc = p => p.split('/').map(encodeURIComponent).join('/');

let G = +localStorage.getItem('g') || 1;  // biblioteca aberta: um aparelho ou aparelhos combinados
function withG(path) {
  if (!path.startsWith('/api/') && !path.startsWith('/drive/')) return path;
  return `${path}${path.includes('?') ? '&' : '?'}g=${G}`;
}
// Trocar de tela cancela as leituras da tela anterior: senão ela termina depois e escreve por cima da nova.
let NAV = new AbortController(), GEN = 0;
async function api(path, body, method) {
  method ||= body === undefined ? 'GET' : 'POST';
  const r = await fetch(withG(path), {
    method, headers: { 'X-Token': TOKEN, 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal: method === 'GET' && path !== '/api/job' ? NAV.signal : undefined,  // gravações nunca são canceladas
  });
  if (r.status === 401) { location.href = '/login'; throw new Error('Entre com a senha'); }
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.erro || r.statusText);
  return data;
}

function toast(msg) {
  const t = document.createElement('div');
  t.className = 'toast'; t.textContent = msg;
  document.body.append(t);
  setTimeout(() => t.remove(), 5000);
}
const safe = fn => async (...a) => { try { await fn(...a); } catch (e) { if (e.name !== 'AbortError') toast(e.message); } };

let leafletReady;
function loadLeaflet() {  // o Leaflet cria window.leaflet, por isso o nome diferente; o mapa só é carregado quando alguém abre um mapa
  leafletReady ??= new Promise((res, rej) => {
    const css = document.createElement('link');
    css.rel = 'stylesheet'; css.href = '/vendor/leaflet/leaflet.css';
    const js = document.createElement('script');
    js.src = '/vendor/leaflet/leaflet.js'; js.onload = () => res(window.L); js.onerror = rej;
    document.head.append(css, js);
  });
  return leafletReady;
}
const dark = matchMedia('(prefers-color-scheme: dark)').matches;
async function newMap(el, opts = {}) {
  const L = await loadLeaflet();
  const map = L.map(el, { zoomControl: !opts.mini, attributionControl: !opts.mini, ...opts });
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {  // sem chave de API; o tema escuro é um filtro no CSS
    maxZoom: 19, attribution: '© OpenStreetMap', className: dark ? 'tiles-dark' : '',
  }).addTo(map);
  return map;
}

// ---------- estado, rotas ----------
let ST = {}, LIST = [], VIEW = '', timer = null, MAPS = [];
const sel = new Set();
let selActions = () => [], lastSel = -1;

const COLL = {  // coleções que são uma linha do tempo
  fotos: { view: 'all', title: 'Fotos' }, videos: { view: 'videos', title: 'Vídeos' },
  favoritos: { view: 'fav', title: 'Favoritos' }, capturas: { view: 'shots', title: 'Capturas de tela e gravações' },
  recentes: { view: 'recent', title: 'Mais recentes', note: 'Pela data em que chegaram ao Relicário.' },
  arquivo: { view: 'archive', title: 'Arquivo', note: 'Fotos arquivadas saem da tela Fotos, mas continuam nos álbuns e na busca.' },
};
const views = {
  ...Object.fromEntries(Object.keys(COLL).map(k => [k, () => timeline(k)])),
  trancada: viewLocked, lugares: viewMap, pessoas: viewPeople, pessoa: viewPerson, albuns: viewAlbums, album: id => timeline('album', +id),
  drive: viewDrive, 'drive-recentes': () => viewDrive('', 'recentes'), 'drive-estrela': () => viewDrive('', 'estrela'),
  aparelhos: viewDevices, sugestoes: viewSugg, lixeira: () => viewTrash('fotos'), 'drive-lixeira': () => viewTrash('drive'),
  preferencias: viewPrefs, inicio: viewLauncher,
};

// ---------- dois apps: Fotos e Drive, escolhidos no início ----------
const APPS = {
  fotos: { name: 'Fotos', search: 'Buscar fotos e álbuns', nav: [
    ['fotos', 'Fotos', 'image'], ['lugares', 'Lugares', 'pin'], ['pessoas', 'Pessoas', 'people'], ['albuns', 'Álbuns', 'album'],
    ['videos', 'Vídeos', 'video'], ['favoritos', 'Favoritos', 'star'], ['capturas', 'Capturas e gravações', 'shot'],
    ['recentes', 'Mais recentes', 'clock'], ['arquivo', 'Arquivo', 'archive'], ['trancada', 'Pasta trancada', 'lock'],
    ['sugestoes', 'Sugestões', 'bulb'], ['lixeira', 'Lixeira', 'trash']], bottom: ['fotos', 'lugares', 'albuns', 'pessoas'] },
  drive: { name: 'Drive', search: 'Buscar no Drive', nav: [
    ['drive', 'Meu Drive', 'folder'], ['drive-recentes', 'Recentes', 'clock'], ['drive-estrela', 'Com estrela', 'star'],
    ['drive-lixeira', 'Lixeira', 'trash']], bottom: ['drive', 'drive-recentes', 'drive-estrela', 'drive-lixeira'] },
};
const SHARED = [['aparelhos', 'Aparelhos', 'device'], ['preferencias', 'Preferências', 'gear']];
const OWNER = { album: 'fotos', pessoa: 'fotos' };  // telas que não estão no menu, mas pertencem a um app
for (const [k, a] of Object.entries(APPS)) a.nav.forEach(([r]) => { OWNER[r] = k; });
let APP = localStorage.getItem('app') === 'drive' ? 'drive' : 'fotos';

function renderNav() {
  const a = APPS[APP], navKey = VIEW === 'album' ? 'albuns' : VIEW === 'pessoa' ? 'pessoas' : VIEW;
  const link = ([r, label, icon], cls = '') => `<a href="#/${r}" data-r="${r}" class="${r === navKey ? 'on' : ''} ${cls}">${svg(icon)}${label}</a>`;
  $('#nav').innerHTML = a.nav.map(i => link(i)).join('') + '<hr>' +
    SHARED.map(i => link(i, i[0] === 'preferencias' ? 'local-only' : '')).join('');
  $('#bottom').innerHTML = a.bottom.map(r => link(a.nav.find(i => i[0] === r))).join('') +
    `<button type="button" id="more">${svg('menu')}Mais</button>`;
  $('#more').onclick = () => $('#side').classList.toggle('open');
  $('#appname').textContent = VIEW === 'inicio' ? '' : a.name;
  $('#q').placeholder = a.search;
  document.body.classList.toggle('app-drive', APP === 'drive' && VIEW !== 'inicio');
  document.body.classList.toggle('launcher', VIEW === 'inicio');
}

async function viewLauncher() {
  const [{ items }, files] = await Promise.all([api('/api/media?limit=24'), api('/api/drive/recent').catch(() => [])]);
  const lib = ST.libs.find(l => l.id === G);
  main.innerHTML = `<div class="launch"><img src="/logo.svg" alt="" width="56" height="56"><h1>Relicário</h1>
    ${ST.libs.length > 1 ? `<label class="launch-lib">Ver <select class="field" id="lib2">${ST.libs.map(l =>
      `<option value="${l.id}" ${l.id === G ? 'selected' : ''}>${esc(l.name)}</option>`).join('')}</select></label>` : ''}
    <div class="apps">
      <a class="app-card" href="#/fotos" data-app="fotos">
        <div class="peek mosaic">${items.length ? items.filter(r => !r[2]).slice(0, 4).map(r => `<img src="/t/${r[0]}" alt="" loading="lazy">`).join('')
          : `<span class="muted">Nenhuma foto ainda</span>`}</div>
        <h2>Fotos</h2><p class="muted num">${plural(lib?.itens || 0, 'foto ou vídeo', 'fotos e vídeos')}</p></a>
      <a class="app-card drive" href="#/drive" data-app="drive">
        <div class="peek files">${files.slice(0, 4).map(f => `<div>${svg('file')}<span data-notr>${esc(f.name)}</span></div>`).join('')
          || `<span class="muted">Nenhum arquivo ainda</span>`}</div>
        <h2>Drive</h2><p class="muted">Documentos, áudios e arquivos do celular</p></a>
    </div>
    <div class="launch-links"><a href="#/aparelhos">${svg('device')}Aparelhos</a>${ST.local ? `<a href="#/preferencias">${svg('gear')}Preferências</a>` : ''}</div></div>`;
  if ($('#lib2')) $('#lib2').onchange = e => { G = +e.target.value; localStorage.setItem('g', G); route(); };
}


async function route() {
  NAV.abort();
  NAV = new AbortController();
  const gen = ++GEN;
  clearSel(); clearInterval(timer); clearTimeout(modelTimer);
  MAPS.forEach(m => m.remove()); MAPS = [];
  main.onclick = main.onchange = main.ondragover = main.ondragleave = main.ondrop = null;
  main.className = '';
  const [r, ...rest] = location.hash.slice(2).split('/');
  VIEW = views[r] ? r : 'inicio';
  if (OWNER[VIEW]) localStorage.setItem('app', APP = OWNER[VIEW]);  // Aparelhos e Preferências ficam no app que estava aberto
  renderNav();
  $('#side').classList.remove('open');
  try {
    ST = await api('/api/state');
    if (!ST.libs.some(l => l.id === G)) G = ST.libs[0]?.id || 1;
    document.querySelectorAll('.local-only').forEach(e => e.hidden = !ST.local);
    libSelect(); vaultInfo();
    if (ST.job?.running) pollJob();
    if (!ST.cofre) return viewSetup();
    await views[VIEW](decodeURIComponent(rest.join('/')));
  } catch (e) {
    if (gen !== GEN || e.name === 'AbortError') return;  // erro de uma tela que já foi trocada
    main.innerHTML = `<div class="empty"><h2>Algo deu errado</h2>${esc(e.message)}</div>`;
  }
}
addEventListener('hashchange', route);
$('#menu-btn').onclick = () => $('#side').classList.toggle('open');
let qTimer;
$('#q').oninput = () => {
  clearTimeout(qTimer);
  qTimer = setTimeout(() => (COLL[VIEW] || VIEW === 'drive' || VIEW === 'albuns') ? route() : (location.hash = APP === 'drive' ? '#/drive' : '#/fotos'), 300);
};

function vaultInfo() {
  const s = ST.stats, el = $('#vault-info');
  if (!s) { el.innerHTML = ''; return; }
  const used = 1 - s.livre / s.total;
  const lib = ST.libs.find(l => l.id === G);  // o rodapé fala do aparelho aberto; no Drive, só do espaço no HD
  el.innerHTML = `${APP === 'fotos' && lib ? `${plural(lib.itens, 'foto ou vídeo', 'fotos e vídeos')}<br>` : ''}
    <div class="bar"><i style="width:${(used * 100).toFixed(1)}%"></i></div>
    <span class="num">${fmtSize(s.livre)} livres de ${fmtSize(s.total)}</span>`;
}

async function pickFolder() {
  if (window.pywebview?.api) return await window.pywebview.api.pick_folder();
  return prompt(tr('Caminho da pasta (ex.: E:\\Relicario)'));
}

function viewSetup() {
  main.innerHTML = `<div class="empty"><img src="/logo.svg" width="72" height="72" alt="">
    <h2>Onde guardar suas fotos?</h2>
    <p>Escolha uma pasta no HD ou SSD externo. O Relicário cria nela as pastas Fotos, Drive e Lixeira.</p>
    ${ST.faltando ? `<p>A pasta <b>${esc(ST.faltando)}</b> não foi encontrada. O HD está conectado?</p>` : ''}
    ${ST.local ? '<p style="margin-top:16px"><button class="btn primary" id="pick">Escolher pasta</button></p>'
               : '<p>Escolha a pasta no computador onde o Relicário está aberto.</p>'}</div>`;
  if (ST.local) $('#pick').onclick = chooseVault;
}
const chooseVault = safe(async () => {
  const p = await pickFolder();
  if (p) { await api('/api/vault', { path: p }); location.hash = '#/fotos'; route(); }
});

// ---------- seleção ----------
function clearSel() {
  sel.clear(); lastSel = -1;
  document.querySelectorAll('.sel').forEach(e => e.classList.remove('sel'));
  document.querySelectorAll('.list input:checked').forEach(e => e.checked = false);
  main.classList.remove('selecting');
  renderSelbar();
}
function renderSelbar() {
  const bar = $('#selbar');
  if (!sel.size) { bar.hidden = true; return; }
  bar.hidden = false;
  bar.innerHTML = `<b class="num">${plural(sel.size, 'selecionado', 'selecionados')}</b>` +
    selActions().map((a, i) => `<button class="btn ${a.cls || ''}" data-a="${i}" title="${esc(a.label)}">${a.icon ? svg(a.icon) : ''}<span>${a.label}</span></button>`).join('') +
    `<button class="icon-btn" data-a="x" aria-label="Limpar seleção">${svg('close')}</button>`;
  bar.onclick = e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.a === 'x') return clearSel();
    safe(selActions()[+b.dataset.a].fn)();
  };
}
function toggleTile(i, range) {
  const ids = range && lastSel >= 0 ? LIST.slice(Math.min(lastSel, i), Math.max(lastSel, i) + 1).map(r => r[0]) : [LIST[i][0]];
  const on = range ? true : !sel.has(LIST[i][0]);
  ids.forEach(id => on ? sel.add(id) : sel.delete(id));
  ids.forEach(id => document.querySelectorAll(`.tile[data-id="${id}"]`).forEach(t => t.classList.toggle('sel', on)));
  lastSel = i;
  main.classList.toggle('selecting', sel.size > 0);
  renderSelbar();
}
const ids = () => [...sel];
const flag = (f, on) => async () => { await api('/api/media/flag', { ids: ids(), flag: f, on }); route(); };
function mediaActions(view, album) {
  return () => [
    { label: 'Favoritar', icon: 'star', fn: flag('fav', 1) },
    { label: 'Adicionar a álbum', icon: 'album', fn: () => addToAlbum(ids()) },
    { label: 'Apresentação', icon: 'show', fn: () => showFlow(LIST.filter(r => sel.has(r[0]))) },
    album ? { label: 'Tirar do álbum', icon: 'close', fn: async () => { await api('/api/albums/remove', { id: album, ids: ids() }); route(); } } : null,
    view === 'archive' ? { label: 'Desarquivar', icon: 'archive', fn: flag('archived', 0) }
                       : { label: 'Arquivar', icon: 'archive', fn: flag('archived', 1) },
    view === 'locked' ? { label: 'Tirar da Pasta trancada', icon: 'lock', fn: flag('locked', 0) }
                      : { label: 'Pasta trancada', icon: 'lock', fn: flag('locked', 1) },
    { label: 'Enviar para aparelho', icon: 'send', fn: () => sendFlow(ids().map(m => ({ m }))) },
    { label: 'Lixeira', icon: 'trash', cls: 'danger', fn: async () => { await api('/api/media/trash', { ids: ids() }); route(); } },
  ].filter(Boolean);
}

// ---------- linha do tempo ----------
const tileH = () => innerWidth < 760 ? 120 : 200;
function tileHTML(i, badge = '') {
  const [id, , video, ratio, dur, fav] = LIST[i];
  const w = Math.max(0.5, Math.min(ratio, 3));
  return `<div class="tile${sel.has(id) ? ' sel' : ''}" data-i="${i}" data-id="${id}" style="flex:${w} 1 ${Math.round(w * tileH())}px">
    <img loading="lazy" decoding="async" src="/t/${id}" alt="" onerror="this.outerHTML='<span class=ext>${video ? 'vídeo' : 'sem prévia'}</span>'">
    ${video ? `<span class="dur">${svg('play')}${dur ? fmtDur(dur) : ''}</span>` : ''}
    ${fav ? `<svg class="fav" viewBox="0 0 24 24">${ICON.star}</svg>` : ''}${badge}<i class="check"></i></div>`;
}
function tileClicks() {
  main.onclick = e => {
    const t = e.target.closest('.tile');
    if (!t) return;
    const i = +t.dataset.i;
    if (e.target.closest('.check') || sel.size || e.ctrlKey || e.shiftKey) toggleTile(i, e.shiftKey);
    else openViewer(i);
  };
}

function renderDays(tl, items, emptyHTML) {
  if (!items.length) { tl.innerHTML = `<div class="empty">${emptyHTML}</div>`; return; }
  const months = []; let m, d;
  items.forEach((it, i) => {
    const dt = new Date(it[1] * 1000), mk = dt.getFullYear() * 12 + dt.getMonth(), dk = dt.toDateString();
    if (!m || m.k !== mk) { months.push(m = { k: mk, days: [], w: 0 }); d = null; }
    if (!d || d.k !== dk) m.days.push(d = { k: dk, date: dt, idx: [] });
    d.idx.push(i); m.w += Math.max(0.5, Math.min(it[3], 3));
  });
  // Mês só é desenhado quando chega perto da tela: abre rápido com 100 mil fotos.
  const H = tileH(), W = tl.clientWidth || 1000;
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return;
    io.unobserve(e.target);
    e.target.innerHTML = e.target._m.days.map(day => `<div class="day"><h3>${dDay.format(day.date)}</h3>
      <div class="grid">${day.idx.map(i => tileHTML(i)).join('')}</div></div>`).join('');
    e.target.style.minHeight = '';
  }), { rootMargin: '1500px 0px' });
  for (const mo of months) {
    const s = document.createElement('section');
    s.className = 'month'; s._m = mo;
    s.style.minHeight = `${Math.ceil(mo.w * H / W) * (H + 4) + mo.days.length * 48}px`;
    tl.append(s); io.observe(s);
  }
}

function memories() {  // "Neste dia": mesmo dia e mês, anos anteriores
  const now = new Date(), years = new Map();
  LIST.forEach((it, i) => {
    const d = new Date(it[1] * 1000);
    if (d.getDate() === now.getDate() && d.getMonth() === now.getMonth() && d.getFullYear() < now.getFullYear()) {
      const y = now.getFullYear() - d.getFullYear();
      if (!years.has(y)) years.set(y, i);
    }
  });
  if (!years.size) return '';
  return `<div class="memories">${[...years].map(([y, i]) => `<button class="memory" data-i="${i}">
    <img src="/t/${LIST[i][0]}" alt="" loading="lazy"><span>${y === 1 ? 'Há 1 ano' : `Há ${y} anos`}</span></button>`).join('')}</div>`;
}

async function timeline(key, album, person) {
  const c = COLL[key] || {}, view = album ? 'album' : person ? 'search' : c.view || key;
  const q = $('#q').value.trim();
  const { items } = await api(`/api/media?view=${view}&q=${encodeURIComponent(q)}${album ? `&album=${album}` : ''}${person ? `&person=${person}` : ''}`);
  LIST = items; selActions = mediaActions(view, album);
  let title = q ? `Busca: ${q}` : c.title, extra = '';
  if (album) {
    const a = (await api('/api/albums')).find(x => x.id === album);
    if (!a) return (location.hash = '#/albuns');
    title = a.name;
    extra = `<button class="btn primary" id="slide">${svg('show')}Apresentação</button><button class="btn" id="ren">${svg('edit')}Renomear</button><button class="btn danger" id="del">Excluir álbum</button>`;
  }
  main.innerHTML = `<div class="head"><h1>${esc(title)}</h1>
    <span class="muted num">${plural(items.length, 'item', 'itens')}</span>${extra}
    ${view === 'all' ? `<label class="btn">${svg('up')}Enviar fotos<input type="file" id="up" multiple accept="image/*,video/*" hidden></label>` : ''}</div>
    ${c.note ? `<p class="muted" style="margin:-8px 0 16px">${c.note}</p>` : ''}
    ${view === 'all' && !q ? memories() : ''}<div id="tl"></div>`;
  if ($('#up')) $('#up').onchange = e => uploadMedia([...e.target.files]);
  if (album) {
    $('#slide').onclick = safe(() => showFlow(LIST, title));
    $('#ren').onclick = safe(async () => { const name = await ask('Renomear álbum', 'Nome', title); if (name) { await api('/api/albums/rename', { id: album, name }); route(); } });
    $('#del').onclick = safe(async () => {
      if (await confirmDlg('Excluir álbum?', 'Só o álbum é excluído. As fotos continuam no Relicário.', 'Excluir álbum')) {
        await api('/api/albums/delete', { id: album }); location.hash = '#/albuns';
      }
    });
  }
  document.querySelectorAll('.memory').forEach(b => b.onclick = () => openViewer(+b.dataset.i));
  tileClicks();
  renderDays($('#tl'), items, q ? '<h2>Nada encontrado</h2>' : view === 'all'
    ? '<h2>Nenhuma foto ainda</h2>Conecte o celular ou o cartão da câmera e abra <a href="#/aparelhos">Aparelhos</a>.'
    : '<h2>Nada aqui ainda</h2>');
}

// ---------- pasta trancada ----------
async function viewLocked() {
  if (ST.destrancado) {
    await timeline('locked');
    $('.head').insertAdjacentHTML('beforeend', `<button class="btn" id="lk">${svg('lock')}Trancar</button>`);
    $('h1').textContent = 'Pasta trancada';
    $('#lk').onclick = safe(async () => { await api('/api/locked/lock', {}); route(); });
    return;
  }
  main.innerHTML = `<div class="empty"><div class="big-icon">${svg('lock')}</div><h2>Pasta trancada</h2>
    <p>O que você move para cá some de Fotos, álbuns, busca e mapa. Para ver, é preciso o PIN.</p>
    <form id="pinf" class="pin-form"><input class="field" type="password" inputmode="numeric" id="pin" placeholder="${ST.tem_pin ? 'PIN' : 'Crie um PIN (4 a 12 números)'}" autocomplete="off" required>
    <button class="btn primary">${ST.tem_pin ? 'Abrir' : 'Criar PIN'}</button></form>
    <p class="muted" style="margin-top:16px">Os arquivos continuam na pasta do HD; o PIN protege dentro do Relicário e no acesso pela rede.</p></div>`;
  $('#pin').focus();
  $('#pinf').onsubmit = safe(async e => {
    e.preventDefault();
    const pin = $('#pin').value;
    if (!ST.tem_pin) await api('/api/locked/pin', { pin });
    await api('/api/locked/unlock', { pin });
    route();
  });
}

// ---------- pessoas (IA de rostos, no computador) ----------
async function viewPeople() {
  if (!ST.ia.pessoas) {
    main.innerHTML = `<div class="empty"><div class="big-icon">${svg('people')}</div><h2>Pessoas</h2>
      <p>Agrupa as fotos por rosto, como no Google Fotos. A IA roda só neste computador; as fotos não saem daqui.</p>
      ${ST.local ? '<p style="margin-top:16px"><a class="btn primary" href="#/preferencias">Baixar a IA de Pessoas (16 MB)</a></p>'
                 : '<p>Ative no computador onde o Relicário está aberto, em Preferências.</p>'}</div>`;
    return;
  }
  const people = await api('/api/people');
  main.innerHTML = `<div class="head"><h1>Pessoas</h1><button class="btn" id="scan">${svg('people')}Procurar pessoas nas fotos novas</button></div>
    ${people.length ? `<div class="people">${people.map(p => `<a class="person" href="#/pessoa/${p.id}">
      <img src="/face/${p.cover}" alt="" loading="lazy"><b>${p.name ? esc(p.name) : '<span class="muted">Adicionar nome</span>'}</b>
      <span class="muted num">${plural(p.itens, 'foto', 'fotos')}</span></a>`).join('')}</div>`
      : '<div class="empty"><h2>Nenhuma pessoa ainda</h2>Depois de cada backup, as fotos novas são analisadas. Uma pessoa aparece aqui quando está em 3 fotos ou mais.</div>'}`;
  $('#scan').onclick = safe(async () => { await api('/api/ai/faces', {}); pollJob(); });
}
async function viewPerson(id) {
  const p = await api(`/api/people/${id}`);
  await timeline('pessoa', null, +id);
  $('h1').innerHTML = p.name ? esc(p.name) : '<span class="muted">Adicionar nome</span>';
  $('.head').insertAdjacentHTML('afterbegin', `<img class="face-lg" src="/face/${p.cover}" alt="">`);
  $('.head').insertAdjacentHTML('beforeend', `<button class="btn" id="pn">${svg('edit')}${p.name ? 'Renomear' : 'Dar nome'}</button>
    <button class="btn" id="pm">É a mesma pessoa que…</button><button class="btn" id="ph">Ocultar</button>`);
  const rename = safe(async () => {
    const name = await ask(p.name ? 'Renomear' : 'Quem é?', 'Nome', p.name || '');
    if (name !== null) { await api('/api/people/rename', { id: +id, name }); route(); }
  });
  $('h1').onclick = $('#pn').onclick = rename;
  $('#ph').onclick = safe(async () => {
    if (await confirmDlg('Ocultar pessoa?', 'Ela some da tela Pessoas. As fotos continuam onde estão.', 'Ocultar')) {
      await api('/api/people/hide', { id: +id, on: true }); location.hash = '#/pessoas';
    }
  });
  $('#pm').onclick = safe(async () => {
    const others = (await api('/api/people')).filter(o => o.id !== +id);
    const v = await dialog(`<h2>É a mesma pessoa que…</h2><div class="picker">${others.map(o =>
      `<button value="${o.id}"><img src="/face/${o.cover}" alt="">${o.name ? esc(o.name) : 'Sem nome'} <span class="muted num">${n(o.itens)}</span></button>`).join('')
      || '<p class="muted" style="padding:12px">Nenhuma outra pessoa.</p>'}</div>
      <div class="acts"><button class="btn" value="">Cancelar</button></div>`);
    if (v) { await api('/api/people/merge', { id: +id, into: +v }); location.hash = `#/pessoa/${v}`; }
  });
}

// ---------- álbuns ----------
async function viewAlbums() {
  const q = $('#q').value.trim().toLowerCase();
  let albums = await api('/api/albums');
  const sort = localStorage.getItem('albumSort') || 'recente';
  if (q) albums = albums.filter(a => a.name.toLowerCase().includes(q));
  albums.sort(sort === 'titulo' ? (a, b) => a.name.localeCompare(b.name, LOCALE)
    : sort === 'modificado' ? (a, b) => b.changed - a.changed : (a, b) => (b.recente || 0) - (a.recente || 0));
  main.innerHTML = `<div class="head"><h1>Álbuns</h1>
    <select class="field" id="sort" style="width:auto"><option value="recente">Foto mais recente</option>
      <option value="modificado">Última modificação</option><option value="titulo">Título do álbum</option></select>
    <button class="btn primary" id="new">${svg('album')}Criar álbum</button></div>
    <div class="albums">${albums.map(a => `<a class="album" href="#/album/${a.id}">
      <div class="cover">${a.capa ? `<img src="/t/${a.capa}" alt="" loading="lazy">` : ''}</div>
      <b>${esc(a.name)}</b><span class="muted num">${plural(a.itens, 'item', 'itens')}</span></a>`).join('')}</div>
    ${albums.length ? '' : `<div class="empty"><h2>${q ? 'Nenhum álbum com esse nome' : 'Os álbuns criados por você são exibidos aqui'}</h2>
      Selecione fotos e use "Adicionar a álbum", ou crie um álbum vazio.</div>`}`;
  $('#sort').value = sort;
  $('#sort').onchange = e => { localStorage.setItem('albumSort', e.target.value); route(); };
  $('#new').onclick = safe(async () => {
    const name = await ask('Criar álbum', 'Nome do álbum');
    if (name) location.hash = `#/album/${(await api('/api/albums', { name })).id}`;
  });
}
async function addToAlbum(mids) {
  const albums = await api('/api/albums');
  const v = await dialog(`<h2>Adicionar a álbum</h2><div class="picker">
      <button value="novo">${svg('album')}Novo álbum…</button>
      ${albums.map(a => `<button value="${a.id}">${a.capa ? `<img src="/t/${a.capa}" alt="">` : svg('album')}${esc(a.name)} <span class="muted num">${n(a.itens)}</span></button>`).join('')}</div>
    <div class="acts"><button class="btn" value="">Cancelar</button></div>`);
  if (!v) return;
  if (v === 'novo') {
    const name = await ask('Novo álbum', 'Nome do álbum');
    if (name) await api('/api/albums', { name, ids: mids });
  } else await api('/api/albums/add', { id: +v, ids: mids });
  toast('Adicionado ao álbum.');
  clearSel();
}

// ---------- lugares (mapa) ----------
async function viewMap(at = '') {  // at = 'lat,lon': abre centrado num lugar (clique no mapa da foto)
  const [pts, { items }] = await Promise.all([api('/api/map'), api('/api/media?view=search')]);
  const byId = new Map(items.map(r => [r[0], r]));
  main.className = 'full';
  main.innerHTML = `<div id="bigmap"></div><div class="map-panel" id="mp" hidden></div>
    ${pts.length ? '' : '<div class="map-empty">Nenhuma foto com localização aqui ainda.</div>'}`;
  const L = await loadLeaflet(), map = await newMap($('#bigmap'), { worldCopyJump: true });
  MAPS.push(map);
  const focus = at.split(',').map(Number);
  if (focus.length === 2 && focus.every(Number.isFinite)) {
    map.setView(focus, 17);
    L.circleMarker(focus, { radius: 9, color: '#fff', weight: 2, fillColor: '#ea4335', fillOpacity: 1 }).addTo(map);
  } else if (pts.length) map.fitBounds(pts.map(p => [p[1], p[2]]), { padding: [40, 40], maxZoom: 15 });
  else map.setView([-15, -50], 4);
  const layer = L.layerGroup().addTo(map);
  // Agrupa por células de 72 px na tela, como a galeria do celular: uma miniatura com a contagem.
  const draw = () => {
    layer.clearLayers();
    const b = map.getBounds().pad(0.3), cells = new Map();
    for (const p of pts) {
      if (!b.contains([p[1], p[2]])) continue;
      const xy = map.latLngToContainerPoint([p[1], p[2]]), k = `${Math.floor(xy.x / 72)}:${Math.floor(xy.y / 72)}`;
      (cells.get(k) || cells.set(k, []).get(k)).push(p);
    }
    for (const c of cells.values()) {
      const lat = c.reduce((a, p) => a + p[1], 0) / c.length, lon = c.reduce((a, p) => a + p[2], 0) / c.length;
      const icon = L.divIcon({ className: '', iconSize: [56, 56], iconAnchor: [28, 28],
        html: `<div class="mpin"><img src="/t/${c[0][0]}" alt="">${c.length > 1 ? `<b>${n(c.length)}</b>` : ''}</div>` });
      L.marker([lat, lon], { icon }).addTo(layer).on('click', () => {
        if (c.length > 1 && map.getZoom() < 17) map.fitBounds(c.map(p => [p[1], p[2]]), { padding: [60, 60], maxZoom: 18 });
        else showPanel(c);
      });
    }
  };
  const showPanel = c => {
    LIST = c.map(p => byId.get(p[0])).filter(Boolean).sort((a, b) => b[1] - a[1]);
    selActions = mediaActions('all');
    const mp = $('#mp');
    mp.hidden = false;
    mp.innerHTML = `<div class="row"><b>${plural(LIST.length, 'foto', 'fotos')}</b><button class="icon-btn" id="mpx">${svg('close')}</button></div>
      <div class="grid">${LIST.map((_, i) => tileHTML(i)).join('')}</div>`;
    $('#mpx').onclick = () => { mp.hidden = true; clearSel(); };
  };
  map.on('moveend', draw);
  map.on('click', () => { $('#mp').hidden = true; });
  draw();
  tileClicks();
  if (focus.length === 2 && focus.every(Number.isFinite)) {  // fotos tiradas a até 150 m dali
    const near = pts.filter(p => map.distance(focus, [p[1], p[2]]) <= 150);
    if (near.length) showPanel(near);
  }
}

// ---------- envio de arquivos (upload) ----------
function put(url, file, onprog) {
  return new Promise((res, rej) => {
    const x = new XMLHttpRequest();
    x.open('PUT', withG(url));
    x.setRequestHeader('X-Token', TOKEN);
    x.upload.onprogress = e => onprog(e.loaded);
    x.onload = () => x.status < 300 ? res(JSON.parse(x.responseText)) : rej(new Error(JSON.parse(x.responseText || '{}').erro || 'Falha no envio'));
    x.onerror = () => rej(new Error('A conexão caiu durante o envio'));
    x.send(file);
  });
}
async function uploadAll(files, urlFor) {
  const box = $('#job'), total = files.reduce((a, f) => a + f.size, 0) || 1;
  let sent = 0;
  const errors = [];
  box.hidden = false;
  for (const [k, f] of files.entries()) {
    const draw = cur => box.innerHTML = `<div class="row"><b>Enviando ${k + 1} de ${files.length}</b>
      <span class="num muted">${Math.round((sent + cur) / total * 100)}%</span></div>
      <div class="bar"><i style="width:${(sent + cur) / total * 100}%"></i></div><div class="cur">${esc(f.name)}</div>`;
    draw(0);
    try { await put(urlFor(f), f, draw); } catch (e) { errors.push(`${f.name}: ${e.message}`); }
    sent += f.size;
  }
  box.hidden = true;
  if (errors.length) toast(errors.join('\n'));
}
const uploadMedia = files => uploadAll(files, f => `/api/media/upload?name=${encodeURIComponent(f.name)}&mtime=${Math.floor(f.lastModified / 1000)}`).then(route);

// ---------- visualizador ----------
let VI = 0, vChanged = false, infoMap = null;
const viewer = $('#viewer');
function openViewer(i) {
  VI = i; vChanged = false;
  viewer.innerHTML = `<div class="vt">
      <button class="icon-btn left" data-v="close" aria-label="Fechar">${svg('close')}</button>
      <button class="icon-btn" data-v="fav" aria-label="Favoritar (F)">${svg('star')}</button>
      <a class="icon-btn" data-v="down" aria-label="Baixar original" download>${svg('down')}</a>
      <button class="icon-btn" data-v="archive" aria-label="Arquivar">${svg('archive')}</button>
      <button class="icon-btn" data-v="info" aria-label="Informações (I)">${svg('info')}</button>
      <button class="icon-btn" data-v="trash" aria-label="Mover para a lixeira (Delete)">${svg('trash')}</button></div>
    <button class="nav prev" data-v="prev" aria-label="Anterior">${svg('left')}</button>
    <button class="nav next" data-v="next" aria-label="Próxima">${svg('right')}</button>
    <div class="stage"></div><aside class="info" hidden></aside>`;
  viewer.showModal();
  if (localStorage.getItem('info') === '1') { $('.info', viewer).hidden = false; viewer.classList.add('with-info'); }
  show();
}
function show() {
  const [id, , video, , , fav] = LIST[VI];
  $('.stage', viewer).innerHTML = video ? `<video src="/p/${id}" controls autoplay playsinline></video>` : `<img src="/p/${id}" alt="" draggable="false">`;
  setupZoom();
  $('[data-v=fav] svg', viewer).classList.toggle('filled', !!fav);
  $('[data-v=down]', viewer).href = `/f/${id}`;
  $('.prev', viewer).hidden = VI === 0;
  $('.next', viewer).hidden = VI >= LIST.length - 1;
  const nx = LIST[VI + 1];
  if (nx && !nx[2]) new Image().src = `/p/${nx[0]}`;
  if (!$('.info', viewer).hidden) safe(info)();
}
const num = (x, d = 1) => Number(x).toLocaleString(LOCALE, { maximumFractionDigits: d });
async function info() {
  const id = LIST[VI][0], r = await api(`/api/media/${id}`), m = r.meta || {};
  if (LIST[VI]?.[0] !== id) return;
  const exp = m.ExposureTime ? (m.ExposureTime < 1 ? `1/${Math.round(1 / m.ExposureTime)}` : `${num(m.ExposureTime)} s`) : '';
  const cam = [m.FNumber && `ƒ/${num(m.FNumber)}`, exp, m.FocalLength && `${num(m.FocalLength)} mm`,
    (m.ISOSpeedRatings || m.PhotographicSensitivity) && `ISO${m.ISOSpeedRatings || m.PhotographicSensitivity}`].filter(Boolean).join('  ');
  const mp = r.w && r.h ? `${Math.round(r.w * r.h / 1e6)} MP  ` : '';
  const row = (icon, a, b = '', edit = '') => `<div class="irow">${svg(icon)}<div><div>${a}</div>${b ? `<div class="muted">${b}</div>` : ''}</div>${edit}</div>`;
  const pen = what => `<button class="icon-btn sm" data-e="${what}" aria-label="Editar">${svg('edit')}</button>`;
  const d = new Date(r.taken * 1000);
  const where = r.place || (r.lat != null ? `${num(r.lat, 5)}, ${num(r.lon, 5)}` : 'Sem local');
  $('.info', viewer).innerHTML = `<h2>Detalhes</h2>
    <textarea class="caption" id="cap" placeholder="Adicionar uma descrição" rows="1">${esc(r.caption || '')}</textarea>
    ${row('cal', dBig.format(d), dSmall.format(d), pen('date'))}
    ${r.make || r.model || cam ? row('aperture', esc([r.make, r.model].filter(Boolean).join(' ') || 'Câmera'), esc(cam)) : ''}
    ${row(r.kind === 'video' ? 'play' : 'image', esc(r.name), `${mp}${r.w ? `${r.w} × ${r.h}` : ''}${r.duration ? `  ${fmtDur(r.duration)}` : ''}`)}
    ${row('device', `Veio de ${esc(r.source || 'outro lugar')}`, `Guardado em ${fmtDate(r.added)}`)}
    ${row('disk', `Guardado no HD (${fmtSize(r.size)})`, `Qualidade original<br><span class="path">${esc(r.path)}</span>`)}
    ${r.people.length ? `<div class="irow">${svg('people')}<div><div>Pessoas</div><div class="chips">${r.people.map(p =>
      `<a href="#/pessoa/${p.id}" class="chip"><img src="/face/${p.face}" alt="">${p.name ? esc(p.name) : 'Sem nome'}</a>`).join('')}</div></div></div>` : ''}
    ${r.albums.length ? row('album', r.albums.map(a => `<a href="#/album/${a.id}">${esc(a.name)}</a>`).join(', ')) : ''}
    ${row('pin', esc(where), r.place && r.lat != null ? `${num(r.lat, 5)}, ${num(r.lon, 5)}` : '', pen('place'))}
    ${r.lat != null ? `<div class="minimap" id="mm" title="Ver no mapa do Relicário"></div>
      <a class="maplink" href="https://www.google.com/maps/search/?api=1&query=${r.lat},${r.lon}" target="_blank" rel="noopener">${svg('open')}Abrir no Google Maps</a>` : ''}
    <details><summary>Todos os metadados</summary><dl>${Object.entries(m).map(([k, v]) =>
      `<dt>${esc(k)}</dt><dd>${esc(Array.isArray(v) ? v.join(', ') : v)}</dd>`).join('')}</dl></details>`;
  const cap = $('#cap', viewer);
  const fit = () => { cap.style.height = 'auto'; cap.style.height = `${cap.scrollHeight}px`; };
  fit(); cap.oninput = fit;
  cap.onchange = safe(() => api('/api/media/edit', { id, fields: { caption: cap.value.trim() } }));
  viewer.querySelectorAll('[data-e]').forEach(b => b.onclick = safe(() => (b.dataset.e === 'date' ? editDate : editPlace)(r)));
  infoMap?.remove(); infoMap = null;
  if (r.lat != null) {
    const L = await loadLeaflet();
    infoMap = await newMap($('#mm', viewer), { mini: true, dragging: false, scrollWheelZoom: false, doubleClickZoom: false });
    infoMap.setView([r.lat, r.lon], 15);
    infoMap.on('click', () => { viewer.close(); location.hash = `#/lugares/${r.lat},${r.lon}`; });
    L.circleMarker([r.lat, r.lon], { radius: 8, color: '#fff', weight: 2, fillColor: '#ea4335', fillOpacity: 1 }).addTo(infoMap);
  }
}
async function editDate(r) {
  const local = new Date(r.taken * 1000 - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 16);
  const v = await dialog(`<h2>Editar data e hora</h2><input class="field" type="datetime-local" id="dt" value="${local}">
    <p class="muted">Muda só no Relicário. O arquivo original não é alterado.</p>
    <div class="acts"><button class="btn" value="">Cancelar</button><button class="btn primary" value="ok">Salvar</button></div>`);
  if (v !== 'ok') return;
  const t = Math.floor(new Date($('#dt', dlg).value).getTime() / 1000);
  if (!t) return;
  await api('/api/media/edit', { id: r.id, fields: { taken: t } });
  vChanged = true; info();
}
async function editPlace(r) {
  let lat = r.lat, lon = r.lon, mk;
  const v = await dialog(`<h2>Editar local</h2>
    <input class="field" type="text" id="pl" placeholder="Nome do lugar (ex.: Casa)" value="${esc(r.place || '')}">
    <p class="muted">Clique no mapa para marcar o ponto.</p><div class="pickmap" id="pm"></div>
    <div class="acts"><button class="btn danger" value="rm" type="submit">Remover local</button><span style="flex:1"></span>
      <button class="btn" value="">Cancelar</button><button class="btn primary" value="ok">Salvar</button></div>`,
    async d => {
      const L = await loadLeaflet(), map = await newMap($('#pm', d));
      setTimeout(() => map.invalidateSize(), 50);
      map.setView(lat != null ? [lat, lon] : [-15, -50], lat != null ? 15 : 4);
      const set = ll => { lat = ll.lat; lon = ll.lng; mk ? mk.setLatLng(ll) : (mk = L.marker(ll).addTo(map)); };
      if (lat != null) set({ lat, lng: lon });
      map.on('click', e => set(e.latlng));
      d.addEventListener('close', () => map.remove(), { once: true });
    });
  if (v === 'ok') await api('/api/media/edit', { id: r.id, fields: { place: $('#pl', dlg).value.trim() || null, lat, lon } });
  else if (v === 'rm') await api('/api/media/edit', { id: r.id, fields: { place: null, lat: null, lon: null } });
  else return;
  vChanged = true; info();
}
const vAct = {
  close: () => viewer.close(),
  prev: () => { if (VI > 0) { VI--; show(); } },
  next: () => { if (VI < LIST.length - 1) { VI++; show(); } },
  info: () => {
    const p = $('.info', viewer); p.hidden = !p.hidden;
    viewer.classList.toggle('with-info', !p.hidden);
    localStorage.setItem('info', p.hidden ? '0' : '1');
    if (!p.hidden) info();
  },
  fav: async () => { const r = LIST[VI]; r[5] = r[5] ? 0 : 1; await api('/api/media/flag', { ids: [r[0]], flag: 'fav', on: r[5] }); vChanged = true; show(); },
  archive: async () => { await api('/api/media/flag', { ids: [LIST[VI][0]], flag: 'archived', on: VIEW !== 'arquivo' }); toast(VIEW === 'arquivo' ? 'Desarquivada.' : 'Arquivada.'); drop(); },
  trash: async () => { await api('/api/media/trash', { ids: [LIST[VI][0]] }); drop(); },
};
function drop() {
  LIST.splice(VI, 1); vChanged = true;
  if (!LIST.length) return viewer.close();
  VI = Math.min(VI, LIST.length - 1); show();
}
viewer.addEventListener('click', e => { if (e.target.closest('a[href^="#/"]')) viewer.close(); const b = e.target.closest('[data-v]'); if (b && b.dataset.v !== 'down') safe(vAct[b.dataset.v])(); });
viewer.addEventListener('keydown', e => {
  if (e.target.matches('textarea, input')) return;
  const r = $('.stage', viewer).getBoundingClientRect();
  if (e.key === '+' || e.key === '=') return zoomAt(r.width / 2, r.height / 2, Z.s * 1.5);
  if (e.key === '-') return zoomAt(r.width / 2, r.height / 2, Z.s / 1.5);
  if (e.key === '0') return zoomAt(0, 0, 1);
  const k = { ArrowLeft: 'prev', ArrowRight: 'next', i: 'info', f: 'fav', Delete: 'trash' }[e.key];
  if (k && !e.ctrlKey && !e.altKey) { e.preventDefault(); safe(vAct[k])(); }
});
viewer.addEventListener('close', () => {
  if (viewer.open) return;  // o evento chega depois: se já foi reaberto, não limpa
  infoMap?.remove(); infoMap = null;
  viewer.innerHTML = ''; viewer.classList.remove('with-info');
  if (vChanged) route();
});

// Zoom do visualizador: roda do mouse no ponto do cursor, duplo clique/toque, pinça e arrastar.
let Z = { s: 1, x: 0, y: 0 };
const zoomImg = () => $('.stage img', viewer);
function zoomApply() {
  const img = zoomImg();
  if (!img) return;
  if (Z.s <= 1.001) Z = { s: 1, x: 0, y: 0 };
  img.style.transform = `translate(${Z.x}px, ${Z.y}px) scale(${Z.s})`;
  img.classList.toggle('zoomed', Z.s > 1);
}
function zoomAt(px, py, s) {
  s = Math.min(8, Math.max(1, s));
  Z.x = px - (px - Z.x) * (s / Z.s);
  Z.y = py - (py - Z.y) * (s / Z.s);
  Z.s = s;
  zoomApply();
}
function setupZoom() {
  Z = { s: 1, x: 0, y: 0 };
  const stage = $('.stage', viewer), img = zoomImg();
  if (!img) return;
  const at = e => { const r = stage.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  stage.onwheel = e => { e.preventDefault(); zoomAt(...at(e), Z.s * Math.exp(-e.deltaY * 0.0015)); };
  stage.ondblclick = e => zoomAt(...at(e), Z.s > 1 ? 1 : 2.5);
  const pts = new Map();
  let pinch = null, lastTap = 0;
  stage.onpointerdown = e => {
    try { stage.setPointerCapture(e.pointerId); } catch { /* ponteiro já solto */ }
    pts.set(e.pointerId, at(e));
    if (e.pointerType === 'touch' && pts.size === 1) {
      if (Date.now() - lastTap < 300) zoomAt(...at(e), Z.s > 1 ? 1 : 2.5);
      lastTap = Date.now();
    }
  };
  stage.onpointermove = e => {
    if (!pts.has(e.pointerId)) return;
    const prev = pts.get(e.pointerId), cur = at(e);
    pts.set(e.pointerId, cur);
    if (pts.size === 2) {
      const [a, b] = [...pts.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]);
      if (pinch) zoomAt((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, Z.s * d / pinch);
      pinch = d;
    } else if (Z.s > 1) {
      Z.x += cur[0] - prev[0]; Z.y += cur[1] - prev[1]; zoomApply();
    }
  };
  stage.onpointerup = stage.onpointercancel = e => { pts.delete(e.pointerId); if (pts.size < 2) pinch = null; };
}

// ---------- janelas ----------
const dlg = $('#dlg');
function dialog(html, mount) {
  dlg.innerHTML = `<form method="dialog">${html}</form>`;
  dlg.returnValue = '';
  return new Promise(res => {
    dlg.onclose = () => res(dlg.returnValue);
    dlg.showModal();
    mount?.(dlg);
  });
}
async function ask(title, label, value = '') {
  const v = await dialog(`<h2>${esc(title)}</h2><label>${esc(label)}<input type="text" id="val" value="${esc(value)}" required></label>
    <div class="acts"><button class="btn" value="" formnovalidate>Cancelar</button><button class="btn primary" value="ok">OK</button></div>`,
    d => $('#val', d).select());
  return v === 'ok' ? $('#val', dlg).value.trim() : null;
}
async function confirmDlg(title, text, ok) {
  return await dialog(`<h2>${esc(title)}</h2><p>${esc(text)}</p>
    <div class="acts"><button class="btn" value="">Cancelar</button><button class="btn primary" value="ok">${esc(ok)}</button></div>`) === 'ok';
}

// ---------- enviar para aparelho ----------
async function sendFlow(items) {
  const devs = (await api('/api/devices')).filter(d => d.writable);
  if (!devs.length) return toast('Nenhum aparelho que aceite gravação está conectado. O iPhone só permite ler fotos pelo USB.');
  let dev = devs[0], path = '';
  const draw = async () => {
    const entries = (await api(`/api/devices/dir?id=${encodeURIComponent(dev.id)}&path=${encodeURIComponent(path)}`)).filter(e => e.dir);
    const parts = path ? path.split('/') : [];
    $('#dest', dlg).innerHTML = `<div class="crumbs"><a href="#" data-p="">${esc(dev.name)}</a>${parts.map((p, i) =>
      ` / <a href="#" data-p="${esc(parts.slice(0, i + 1).join('/'))}">${esc(p)}</a>`).join('')}</div>
      <div class="picker">${entries.map(e => `<button type="button" data-p="${esc(path ? `${path}/${e.name}` : e.name)}">${svg('folder')}${esc(e.name)}</button>`).join('') || '<p class="muted" style="padding:12px">Sem subpastas</p>'}</div>`;
    $('#go', dlg).disabled = dev.kind === 'mtp' && !path && !$('#orig', dlg).checked;
  };
  const v = await dialog(`<h2>Enviar ${plural(items.length, 'item', 'itens')} para…</h2>
    ${devs.length > 1 ? `<select class="field" id="dev">${devs.map((d, i) => `<option value="${i}">${esc(d.name)}</option>`).join('')}</select>` : ''}
    <label class="switch"><input type="checkbox" id="orig" checked> Voltar para onde estava</label>
    <p class="muted" style="margin-top:-8px">Cada arquivo volta para a mesma pasta e com o mesmo nome que tinha neste aparelho no backup. O que não veio dele vai para a pasta abaixo (ou para Relicario, se nenhuma for escolhida).</p>
    <div id="dest"><p class="muted">Lendo pastas…</p></div>
    <div class="acts"><button class="btn" type="button" id="mk">Nova pasta</button><span style="flex:1"></span>
      <button class="btn" value="">Cancelar</button><button class="btn primary" value="ok" id="go">Enviar para esta pasta</button></div>`,
    d => {
      safe(draw)();
      d.onclick = e => { const a = e.target.closest('[data-p]'); if (a) { e.preventDefault(); path = a.dataset.p; safe(draw)(); } };
      if ($('#dev', d)) $('#dev', d).onchange = e => { dev = devs[+e.target.value]; path = ''; safe(draw)(); };
      $('#orig', d).onchange = () => safe(draw)();
      $('#mk', d).onclick = () => {
        const name = prompt(tr('Nome da nova pasta (é criada ao enviar)'));
        if (name) { path = path ? `${path}/${name}` : name; $('#dest .crumbs', d).insertAdjacentHTML('beforeend', ` / ${esc(name)}`); $('.picker', d).innerHTML = ''; $('#go', d).disabled = false; }
      };
    });
  if (v !== 'ok') return;
  const original = $('#orig', dlg).checked;
  const conflicts = await api('/api/send/check', { id: dev.id, dest: path, items, original });
  const decisions = {};
  let all = null;
  for (const [k, c] of conflicts.entries()) {
    if (all) { decisions[c.key] = all; continue; }
    const r = await askConflict(c, conflicts.length - k - 1);
    if (!r.choice) return toast('Envio cancelado. Nada foi copiado.');
    decisions[c.key] = r.choice;
    if (r.all) all = r.choice;
  }
  await api('/api/send', { id: dev.id, dest: path, items, decisions, original });
  clearSel(); pollJob();
}
async function askConflict(c, rest) {
  const same = c.local.size === c.device.size;
  const choice = await dialog(`<h2>Substituir ou ignorar arquivo</h2>
    <p>Arquivo já está presente no aparelho: <b>${esc(c.name)}</b>${c.folder ? ` <span class="muted">(${esc(c.folder)})</span>` : ''}${same ? '. Mesmo tamanho: provavelmente é o mesmo arquivo.' : ''}</p>
    <div class="cmp"><div><b>No Relicário</b><br><span class="num">${fmtSize(c.local.size)}<br>${fmtDate(c.local.mtime)}</span></div>
      <div><b>No aparelho</b><br><span class="num">${fmtSize(c.device.size)}<br>${fmtDate(c.device.mtime)}</span></div></div>
    <div class="choice">
      <button value="replace"><b>Copiar e substituir</b><span>O arquivo do aparelho é trocado por este</span></button>
      <button value="keep"><b>Copiar e manter os dois</b><span>Este chega como ${esc(withOne(c.name))}</span></button>
      <button value="skip"><b>Não copiar</b><span>O aparelho fica como está</span></button></div>
    ${rest ? `<label class="switch"><input type="checkbox" id="all"> Fazer isso para os próximos ${plural(rest, 'conflito', 'conflitos')}</label>` : ''}
    <div class="acts"><button class="btn" value="">Cancelar envio</button></div>`);
  return { choice, all: $('#all', dlg)?.checked };
}

// ---------- progresso das cópias ----------
let jobTimer, jobWasRunning = false;
async function pollJob() {
  clearTimeout(jobTimer);
  const j = await api('/api/job').catch(() => null);
  const box = $('#job');
  if (!j) { box.hidden = true; return; }
  box.hidden = false;
  const pct = j.total ? j.done / j.total * 100 : 0;
  const mode = j.mode === 'novidades' ? ' (só o que mudou)' : '';
  const status = j.state === 'rostos' ? `Procurando pessoas: ${n(j.done)} de ${n(j.total)} fotos` : j.state === 'lendo' ? `Procurando fotos e arquivos${mode}…` : j.running ? `${n(j.done)} de ${n(j.total)}` : j.state[0].toUpperCase() + j.state.slice(1);
  const parts = j.kind === 'backup'
    ? [plural(j.new, 'novo', 'novos'), j.skipped && `${n(j.skipped)} já estavam guardados`]
    : [plural(j.new, 'enviado', 'enviados'), j.skipped && `${n(j.skipped)} pulados`];
  if (j.kind === 'faces') parts.splice(0, 2);
  if (j.rostos) parts.push(plural(j.rostos, 'rosto encontrado', 'rostos encontrados'));
  if (j.failed) parts.push(plural(j.failed, 'erro', 'erros'));
  box.innerHTML = `<div class="row"><b>${esc(j.title)}</b>
      ${j.running ? '<button class="btn" id="jc">Cancelar</button>' : `<button class="icon-btn" id="jx" aria-label="Fechar">${svg('close')}</button>`}</div>
    <div class="muted num">${status}</div><div class="bar"><i style="width:${j.running ? pct : 100}%"></i></div>
    <div class="num">${parts.filter(Boolean).join(' · ')}</div>
    ${j.current ? `<div class="cur">${esc(j.current)}</div>` : ''}
    ${j.errors.length ? `<details><summary>Ver erros</summary>${j.errors.map(esc).join('<br>')}</details>` : ''}`;
  if ($('#jc')) $('#jc').onclick = () => api('/api/job/cancel', {});
  if ($('#jx')) $('#jx').onclick = () => { box.hidden = true; };
  if (j.running) { jobWasRunning = true; jobTimer = setTimeout(pollJob, 700); }
  else if (jobWasRunning) { jobWasRunning = false; if (COLL[VIEW] || ['sugestoes', 'lugares', 'pessoas'].includes(VIEW)) route(); else api('/api/state').then(s => { ST = s; vaultInfo(); }).catch(() => {}); }
}

// ---------- aparelhos ----------
const ago = t => {
  if (!t) return 'ainda sem backup';
  const d = Math.floor((Date.now() / 1000 - t) / 86400);
  return `último backup ${d < 1 ? 'hoje' : d === 1 ? 'ontem' : `há ${d} dias`}`;
};
async function viewDevices() {
  main.innerHTML = `<div class="head"><h1>Aparelhos</h1>
      ${ST.local ? '<button class="btn" id="folder">Importar de uma pasta do PC</button>' : ''}</div>
    <p class="muted" style="margin:-8px 0 16px">Cada aparelho tem as próprias fotos e o próprio Drive. Use "Combinar" para juntar dois aparelhos, como o celular novo e o antigo de alguém: eles passam a aparecer juntos.</p>
    <div class="cards" id="devs"><p class="muted">Procurando aparelhos…</p></div>
    <div class="tips"><h2>Como conectar</h2><ul>
      <li><b>Android:</b> ligue o cabo, desbloqueie e, na notificação "USB", escolha "Transferência de arquivos".</li>
      <li><b>iPhone:</b> ligue o cabo, desbloqueie e toque em "Confiar". Para guardar o HEIC original, em Ajustes › Fotos escolha "Manter originais".</li>
      <li><b>Câmera:</b> coloque o cartão no leitor do PC, ou ligue a câmera pelo USB.</li>
      <li>O backup copia fotos e vídeos de todo o celular, e também Documents, Download, Music, Recordings e os documentos e áudios do WhatsApp e do Telegram, que vão para o Drive, na pasta Celular.</li>
      <li>Nada é apagado do aparelho. Na próxima vez, só o que é novo é copiado. Em aparelhos combinados, se o mesmo arquivo vier dos dois, fica a versão mais nova, e a anterior vai para a Lixeira.</li></ul></div>`;
  if (ST.local) $('#folder').onclick = safe(async () => {
    const p = await pickFolder();
    if (p) { await api('/api/backup', { id: `dir:${p}` }); pollJob(); }
  });
  let last = '', data;
  const load = async () => {
    data = await api('/api/devices');
    const key = JSON.stringify(data);
    if (key === last) return;
    last = key;
    const libs = data.libs.filter(l => l.devices.length || l.itens);
    $('#devs').innerHTML = libs.map(l => `<div class="card"><div class="row"><h2>${esc(l.name)}</h2>
        <a class="muted num" href="#/fotos" data-lib="${l.id}">${plural(l.itens, 'item', 'itens')}</a></div>
      ${l.devices.map(d => {
        const c = data.connected[d.key];
        return `<div class="dev" data-key="${esc(d.key)}"><span class="dot ${c ? 'on' : ''}"></span>
          <div><b>${esc(d.name)}</b><div class="muted">${c ? `Conectado · ${esc(c.label)}` : 'Desconectado'} · ${ago(d.last)}</div>
          ${d.full_at ? `<div class="muted">Próximo backup procura só o que mudou. Última leitura completa ${ago(d.full_at).replace('último backup ', '')}.</div>` : ''}
          ${c && !c.writable ? '<div class="muted">Só leitura: dá para fazer backup, mas não enviar arquivos para ele.</div>' : ''}</div>
          <div class="actions">${c ? `<button class="btn primary" data-b="${esc(c.id)}">${svg('down')}Fazer backup</button>
            ${d.full_at && c.kind === 'mtp' ? `<button class="btn" data-b="${esc(c.id)}" data-full="1">Leitura completa</button>` : ''}` : ''}
            <button class="btn" data-c="1">Combinar…</button>${l.devices.length > 1 ? '<button class="btn" data-s="1">Separar</button>' : ''}</div></div>`;
      }).join('') || '<p class="muted">Fotos importadas de pastas do computador.</p>'}</div>`).join('')
      || '<p class="muted">Nenhum aparelho ainda. Conecte um celular, câmera ou cartão; esta página atualiza sozinha.</p>';
  };
  $('#devs').onclick = safe(async e => {
    const t = e.target.closest('[data-b], [data-c], [data-s], [data-lib]');
    if (!t) return;
    if (t.dataset.lib) { G = +t.dataset.lib; localStorage.setItem('g', G); return; }
    if (t.dataset.b) { await api('/api/backup', { id: t.dataset.b, full: !!t.dataset.full }); return pollJob(); }
    const key = t.closest('.dev').dataset.key;
    const me = data.libs.flatMap(l => l.devices).find(d => d.key === key);
    if (t.dataset.s) {
      if (!await confirmDlg(`Separar ${me.name}?`, 'Os próximos backups dele vão ficar separados. O que já foi guardado continua junto com os outros aparelhos.', 'Separar')) return;
      await api('/api/devices/separate', { key });
    } else {
      const mine = data.libs.find(l => l.devices.some(d => d.key === key));
      const others = data.libs.filter(l => l !== mine && l.devices.length);
      if (!others.length) return toast('Ainda não há outro aparelho para combinar. Faça o backup do outro aparelho primeiro.');
      const v = await dialog(`<h2>Combinar ${esc(me.name)} com…</h2><div class="picker">
          ${others.map(l => `<button value="${esc(l.devices[0].key)}">${svg('device')}${esc(l.name)} <span class="muted num">${plural(l.itens, 'item', 'itens')}</span></button>`).join('')}</div>
        <p class="muted">As fotos e o Drive dos dois passam a aparecer juntos. Fotos repetidas e versões mais velhas de arquivos vão para a Lixeira. Nada é apagado.</p>
        <div class="acts"><button class="btn" value="">Cancelar</button></div>`);
      if (!v) return;
      G = (await api('/api/devices/combine', { key, with: v })).lib;
      localStorage.setItem('g', G);
      toast('Aparelhos combinados.');
    }
    ST = await api('/api/state');
    libSelect();
    last = '';
    await load();
  });
  await load();
  timer = setInterval(() => load().catch(() => {}), 5000);
}

function libSelect() {
  const s = $('#grp');
  s.innerHTML = ST.libs.map(l => `<option value="${l.id}" ${l.id === G ? 'selected' : ''}>${esc(l.name)}</option>`).join('');
  s.onchange = () => { G = +s.value; localStorage.setItem('g', G); route(); };
}

// ---------- drive ----------
const PREVIEW = {
  img: /\.(jpe?g|png|gif|webp|bmp|avif|svg)$/i, video: /\.(mp4|webm|mov|m4v)$/i,
  audio: /\.(mp3|m4a|ogg|opus|wav|aac|flac)$/i, pdf: /\.pdf$/i, text: /\.(txt|md|csv|json|log|xml)$/i,
};
async function viewDrive(path = '', mode = '') {
  const q = $('#q').value.trim();
  const items = q ? await api(`/api/drive/search?q=${encodeURIComponent(q)}`)
    : mode === 'recentes' ? await api('/api/drive/recent') : mode === 'estrela' ? await api('/api/drive/starred')
    : await api(`/api/drive?path=${encodeURIComponent(path)}`);
  const parts = path ? path.split('/') : [];
  const link = p => `#/drive/${encodeURIComponent(p)}`;
  const flat = q || mode;
  selActions = () => [
    ...(sel.size === 1 ? [{ label: 'Renomear', icon: 'edit', fn: async () => {
      const p = ids()[0], name = await ask('Renomear', 'Novo nome', p.split('/').pop());
      if (name) { await api('/api/drive/rename', { path: p, name }); route(); }
    } }] : []),
    { label: 'Mover', icon: 'move', fn: () => moveFlow(ids()) },
    { label: 'Com estrela', icon: 'star', fn: async () => { await api('/api/drive/star', { paths: ids(), on: true }); route(); } },
    { label: 'Baixar', icon: 'down', fn: () => items.filter(e => sel.has(e.path) && !e.dir).forEach(e => download(e.path)) },
    { label: 'Enviar para aparelho', icon: 'send', fn: () => sendFlow(ids().map(d => ({ d }))) },
    { label: 'Lixeira', icon: 'trash', cls: 'danger', fn: async () => { await api('/api/drive/trash', { paths: ids() }); route(); } },
  ];
  main.innerHTML = `${mode ? `<div class="head"><h1>${mode === 'recentes' ? 'Recentes' : 'Com estrela'}</h1></div>` : ''}
    <div class="head"><div class="crumbs" style="margin-right:auto">${q ? `Busca: ${esc(q)}` : mode ? '' : `<a href="${link('')}">Meu Drive</a>
      ${parts.map((p, i) => `› <a href="${link(parts.slice(0, i + 1).join('/'))}">${esc(p)}</a>`).join('')}`}</div>
      ${flat ? '' : `<button class="btn" id="mk">${svg('folder')}Nova pasta</button>
      <label class="btn">${svg('up')}Enviar arquivos<input type="file" id="up" multiple hidden></label>`}
      ${ST.local ? `<button class="btn" id="ex">${svg('open')}Abrir no Explorer</button>` : ''}</div>
    ${items.length ? `<table class="list"><thead><tr><th style="width:32px"></th><th>Nome</th><th style="width:40px"></th>
      ${flat ? '<th class="hide-m">Pasta</th>' : ''}<th class="r">Tamanho</th><th class="hide-m">Modificado</th></tr></thead><tbody>
      ${items.map(e => `<tr class="item" data-p="${esc(e.path)}" data-dir="${e.dir ? 1 : ''}"><td><input type="checkbox" aria-label="Selecionar"></td>
        <td class="name">${svg(e.dir ? 'folder' : 'file')}${esc(e.name)}</td>
        <td><button class="icon-btn sm star ${e.star ? 'on' : ''}" aria-label="Com estrela">${svg('star', e.star ? 'filled' : '')}</button></td>
        ${flat ? `<td class="hide-m muted">${esc(e.path.split('/').slice(0, -1).join('/') || 'Drive')}</td>` : ''}
        <td class="r num">${e.dir ? '' : fmtSize(e.size)}</td><td class="hide-m num muted">${fmtDate(e.mtime)}</td></tr>`).join('')}</tbody></table>`
      : `<div class="empty"><h2>${q ? 'Nada encontrado' : mode === 'estrela' ? 'Nada com estrela' : mode ? 'Nada aqui' : 'Pasta vazia'}</h2>
        ${flat ? '' : 'Arraste arquivos para cá ou use "Enviar arquivos".'}</div>`}`;
  const up = files => uploadAll(files, f => `/api/drive/upload?dir=${encodeURIComponent(path)}&name=${encodeURIComponent(f.name)}`).then(route);
  if ($('#up')) $('#up').onchange = e => up([...e.target.files]);
  if ($('#mk')) $('#mk').onclick = safe(async () => { const name = await ask('Nova pasta', 'Nome'); if (name) { await api('/api/drive/mkdir', { dir: path, name }); route(); } });
  if ($('#ex')) $('#ex').onclick = safe(() => api('/api/open', { what: 'drive', path }));
  main.onchange = e => {
    const tr = e.target.closest('tr.item'); if (!tr) return;
    e.target.checked ? sel.add(tr.dataset.p) : sel.delete(tr.dataset.p);
    tr.classList.toggle('sel', e.target.checked); renderSelbar();
  };
  main.onclick = safe(async e => {
    const tr = e.target.closest('tr.item'); if (!tr) return;
    if (e.target.closest('.star')) {
      const on = !e.target.closest('.star').classList.contains('on');
      await api('/api/drive/star', { paths: [tr.dataset.p], on });
      return route();
    }
    if (!e.target.closest('td.name')) return;
    if (tr.dataset.dir) { $('#q').value = ''; location.hash = link(tr.dataset.p); } else preview(tr.dataset.p);
  });
  if (!flat) {
    main.ondragover = e => { e.preventDefault(); main.classList.add('drop'); };
    main.ondragleave = e => { if (e.target === main) main.classList.remove('drop'); };
    main.ondrop = e => { e.preventDefault(); main.classList.remove('drop'); up([...e.dataTransfer.files].filter(f => f.size || f.type)); };
  }
}
function download(p) {
  const a = document.createElement('a');
  a.href = withG(`/drive/${enc(p)}?baixar=1`); a.download = '';
  document.body.append(a); a.click(); a.remove();
}
async function preview(p) {
  const url = withG(`/drive/${enc(p)}`), name = p.split('/').pop();
  const body = PREVIEW.img.test(p) ? `<img src="${url}" alt="">` : PREVIEW.video.test(p) ? `<video src="${url}" controls autoplay></video>`
    : PREVIEW.audio.test(p) ? `<audio src="${url}" controls autoplay></audio>` : PREVIEW.pdf.test(p) ? `<iframe src="${url}"></iframe>` : PREVIEW.text.test(p) ? `<iframe src="${url}" sandbox></iframe>`
    : `<p class="muted">Sem prévia para este tipo de arquivo.</p>`;
  dlg.classList.add('wide');
  const v = await dialog(`<div class="row"><h2>${esc(name)}</h2></div><div class="pv">${body}</div>
    <div class="acts">${ST.local ? `<button class="btn" value="win">${svg('open')}Abrir no app do Windows</button>` : ''}
      <button class="btn" value="down">${svg('down')}Baixar</button><button class="btn primary" value="">Fechar</button></div>`);
  dlg.classList.remove('wide');
  if (v === 'down') download(p);
  if (v === 'win') safe(api)('/api/open', { what: 'drive', path: p });
}
async function moveFlow(paths) {
  let path = '';
  const draw = async () => {
    const dirs = (await api(`/api/drive?path=${encodeURIComponent(path)}`)).filter(e => e.dir);
    const parts = path ? path.split('/') : [];
    $('#dest', dlg).innerHTML = `<div class="crumbs"><a href="#" data-p="">Drive</a>${parts.map((x, i) =>
      ` / <a href="#" data-p="${esc(parts.slice(0, i + 1).join('/'))}">${esc(x)}</a>`).join('')}</div>
      <div class="picker">${dirs.map(e => `<button type="button" data-p="${esc(e.path)}" ${paths.includes(e.path) ? 'disabled' : ''}>${svg('folder')}${esc(e.name)}</button>`).join('') || '<p class="muted" style="padding:12px">Sem subpastas</p>'}</div>`;
  };
  const v = await dialog(`<h2>Mover ${plural(paths.length, 'item', 'itens')} para…</h2><div id="dest"></div>
    <div class="acts"><button class="btn" value="">Cancelar</button><button class="btn primary" value="ok">Mover para cá</button></div>`,
    d => { safe(draw)(); d.onclick = e => { const a = e.target.closest('[data-p]'); if (a) { e.preventDefault(); path = a.dataset.p; safe(draw)(); } }; });
  if (v !== 'ok') return;
  await api('/api/drive/move', { paths, dest: path });
  route();
}

// ---------- sugestões (IA) ----------
async function viewSugg() {
  const [s, { items }] = await Promise.all([api('/api/ai'), api('/api/media?view=search')]);
  const byId = new Map(items.map(r => [r[0], r]));
  LIST = []; selActions = mediaActions('all');
  const idx = id => byId.has(id) ? LIST.push(byId.get(id)) - 1 : -1;
  const grid = list => `<div class="grid">${list.map(idx).filter(i => i >= 0).map(i => tileHTML(i)).join('')}</div>`;
  const groups = s.parecidas.map((g, k) => `<div class="sugg-group"><div class="row"><span class="muted">${plural(g.length, 'foto', 'fotos')}</span>
      <button class="btn" data-g="${k}">Selecionar as menos nítidas</button></div>
      <div class="grid">${g.map(idx).filter(i => i >= 0).map((i, j) => tileHTML(i, j === 0 ? '<span class="badge">Mais nítida</span>' : '')).join('')}</div></div>`).join('');
  main.innerHTML = `<div class="head"><h1>Sugestões</h1></div>
    <p class="muted" style="margin-bottom:24px">O Relicário só sugere. Nada é apagado: o que você mover vai para a Lixeira e pode voltar.</p>
    <h2>Fotos parecidas <span class="muted num">${n(s.parecidas.length)}</span></h2><p class="muted" style="margin:4px 0 12px">Tiradas em sequência, quase iguais.</p>
    ${groups || '<p class="muted">Nenhuma.</p>'}
    <h2 style="margin-top:32px">Possivelmente tremidas ou desfocadas <span class="muted num">${n(s.borradas.length)}</span></h2>
    <div style="margin-top:12px">${s.borradas.length ? grid(s.borradas) : '<p class="muted">Nenhuma.</p>'}</div>
    <h2 style="margin-top:32px">Capturas de tela <span class="muted num">${n(s.capturas.length)}</span></h2>
    <div style="margin-top:12px">${s.capturas.length ? grid(s.capturas) : '<p class="muted">Nenhuma.</p>'}</div>`;
  tileClicks();
  main.querySelectorAll('[data-g]').forEach(b => b.onclick = e => {
    e.stopPropagation();
    s.parecidas[+b.dataset.g].slice(1).forEach(id => {
      const i = LIST.findIndex(r => r[0] === id);
      if (i >= 0 && !sel.has(id)) toggleTile(i);
    });
  });
}

// ---------- lixeira ----------
async function viewTrash(kind) {
  const items = await api(`/api/trash?kind=${kind}`);
  selActions = () => [{ label: 'Restaurar', icon: 'restore', fn: async () => { await api('/api/trash/restore', { ids: ids().map(Number) }); route(); } }];
  main.innerHTML = `<div class="head"><h1>Lixeira</h1>${ST.local ? `<button class="btn" id="ex">${svg('open')}Abrir a pasta Lixeira</button>` : ''}</div>
    <p class="muted" style="margin-bottom:16px">O Relicário nunca apaga arquivos. Para liberar espaço de vez, apague pelo Explorer na pasta Lixeira do HD.</p>
    ${items.length ? `<table class="list"><thead><tr><th style="width:32px"></th><th>Nome</th><th class="hide-m">Estava em</th><th>Movido em</th></tr></thead><tbody>
      ${items.map(t => `<tr class="item" data-p="${t.id}"><td><input type="checkbox" aria-label="Selecionar"></td>
        <td class="name">${t.media ? `<img src="/t/${t.media}" alt="" loading="lazy">` : svg('file')}<span>${esc(t.name)}${t.why ? `<br><span class="muted">${esc(t.why)}</span>` : ''}</span></td>
        <td class="hide-m muted">${esc(t.orig.split('/').slice(0, -1).join('/'))}</td><td class="num muted">${fmtDate(t.at)}</td></tr>`).join('')}
      </tbody></table>` : '<div class="empty"><h2>Lixeira vazia</h2></div>'}`;
  if ($('#ex')) $('#ex').onclick = safe(() => api('/api/open', { what: 'lixeira' }));
  main.onchange = e => {
    const tr = e.target.closest('tr.item'); if (!tr) return;
    e.target.checked ? sel.add(tr.dataset.p) : sel.delete(tr.dataset.p);
    tr.classList.toggle('sel', e.target.checked); renderSelbar();
  };
}

// ---------- preferências ----------
async function viewPrefs() {
  if (!ST.local) return (location.hash = '#/fotos');
  const r = ST.remoto;
  main.innerHTML = `<div class="head"><h1>Preferências</h1></div><div class="prefs">
    <section><h2>Idioma</h2><select class="field" id="lang" style="max-width:280px">${Object.entries(LANGS).map(([k, v]) =>
      `<option value="${k}" ${k === LANG ? 'selected' : ''} data-notr>${v}</option>`).join('')}</select></section>
    <section><h2>Onde ficam os arquivos</h2><p><code>${esc(ST.cofre)}</code></p>
      <div class="inline"><button class="btn" id="chg">Trocar pasta</button><button class="btn" id="exv">${svg('open')}Abrir no Explorer</button></div></section>
    <section><h2>IA no computador</h2>
      <p class="muted">Tudo roda neste computador. A internet só é usada para baixar o modelo, quando você pede. Os modelos ficam na pasta do Relicário, no HD, e vão junto com ele.</p>
      <div id="ia"></div></section>
    <section><h2>Pasta trancada</h2><p class="muted">${ST.tem_pin ? 'PIN definido.' : 'Ainda sem PIN. Ele é criado na primeira vez que você abre a Pasta trancada.'}</p>
      ${ST.tem_pin ? `<div class="inline"><input class="field" type="password" inputmode="numeric" id="pa" placeholder="PIN atual">
        <input class="field" type="password" inputmode="numeric" id="pn" placeholder="Novo PIN"><button class="btn" id="spin">Trocar PIN</button></div>` : ''}</section>
    <section><h2>Acesso por outros aparelhos</h2>
      <p>Abra o Relicário no navegador do celular ou de outro computador da mesma rede. A conexão é HTTPS com certificado próprio, e cada aparelho entra com a senha.</p>
      <div class="inline"><input class="field" type="password" id="pw" placeholder="${r.tem_senha ? 'Senha definida. Digite para trocar' : 'Crie uma senha (mín. 6)'}" autocomplete="new-password">
        <button class="btn" id="savepw">Salvar senha</button></div>
      <label class="switch"><input type="checkbox" id="on" ${r.ligado ? 'checked' : ''}> Liberar acesso pela rede</label>
      ${r.ligado ? `<p>Endereços deste computador:</p><p>${r.enderecos.map(a => `<code>${esc(a)}</code>`).join(' ')}</p>
        <p class="muted">Na primeira visita o navegador avisa "conexão não é privada". Para o aviso sumir, instale o certificado <b>relicario-ca.crt</b> em cada aparelho
        (ele também pode ser baixado em <code>/relicario-ca.crt</code> no endereço acima).</p>
        <div class="inline"><button class="btn" id="ca">${svg('open')}Abrir pasta do certificado</button></div>` : ''}
      <p class="muted">Na primeira vez, o Windows pergunta se o Python pode usar a rede: marque "Redes privadas".</p>
      <p class="muted"><b>Fora de casa:</b> instale o Tailscale neste PC e no celular, na mesma conta. O endereço 100.x.x.x do Tailscale aparece na lista acima e funciona de qualquer lugar, sem abrir portas no roteador.</p></section>
    <section><h2>Formatos</h2>
      <p>Fotos HEIC do iPhone: ${ST.heif ? 'com miniatura' : 'guardadas, mas sem miniatura (instale <code>pillow-heif</code>)'}.</p>
      <p class="muted">Relicário ${esc(ST.versao)}</p>
      <p class="muted">Miniaturas de vídeo aparecem se o <code>ffmpeg</code> estiver instalado no PC. O mapa usa a internet para baixar as imagens das ruas (OpenStreetMap).</p></section></div>`;
  $('#chg').onclick = chooseVault;
  $('#lang').onchange = e => { localStorage.setItem('lang', e.target.value); location.reload(); };
  drawModels();
  $('#exv').onclick = safe(() => api('/api/open', { what: 'cofre' }));
  if ($('#ca')) $('#ca').onclick = safe(() => api('/api/open', { what: 'ca' }));
  if ($('#spin')) $('#spin').onclick = safe(async () => { await api('/api/locked/pin', { atual: $('#pa').value, pin: $('#pn').value }); toast('PIN trocado.'); route(); });
  $('#savepw').onclick = safe(async () => { await api('/api/remote', { senha: $('#pw').value }); toast('Senha salva.'); route(); });
  $('#on').onchange = safe(async e => {
    try { await api('/api/remote', { ligado: e.target.checked }); } finally { route(); }
  });
}

let modelTimer;
async function drawModels() {
  clearTimeout(modelTimer);
  const box = $('#ia');
  if (!box) return;
  const list = await api('/api/ai/models');
  box.innerHTML = list.map(m => `<div class="model"><div><b>${esc(m.nome)}</b> <span class="muted num">${fmtSize(m.total)}</span>
      <div class="muted">${esc(m.nota)}</div>
      ${m.baixando ? `<div class="bar"><i style="width:${m.feito / m.total * 100}%"></i></div><span class="muted num">${fmtSize(m.feito)} de ${fmtSize(m.total)}</span>` : ''}
      ${m.erro ? `<div class="err">${esc(m.erro)}</div>` : ''}</div>
    <div>${m.instalado ? '<span class="ok">Instalado</span>' : m.baixando ? `<button class="btn" data-x="${m.key}">Cancelar</button>`
      : `<button class="btn primary" data-d="${m.key}">${svg('down')}Baixar</button>`}</div></div>`).join('');
  box.onclick = safe(async e => {
    const d = e.target.closest('[data-d]'), x = e.target.closest('[data-x]');
    if (d) await api('/api/ai/download', { key: d.dataset.d });
    if (x) await api('/api/ai/cancel', { key: x.dataset.x });
    drawModels();
  });
  if (list.some(m => m.baixando)) modelTimer = setTimeout(drawModels, 800);
  else if (list.some(m => m.instalado) !== !!ST.ia.pessoas) { ST = await api('/api/state'); }
}

route();
