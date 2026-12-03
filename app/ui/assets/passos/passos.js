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
    S.f = Math.min(S.f, S.a.length ? 2 : 0); S.hi = null;
    tela(); calcula();
    pede('desenhos').then(x => { DES = x; if (S.f < 2) tela(); }, e => { DES = []; diz('Não foi possível ler a pasta do orçamento: ' + e.message); tela(); });
  } catch (e) { $('#m').innerHTML = `<div class="q"><p>Não foi possível abrir: ${esc(e.message)}</p></div>`; }
}

let gT;
window.guardaJa = () => { clearTimeout(gT); if (S) { if (document.activeElement) document.activeElement.blur(); clearTimeout(gT); pede('guardar', S); } };
function guarda() { clearTimeout(gT); gT = setTimeout(() => pede('guardar', S).catch(e => diz('O rascunho não ficou guardado: ' + e.message)), 700); }

/* ---------- artigo -> pedido ao custeio ---------- */
const uid = () => Math.random().toString(36).slice(2, 8);
const linhasDe = a => (R[a.u] && R[a.u].linhas) || [];
const portasDe = m => (D.modulos.find(x => x.id === m.id) || {portas: 2}).portas;
const visiveis = a => a.s.filter(s => s === 'v').length;

function larguras(a) {
  const F = a.m.reduce((s, m) => s + (m.fx || 0), 0), peso = m => portasDe(m) || 1, np = a.m.reduce((s, m) => s + (m.fx ? 0 : peso(m)), 0);
  return a.m.map(m => {
    if (m.fx) return {w: m.fx, f: String(Math.round(m.fx))};
    const n = peso(m), b = F ? `(L-${Math.round(F)})` : 'L';
    return {w: (a.L - F) * n / np, f: b + (n === np ? '' : np % n === 0 ? '/' + np / n : `/${np}*${n}`)};
  });
}

function pedido(a) {
  const base = {codigo: a.n, nome: a.n, qt: a.qt, H: a.H, L: a.L, P: a.P};
  if (a.man) return {...base, codigo: '', H: null, L: null, P: null, tipo: 'OUTRO', nome: a.n || 'Artigo', descricao: a.n, preco_manual: a.pm || 0};
  const W = larguras(a);
  const mods = a.m.map((m, i) => ({u: m.u, modulo_id: m.id, comp: m.hm || 'H', larg: W[i].f, esp: m.pm || 'P', nome: `Módulo ${i + 1}`}));
  if (D.remates) mods.push({u: 'rem', modulo_id: D.remates, comp: 'H', larg: 'L', esp: 'P', nome: 'Remates', qts: {LATERAL_ACABAMENTO: visiveis(a)}});
  if (a.led) mods.push({u: 'led', modulo_id: D.led, comp: 'H', larg: 'L', esp: 'P', nome: 'Iluminação LED'});
  return {...base, vs: a.vs, aj: a.aj, pecas: a.px, mods};
}

/* ---------- preço: um pedido de cada vez, o artigo aberto primeiro ---------- */
let aCalcular = null;
const assina = a => JSON.stringify([pedido(a), S.vs]);
const atual = a => R[a.u] && R[a.u].h === assina(a);
async function calcula() {
  if (aCalcular || !Object.keys(D.vs).length) return;
  const fila = [S.a[S.i], ...S.a].filter(a => a && !a.man && !a.criado && a.L && !atual(a));
  if (!fila.length) { diz(''); return; }
  const a = aCalcular = fila[0], h = assina(a);
  diz(`A calcular ${a.n} no custeio do Martelo…`);
  try {
    const r = await pede('simular', {artigo: pedido(a), vs: S.vs}), antes = a.antes;
    R[a.u] = {...r, h}; delete a.antes;
    if (antes != null && h === assina(a)) { const d = r.preco - antes; if (Math.abs(d) >= .005) aviso(`${a.n}: ${d > 0 ? '+' : '−'}${eur(Math.abs(d))}`); }
  } catch (e) { R[a.u] = {...(R[a.u] || {linhas: [], preco: 0}), h, erro: e.message, avisos: []}; }
  aCalcular = null;
  const foco = document.activeElement;
  if (!$('#dl').open && !(foco && /INPUT|TEXTAREA|SELECT/.test(foco.tagName) && foco.closest('main'))) tela(); else actualizaPreco();
  calcula();
}
function mexe(a) {
  if (a) { a.ok = Math.min(a.ok || 0, a.st); a.fim = false; if (a.antes == null && R[a.u]) a.antes = R[a.u].preco; }
  tela(); guarda(); calcula();
}
const precoDe = a => a.man ? (a.pm || 0) : a.criado ? a.criado.preco : (R[a.u] || {preco: 0}).preco;
const total = () => S.a.reduce((s, a) => s + precoDe(a) * a.qt, 0);
const nomeVS = (a, k) => { const c = (a && a.vs[k]) || S.vs[k]; return c ? c.nome : ((D.vs[k] || {ops: []}).ops[0] || {}).nome || ''; };

