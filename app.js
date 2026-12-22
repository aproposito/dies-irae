'use strict';
const $ = id => document.getElementById(id);
// [nombre, semitonos respecto a re = re3, juego de tiempos]
const VOCES = {
  media: ['Original', 0, 'vg'], grave: ['Más grave', -3, 'vg'], aguda: ['Más aguda', 3, 'vg'],
  cec: ['Abadía de Santa Cecilia', 12.4, 'cec'], org: ['Ensemble Organum', 1.4, 'org'],
};
const PROPIAS = { cec: 387.96, org: 390.79 }; // duración, para reconocer el archivo
const PIES = ['El arcángel sobre la tierra y el mar', 'El juez entre ángeles', 'Las trompetas', 'La Muerte', 'Los apóstoles, con libros', 'El juez', 'Los muertos salen de la tierra', 'El rey en su trono', 'Cristo en la cruz', 'La cruz entre los ladrones', 'San Miguel, con la espada', 'María y Juan', 'La Magdalena', 'María intercede', 'Los elegidos', 'Los condenados', 'Una mujer, con las manos juntas', 'El duelo', 'El cielo del Calvario'];
const POS = { a: -3, b: -2, c: -1, d: 0, e: 1, f: 2, g: 3, h: 4, i: 5, j: 6, k: 7 };
const SEMI = { a: -5, b: -3, c: -2, d: 0, e: 2, f: 3, g: 5, h: 7, i: 9, j: 10, k: 12 };
const PISTAS = [
  ['01-melodia-a', 'Melodía A', 'Estrofas 1 y 2, verso a verso con pausas para repetir'],
  ['02-melodia-b', 'Melodía B', 'Estrofas 3 y 4'],
  ['03-melodia-c', 'Melodía C', 'Estrofas 5 y 6'],
  ['04-final', 'Final', 'Lacrimosa y Pie Jesu'],
  ['05-estrofas-7-a-12', 'Estrofas 7 a 12', 'Letra nueva sobre melodías conocidas'],
  ['06-estrofas-13-a-17', 'Estrofas 13 a 17', 'Letra nueva sobre melodías conocidas'],
  ['07-letra-y-significado', 'Letra y significado', 'Hablada: latín, traducción y sentido de cada estrofa'],
  ['', 'De corrido', 'La pieza completa cantada'],
  ['09-canta-tu', 'Canta tú', 'La pieza completa, solo con notas de apoyo'],
];
const ETAPAS = [
  ['Melodía A', 'Estrofas 1 y 2', [1, 2]], ['Melodía B', 'Estrofas 3 y 4', [3, 4]], ['Melodía C', 'Estrofas 5 y 6', [5, 6]],
  ['Final', 'Lacrimosa y Pie Jesu', [18, 19]], ['Segunda vuelta', 'Estrofas 7 a 12', [7, 8, 9, 10, 11, 12]],
  ['Tercera vuelta', 'Estrofas 13 a 17', [13, 14, 15, 16, 17]], ['Pieza entera', 'De corrido y sin mirar', []],
];
const guardados = {}; // audio descargado: se lee como blob, porque mezclar tramos de la red y de la caché falla al saltar
const enlaces = {}; // grabaciones propias cargadas en este dispositivo
const E = Object.assign({ n: 1, tono: 'media', vel: '1', modo: 'una', notas: true, pron: false, glosa: false, sabidas: [], entera: false },
  (() => { try { return JSON.parse(localStorage.getItem('dies-irae')) || {}; } catch { return {}; } })());
const guardar = () => { try { localStorage.setItem('dies-irae', JSON.stringify(E)); } catch { /* sin almacenamiento */ } };

