/* Defence deck runtime: navigation, scaling and the interactive figures.
   All numbers come from data/dados.js, exported from the saved results by
   scripts/apresentacao/exportar_dados_tcc.py. This deck covers detection only. */
(() => {
  'use strict';
  const D = window.TCC;
  const stage = document.getElementById('stage');
  const slides = [...document.querySelectorAll('.slide')];
  const mainCount = slides.filter((s) => !s.classList.contains('reserve')).length;
  const fmt = (x, d = 3) => (x == null ? '—' : x.toFixed(d).replace('.', ','));
  const COLOR = { classico: 'var(--classico)', hibrido: 'var(--hibrido)', profundo: 'var(--profundo)' };
  const bySlide = (title) => slides.find((s) => s.dataset.title === title);
  let current = 0;

  /* ---------- scaling ---------- */
  function fit() {
    const viewport = document.documentElement;
    const s = Math.min(viewport.clientWidth / 1920, viewport.clientHeight / 1080);
    stage.style.transform = `scale(${s}) translate(-50%, -50%)`;
  }
  window.addEventListener('resize', fit);
  fit();

  /* ---------- footer on every slide but covers ---------- */
  slides.forEach((s, i) => {
    if (s.classList.contains('cover')) return;
    const f = document.createElement('div');
    f.className = 'foot';
    const pos = s.classList.contains('reserve') ? `Reserva · ${i + 1}` : `${i + 1} / ${mainCount}`;
    const part = s.dataset.part ? `<span class="part">${s.dataset.part}</span>` : '';
    f.innerHTML = `<span class="mark"><span class="pair inline" aria-hidden="true"><i class="a"></i><i class="d"></i></span>Detecção de espermatozoides · FACOM/UFU</span>${part}<span class="num">${pos}</span>`;
    s.appendChild(f);
  });

  /* ---------- journey rail: where we are in the development story ---------- */
  const STAGES = ['Clássicos', 'Híbridos', 'Temporal', 'Pequenos', 'YOLO11s', 'Caixas', 'Mais redes', 'Comparação justa'];
  slides.forEach((s) => {
    const st = parseInt(s.dataset.stage, 10);
    if (!st) return;
    const r = document.createElement('ol');
    r.className = 'rail';
    r.setAttribute('aria-label', `Etapa ${st} de ${STAGES.length}: ${STAGES[st - 1]}`);
    r.innerHTML = STAGES.map((n, k) => `<li class="${k + 1 < st ? 'done' : k + 1 === st ? 'now' : ''}"><span>${k + 1}</span>${n}</li>`).join('');
    s.prepend(r);
  });

  /* ---------- navigation ---------- */
  const notesEl = document.getElementById('notes');
  const onEnter = {};
  /* progressive reveal: a slide with data-steps="N" consumes → and ← until its steps run out.
     Elements carry data-show="k" (visible from step k), data-dim="k1 k2" (dimmed at those steps)
     and data-on="k1 k2" (class st-on at those steps). With no class the final state shows (print/PDF). */
  const stepsOf = (s) => parseInt(s.dataset.steps || '0', 10);
  function setStep(s, k) {
    s.dataset.step = String(k);
    const has = (e, attr) => e.dataset[attr].split(' ').includes(String(k));
    s.querySelectorAll('[data-show]').forEach((e) => e.classList.toggle('st-hide', k < parseInt(e.dataset.show, 10)));
    s.querySelectorAll('[data-dim]').forEach((e) => e.classList.toggle('st-dim', has(e, 'dim')));
    s.querySelectorAll('[data-on]').forEach((e) => e.classList.toggle('st-on', has(e, 'on')));
  }
  function advance(d) {
    const s = slides[current], n = stepsOf(s);
    if (n) {
      const k = parseInt(s.dataset.step || String(n), 10);
      if (d > 0 && k < n) { setStep(s, k + 1); return; }
      if (d < 0 && k > 0) { setStep(s, k - 1); return; }
    }
    go(current + d, true, d);
  }
  window.addEventListener('beforeprint', () => slides.forEach((s) => { if (stepsOf(s)) setStep(s, stepsOf(s)); }));
  function go(n, push = true, dir = 1) {
    n = Math.max(0, Math.min(slides.length - 1, n));
    slides[current].classList.remove('active');
    slides[current].querySelectorAll('video').forEach((v) => v.pause());
    current = n;
    const s = slides[current];
    s.classList.add('active');
    if (stepsOf(s)) { s.classList.add('st-instant'); setStep(s, dir < 0 ? stepsOf(s) : 0); requestAnimationFrame(() => requestAnimationFrame(() => s.classList.remove('st-instant'))); }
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
    if (['ArrowRight', 'PageDown', ' '].includes(k)) { e.preventDefault(); advance(1); }
    else if (['ArrowLeft', 'PageUp'].includes(k)) { e.preventDefault(); advance(-1); }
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
  document.getElementById('prev').onclick = () => advance(-1);
  document.getElementById('next').onclick = () => advance(1);
  document.getElementById('notes-btn').onclick = () => notesEl.classList.toggle('open');
  document.getElementById('full-btn').onclick = toggleFull;
  function toggleFull() {
    if (document.fullscreenElement) document.exitFullscreen();
    else document.documentElement.requestFullscreen().catch(() => {});
  }
  let tx = null;
  stage.addEventListener('touchstart', (e) => { tx = e.touches[0].clientX; }, { passive: true });
  stage.addEventListener('touchend', (e) => {
    if (tx == null || e.target.closest('#iou-board, .no-swipe, input')) return;
    const dx = e.changedTouches[0].clientX - tx;
    if (Math.abs(dx) > 60) advance(dx < 0 ? 1 : -1);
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
    const max = opts.max || 1;
    if (!el.dataset.built) {
      el.innerHTML = '';
      rows.forEach((r) => {
        const row = document.createElement('div');
        row.className = 'bar';
        row.dataset.key = r.key;
        row.innerHTML = `<span class="label">${r.label}</span><span class="track"><span class="fill"></span><span class="ci" hidden></span></span><span class="value"></span>`;
        el.appendChild(row);
      });
      el.dataset.built = '1';
    }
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
    });
  }
  const S = D.sistemas;
  // exact micro F1 from the summed counts (the exported f1 is pre-rounded to 4 decimals)
  Object.values(S).forEach((s) => ['bruta', 'pipeline'].forEach((t) => { const x = s[t]; if (x.tp != null) x.f1 = (2 * x.tp) / (2 * x.tp + x.fp + x.fn); }));
  const keys = Object.keys(S);
  const safe = (name, fn) => { try { fn(); } catch (err) { console.error(`[deck] ${name}`, err); } };

  /* ---------- 2: motivation, expected box ---------- */
  safe('motivacao', () => {
    const frame = document.getElementById('motiv-frame');
    const v = document.getElementById('motiv-video');
    segment(document.getElementById('motiv-seg'), (b) => {
      const box = b.dataset.m === 'box';
      frame.classList.toggle('show-box', box);
      if (box) { v.pause(); v.currentTime = 0; } else v.play().catch(() => {});
    });
    onEnter['Motivação'] = () => {
      frame.classList.remove('show-box');
      document.querySelectorAll('#motiv-seg button').forEach((x) => x.setAttribute('aria-pressed', String(x.dataset.m === 'video')));
    };
  });

  /* ---------- development-cycle panels, all nine systems (monografia/tabelas/nove_sistemas_*.tex) ---------- */
  safe('paineis', () => {
    const CICLOS = {
      selecao: { limiar_classico: 0.257, blobs_classico: 0.669, watershed_classico: 0.338, limiar_hibrido: 0.630, blobs_hibrido: 0.539, watershed_hibrido: 0.343, yolo11s: 0.639, faster_rcnn: 0.591, ssdlite_mobilenet: 0.185 },
      final: { limiar_classico: 0.020, blobs_classico: 0.497, watershed_classico: 0.577, limiar_hibrido: 0.453, blobs_hibrido: 0.782, watershed_hibrido: 0.608, yolo11s: 0.812, faster_rcnn: 0.850, ssdlite_mobilenet: 0.205 },
    };
    const META = { selecao: 'Participantes 13, 29, 52 e 54 · 5.850 quadros', final: 'Participantes 14, 24, 38 e 82 · 5.910 quadros' };
    const HL = { blobs_classico: 1, faster_rcnn: 1 };
    const rk = document.getElementById('rk');
    const ROW = 100 / keys.length;
    const rows = {};
    keys.forEach((k) => {
      const r = document.createElement('div');
      r.className = 'rk-row' + (HL[k] ? ' hl' : '');
      r.innerHTML = `<span class="rk-pos"></span><span class="rk-name">${S[k].familia === 'classico' ? (k === 'limiar_classico' ? 'Limiarização clássica' : S[k].nome + ' clássico') : S[k].nome}</span><span class="rk-track"><span class="rk-fill" style="background:${COLOR[S[k].familia]}"></span></span><span class="rk-val"></span><span class="rk-move"></span>`;
      r.style.height = `${ROW}%`;
      rk.appendChild(r); rows[k] = { el: r, v: 0 };
    });
    const rankOf = (p) => { const o = [...keys].sort((a, b) => CICLOS[p][b] - CICLOS[p][a]); return Object.fromEntries(o.map((k, i) => [k, i + 1])); };
    const R = { selecao: rankOf('selecao'), final: rankOf('final') };
    const tween = (o, to, el) => {
      const from = o.v, t0 = performance.now(), D = 850;
      cancelAnimationFrame(o.raf);
      const step = (t) => { const x = Math.min(1, (t - t0) / D), e = 1 - Math.pow(1 - x, 3); o.v = from + (to - from) * e; el.textContent = fmt(o.v); if (x < 1) o.raf = requestAnimationFrame(step); };
      o.raf = requestAnimationFrame(step);
    };
    const draw = (p, instant) => {
      const other = p === 'final' ? 'selecao' : 'final';
      document.getElementById('rk-who').textContent = META[p];
      rk.classList.toggle('instant', !!instant);
      keys.forEach((k) => {
        const o = rows[k], r = R[p][k], v = CICLOS[p][k];
        o.el.style.top = `${(r - 1) * ROW}%`;
        o.el.querySelector('.rk-pos').textContent = `${r}º`;
        o.el.querySelector('.rk-fill').style.width = `${v * 100}%`;
        const val = o.el.querySelector('.rk-val');
        if (instant) { o.v = v; val.textContent = fmt(v); } else tween(o, v, val);
        const mv = o.el.querySelector('.rk-move');
        if (HL[k] && p === 'final') {
          const d = R.selecao[k] - r;
          mv.innerHTML = `${d > 0 ? '▲' : '▼'} ${R.selecao[k]}º → ${r}º <small>(${fmt(CICLOS.selecao[k])} → ${fmt(v)})</small>`;
          mv.className = 'rk-move on ' + (d > 0 ? 'up' : 'down');
        } else mv.className = 'rk-move';
      });
      void other;
    };
    draw('selecao', true);
    segment(document.getElementById('rk-seg'), (b) => draw(b.dataset.panel));
    onEnter['Ordem instável'] = () => { document.querySelectorAll('#rk-seg button').forEach((x) => x.setAttribute('aria-pressed', String(x.dataset.panel === 'selecao'))); draw('selecao', true); };
    window.addEventListener('beforeprint', () => draw('final', true));
  });

  /* ---------- box calibration demo: same centre, size pulled toward ~20 px ---------- */
  safe('calibracao', () => {
    const PXC = 16, W = 760, H = 560, C = 20;
    const gtE = document.getElementById('cal-gt'), dtE = document.getElementById('cal-det');
    const gt = { cx: W / PXC / 2, cy: H / PXC / 2, w: C, h: C };
    const raw = { cx: gt.cx + 1, cy: gt.cy + 1, w: 32, h: 28 };
    const put = (el, b) => { el.style.left = `${(b.cx - b.w / 2) * PXC}px`; el.style.top = `${(b.cy - b.h / 2) * PXC}px`; el.style.width = `${b.w * PXC}px`; el.style.height = `${b.h * PXC}px`; };
    function show(a) {
      const b = { cx: raw.cx, cy: raw.cy, w: a * raw.w + (1 - a) * C, h: a * raw.h + (1 - a) * C };
      put(gtE, gt); put(dtE, b);
      const ix = Math.max(0, Math.min(gt.cx + gt.w / 2, b.cx + b.w / 2) - Math.max(gt.cx - gt.w / 2, b.cx - b.w / 2));
      const iy = Math.max(0, Math.min(gt.cy + gt.h / 2, b.cy + b.h / 2) - Math.max(gt.cy - gt.h / 2, b.cy - b.h / 2));
      const iou = (ix * iy) / (gt.w * gt.h + b.w * b.h - ix * iy);
      document.getElementById('cal-size').textContent = `${fmt(b.w, 0)} × ${fmt(b.h, 0)} px`;
      document.getElementById('cal-iou').textContent = fmt(iou, 2);
      const v = document.getElementById('cal-verdict');
      v.textContent = iou >= 0.5 ? 'par válido' : 'sem par'; v.className = 'verdict ' + (iou >= 0.5 ? 'ok' : 'no');
    }
    show(1);
    segment(document.getElementById('cal-seg'), (b) => show(parseFloat(b.dataset.a)));
    onEnter['Ajuste das caixas'] = () => { document.querySelectorAll('#cal-seg button').forEach((x) => x.setAttribute('aria-pressed', String(x.dataset.a === '1'))); show(1); };
  });

  /* ---------- 10: participant-level folds ---------- */
  const FOLDS = [
    { teste: ['13', '29', '52', '54'], val: ['24', '30', '47'] },
    { teste: ['14', '24', '38', '82'], val: ['21', '35', '60'] },
    { teste: ['15', '22', '30', '35'], val: ['38', '54', '60'] },
    { teste: ['19', '23', '36', '60'], val: ['12', '15', '35'] },
    { teste: ['11', '12', '21', '47'], val: ['15', '36', '60'] },
  ];
  const PARTS = ['11', '12', '13', '14', '15', '19', '21', '22', '23', '24', '29', '30', '35', '36', '38', '47', '52', '54', '60', '82'];
  safe('dobras', () => {
    const cv = document.getElementById('cv');
    FOLDS.forEach((f, i) => {
      const row = document.createElement('div');
      row.className = 'cv-row';
      row.innerHTML = `<span class="lab">Dobra ${i}</span>` + PARTS.map((p) => `<span class="cv-cell ${f.teste.includes(p) ? 'teste' : f.val.includes(p) ? 'val' : 'treino'}">${p}</span>`).join('');
      cv.appendChild(row);
    });
    const strip = document.getElementById('fold-strip');
    const picker = document.getElementById('fold-picker');
    picker.innerHTML = FOLDS.map((_, i) => `<button aria-pressed="${i === 0}" data-f="${i}">Dobra ${i}</button>`).join('');
    function show(n) {
      const f = FOLDS[n];
      const tr = PARTS.filter((p) => !f.teste.includes(p) && !f.val.includes(p));
      const grp = (cls, title, ps) => `<div class="fs-grp ${cls}"><span class="fs-t">${title}</span><div>${ps.map((p) => `<span class="cv-cell ${cls}">${p}</span>`).join('')}</div></div>`;
      strip.innerHTML = grp('teste', 'Teste · 4 · fechado durante as escolhas', f.teste) + grp('val', 'Validação · 3', f.val) + grp('treino', 'Treino · 13', tr);
      cv.querySelectorAll('.cv-row').forEach((r, i) => { r.classList.toggle('on', n === i); r.classList.toggle('past', i < n); r.classList.toggle('future', i > n); });
    }
    show(0);
    segment(picker, (b) => show(parseInt(b.dataset.f, 10)));
    onEnter['Divisão por participante'] = () => { picker.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x.dataset.f === '0'))); show(0); };
  });

  /* ---------- 12: 3x3 post-processing menu, counts of choices ---------- */
  safe('grade', () => {
    const ks = [1, 3, 7], as = [1, 0.5, 0];
    const aName = { 1: 'sem ajuste', 0.5: 'parcial', 0: 'completo' };
    const count = {};
    keys.forEach((k) => Object.values(S[k].pipeline.escolhas).forEach((c) => { const id = `${c.k}|${c.alpha}`; count[id] = (count[id] || 0) + 1; }));
    let html = '<span class="g-corner">janela \\ tamanho</span>' + as.map((a) => `<span class="g-h">${aName[a]}</span>`).join('');
    ks.forEach((k) => {
      html += `<span class="g-r">${k} ${k === 1 ? 'quadro' : 'quadros'}</span>`;
      as.forEach((a) => { const n = count[`${k}|${a}`] || 0; html += `<span class="g-c${k === 1 && a === 1 ? ' plain' : ''}" style="--w:${n / 12}">${n}<small>${k === 1 && a === 1 ? 'sem alteração' : ''}</small></span>`; });
    });
    document.getElementById('grid33').innerHTML = html + '<span class="g-note">vezes escolhida nas 45 seleções (9 sistemas × 5 dobras)</span>';
  });

  /* ---------- 8: IoU playground ---------- */
  safe('iou', () => {
    const board = document.getElementById('iou-board');
    const PX = 14;
    const gt = { x: 0, y: 0, s: 20 };
    const det = { x: 0, y: 0, s: 20 };
    const gtEl = document.getElementById('iou-gt'), detEl = document.getElementById('iou-det'), interEl = document.getElementById('iou-inter');
    gt.x = 900 / PX / 2 - gt.s / 2; gt.y = 600 / PX / 2 - gt.s / 2;
    det.s = 26; det.x = gt.x + 1; det.y = gt.y - 1; document.getElementById('iou-size').value = 26;
    const place = (el, b) => { el.style.left = `${b.x * PX}px`; el.style.top = `${b.y * PX}px`; el.style.width = `${b.s * PX}px`; el.style.height = `${b.s * PX}px`; };
    function upd() {
      place(gtEl, gt); place(detEl, det);
      const ix = Math.max(0, Math.min(gt.x + gt.s, det.x + det.s) - Math.max(gt.x, det.x));
      const iy = Math.max(0, Math.min(gt.y + gt.s, det.y + det.s) - Math.max(gt.y, det.y));
      const inter = ix * iy, iou = inter / (gt.s * gt.s + det.s * det.s - inter);
      if (inter > 0) { interEl.hidden = false; place(interEl, { x: Math.max(gt.x, det.x), y: Math.max(gt.y, det.y), s: 0 }); interEl.style.width = `${ix * PX}px`; interEl.style.height = `${iy * PX}px`; }
      else interEl.hidden = true;
      const dist = Math.hypot(gt.x + gt.s / 2 - det.x - det.s / 2, gt.y + gt.s / 2 - det.y - det.s / 2);
      document.getElementById('iou-value').textContent = fmt(iou, 2);
      const v = document.getElementById('iou-verdict');
      v.textContent = iou >= 0.5 ? 'Par válido: verdadeiro positivo' : 'Sem par: 1 falso positivo + 1 falso negativo';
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
      det.x = Math.round((drag.bx + (e.clientX - drag.x) / scale / PX) * 2) / 2;
      det.y = Math.round((drag.by + (e.clientY - drag.y) / scale / PX) * 2) / 2;
      upd();
    });
    detEl.addEventListener('pointerup', () => { drag = null; });
    detEl.addEventListener('keydown', (e) => {
      const m = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
      if (!m) return;
      e.preventDefault(); det.x += m[0]; det.y += m[1]; upd();
    });
    document.getElementById('iou-size').addEventListener('input', (e) => {
      const c = { x: det.x + det.s / 2, y: det.y + det.s / 2 };
      det.s = parseInt(e.target.value, 10); det.x = c.x - det.s / 2; det.y = c.y - det.s / 2; upd();
    });
    upd();
  });

  /* ---------- 13: main F1 ---------- */
  safe('f1', () => {
    const draw = (t) => bars(document.getElementById('chart-f1'), keys.map((k) => ({ key: k, label: S[k].nome, value: S[k][t].f1, ci: S[k][t].ic, color: COLOR[S[k].familia] })));
    draw('bruta');
    segment(bySlide('Resultado principal').querySelector('.seg'), (b) => draw(b.dataset.track));
  });

  /* ---------- 14: synchronized videos (same participant for every system) ---------- */
  const vl = document.getElementById('vc-left'), vr = document.getElementById('vc-right');
  let vcPart = '29', vcSys = 'limiar_classico';
  safe('videos', () => {
    const picker = document.getElementById('sys-picker');
    picker.innerHTML = keys.map((k) => `<button data-k="${k}" data-f="${S[k].familia}" aria-pressed="${k === vcSys}">${S[k].nome}</button>`).join('');
    segment(picker, (b) => { vcSys = b.dataset.k; loadVideos(true); });
    segment(document.getElementById('part-picker'), (b) => { vcPart = b.dataset.p; loadVideos(false); });
    [vl, vr].forEach((v) => v.addEventListener('click', () => { const p = vl.paused; [vl, vr].forEach((x) => (p ? x.play() : x.pause())); }));
    setInterval(() => { if (!vl.paused && Math.abs(vl.currentTime - vr.currentTime) > 0.08) vr.currentTime = vl.currentTime; }, 500);
    onEnter['Vídeos'] = () => loadVideos(false);
  });
  function loadVideos(keepTime) {
    const part = vcPart;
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
      if (slides[current].dataset.title === 'Vídeos') { vl.play().catch(() => {}); vr.play().catch(() => {}); }
    });
    document.getElementById('vc-tag').textContent = S[vcSys].nome;
    document.getElementById('vc-f1').textContent = `Participante ${part} · F1 do participante ${fmt(S[vcSys].pipeline.participantes[part])}`;
  }
  // static frames so the print/PDF view shows the comparison without playback
  vl.poster = `assets/video/p${vcPart}_anotacao.jpg`; vr.poster = `assets/video/p${vcPart}_${vcSys}.jpg`;
  document.getElementById('vc-tag').textContent = S[vcSys].nome;

  /* ---------- 15: raw vs pipeline dumbbell ---------- */
  safe('dumbbell', () => {
    const el = document.getElementById('dumb');
    const lo = 0.35, hi = 0.8, x = (v) => ((v - lo) / (hi - lo)) * 100;
    const order = [...keys].sort((a, b) => S[b].pipeline.f1 - S[a].pipeline.f1);
    let html = '<div class="d-axis">' + [0.4, 0.5, 0.6, 0.7, 0.8].map((t) => `<span style="left:${x(t)}%">${fmt(t, 1)}</span>`).join('') + '</div>';
    order.forEach((k) => {
      const b = S[k].bruta.f1, p = S[k].pipeline.f1, up = p >= b;
      html += `<div class="d-row"><span class="label">${S[k].nome}</span><span class="d-track"><span class="d-line ${up ? 'up' : 'down'}" style="left:${x(Math.min(b, p))}%; width:${Math.abs(x(p) - x(b))}%"></span><span class="d-dot" style="left:${x(b)}%; background:${COLOR[S[k].familia]}"></span><span class="d-arrow ${up ? 'up' : 'down'}" style="left:${x(p)}%; color:${COLOR[S[k].familia]}">${up ? '▶' : '◀'}</span></span><span class="value">${fmt(b)} → ${fmt(p)}</span></div>`;
    });
    el.innerHTML = html;
  });

  /* ---------- 16: cost ---------- */
  safe('custo', () => {
    const rows = D.custo.filter((r) => (S[r.sistema].familia === 'profundo' ? r.dispositivo === 'cuda' : true)).sort((a, b) => (a.dispositivo === b.dispositivo ? a.mediana - b.mediana : a.dispositivo === 'cuda' ? -1 : 1));
    const post = (r) => (r.k > 1 ? `${r.k} quadros (alinhados)` : '1 quadro') + (r.a < 1 ? `, a = ${fmt(r.a, 1)}` : '');
    const el = document.getElementById('cost-table');
    el.classList.add('cost');
    el.innerHTML = `<table><thead><tr><th>Sistema</th><th>Dispositivo</th><th>Janela e ajuste escolhidos (dobra 1)</th><th class="n">Mediana (ms)</th><th class="n">p95 (ms)</th></tr></thead><tbody>${rows.map((r) => `<tr class="${r.k > 1 ? 'nb' : ''}"><td>${S[r.sistema].nome}</td><td>${r.dispositivo === 'cuda' ? 'GPU' : 'CPU'}</td><td>${post(r)}</td><td class="n">${fmt(r.mediana, 1)}</td><td class="n">${fmt(r.p95, 1)}</td></tr>`).join('')}</tbody></table>`;
  });

  /* ---------- 17: sensitivity ---------- */
  safe('sensibilidade', () => {
    const draw = (c) => bars(document.getElementById('chart-sens'), keys.map((k) => ({ key: k, label: S[k].nome, value: S[k].pipeline[c], color: COLOR[S[k].familia] })));
    draw('f1');
    segment(bySlide('Geometria das caixas').querySelector('.seg'), (b) => draw(b.dataset.crit));
  });

  /* ---------- 18: small individuals ---------- */
  safe('pequenos', () => {
    bars(document.getElementById('chart-small'), keys.map((k) => ({ key: k, label: S[k].nome, value: S[k].pipeline.pequenos / S[k].pipeline.pequenos_total, color: COLOR[S[k].familia] })),
      { max: 0.25, format: (v) => (v < 0.01 ? `${(v * 100).toFixed(1).replace('.', ',')}%` : `${Math.round(v * 100)}%`) });
  });

  /* ---------- 23 (reserve): seeds ---------- */
  safe('sementes', () => {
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
    el.innerHTML = html + '<div class="legend" style="position:absolute; right:40px; top:-6px"><span><i style="background:var(--ink)"></i>semente 42</span><span><i style="background:var(--profundo)"></i>sementes 43 e 44</span></div>';
  });

  /* ---------- 24 (reserve): heatmap ---------- */
  safe('mapa', () => {
    const el = document.getElementById('heat');
    const order = [...keys].sort((a, b) => S[b].pipeline.f1 - S[a].pipeline.f1);
    el.style.gridTemplateColumns = `260px repeat(${PARTS.length}, 1fr)`;
    let html = '<span></span>' + PARTS.map((p) => `<span class="h">${p}</span>`).join('');
    const shade = (v) => `hsl(205 45% ${92 - Math.max(0, Math.min(1, v)) * 62}%)`;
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
  });

  /* ---------- small-object cycle: strategy tabs and didactic demos ---------- */
  safe('pequenos', () => {
    const root = document.getElementById('peq');
    const pick = (id, attr, v) => document.querySelectorAll(`#${id} button`).forEach((x) => x.setAttribute('aria-pressed', String(x.dataset[attr] === v)));
    const tab = (k) => root.querySelectorAll('.peq-pane').forEach((p) => p.classList.toggle('on', p.dataset.k === k));
    segment(document.getElementById('peq-seg'), (b) => tab(b.dataset.k));
    const svg = document.getElementById('peq-svg');
    const sens = (on) => {
      svg.classList.toggle('on', on);
      document.getElementById('peq-read').innerHTML = on ? 'pequenos encontrados <b>2 de 2</b> · ruído aceito <b>6</b>' : 'pequenos encontrados <b>0 de 2</b> · ruído aceito <b>0</b>';
    };
    segment(document.getElementById('peq-sens'), (b) => sens(b.dataset.v === '1'));
    // box scaling: annotation 6x6, prediction 10x10, same centre (illustrative)
    const PX = 28, W = 560, H = 300;
    const place = (el, side) => { el.style.width = el.style.height = `${side * PX}px`; el.style.left = `${W / 2 - side * PX / 2}px`; el.style.top = `${H / 2 - side * PX / 2}px`; };
    const scale = (f) => {
      const side = 10 * f, iou = 36 / (side * side);
      place(document.getElementById('peq-gt'), 6); place(document.getElementById('peq-det'), side);
      document.getElementById('peq-size').textContent = `${fmt(side, side % 1 ? 1 : 0)} × ${fmt(side, side % 1 ? 1 : 0)} px`;
      document.getElementById('peq-iou').textContent = fmt(iou, 3);
      const v = document.getElementById('peq-verdict');
      v.textContent = iou >= 0.5 ? 'par válido' : 'sem par'; v.className = 'verdict ' + (iou >= 0.5 ? 'ok' : 'no');
    };
    segment(document.getElementById('peq-scale'), (b) => scale(parseFloat(b.dataset.s)));
    const reset = () => { pick('peq-seg', 'k', 'cand'); tab('cand'); pick('peq-sens', 'v', '0'); sens(false); pick('peq-scale', 's', '1'); scale(1); };
    reset();
    onEnter['Pequenos ciclo'] = reset;
  });

  /* ---------- fair comparison: classic/hybrid terms and the SVM threshold demo ---------- */
  safe('limiar-svm', () => {
    const ch = document.getElementById('ch');
    const tab = (k) => ch.querySelectorAll('.ch-pane').forEach((p) => p.classList.toggle('on', p.dataset.k === k));
    segment(document.getElementById('ch-seg'), (b) => tab(b.dataset.k));
    const TERMS = {
      lin: '<b>Linear:</b> a SVM separa aceitos e rejeitados com uma fronteira reta.',
      rbf: '<b>RBF:</b> permite fronteiras curvas, não lineares.',
      a20: '<b>20 atributos:</b> geometria, intensidade, contraste e gradientes do recorte.',
      a308: '<b>308 atributos:</b> os 20 compactos + 288 do HOG, que descreve a orientação dos gradientes — bordas e forma.',
      c: '<b>C:</b> quanto a SVM é penalizada por errar no treino. Pequeno: fronteira mais simples; grande: mais ajustada ao treino.',
    };
    const say = document.getElementById('term-say');
    const base = say.innerHTML;
    ch.querySelectorAll('.term').forEach((t) => t.addEventListener('click', () => {
      const on = t.classList.contains('on');
      ch.querySelectorAll('.term').forEach((x) => x.classList.remove('on'));
      if (!on) { ch.querySelectorAll(`.term[data-t="${t.dataset.t}"]`).forEach((x) => x.classList.add('on')); say.innerHTML = TERMS[t.dataset.t]; } else say.innerHTML = base;
    }));
    // illustrative candidates: label, truth, score
    const C = [['A', 1, 1.8, 'espermatozoide'], ['B', 1, 1.2, 'espermatozoide'], ['C', 1, 0.7, 'espermatozoide'], ['D', 0, 0.3, 'detrito'], ['E', 1, -0.2, 'espermatozoide'], ['F', 0, -0.8, 'ruído']];
    const svg = document.getElementById('lim-line');
    const X0 = -1.2, X1 = 2.0, L = 60, R = 1540;
    const x = (v) => L + ((v - X0) / (X1 - X0)) * (R - L);
    const GRID = [-1, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75, 1, 1.5];
    let h = `<line x1="${L}" x2="${R}" y1="150" y2="150" stroke="#14181b" stroke-width="3"/>`;
    for (let v = -1; v <= 2.001; v += 0.5) h += `<line x1="${x(v)}" x2="${x(v)}" y1="150" y2="162" stroke="#14181b" stroke-width="2"/><text x="${x(v)}" y="190" text-anchor="middle" font-size="24" fill="#4a5257">${fmt(v, 1)}</text>`;
    GRID.forEach((v) => { h += `<circle cx="${x(v)}" cy="150" r="5" fill="#4a5257"/>`; });
    h += `<rect id="lim-acc" x="0" y="20" height="125" fill="rgba(47,158,68,0.10)"/>`;
    C.forEach(([n, t, v, what]) => { h += `<g class="lim-c" data-n="${n}" transform="translate(${x(v)},72)"><circle r="34" class="${t ? 'pos' : 'neg'}"/><text y="10" text-anchor="middle" font-size="30" font-weight="700">${n}</text><text class="st" y="-46" text-anchor="middle" font-size="22" font-weight="700"></text><text y="60" text-anchor="middle" font-size="19" fill="#4a5257">${what}</text></g>`; });
    h += `<g id="lim-th"><line y1="10" y2="170" stroke="#14181b" stroke-width="4" stroke-dasharray="10 6"/><text y="232" text-anchor="middle" font-size="24" font-weight="700">limiar</text></g>`;
    svg.innerHTML = h;
    const range = document.getElementById('lim-range');
    const show = (th) => {
      th = Math.round(th * 100) / 100;
      document.getElementById('lim-val').textContent = fmt(th, 2);
      document.getElementById('lim-th').setAttribute('transform', `translate(${x(th)},0)`);
      const acc = document.getElementById('lim-acc'); acc.setAttribute('x', x(th)); acc.setAttribute('width', R - x(th));
      let tp = 0, fp = 0, fn = 0;
      C.forEach(([n, t, v]) => {
        const a = v >= th, g = svg.querySelector(`.lim-c[data-n="${n}"]`);
        const kind = a ? (t ? 'tp' : 'fp') : (t ? 'fn' : 'tn');
        if (kind === 'tp') tp++; else if (kind === 'fp') fp++; else if (kind === 'fn') fn++;
        g.setAttribute('class', `lim-c ${kind}`);
        g.querySelector('.st').textContent = { tp: '✓ TP', fp: '✗ FP', fn: '○ FN', tn: '— rejeitado' }[kind];
      });
      const pr = tp + fp ? tp / (tp + fp) : null, rc = tp + fn ? tp / (tp + fn) : null, f1 = 2 * tp + fp + fn ? (2 * tp) / (2 * tp + fp + fn) : null;
      document.getElementById('lim-m').innerHTML = `<span>TP <b>${tp}</b></span><span>FP <b>${fp}</b></span><span>FN <b>${fn}</b></span><span>Precisão <b>${pr == null ? '—' : fmt(pr)}</b></span><span>Revocação <b>${rc == null ? '—' : fmt(rc)}</b></span><span class="f1">F1 <b>${f1 == null ? '—' : fmt(f1)}</b></span>`;
      document.querySelectorAll('#lim-pre button').forEach((b) => b.setAttribute('aria-pressed', String(parseFloat(b.dataset.v) === th)));
    };
    range.addEventListener('input', () => show(parseFloat(range.value)));
    segment(document.getElementById('lim-pre'), (b) => { range.value = b.dataset.v; show(parseFloat(b.dataset.v)); });
    const reset = () => { document.querySelectorAll('#ch-seg button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.k === 'cfg'))); tab('cfg'); range.value = 0; show(0); ch.querySelectorAll('.term').forEach((t) => t.classList.remove('on')); say.innerHTML = base; };
    reset();
    onEnter['Clássicos e híbridos'] = reset;
  });

  /* ---------- fair comparison: networks, augmentation and successive halving (real fold-0 records) ---------- */
  safe('halving', () => {
    const img = document.getElementById('aug-img');
    const AUG = {
      o: ['none', 'Quadro sem alteração.'],
      a0: ['scale(1.2) translate(-8%, 6%) scaleX(-1)', 'A0 (um sorteio fixo): espelhado, brilho +10%, escala +20%, deslocado ~10%.'],
      a1: ['scale(1.5) translate(12%, -14%) scale(-1, -1)', 'A1 (um sorteio fixo): espelhado, brilho +20%, escala +50%, deslocado ~20%.'],
    };
    const BR = { o: 1, a0: 1.1, a1: 1.2 };
    segment(document.getElementById('aug-seg'), (b) => { const a = b.dataset.a; img.style.transform = AUG[a][0]; img.style.filter = `brightness(${BR[a]})`; document.getElementById('aug-say').textContent = AUG[a][1]; });
    // resultados/comparacao_justa/round0/treino/<net>/fold0/selecao.json — rung F1 (best up to epoch 25), epochs trained
    const NETS = {
      yolo: { rung: [0.864, 0.873, 0.871, 0.869, 0.859, 0.858, 0.863, 0.857], ep: [25, 25, 30, 25, 25, 25, 25, 25], surv: ['c01', 'c02'], pick: ['c01', 3, '0,40', 0.873] },
      frcnn: { rung: [0.847, 0.859, 0.829, 0.849, 0.833, 0.862, 0.852, 0.873], ep: [25, 25, 25, 25, 25, 43, 25, 38], surv: ['c07', 'c05'], pick: ['c07', 18, '0,70', 0.873] },
      ssd: { rung: [0.425, 0.465, 0.557, 0.533, 0.427, 0.478, 0.524, 0.521], ep: [25, 25, 98, 55, 25, 25, 25, 25], surv: ['c02', 'c03'], pick: ['c02', 78, '0,25', 0.607] },
    };
    const ID = ['c00', 'c01', 'c02', 'c03', 'c04', 'c05', 'c06', 'c07'];
    const LAB = ['× 0,1 · A0', '× 0,3 · A0', '× 1 · A0', '× 3 · A0', '× 0,1 · A1', '× 0,3 · A1', '× 1 · A1', '× 3 · A1'];
    const sh = document.getElementById('sh');
    sh.innerHTML = `<div class="sh-axis"><span style="left:0">0</span><span style="left:25%">25</span><span style="left:100%">100 épocas</span></div>` + ID.map((c, i) => `<div class="sh-row" data-c="${c}"><span class="sh-id">${c}<small>${LAB[i]}</small></span><span class="sh-track"><i class="sh-rung"></i><span class="sh-bar"></span></span><span class="sh-f"></span></div>`).join('');
    const SAY = [
      'Oito configurações, prontas para treinar.',
      '<b>1.</b> As oito treinam <b>25 épocas</b> nos 13 participantes. Época = uma passagem pelo treino.',
      '<b>2.</b> Avaliação nos <b>3 participantes de validação</b>: melhor F1 até a época 25.',
      '<b>3.</b> Seguem só as <b>2 melhores</b>; as outras seis param.',
      '<b>4.</b> As duas <b>continuam o mesmo treino</b> até 100 épocas, ou param após 20 épocas sem melhora.',
      '',
    ];
    let net = 'frcnn', st = 0;
    const draw = () => {
      const N = NETS[net];
      sh.dataset.st = st;
      ID.forEach((c, i) => {
        const row = sh.querySelector(`[data-c="${c}"]`), sv = N.surv.includes(c);
        const ep = st === 0 ? 0 : st < 4 ? 25 : (sv ? N.ep[i] : 25);
        row.querySelector('.sh-bar').style.width = `${ep}%`;
        row.querySelector('.sh-bar').textContent = st >= 4 && sv ? `${N.ep[i]}` : '';
        row.querySelector('.sh-f').textContent = st >= 2 ? fmt(N.rung[i]) : '';
        row.classList.toggle('surv', st >= 3 && sv);
        row.classList.toggle('out', st >= 3 && !sv);
        row.classList.toggle('pick', st >= 5 && c === N.pick[0]);
      });
      const p = N.pick;
      document.getElementById('sh-say').innerHTML = st < 5 ? SAY[st] : `<b>5.</b> Escolhidos na validação: <b>${p[0]}</b> · pesos da <b>época ${p[1]}</b> · confiança <b>${p[2]}</b> → F1 de validação ${fmt(p[3])}. <em>1 rede + época + limiar.</em>`;
      document.querySelectorAll('#sh-fl span').forEach((x) => x.classList.toggle('on', +x.dataset.s === st));
      document.getElementById('sh-prev').disabled = st === 0;
      document.getElementById('sh-next').disabled = st === 5;
    };
    document.getElementById('sh-next').addEventListener('click', () => { st = Math.min(5, st + 1); draw(); });
    document.getElementById('sh-prev').addEventListener('click', () => { st = Math.max(0, st - 1); draw(); });
    document.getElementById('sh-reset').addEventListener('click', () => { st = 0; draw(); });
    segment(document.getElementById('sh-arch'), (b) => { net = b.dataset.n; draw(); });
    const reset = () => {
      net = 'frcnn'; st = 0;
      document.querySelectorAll('#sh-arch button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.n === net)));
      document.querySelectorAll('#aug-seg button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.a === 'o')));
      img.style.transform = 'none'; img.style.filter = 'none'; document.getElementById('aug-say').textContent = AUG.o[1];
      draw();
    };
    reset();
    onEnter['Redes candidatas'] = reset;
    window.addEventListener('beforeprint', () => { st = 5; draw(); });
  });

  /* ---------- classic parameters: tabs and three didactic demos ---------- */
  safe('parametros', () => {
    const par = document.getElementById('par');
    segment(document.getElementById('par-seg'), (b) => par.querySelectorAll('.par-pane').forEach((p) => p.classList.toggle('on', p.dataset.f === b.dataset.f)));
    const val = (id) => parseFloat(document.querySelector(`#${id} [aria-pressed="true"]`).dataset.v);
    const valS = (id) => document.querySelector(`#${id} [aria-pressed="true"]`).dataset.v;

    // thresholding: real frame, mask computed in the browser
    const cl = document.getElementById('dm-limiar'), cx = cl.getContext('2d', { willReadFrequently: true });
    const img = new Image();
    let gray = null, base = null;
    img.onload = () => {
      cx.drawImage(img, 0, img.height * 0.09, img.width, img.height * 0.8125, 0, 0, cl.width, cl.height);
      base = cx.getImageData(0, 0, cl.width, cl.height);
      gray = new Uint8ClampedArray(cl.width * cl.height);
      for (let i = 0; i < gray.length; i++) gray[i] = 0.299 * base.data[4 * i] + 0.587 * base.data[4 * i + 1] + 0.114 * base.data[4 * i + 2];
      drawL();
    };
    img.src = 'assets/video/p29_original.jpg';
    function drawL() {
      if (!gray) return;
      const t = val('dm-l-t'), light = valS('dm-l-p') === 'claro';
      const out = cx.createImageData(cl.width, cl.height);
      for (let i = 0; i < gray.length; i++) {
        const fg = light ? gray[i] > t : gray[i] < t;
        const g = fg ? 255 : gray[i] * 0.3;
        out.data[4 * i] = out.data[4 * i + 1] = out.data[4 * i + 2] = g; out.data[4 * i + 3] = 255;
      }
      cx.putImageData(out, 0, 0);
    }
    segment(document.getElementById('dm-l-t'), drawL);
    segment(document.getElementById('dm-l-p'), drawL);

    // blobs: drawn ellipses (rx, ry in px of a 640x480 board, area scaled /16 to "image px²")
    const BL = [[80, 90, 10, 9], [190, 70, 9, 9], [300, 110, 11, 10], [430, 80, 10, 8], [540, 130, 9, 9], [120, 230, 3, 3], [250, 260, 2, 2], [380, 220, 4, 3],
      [500, 260, 22, 5], [90, 380, 10, 10], [220, 380, 18, 4], [350, 360, 9, 8], [470, 400, 30, 26], [580, 380, 3, 2], [600, 220, 10, 9]];
    const svg = document.getElementById('dm-blobs');
    function drawB() {
      const amin = val('dm-b-a'), cmin = val('dm-b-c');
      let h = '<rect width="640" height="480" fill="#1c2226"/>';
      BL.forEach(([x, y, rx, ry]) => {
        const area = Math.PI * rx * ry / 1.0, per = Math.PI * (3 * (rx + ry) - Math.sqrt((3 * rx + ry) * (rx + 3 * ry)));
        const circ = (4 * Math.PI * area) / (per * per);
        const imgArea = area / 4; // board px to image px² (didactic scale)
        const ok = imgArea >= amin && imgArea <= 5000 / 4 && circ >= cmin;
        h += `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="${ok ? '#e8e6df' : '#59636a'}"/>`;
        if (ok) h += `<rect x="${x - rx - 6}" y="${y - ry - 6}" width="${2 * rx + 12}" height="${2 * ry + 12}" fill="none" stroke="#f08c00" stroke-width="3"/>`;
      });
      svg.innerHTML = h;
    }
    drawB();
    segment(document.getElementById('dm-b-a'), drawB);
    segment(document.getElementById('dm-b-c'), drawB);

    // watershed: distance transform on drawn discs, seeds by fraction of the component max, labels by BFS from seeds
    const cw = document.getElementById('dm-ws'), wx = cw.getContext('2d');
    const W = 160, H = 97, CELL = 4;
    const discs = [[58, 50, 26], [96, 52, 19], [132, 28, 11]];
    const mask = new Uint8Array(W * H);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (discs.some(([a, b, r]) => (x - a) ** 2 + (y - b) ** 2 <= r * r)) mask[y * W + x] = 1;
    const dist = new Float32Array(W * H), border = [];
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (!mask[y * W + x]) border.push([x, y]);
    for (let i = 0; i < W * H; i++) if (mask[i]) { const x = i % W, y = (i / W) | 0; let m = 1e9; for (const [bx, by] of border) { const d = (x - bx) ** 2 + (y - by) ** 2; if (d < m) m = d; } dist[i] = Math.sqrt(m); }
    const comp = new Int32Array(W * H).fill(-1), cmax = [];
    const N4 = [[1, 0], [-1, 0], [0, 1], [0, -1]];
    const flood = (lab, start, ok, arr) => { const q = [start]; arr[start] = lab; while (q.length) { const i = q.pop(), x = i % W, y = (i / W) | 0; for (const [dx, dy] of N4) { const nx = x + dx, ny = y + dy; if (nx < 0 || ny < 0 || nx >= W || ny >= H) continue; const j = ny * W + nx; if (arr[j] === -1 && ok(j)) { arr[j] = lab; q.push(j); } } } };
    for (let i = 0; i < W * H; i++) if (mask[i] && comp[i] === -1) { flood(cmax.length, i, (j) => mask[j], comp); cmax.push(0); }
    for (let i = 0; i < W * H; i++) if (mask[i]) cmax[comp[i]] = Math.max(cmax[comp[i]], dist[i]);
    const COLORS = ['#f08c00', '#3d7ea6', '#2f9e44', '#c2255c', '#7048e8'];
    function drawW() {
      const f = val('dm-w-f');
      const seed = new Int32Array(W * H).fill(-1);
      let n = 0;
      for (let i = 0; i < W * H; i++) if (mask[i] && seed[i] === -1 && dist[i] >= f * cmax[comp[i]]) flood(n++, i, (j) => mask[j] && dist[j] >= f * cmax[comp[j]], seed);
      const lab = Int32Array.from(seed), q = [];
      for (let i = 0; i < W * H; i++) if (lab[i] >= 0) q.push(i);
      for (let h = 0; h < q.length; h++) { const i = q[h], x = i % W, y = (i / W) | 0; for (const [dx, dy] of N4) { const nx = x + dx, ny = y + dy; if (nx < 0 || ny < 0 || nx >= W || ny >= H) continue; const j = ny * W + nx; if (mask[j] && lab[j] === -1) { lab[j] = lab[i]; q.push(j); } } }
      wx.fillStyle = '#1c2226'; wx.fillRect(0, 0, cw.width, cw.height);
      for (let i = 0; i < W * H; i++) {
        if (!mask[i]) continue;
        const x = i % W, y = (i / W) | 0;
        wx.fillStyle = seed[i] >= 0 ? '#ffffff' : lab[i] >= 0 ? COLORS[lab[i] % COLORS.length] : '#59636a';
        wx.globalAlpha = seed[i] >= 0 ? 1 : 0.75;
        wx.fillRect(x * CELL, y * CELL, CELL, CELL);
      }
      wx.globalAlpha = 1;
      wx.fillStyle = '#ecebe5'; wx.font = '600 26px system-ui, sans-serif';
      wx.fillText(`${n} ${n === 1 ? 'objeto' : 'objetos'} (3 cabeças desenhadas)`, 20, 372);
    }
    drawW();
    segment(document.getElementById('dm-w-f'), drawW);
  });

  /* any other looping clip pauses or resumes on click */
  document.querySelectorAll('video:not(#vc-left):not(#vc-right):not(#motiv-video)').forEach((v) => v.addEventListener('click', () => (v.paused ? v.play() : v.pause())));

  window.deckGo = (n) => go(n - 1);
  window.addEventListener('hashchange', () => {
    const n = parseInt(location.hash.slice(1), 10) - 1;
    if (Number.isFinite(n) && n !== current) go(n, false);
  });
  const start = parseInt((location.hash || '#1').slice(1), 10) - 1;
  slides[0].classList.add('active');
  go(Number.isFinite(start) ? start : 0, false);
})();
