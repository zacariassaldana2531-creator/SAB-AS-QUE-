// Genera el catálogo dividido a partir de content.js (que sigue siendo la fuente única que edita el panel):
//   data/index.js      → categorías, colecciones, series, preguntas y la ficha ligera de cada contenido
//                        (título, resumen, fuentes, nivel, imagen…) + palabras para la búsqueda.
//   data/c/<cat>.js    → el texto completo (cuerpo, «A fondo», secciones, cronología, historial) por categoría,
//                        que la app descarga solo al abrir un contenido de esa categoría.
//   data/files.json    → lista de archivos para que el service worker los guarde para leer sin conexión.
// Uso: node tools/build-data.js   (lo ejecuta también tools/build-pages.js y la acción de GitHub)
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const REPO = path.resolve(__dirname, '..');
const SRC = fs.readFileSync(path.join(REPO, 'content.js'), 'utf8');
global.window = {}; eval(SRC); const C = window.SQ_CONTENT;

// Igual que norm() de app.js
const norm = s => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
const HEAVY = ['body', 'deep', 'sections', 'conclusion', 'facts', 'timeline', 'timelineTitle', 'history'];
const textOf = i => [i.intro, ...(i.sections || []).flatMap(s => [s.h, ...(s.p || []), s.example]), ...(i.timeline || []).map(e => e.y + ' ' + e.t), ...(i.concepts || []).map(c => c.t + ' ' + (c.d || '')), ...(i.facts || []), i.conclusion, i.desc, i.body, i.deep].filter(Boolean).join(' ');

const hash = crypto.createHash('sha1').update(SRC).digest('hex').slice(0, 10);
const light = [], detail = {}, words = {};
for (const i of C.items) {
  const text = textOf(i);
  const wl = text.split(/\s+/).filter(Boolean);
  const x = {};
  for (const [k, v] of Object.entries(i)) if (!HEAVY.includes(k)) x[k] = v;
  if (x.verif) { const { method, ...v } = x.verif; x.verif = v; }
  x.read = i.read || Math.max(1, Math.ceil(wl.length / 180));
  words[i.id] = [...new Set(norm(text).split(/[^a-z0-9ñ]+/).filter(w => w.length > 1))].join(' ');
  if ((i.sources || []).length > 1) x.sources = i.sources.slice(0, 1); // la primera basta para tarjetas y quiz
  x._lazy = 1;
  light.push(x);
  const d = {};
  for (const k of HEAVY) if (i[k] !== undefined) d[k] = i[k];
  if (i.verif && i.verif.method) d.vmethod = i.verif.method;
  if ((i.sources || []).length > 1) d.sources = i.sources;
  (detail[i.cat] = detail[i.cat] || {})[i.id] = d;
}

const out = path.join(REPO, 'data'), outC = path.join(out, 'c');
fs.rmSync(out, { recursive: true, force: true }); fs.mkdirSync(outC, { recursive: true });
const { items, ...rest } = C;
// Resumen de fuentes para «Cómo verificamos» (contenidos publicados + atlas del cuerpo, como en la app)
const pub = v => !v || ['verificado', 'contrastado'].includes(v.status);
eval(fs.readFileSync(path.join(REPO, 'anatomy.js'), 'utf8')); const A = window.SQ_ANATOMY;
const all = [...C.items.filter(i => i.status === 'publicado' && pub(i.verif)), ...[...A.systems, ...A.organs].filter(x => pub(x.verif))];
const srcs = all.flatMap(i => i.sources || []);
const stats = { sources: srcs.length, kinds: srcs.reduce((m, s) => (m[s.kind || 'otra'] = (m[s.kind || 'otra'] || 0) + 1, m), {}), urls: [...new Set(srcs.map(s => s.u))].length };
const index = { ...rest, build: hash, stats, items: light };
fs.writeFileSync(path.join(out, 'index.js'), `/* Generado por tools/build-data.js desde content.js (${hash}). No editar a mano. */\nwindow.SQ_CONTENT = ${JSON.stringify(index)};\n`);
fs.writeFileSync(path.join(out, 'search.js'), `/* Generado por tools/build-data.js (${hash}). Palabras de cada contenido para la búsqueda de texto completo. */\nwindow.SQ_WORDS = ${JSON.stringify(words)};\n`);
const files = ['/data/index.js', `/data/search.js?v=${hash}`];
for (const [cat, map] of Object.entries(detail)) {
  fs.writeFileSync(path.join(outC, cat + '.js'), `/* Generado por tools/build-data.js (${hash}). */\n(window.SQ_DETAIL_Q = window.SQ_DETAIL_Q || []).push([${JSON.stringify(cat)}, ${JSON.stringify(hash)}, ${JSON.stringify(map)}]); window.SQ_DETAIL && window.SQ_DETAIL();\n`);
  files.push(`/data/c/${cat}.js?v=${hash}`);
}
fs.writeFileSync(path.join(out, 'files.json'), JSON.stringify({ build: hash, files }) + '\n');
const kb = f => Math.round(fs.statSync(f).size / 1024);
console.log(`Catálogo dividido (${hash}): índice ${kb(path.join(out, 'index.js'))} KB · ${Object.keys(detail).length} archivos de categoría · content.js ${kb(path.join(REPO, 'content.js'))} KB`);
