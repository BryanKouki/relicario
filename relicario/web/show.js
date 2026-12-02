'use strict';
// Apresentação: fotos e vídeos em tela cheia, com música. O mesmo desenho (canvas) pode ser gravado como vídeo
// e salvo no Drive, na pasta Slideshows. Usa api, dialog, toast, put e LIST do app.js.
const SHOW = $('#show');
const FADE = 0.8;  // segundos de transição

async function showFlow(rows, title) {
  rows = [...rows].sort((a, b) => a[1] - b[1]);  // do mais antigo para o mais novo
  if (!rows.length) return toast('Escolha fotos ou vídeos primeiro.');
  const exts = ['.mp3', '.m4a', '.ogg', '.wav', '.flac', '.aac'];
  const audios = (await Promise.all(exts.map(x => api(`/api/drive/search?q=${encodeURIComponent(x)}`).catch(() => []))))
    .flat().filter(e => !e.dir && exts.some(x => e.name.toLowerCase().endsWith(x)));
  let localMusic = null;
  const v = await dialog(`<h2>Apresentação</h2>
    <label>Título<input type="text" id="st" value="${esc(title || 'Apresentação')}"></label>
    <div class="cmp"><label>Cada foto fica<select class="field" id="ss"><option value="3">3 segundos</option>
        <option value="5" selected>5 segundos</option><option value="8">8 segundos</option></select></label>
      <label>Movimento<select class="field" id="sk"><option value="zoom">Zoom suave</option><option value="fade">Só transição</option></select></label></div>
    <label>Música<select class="field" id="sm"><option value="">Sem música</option>
      ${audios.map(a => `<option value="${esc(a.path)}">${esc(a.name)}</option>`).join('')}
      <option value="local">Escolher um arquivo do computador…</option></select></label>
    <input type="file" id="sf" accept="audio/*" hidden>
    <label class="switch"><input type="checkbox" id="sv" checked> Tocar o som dos vídeos</label>
    <p class="muted"><span id="se">${plural(rows.length, 'item', 'itens')}, cerca de ${fmtDur(estimate(rows, 5))}.</span> "Salvar como vídeo" grava a apresentação enquanto ela passa e guarda no Drive, na pasta Slideshows.</p>
    <div class="acts"><button class="btn" value="">Cancelar</button><button class="btn" value="rec">Salvar como vídeo</button>
      <button class="btn primary" value="play">${svg('play')}Apresentar</button></div>`,
    d => {
      $('#sm', d).onchange = e => { if (e.target.value === 'local') $('#sf', d).click(); };
      $('#sf', d).onchange = e => { localMusic = e.target.files[0] || null; if (!localMusic) $('#sm', d).value = ''; };
      $('#ss', d).onchange = e => { $('#se', d).textContent = `${plural(rows.length, 'item', 'itens')}, cerca de ${fmtDur(estimate(rows, +e.target.value))}.`; };
    });
  if (!v) return;
  const m = $('#sm', dlg).value;
  const opts = {
    title: $('#st', dlg).value.trim() || 'Apresentação', sec: +$('#ss', dlg).value, kenburns: $('#sk', dlg).value === 'zoom',
    videoSound: $('#sv', dlg).checked,
    music: m === 'local' ? (localMusic && URL.createObjectURL(localMusic)) : m ? withG(`/drive/${enc(m)}`) : null,
  };
  await new Show(rows, opts).run(v === 'rec');
}

function estimate(rows, sec) {
  return 2.5 + rows.reduce((t, r) => t + (r[2] ? Math.min(r[4] || 10, 60) : sec), 0);
}

class Show {
  constructor(rows, opts) {
    Object.assign(this, { rows, opts, i: -1, paused: false, stopped: false });
  }

  load(r) {  // devolve {kind, el, dur} ou null se não abrir
    const id = r[0];
    if (!r[2]) {
      const img = new Image();
      img.src = `/p/${id}`;
      return img.decode().then(() => ({ kind: 'img', el: img, dur: this.opts.sec }), () => null);
    }
    const v = document.createElement('video');
    Object.assign(v, { src: `/p/${id}`, preload: 'auto', playsInline: true, muted: !this.opts.videoSound, crossOrigin: 'anonymous' });
    return new Promise(res => {
      const t = setTimeout(() => res(null), 8000);  // vídeo que o navegador não toca (ex.: HEVC) é pulado
      v.oncanplay = () => { clearTimeout(t); res({ kind: 'video', el: v, dur: Math.min(v.duration || 10, 60) }); };
      v.onerror = () => { clearTimeout(t); res(null); };
    });
  }