const audio = $('audio');
let rep = null;      // {tipo:'estrofa', n, v|null} o {tipo:'pista', i}
let espera = 0;      // temporizador del eco
let ecoV = 0;
const estrofa = n => DATOS[n - 1];
const tono = () => TONO_PISTA(E.tono);
const TONO_PISTA = t => PROPIAS[t] ? 'media' : t; // las pistas con pausas solo existen con la voz publicada
const tramos = n => TIEMPOS[VOCES[E.tono][2]][n - 1]; // [[inicio, fin, [[sílaba, t]…]]…]
const limites = n => { const t = tramos(n); return [t[0][0], t[t.length - 1][1]]; };
const urlVoz = () => enlaces[E.tono] || `voces/${tono()}.mp3`;
const palabras = v => v.s.reduce((a, s) => { if (s.p) a.push(s.t); else a[a.length - 1] += s.t; return a; }, []);
const nombre = e => e.f === 'L' ? 'Lacrimosa' : e.f === 'P' ? 'Pie Jesu' : 'melodía ' + e.f;
const esc = s => s.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

const imagen = n => `imagenes/${String(n).padStart(2, '0')}.jpg`;

/* Partitura */
const medir = (() => { const c = document.createElement('canvas').getContext('2d'); return t => { c.font = '13px "Iowan Old Style",Palatino,Georgia,serif'; return c.measureText(t).width; }; })();
function partitura(v, j) {
  const y = p => 50 - 5 * POS[p], yt = E.notas ? 94 : 84, ancho = E.notas ? 15 : 9;
  let x = 24, g = '', t = '', pts = [], idx = 0, fin = 0;
  v.s.forEach((s, k) => {
    const dn = s.n.some(n => n[1].includes('♭')) ? 17 : ancho, an = (s.n.length - 1) * dn, w = Math.max(an + 12, medir(s.t) + 4);
    if (s.p && k) x += 6;
    const x0 = x + (w - an) / 2;
    s.n.forEach(([p, nom, d], m) => {
      const nx = x0 + m * dn, ny = y(p);
      pts.push([nx, ny]);
      g += `<g data-i="${idx++}" data-x="${nx}" data-p="${p}" data-n="${nom}">`;
      if (POS[p] < -1) g += `<path class="l" d="M${nx - 7} 60H${nx + 7}"/>`;
      if (nom.includes('♭')) g += `<text x="${nx - 7.5}" y="${ny + 3}" text-anchor="middle" font-size="11">♭</text>`;
      g += `<rect class="q" x="${nx - 3.4}" y="${ny - 3}" width="6.8" height="6" rx=".8"/>`;
      if (d === 2) g += `<circle class="p" cx="${nx + 6.2}" cy="${ny - 1}" r="1.2"/>`;
      if (d === 1.5) g += `<path class="l" d="M${nx - 4} ${ny - 6}h8"/>`;
      if (E.notas) g += `<text class="sol" x="${nx}" y="79" text-anchor="middle">${nom}</text>`;
      g += '</g>';
    });
    const mt = medir(s.t) / 2;
    if (!s.p) t += `<text x="${(fin + x + w / 2 - mt) / 2}" y="${yt}" text-anchor="middle" font-size="10">-</text>`;
    fin = x + w / 2 + mt;
    t += `<text data-k="${k}" x="${x + w / 2}" y="${yt}" text-anchor="middle" font-size="13">${esc(s.t)}</text>`;
    x += w + 3;
  });
  const W = Math.max(x + 6, 300), lin = [20, 30, 40, 50].map(h => `<path class="l" d="M4 ${h}H${W - 2}"/>`).join('');
  const clave = '<path d="M13 14.5h-4.500v11h4.500" fill="none" stroke="var(--tinta)" stroke-width="3"/>';
  return `<svg viewBox="0 8 ${W} ${yt - 1}" data-v="${j}" role="img" aria-label="${esc(palabras(v).join(' '))}: ${v.s.flatMap(s => s.n.map(n => n[1])).join(' ')}">${lin}${clave}<path class="l" d="M${W - 2} 20V50"/><polyline class="c" points="${pts.map(p => p.join(',')).join(' ')}"/>${g}${t}</svg>`;
}

