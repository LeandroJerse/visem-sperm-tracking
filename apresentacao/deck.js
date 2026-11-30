/* Defence deck runtime: navigation, scaling and the interactive figures.
   All numbers come from data/dados.js, exported from the saved results by
   scripts/apresentacao/exportar_dados_tcc.py. */
(() => {
  'use strict';
  const D = window.TCC;
  const stage = document.getElementById('stage');
  const slides = [...document.querySelectorAll('.slide')];
  const fmt = (x, d = 3) => (x == null ? '—' : x.toFixed(d).replace('.', ','));
  const COLOR = { classico: 'var(--classico)', hibrido: 'var(--hibrido)', profundo: 'var(--profundo)' };
  let current = 0;

  /* ---------- scaling ---------- */
  function fit() {
    const s = Math.min(window.innerWidth / 1920, window.innerHeight / 1080);
    stage.style.transform = `scale(${s}) translate(-50%, -50%)`;
  }
  window.addEventListener('resize', fit);
  fit();

  /* ---------- footer on every slide but covers ---------- */
  slides.forEach((s, i) => {
    if (s.classList.contains('cover')) return;
    const f = document.createElement('div');
    f.className = 'foot';
    f.innerHTML = `<span class="mark"><span class="pair inline" aria-hidden="true"><i class="a"></i><i class="d"></i></span>Detecção e rastreamento de espermatozoides · FACOM/UFU</span><span class="num">${i + 1} / ${slides.length}</span>`;
    s.appendChild(f);
  });

  /* ---------- navigation ---------- */
  const notesEl = document.getElementById('notes');
  function go(n, push = true) {
    n = Math.max(0, Math.min(slides.length - 1, n));
    slides[current].classList.remove('active');
    slides[current].querySelectorAll('video').forEach((v) => v.pause());
    current = n;
    const s = slides[current];
    s.classList.add('active');
    s.querySelectorAll('video[autoplay]').forEach((v) => { v.currentTime = 0; v.play().catch(() => {}); });
    document.getElementById('count').textContent = `${current + 1} / ${slides.length}`;
    document.getElementById('progress').style.width = `${((current + 1) / slides.length) * 100}%`;
    const note = s.querySelector('aside.notes');
    document.getElementById('notes-title').textContent = `${current + 1}. ${s.dataset.title || ''}`;
    document.getElementById('notes-text').textContent = note ? note.textContent.trim() : '';
    if (push) history.replaceState(null, '', `#${current + 1}`);
    (onEnter[s.dataset.title] || (() => {}))();
  }
  let jump = '';
  document.addEventListener('keydown', (e) => {
    const tg = e.target instanceof Element ? e.target : null;
    if (tg && tg.matches('input, textarea')) return;
    if (tg && tg.id === 'iou-det' && e.key.startsWith('Arrow')) return;
    const k = e.key;
    if (['ArrowRight', 'PageDown', ' '].includes(k)) { e.preventDefault(); go(current + 1); }
    else if (['ArrowLeft', 'PageUp'].includes(k)) { e.preventDefault(); go(current - 1); }
    else if (k === 'Home') go(0);
    else if (k === 'End') go(slides.length - 1);
    else if (k === 'n' || k === 'N') notesEl.classList.toggle('open');
    else if (k === 'f' || k === 'F') toggleFull();
    else if (k === 'g' || k === 'G') jump = 'g';
    else if (/^[0-9]$/.test(k) && jump.startsWith('g')) {
      jump += k;
      clearTimeout(go.t);
      go.t = setTimeout(() => { go(parseInt(jump.slice(1), 10) - 1); jump = ''; }, 600);
    }
  });
  document.getElementById('prev').onclick = () => go(current - 1);
  document.getElementById('next').onclick = () => go(current + 1);
  document.getElementById('notes-btn').onclick = () => notesEl.classList.toggle('open');
  document.getElementById('full-btn').onclick = toggleFull;
  function toggleFull() {
    if (document.fullscreenElement) document.exitFullscreen();
    else document.documentElement.requestFullscreen().catch(() => {});
  }
  // swipe on touch screens
  let tx = null;
  stage.addEventListener('touchstart', (e) => { tx = e.touches[0].clientX; }, { passive: true });
  stage.addEventListener('touchend', (e) => {
    if (tx == null || e.target.closest('#iou-board')) return;
    const dx = e.changedTouches[0].clientX - tx;
    if (Math.abs(dx) > 60) go(current + (dx < 0 ? 1 : -1));
    tx = null;
  });

  /* ---------- helpers ---------- */
  function segment(group, cb) {
    group.querySelectorAll('button').forEach((b) => b.addEventListener('click', () => {
      group.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
      cb(b);
    }));
  }
  function bars(el, rows, opts = {}) {
    // rows: [{key,label,value,color,ci}]
    const max = opts.max || 1;
    if (!el.dataset.built) {
      el.innerHTML = '';
      rows.forEach((r) => {
        const row = document.createElement('div');
        row.className = 'bar';
        row.dataset.key = r.key;
        row.innerHTML = `<span class="label">${r.label}</span><span class="track"><span class="fill"></span><span class="ci" hidden></span>${opts.ref != null ? '<span class="ref"></span>' : ''}</span><span class="value"></span>`;
        el.appendChild(row);
      });
      el.dataset.built = '1';
    }
    // order rows by value, keep elements (animate width; reorder by flex order)
    const sorted = [...rows].sort((a, b) => (b.value ?? 0) - (a.value ?? 0));
    sorted.forEach((r, i) => {
      const row = el.querySelector(`[data-key="${r.key}"]`);
      row.style.order = i;
      const fill = row.querySelector('.fill');
      fill.style.width = `${Math.max(0, (r.value ?? 0) / max) * 100}%`;
      fill.style.background = r.color;
      row.querySelector('.value').textContent = opts.format ? opts.format(r.value) : fmt(r.value);
      const ci = row.querySelector('.ci');
      if (r.ci) { ci.hidden = false; ci.style.left = `${(r.ci[0] / max) * 100}%`; ci.style.width = `${((r.ci[1] - r.ci[0]) / max) * 100}%`; }
      else ci.hidden = true;
      const ref = row.querySelector('.ref');
      if (ref) ref.style.left = `${(opts.ref / max) * 100}%`;
    });
  }
  const S = D.sistemas;
  const keys = Object.keys(S);

  /* ---------- 7: panels of the development cycles ---------- */
  const panelNames = { faster_rcnn: 'Faster R-CNN', yolo11s: 'YOLO11s', blobs_hibrido: 'Blobs + SVM', blobs_classico: 'Blobs' };
  const panelFam = { faster_rcnn: 'profundo', yolo11s: 'profundo', blobs_hibrido: 'hibrido', blobs_classico: 'classico' };
  function drawPanels(p) {
    const vals = D.ciclos[p];
    bars(document.getElementById('chart-panels'), Object.keys(panelNames).map((k) => ({ key: k, label: panelNames[k], value: vals[k], color: COLOR[panelFam[k]] })));
  }
  drawPanels('selecao');
  segment(document.querySelector('[data-title="O problema da comparação"] .seg'), (b) => drawPanels(b.dataset.panel));

  /* ---------- 8: nested CV ---------- */
  const FOLDS = [
    { teste: ['13', '29', '52', '54'], val: ['24', '30', '47'] },
    { teste: ['14', '24', '38', '82'], val: ['21', '35', '60'] },
    { teste: ['15', '22', '30', '35'], val: ['38', '54', '60'] },
    { teste: ['19', '23', '36', '60'], val: ['12', '15', '35'] },
    { teste: ['11', '12', '21', '47'], val: ['15', '36', '60'] },
  ];
  const PARTS = ['11', '12', '13', '14', '15', '19', '21', '22', '23', '24', '29', '30', '35', '36', '38', '47', '52', '54', '60', '82'];
  const cv = document.getElementById('cv');
  FOLDS.forEach((f, i) => {
    const row = document.createElement('div');
    row.className = 'cv-row';
    row.innerHTML = `<span class="lab">Dobra ${i}</span>` + PARTS.map((p) => `<span class="cv-cell ${f.teste.includes(p) ? 'teste' : f.val.includes(p) ? 'val' : 'treino'}">${p}</span>`).join('');
    cv.appendChild(row);
  });
  const foldPicker = document.getElementById('fold-picker');
  foldPicker.innerHTML = ['Todas', '0', '1', '2', '3', '4'].map((t, i) => `<button aria-pressed="${i === 0}" data-f="${i - 1}">${i === 0 ? t : 'Dobra ' + t}</button>`).join('');
  function showFold(n) {
    cv.querySelectorAll('.cv-row').forEach((r, i) => { r.style.opacity = n < 0 || n === i ? 1 : 0.18; r.classList.toggle('on', n === i); });
  }
  segment(foldPicker, (b) => { stopCycle(); showFold(parseInt(b.dataset.f, 10)); });
  let cycleT = null;
  function stopCycle() { clearInterval(cycleT); cycleT = null; }

  /* ---------- 9: successive halving ---------- */
  const hv = document.getElementById('halving');
  hv.innerHTML = Array.from({ length: 8 }, (_, i) => `<div class="hv-bar ${[2, 5].includes(i) ? 'win' : ''}"><div class="col100"></div><div class="col25"></div><span>c${i}</span></div>`).join('');

  /* ---------- 10: IoU playground ---------- */
  const board = document.getElementById('iou-board');
  const PX = 14; // screen pixels per image pixel
  const gt = { x: 0, y: 0, s: 20 };
  const det = { x: 0, y: 0, s: 20 };
  const gtEl = document.getElementById('iou-gt'), detEl = document.getElementById('iou-det'), interEl = document.getElementById('iou-inter');
  function centerGt() { gt.x = 900 / PX / 2 - gt.s / 2; gt.y = 600 / PX / 2 - gt.s / 2; }
  centerGt();
  det.s = 26; det.x = gt.x + 1; det.y = gt.y - 1; document.getElementById('iou-size').value = 26;
  function place(el, b) { el.style.left = `${b.x * PX}px`; el.style.top = `${b.y * PX}px`; el.style.width = `${b.s * PX}px`; el.style.height = `${b.s * PX}px`; }
  function iouUpdate() {
    place(gtEl, gt); place(detEl, det);
    const ix = Math.max(0, Math.min(gt.x + gt.s, det.x + det.s) - Math.max(gt.x, det.x));
    const iy = Math.max(0, Math.min(gt.y + gt.s, det.y + det.s) - Math.max(gt.y, det.y));
    const inter = ix * iy, uni = gt.s * gt.s + det.s * det.s - inter, iou = inter / uni;
    if (inter > 0) { interEl.hidden = false; place(interEl, { x: Math.max(gt.x, det.x), y: Math.max(gt.y, det.y), s: 0 }); interEl.style.width = `${ix * PX}px`; interEl.style.height = `${iy * PX}px`; }
    else interEl.hidden = true;
    const dist = Math.hypot(gt.x + gt.s / 2 - det.x - det.s / 2, gt.y + gt.s / 2 - det.y - det.s / 2);
    document.getElementById('iou-value').textContent = fmt(iou, 2);
    const v = document.getElementById('iou-verdict');
    v.textContent = iou >= 0.5 ? 'Par válido' : dist <= 10 ? 'Sem par — mas o centro está a menos de 10 px' : 'Sem par';
    v.className = 'verdict ' + (iou >= 0.5 ? 'ok' : 'no');
    document.getElementById('iou-dist').textContent = `${fmt(dist, 1)} px`;
    document.getElementById('iou-side').textContent = `${det.s} px`;
    detEl.setAttribute('aria-valuetext', `IoU ${fmt(iou, 2)}`);
  }
  let drag = null;
  detEl.addEventListener('pointerdown', (e) => { drag = { x: e.clientX, y: e.clientY, bx: det.x, by: det.y }; detEl.setPointerCapture(e.pointerId); });
  detEl.addEventListener('pointermove', (e) => {
    if (!drag) return;
    const scale = board.getBoundingClientRect().width / 900;
    det.x = drag.bx + (e.clientX - drag.x) / scale / PX;
    det.y = drag.by + (e.clientY - drag.y) / scale / PX;
    det.x = Math.round(det.x * 2) / 2; det.y = Math.round(det.y * 2) / 2;
    iouUpdate();
  });
  detEl.addEventListener('pointerup', () => { drag = null; });
  detEl.addEventListener('keydown', (e) => {
    const m = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (!m) return;
    e.preventDefault(); det.x += m[0]; det.y += m[1]; iouUpdate();
  });
  document.getElementById('iou-size').addEventListener('input', (e) => {
    const c = { x: det.x + det.s / 2, y: det.y + det.s / 2 };
    det.s = parseInt(e.target.value, 10); det.x = c.x - det.s / 2; det.y = c.y - det.s / 2; iouUpdate();
  });
  iouUpdate();

  /* ---------- 11: main F1 ---------- */
  function drawF1(track) {
    bars(document.getElementById('chart-f1'), keys.map((k) => ({ key: k, label: S[k].nome, value: S[k][track].f1, ci: S[k][track].ic, color: COLOR[S[k].familia] })));
  }
  drawF1('pipeline');
  segment(document.querySelector('[data-title="Resultado principal"] .seg'), (b) => drawF1(b.dataset.track));

  /* ---------- 12: seeds ---------- */
  (function seeds() {
    const el = document.getElementById('seeds');
    const lo = 0.5, hi = 0.9, x = (v) => `calc(330px + (100% - 520px) * ${(v - lo) / (hi - lo)})`;
    const nets = [['yolo11s', 'YOLO11s'], ['faster_rcnn', 'Faster R-CNN'], ['ssdlite_mobilenet', 'SSDLite']];
    let html = '<div class="axis"></div>';
    [0.5, 0.6, 0.7, 0.8, 0.9].forEach((t) => { html += `<span class="tick" style="left:${x(t)}">${fmt(t, 1)}</span>`; });
    nets.forEach(([k, name], i) => {
      const vals = D.sementes[k].map((v) => v.f1);
      const top = 20 + i * 100;
      html += `<div class="lane" style="top:${top}px"><span class="name">${name}</span></div>`;
      html += `<span class="span" style="top:${top + 38}px; left:${x(Math.min(...vals))}; width:calc((100% - 520px) * ${(Math.max(...vals) - Math.min(...vals)) / (hi - lo)})"></span>`;
      html += `<span class="seeds-range" style="top:${top + 28}px">${fmt(Math.min(...vals))}–${fmt(Math.max(...vals))}</span>`;
      [...D.sementes[k]].sort((p, q) => (p.semente === 42) - (q.semente === 42)).forEach((v) => {
        html += `<span class="dot${v.semente === 42 ? ' main' : ''}" title="semente ${v.semente}: ${fmt(v.f1)}" style="top:${top + 30}px; left:${x(v.f1)}; background:${v.semente === 42 ? 'var(--ink)' : COLOR.profundo}"></span>`;
      });
    });
    el.innerHTML = html + `<div class="legend" style="position:absolute; right:40px; top:-6px"><span><i style="background:var(--ink)"></i>semente 42</span><span><i style="background:var(--profundo)"></i>outras sementes</span></div>`;
  })();

  /* ---------- 13: synchronized videos ---------- */
  const vl = document.getElementById('vc-left'), vr = document.getElementById('vc-right');
  let vcPart = 'best', vcSys = 'faster_rcnn';
  const bestOf = (k) => { const p = S[k].pipeline.participantes; return Object.keys(p).reduce((a, b) => ((p[b] ?? 0) > (p[a] ?? 0) ? b : a)); };
  const picker = document.getElementById('sys-picker');
  picker.innerHTML = keys.map((k) => `<button data-k="${k}" data-f="${S[k].familia}" aria-pressed="${k === vcSys}">${S[k].nome}</button>`).join('');
  function loadVideos(keepTime) {
    const part = vcPart === 'best' ? bestOf(vcSys) : vcPart;
    const sameClip = vl.src.endsWith(`p${part}_anotacao.mp4`);
    const t = keepTime && sameClip ? vl.currentTime : 0;
    const left = `assets/video/p${part}_anotacao.mp4`;
    const ready = (v) => new Promise((res) => (v.readyState >= 1 ? res() : v.addEventListener('loadedmetadata', res, { once: true })));
    if (!vl.src.endsWith(left)) { vl.src = left; vl.poster = left.replace('.mp4', '.jpg'); }
    vr.src = `assets/video/p${part}_${vcSys}.mp4`;
    vr.poster = vr.src.replace('.mp4', '.jpg');
    const token = (loadVideos.token = (loadVideos.token || 0) + 1);
    Promise.all([ready(vl), ready(vr)]).then(() => {
      if (token !== loadVideos.token) return;
      vl.currentTime = t; vr.currentTime = t;
      if (slides[current].dataset.title === 'Veja os sistemas') { vl.play().catch(() => {}); vr.play().catch(() => {}); }
    });
    document.getElementById('vc-tag').textContent = S[vcSys].nome;
    const f1 = S[vcSys].pipeline.participantes[part];
    document.getElementById('vc-f1').textContent = vcPart === 'best'
      ? `Melhor participante: ${part} · F1 ${fmt(f1)}`
      : `Participante ${part} · F1 ${fmt(f1)}`;
  }
  setInterval(() => { if (!vl.paused && Math.abs(vl.currentTime - vr.currentTime) > 0.08) vr.currentTime = vl.currentTime; }, 500);
  segment(picker, (b) => { vcSys = b.dataset.k; loadVideos(true); });
  segment(document.getElementById('part-picker'), (b) => { vcPart = b.dataset.p; loadVideos(false); });
  [vl, vr].forEach((v) => v.addEventListener('click', () => { const p = vl.paused; [vl, vr].forEach((x) => (p ? x.play() : x.pause())); }));

  /* ---------- 14: sensitivity ---------- */
  function drawSens(c) {
    bars(document.getElementById('chart-sens'), keys.map((k) => ({ key: k, label: S[k].nome, value: S[k].pipeline[c], color: COLOR[S[k].familia] })));
  }
  drawSens('f1');
  segment(document.querySelector('[data-title="Geometria das caixas"] .seg'), (b) => drawSens(b.dataset.crit));

  /* ---------- 15: small individuals ---------- */
  bars(document.getElementById('chart-small'), keys.map((k) => ({ key: k, label: S[k].nome, value: S[k].pipeline.pequenos / S[k].pipeline.pequenos_total, color: COLOR[S[k].familia] })),
    { max: 0.25, format: (v) => (v < 0.01 ? `${(v * 100).toFixed(1).replace('.', ',')}%` : `${Math.round(v * 100)}%`) });

  /* ---------- 16: heatmap ---------- */
  (function heat() {
    const el = document.getElementById('heat');
    const order = [...keys].sort((a, b) => S[b].pipeline.f1 - S[a].pipeline.f1);
    el.style.gridTemplateColumns = `260px repeat(${PARTS.length}, 1fr)`;
    let html = '<span></span>' + PARTS.map((p) => `<span class="h">${p}</span>`).join('');
    const shade = (v) => {
      const t = Math.max(0, Math.min(1, v));
      const l = 92 - t * 62;
      return `hsl(205 45% ${l}%)`;
    };
    order.forEach((k) => {
      html += `<span class="r">${S[k].nome}</span>`;
      PARTS.forEach((p) => {
        const v = S[k].pipeline.participantes[p] ?? 0;
        html += `<span class="c" tabindex="0" data-k="${k}" data-p="${p}" style="background:${shade(v)}; color:${v > 0.55 ? '#fff' : 'var(--ink)'}">${fmt(v, 2)}</span>`;
      });
    });
    el.innerHTML = html;
    const read = document.getElementById('heat-read');
    const base = read.textContent;
    el.addEventListener('mouseover', (e) => {
      const c = e.target.closest('.c'); if (!c) return;
      const p = c.dataset.p;
      const best = order.reduce((a, k) => ((S[k].pipeline.participantes[p] ?? 0) > (S[a].pipeline.participantes[p] ?? 0) ? k : a), order[0]);
      read.textContent = `Participante ${p}: ${S[c.dataset.k].nome} tem F1 ${fmt(S[c.dataset.k].pipeline.participantes[p])}; o melhor neste vídeo é ${S[best].nome}, com ${fmt(S[best].pipeline.participantes[p])}.`;
    });
    el.addEventListener('focusin', (e) => e.target.dispatchEvent(new MouseEvent('mouseover', { bubbles: true })));
    el.addEventListener('mouseleave', () => { read.textContent = base; });
  })();

  /* ---------- 17: tracking ---------- */
  bars(document.getElementById('chart-hota'), keys.filter((k) => S[k].rastreamento).map((k) => ({ key: k, label: S[k].nome, value: S[k].rastreamento.hota, color: COLOR[S[k].familia] })), { ref: D.oraculo ? D.oraculo.hota : D.ciclos.oraculo_hota });
  const trk = document.getElementById('trk-video');
  segment(document.getElementById('trk-picker'), (b) => {
    trk.src = `assets/video/p82_trajetorias_${b.dataset.t}.mp4`; trk.poster = trk.src.replace('.mp4', '.jpg'); trk.play().catch(() => {});
    trk.parentElement.querySelector('.tag').textContent = `Trajetórias · ${S[b.dataset.t].nome}`;
  });

  /* ---------- 18: cost ---------- */
  (function cost() {
    const rows = D.custo.filter((r) => S[r.sistema].familia === 'profundo' ? r.dispositivo === 'cuda' : true).sort((a, b) => (a.dispositivo === b.dispositivo ? a.mediana - b.mediana : a.dispositivo === 'cuda' ? -1 : 1));
    const post = (r) => (r.k > 1 ? `${r.k} quadros` : '1 quadro') + (r.a < 1 ? `, a = ${fmt(r.a, 1)}` : '');
    document.getElementById('cost-table').classList.add('cost');
    document.getElementById('cost-table').innerHTML = `<table><thead><tr><th>Sistema</th><th>Dispositivo</th><th>Pós-processamento escolhido</th><th class="n">Mediana (ms)</th><th class="n">p95 (ms)</th><th class="n">Quadros/s</th></tr></thead><tbody>${rows.map((r) => `<tr><td>${S[r.sistema].nome}</td><td>${r.dispositivo === 'cuda' ? 'GPU' : 'CPU'}</td><td>${post(r)}</td><td class="n">${fmt(r.mediana, 1)}</td><td class="n">${fmt(r.p95, 1)}</td><td class="n">${fmt(1000 / r.mediana, 1)}</td></tr>`).join('')}</tbody></table>`;
  })();

  /* any looping clip pauses or resumes on click (the comparison pair stays in step) */
  document.querySelectorAll('video:not(#vc-left):not(#vc-right)').forEach((v) => v.addEventListener('click', () => (v.paused ? v.play() : v.pause())));

  /* ---------- per-slide entry hooks ---------- */
  const onEnter = {
    'Validação cruzada aninhada': () => {
      stopCycle();
      let i = 0; showFold(0);
      foldPicker.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x.dataset.f === '0')));
      cycleT = setInterval(() => { i = (i + 1) % 5; showFold(i); foldPicker.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x.dataset.f === String(i)))); }, 2200);
    },
    'Veja os sistemas': () => loadVideos(false),
  };

  window.deckGo = (n) => go(n - 1);
  window.addEventListener('hashchange', () => {
    const n = parseInt(location.hash.slice(1), 10) - 1;
    if (Number.isFinite(n) && n !== current) go(n, false);
  });
  const start = parseInt((location.hash || '#1').slice(1), 10) - 1;
  slides[0].classList.add('active');
  go(Number.isFinite(start) ? start : 0, false);
})();