/* ---------- artigos ---------- */
function sugere(L) {
  const acha = np => D.modulos.filter(m => m.roupeiro && m.corpos < 2 && m.portas === np && !/CORRER/.test(m.grupo)).sort((x, y) => (y.varoes > 0) - (x.varoes > 0) || x.gavetas - y.gavetas || x.codigo.length - y.codigo.length)[0];
  const d2 = acha(2), d1 = acha(1), novo = m => ({u: uid(), id: m.id, fx: null, hm: null, pm: null}), r = [];
  if (!d2 && !d1) return r;
  const portas = Math.max(1, Math.round(L / 500));
  for (let p = portas; p > 0; p -= 2) r.push(novo(p >= 2 && d2 ? d2 : d1 || d2));
  return r;
}
function novoArtigo(L) {
  const ant = [...S.a].reverse().find(a => !a.man), n = S.a.filter(a => !a.man).length + 1;
  return {u: uid(), n: 'R' + n, H: ant ? ant.H : 2500, L, P: ant ? ant.P : 600, qt: 1, s: ['p', 'p'], m: sugere(L || 1000), px: [], aj: {}, vs: {}, st: 0, ok: 0, txt: null, des: {...(ant ? ant.des : S.pag)}};
}
const LIM = {H: [500, 3200], L: [250, 9000], P: [150, 1200]};
function medida(a, k, v) {
  v = Math.round(v);
  if (!(v >= LIM[k][0] && v <= LIM[k][1])) { aviso(`Tem de ficar entre ${LIM[k][0]} e ${LIM[k][1]}.`); return false; }
  const g = a[k]; a[k] = v;
  if (k === 'L' && (!a.ok || !g)) a.m = sugere(v);
  if (larguras(a).some(w => !(w.w >= 150))) { a[k] = g; aviso('Os módulos não cabem nessa largura.'); return false; }
  a.m.forEach(m => { if (m.hm >= a.H) m.hm = null; if (m.pm >= a.P) m.pm = null; });
  return true;
}
function medMod(a, i, k, v) {
  v = Math.round(v); sel = i;
  if (k === 'w') {
    const g = JSON.stringify(a.m);
    a.m[i].fx = v;
    if (!a.m.some(m => !m.fx)) { const j = i + 1 < a.m.length ? i + 1 : i - 1; if (j < 0) { a.m = JSON.parse(g); aviso('Com um só módulo, a largura é a do roupeiro.'); return tela(); } a.m[j].fx = null; }
    if (larguras(a).some(w => !(w.w >= 150))) { a.m = JSON.parse(g); aviso('Os módulos não cabem nessa largura.'); }
  } else {
    const mx = k === 'hm' ? a.H : a.P, mn = k === 'hm' ? 400 : 150;
    if (v >= mn && v <= mx) a.m[i][k] = v === mx ? null : v; else aviso(`Tem de ficar entre ${mn} e ${mx}.`);
  }
  mexe(a);
}
function trocaModulo(a, i, id) {
  const m = a.m[i];
  limpaAj(a, m.u); m.id = id; m.u = uid();
  a.px.forEach(p => { if (p.mod === a.mudou) p.mod = m.u; });
  mexe(a);
}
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