function pintarCantar() {
  const e = estrofa(E.n);
  $('titulo').textContent = `Estrofa ${e.n}, ${nombre(e)}`;
  $('sentido').textContent = e.sen;
  $('lamina').src = imagen(e.n); $('lamina').alt = PIES[e.n - 1]; $('pie-lamina').textContent = PIES[e.n - 1];
  $('selector').innerHTML = DATOS.map(d => `<button data-n="${d.n}" aria-pressed="${d.n === E.n}" class="${E.sabidas.includes(d.n) ? 'sabida' : ''}" aria-label="Estrofa ${d.n}, ${nombre(d)}${E.sabidas.includes(d.n) ? ', aprendida' : ''}">${d.n}<small>${'LP'.includes(d.f) ? 'fin' : d.f}</small></button>`).join('');
  const b = $('selector').children[E.n - 1], sel = $('selector');
  sel.scrollLeft = b.offsetLeft - sel.offsetLeft - sel.clientWidth / 2 + 22;
  $('versos').innerHTML = e.v.map((v, j) => `<article class="verso" data-v="${j}">${partitura(v, j)}
    ${E.pron ? `<p class="pron">${esc(v.pr)}</p>` : ''}
    <div class="pie"><p>${esc(v.es)}</p><button data-verso="${j}" aria-label="Oír el verso ${j + 1}">Oír</button></div>
    ${E.glosa ? `<ul class="glosa">${v.gl.map(([a, c]) => `<li><i>${esc(a)}</i><span>${esc(c)}</span></li>`).join('')}</ul>` : ''}</article>`).join('');
}

