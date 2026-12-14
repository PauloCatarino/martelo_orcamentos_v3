/* Orçamento por passos. O ecrã só guarda escolhas: as linhas, os custos e o preço
   vêm sempre do custeio do Martelo (ver orcamento_passos_service.py). */
'use strict';
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = t => String(t ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
const eur = x => (x || 0).toLocaleString('de-DE', {minimumFractionDigits: 2, maximumFractionDigits: 2}) + ' €';
const un = u => ({M2: 'm²', ML: 'ml', UND: 'un'}[(u || '').toUpperCase()] || (u || '').toLowerCase());
const PASSOS = ['Medidas', 'Lados', 'Módulos', 'Interior', 'Portas', 'Folha'];
const PERGUNTAS = ['As medidas estão certas?', 'O que há de cada lado?', 'Como se divide?', 'O que leva por dentro?', 'Como são as portas?', 'Texto para a folha do cliente'];
/* materiais que aparecem no arranque; os outros abrem com «Ver todos» */
const VS_BASE = ['MATERIAL_PORTAS', 'MATERIAL_LATERAL_ACABAMENTO', 'MATERIAL_REMATES_VERTICAIS', 'MATERIAL_RODATETOS', 'MATERIAL_RODAPES', 'MATERIAL_LATERAIS', 'MATERIAL_TETOS', 'MATERIAL_FUNDOS', 'MATERIAL_PRATELEIRAS_AMOVIVEIS', 'MATERIAL_COSTAS', 'MATERIAL_LADOS_GAVETA', 'MATERIAL_TRASEIRA_GAVETA', 'MATERIAL_FRENTES_GAVETA', 'MATERIAL_FUNDO_GAVETA', 'FERRAGEM_PUXADOR', 'FERRAGEM_DOBRADICA', 'FERRAGEM_CORREDICA', 'FERRAGEM_VARAO', 'FERRAGEM_PE_NIVELADOR'];
/* trocar as portas não arrasta os interiores, mesmo que hoje tenham o mesmo material */
const aVista = k => /PORTAS|ACABAMENTO|REMATES|RODA/.test(k);

let D = null, S = null, sel = 0, R = {}, IMG = {}, DES = null, B = null;
const I = {}; /* itens já no orçamento, como estão na base */
const pend = {};
let nid = 0;

/* ---------- ligação ao Martelo ---------- */
const pede = (acao, dados = {}) => new Promise((ok, no) => { const id = ++nid; pend[id] = [ok, no]; B.pedir(id, acao, JSON.stringify(dados)); });
function resposta(id, texto) {
  const r = JSON.parse(texto), p = pend[id];
  delete pend[id];
  if (p) r.erro ? p[1](new Error(r.erro)) : p[0](r.ok);
}
const diz = t => B && B.dizer(t || '');
let avT;
function aviso(t) { const d = $('#avs'); d.textContent = t; d.hidden = false; clearTimeout(avT); avT = setTimeout(() => d.hidden = true, 4500); }

async function iniciar() {
  try {
    D = await pede('inicio');
    S = D.rascunho || {a: [], vs: {}, f: 0, i: 0, v: 'p', hi: null, pag: {f: 0, p: 0}};
    S.hi = null; S.f = 0;
    juntaItens(); tela(); calcula(); carregaTudo();
    pede('desenhos').then(x => { DES = x; if (S.f < 2) tela(); }, e => { DES = []; diz('Não foi possível ler a pasta do orçamento: ' + e.message); tela(); });
  } catch (e) { $('#m').innerHTML = `<div class="q"><p>Não foi possível abrir: ${esc(e.message)}</p></div>`; }
}

/* ---------- itens que já estão no orçamento ---------- */
const vazio = () => ({vs: {}, aj: {}, px: [], tirar: [], m: [], s: []});
function juntaItens() {
  const ids = new Set(D.itens.filter(i => i.abre).map(i => i.id));
  S.a.forEach(a => { if (a.criado) { if (!a.man && ids.has(a.criado.id)) a.item = a.criado.id; else if (D.itens.some(i => i.id === a.criado.id)) a.fora = true; delete a.criado; } });
  S.a = S.a.filter(a => !a.fora && (!a.item || ids.has(a.item)));
  const tem = new Set(S.a.map(a => a.item));
  const novos = S.a.filter(a => !a.item), feitos = D.itens.filter(i => ids.has(i.id)).map(i => tem.has(i.id) ? S.a.find(a => a.item === i.id) : {u: 'i' + i.id, item: i.id, n: i.nome, qt: i.qt, preco: i.preco, ...vazio(), st: 3, ok: 6, fim: true, des: {...S.pag}});
  S.a = [...feitos, ...novos]; S.i = Math.min(S.i, Math.max(0, S.a.length - 1));
}
async function carrega(a, limpa) {
  const r = await pede('item', {id: a.item}), it = r.item, mudado = a.marca && mudou(a);
  I[a.item] = r;
  if (limpa || a.marca !== r.marca) {
    if (mudado && !limpa) aviso(`${a.n} foi alterado no Custeio do Item. Aparece como lá está.`);
    const do1 = re => r.linhas.filter(l => l.u === 'rem' && re.test(l.cod)).reduce((s, l) => s + (l.qt || 0), 0), v = do1(/^LATERAL_ACAB/);
    Object.assign(a, vazio(), {n: it.codigo || it.nome, qt: it.qt, H: it.H, L: it.L, P: it.P, preco: it.preco, txt: it.descricao, t0: it.descricao, marca: r.marca, led: r.blocos.some(b => b.u === 'led'), rem: r.blocos.some(b => b.u === 'rem'), s: [v > 1 ? 'v' : 'p', v > 0 ? 'v' : 'p'], fim: true, ok: 6});
    a.m = r.blocos.filter(b => /^d/.test(b.u)).map(b => ({u: b.u, id: null, q: b.iguais, lf: b.larg, cf: /^H$/i.test(b.comp) || b.ds.length > 1 ? null : b.comp, ef: /^P$/i.test(b.esp) ? null : b.esp, fx: null, hm: null, pm: null, np: Math.round(r.linhas.filter(l => l.u === b.u && /^PORTA_/.test(l.cod) && l.tipo !== 'PECA_COMPOSTA').reduce((s, l) => s + (l.qt || 0), 0))}));
    a.h0 = assina(a);
  }
  R[a.u] = {linhas: r.linhas, preco: it.preco, avisos: [], h: a.h0};
}
async function carregaTudo() {
  for (const a of S.a.filter(a => a.item)) {
    try { await carrega(a); } catch (e) { diz(`${a.n}: ${e.message}`); }
    if (S.a[S.i] === a || S.f === 2) telaLivre();
  }
  telaLivre(); calcula();
}
const mudou = a => !!a.item && !!a.marca && (assina(a) !== a.h0 || a.txt !== a.t0);
const aMao = a => linhasDe(a).filter(l => a.item && (l.mao || []).length);

let gT;
window.guardaJa = () => { clearTimeout(gT); if (S) { if (document.activeElement) document.activeElement.blur(); clearTimeout(gT); pede('guardar', S); } };
function guarda() { clearTimeout(gT); gT = setTimeout(() => pede('guardar', S).catch(e => diz('O rascunho não ficou guardado: ' + e.message)), 700); }

/* ---------- artigo -> pedido ao custeio ---------- */
const uid = () => Math.random().toString(36).slice(2, 8);
const linhasDe = a => (R[a.u] && R[a.u].linhas) || [];
const portasDe = m => m.np ?? (D.modulos.find(x => x.id === m.id) || {portas: 2}).portas;
const visiveis = a => a.s.filter(s => s === 'v').length;

/* medida escrita como no custeio: «L/3», «(H-700)/2», «610+610» */
function val(a, f) {
  const t = String(f ?? '').toUpperCase().replace(/,/g, '.');
  if (!/^[-+*/().\d\sHLP]+$/.test(t)) return 0;
  try { return Function('H', 'L', 'P', `return (${t})`)(a.H, a.L, a.P) || 0; } catch { return 0; }
}
const alt = (a, m) => m.cf ? val(a, m.cf) || a.H : m.hm || a.H, pro = (a, m) => m.ef ? val(a, m.ef) || a.P : m.pm || a.P;
function larguras(a) {
  const fixa = m => m.fx || (m.lf ? val(a, m.lf) : 0), q = m => m.q || 1;
  const F = a.m.reduce((s, m) => s + fixa(m) * q(m), 0), peso = m => portasDe(m) || 1, np = a.m.reduce((s, m) => s + (fixa(m) ? 0 : peso(m) * q(m)), 0);
  return a.m.map(m => {
    if (fixa(m)) return {w: fixa(m), q: q(m), f: m.fx ? String(Math.round(m.fx)) : m.lf};
    const n = peso(m), b = F ? `(L-${Math.round(F)})` : 'L';
    return {w: (a.L - F) * n / np, q: q(m), f: b + (n === np ? '' : np % n === 0 ? '/' + np / n : `/${np}*${n}`)};
  });
}
/* largura desenhada: num item feito à mão os módulos podem não somar o L */
const LD = a => { if (!a.item) return a.L; const t = larguras(a).reduce((s, w) => s + w.w * w.q, 0); return !t || Math.abs(t - a.L) < a.L * .02 ? a.L : t; };

function pedido(a) {
  const base = {codigo: a.n, nome: a.n, qt: a.qt, H: a.H, L: a.L, P: a.P};
  if (a.man) return {...base, codigo: '', H: null, L: null, P: null, tipo: 'OUTRO', nome: a.n || 'Artigo', descricao: a.n, preco_manual: a.pm || 0};
  const W = larguras(a);
  const mods = a.m.map((m, i) => ({u: m.u, modulo_id: m.id, comp: m.cf || m.hm || 'H', larg: W[i].f, esp: m.ef || m.pm || 'P', iguais: W[i].q, nome: `Módulo ${i + 1}`}));
  const ha = u => a.item && I[a.item] && I[a.item].blocos.some(b => b.u === u);
  if (D.remates && (!a.item || a.rem && !ha('rem'))) mods.push({u: 'rem', modulo_id: D.remates, comp: 'H', larg: 'L', esp: 'P', nome: 'Remates', qts: {LATERAL_ACABAMENTO: visiveis(a)}});
  if (a.led && !ha('led')) mods.push({u: 'led', modulo_id: D.led, comp: 'H', larg: 'L', esp: 'P', nome: 'Iluminação LED'});
  return {...base, vs: a.vs, aj: a.aj, pecas: a.px, mods, ...(a.item ? {item_id: a.item, marca: a.marca, tirar: a.tirar} : {})};
}

/* ---------- preço: um pedido de cada vez, o artigo aberto primeiro ---------- */
let aCalcular = null;
const assina = a => JSON.stringify([pedido(a), a.item ? 0 : S.vs]);
const atual = a => R[a.u] && R[a.u].h === assina(a);
async function calcula() {
  if (aCalcular || !Object.keys(D.vs).length) return;
  const fila = [S.a[S.i], ...S.a].filter(a => a && !a.man && a.L && (!a.item || I[a.item]) && !atual(a));
  if (!fila.length) { diz(''); return; }
  const a = aCalcular = fila[0], h = assina(a);
  diz(`A calcular ${a.n} no custeio do Martelo…`);
  try {
    const r = await pede('simular', {artigo: pedido(a), vs: S.vs}), antes = a.antes;
    R[a.u] = {...r, h}; delete a.antes;
    if (antes != null && h === assina(a)) { const d = r.preco - antes; if (Math.abs(d) >= .005) aviso(`${a.n}: ${d > 0 ? '+' : '−'}${eur(Math.abs(d))}`); }
  } catch (e) { R[a.u] = {...(R[a.u] || {linhas: [], preco: 0}), h, erro: e.message, avisos: []}; }
  aCalcular = null;
  telaLivre();
  calcula();
}
/* redesenha sem tirar o cursor a quem está a escrever */
function telaLivre() {
  const foco = document.activeElement;
  if (!$('#dl').open && !(foco && /INPUT|TEXTAREA|SELECT/.test(foco.tagName) && foco.closest('main'))) tela(); else actualizaPreco();
}
function mexe(a) {
  if (a) { if (!a.item) { a.ok = Math.min(a.ok || 0, a.st); a.fim = false; } if (a.antes == null && R[a.u]) a.antes = R[a.u].preco; }
  tela(); guarda(); calcula();
}
const precoDe = a => a.man ? (a.pm || 0) : (R[a.u] || {preco: a.preco || 0}).preco;
const total = () => S.a.reduce((s, a) => s + precoDe(a) * a.qt, 0) + D.itens.filter(i => !i.abre).reduce((s, i) => s + i.preco * i.qt, 0);
/* materiais em vigor: um item já criado tem os seus, os outros seguem o orçamento */
const vsDe = a => a && a.item ? (I[a.item] || {vs: {}}).vs : D.vs;
const escolha = (a, k) => a && a.vs[k] || !(a && a.item) && S.vs[k] || (vsDe(a)[k] || {ops: []}).ops[0] || {};
const nomeVS = (a, k) => escolha(a, k).nome || '';

/* ---------- artigos ---------- */
function sugere(L) {
  const acha = np => D.modulos.filter(m => m.roupeiro && m.corpos === 1 && m.portas === np && !/CORRER/.test(m.grupo)).sort((x, y) => (y.varoes > 0) - (x.varoes > 0) || x.gavetas - y.gavetas || x.codigo.length - y.codigo.length)[0];
  const d2 = acha(2), d1 = acha(1), novo = m => ({u: uid(), id: m.id, fx: null, hm: null, pm: null}), r = [];
  if (!d2 && !d1) return r;
  const portas = Math.max(1, Math.round(L / 500));
  for (let p = portas; p > 0; p -= 2) r.push(novo(p >= 2 && d2 ? d2 : d1 || d2));
  return r;
}
function novoArtigo(L) {
  const ant = [...S.a].reverse().find(a => !a.man && a.H), n = Math.max(0, ...[...S.a.map(a=>a.n),...(D?.artigos3d||[]).flatMap(i=>[i.codigo,i.nome])].map(nome => +(/^R(?:P_)?(\d+)$/i.exec(nome) || [0, 0])[1])) + 1;
  return {u: uid(), n: 'RP_' + String(n).padStart(2,'0'), H: ant ? ant.H : 2500, L, P: ant ? ant.P : 600, qt: 1, s: ['p', 'p'], m: sugere(L || 1000), px: [], aj: {}, vs: {}, st: 0, ok: 0, txt: null, des: {...(ant ? ant.des : S.pag)}};
}
const LIM = {H: [500, 3200], L: [250, 9000], P: [150, 1200]};
function medida(a, k, v) {
  v = Math.round(v);
  if (!(v >= LIM[k][0] && v <= LIM[k][1])) { aviso(`Tem de ficar entre ${LIM[k][0]} e ${LIM[k][1]}.`); return false; }
  const g = a[k]; a[k] = v;
  if (k === 'L' && !a.item && (!a.ok || !g)) a.m = sugere(v);
  if (larguras(a).some(w => !(w.w >= 150))) { a[k] = g; aviso('Os módulos não cabem nessa largura.'); return false; }
  a.m.forEach(m => { if (m.hm >= a.H) m.hm = null; if (m.pm >= a.P) m.pm = null; });
  return true;
}
function medMod(a, i, k, v) {
  v = Math.round(v); sel = i;
  if (k === 'w') {
    const g = JSON.stringify(a.m);
    if (a.item) { if (v >= 50) { a.m[i].fx = v; delete a.m[i].lf; } return mexe(a); }
    a.m[i].fx = v;
    if (!a.m.some(m => !m.fx)) { const j = i + 1 < a.m.length ? i + 1 : i - 1; if (j < 0) { a.m = JSON.parse(g); aviso('Com um só módulo, a largura é a do roupeiro.'); return tela(); } a.m[j].fx = null; }
    if (larguras(a).some(w => !(w.w >= 150))) { a.m = JSON.parse(g); aviso('Os módulos não cabem nessa largura.'); }
  } else if (k === 'q') { if (v > 0 && v < 100) a.m[i].q = v; if (larguras(a).some(w => !(w.w >= 150)) && !a.item) { a.m[i].q = 1; aviso('Não cabem tantos módulos iguais.'); }
  } else {
    const mx = k === 'hm' ? a.H : a.P, mn = k === 'hm' ? 400 : 150;
    if (v >= mn && v <= mx) { a.m[i][k] = v === mx ? null : v; delete a.m[i][k === 'hm' ? 'cf' : 'ef']; } else aviso(`Tem de ficar entre ${mn} e ${mx}.`);
  }
  mexe(a);
}
function trocaModulo(a, i, id) {
  const m = a.m[i];
  tira(a, m.u); m.id = id; m.u = uid(); delete m.np;
  a.px.forEach(p => { if (p.mod === a.mudou) p.mod = m.u; });
  mexe(a);
}
/* tirar um módulo que já está no item é um pedido escrito, nunca um esquecimento */
function tira(a, u) { limpaAj(a, u); if (a.item && I[a.item].blocos.some(b => b.u === u)) a.tirar.push(u); }
function limpaAj(a, u) { for (const k in a.aj) if (k.startsWith(u + ':')) delete a.aj[k]; a.mudou = u; }
function ajusta(a, l, campos) {
  const p = a.px.find(p => p.u === l.u);
  if (p && !l.pai) {
    if (campos.fora) { limpaAj(a, p.u); a.px = a.px.filter(x => x !== p); return mexe(a); }
    for (const c of ['qt', 'comp', 'larg']) if (c in campos) p[c] = campos[c];
    if (!campos.ref && !campos.op) return mexe(a);
  }
  a.aj[l.k] = {...a.aj[l.k], ...campos};
  if ('qt' in campos) l.qu = campos.qt;
  mexe(a);
}

const divisoes = (a, m) => linhasDe(a).filter(l => l.u === m.u && l.tipo === 'DIVISAO_INDEPENDENTE'), empilhado = (a, m) => divisoes(a, m).length > 1;

/* ---------- etiquetas do 3D ---------- */
function etiquetas() {
  const c = $('#tg');
  if (!c || c.contains(document.activeElement)) return;
  const a = S.a[S.i]; let h = '';
  if (a.st < 2 && S.v === 'p') [[`L ${a.L}`, proj(LD(a) / 2, 0, a.P)], [`H ${a.H}`, proj(0, a.H / 2, a.P)], [`P ${a.P}`, proj(LD(a), 0, a.P / 2)]].forEach(([t, p]) => h += `<span class="tg" style="left:${p[0]}px;top:${Math.min(p[1] + 4, cv.clientHeight - 24)}px">${t}</span>`);
  else {
    let x = 0;
    larguras(a).forEach((w, i) => {
      const m = a.m[i], p = proj(x + w.w * w.q / 2, 0, a.P + 20);
      h += `<span class="tg ed ${i === sel && S.v === 'p' && a.st < 4 ? 'on' : ''}" style="left:${p[0]}px;top:${Math.min(p[1] + 6, cv.clientHeight - 76)}px">${[['L', w.w, 'w'], ['H', alt(a, m), 'hm'], ['P', pro(a, m), 'pm']].map(([t, v, k]) => `<label title="${t} do módulo ${i + 1}, em mm">${t}<input type="number" ${k === 'hm' && empilhado(a, m) ? 'disabled' : ''} data-e="${k}" data-i="${i}" value="${Math.round(v)}"></label>`).join('')}${w.q > 1 ? `<b>${w.q} iguais</b>` : ''}</span>`;
      x += w.w * w.q;
    });
  }
  c.innerHTML = h;
  c.onchange = e => { const t = e.target; t.blur(); medMod(a, +t.dataset.i, t.dataset.e, +t.value); };
  c.onkeydown = e => { if (e.key === 'Enter') e.target.blur(); };
}

/* ---------- desenho do cliente ---------- */
function htmlDesenho() {
  if (DES === null) return '<h2>Desenho do cliente</h2><p class="mu">A ler a pasta do orçamento…</p>';
  if (!DES.length) return '<h2>Desenho do cliente</h2><div class="q b"><p>A pasta deste orçamento não tem nenhum desenho em PDF ou imagem.</p></div>';
  return `<div class="r" style="justify-content:space-between;flex-wrap:nowrap"><select id="df" title="Ficheiro do desenho, na pasta do orçamento" style="min-width:0;flex:1">${DES.map((f, i) => `<option value="${i}">${esc(f.nome)}</option>`).join('')}</select><span class="qt"><button id="d-" title="Página anterior">‹</button><span id="dn" class="mu" style="white-space:nowrap"></span><button id="d+" title="Página seguinte">›</button></span><button id="dr" title="Rodar a página">Rodar</button><button id="dt" title="Ver a página inteira">Inteira</button></div><div class="dz" id="dz"></div><p class="mu" style="margin-top:6px">Roda do rato para aproximar, arraste para mover. Cada artigo guarda o seu sítio no desenho.</p>`;
}
const pagDes = (f, p) => ({caminho: f.caminho, pagina: p, rodar: (S.rodar || {})[f.caminho + '|' + p] || 0});
function ligaDesenho(v) {
  if (!DES || !DES.length) return;
  if (!DES[v.f]) { v.f = 0; v.p = 0; }
  const z = $('#dz'), f = DES[v.f], im = new Image();
  const poe = () => { const k = z.clientWidth / im.naturalWidth * (v.z || 1); im.style.transform = `translate(${(v.x || 0) * z.clientWidth}px,${(v.y || 0) * z.clientWidth}px) scale(${k})`; };
  const vai = n => { const t = []; DES.forEach((f, i) => { for (let p = 0; p < f.paginas; p++) t.push([i, p]); }); const i = t.findIndex(q => q[0] === v.f && q[1] === v.p) + n; if (t[i]) { [v.f, v.p] = t[i]; v.z = 1; v.x = v.y = 0; guarda(); ligaDesenho(v); } };
  $('#df').value = v.f; $('#dn').textContent = `${v.p + 1} de ${f.paginas}`;
  $('#df').onchange = e => { v.f = +e.target.value; v.p = 0; v.z = 1; v.x = v.y = 0; guarda(); ligaDesenho(v); };
  $('#d-').onclick = () => vai(-1); $('#d\\+').onclick = () => vai(1);
  $('#dr').onclick = () => { const k = f.caminho + '|' + v.p; S.rodar = {...S.rodar, [k]: ((S.rodar || {})[k] + 1 || 1) % 4}; v.z = 1; v.x = v.y = 0; guarda(); ligaDesenho(v); };
  $('#dt').onclick = () => { v.z = 1; v.x = v.y = 0; poe(); guarda(); };
  z.innerHTML = '<p class="mu" style="padding:12px">A abrir a página…</p>';
  imagem('pagina', pagDes(f, v.p)).then(src => {
    if (!z.isConnected) return;
    if (!src) { z.innerHTML = '<p class="mu" style="padding:12px">Esta página não se consegue mostrar.</p>'; return; }
    im.onload = poe; im.src = src; im.alt = 'Desenho do cliente'; im.draggable = false; z.replaceChildren(im);
  });
  let o = null;
  z.onpointerdown = e => { z.setPointerCapture(e.pointerId); o = [e.clientX, e.clientY, v.x || 0, v.y || 0]; };
  z.onpointermove = e => { if (!o) return; v.x = o[2] + (e.clientX - o[0]) / z.clientWidth; v.y = o[3] + (e.clientY - o[1]) / z.clientWidth; poe(); };
  z.onpointerup = z.onpointercancel = () => { if (o) guarda(); o = null; };
  z.onwheel = e => {
    e.preventDefault();
    const r = z.getBoundingClientRect(), k = Math.max(1, Math.min(8, (v.z || 1) * (e.deltaY < 0 ? 1.15 : .87))) / (v.z || 1), mx = (e.clientX - r.left) / z.clientWidth, my = (e.clientY - r.top) / z.clientWidth;
    v.x = mx - (mx - (v.x || 0)) * k; v.y = my - (my - (v.y || 0)) * k; v.z = (v.z || 1) * k;
    if (v.z <= 1.001) v.x = v.y = 0;
    poe(); guarda();
  };
}
const imagem = (acao, d) => { const k = acao + JSON.stringify(d); return IMG[k] = IMG[k] || pede(acao, d).catch(() => null); };

/* ---------- ecrãs ---------- */
function tela() {
  if (!S) return;
  const y = scrollY, t = $('.tl') ? $('.tl').scrollTop : 0, g = $('.pr') ? $('.pr').scrollTop : 0;
  [t0, t1, t2, t3][S.f]();
  scrollTo(0, y); if ($('.tl')) $('.tl').scrollTop = t; if ($('.pr')) $('.pr').scrollTop = g;
}
const vai = f => { if (S.f === 2 && f !== 2) cam = {y: -.5, p: .22, z: 1}; S.f = f; S.hi = null; tela(); scrollTo(0, 0); guarda(); };

function t0() {
  const semVS = !Object.keys(D.vs).length, o = D.orcamento, r = S.a.filter(a=>!a.man&&!a.item);
  const lista=D.artigos3d||[], opcoes=new Set(lista.map(i=>i.item_led).filter(Boolean));
  const existentes=lista.filter(i=>!opcoes.has(i.id));
  const medidas=i=>['H','L','P'].map(k=>i[k]||'—').join(' × ');
  $('#m').innerHTML = `<div class="g2"><section>${htmlDesenho()}</section><section style="min-width:0">
  <h1>${esc(o.codigo)} · ${esc(o.cliente)}</h1>
  <div class="r" style="margin:14px 0">${D.bloqueio?`<p>🔒 ${esc(D.bloqueio)}</p>`:""}<button class="p" title="Ver todos os artigos e o rascunho no configurador." id="go">Abrir projeto completo</button>
  <button id="vs3">ValueSet do orçamento</button><button id="mo">Materiais por passos</button></div>
  ${semVS?'<p class="q">Escolha um modelo no ValueSet do orçamento antes de calcular.</p>':''}
  <h2>Itens do orçamento · ${existentes.length}</h2>
  <p class="mu">Escolha um item para continuar no 3D. As opções LED acompanham o móvel.</p>
  <div class="sc"><table><tr><th>Código · Item</th><th>A × L × P (mm)</th><th>Qt.</th><th>Preço/un.</th><th>Abrir</th></tr>
  ${existentes.map(i=>`<tr><td style="overflow-wrap:anywhere;max-width:230px"><b>${esc(i.nome||'')}</b><br>${esc(i.item||'')}<br><small>${esc(i.tipo||'')}</small></td>
  <td>${medidas(i)}</td><td>${i.qt}</td><td>${eur(i.preco)}</td><td>${i.editavel?`<div class="r"><button class="p" data-abrir="${i.id}">${i.desenhado?'3D':'Desenhar'}</button><button data-vs="${i.id}">ValueSet</button>${!D.bloqueio&&!i.desenhado&&!i.preco?`<button data-remover="${i.id}">Remover</button>`:''}</div>`:'Manual / especial'}</td></tr>`).join('')}
  </table></div>
  <h2 style="margin-top:20px">Novos artigos · ${r.length}</h2>
  <p class="mu">Remover aqui elimina apenas uma linha do pedido. Os itens gravados são geridos no Martelo.</p>
  <div class="sc"><table><tr><th>Artigo</th><th>Altura</th><th>Largura</th><th>Prof.</th><th>Qt.</th><th></th></tr>
  ${r.map(a=>`<tr data-u="${esc(a.u)}"><td><input data-k="n" value="${esc(a.n)}" style="width:100%"></td>${['H','L','P','qt'].map(k=>`<td><input type="number" min="1" data-k="${k}" value="${a[k]||''}" style="width:74px"></td>`).join('')}<td><button data-k="x">Remover</button></td></tr>`).join('')}
  </table></div><div class="r" style="margin-top:10px"><button id="na">+ Artigo</button>${DES?.length?'<button id="li">Ler o desenho com IA</button>':''}</div></section></div>`;
  async function abrir(id,vs) {
    clearTimeout(gT);
    try { await pede('guardar',S); } catch(e) {return aviso(e.message);}
    location.href='../configurador/index.html?item='+(id||'')+'&vs='+(vs?1:0);
  }
  $$('[data-remover]').forEach(b=>b.onclick=async()=>{
    const i=existentes.find(x=>x.id===+b.dataset.remover);
    try {
      if(await pede('cfg_remover_pedido',{id:i.id,codigo:i.nome})) {
        D.artigos3d=D.artigos3d.filter(x=>x!==i);D.itens=D.itens.filter(x=>x.id!==i.id);
        S.a=S.a.filter(x=>x.item!==i.id);tela();guarda();
      }
    } catch(e) {aviso(e.message);}
  });
  $('#vs3').onclick=()=>abrir(null,true);
  $$('[data-abrir]').forEach(b=>b.onclick=()=>abrir(b.dataset.abrir,false));
  $$('[data-vs]').forEach(b=>b.onclick=()=>abrir(b.dataset.vs,true));
  ligaDesenho(S.pag); $('#mo').onclick = () => vai(3); if ($('#li')) $('#li').onclick = lerDesenho;
  $('#na').onclick = () => { S.a.push(novoArtigo(null)); tela(); guarda(); const l = $$('[data-k=L]').pop(); if (l) l.focus(); };
  $$('[data-u] [data-k]').forEach(i => {
    const a = S.a.find(a => a.u === i.closest('[data-u]').dataset.u), k = i.dataset.k;
    if (k === 'x') i.onclick = () => { S.a = S.a.filter(b => b !== a); S.i = 0; tela(); guarda(); };
    else i.onchange = () => { if (k === 'n') a.n = i.value.trim() || a.n; else if (k === 'qt') a.qt = Math.max(1, Math.round(+i.value) || 1); else if (!medida(a, k, +i.value)) i.value = a[k] || ''; guarda(); calcula(); };
  });
  // «Começar a montar» abre o configurador 3D novo (o Paulo, 09-12-2026): os roupeiros desta lista entram lá
  // com as medidas. Shift + clique ainda abre os passos antigos, enquanto o novo está em ensaio.
  if ($('#go')) $('#go').onclick = async e => {
    const f = S.a.find(a => !a.man && !a.item && !a.L); if (f) return aviso(`Falta a largura de ${f.n}.`);
    if (e.shiftKey) { S.i = Math.max(0, S.a.findIndex(a => !a.man && !a.fim)); sel = 0; vai(1); calcula(); return; }
    await abrir(null,false);
  };
}

/* materiais do orçamento: o ValueSet que os artigos novos vão usar */
function t3() {
  const semVS = !Object.keys(D.vs).length, n = Object.keys(S.vs).length, feitos = S.a.some(a => a.item);
  $('#m').innerHTML = `${nav(3)}<div class="g2"><section><h2>Materiais do orçamento</h2><p>São os materiais e ferragens com que cada artigo novo começa. Depois pode mudar só num artigo, ou só numa linha.</p>
 ${semVS ? '<div class="q"><p><b>Ainda não há materiais neste orçamento.</b> Escolha aqui ao lado o modelo por onde começar.</p></div>' : tabVS('o')}</section>
 <section>${n ? `<div class="q"><p><b>${n} alteraç${n > 1 ? 'ões' : 'ão'} por gravar.</b> Os preços dos artigos novos já ${n > 1 ? 'as' : 'a'} usam.</p><button class="s" id="gv" title="Passam a ser a primeira escolha no ValueSet do orçamento">Gravar no ValueSet do orçamento</button></div>` : ''}
 <h2>${semVS ? 'Começar por um modelo' : 'Trazer os materiais de um modelo'}</h2>${D.modelos.length ? `<div class="r" style="gap:4px;margin-bottom:6px">${['Utilizador', 'Global'].map(t => `<button class="${(S.vmTab || 'Utilizador') === t ? 'p' : ''}" data-vmt="${t}" title="Modelos de ValueSet: ${t === 'Global' ? 'os de todos' : 'os seus'}">${t} (${D.modelos.filter(m => m.ambito === t).length})</button>`).join('')}</div>
 <table id="vmt"><tr><th>Código</th><th>Nome</th><th>Descrição</th><th>Observações</th><th>Tipo</th><th></th></tr>${D.modelos.filter(m => m.ambito === (S.vmTab || 'Utilizador')).map(m => `<tr><td><b>${esc(m.codigo)}</b>${m.preferido ? '<small>o mais usado com este cliente</small>' : ''}</td><td>${esc(m.titulo)}</td><td>${esc(m.descricao)}</td><td>${esc(m.observacoes)}</td><td>${esc(m.tipo)}</td><td><button ${m.preferido || semVS ? 'class="p"' : ''} data-vmu="${m.id}" title="Grava logo no ValueSet do orçamento">Usar</button></td></tr>`).join('') || '<tr><td colspan="6">Não há modelos neste separador.</td></tr>'}</table>
 <p class="mu">${semVS ? 'Fica gravado no orçamento, como no separador ValueSet.' : 'Os materiais do modelo passam a ser a primeira escolha. Os que cá estão continuam na lista de opções.'}</p>` : '<p>Não há modelos. Crie o ValueSet no separador do orçamento.</p>'}
 ${feitos ? '<h2 style="margin-top:20px">E os itens já criados?</h2><p>Não mudam sozinhos. Abra o item, vá a «Materiais deste artigo» e carregue em «Usar os materiais do orçamento».</p>' : ''}</section></div>`;
  ligaNav(); ligaM(null);
  if ($('#gv')) $('#gv').onclick = async e => { e.target.disabled = true; try { await gravaVS(); aviso('Gravado no ValueSet do orçamento.'); } catch (x) { aviso(x.message); } tela(); calcula(); };
  document.querySelectorAll('[data-vmt]').forEach(b => b.onclick = () => { S.vmTab = b.dataset.vmt; tela(); });
  document.querySelectorAll('[data-vmu]').forEach(b => b.onclick = async e => { e.target.disabled = true; try { await usaModelo(+b.dataset.vmu); } catch (x) { aviso(x.message); e.target.disabled = false; } });
}
async function usaModelo(id) { diz('A copiar os materiais do modelo…'); D = {...D, ...await pede('modelo', {id})}; S.vs = {}; R = Object.fromEntries(S.a.filter(a => a.item && R[a.u]).map(a => [a.u, R[a.u]])); aviso('Materiais do modelo gravados no orçamento.'); guarda(); tela(); calcula(); }
async function gravaVS() { if (Object.keys(S.vs).length) { D.vs = await pede('valueset', S.vs); S.vs = {}; R = Object.fromEntries(S.a.filter(a => a.item && R[a.u]).map(a => [a.u, R[a.u]])); guarda(); } }

const GR = {rem: ['Remates', '#8B6F4E'], est: ['Estrutura', '#c9b797'], int: ['Interior', '#6f94ad'], por: ['Portas', '#7c9a78'], led: ['LED', '#d8b54a'], ex: ['Juntado', '#a97b7b']};
const grupo = l => l.u === 'rem' || l.u === 'led' ? l.u : /^p_/.test(l.u) ? 'ex' : /^PORTA_|^DOBRADICA|^PUXADOR/.test(l.cod) || /PORTA_/.test(l.pai || '') ? 'por' : /^COSTA|^LATERAL_(2011|2111)|^TETO_2(0|10)|^FUNDO(_2(0|2)|\[)|^PES/.test(l.cod) || /:(TETO_2(0|10)|FUNDO(_2(0|2)|\[))/.test(l.pai || '') ? 'est' : 'int';
function barra(a) {
  const c = {}, ls = linhasDe(a), t = ls.reduce((s, l) => s + (l.custo || 0), 0) || 1, p = precoDe(a);
  ls.forEach(l => { const g = grupo(l); c[g] = (c[g] || 0) + (l.custo || 0); });
  return `<div class="pb">${Object.keys(GR).filter(k => c[k]).map(k => `<i style="width:${c[k] / t * 100}%;background:${GR[k][1]}"></i>`).join('')}</div><div class="lg">${Object.keys(GR).filter(k => c[k]).map(k => `<span><b style="background:${GR[k][1]}"></b>${GR[k][0]} ${eur(c[k] / t * p)}</span>`).join('')}</div>`;
}
const htmlPreco = a => { const r = R[a.u] || {}; return `<div class="tot ${atual(a) ? '' : 'calc'}">${eur(precoDe(a))}</div><div class="mu">${a.item && !mudou(a) ? 'por unidade, como está no Martelo' : atual(a) ? 'por unidade, pelo custeio do Martelo' : 'a calcular no Martelo…'}</div>${barra(a)}${r.erro && atual(a) ? `<div class="q"><p>O custeio não aceitou isto: ${esc(r.erro)}</p></div>` : ''}${(r.avisos || []).length ? `<div class="q"><p>${[...new Set(r.avisos)].slice(0, 4).map(esc).join('<br>')}</p></div>` : ''}`; };
function actualizaPreco() { const e = $('#pz'); if (e && S.f === 1) e.innerHTML = htmlPreco(S.a[S.i]); }

const estado = a => a.item ? mudou(a) ? 'por gravar' : eur(precoDe(a) * a.qt) : a.fim ? eur(precoDe(a) * a.qt) : a.ok ? `passo ${Math.min(6, a.ok + 1)} de 6` : 'por montar';
const nav = (f, a) => `<div class="arts"><button id="vp" class="${f === 0 ? 'on' : ''}" title="Desenho do cliente e medidas">Pedido</button><button id="vo" class="${f === 3 ? 'on' : ''}" title="ValueSet do orçamento">Materiais do orçamento${Object.keys(S.vs).length ? '<small>por gravar</small>' : ''}</button>${S.a.map((b, i) => b.man || !b.L ? '' : `<button data-a="${i}" class="${b === a ? 'on' : ''} ${b.fim && !mudou(b) ? 'ok' : ''}" title="Abrir ${esc(b.n)}"><b>${esc(b.n)}</b><small>${estado(b)}</small></button>`).join('')}<button id="vr" title="Ver tudo e gravar no Martelo" ${S.a.length && S.a.every(b => b.fim || b.man) ? 'class="p"' : ''}>Resumo</button></div>`;
function ligaNav() {
  $$('[data-a]').forEach(b => b.onclick = () => { S.i = +b.dataset.a; sel = 0; S.hi = null; S.f = 1; tela(); guarda(); calcula(); });
  $('#vp').onclick = () => vai(0); $('#vo').onclick = () => vai(3); $('#vr').onclick = () => { alvo = aberta = 0; vai(2); };
}
const cab = a => nav(1, a) + itemFeito(a) + `<div class="tb">${[['p', 'Montar por passos'], ['m', 'Materiais deste artigo'], ['l', 'Linhas de custeio']].map(([v, t]) => `<button data-v="${v}" class="${S.v === v ? 'on' : ''}">${t}</button>`).join('')}</div>`;
function itemFeito(a) {
  if (!a.item) return '';
  const ls = aMao(a), m = mudou(a);
  return `<div class="q ib ${m ? '' : 'v'}" style="display:flex;gap:8px 14px;align-items:center;flex-wrap:wrap"><span style="flex:1;min-width:300px"><b>${m ? 'Alterações por gravar neste item.' : 'Este item já está no Martelo.'}</b> ${ls.length ? `Tem ${ls.length} linha${ls.length > 1 ? 's mudadas' : ' mudada'} à mão no custeio, que fica${ls.length > 1 ? 'm como estão' : ' como está'}.` : m ? '' : 'O que mudar aqui só entra quando gravar.'}</span>${m ? `<button class="s" id="gi" title="Grava as alterações no item do orçamento" ${atual(a) && !(R[a.u] || {}).erro && !aCriar ? '' : 'disabled'}>Gravar no item</button><button id="ri" title="Deita fora o que mudou aqui">Deixar como estava</button>` : ''}</div>`;
}
const v3 = a => `<div class="v3"><canvas id="c3" aria-label="Roupeiro em 3D"></canvas><div id="tg"></div><div class="bt">${nivel(a) >= 5 ? `<button id="ab" title="Abrir ou fechar as portas">${alvo ? 'Fechar portas' : 'Abrir portas'}</button>` : ''}<button id="fre" title="Ver de frente">Frente</button></div></div>`;
function liga3(a) {
  initGL($('#c3')); cena(caixas(a, nivel(a)), [LD(a), a.H, a.P, 1]); rato(a); ligaNav();
  $$('[data-v]').forEach(b => b.onclick = () => { S.v = b.dataset.v; S.hi = null; tela(); });
  if ($('#ab')) $('#ab').onclick = () => { alvo = alvo ? 0 : 1; $('#ab').textContent = alvo ? 'Fechar portas' : 'Abrir portas'; anima(); };
  $('#fre').onclick = () => { cam = {y: 0, p: .04, z: 1}; pinta(); };
  if ($('#gi')) $('#gi').onclick = () => cria([a]);
  if ($('#ri')) $('#ri').onclick = async () => { await carrega(a, true).catch(e => aviso(e.message)); sel = 0; S.hi = null; tela(); guarda(); };
  ligaM(a);
}

function t1() {
  let a = S.a[S.i];
  if (!a || a.man || !a.L) { S.i = Math.max(0, S.a.findIndex(b => !b.man && b.L)); a = S.a[S.i]; if (a && !a.L) a = null; }
  if (!a) { S.f = 0; return t0(); }
  sel = Math.max(0, Math.min(sel, a.m.length - 1));
  if (!a.m.length) S.v = S.v === 'p' ? 'l' : S.v; /* só iluminação ou remates */
  if (S.v !== 'p') return tM(a);
  const s = a.st;
  $('#m').innerHTML = cab(a) + `<div class="g"><section class="des">${htmlDesenho()}</section>
 <section><ol class="ps">${PASSOS.map((t, i) => `<li class="${i === s ? 'a' : i < a.ok ? 'f' : ''}"><button data-s="${i}" title="Passo ${i + 1}: ${t}" ${i > a.ok ? 'disabled' : ''}>${i + 1}. ${t}</button></li>`).join('')}</ol>${v3(a)}<p class="mu" style="margin-top:6px">Arraste para rodar, use a roda do rato para aproximar.${s >= 2 ? ' As medidas de cada módulo mudam-se aqui no desenho.' : ''}</p>${s >= 3 && linhasDe(a).length ? `<p class="mu" title="Contadas nas linhas do custeio deste artigo"><b>No custeio e no desenho:</b> ${ferragens(a)}</p>` : ''}</section>
 <section><div id="pz">${htmlPreco(a)}</div>${duvidas(a)}<h2>${s + 1}. ${PERGUNTAS[s]}</h2><div id="ct"></div><div class="r" style="margin-top:14px">${s ? '<button id="vt" title="Passo anterior">Voltar</button>' : ''}<button class="p" id="ok" title="Validar este passo">${s === 5 ? 'Está pronto' : a.item ? 'Seguinte' : 'Está certo, seguinte'}</button></div></section></div>`;
  if ($('#dv')) $('#dv').onclick = () => { delete a.duv; tela(); guarda(); };
  ligaDesenho(a.des); [c0, c1, c2, c3, c4, c5][s](a); liga3(a);
  $$('[data-s]').forEach(b => b.onclick = () => { a.st = +b.dataset.s; tela(); });
  if ($('#vt')) $('#vt').onclick = () => { a.st--; tela(); };
  $('#ok').onclick = () => {
    a.ok = Math.max(a.ok, s + 1);
    if (s < 5) { a.st++; if (a.st === 4) { alvo = 0; aberta = 1; tela(); anima(); guarda(); return; } }
    else { a.fim = true; const n = S.a.findIndex(b => !b.man && !b.fim); if (n < 0) { alvo = aberta = 0; return vai(2); } S.i = n; sel = 0; }
    tela(); guarda(); calcula();
  };
}

const ct = h => { $('#ct').innerHTML = h; };
function c0(a) {
  ct(`<div class="r">${[['H', 'Altura H'], ['L', 'Largura L'], ['P', 'Profund. P']].map(([k, t]) => `<label>${t}<br><input type="number" data-k="${k}" value="${a[k]}" title="Em milímetros" style="width:98px"></label>`).join('')}</div><div class="r"><label>Quantidade<br><input type="number" id="oq" min="1" max="99" value="${a.qt}" title="Quantos roupeiros iguais" style="width:98px"></label><label>Nome do artigo<br><input id="on" value="${esc(a.n)}" title="Código e nome do item no Martelo" style="width:150px"></label></div>`);
  $$('#ct [data-k]').forEach(i => i.onchange = () => { medida(a, i.dataset.k, +i.value); mexe(a); });
  $('#oq').onchange = e => { const v = Math.round(+e.target.value); if (v > 0 && v < 100) a.qt = v; mexe(a); };
  $('#on').onchange = e => { a.n = e.target.value.trim() || a.n; mexe(a); };
}
function c1(a) {
  ct(['Esquerda', 'Direita'].map((t, i) => `<h3>${t}</h3><div class="r"><button data-l="${i}p" title="Encosta à parede" class="${a.s[i] === 'p' ? 's' : ''}">Parede</button><button data-l="${i}v" title="Leva lateral de acabamento" class="${a.s[i] === 'v' ? 's' : ''}">Lateral à vista</button></div>`).join('') + (D.remates ? `<p class="mu">${a.item ? a.rem ? 'Os remates são os que estão no item.' : 'Este item não tem remates.' : 'Os remates, o rodapé e o remate de teto entram sozinhos, atrás das portas.'}</p>` : '<div class="q"><p>Não encontrei o módulo de remates na biblioteca. Os remates ficam de fora.</p></div>'));
  if (a.item && D.remates && !a.rem) { $('#ct').insertAdjacentHTML('beforeend', '<div class="r"><button id="pr" title="Remates, rodapé e remate de teto">Pôr remates neste item</button></div>'); $('#pr').onclick = () => { a.rem = true; mexe(a); }; }
  $$('[data-l]').forEach(b => b.onclick = () => {
    a.s[b.dataset.l[0]] = b.dataset.l[1];
    const l = a.item && linhasDe(a).find(l => l.u === 'rem' && /^LATERAL_ACAB/.test(l.cod));
    if (l) return ajusta(a, l, {qt: visiveis(a)});
    if (a.item && a.rem && visiveis(a)) aviso('Este item não tem lateral de acabamento. Junte-a em «Interior», na biblioteca.');
    mexe(a);
  });
}
const modOpc = id => { const g = {}; D.modulos.filter(m => m.corpos && (m.portas || m.prateleiras || m.gavetas) && !m.remates && !m.led).forEach(m => (g[m.grupo] = g[m.grupo] || []).push(m)); return (id ? '' : '<option selected disabled>Como está no item</option>') + Object.keys(g).sort((x, y) => /ABRIR/.test(y) - /ABRIR/.test(x)).map(k => `<optgroup label="${esc(k.replace(/_/g, ' '))}">${g[k].map(m => `<option value="${m.id}" ${m.id === id ? 'selected' : ''}>${esc(m.nome)}</option>`).join('')}</optgroup>`).join(''); };
/* num item já criado as larguras são livres: diz-se quando não batem certo */
const soma = a => { const t = larguras(a).reduce((s, w) => s + w.w * w.q, 0); return Math.abs(t - a.L) > 5 ? `<p class="ap">Os módulos somam ${Math.round(t)} mm e o item tem L = ${a.L}.</p>` : ''; };
function c2(a) {
  const W = larguras(a);
  ct(W.map((w, i) => { const m = a.m[i]; return `<div class="md" data-i="${i}"><b>${i + 1}</b><select class="full" data-x="id" title="Módulo da biblioteca">${modOpc(m.id)}</select><span></span>${[['w', 'Largura LM', w.w], ['hm', 'Altura HM', alt(a, m)], ['pm', 'Prof. PM', pro(a, m)], ['q', 'Iguais', w.q]].map(([k, t, v]) => `<label>${t}<input type="number" data-x="${k}" title="${k === 'q' ? 'Quantos módulos iguais a este, lado a lado' : 'Em milímetros'}" value="${Math.round(v)}" ${k === 'hm' && empilhado(a, m) ? 'disabled' : ''}></label>`).join('')}<button data-x="t" title="Tirar o módulo ${i + 1}" ${W.length < 2 ? 'disabled' : ''}>×</button><code>LM = ${esc(w.f)}</code>${empilhado(a, m) ? divisoes(a, m).map((d, j, t) => `<label class="full">${j ? j === t.length - 1 ? 'Altura do corpo de baixo' : 'Altura do meio (nicho)' : 'Altura do corpo de cima'} <span>(${Math.round(d.c || 0)} mm)</span><input data-dv="${esc(d.k)}" value="${esc(d.comp)}" title="Número ou fórmula, por exemplo H-900-500"></label>`).join('') : ''}</div>`; }).join('') + soma(a) + '<div class="r" style="margin-top:8px"><button id="mj" title="Juntar mais um módulo ao lado">Juntar módulo</button><button id="mr" title="Largura proporcional ao número de portas">Repartir pelas portas</button></div>');
  $$('.md').forEach(d => { const i = +d.dataset.i, q = x => d.querySelector(`[data-x=${x}]`); q('id').onchange = e => { sel = i; trocaModulo(a, i, +e.target.value); };['w', 'hm', 'pm', 'q'].forEach(k => q(k).onchange = e => medMod(a, i, k, +e.target.value)); q('t').onclick = () => { const m = a.m[i]; tira(a, m.u); a.px = a.px.filter(p => p.mod !== m.u); a.m.splice(i, 1); if (!a.item && !a.m.some(m => !m.fx)) a.m[0].fx = null; sel = 0; mexe(a); }; });
  $$('[data-dv]').forEach(i => i.onchange = () => ajusta(a, linhasDe(a).find(l => l.k === i.dataset.dv), {comp: i.value.trim() || 'H'}));
  $('#mj').onclick = () => { if (!a.item && a.L / (a.m.length + 1) < 200) return aviso('Não cabe mais nenhum módulo.'); const u = a.m[a.m.length - 1]; if (a.item) a.m.push({u: uid(), id: u.id || (sugere(500)[0] || {}).id, fx: 500, hm: null, pm: null}); else { a.m.push({...u, u: uid()}); a.m.forEach(m => m.fx = null); } sel = a.m.length - 1; mexe(a); };
  $('#mr').onclick = () => { a.m.forEach(m => { m.fx = null; delete m.lf; }); mexe(a); };
}

/* interior: módulo da biblioteca + peças desse módulo + o que se juntar */
const qtd = l => `<span class="qt"><button data-q="${esc(l.k)}" data-d="-1" title="Menos">−</button><input type="number" min="0" step="any" data-qv="${esc(l.k)}" value="${l.qu}" title="Quantidade"><button data-q="${esc(l.k)}" data-d="1" title="Mais">+</button></span>`;
const mao = ls => { const m = [...new Set(ls.flatMap(l => l.mao || []))]; return m.length ? ` <span class="o l" title="Mudado à mão no Custeio do Item">${m.join(' e ')} à mão</span>` : ''; };
function htmlPecas(a, ls, todas, extra = () => '') {
  return ls.map(l => {
    const fs = l.ref ? [l] : todas.filter(f => f.pai === l.k && f.ref && f.qt);
    return `<div class="pc"><div class="l"><span>${esc(l.nome)}${mao([l, ...fs])}</span><span class="r" style="margin:0;flex-wrap:nowrap">${qtd(l)}<button data-fx="${esc(l.k)}" title="Tirar esta peça">×</button></span></div>${extra(l)}<div class="ch">${fs.map(f => `<button data-mud="${esc([f.k, f.vs || '', 'l'].join('|'))}" title="Trocar: ${esc(f.nome)}">${esc(f.mat || f.ref)}</button>`).join('')}</div></div>`;
  }).join('');
}
function ligaPecas(a, ls) {
  const ac = k => ls.find(l => l.k === k);
  $$('[data-q]').forEach(b => b.onclick = () => { const l = ac(b.dataset.q); ajusta(a, l, {qt: Math.max(0, (l.qu || 0) + +b.dataset.d)}); });
  $$('[data-qv]').forEach(i => i.onchange = () => { const v = +i.value; if (i.value !== '' && v >= 0) ajusta(a, ac(i.dataset.qv), {qt: v}); else tela(); });
  $$('[data-fx]').forEach(b => b.onclick = () => ajusta(a, ac(b.dataset.fx), {fora: true}));
}
function c3(a) {
  const m = a.m[sel], todas = linhasDe(a), meu = l => l.u === m.u || a.px.some(p => p.u === l.u && p.mod === m.u);
  const ls = todas.filter(l => meu(l) && !l.pai && l.tipo !== 'DIVISAO_INDEPENDENTE' && l.tipo !== 'OPERACAO_MANUAL' && ['int', 'ex'].includes(grupo(l)));
  const led = a.led ? todas.filter(l => l.u === 'led' && !l.pai && l.tipo !== 'DIVISAO_INDEPENDENTE') : [];
  const mods = D.modulos.filter(x => x.roupeiro && x.corpos && (x.prateleiras || x.gavetas) && !x.remates && !/CORRER/.test(x.grupo + x.codigo)).sort((x, y) => (y.portas === portasDe(m)) - (x.portas === portasDe(m)));
  const COMP = [['L', 'toda a largura'], ['L/2', 'metade da largura'], ['L/3', 'um terço da largura'], ['H-200', 'ao alto, na lateral'], ['(H-200)/2', 'ao alto, até meio']];
  const onde = l => /^CALHA_LED|^FITA_LED/.test(l.cod) ? `<div class="r" style="margin:4px 0 0"><label>Onde <select data-cp="${esc(l.k)}" title="Posição e comprimento da calha">${COMP.concat(COMP.some(c => c[0] === l.comp) ? [] : [[l.comp, `${Math.round(l.c || 0)} mm (${l.comp || ''})`]]).map(([v, t]) => `<option value="${esc(v)}" ${v === l.comp ? 'selected' : ''}>${esc(t)}</option>`).join('')}</select></label></div>` : '';
  ct(`<div class="r">${a.m.map((_, i) => `<button data-m="${i}" class="${i === sel ? 's' : ''}" title="Ver o módulo ${i + 1}">Módulo ${i + 1}</button>`).join('')}</div>
 <details ${S.bib === false ? '' : 'open'} id="bm"><summary>Módulos da biblioteca</summary><div class="pr">${mods.map(x => `<button data-p="${x.id}" class="${x.id === m.id ? 'on' : ''}" title="${esc(x.nome)}">${x.imagem ? `<img data-im="${x.id}" alt="">` : ''}${esc(x.nome.replace(/^MODULOS? /i, ''))}</button>`).join('')}</div></details>
 ${a.item ? '<p class="mu">Escolher outro módulo troca o que lá está dentro.</p>' : ''}<h3>Dentro do módulo ${sel + 1}</h3>${ls.length ? htmlPecas(a, ls, todas) : `<p class="mu">${atual(a) ? 'Este módulo não tem peças interiores.' : 'A carregar as peças…'}</p>`}
 <div class="r" style="margin-top:10px"><button id="jb" title="Varões, acessórios, prateleiras e todas as peças do Martelo">Juntar da biblioteca</button><button id="jm" title="Ferragens e acessórios das Matérias-Primas">Juntar das Matérias-Primas</button></div>
 <h3>Iluminação LED</h3>${a.led ? htmlPecas(a, led, todas, onde) + '<div class="r" style="margin-top:8px"><button id="lj" title="Mais uma peça de iluminação">Juntar peça de LED</button><button id="lt" title="Tirar toda a iluminação deste roupeiro">Tirar iluminação</button></div>' : D.led ? '<div class="r"><button id="lp" title="Calhas, sensores, transformador, cabos e mecanização">Pôr iluminação LED</button></div>' : '<p class="mu">Não há módulo de LED na biblioteca.</p>'}`);
  $('#bm').ontoggle = e => { S.bib = e.target.open; };
  $$('[data-m]').forEach(b => b.onclick = () => { sel = +b.dataset.m; tela(); });
  $$('[data-p]').forEach(b => b.onclick = () => trocaModulo(a, sel, +b.dataset.p));
  $$('[data-im]').forEach(i => imagem('imagem_modulo', {id: +i.dataset.im}).then(s => { if (s) i.src = s; else i.remove(); }));
  $$('[data-cp]').forEach(s => s.onchange = () => ajusta(a, todas.find(l => l.k === s.dataset.cp), {comp: s.value}));
  ligaPecas(a, todas);
  $('#jb').onclick = () => biblioteca(a, m.u); $('#jm').onclick = () => mudar(a, null, '', 'x', m.u);
  if ($('#lp')) $('#lp').onclick = () => { a.led = true; mexe(a); };
  if ($('#lt')) $('#lt').onclick = () => { a.led = false; tira(a, 'led'); a.px = a.px.filter(p => p.mod !== 'led'); mexe(a); };
  if ($('#lj')) $('#lj').onclick = () => biblioteca(a, 'led', 'ILUMINACAO');
}
function c4(a) {
  ct(['MATERIAL_PORTAS', 'FERRAGEM_PUXADOR', 'FERRAGEM_DOBRADICA'].map(k => `<div class="r" style="justify-content:space-between;flex-wrap:nowrap;border-top:1px solid var(--ba);padding-top:8px"><span><b>${esc((vsDe(a)[k] || {nome: k}).nome)}</b>${a.vs[k] ? ' <span class="o">deste artigo</span>' : ''}<br><span class="mu">${esc(nomeVS(a, k))}</span></span>${botM('', k, 'a')}</div>`).join('') + '<p class="mu">As portas ocupam a altura toda, com 10 mm de folga em cima e em baixo.</p>');
}
function c5(a) {
  ct(`<textarea id="tx" aria-label="Descrição do artigo" title="Descrição que vai para a folha do cliente">${esc(texto(a))}</textarea><p class="mu">Escrito a partir do que validou. Pode alterar.</p>${a.txt != null ? '<button id="rt" title="Escrever outra vez a partir do que está montado">Escrever a partir do desenho</button>' : ''}`);
  $('#tx').onchange = e => { a.txt = e.target.value; guarda(); };
  if ($('#rt')) $('#rt').onclick = () => { a.txt = null; tela(); guarda(); };
}

/* ---------- texto da folha ---------- */
function texto(a) {
  if (a.txt != null) return a.txt;
  const ls = linhasDe(a).filter(l => l.qt && l.mat), np = a.m.reduce((s, m) => s + conta(a, m).np, 0);
  const u = (re, g) => [...new Set(ls.filter(l => re.test(l.cod) && (!g || g.includes(grupo(l)))).map(l => l.mat))];
  const por = {};
  ls.filter(l => ['est', 'int'].includes(grupo(l)) && l.tipo === 'PECA').forEach(l => { const n = l.mat.replace(/\s+\d+MM$/i, '').trim(); (por[n] = por[n] || new Set()).add(String(Math.round(l.e || 0)).padStart(2, '0')); });
  const t = [`ROUPEIRO ${np} PORTA${np === 1 ? '' : 'S'} ABRIR`];
  for (const n in por) t.push(`- Interiores ${n} ${[...por[n]].sort().join('/')}mm`);
  u(/^PORTA_/).forEach(n => t.push('- Frentes ' + n)); u(/^PUXADOR/).forEach(n => t.push('- ' + n)); u(/^DOBRADICA/).forEach(n => t.push('- ' + n)); u(/^PES/).forEach(n => t.push('- ' + n));
  const v = visiveis(a); if (v) t.push(v > 1 ? '- 2 Laterais Acabamento' : '- Lateral Acabamento');
  if (a.s.includes('p')) t.push('- Remates Verticais (Parede)');
  const g = {}; a.m.forEach(m => { const n = conta(a, m).g; if (n) g[n] = (g[n] || 0) + 1; });
  for (const k in g) t.push(`- ${g[k] > 1 ? g[k] + ' Blocos' : 'Bloco'} ${k} Gavetas ${u(/^CORREDICA/).join(' / ')}`);
  if (a.led) t.push('- Iluminação ' + u(/^CALHA_LED|^FITA_LED/).join(' / '));
  a.px.forEach(p => { const l = ls.find(l => l.u === p.u); if (l) t.push(`- ${p.qt || 1} × ${l.mat}`); });
  return t.join('\n');
}

/* ---------- materiais e linhas ---------- */
const botM = (id, k, s, t = 'Mudar') => `<button data-mud="${esc([id || '', k || '', s].join('|'))}" title="Escolher outro material ou ferragem">${t}</button>`;
function tabVS(s, a) {
  const usados = new Set(a ? linhasDe(a).map(l => l.vs).filter(Boolean) : VS_BASE), T = {MATERIAL: 'Materiais', FERRAGEM: 'Ferragens', ILUMINACAO: 'Iluminação'};
  let h = '', g = null;
  const V = vsDe(a);
  Object.keys(V).filter(k => S.todos || usados.has(k)).sort((x, y) => Object.keys(T).indexOf(V[x].tipo) - Object.keys(T).indexOf(V[y].tipo)).forEach(k => {
    const v = V[k]; if (!T[v.tipo]) return;
    if (v.tipo !== g) { g = v.tipo; h += `<tr class="gr"><td colspan="3">${T[g]}</td></tr>`; }
    const c = escolha(a, k), meu = s === 'a' ? a.vs[k] : S.vs[k];
    h += `<tr><td>${esc(v.nome)}${meu ? ` <span class="o">${s === 'a' ? 'deste artigo' : 'mudado'}</span>` : ''}</td><td>${esc(c.nome || 'por escolher')}<small>${esc(c.ref || '')}${c.preco != null ? ` · ${eur(c.preco)}/${un(c.un)}` : ''}</small></td><td class="n">${meu ? `<button data-vol="${k}|${s}" title="Voltar ao que estava">Repor</button> ` : ''}${botM('', k, s)}</td></tr>`;
  });
  return `<div class="tl"><table>${h}</table></div><div class="r" style="margin-top:6px"><button id="vt2" title="Mostrar também os materiais que este orçamento não usa">${S.todos ? 'Ver só os usados' : 'Ver todos'}</button></div>`;
}
/* leva para um item já criado a primeira escolha do orçamento, material a material */
function doOrcamento(a) {
  let n = 0;
  new Set(linhasDe(a).map(l => l.vs).filter(Boolean)).forEach(k => { const o = escolha(null, k); if (o.ref && o.ref !== escolha(a, k).ref) { a.vs[k] = {op: o.op || null, ref: o.ref, nome: o.nome, preco: o.preco, un: o.un}; n++; } });
  aviso(n ? `${n} materia${n > 1 ? 'is mudaram' : 'l mudou'}. Confirme e grave no item.` : 'Este item já usa os materiais do orçamento.');
  mexe(a);
}
function ligaM(a) {
  if ($('#do')) $('#do').onclick = () => doOrcamento(a);
  $$('[data-mud]').forEach(b => b.onclick = e => { e.stopPropagation(); const p = b.dataset.mud.split('|'); mudar(a, p[0], p[1], p[2]); });
  $$('[data-vol]').forEach(b => b.onclick = () => { const [k, s] = b.dataset.vol.split('|'); delete (s === 'a' ? a.vs : S.vs)[k]; mexe(a); });
  if ($('#vt2')) $('#vt2').onclick = () => { S.todos = !S.todos; tela(); };
}
const med = l => l.c && l.l ? `${Math.round(l.c)} × ${Math.round(l.l)}` : l.c ? `${Math.round(l.c)}` : '';
function tM(a) {
  let h;
  if (S.v === 'm') h = `<p class="mu">O que mudar aqui vale só para ${esc(a.n)}. ${a.item ? 'As linhas mudadas à mão no custeio ficam como estão.' : 'O resto vem do orçamento.'}</p>${a.item ? '<div class="r"><button id="do" title="Troca os materiais deste item pelos do ValueSet do orçamento">Usar os materiais do orçamento</button></div>' : ''}` + tabVS('a', a);
  else {
    const ls = linhasDe(a), nome = l => l.u === 'rem' ? 'Remates' : l.u === 'led' ? 'Iluminação LED' : (i => i >= 0 ? `Módulo ${i + 1}` : 'Juntado')(a.m.findIndex(m => m.u === l.u || a.px.some(p => p.u === l.u && p.mod === m.u)));
    let g = null, t = ''; const fundo = l => { let n = 0; while (l && l.pai) { n++; l = ls.find(x => x.k === l.pai); } return Math.min(n, 2); };
    ls.filter(l => l.tipo !== 'DIVISAO_INDEPENDENTE').forEach(l => {
      const n = nome(l), aj = a.aj[l.k];
      if (n !== g) { g = n; t += `<tr class="gr"><td colspan="3">${n}</td><td></td><td class="n">${eur(ls.filter(q => nome(q) === n).reduce((s, q) => s + (q.custo || 0), 0))}</td><td></td></tr>`; }
      t += `<tr data-h="${esc(l.k)}" class="f${fundo(l)} ${S.hi === l.k ? 'hi' : ''}"><td>${esc(l.nome)}${l.mat ? `<small>${esc(l.mat)} · ${esc(l.ref)}</small>` : ''}${mao([l])}${aj ? ' <span class="o l">mudado nesta linha</span>' : ''}</td><td class="n">${med(l)}</td><td class="n"><input type="number" min="0" step="any" data-qv="${esc(l.k)}" value="${l.qu}" title="Quantidade" style="width:58px;min-height:28px"></td><td class="n">${l.preco != null ? `${eur(l.preco)}<small>${un(l.un)}</small>` : ''}</td><td class="n">${l.tipo === 'PECA_COMPOSTA' ? '' : eur(l.custo)}</td><td class="n">${aj ? `<button data-vl="${esc(l.k)}" title="Voltar ao que estava">Repor</button> ` : ''}${l.ref ? botM(l.k, l.vs, 'l') : ''} <button data-fx="${esc(l.k)}" title="Tirar esta linha">×</button></td></tr>`;
    });
    const fora = Object.keys(a.aj).filter(k => a.aj[k].fora);
    h = `<div class="tl"><table><tr><th>Peça e material</th><th class="n">Medidas</th><th class="n">Qt.</th><th class="n">Preço</th><th class="n">Custo</th><th></th></tr>${t}</table></div><div class="r" style="margin-top:10px"><button id="jb" title="Juntar uma peça da biblioteca ao roupeiro">Juntar da biblioteca</button><button id="jm" title="Juntar uma ferragem das Matérias-Primas">Juntar das Matérias-Primas</button>${fora.length ? `<button id="rf" title="Voltar a pôr as linhas tiradas">Repor ${fora.length} tirada${fora.length > 1 ? 's' : ''}</button>` : ''}<span class="mu">Clique numa linha para a ver no desenho.</span></div>`;
  }
  $('#m').innerHTML = cab(a) + `<div class="g2" style="grid-template-columns:minmax(0,1fr) minmax(0,1.35fr)"><section>${v3(a)}<div id="pz" style="margin-top:12px">${htmlPreco(a)}</div></section><section>${h}</section></div>`;
  liga3(a); ligaPecas(a, linhasDe(a));
  $$('[data-h]').forEach(r => r.onclick = e => { if (e.target.closest('input,button')) return; S.hi = S.hi === r.dataset.h ? null : r.dataset.h; if (S.hi) alvo = aberta = /PORTA|PUXADOR|REMATE|RODA|ACAB/.test(S.hi) ? 0 : 1; tela(); });
  $$('[data-vl]').forEach(b => b.onclick = () => { delete a.aj[b.dataset.vl]; mexe(a); });
  const alvoU = () => (a.m[sel] || {u: a.led ? 'led' : 'rem'}).u;
  if ($('#jb')) { $('#jb').onclick = () => biblioteca(a, alvoU()); $('#jm').onclick = () => mudar(a, null, '', 'x', alvoU()); }
  if ($('#rf')) $('#rf').onclick = () => { for (const k in a.aj) if (a.aj[k].fora) delete a.aj[k]; mexe(a); };
}

/* ---------- escolher material (opções do ValueSet ou Matérias-Primas) ---------- */
function mudar(a, id, k, esc0, mod) {
  const d = $('#dl'), novo = esc0 === 'x', l = id ? linhasDe(a).find(l => l.k === id) : null, V = vsDe(a), vs = V[k] || {nome: l ? l.nome : '', tipo: '', ops: []};
  const at = novo ? {} : l ? {ref: l.ref, nome: l.mat, un: l.un, preco: l.preco} : escolha(a, k);
  const placa = !novo && (at.un || '').toUpperCase().startsWith('M2'), so = !k;
  let es = esc0;
  const iguais = k && placa ? Object.keys(V).filter(q => q !== k && V[q].tipo === 'MATERIAL' && escolha(a, q).ref === at.ref && VS_BASE.includes(q) && aVista(q) === aVista(k)) : [];
  const aplica = c => {
    const e = {op: c.op || null, ref: c.ref, nome: c.nome, preco: c.preco, un: c.un};
    d.close();
    if (novo) { a.px.push({u: 'p_' + uid(), mod, ref: c.ref, qt: 1}); return mexe(a); }
    if (es === 'l') return ajusta(a, l, {op: e.op, ref: e.ref});
    const ks = [k, ...($('#tds') && $('#tds').checked ? iguais : [])];
    ks.forEach(q => { const x = q === k ? e : {...e, op: null}; if (es === 'a') a.vs[q] = x; else { S.vs[q] = x; if (a) delete a.vs[q]; } });
    if (l && a.aj[id]) { delete a.aj[id].ref; delete a.aj[id].op; if (!Object.keys(a.aj[id]).length) delete a.aj[id]; }
    mexe(a);
  };
  let lista = [];
  const op = (c, i) => `<button class="op ${c.ref && c.ref === at.ref ? 'on' : ''}" data-r="${i}"><span>${esc(c.nome)}<br><small>${esc(c.ref || '')}</small></span><span class="n">${c.preco != null ? `${eur(c.preco)}/${un(c.un)}` : ''}</span></button>`;
  const pinta2 = mp => { lista = [...(novo ? [] : vs.ops), ...mp]; const n = novo ? 0 : vs.ops.length; $('#ops').innerHTML = lista.slice(0, n).map(op).join('') || (novo ? '' : '<p class="mu">Sem opções no ValueSet.</p>'); $('#prs').innerHTML = mp.map((c, i) => op(c, i + n)).join('') || ($('#pq').value.trim() ? '<p class="mu">Nada encontrado nas Matérias-Primas.</p>' : ''); d.querySelectorAll('[data-r]').forEach(b => b.onclick = () => aplica(lista[b.dataset.r])); };
  d.innerHTML = `<div class="r" style="justify-content:space-between"><h2 style="margin:0">${novo ? 'Juntar das Matérias-Primas' : esc(l ? l.nome : vs.nome)}</h2><button id="dx" title="Fechar sem mudar">Fechar</button></div>${novo ? '<p class="mu">Ferragens e acessórios. Para uma placa, junte uma peça da biblioteca e mude-lhe o material.</p>' : `<div class="r" role="radiogroup" aria-label="Onde mudar"><span class="mu">Mudar em:</span>${[['l', 'só nesta linha'], ['a', 'todo este artigo'], ['o', 'todo o orçamento']].filter(o => (o[0] !== 'l' || id) && (o[0] !== 'a' || a) && (o[0] !== 'o' || !(a && a.item)) && (o[0] === 'l' || !so)).map(([v, t]) => `<label style="color:inherit"><input type="radio" name="es" value="${v}" ${v === es ? 'checked' : ''}> ${t}</label>`).join('')}</div>${iguais.length ? `<label class="r" id="lt2"><input type="checkbox" id="tds" checked> Mudar também as outras peças com este material (${iguais.map(q => esc(V[q].nome.replace('Material ', '').toLowerCase())).join(', ')})</label>` : ''}<h3>Opções do ValueSet</h3>`}<div id="ops"></div><h3>Procurar nas Matérias-Primas</h3><input id="pq" type="search" style="width:100%;margin-bottom:8px" placeholder="${novo ? 'ex.: calha led, porta calças' : placa ? 'ex.: egger, carvalho, branco 19' : 'ex.: blum, preto'}" title="Escreva uma ou mais palavras"><div id="prs"></div>`;
  let pT, np = 0;
  $('#dx').onclick = () => d.close();
  $('#pq').oninput = () => { clearTimeout(pT); pT = setTimeout(async () => { const n = ++np, t = $('#pq').value.trim(), mp = t ? await pede('materias', {termo: t, placas: novo ? false : placa}).catch(e => (aviso(e.message), [])) : []; if (n === np && d.open) pinta2(mp); }, 250); };
  const alcance = () => { if ($('#lt2')) $('#lt2').hidden = es === 'l'; };
  d.querySelectorAll('[name=es]').forEach(r => r.onchange = () => { es = r.value; alcance(); });
  alcance(); pinta2([]); d.showModal(); if (novo) $('#pq').focus();
}

/* ---------- biblioteca de peças ---------- */
function biblioteca(a, mod, so) {
  const d = $('#dl');
  d.innerHTML = `<div class="r" style="justify-content:space-between"><h2 style="margin:0">Biblioteca de peças</h2><button id="dx" title="Fechar sem juntar">Fechar</button></div><input id="pq" type="search" style="width:100%;margin-bottom:8px" placeholder="ex.: varão, porta calças, prateleira" title="Procurar na biblioteca"><div id="prs"></div>`;
  const pinta2 = () => {
    const t = $('#pq').value.trim().toUpperCase().split(/\s+/).filter(Boolean), g = {};
    D.pecas.filter(p => (!so || p.sub === so) && t.every(w => `${p.nome} ${p.codigo} ${p.grupo} ${p.sub}`.toUpperCase().includes(w))).forEach(p => { const x = g[p.grupo] = g[p.grupo] || {}; (x[p.sub] = x[p.sub] || []).push(p); });
    const ab = t.length || so ? 'open' : '', op = p => `<button class="op" data-r="${p.id}"><span>${esc(p.nome)}</span></button>`;
    const ordem = Object.keys(g).sort((x, y) => (y === 'FERRAGENS') - (x === 'FERRAGENS') || x.localeCompare(y));
    $('#prs').innerHTML = ordem.map(k => `<details ${ab || (k === 'FERRAGENS' ? 'open' : '')}><summary>${esc(k)}</summary>${Object.keys(g[k]).sort((x, y) => (y === 'ROUPEIROS') - (x === 'ROUPEIROS') || x.localeCompare(y)).map(s => s ? `<details ${ab || (s === 'ROUPEIROS' ? 'open' : '')}><summary>${esc(s)}</summary>${g[k][s].map(op).join('')}</details>` : g[k][s].map(op).join('')).join('')}</details>`).join('') || '<p class="mu">Nenhuma peça com esse nome.</p>';
    d.querySelectorAll('[data-r]').forEach(b => b.onclick = () => { a.px.push({u: 'p_' + uid(), mod, peca_id: +b.dataset.r, qt: 1}); d.close(); mexe(a); });
  };
  $('#dx').onclick = () => d.close(); $('#pq').oninput = pinta2; pinta2(); d.showModal(); $('#pq').focus();
}

/* ---------- resumo e criação ---------- */
let aCriar = false;
const porGravar = () => S.a.filter(a => !a.item || mudou(a));
const plural = (n, um, mais) => `${n} ${n === 1 ? um : mais}`;
function t2() {
  const rs = roupeiros(), todosA = S.a.filter(a => !a.man && a.L), falta = rs.filter(a => !a.fim).map(a => a.n), man = S.a.filter(a => a.man), porCriar = porGravar(), novos = porCriar.filter(a => !a.item).length, muda = porCriar.length - novos, outros = D.itens.filter(i => !i.abre);
  const pronto = porCriar.length && porCriar.every(a => a.man ? a.n && a.pm : atual(a) && !R[a.u].erro);
  $('#m').innerHTML = `${nav(2)}${rs.length ? `<div class="v3" style="height:min(340px,42vh)"><canvas id="c3" aria-label="Todos os roupeiros em 3D"></canvas><div class="bt"><button id="ab" title="Abrir ou fechar as portas">${alvo ? 'Fechar portas' : 'Abrir portas'}</button></div></div>` : ''}
 <div class="g2" style="margin-top:18px"><section><h2>Orçamento ${esc(D.orcamento.codigo)}</h2>${falta.length ? `<div class="q"><p>Por validar: ${falta.map(esc).join(', ')}. Estes levam a proposta inicial.</p></div>` : ''}
 <table><tr><th>Artigo</th><th>H × L × P</th><th class="n">Qt.</th><th class="n">Preço unit.</th><th class="n">Total</th></tr>${todosA.map(a => `<tr><td>${esc(a.n)}<small>${a.item && !mudou(a) ? 'já no Martelo' : R[a.u] && R[a.u].erro ? '<span class="ap">' + esc(R[a.u].erro) + '</span>' : atual(a) ? a.item ? 'alterado, por gravar' : 'novo' : 'a calcular…'}</small></td><td>${a.H} × ${a.L} × ${a.P}</td><td class="n">${a.qt}</td><td class="n">${eur(precoDe(a))}</td><td class="n">${eur(precoDe(a) * a.qt)}</td></tr>`).join('')}${outros.map(i => `<tr><td colspan="2">${esc(i.nome)}<small>já no Martelo, muda-se no Custeio do Item</small></td><td class="n">${i.qt}</td><td class="n">${eur(i.preco)}</td><td class="n">${eur(i.preco * i.qt)}</td></tr>`).join('')}
 ${man.map(a => `<tr data-u="${a.u}"><td colspan="2"><input data-c="n" value="${esc(a.n)}" placeholder="descrição, ex.: porta WC 45 mm" title="Descrição do artigo" style="width:100%"></td><td class="n"><input type="number" min="0" data-c="qt" value="${a.qt}" title="Quantidade (0 tira o artigo)" style="width:58px"></td><td class="n"><input type="number" min="0" step="any" data-c="pm" value="${a.pm ?? ''}" placeholder="preço" title="Preço unitário, em euros" style="width:92px"></td><td class="n">${a.pm ? eur(a.pm * a.qt) : '<span class="ap">falta o preço</span>'}</td></tr>`).join('')}</table>
 <div class="r" style="margin-top:10px"><button id="nm" title="Para casos raros, como uma porta de WC à face">Juntar artigo com preço à mão</button></div></section>
 <section><div class="tot">${eur(total())}</div><p class="mu">Preço do custeio do Martelo, com as margens deste orçamento.</p>${porCriar.length ? `<h2 style="margin-top:16px">Gravar no Martelo</h2><p>${[novos && `Entra${novos > 1 ? 'm' : ''} ${plural(novos, 'item novo', 'itens novos')}, com medidas, descrição, materiais e linhas de custeio.`, muda && `${plural(muda, 'item muda', 'itens mudam')} só no que alterou aqui.`, 'Os outros itens ficam como estão.', Object.keys(S.vs).length && 'Os materiais que mudou em «todo o orçamento» passam para o ValueSet do orçamento.'].filter(Boolean).join(' ')}</p><button class="p" id="cr" title="Gravar os itens neste orçamento" ${pronto && !aCriar ? '' : 'disabled'}>${aCriar ? 'A gravar…' : `Gravar ${plural(porCriar.length, 'item', 'itens')} no Martelo`}</button>${pronto || aCriar ? '' : '<p class="mu" style="margin-top:6px">Espere pelo cálculo, ou complete o que falta na tabela.</p>'}` : S.a.length ? '<div class="q v"><p><b>Está tudo no Martelo.</b> Cada item pode ser alterado aqui ou no Custeio do Item: o que mudar num lado aparece no outro.</p></div><button class="p" id="fe" title="Fechar e ver os itens do orçamento">Ver os itens</button>' : ''}</section></div>`;
  if (rs.length) {
    initGL($('#c3'));
    const lt = rs.reduce((s, a) => s + LD(a) + 450, -450), hm = Math.max(...rs.map(a => a.H));
    cam = {y: -.04, p: .1, z: 1.05}; cena(todos(), [lt, hm, 600, 0]); rato(null);
    $('#ab').onclick = () => { alvo = alvo ? 0 : 1; $('#ab').textContent = alvo ? 'Fechar portas' : 'Abrir portas'; anima(); };
  }
  ligaNav();
  $('#nm').onclick = () => { S.a.push({u: uid(), man: true, n: '', qt: 1, pm: null, vs: {}, aj: {}, px: [], m: [], s: []}); tela(); guarda(); };
  $$('[data-u] [data-c]').forEach(i => i.onchange = () => { const a = S.a.find(a => a.u === i.closest('[data-u]').dataset.u), c = i.dataset.c; if (c === 'n') a.n = i.value.trim(); else if (c === 'pm') a.pm = i.value === '' ? null : Math.max(0, +i.value); else if (+i.value > 0) a.qt = +i.value; else S.a = S.a.filter(b => b !== a); tela(); guarda(); });
  if ($('#cr')) $('#cr').onclick = () => cria(porGravar());
  if ($('#fe')) $('#fe').onclick = () => B.fechar();
}
async function cria(quais) {
  if (aCriar) return;
  aCriar = true; tela();
  try {
    if (quais.some(a => !a.item)) await gravaVS();
    for (const a of quais) {
      diz(`A gravar ${a.n}…`);
      const r = await pede('criar', {...pedido(a), descricao: a.man ? a.n : texto(a)});
      if (a.man) { D.itens.push({id: r.item_id, nome: a.n, qt: a.qt, preco: r.preco, abre: false}); S.a = S.a.filter(b => b !== a); }
      else { a.item = r.item_id; delete a.ok; await carrega(a, true); }
      await pede('guardar', S);
    }
    diz(''); aviso('Gravado no orçamento.');
  } catch (e) { diz('Parou: ' + e.message); aviso('Não foi possível gravar tudo: ' + e.message); }
  aCriar = false; tela(); guarda();
}

addEventListener('resize', () => pinta());
if (window.qt && window.QWebChannel) new QWebChannel(qt.webChannelTransport, c => { B = c.objects.martelo; B.resposta.connect(resposta); iniciar(); });