  draw(it, alpha, t) {  // fundo desfocado + mídia inteira (em pé não é cortada), com zoom suave opcional
    const { ctx, W, H } = this, el = it.el;
    const w = it.kind === 'img' ? el.naturalWidth : el.videoWidth, h = it.kind === 'img' ? el.naturalHeight : el.videoHeight;
    if (!w || !h) return;
    ctx.globalAlpha = alpha;
    const cover = Math.max(W / w, H / h), fit = Math.min(W / w, H / h);
    ctx.filter = 'blur(40px) brightness(0.55)';
    ctx.drawImage(el, (W - w * cover) / 2, (H - h * cover) / 2, w * cover, h * cover);
    ctx.filter = 'none';
    let k = fit, dx = 0, dy = 0;
    if (it.kind === 'img' && this.opts.kenburns) {
      const p = Math.min(1, t / it.dur), dir = it.n % 2 ? 1 : -1;
      k = fit * (1.02 + 0.1 * p);
      dx = dir * W * 0.02 * (p - 0.5);
      dy = -H * 0.015 * (p - 0.5);
    }
    ctx.drawImage(el, (W - w * k) / 2 + dx, (H - h * k) / 2 + dy, w * k, h * k);
    ctx.globalAlpha = 1;
  }

  titleCard(alpha) {
    const { ctx, W, H, rows } = this;
    const fmt = new Intl.DateTimeFormat(LOCALE, { day: 'numeric', month: 'long', year: 'numeric' });
    const a = fmt.format(new Date(rows[0][1] * 1000)), b = fmt.format(new Date(rows.at(-1)[1] * 1000));
    ctx.globalAlpha = alpha;
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = '#fff';
    ctx.textAlign = 'center';
    ctx.font = `600 ${Math.round(H / 14)}px "Segoe UI", system-ui, sans-serif`;
    ctx.fillText(this.opts.title, W / 2, H / 2);
    ctx.font = `400 ${Math.round(H / 34)}px "Segoe UI", system-ui, sans-serif`;
    ctx.fillStyle = '#ffffffb0';
    ctx.fillText(a === b ? a : `${a} – ${b}`, W / 2, H / 2 + H / 14);
    ctx.globalAlpha = 1;
  }

  ui(record) {
    SHOW.innerHTML = `<canvas></canvas><div class="show-ui">
      <button class="icon-btn" data-s="close" aria-label="Fechar">${svg('close')}</button>
      ${record ? '<span class="rec">Gravando… <span id="srec"></span></span>' : `
      <button class="icon-btn" data-s="prev" aria-label="Anterior">${svg('left')}</button>
      <button class="icon-btn" data-s="pause" aria-label="Pausar">${svg('pause')}</button>
      <button class="icon-btn" data-s="next" aria-label="Próxima">${svg('right')}</button>`}
      <div class="show-bar"><i></i></div></div>`;
    SHOW.showModal();
    const act = a => {
      if (a === 'close') this.stop();
      if (a === 'pause') this.pause();
      if (a === 'next') this.jump(1);
      if (a === 'prev') this.jump(-1);
    };
    SHOW.onclick = e => { const b = e.target.closest('[data-s]'); if (b) act(b.dataset.s); };
    SHOW.onkeydown = e => {
      const k = { ' ': 'pause', ArrowRight: 'next', ArrowLeft: 'prev' }[e.key];
      if (k && !record) { e.preventDefault(); act(k); }
    };
    SHOW.oncancel = e => { e.preventDefault(); this.stop(); };
    let idle;
    SHOW.onpointermove = () => { SHOW.classList.remove('idle'); clearTimeout(idle); idle = setTimeout(() => SHOW.classList.add('idle'), 2500); };
    SHOW.onpointermove();
  }

  pause() {
    this.paused = !this.paused;
    const v = this.cur?.kind === 'video' ? this.cur.el : null;
    if (v) this.paused ? v.pause() : v.play();
    if (this.music) this.paused ? this.music.pause() : this.music.play();
    $('[data-s=pause]', SHOW).innerHTML = svg(this.paused ? 'play' : 'pause');
  }

  jump(d) { this.skip = d; }

  stop() { this.stopped = true; }