/* Reproducción */
function fuente(url) {
  url = guardados[url] || url;
  const abs = new URL(url, location.href).href;
  if (audio.src !== abs) { audio.src = abs; }
  audio.preservesPitch = audio.webkitPreservesPitch = true;
}
const listo = () => audio.readyState >= 1 ? Promise.resolve() : new Promise(r => audio.addEventListener('loadedmetadata', r, { once: true }));
async function arrancar(t) {
  audio.defaultPlaybackRate = audio.playbackRate = rep.tipo === 'pista' ? 1 : +E.vel;
  const p = audio.play();
  await listo();
  if (t != null) audio.currentTime = t;
  p.catch(err => { if (err.name !== 'AbortError') $('ahora').textContent = 'No se ha podido cargar el audio. Comprueba la conexión.'; });
}
function cantar(n, v = null) {
  clearTimeout(espera); espera = 0;
  rep = { tipo: 'estrofa', n, v }; ecoV = v ?? 0;
  fuente(urlVoz());
  arrancar(tramos(n)[ecoV][0]);
  medios(`Estrofa ${n}`, nombre(estrofa(n))); botones();
}
function pista(i) {
  clearTimeout(espera); espera = 0;
  rep = { tipo: 'pista', i };
  fuente(urlPista(i, E.tono)); arrancar(0);
  medios(PISTAS[i][1], 'Dies irae'); botones();
}
const urlPista = (i, t) => i === 7 ? enlaces[t] || `voces/${TONO_PISTA(t)}.mp3` : i === 6 ? `pistas/${PISTAS[i][0]}.mp3` : `pistas/${TONO_PISTA(t)}/${PISTAS[i][0]}.mp3`;
function medios(title, artist) {
  if (!('mediaSession' in navigator)) return;
  navigator.mediaSession.metadata = new MediaMetadata({ title, artist, album: 'Dies irae', artwork: [{ src: rep?.tipo === 'estrofa' ? imagen(rep.n) : 'icons/icon-512.png' }] });
}
function parar() { clearTimeout(espera); espera = 0; audio.pause(); botones(); }
function botones() {
  const on = !audio.paused || espera;
  $('play').textContent = on ? 'Parar' : rep?.tipo === 'pista' && location.hash === '#pistas' ? 'Seguir' : 'Cantar';
  $('ahora').textContent = !rep ? `Estrofa ${E.n}` : espera ? 'Ahora tú' : rep.tipo === 'pista' ? PISTAS[rep.i][1] : `Estrofa ${rep.n}${rep.v != null ? ', verso ' + (rep.v + 1) : ''}`;
  document.querySelectorAll('#lista-pistas li').forEach((l, i) => {
    const a = rep?.tipo === 'pista' && rep.i === i; l.classList.toggle('activo', a);
    l.querySelector('button').textContent = a && on ? 'Parar' : 'Oír';
  });
}
function finTramo() {
  const T = tramos(rep.n);
  if (E.modo === 'eco') {
    const ms = (T[ecoV][1] - T[ecoV][0]) / +E.vel * 1000 + 700;
    espera = setTimeout(() => {
      espera = 0;
      if (rep.v == null) ecoV = (ecoV + 1) % T.length;
      if (rep.v == null && ecoV === 0) return botones();
      arrancar(T[ecoV][0]); botones();
    }, ms);
    audio.pause();
    return botones();
  }
  if (E.modo === 'bucle') { audio.currentTime = T[rep.v ?? 0][0]; if (audio.paused) arrancar(null); return; }
  if (E.modo === 'seguir' && rep.v == null && rep.n < 19) {
    rep.n++; E.n = rep.n; guardar(); pintarCantar(); medios(`Estrofa ${rep.n}`, nombre(estrofa(rep.n))); return botones(); // el audio no se corta
  }
  audio.pause(); botones();
}
let ultimo = null;
function latido() {
  requestAnimationFrame(latido);
  if (!rep || !audio.duration) return;
  const [a, b] = rep.tipo === 'pista' ? [0, audio.duration] : limites(rep.n);
  $('avance').style.width = Math.max(0, Math.min(100, 100 * (audio.currentTime - a) / (b - a))) + '%';
  if (rep.tipo !== 'estrofa' || rep.n !== E.n) return marcar(null);
  const t = audio.currentTime, T = tramos(rep.n);
  if (audio.paused || audio.seeking) { if (!espera) marcar(null); return; }
  const j = T.findIndex(v => t < v[1] && t >= v[0]);
  if (j < 0) return marcar(null);
  const i = T[j][2].findLastIndex(q => t >= q[1] - .03);
  marcar(i < 0 ? null : [j, i, T[j][2][i][0]]);
}
function marcar(m) {
  const c = m && m.join();
  if (c === ultimo) return; ultimo = c;
  document.querySelectorAll('#versos .on,#versos .activo').forEach(x => x.classList.remove('on', 'activo'));
  if (!m) return;
  const a = document.querySelector(`#versos .verso[data-v="${m[0]}"]`);
  if (!a) return;
  a.classList.add('activo');
  a.querySelector(`g[data-i="${m[1]}"]`)?.classList.add('on');
  a.querySelector(`text[data-k="${m[2]}"]`)?.classList.add('on');
}
/* La grabación es continua: aquí se corta al final del verso o de la estrofa */
function vigilar() {
  if (!rep || rep.tipo !== 'estrofa' || audio.paused || espera || audio.seeking) return;
  const T = tramos(rep.n), v = E.modo === 'eco' ? ecoV : rep.v ?? T.length - 1;
  if (audio.currentTime >= T[v][1]) finTramo();
}
setInterval(vigilar, 40); audio.addEventListener('timeupdate', vigilar);
audio.addEventListener('ended', () => { if (rep?.tipo === 'estrofa' && !espera) finTramo(); else botones(); });
audio.addEventListener('play', botones); audio.addEventListener('pause', botones);

let ctx;
function nota(p, nom) {
  ctx ??= new (window.AudioContext || window.webkitAudioContext)(); ctx.resume();
  const f = 146.83 * 2 ** ((SEMI[p] - (nom.includes('♭') ? 1 : 0) + VOCES[E.tono][1] % 12) / 12), t = ctx.currentTime;
  const g = ctx.createGain(); g.connect(ctx.destination);
  g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.16, t + .04); g.gain.setTargetAtTime(0, t + .6, .15);
  [[1, 1], [2, .55], [3, .3], [4, .2]].forEach(([h, a]) => { const o = ctx.createOscillator(), k = ctx.createGain(); o.frequency.value = f * h; k.gain.value = a; o.connect(k).connect(g); o.start(t); o.stop(t + 1.5); });
}