/* ---------- etiquetas do 3D ---------- */
function etiquetas() {
  const c = $('#tg');
  if (!c || c.contains(document.activeElement)) return;
  const a = S.a[S.i]; let h = '';
  if (a.st < 2 && S.v === 'p') [[`L ${a.L}`, proj(a.L / 2, 0, a.P)], [`H ${a.H}`, proj(0, a.H / 2, a.P)], [`P ${a.P}`, proj(a.L, 0, a.P / 2)]].forEach(([t, p]) => h += `<span class="tg" style="left:${p[0]}px;top:${Math.min(p[1] + 4, cv.clientHeight - 24)}px">${t}</span>`);
  else {
    let x = 0;
    larguras(a).forEach((w, i) => {
      const m = a.m[i], p = proj(x + w.w / 2, 0, a.P + 20);
      h += `<span class="tg ed ${i === sel && S.v === 'p' && a.st < 4 ? 'on' : ''}" style="left:${p[0]}px;top:${Math.min(p[1] + 6, cv.clientHeight - 76)}px">${[['L', w.w, 'w'], ['H', m.hm || a.H, 'hm'], ['P', m.pm || a.P, 'pm']].map(([t, v, k]) => `<label title="${t} do módulo ${i + 1}, em mm">${t}<input type="number" ${a.criado ? 'disabled' : ''} data-e="${k}" data-i="${i}" value="${Math.round(v)}"></label>`).join('')}</span>`;
      x += w.w;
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
  return `<div class="r" style="justify-content:space-between;flex-wrap:nowrap"><select id="df" title="Ficheiro do desenho, na pasta do orçamento" style="min-width:0;flex:1">${DES.map((f, i) => `<option value="${i}">${esc(f.nome)}</option>`).join('')}</select><span class="qt"><button id="d-" title="Página anterior">‹</button><span id="dn" class="mu" style="white-space:nowrap"></span><button id="d+" title="Página seguinte">›</button></span><button id="dt" title="Ver a página inteira">Inteira</button></div><div class="dz" id="dz"></div><p class="mu" style="margin-top:6px">Roda do rato para aproximar, arraste para mover. Cada artigo guarda o seu sítio no desenho.</p>`;
}
function ligaDesenho(v) {
  if (!DES || !DES.length) return;
  if (!DES[v.f]) { v.f = 0; v.p = 0; }
  const z = $('#dz'), f = DES[v.f], im = new Image();
  const poe = () => { const k = z.clientWidth / im.naturalWidth * (v.z || 1); im.style.transform = `translate(${(v.x || 0) * z.clientWidth}px,${(v.y || 0) * z.clientWidth}px) scale(${k})`; };
  const vai = n => { const t = []; DES.forEach((f, i) => { for (let p = 0; p < f.paginas; p++) t.push([i, p]); }); const i = t.findIndex(q => q[0] === v.f && q[1] === v.p) + n; if (t[i]) { [v.f, v.p] = t[i]; v.z = 1; v.x = v.y = 0; guarda(); ligaDesenho(v); } };
  $('#df').value = v.f; $('#dn').textContent = `${v.p + 1} de ${f.paginas}`;
  $('#df').onchange = e => { v.f = +e.target.value; v.p = 0; v.z = 1; v.x = v.y = 0; guarda(); ligaDesenho(v); };
  $('#d-').onclick = () => vai(-1); $('#d\\+').onclick = () => vai(1);
  $('#dt').onclick = () => { v.z = 1; v.x = v.y = 0; poe(); guarda(); };
  z.innerHTML = '<p class="mu" style="padding:12px">A abrir a página…</p>';
  imagem('pagina', {caminho: f.caminho, pagina: v.p}).then(src => {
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
  [t0, t1, t2][S.f]();
  scrollTo(0, y); if ($('.tl')) $('.tl').scrollTop = t; if ($('.pr')) $('.pr').scrollTop = g;
}
const vai = f => { S.f = f; S.hi = null; tela(); scrollTo(0, 0); guarda(); };

function t0() {
  const semVS = !Object.keys(D.vs).length, o = D.orcamento, r = S.a.filter(a => !a.man);
  $('#m').innerHTML = `<div class="g2"><section>${htmlDesenho()}</section><section><h1>${esc(o.codigo)} · ${esc(o.cliente)}</h1><p class="mu">${o.ref ? 'Pedido ' + esc(o.ref) : ''}</p>
 ${semVS ? `<div class="q"><p><b>Este orçamento ainda não tem materiais (ValueSet).</b> Escolha o modelo por onde começar. Fica gravado no orçamento, como no separador ValueSet.</p>${D.modelos.length ? `<div class="r"><select id="vm" title="Modelos de ValueSet do Martelo" style="flex:1;min-width:0">${D.modelos.map(m => `<option value="${m.id}">${esc(m.nome)}${m.preferido ? ' (o mais usado com este cliente)' : ''}</option>`).join('')}</select><button class="p" id="vi" title="Copiar os materiais deste modelo para o orçamento">Usar este modelo</button></div>` : '<p>Não há modelos. Crie o ValueSet no separador do orçamento.</p>'}</div>` : ''}
 <h2>Roupeiros do desenho</h2><p class="mu">Escreva as medidas que vê no desenho. O resto monta-se a seguir, um de cada vez.</p>
 <div class="sc"><table><tr><th>Artigo</th><th>Altura H</th><th>Largura L</th><th>Prof. P</th><th>Qt.</th><th></th></tr>
 ${r.map(a => `<tr data-u="${a.u}"><td><input data-k="n" value="${esc(a.n)}" title="Nome do artigo" style="width:90px"></td>${['H', 'L', 'P'].map(k => `<td><input type="number" data-k="${k}" value="${a[k] || ''}" title="Em milímetros" style="width:84px"></td>`).join('')}<td><input type="number" data-k="qt" value="${a.qt}" min="1" title="Quantidade" style="width:58px"></td><td><button data-k="x" title="Tirar ${esc(a.n)}">×</button></td></tr>`).join('')}
 </table></div><div class="r" style="margin-top:10px"><button id="na" title="Juntar mais um roupeiro">Juntar roupeiro</button>${r.length ? `<button class="p" id="go" ${semVS ? 'disabled' : ''} title="Montar os roupeiros passo a passo">Começar a montar</button>` : ''}</div>
 ${semVS ? '' : `<h2 style="margin-top:20px">Materiais e ferragens do orçamento</h2><p class="mu">Valem para todos os artigos. Depois pode mudar só num artigo ou só numa linha.</p>${tabVS('o')}`}</section></div>`;
  ligaDesenho(S.pag); ligaM(null);
  $('#na').onclick = () => { S.a.push(novoArtigo(null)); tela(); guarda(); const l = $$('[data-k=L]').pop(); if (l) l.focus(); };
  $$('[data-u] [data-k]').forEach(i => {
    const a = S.a.find(a => a.u === i.closest('[data-u]').dataset.u), k = i.dataset.k;
    if (a.criado) i.disabled = true;
    if (k === 'x') i.onclick = () => { S.a = S.a.filter(b => b !== a); S.i = 0; tela(); guarda(); };
    else i.onchange = () => { if (k === 'n') a.n = i.value.trim() || a.n; else if (k === 'qt') a.qt = Math.max(1, Math.round(+i.value) || 1); else if (!medida(a, k, +i.value)) i.value = a[k] || ''; guarda(); calcula(); };
  });
  if ($('#go')) $('#go').onclick = () => { const f = S.a.find(a => !a.man && !a.L); if (f) return aviso(`Falta a largura de ${f.n}.`); S.i = Math.max(0, S.a.findIndex(a => !a.man && !a.fim && !a.criado)); sel = 0; vai(1); calcula(); };
  if ($('#vi')) $('#vi').onclick = async e => { e.target.disabled = true; diz('A copiar os materiais do modelo…'); try { D = {...D, ...await pede('modelo', {id: +$('#vm').value})}; diz('Materiais copiados para o orçamento.'); tela(); calcula(); } catch (x) { aviso(x.message); e.target.disabled = false; } };
}

const GR = {rem: ['Remates', '#8B6F4E'], est: ['Estrutura', '#c9b797'], int: ['Interior', '#6f94ad'], por: ['Portas', '#7c9a78'], led: ['LED', '#d8b54a'], ex: ['Juntado', '#a97b7b']};
const grupo = l => l.u === 'rem' || l.u === 'led' ? l.u : /^p_/.test(l.u) ? 'ex' : /^PORTA_|^DOBRADICA|^PUXADOR/.test(l.cod) || /PORTA_/.test(l.pai || '') ? 'por' : /^COSTA|^LATERAL_(2011|2111)|^TETO_2(0|10)|^FUNDO(_2(0|2)|\[)|^PES/.test(l.cod) || /:(TETO_2(0|10)|FUNDO(_2(0|2)|\[))/.test(l.pai || '') ? 'est' : 'int';
function barra(a) {
  const c = {}, ls = linhasDe(a), t = ls.reduce((s, l) => s + (l.custo || 0), 0) || 1, p = precoDe(a);
  ls.forEach(l => { const g = grupo(l); c[g] = (c[g] || 0) + (l.custo || 0); });
  return `<div class="pb">${Object.keys(GR).filter(k => c[k]).map(k => `<i style="width:${c[k] / t * 100}%;background:${GR[k][1]}"></i>`).join('')}</div><div class="lg">${Object.keys(GR).filter(k => c[k]).map(k => `<span><b style="background:${GR[k][1]}"></b>${GR[k][0]} ${eur(c[k] / t * p)}</span>`).join('')}</div>`;
}
const htmlPreco = a => { const r = R[a.u] || {}; return `<div class="tot ${a.criado || atual(a) ? '' : 'calc'}">${eur(precoDe(a))}</div><div class="mu">${a.criado ? 'por unidade, já no Martelo' : atual(a) ? 'por unidade, pelo custeio do Martelo' : 'a calcular no Martelo…'}</div>${barra(a)}${r.erro && atual(a) ? `<div class="q"><p>O custeio não aceitou isto: ${esc(r.erro)}</p></div>` : ''}${(r.avisos || []).length ? `<div class="q"><p>${[...new Set(r.avisos)].slice(0, 4).map(esc).join('<br>')}</p></div>` : ''}`; };
function actualizaPreco() { const e = $('#pz'); if (e && S.f === 1) e.innerHTML = htmlPreco(S.a[S.i]); }

const cab = a => `<div class="arts"><button id="vp" title="Voltar ao desenho e às medidas">Pedido</button>${S.a.map((b, i) => b.man ? '' : `<button data-a="${i}" class="${b === a ? 'on' : ''} ${b.fim || b.criado ? 'ok' : ''}" title="Abrir ${esc(b.n)}"><b>${esc(b.n)}</b><small>${b.criado ? 'no Martelo' : b.fim ? eur(precoDe(b) * b.qt) : b.ok ? `passo ${b.ok + 1} de 6` : 'por montar'}</small></button>`).join('')}<button id="vr" title="Ver tudo e criar os itens no Martelo" ${S.a.every(b => b.fim || b.man || b.criado) ? 'class="p"' : ''}>Resumo</button></div>${a.criado ? `<div class="q v"><p><b>${esc(a.n)} já está no Martelo.</b> As alterações fazem-se agora no Custeio do Item.</p><button id="rc" title="Permite criar de novo este artigo, se o apagou no Martelo">Voltar a montar como artigo novo</button></div>` : ''}<div class="tb">${[['p', 'Montar por passos'], ['m', 'Materiais deste artigo'], ['l', 'Linhas de custeio']].map(([v, t]) => `<button data-v="${v}" class="${S.v === v ? 'on' : ''}">${t}</button>`).join('')}</div>`;
const v3 = a => `<div class="v3"><canvas id="c3" aria-label="Roupeiro em 3D"></canvas><div id="tg"></div><div class="bt">${nivel(a) >= 5 ? `<button id="ab" title="Abrir ou fechar as portas">${alvo ? 'Fechar portas' : 'Abrir portas'}</button>` : ''}<button id="fre" title="Ver de frente">Frente</button></div></div>`;
function liga3(a) {
  initGL($('#c3')); cena(caixas(a, nivel(a)), [a.L, a.H, a.P, 1]); rato(a);
  $$('[data-a]').forEach(b => b.onclick = () => { S.i = +b.dataset.a; sel = 0; S.hi = null; tela(); guarda(); calcula(); });
  $$('[data-v]').forEach(b => b.onclick = () => { S.v = b.dataset.v; S.hi = null; tela(); });
  $('#vp').onclick = () => vai(0); $('#vr').onclick = () => { alvo = aberta = 0; vai(2); };
  if ($('#ab')) $('#ab').onclick = () => { alvo = alvo ? 0 : 1; $('#ab').textContent = alvo ? 'Fechar portas' : 'Abrir portas'; anima(); };
  $('#fre').onclick = () => { cam = {y: 0, p: .04, z: 1}; pinta(); };
  if ($('#rc')) $('#rc').onclick = () => { delete a.criado; a.fim = false; mexe(a); };
  ligaM(a);
}

function t1() {
  let a = S.a[S.i];
  if (!a || a.man || !a.L) { S.i = S.a.findIndex(b => !b.man && b.L); a = S.a[S.i]; }
  if (!a) { S.f = 0; return t0(); }
  sel = Math.min(sel, a.m.length - 1);
  if (S.v !== 'p') return tM(a);
  const s = a.st;
  $('#m').innerHTML = cab(a) + `<div class="g"><section class="des">${htmlDesenho()}</section>
 <section><ol class="ps">${PASSOS.map((t, i) => `<li class="${i === s ? 'a' : i < a.ok ? 'f' : ''}"><button data-s="${i}" title="Passo ${i + 1}: ${t}" ${i > a.ok ? 'disabled' : ''}>${i + 1}. ${t}</button></li>`).join('')}</ol>${v3(a)}<p class="mu" style="margin-top:6px">Arraste para rodar, use a roda do rato para aproximar.${s >= 2 ? ' As medidas de cada módulo mudam-se aqui no desenho.' : ''}</p></section>
 <section ${a.criado ? 'inert' : ''}><div id="pz">${htmlPreco(a)}</div><h2>${s + 1}. ${PERGUNTAS[s]}</h2><div id="ct"></div><div class="r" style="margin-top:14px">${s ? '<button id="vt" title="Passo anterior">Voltar</button>' : ''}<button class="p" id="ok" title="Validar este passo">${s === 5 ? 'Está pronto' : 'Está certo, seguinte'}</button></div></section></div>`;
  ligaDesenho(a.des); [c0, c1, c2, c3, c4, c5][s](a); liga3(a);
  $$('[data-s]').forEach(b => b.onclick = () => { a.st = +b.dataset.s; tela(); });
  if ($('#vt')) $('#vt').onclick = () => { a.st--; tela(); };
  $('#ok').onclick = () => {
    a.ok = Math.max(a.ok, s + 1);
    if (s < 5) { a.st++; if (a.st === 4) { alvo = 0; aberta = 1; tela(); anima(); guarda(); return; } }
    else { a.fim = true; const n = S.a.findIndex(b => !b.man && !b.fim && !b.criado); if (n < 0) { alvo = aberta = 0; return vai(2); } S.i = n; sel = 0; }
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
  ct(['Esquerda', 'Direita'].map((t, i) => `<h3>${t}</h3><div class="r"><button data-l="${i}p" title="Encosta à parede" class="${a.s[i] === 'p' ? 's' : ''}">Parede</button><button data-l="${i}v" title="Leva lateral de acabamento" class="${a.s[i] === 'v' ? 's' : ''}">Lateral à vista</button></div>`).join('') + (D.remates ? '<p class="mu">Os remates, o rodapé e o remate de teto entram sozinhos, atrás das portas.</p>' : '<div class="q"><p>Não encontrei o módulo de remates na biblioteca. Os remates ficam de fora.</p></div>'));
  $$('[data-l]').forEach(b => b.onclick = () => { a.s[b.dataset.l[0]] = b.dataset.l[1]; mexe(a); });
}
const modOpc = id => { const g = {}; D.modulos.filter(m => m.corpos < 2 && (m.portas || m.prateleiras || m.gavetas) && !m.remates && !m.led).forEach(m => (g[m.grupo] = g[m.grupo] || []).push(m)); return Object.keys(g).sort((x, y) => /ABRIR/.test(y) - /ABRIR/.test(x)).map(k => `<optgroup label="${esc(k.replace(/_/g, ' '))}">${g[k].map(m => `<option value="${m.id}" ${m.id === id ? 'selected' : ''}>${esc(m.nome)}</option>`).join('')}</optgroup>`).join(''); };
function c2(a) {
  const W = larguras(a);
  ct(W.map((w, i) => { const m = a.m[i]; return `<div class="md" data-i="${i}"><b>${i + 1}</b><select class="full" data-x="id" title="Módulo da biblioteca">${modOpc(m.id)}</select><span></span>${[['w', 'Largura LM', w.w], ['hm', 'Altura HM', m.hm || a.H], ['pm', 'Prof. PM', m.pm || a.P]].map(([k, t, v]) => `<label>${t}<input type="number" data-x="${k}" title="Em milímetros" value="${Math.round(v)}"></label>`).join('')}<button data-x="t" title="Tirar o módulo ${i + 1}" ${W.length < 2 ? 'disabled' : ''}>×</button><code>LM = ${w.f}</code></div>`; }).join('') + '<div class="r" style="margin-top:8px"><button id="mj" title="Juntar mais um módulo ao lado">Juntar módulo</button><button id="mr" title="Largura proporcional ao número de portas">Repartir pelas portas</button></div>');
  $$('.md').forEach(d => { const i = +d.dataset.i, q = x => d.querySelector(`[data-x=${x}]`); q('id').onchange = e => { sel = i; trocaModulo(a, i, +e.target.value); };['w', 'hm', 'pm'].forEach(k => q(k).onchange = e => medMod(a, i, k, +e.target.value)); q('t').onclick = () => { const m = a.m[i]; limpaAj(a, m.u); a.px = a.px.filter(p => p.mod !== m.u); a.m.splice(i, 1); if (!a.m.some(m => !m.fx)) a.m[0].fx = null; sel = 0; mexe(a); }; });
  $('#mj').onclick = () => { if (a.L / (a.m.length + 1) < 200) return aviso('Não cabe mais nenhum módulo.'); a.m.push({...a.m[a.m.length - 1], u: uid()}); a.m.forEach(m => m.fx = null); sel = a.m.length - 1; mexe(a); };
  $('#mr').onclick = () => { a.m.forEach(m => m.fx = null); mexe(a); };
}

/* interior: módulo da biblioteca + peças desse módulo + o que se juntar */
const qtd = l => `<span class="qt"><button data-q="${esc(l.k)}" data-d="-1" title="Menos">−</button><input type="number" min="0" step="any" data-qv="${esc(l.k)}" value="${l.qu}" title="Quantidade"><button data-q="${esc(l.k)}" data-d="1" title="Mais">+</button></span>`;
function htmlPecas(a, ls, todas, extra = () => '') {
  return ls.map(l => {
    const fs = l.ref ? [l] : todas.filter(f => f.pai === l.k && f.ref && f.qt);
    return `<div class="pc"><div class="l"><span>${esc(l.nome)}</span><span class="r" style="margin:0;flex-wrap:nowrap">${qtd(l)}<button data-fx="${esc(l.k)}" title="Tirar esta peça">×</button></span></div>${extra(l)}<div class="ch">${fs.map(f => `<button data-mud="${esc([f.k, f.vs || '', 'l'].join('|'))}" title="Trocar: ${esc(f.nome)}">${esc(f.mat || f.ref)}</button>`).join('')}</div></div>`;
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
  const mods = D.modulos.filter(x => x.roupeiro && x.corpos < 2 && (x.prateleiras || x.gavetas) && !x.remates && !/CORRER/.test(x.grupo + x.codigo)).sort((x, y) => (y.portas === portasDe(m)) - (x.portas === portasDe(m)));
  const COMP = [['L', 'toda a largura'], ['L/2', 'metade da largura'], ['L/3', 'um terço da largura'], ['H-200', 'ao alto, na lateral'], ['(H-200)/2', 'ao alto, até meio']];
  const onde = l => /^CALHA_LED|^FITA_LED/.test(l.cod) ? `<div class="r" style="margin:4px 0 0"><label>Onde <select data-cp="${esc(l.k)}" title="Posição e comprimento da calha">${COMP.concat(COMP.some(c => c[0] === l.comp) ? [] : [[l.comp, `${Math.round(l.c || 0)} mm (${l.comp || ''})`]]).map(([v, t]) => `<option value="${esc(v)}" ${v === l.comp ? 'selected' : ''}>${esc(t)}</option>`).join('')}</select></label></div>` : '';
  ct(`<div class="r">${a.m.map((_, i) => `<button data-m="${i}" class="${i === sel ? 's' : ''}" title="Ver o módulo ${i + 1}">Módulo ${i + 1}</button>`).join('')}</div>
 <details ${S.bib === false ? '' : 'open'} id="bm"><summary>Módulos da biblioteca</summary><div class="pr">${mods.map(x => `<button data-p="${x.id}" class="${x.id === m.id ? 'on' : ''}" title="${esc(x.nome)}">${x.imagem ? `<img data-im="${x.id}" alt="">` : ''}${esc(x.nome.replace(/^MODULOS? /i, ''))}</button>`).join('')}</div></details>
 <h3>Dentro do módulo ${sel + 1}</h3>${ls.length ? htmlPecas(a, ls, todas) : `<p class="mu">${atual(a) ? 'Este módulo não tem peças interiores.' : 'A carregar as peças…'}</p>`}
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
  if ($('#lt')) $('#lt').onclick = () => { a.led = false; limpaAj(a, 'led'); a.px = a.px.filter(p => p.mod !== 'led'); mexe(a); };
  if ($('#lj')) $('#lj').onclick = () => biblioteca(a, 'led', 'ILUMINACAO');
}
function c4(a) {
  ct(['MATERIAL_PORTAS', 'FERRAGEM_PUXADOR', 'FERRAGEM_DOBRADICA'].map(k => `<div class="r" style="justify-content:space-between;flex-wrap:nowrap;border-top:1px solid var(--ba);padding-top:8px"><span><b>${esc((D.vs[k] || {nome: k}).nome)}</b>${a.vs[k] ? ' <span class="o">deste artigo</span>' : ''}<br><span class="mu">${esc(nomeVS(a, k))}</span></span>${botM('', k, 'a')}</div>`).join('') + '<p class="mu">As portas ocupam a altura toda, com 10 mm de folga em cima e em baixo.</p>');
}
function c5(a) {
  ct(`<textarea id="tx" aria-label="Descrição do artigo" title="Descrição que vai para a folha do cliente">${esc(texto(a))}</textarea><p class="mu">Escrito a partir do que validou. Pode alterar.</p>${a.txt != null ? '<button id="rt" title="Deitar fora as suas alterações ao texto">Voltar ao texto automático</button>' : ''}`);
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
  Object.keys(D.vs).filter(k => S.todos || usados.has(k)).sort((x, y) => Object.keys(T).indexOf(D.vs[x].tipo) - Object.keys(T).indexOf(D.vs[y].tipo)).forEach(k => {
    const v = D.vs[k]; if (!T[v.tipo]) return;
    if (v.tipo !== g) { g = v.tipo; h += `<tr class="gr"><td colspan="3">${T[g]}</td></tr>`; }
    const c = s === 'a' && a.vs[k] || S.vs[k] || v.ops[0] || {}, meu = s === 'a' ? a.vs[k] : S.vs[k];
    h += `<tr><td>${esc(v.nome)}${meu ? ` <span class="o">${s === 'a' ? 'deste artigo' : 'mudado'}</span>` : ''}</td><td>${esc(c.nome || 'por escolher')}<small>${esc(c.ref || '')}${c.preco != null ? ` · ${eur(c.preco)}/${un(c.un)}` : ''}</small></td><td class="n">${meu ? `<button data-vol="${k}|${s}" title="Voltar ao que estava">Repor</button> ` : ''}${botM('', k, s)}</td></tr>`;
  });
  return `<div class="tl"><table>${h}</table></div><div class="r" style="margin-top:6px"><button id="vt2" title="Mostrar também os materiais que este orçamento não usa">${S.todos ? 'Ver só os usados' : 'Ver todos'}</button></div>`;
}
function ligaM(a) {
  $$('[data-mud]').forEach(b => b.onclick = e => { e.stopPropagation(); const p = b.dataset.mud.split('|'); mudar(a, p[0], p[1], p[2]); });
  $$('[data-vol]').forEach(b => b.onclick = () => { const [k, s] = b.dataset.vol.split('|'); delete (s === 'a' ? a.vs : S.vs)[k]; mexe(a); });
  if ($('#vt2')) $('#vt2').onclick = () => { S.todos = !S.todos; tela(); };
}
const med = l => l.c && l.l ? `${Math.round(l.c)} × ${Math.round(l.l)}` : l.c ? `${Math.round(l.c)}` : '';
function tM(a) {
  let h;
  if (S.v === 'm') h = `<p class="mu">O que mudar aqui vale só para ${esc(a.n)}. O resto vem do orçamento.</p>` + tabVS('a', a);
  else {
    const ls = linhasDe(a), nome = l => l.u === 'rem' ? 'Remates' : l.u === 'led' ? 'Iluminação LED' : (i => i >= 0 ? `Módulo ${i + 1}` : 'Juntado')(a.m.findIndex(m => m.u === l.u || a.px.some(p => p.u === l.u && p.mod === m.u)));
    let g = null, t = ''; const fundo = l => { let n = 0; while (l && l.pai) { n++; l = ls.find(x => x.k === l.pai); } return Math.min(n, 2); };
    ls.filter(l => l.tipo !== 'DIVISAO_INDEPENDENTE').forEach(l => {
      const n = nome(l), aj = a.aj[l.k];
      if (n !== g) { g = n; t += `<tr class="gr"><td colspan="3">${n}</td><td></td><td class="n">${eur(ls.filter(q => nome(q) === n).reduce((s, q) => s + (q.custo || 0), 0))}</td><td></td></tr>`; }
      t += `<tr data-h="${esc(l.k)}" class="f${fundo(l)} ${S.hi === l.k ? 'hi' : ''}"><td>${esc(l.nome)}${l.mat ? `<small>${esc(l.mat)} · ${esc(l.ref)}</small>` : ''}${aj ? ' <span class="o l">mudado nesta linha</span>' : ''}</td><td class="n">${med(l)}</td><td class="n"><input type="number" min="0" step="any" data-qv="${esc(l.k)}" value="${l.qu}" title="Quantidade" style="width:58px;min-height:28px"></td><td class="n">${l.preco != null ? `${eur(l.preco)}<small>${un(l.un)}</small>` : ''}</td><td class="n">${l.tipo === 'PECA_COMPOSTA' ? '' : eur(l.custo)}</td><td class="n">${aj ? `<button data-vl="${esc(l.k)}" title="Voltar ao que estava">Repor</button> ` : ''}${l.ref ? botM(l.k, l.vs, 'l') : ''} <button data-fx="${esc(l.k)}" title="Tirar esta linha">×</button></td></tr>`;
    });
    const fora = Object.keys(a.aj).filter(k => a.aj[k].fora);
    h = `<div class="tl"><table><tr><th>Peça e material</th><th class="n">Medidas</th><th class="n">Qt.</th><th class="n">Preço</th><th class="n">Custo</th><th></th></tr>${t}</table></div><div class="r" style="margin-top:10px"><button id="jb" title="Juntar uma peça da biblioteca ao roupeiro">Juntar da biblioteca</button><button id="jm" title="Juntar uma ferragem das Matérias-Primas">Juntar das Matérias-Primas</button>${fora.length ? `<button id="rf" title="Voltar a pôr as linhas tiradas">Repor ${fora.length} tirada${fora.length > 1 ? 's' : ''}</button>` : ''}<span class="mu">Clique numa linha para a ver no desenho.</span></div>`;
  }
  $('#m').innerHTML = cab(a) + `<div class="g2" style="grid-template-columns:minmax(0,1fr) minmax(0,1.35fr)"><section>${v3(a)}<div id="pz" style="margin-top:12px">${htmlPreco(a)}</div></section><section ${a.criado ? 'inert' : ''}>${h}</section></div>`;
  liga3(a); ligaPecas(a, linhasDe(a));
  $$('[data-h]').forEach(r => r.onclick = e => { if (e.target.closest('input,button')) return; S.hi = S.hi === r.dataset.h ? null : r.dataset.h; if (S.hi) alvo = aberta = /PORTA|PUXADOR|REMATE|RODA|ACAB/.test(S.hi) ? 0 : 1; tela(); });
  $$('[data-vl]').forEach(b => b.onclick = () => { delete a.aj[b.dataset.vl]; mexe(a); });
  const alvoU = () => a.m[sel].u;
  if ($('#jb')) { $('#jb').onclick = () => biblioteca(a, alvoU()); $('#jm').onclick = () => mudar(a, null, '', 'x', alvoU()); }
  if ($('#rf')) $('#rf').onclick = () => { for (const k in a.aj) if (a.aj[k].fora) delete a.aj[k]; mexe(a); };
}

/* ---------- escolher material (opções do ValueSet ou Matérias-Primas) ---------- */
function mudar(a, id, k, esc0, mod) {
  const d = $('#dl'), novo = esc0 === 'x', l = id ? linhasDe(a).find(l => l.k === id) : null, vs = D.vs[k] || {nome: l ? l.nome : '', tipo: '', ops: []};
  const at = novo ? {} : l ? {ref: l.ref, nome: l.mat, un: l.un, preco: l.preco} : (esc0 === 'a' && a.vs[k]) || S.vs[k] || vs.ops[0] || {};
  const placa = !novo && (at.un || '').toUpperCase().startsWith('M2'), so = !k;
  let es = esc0;
  const iguais = k && placa ? Object.keys(D.vs).filter(q => q !== k && D.vs[q].tipo === 'MATERIAL' && ((a && a.vs[q]) || S.vs[q] || D.vs[q].ops[0] || {}).ref === at.ref && VS_BASE.includes(q) && aVista(q) === aVista(k)) : [];
  const aplica = c => {
    const e = {op: c.op || null, ref: c.ref, nome: c.nome, preco: c.preco, un: c.un};
    d.close();
    if (novo) { a.px.push({u: 'p_' + uid(), mod, ref: c.ref, qt: 1}); return mexe(a); }
    if (es === 'l') return ajusta(a, l, {op: e.op, ref: e.ref});
    const ks = [k, ...($('#tds') && $('#tds').checked ? iguais : [])];
    ks.forEach(q => { const x = q === k ? e : {...e, op: null}; if (es === 'a') a.vs[q] = x; else { S.vs[q] = x; if (a) delete a.vs[q]; } });
    if (l && a.aj[id]) { delete a.aj[id].ref; delete a.aj[id].op; if (!Object.keys(a.aj[id]).length) delete a.aj[id]; }
    if (!a) S.a.forEach(b => { b.fim = b.fim && b.fim; });
    mexe(a);
  };
  let lista = [];
  const op = (c, i) => `<button class="op ${c.ref && c.ref === at.ref ? 'on' : ''}" data-r="${i}"><span>${esc(c.nome)}<br><small>${esc(c.ref || '')}</small></span><span class="n">${c.preco != null ? `${eur(c.preco)}/${un(c.un)}` : ''}</span></button>`;
  const pinta2 = mp => { lista = [...(novo ? [] : vs.ops), ...mp]; const n = novo ? 0 : vs.ops.length; $('#ops').innerHTML = lista.slice(0, n).map(op).join('') || (novo ? '' : '<p class="mu">Sem opções no ValueSet.</p>'); $('#prs').innerHTML = mp.map((c, i) => op(c, i + n)).join('') || ($('#pq').value.trim() ? '<p class="mu">Nada encontrado nas Matérias-Primas.</p>' : ''); d.querySelectorAll('[data-r]').forEach(b => b.onclick = () => aplica(lista[b.dataset.r])); };
  d.innerHTML = `<div class="r" style="justify-content:space-between"><h2 style="margin:0">${novo ? 'Juntar das Matérias-Primas' : esc(l ? l.nome : vs.nome)}</h2><button id="dx" title="Fechar sem mudar">Fechar</button></div>${novo ? '<p class="mu">Ferragens e acessórios. Para uma placa, junte uma peça da biblioteca e mude-lhe o material.</p>' : `<div class="r" role="radiogroup" aria-label="Onde mudar"><span class="mu">Mudar em:</span>${[['l', 'só nesta linha'], ['a', 'todo este artigo'], ['o', 'todo o orçamento']].filter(o => (o[0] !== 'l' || id) && (o[0] !== 'a' || a) && (o[0] === 'l' || !so)).map(([v, t]) => `<label style="color:inherit"><input type="radio" name="es" value="${v}" ${v === es ? 'checked' : ''}> ${t}</label>`).join('')}</div>${iguais.length ? `<label class="r" id="lt2"><input type="checkbox" id="tds" checked> Mudar também as outras peças com este material (${iguais.map(q => esc(D.vs[q].nome.replace('Material ', '').toLowerCase())).join(', ')})</label>` : ''}<h3>Opções do ValueSet</h3>`}<div id="ops"></div><h3>Procurar nas Matérias-Primas</h3><input id="pq" type="search" style="width:100%;margin-bottom:8px" placeholder="${novo ? 'ex.: calha led, porta calças' : placa ? 'ex.: egger, carvalho, branco 19' : 'ex.: blum, preto'}" title="Escreva uma ou mais palavras"><div id="prs"></div>`;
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
function t2() {
  const rs = roupeiros(), falta = rs.filter(a => !a.fim && !a.criado).map(a => a.n), man = S.a.filter(a => a.man), porCriar = S.a.filter(a => !a.criado);
  const pronto = porCriar.length && porCriar.every(a => a.man ? a.n && a.pm : atual(a) && !R[a.u].erro);
  $('#m').innerHTML = `<div class="arts"><button id="vm" title="Voltar aos roupeiros">Voltar aos roupeiros</button></div>${rs.length ? `<div class="v3" style="height:min(340px,42vh)"><canvas id="c3" aria-label="Todos os roupeiros em 3D"></canvas><div class="bt"><button id="ab" title="Abrir ou fechar as portas">${alvo ? 'Fechar portas' : 'Abrir portas'}</button></div></div>` : ''}
 <div class="g2" style="margin-top:18px"><section><h2>Orçamento ${esc(D.orcamento.codigo)}</h2>${falta.length ? `<div class="q"><p>Por validar: ${falta.map(esc).join(', ')}. Estes levam a proposta inicial.</p></div>` : ''}
 <table><tr><th>Artigo</th><th>H × L × P</th><th class="n">Qt.</th><th class="n">Preço unit.</th><th class="n">Total</th></tr>${rs.map(a => `<tr><td>${esc(a.n)}<small>${a.criado ? 'já no Martelo' : R[a.u] && R[a.u].erro ? '<span class="ap">' + esc(R[a.u].erro) + '</span>' : atual(a) ? '' : 'a calcular…'}</small></td><td>${a.H} × ${a.L} × ${a.P}</td><td class="n">${a.qt}</td><td class="n">${eur(precoDe(a))}</td><td class="n">${eur(precoDe(a) * a.qt)}</td></tr>`).join('')}
 ${man.map(a => `<tr data-u="${a.u}"><td colspan="2"><input data-c="n" ${a.criado ? 'disabled' : ''} value="${esc(a.n)}" placeholder="descrição, ex.: porta WC 45 mm" title="Descrição do artigo" style="width:100%"></td><td class="n"><input type="number" min="0" data-c="qt" ${a.criado ? 'disabled' : ''} value="${a.qt}" title="Quantidade (0 tira o artigo)" style="width:58px"></td><td class="n"><input type="number" min="0" step="any" data-c="pm" ${a.criado ? 'disabled' : ''} value="${a.pm ?? ''}" placeholder="preço" title="Preço unitário, em euros" style="width:92px"></td><td class="n">${a.pm ? eur(a.pm * a.qt) : '<span class="ap">falta o preço</span>'}</td></tr>`).join('')}</table>
 <div class="r" style="margin-top:10px"><button id="nm" title="Para casos raros, como uma porta de WC à face">Juntar artigo com preço à mão</button></div></section>
 <section><div class="tot">${eur(total())}</div><p class="mu">Preço do custeio do Martelo, com as margens deste orçamento.</p>${porCriar.length ? `<h2 style="margin-top:16px">Criar no Martelo</h2><p>Entra${porCriar.length > 1 ? 'm' : ''} ${porCriar.length} ite${porCriar.length > 1 ? 'ns' : 'm'} no orçamento, com medidas, descrição, materiais e linhas de custeio. Os itens que já lá estão não mudam.${Object.keys(S.vs).length ? ' Os materiais que mudou em «todo o orçamento» passam para o ValueSet do orçamento.' : ''}</p><button class="p" id="cr" title="Criar os itens neste orçamento" ${pronto && !aCriar ? '' : 'disabled'}>${aCriar ? 'A criar…' : `Criar ${porCriar.length} ite${porCriar.length > 1 ? 'ns' : 'm'} no Martelo`}</button>${pronto || aCriar ? '' : '<p class="mu" style="margin-top:6px">Espere pelo cálculo, ou complete o que falta na tabela.</p>'}` : S.a.length ? '<div class="q v"><p><b>Está tudo no Martelo.</b> Feche esta janela para ver os itens. Cada um abre no Custeio do Item e pode ser alterado.</p></div><button class="p" id="fe" title="Fechar e ver os itens do orçamento">Ver os itens</button>' : ''}</section></div>`;
  if (rs.length) {
    initGL($('#c3'));
    const lt = rs.reduce((s, a) => s + a.L + 450, -450), hm = Math.max(...rs.map(a => a.H));
    cam = {y: -.04, p: .1, z: 1.05}; cena(todos(), [lt, hm, 600, 0]); rato(null);
    $('#ab').onclick = () => { alvo = alvo ? 0 : 1; $('#ab').textContent = alvo ? 'Fechar portas' : 'Abrir portas'; anima(); };
  }
  $('#vm').onclick = () => { cam = {y: -.5, p: .22, z: 1}; vai(1); };
  $('#nm').onclick = () => { S.a.push({u: uid(), man: true, n: '', qt: 1, pm: null, vs: {}, aj: {}, px: [], m: [], s: []}); tela(); guarda(); };
  $$('[data-u] [data-c]').forEach(i => i.onchange = () => { const a = S.a.find(a => a.u === i.closest('[data-u]').dataset.u), c = i.dataset.c; if (c === 'n') a.n = i.value.trim(); else if (c === 'pm') a.pm = i.value === '' ? null : Math.max(0, +i.value); else if (+i.value > 0) a.qt = +i.value; else S.a = S.a.filter(b => b !== a); tela(); guarda(); });
  if ($('#cr')) $('#cr').onclick = cria;
  if ($('#fe')) $('#fe').onclick = () => B.fechar();
}
async function cria() {
  if (aCriar) return;
  aCriar = true; tela();
  try {
    if (Object.keys(S.vs).length) { D.vs = await pede('valueset', S.vs); S.vs = {}; }
    for (const a of S.a.filter(a => !a.criado)) {
      diz(`A criar ${a.n}…`);
      const r = await pede('criar', {...pedido(a), descricao: a.man ? a.n : texto(a)});
      a.criado = {id: r.item_id, preco: r.preco}; a.fim = true;
      await pede('guardar', S);
    }
    diz('Itens criados no orçamento.');
  } catch (e) { diz('Parou: ' + e.message); aviso('Não foi possível criar tudo: ' + e.message); }
  aCriar = false; tela(); guarda();
}

addEventListener('resize', () => pinta());
if (window.qt && window.QWebChannel) new QWebChannel(qt.webChannelTransport, c => { B = c.objects.martelo; B.resposta.connect(resposta); iniciar(); });