  async run(record) {
    this.ui(record);
    const canvas = $('canvas', SHOW);
    if (record) Object.assign(canvas, { width: 1920, height: 1080 });
    else Object.assign(canvas, { width: innerWidth * devicePixelRatio, height: innerHeight * devicePixelRatio });
    Object.assign(this, { canvas, ctx: canvas.getContext('2d'), W: canvas.width, H: canvas.height });
    const audio = new (window.AudioContext || window.webkitAudioContext)();
    const mix = audio.createMediaStreamDestination();
    // silêncio contínuo na trilha de áudio: sem som chegando, o gravador do navegador não grava nada
    const silent = audio.createConstantSource(), mute = audio.createGain();
    mute.gain.value = 0;
    silent.connect(mute).connect(mix);
    silent.start();
    const route = el => { const s = audio.createMediaElementSource(el); s.connect(audio.destination); if (record) s.connect(mix); };
    if (this.opts.music) {
      this.music = Object.assign(new Audio(this.opts.music), { loop: true, crossOrigin: 'anonymous', volume: 0.8 });
      route(this.music);
      this.music.play().catch(() => {});
    }
    let rec, chunks = [];
    if (record) {
      const stream = new MediaStream([...canvas.captureStream(30).getVideoTracks(), ...mix.stream.getAudioTracks()]);
      const type = ['video/webm;codecs=vp9,opus', 'video/webm;codecs=vp8,opus', 'video/webm'].find(t => MediaRecorder.isTypeSupported(t));
      rec = new MediaRecorder(stream, { mimeType: type, videoBitsPerSecond: 8e6 });
      rec.ondataavailable = e => e.data.size && chunks.push(e.data);
      rec.start(1000);
    }
    const total = estimate(this.rows, this.opts.sec), bar = $('.show-bar i', SHOW);
    const frames = fn => new Promise(res => {  // roda fn(t) a cada quadro até ela devolver true
      let last = performance.now(), t = 0;
      const tick = now => {
        if (!this.paused) t += (now - last) / 1000;
        last = now;
        if (this.stopped || fn(t)) return res();
        requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    });
    await frames(t => { this.titleCard(Math.min(1, t / 0.5)); return t >= 2.5; });
    let next = this.load(this.rows[0]), prev = null, done = 2.5;
    for (this.i = 0; this.i < this.rows.length && !this.stopped; this.i++) {
      const it = await next;
      next = this.i + 1 < this.rows.length ? this.load(this.rows[this.i + 1]) : null;
      if (!it) continue;
      it.n = this.i;
      this.cur = it;
      if (it.kind === 'video') {
        it.el.currentTime = 0;
        if (this.music) this.music.volume = this.opts.videoSound ? 0.2 : 0.8;  // a música abaixa quando o vídeo fala
        if (this.opts.videoSound) route(it.el);
        await it.el.play().catch(() => {});
      }
      this.skip = 0;
      await frames(t => {
        const fade = Math.min(1, t / FADE);
        if (prev && fade < 1) this.draw(prev, 1, prev.dur + t);
        this.draw(it, prev ? fade : 1, t);
        bar.style.width = `${Math.min(100, (done + t) / total * 100)}%`;
        if (record) $('#srec', SHOW).textContent = `${fmtDur(done + t)} de ${fmtDur(total)}`;
        return this.skip || t >= it.dur || (it.kind === 'video' && it.el.ended);
      });
      if (it.kind === 'video') { it.el.pause(); if (this.music) this.music.volume = 0.8; }
      done += it.dur;
      if (this.skip < 0) this.i = Math.max(-1, this.i - 2);
      if (this.skip < 0) next = this.load(this.rows[this.i + 1]);
      prev = it;
    }
    if (!this.stopped && prev) await frames(t => { this.draw(prev, 1, prev.dur); this.ctx.fillStyle = `rgba(0,0,0,${Math.min(1, t)})`; this.ctx.fillRect(0, 0, this.W, this.H); return t >= 1.2; });
    this.music?.pause();
    audio.close();
    const cancelled = this.stopped;
    SHOW.close();
    SHOW.innerHTML = '';
    if (!record) return;
    await new Promise(res => { rec.onstop = res; rec.stop(); });
    if (cancelled) return toast('Gravação cancelada. Nada foi salvo.');
    const blob = new Blob(chunks, { type: 'video/webm' });
    if (!blob.size) return toast('A gravação saiu vazia e não foi salva. Deixe a janela aberta e visível enquanto grava.');
    const name = `${this.opts.title.replace(/[<>:"/\\|?*]/g, '_')}.webm`;
    await uploadAll([new File([blob], name, { type: 'video/webm' })], f => `/api/drive/upload?dir=${encodeURIComponent('Slideshows')}&name=${encodeURIComponent(f.name)}`);
    toast(`Vídeo salvo no Drive, na pasta Slideshows (${fmtSize(blob.size)}).`);
  }
}