/* Memoria */
let mn = 1;
const rango = () => $('m-rango').value.split('-').map(Number);
const inicial = p => [...p].map((c, i) => i === 0 || !/\p{L}/u.test(c) ? c : '·').join('');
function pintarMemoria(ver = false) {
  const e = estrofa(mn), niv = $('m-nivel').value;
  $('tarjeta').innerHTML = `<div class="tarj"><div class="num">Estrofa ${mn}, ${nombre(e)}</div>${niv === 'img' || ver ? `<img src="${imagen(mn)}" alt="${PIES[mn - 1]}" width="960" height="540">` : ''}${e.v.map((v, j) => {
    const la = palabras(v), of = niv === 'ini' ? la.map(inicial).join(' ') : niv === 'es' ? v.es : niv === 'img' ? `Verso ${j + 1}` : `Verso ${j + 1}`;
    return `<button class="v" data-j="${j}" aria-expanded="${ver}">${ver ? `${esc(la.join(' '))}<small>${esc(v.es)}</small>` : esc(of)}</button>`;
  }).join('')}<div class="botones"><button data-a="ver">${ver ? 'Ocultar' : 'Descubrir todo'}</button><button data-a="oir">Oír</button><button data-a="no">Aún no</button><button data-a="si" class="principal">Me la sé</button></div></div>`;
}
$('tarjeta').addEventListener('click', ev => {
  const b = ev.target.closest('button'); if (!b) return;
  if (b.dataset.j) { const v = estrofa(mn).v[b.dataset.j]; b.innerHTML = `${esc(palabras(v).join(' '))}<small>${esc(v.es)}</small>`; b.setAttribute('aria-expanded', 'true'); return; }
  const a = b.dataset.a;
  if (a === 'ver') return pintarMemoria(b.textContent !== 'Ocultar');
  if (a === 'oir') return cantar(mn);
  E.sabidas = E.sabidas.filter(n => n !== mn); if (a === 'si') E.sabidas.push(mn);
  guardar(); const [i, f] = rango(); mn = mn >= f ? i : mn + 1; pintarMemoria(); pintarCantar(); pintarPlan();
});
$('m-rango').onchange = () => { mn = rango()[0]; pintarMemoria(); };
$('m-nivel').onchange = () => pintarMemoria();

/* Grabaciones propias: se quedan en este dispositivo, no se suben */
const CACHE = 'dies-irae-audio-2', CACHE_PROPIAS = 'dies-irae-propias';
function pintarVoces() {
  for (const id of ['tono', 'p-tono']) { $(id).innerHTML = Object.entries(VOCES).filter(([k]) => !PROPIAS[k] || enlaces[k]).map(([k, v]) => `<option value="${k}">${v[0]}</option>`).join(''); $(id).value = E.tono; }
  $('propias').innerHTML = Object.keys(PROPIAS).filter(k => enlaces[k]).map(k => `<li>${VOCES[k][0]} <button data-k="${k}">Quitar</button></li>`).join('');
}
const duracion = url => new Promise((ok, mal) => { const a = new Audio(); a.preload = 'metadata'; a.onloadedmetadata = () => ok(a.duration); a.onerror = mal; a.src = url; });
$('archivo').onchange = async ev => {
  const dichos = [];
  for (const f of ev.target.files) {
    const url = URL.createObjectURL(f);
    try {
      const d = await duracion(url), k = Object.keys(PROPIAS).find(q => Math.abs(PROPIAS[q] - d) < .6);
      if (!k) { dichos.push(`«${f.name}» no es ninguna de las dos grabaciones preparadas.`); URL.revokeObjectURL(url); continue; }
      if ('caches' in window) await (await caches.open(CACHE_PROPIAS)).put('propias/' + k, new Response(f, { headers: { 'Content-Type': f.type || 'audio/mpeg' } }));
      enlaces[k] = url; parar(); rep = null; E.tono = k; dichos.push(`${VOCES[k][0]}: añadida y elegida como voz.`);
    } catch { dichos.push(`No se puede leer «${f.name}».`); }
  }
  ev.target.value = ''; guardar(); $('estado-propias').textContent = dichos.join(' '); pintarVoces(); estadoDescarga(); botones();
};
$('propias').addEventListener('click', async ev => {
  const k = ev.target.dataset.k; if (!k) return;
  parar(); rep = null; delete enlaces[k]; if (E.tono === k) E.tono = 'media'; guardar();
  await (await caches.open(CACHE_PROPIAS)).delete('propias/' + k); pintarVoces(); botones();
});
async function cargarPropias() {
  if ('caches' in window) { try { const c = await caches.open(CACHE_PROPIAS); for (const k in PROPIAS) { const q = await c.match('propias/' + k); if (q) enlaces[k] = URL.createObjectURL(await q.blob()); } } catch { /* sin almacenamiento */ } }
  if (!VOCES[E.tono] || (PROPIAS[E.tono] && !enlaces[E.tono])) E.tono = 'media';
  pintarVoces(); estadoDescarga();
}

/* Pistas y uso sin conexión */
function pintarPistas() {
  $('lista-pistas').innerHTML = PISTAS.map(([, t, d], i) => `<li><div><strong>${t}</strong><p>${d}</p></div><button data-i="${i}">Oír</button></li>`).join('');
  botones();
}
$('lista-pistas').addEventListener('click', ev => {
  const b = ev.target.closest('button'); if (!b) return; const i = +b.dataset.i;
  if (rep?.tipo === 'pista' && rep.i === i && !audio.paused) parar(); else pista(i);
});
const archivos = () => [...DATOS.map(e => imagen(e.n)), `voces/${tono()}.mp3`, ...PISTAS.map((_, i) => i === 7 ? null : urlPista(i, E.tono)).filter(Boolean)];
async function cargarGuardados() {
  if (!('caches' in window)) return;
  try { const c = await caches.open(CACHE); for (const q of await c.keys()) { const u = q.url.replace(new URL('./', location.href).href, ''); if (u.endsWith('.mp3') && !guardados[u]) guardados[u] = URL.createObjectURL(await (await c.match(q)).blob()); } } catch { /* sin almacenamiento */ }
}
async function estadoDescarga() {
  if (!('caches' in window)) { $('descargar').hidden = true; return; }
  const c = await caches.open(CACHE), l = archivos();
  const ok = (await Promise.all(l.map(u => c.match(u)))).filter(Boolean).length;
  $('estado-desc').textContent = ok === l.length ? `Guardada en este dispositivo (voz: ${VOCES[tono()][0].toLowerCase()}).` : `Ocupa unos 30 MB (voz: ${VOCES[tono()][0].toLowerCase()}).`;
}
$('descargar').onclick = async () => {
  const c = await caches.open(CACHE), l = archivos(); let k = 0; $('descargar').disabled = true;
  try { for (const u of l) { $('estado-desc').textContent = `Guardando ${++k} de ${l.length}`; if (!await c.match(u)) { const r = await fetch(u); if (!r.ok) throw 0; await c.put(u, r); } } await navigator.storage?.persist?.(); await cargarGuardados(); await estadoDescarga(); }
  catch { $('estado-desc').textContent = `La descarga se ha interrumpido en el archivo ${k} de ${l.length}. Vuelve a pulsar para continuar.`; }
  $('descargar').disabled = false;
};

/* Plan */
function pintarPlan() {
  const hecha = e => e[2].length ? e[2].every(n => E.sabidas.includes(n)) : E.entera, toca = ETAPAS.findIndex(e => !hecha(e));
  $('etapas').innerHTML = ETAPAS.map((e, i) => `<li class="${i === toca ? 'toca' : ''}"><input type="checkbox" id="et${i}" data-i="${i}" ${hecha(e) ? 'checked' : ''}><div><label for="et${i}"><strong>${e[0]}</strong></label><p>${e[1]}</p></div><button data-ir="${i}">Practicar</button></li>`).join('');
}
$('etapas').addEventListener('change', ev => {
  const e = ETAPAS[ev.target.dataset.i], on = ev.target.checked;
  if (!e[2].length) E.entera = on;
  E.sabidas = E.sabidas.filter(n => !e[2].includes(n)); if (on) E.sabidas.push(...e[2]);
  guardar(); pintarPlan(); pintarCantar();
});
$('etapas').addEventListener('click', ev => {
  const i = ev.target.dataset.ir; if (i == null) return;
  const e = ETAPAS[i][2]; E.n = e.find(n => !E.sabidas.includes(n)) || e[0] || 1; if (!e.length) { E.modo = 'seguir'; $('modo').value = 'seguir'; }
  guardar(); pintarCantar(); location.hash = '#cantar'; scrollTo(0, 0);
});

/* Controles */
function elegir(n) { const s = rep?.tipo === 'estrofa' && (!audio.paused || espera); parar(); E.n = n; rep = null; guardar(); pintarCantar(); botones(); if (s) cantar(n); }
$('selector').addEventListener('click', ev => { const b = ev.target.closest('button'); if (b) elegir(+b.dataset.n); });
$('ant').onclick = () => elegir(Math.max(1, E.n - 1));
$('sig').onclick = () => elegir(Math.min(19, E.n + 1));
$('play').onclick = () => {
  if (!audio.paused || espera) return parar();
  if (location.hash === '#pistas' && rep?.tipo === 'pista') return arrancar(null);
  if (location.hash === '#memoria') return cantar(mn);
  cantar(E.n);
};
$('versos').addEventListener('click', ev => {
  const b = ev.target.closest('[data-verso]'); if (b) return cantar(E.n, +b.dataset.verso);
  const s = ev.target.closest('svg'); if (!s) return;
  const x = (ev.clientX - s.getBoundingClientRect().left) * s.viewBox.baseVal.width / s.getBoundingClientRect().width;
  const g = [...s.querySelectorAll('g[data-i]')].reduce((a, c) => Math.abs(c.dataset.x - x) < Math.abs(a.dataset.x - x) ? c : a);
  parar(); nota(g.dataset.p, g.dataset.n); g.classList.add('on'); setTimeout(() => g.classList.remove('on'), 500);
});
for (const [id, k] of [['o-notas', 'notas'], ['o-pron', 'pron'], ['o-glosa', 'glosa']]) { $(id).checked = E[k]; $(id).onchange = ev => { E[k] = ev.target.checked; guardar(); ultimo = null; pintarCantar(); }; }
for (const id of ['tono', 'p-tono']) $(id).onchange = ev => { parar(); rep = null; E.tono = ev.target.value; $('tono').value = $('p-tono').value = E.tono; guardar(); estadoDescarga(); botones(); };
$('vel').value = E.vel; $('vel').onchange = ev => { E.vel = ev.target.value; if (rep?.tipo !== 'pista') audio.playbackRate = +E.vel; guardar(); };
$('modo').value = E.modo; $('modo').onchange = ev => { E.modo = ev.target.value; if (rep?.tipo === 'estrofa' && rep.v == null) ecoV = Math.max(0, tramos(rep.n).findIndex(v => audio.currentTime < v[1])); guardar(); };
if ('mediaSession' in navigator) {
  navigator.mediaSession.setActionHandler('play', () => { if (rep) audio.play(); });
  navigator.mediaSession.setActionHandler('pause', parar);
}
function ruta() {
  const h = ['cantar', 'memoria', 'pistas', 'plan'].includes(location.hash.slice(1)) ? location.hash.slice(1) : 'cantar';
  for (const v of ['cantar', 'memoria', 'pistas', 'plan']) $('v-' + v).hidden = v !== h;
  document.querySelectorAll('.pestanas a').forEach(a => a.hash === '#' + h ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  $('ajustes').hidden = h === 'pistas' || h === 'plan'; $('ant').hidden = $('sig').hidden = h !== 'cantar';
  $('reproductor').hidden = h === 'plan'; botones();
}
addEventListener('hashchange', () => { ruta(); scrollTo(0, 0); });
if (PROPIAS[E.tono]) { const t = E.tono; E.tono = 'media'; pintarVoces(); E.tono = t; } else pintarVoces();
pintarCantar(); pintarMemoria(); pintarPistas(); pintarPlan(); ruta(); cargarPropias(); cargarGuardados(); latido();
if ('serviceWorker' in navigator) navigator.serviceWorker.register('service-worker.js');
