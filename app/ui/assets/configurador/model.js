// GERADO por LE_CLAUDE\...\SIMULADOR_3D\construir_martelo.py — não editar aqui: a fonte é o simulador.
"use strict";
// Motor «volume + peças» (v3).
// Um artigo é um volume geral L × H × P. As peças da ESTRUTURA (laterais, teto, fundo, costas, rodapé, pés, rodateto,
// remates, portas, gavetas exteriores, recortes, painéis livres) e as do INTERIOR (dentro das zonas) vêm todas do
// catálogo `catalogo_pecas.json`: medidas por fórmula (variáveis do Martelo), material pelo ValueSet em 3 níveis,
// orlas por código [C1 C2 L1 L2], ferragens por regra, uniões e recuos/aumentos nas 4 arestas.
// O interior é uma árvore de zonas com divisão linear ao estilo do imos («1:1», «500mm:1», «3{1}») na vertical,
// na horizontal ou em profundidade, com divisor em peça ou virtual. Uma zona pode levar um artigo da biblioteca
// lá dentro (sub-artigo), que toma as medidas da zona.
// Unidades: mm. X ao longo da parede, Y para cima, Z para a frente (coordenadas locais do artigo, antes de rodar).

const Model = (() => {
  const CAT = window.CATALOGO_PECAS, T = CAT.tipos, MP = window.MATERIAS_PRIMAS, PROD = window.MARTELO_CATALOGO.production;
  const F = Formulas; // «const» global (não fica em window)
  const FRONT = new Set(["portas", "portas_correr", "gavetas_ext"]);

  let _n = Date.now() % 100000;
  const uid = p => (p || "n") + (++_n).toString(36);
  const clone = o => JSON.parse(JSON.stringify(o));
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const leaf = (items = []) => ({id: uid("v"), items});

  // ---------- Matérias-Primas ----------
  const isBoard = r => MP[r] && (MP[r].fam === "PLACAS" || MP[r].un === "M2" && MP[r].esp >= 6 && /^PLC/.test(r));
  const esp = r => (MP[r] && MP[r].esp) || 19;
  const WOOD = {CARVALHO: "#b98a5c", NOGUEIRA: "#7a5538", CEREJEIRA: "#a0603d", PINHO: "#d4b07e", "BÉTULA": "#dcc39a", FAIA: "#d6ad80", FREIXO: "#d9c19c", MOGNO: "#8a4b32", KAMBALA: "#9b6a3c", EUCALIPTO: "#b98b62", MAPLE: "#e0c9a0"};
  const _dec = {};
  function decor(ref) {
    if (_dec[ref]) return _dec[ref];
    const m = MP[ref] || {}, s = ((m.cor || "") + " " + (m.d || "")).toUpperCase();
    let c = "#d6cfc4", g = "plain";
    const w = Object.keys(WOOD).find(k => s.includes(k));
    if (w) { c = WOOD[w]; g = "wood"; }
    else if (s.includes("LINHO") || s.includes("PALHA")) { c = "#c6b69d"; g = "linen"; }
    else if (s.includes("ANTRACITE") || s.includes("ESCURO") || s.includes("GRAFITE")) c = "#5d5d59";
    else if (s.includes("CINZA")) c = "#c3c0b8";
    else if (s.includes("BEGE")) c = "#d9cbb0";
    else if (s.includes("NUDE")) c = "#dbc5b2";
    else if (s.includes("BRANC")) c = "#efece6";
    return (_dec[ref] = {c, g, n: m.d ? m.d.replace(/\s+/g, " ").replace(/^(AGL|MDF)\s+(MR\s+)?(MLM|FOL ALD\.|TERM)?\s*/, "") : ref});
  }
  const BOARDS = ["PLC0035", "PLC0056", "PLC0043", "PLC0029", "PLC0032", "PLC0020", "PLC0130", "PLC0049"];
  const boardsAll = () => Object.keys(MP).filter(r => MP[r].fam === "PLACAS" && MP[r].preco > 0 && MP[r].esp);
  const mpByTipo = tipo => Object.keys(MP).filter(r => tipo === "PLACAS" ? MP[r].fam === "PLACAS" : MP[r].tipo === tipo);

  // ---------- Instâncias ----------
  function defaults(tipo) { const o = {}; for (const [k, d] of Object.entries((T[tipo] || {}).params || {})) o[k] = d.def; return o; }
  const inst = (tipo, p = {}) => ({id: uid("e"), tipo, p: {...defaults(tipo), ...p}, mat: null, adj: {}, ferr: {}});
  const item = (tipo, y, p = {}) => ({id: uid("p"), tipo, y, p: {...defaults(tipo), ...p}, mat: null, adj: {}, ferr: {}});
  function itemH(it) { const t = T[it.tipo]; return (it.p && it.p.alt) || t.h || 19; }

  function caixa(o = {}) {
    const E = [inst("lateral", {lado: "E"}), inst("lateral", {lado: "D"}), inst("teto"), inst("fundo"), inst("costas")];
    if (o.pes) E.push(inst("pes", {alt: o.pes})); else if (o.rod !== 0) E.push(inst("rodape", {alt: o.rod || 75}));
    if (o.gav) E.push(inst("gavetas_ext", {n: o.gav, alt: o.gavAlt || 190}));
    if (o.portas) E.push(inst("portas", {n: o.portas, dist: o.dist || "iguais", dob: o.dob || "E"}));
    if (o.correr) E.push(inst("portas_correr", {n: o.correr}));
    if (o.rodateto) E.push(inst("rodateto", {alt: o.rodateto}));
    return E;
  }
  function artigo(o) {
    return Object.assign({id: uid("m"), name: "Artigo", x: 0, z: 0, rot: 0, elev: 0, w: 1000, h: 2600, d: 600, qty: 1, vs: {}, lacagem: "", estrutura: [], root: leaf([]), avulsas: [], note: ""}, o);
  }

  // ---------- Divisão linear (estilo imos) ----------
  // «1:1» partes iguais · «500mm:1» 500 mm fixos + o resto · «1:2» proporções · «3{1}», «3*{1}» ou «3*1» repetições.
  const ZERO = 0.01; // medida guardada para uma zona «0» (encostada)
  function parseDiv(expr) {
    let s = String(expr || "").replace(/\s+/g, "").toLowerCase(); if (!s) return null;
    for (let g = 0; g < 6 && s.includes("{"); g++) s = s.replace(/(\d+)\*?\{([^{}]*)\}/g, (_, n, body) => Array(clamp(+n, 1, 24)).fill(body).join(":"));
    s = s.replace(/(^|:)(\d+)\*(\d+(?:[.,]\d+)?(?:mm)?)/g, (_, a, n, tok) => a + Array(clamp(+n, 1, 24)).fill(tok).join(":"));
    const out = [];
    for (const tk of s.split(":")) {
      const m = tk.match(/^(\d+(?:[.,]\d+)?)(mm)?$/); if (!m) return null;
      const v = parseFloat(m[1].replace(",", ".")); if (!(v >= 0)) return null;
      // «0» = zona sem medida: o divisor (prateleira, divisória) fica encostado a esse lado, sem folga
      out.push(v === 0 ? {mm: ZERO} : m[2] ? {mm: v} : {r: v});
    }
    return out.length >= 2 && out.length <= 24 && out.some(t => t.r) ? out : null;
  }
  const divExpr = node => node.kids.map((_, i) => node.sizes[i] ? (node.sizes[i] < 0.5 ? "0" : Math.round(node.sizes[i] * 10) / 10 + "mm") : String((node.ratio || [])[i] || 1)).join(":");
  function divide(m, leafId, dir, expr, virt) {
    const parts = parseDiv(expr), f = findNode(m, leafId); if (!parts || !f || f.node.kids) return null;
    const kids = parts.map(() => leaf([])); kids[0].items = f.node.items; if (f.node.sub) kids[0].sub = f.node.sub;
    const node = {id: f.node.id, dir, sizes: parts.map(t => t.mm || null), ratio: parts.map(t => t.r || 1), kids, adj: {}, virt: !!virt};
    if (f.parent) f.parent.kids[f.index] = node; else m.root = node;
    return node;
  }
  function redivide(m, nodeId, expr) {
    const parts = parseDiv(expr), f = findNode(m, nodeId); if (!parts || !f || !f.node.kids) return false;
    const n = f.node;
    while (n.kids.length < parts.length) n.kids.push(leaf([]));
    while (n.kids.length > parts.length) { const k = n.kids.pop(), last = n.kids[n.kids.length - 1]; if (!last.kids) last.items.push(...collectItems(k)); }
    n.sizes = parts.map(t => t.mm || null); n.ratio = parts.map(t => t.r || 1);
    return true;
  }
  const splitLeaf = (m, leafId, dir, n) => divide(m, leafId, dir, Array(n).fill(1).join(":"), false);

  // ---------- Modelos da biblioteca ----------
  const cols = (n, fill) => ({id: uid("v"), dir: "v", sizes: Array(n).fill(null), ratio: Array(n).fill(1), adj: {}, kids: Array.from({length: n}, (_, i) => leaf(fill ? fill(i) : []))});
  const withSub = sub => { const l = leaf([]); l.sub = sub; return l; };
  const BL = {
    gav: () => artigo({name: "Bloco de gavetas", w: 600, h: 600, d: 560, estrutura: [inst("gavetas_ext", {n: 3, alt: 0})]}),
    p2: its => artigo({name: "Bloco 2 portas", w: 800, h: 1200, d: 560, estrutura: [inst("portas", {n: 2})], root: leaf(its || [])}),
    p1: () => artigo({name: "Bloco 1 porta", w: 450, h: 1200, d: 560, estrutura: [inst("portas", {n: 1})]}),
  };
  const TEMPLATES = {
    vazio: {n: "Volume vazio (peça a peça)", cat: "Construir", make: () => artigo({name: "Artigo novo", w: 1000, h: 2400, d: 600})},
    caixa: {n: "Caixa simples", cat: "Construir", make: () => artigo({name: "Caixa", w: 800, h: 800, d: 500, estrutura: caixa({rod: 0})})},
    zonas: {n: "Roupeiro por zonas", cat: "Construir", make: () => artigo({name: "Roupeiro por zonas", w: 1000, h: 2600, d: 600, estrutura: caixa({}),
      root: {id: uid("v"), dir: "h", sizes: [600, null], ratio: [1, 1], adj: {}, kids: [withSub(BL.gav()), withSub(BL.p2([item("prateleira", 1300), item("varao", 1230)]))]}})},
    roupeiro: {n: "Roupeiro 2 portas", cat: "Roupeiros", make: () => artigo({name: "Roupeiro", w: 1000, h: 2600, d: 600, estrutura: caixa({portas: 2}),
      root: leaf([item("prateleira", 1950), item("varao", 1880), item("led", 2380)])})},
    roupeiro_gav: {n: "Roupeiro c/ 3 gavetas", cat: "Roupeiros", make: () => artigo({name: "Roupeiro gavetas", w: 1000, h: 2600, d: 600, estrutura: caixa({portas: 2, gav: 3}),
      root: leaf([item("prateleira", 1350), item("varao", 1280)])})},
    roupeiro_3v: {n: "Roupeiro 3 vãos", cat: "Roupeiros", make: () => artigo({name: "Roupeiro 3 vãos", w: 1500, h: 2600, d: 600, estrutura: caixa({portas: 3, dist: "vao"}),
      root: cols(3, i => i === 0 ? [item("prateleira", 1950), item("varao", 1880)] : i === 1 ? [400, 800, 1200, 1600, 2000].map(y => item("prateleira", y)) : [item("prateleira", 1950), item("varao", 1880), item("prateleira", 950), item("varao", 880)])})},
    roupeiro_correr: {n: "Roupeiro de correr", cat: "Roupeiros", make: () => artigo({name: "Roupeiro correr", w: 1800, h: 2600, d: 650, estrutura: caixa({correr: 2}),
      root: cols(2, i => i === 0 ? [item("prateleira", 1950), item("varao", 1880)] : [item("gaveta_int", 0), item("gaveta_int", 200), item("prateleira", 700), item("prateleira", 1100), item("prateleira", 1500), item("prateleira", 1950)])})},
    coluna: {n: "Coluna 1 porta", cat: "Roupeiros", make: () => artigo({name: "Coluna", w: 500, h: 2600, d: 600, estrutura: caixa({portas: 1, dob: "D"}),
      root: leaf([400, 750, 1100, 1450, 1800, 2150].map(y => item("prateleira", y)))})},
    sapateira: {n: "Sapateira", cat: "Roupeiros", make: () => artigo({name: "Sapateira", w: 800, h: 2600, d: 400, estrutura: caixa({portas: 2}),
      root: leaf([200, 420, 640, 860, 1080].map(y => item("sapateira", y)).concat([item("prateleira", 1500), item("prateleira", 1900)]))})},
    estante: {n: "Estante aberta", cat: "Roupeiros", make: () => artigo({name: "Estante", w: 800, h: 2200, d: 350, estrutura: caixa({rod: 60}),
      root: leaf([400, 800, 1200, 1600].map(y => item("prateleira", y)))})},
    inferior: {n: "Inferior cozinha", cat: "Cozinha", make: () => artigo({name: "Inferior", w: 600, h: 870, d: 560, vs: {frente: "PLC0043"}, estrutura: caixa({pes: 100, portas: 2}).filter(i => i.tipo !== "teto"),
      root: leaf([item("prateleira", 300)])})},
    inferior_gav: {n: "Inferior 3 gavetas", cat: "Cozinha", make: () => artigo({name: "Gaveteiro", w: 600, h: 870, d: 560, vs: {frente: "PLC0043", puxador: "FER0103"}, estrutura: caixa({pes: 100, gav: 3, gavAlt: 254}).filter(i => i.tipo !== "teto")})},
    superior: {n: "Superior suspenso", cat: "Cozinha", make: () => artigo({name: "Superior", w: 800, h: 720, d: 350, elev: 1450, vs: {frente: "PLC0043"}, estrutura: caixa({rod: 0, portas: 2}),
      root: leaf([item("prateleira", 220), item("prateleira", 450), item("led", 0)])})},
    rec_pilar: {n: "Roupeiro c/ recorte de pilar", cat: "Recortes (pilar / viga)", make: () => artigo({name: "Roupeiro pilar", w: 1200, h: 2600, d: 600, estrutura: caixa({portas: 2}).concat([inst("recorte_pilar", {lado: "E", lx: 250, pz: 250})]),
      root: leaf([item("prateleira", 1950), item("varao", 1880), item("prateleira", 600)])})},
    rec_viga: {n: "Roupeiro c/ recorte de viga", cat: "Recortes (pilar / viga)", make: () => artigo({name: "Roupeiro viga", w: 1200, h: 2600, d: 600, estrutura: caixa({portas: 2}).concat([inst("recorte_viga", {ay: 300, pz: 300})]),
      root: leaf([item("prateleira", 1700), item("varao", 1630)])})},
    bloco_gav: {n: "Bloco de gavetas", cat: "Blocos para zonas", make: BL.gav},
    bloco_2p: {n: "Bloco 2 portas", cat: "Blocos para zonas", make: () => BL.p2()},
    bloco_1p: {n: "Bloco 1 porta", cat: "Blocos para zonas", make: BL.p1},
    bloco_prat: {n: "Bloco de prateleiras", cat: "Blocos para zonas", make: () => artigo({name: "Bloco de prateleiras", w: 600, h: 1200, d: 560, root: leaf([300, 600, 900].map(y => item("prateleira", y)))})},
  };

  function newProject() {
    const a = TEMPLATES.roupeiro_gav.make(), b = TEMPLATES.roupeiro_3v.make(), c = TEMPLATES.coluna.make();
    a.name = "R1 · gavetas"; b.name = "R2 · 3 vãos"; c.name = "R3 · coluna";
    a.x = 0; b.x = a.w; c.x = a.w + b.w;
    return {title: "Roupeiro quarto principal", client: "JF_VIVA · ensaio", wall: {len: 3200, h: 2650, show: true},
      vs: {...CAT.valueset}, margin: 25, adjust: 0, modules: [a, b, c], fav: [], versao: 5};
  }

  // ---------- Árvore de zonas ----------
  function walk(node, fn, parent = null, idx = 0) { fn(node, parent, idx); if (node.kids) node.kids.forEach((k, i) => walk(k, fn, node, i)); }
  // todos os artigos, incluindo os que estão dentro de zonas (sub-artigos)
  function eachMod(p, fn) {
    const rec = (m, top, host) => { fn(m, top, host); walk(m.root, n => { if (n.sub) rec(n.sub, top, {m, node: n}); }); };
    p.modules.forEach(m => rec(m, m, null));
  }
  function findMod(p, id) { let r = null; eachMod(p, (m, top, host) => { if (m.id === id) r = {m, top, host}; }); return r; }
  function findNode(m, id) { let r = null; walk(m.root, (n, p, i) => { if (n.id === id) r = {node: n, parent: p, index: i}; }); return r; }
  function findItem(project, itemId) {
    let r = null;
    eachMod(project, m => walk(m.root, n => { if (n.items) { const it = n.items.find(x => x.id === itemId); if (it) r = {m, leaf: n, item: it}; } }));
    return r;
  }
  const findInst = (m, id) => m.estrutura.find(i => i.id === id);
  function mergeAt(m, nodeId, index) {
    const f = findNode(m, nodeId); if (!f || !f.node.kids) return;
    const n = f.node, a = n.kids[index], b = n.kids[index + 1], merged = leaf([].concat(collectItems(a), collectItems(b)));
    let sub = null; for (const k of [a, b]) walk(k, x => { if (x.sub && !sub) sub = x.sub; });
    if (sub) merged.sub = sub;
    n.kids.splice(index, 2, merged); n.sizes.splice(index, 2, null); if (n.ratio) n.ratio.splice(index, 2, 1);
    if (n.kids.length === 1) { if (f.parent) f.parent.kids[f.index] = n.kids[0]; else m.root = n.kids[0]; }
  }
  // desfaz a divisão de um grupo: volta a ser uma só zona (offs = altura a somar às peças de cada zona, nas divisões horizontais)
  function joinGroup(m, nodeId, offs) {
    const f = findNode(m, nodeId); if (!f || !f.node.kids) return null;
    const merged = leaf([]);
    f.node.kids.forEach((k, i) => { const its = collectItems(k); if (offs && !k.kids) its.forEach(it => { it.y += offs[i] || 0; }); merged.items.push(...its); walk(k, x => { if (x.sub && !merged.sub) merged.sub = x.sub; }); });
    if (merged.sub && merged.items.length && !merged.sub.root.kids) { merged.sub.root.items.push(...merged.items); merged.items = []; }
    if (f.parent) f.parent.kids[f.index] = merged; else m.root = merged;
    return merged;
  }
  function collectItems(node) { const out = []; walk(node, n => { if (n.items) out.push(...n.items); }); return out; }
  // mete um artigo dentro de uma zona: toma as medidas da zona
  function putSub(leafNode, sub) {
    delete sub.dentro; sub.qty = 1; sub.rot = 0; sub.z = 0;
    if (leafNode.items.length && !sub.root.kids) { sub.root.items.push(...leafNode.items); leafNode.items = []; }
    leafNode.sub = sub;
  }
  function takeSub(leafNode) { const s = leafNode.sub; if (!s) return; leafNode.items.push(...collectItems(s.root)); delete leafNode.sub; }
  // um artigo «tem frentes» se as tiver ele próprio ou algum bloco lá dentro, a qualquer profundidade
  // (um bloco só com laterais que leva dentro um módulo com portas também conta: senão o módulo ficava recuado)
  const hasFronts = a => a.estrutura.some(i => FRONT.has(i.tipo)) || zoneFronts(a);
  function zoneFronts(m) { let r = false; walk(m.root, n => { if (n.sub && hasFronts(n.sub)) r = true; }); return r; }

  // ---------- ValueSet em 3 níveis: orçamento → artigo → peça («=corpo» liga a outra chave) ----------
  function vsGet(p, m, key, n = 0) {
    const v = (m.vs && m.vs[key]) || (p.vs && p.vs[key]) || CAT.valueset[key];
    return typeof v === "string" && v[0] === "=" && n < 4 ? vsGet(p, m, v.slice(1), n + 1) : v;
  }
  // material de uma peça: o dela (uma referência, ou «=corpo» para seguir outra linha do ValueSet) ou o do ValueSet
  const matFor = (p, m, o, key) => { const v = o && o.mat; return v ? (v[0] === "=" ? vsGet(p, m, v.slice(1)) : v) : vsGet(p, m, key); };

  // ---------- Regras do ValueSet do Martelo ----------
  // No Martelo cada peca da Biblioteca tem a SUA linha do ValueSet (uma «Lateral_Acabamento» segue
  // MATERIAL_LATERAL_ACABAMENTO, um teto MATERIAL_TETOS...) e o custeio usa a prioridade 1 dessa linha.
  // A ligacao ao Martelo (martelo.js) preenche REGRAS; fora do Martelo fica vazio e vale o ValueSet simples.
  //   chaves: codigo da peca -> chave do material · mapa: chave simples (corpo, frente...) -> chaves do Martelo
  //   ops: chave -> opcoes [{ref, nome, p}] (prioridade 1 primeiro) · variante(o, tipo): variante escolhida da peca
  //   vsm: prioridade 1 de cada chave no orcamento · itens: id do item -> o que o ValueSet desse ITEM tem de diferente
  const REGRAS = {chaves: {}, mapa: {}, ops: {}, variante: null, vsm: {}, itens: {}};
  const corBranca = ref => /BRANC/.test((((MP[ref] || {}).cor || "") + " " + ((MP[ref] || {}).d || "")).toUpperCase());
  const simplesDe = chave => Object.keys(REGRAS.mapa).find(k => (REGRAS.mapa[k] || []).includes(chave));
  const vsmGet = (vsmI, chave) => { const r = (vsmI && vsmI[chave]) || REGRAS.vsm[chave]; return r && MP[r] ? r : null; };
  // Material por defeito de uma peca sem material proprio -> {ref, chave, regra}
  //  1) artigo sem frentes (roupeiro sem portas): nao ha material de frentes; remates, rodape, rodateto, lateral e
  //     paineis de acabamento ficam no material do caixote;
  //  2) a linha do ValueSet da variante escolhida (a do item; se nao for diferente, a do orcamento), prioridade 1;
  //  3) o ValueSet simples (corpo, frente, costas...).
  function matPadrao(p, m, o, tipoKey, key, semFr, vsmI) {
    const v = REGRAS.variante ? REGRAS.variante(o || {}, (o && o.como) || tipoKey) : null, chave = (v && REGRAS.chaves[v.cod]) || null;
    if (semFr && (key === "frente" || /ACABAMENTO|REMATES|RODAPES|RODATETOS|FRENTES|PORTAS/.test(chave || ""))) return {ref: vsGet(p, m, "corpo"), chave, regra: "sem_frentes"};
    if (chave) {
      const simples = simplesDe(chave);
      if (simples && ((m.vs && m.vs[simples]) || (p.vsa && p.vsa[simples]))) return {ref: vsGet(p, m, simples), chave}; // escolhido no artigo
      const ref = vsmGet(vsmI, chave); if (ref) return {ref, chave};
    }
    return {ref: vsGet(p, m, key), chave};
  }
  // Ferragem por defeito de uma linha do ValueSet -> {ref, regra}
  //  roupeiro sem portas com caixote que nao e branco: varao (e suportes) pretos; o utilizador pode escolher outro
  function ferrPadrao(p, m, key, semFr) {
    const ref = vsGet(p, m, key);
    if (semFr && (key === "varao" || key === "suporte_varao") && !(m.vs && m.vs[key]) && !(p.vsa && p.vsa[key]) && !corBranca(vsGet(p, m, "corpo"))) {
      const ops = (REGRAS.mapa[key] || []).flatMap(c => REGRAS.ops[c] || []);
      const preto = (ops.find(x => MP[x.ref] && /PRET/.test(((x.nome || "") + " " + (MP[x.ref].d || "")).toUpperCase())) || {}).ref || ((CAT.regras || {}).varao_preto || {})[key];
      if (preto && MP[preto] && preto !== ref) return {ref: preto, regra: "varao_preto"};
    }
    return {ref};
  }

  // ---------- Fecho tic-tac (puxador de pressão) ----------
  // O tic-tac não se vê por fora: fica DENTRO do móvel, atrás da porta, do lado oposto às dobradiças, preso a uma
  // peça do interior. Altura de referência dos puxadores: 1050 mm do chão (ou o mais perto disso que a porta deixar).
  // Se junto à aresta livre da porta houver uma peça ao alto (lateral, divisória), fica nela, à altura de referência;
  // senão fica na peça deitada (prateleira, teto, fundo) mais próxima dessa altura. Devolve onde fica (mm) ou null.
  const TICTAC_ALT = 1050;
  const ePuxadorTicTac = ref => /TIC[\s-]?TAC|PUSH/i.test(((MP[ref] || {}).d || "") + " " + (ref === "FER0105" ? "TIC-TAC" : ""));
  // ---------- Puxador «J» fresado na aresta da porta ----------
  // O cliente define o comprimento e a altura; o preço é sempre o mesmo. pj_c = 0: por defeito (200 mm centrados a 1050 mm
  // do chão). pj_c > 0: comprimento pedido, a começar a pj_a mm do chão (0 = desde a base da porta). Cabe sempre na porta.
  const ePuxadorJ = ref => ref === "FER0103" || /FRESAD/i.test((MP[ref] || {}).d || "");
  function puxadorJ(p, pj) {
    const c = +(pj && pj.c) || 0, a = +(pj && pj.a) || 0, len = Math.min(c > 0 ? c : 200, p.h);
    return {y: clamp(c > 0 ? a : TICTAC_ALT - len / 2, p.y, p.y + p.h - len), len};
  }
  // nas frentes de gaveta o «J» é fresado na aresta de CIMA, ao comprido: por defeito a largura toda da frente; com
  // comprimento pedido fica centrado. Devolve o comprimento (mm).
  const puxadorJGaveta = (p, pj) => { const c = +(pj && pj.c) || 0; return c > 0 ? Math.min(c, p.w) : p.w; };
  function ticTac(p, parts, elev) {
    if (!p || !p.door || p.door.sliding) return null;
    const esq = p.door.hinge === "L", aresta = esq ? p.x + p.w : p.x, dentro = esq ? -1 : 1; // «dentro» = para o lado das dobradiças
    const xPorta = aresta + dentro * 45, yRef = clamp(TICTAC_ALT, p.y + 60, Math.max(p.y + 60, p.y + p.h - 60)); // (as alturas das peças já contam do chão)
    let melhor = null;
    const tenta = c => { if (!melhor || c.dist < melhor.dist - 0.5 || (Math.abs(c.dist - melhor.dist) <= 0.5 && c.pref < melhor.pref)) melhor = c; };
    for (const o of parts || []) {
      if (o === p || o.kind !== "board" || !o.w || ["door", "front", "drawerbox", "void", "hw", "back"].includes(o.role)) continue;
      const zf = o.z + o.d; if (zf > p.z + 1.5 || zf < p.z - 90) continue; // a frente da peça tem de chegar junto à porta
      if (o.w <= 45 && o.h > 100) { // ao alto (lateral, divisória), encostada à aresta livre da porta
        if (Math.abs(o.x + o.w / 2 - aresta) > 60) continue;
        if (o.y > p.y + p.h - 60 || o.y + o.h < p.y + 60) continue;
        const y = clamp(yRef, o.y + 30, o.y + o.h - 30), x = dentro < 0 ? o.x : o.x + o.w;
        tenta({dist: Math.abs(y - yRef), pref: Math.abs(x - xPorta), x, y, z: zf, eixo: "x", lado: dentro, peca: o.name, key: o.key});
      } else if (o.h <= 45 && o.w > 100) { // deitada (prateleira, teto, fundo) que passa pela aresta livre
        if (xPorta < o.x + 8 || xPorta > o.x + o.w - 8) continue;
        if (o.y + o.h < p.y - 40 || o.y > p.y + p.h + 40) continue;
        const cima = o.tipo === "fundo" || o.y <= p.y + 80; // por baixo da peça (prateleira, teto); só no fundo fica por cima
        const y = cima ? o.y + o.h : o.y;
        tenta({dist: Math.abs(y - yRef), pref: 100, x: xPorta, y, z: zf, eixo: "y", lado: cima ? 1 : -1, peca: o.name, key: o.key});
      }
    }
    return melhor;
  }

  // ---------- Geometria ----------
  const AX = {x: 0, y: 1, z: 2};
  function boxFrom(eixos, C, Lg, E) { const s = [0, 0, 0]; s[AX[eixos[0]]] = C; s[AX[eixos[1]]] = Lg; s[AX[eixos[2]]] = E; return s; }
  function adjBox(b, adj) {
    if (!adj) return b;
    return {x0: b.x0 - (adj.x0 || 0), x1: b.x1 + (adj.x1 || 0), y0: b.y0 - (adj.y0 || 0), y1: b.y1 + (adj.y1 || 0), z0: b.z0 - (adj.z0 || 0), z1: b.z1 + (adj.z1 || 0)};
  }
  const ext = (b, a) => b[a + "1"] - b[a + "0"];
  // pegada no chão (o artigo pode estar rodado 0 / 90 / 180 / 270)
  const foot = m => { const odd = ((m.rot || 0) / 90) % 2 === 1; return {x: m.x, z: m.z || 0, w: odd ? m.d : m.w, d: odd ? m.w : m.d}; };
  const inRow = m => m.elev < 1 && !(m.rot) && !(m.z > 0);

  // altura dos pés: a da ferragem escolhida (campo «Comp MP» das Matérias-Primas) ou a escrita à mão
  const pesAlt = (p, m, o) => {
    if (!o) return 0;
    if (o.p.auto === "N") return +o.p.alt || 0;
    const ref = ((o.ferr || {}).pe || {}).ref || vsGet(p, m, "pe");
    return +((MP[ref] || {}).comp) || +o.p.alt || 100;
  };
  function layout(p, m, env) {
    env = env || {};
    const parts = [], leaves = [], nodes = {}, errs = [], tops = [], subs = [];
    const E = m.estrutura, X = m.x, Y0 = m.elev, Z0 = env.z || 0, isSub = !!env.sub, ov = env.over || {l: 0, r: 0, b: 0, t: 0};
    const find = (t, f) => E.find(i => i.tipo === t && (!f || f(i)));
    const latE = find("lateral", i => i.p.lado === "E"), latD = find("lateral", i => i.p.lado === "D");
    const teto = find("teto"), fundo = find("fundo"), costas = find("costas"), rod = find("rodape"), rodPvc = find("rodape_pvc"), pes = find("pes");
    const portas = find("portas"), correr = find("portas_correr"), gx = find("gavetas_ext"), rt = find("rodateto");
    const remE = find("remate_v", i => i.p.lado === "E"), remD = find("remate_v", i => i.p.lado === "D");
    // artigo «sem frentes» (roupeiro sem portas): decide-se no artigo de fora e vale para os blocos la dentro
    const semFr = env.semFr != null ? env.semFr : !hasFronts(m);
    const vsmI = env.vsmI || (m.martelo && REGRAS.itens[m.martelo.item_id]) || null; // ValueSet do item (artigo ja criado no orcamento)
    // com material proprio na peca fica tambem o que seria por defeito (def), para o painel mostrar as prioridades da linha
    const matDe = (o, tipoKey, key, sf = semFr) => { const df = matPadrao(p, m, o, tipoKey, key, sf, vsmI); return o && o.mat ? {ref: matFor(p, m, o, key), chave: df.chave, def: df.ref, defRegra: df.regra} : df; };
    const espOf = (o, key) => o ? esp(matDe(o, o.tipo, key).ref) : 0;
    const ESPf = esp(vsGet(p, m, "frente")), tBody = esp(vsGet(p, m, "corpo"));
    const zf = zoneFronts(m), overlay = zf && !portas && !correr && !gx; // frentes por zona recobrem a caixa
    const CD = correr ? m.d - 80 : (portas || gx || zf) ? m.d - ESPf - 2 : m.d;
    // por fora da caixa: lateral de acabamento (espessura) e remate vertical (largura; rodado 90° só a espessura)
    const acE = find("lateral_acab", i => i.p.lado === "E"), acD = find("lateral_acab", i => i.p.lado === "D");
    const remW = o => !o ? 0 : o.p.rodar === "S" ? espOf(o, "frente") : +o.p.lr;
    const ax0 = espOf(acE, "frente"), ax1 = m.w - espOf(acD, "frente");
    const bx0 = ax0 + remW(remE), bx1 = ax1 - remW(remD);
    const RT = rt ? +rt.p.alt : 0, yTop = m.h - RT;
    // pés juntos ao fundo como união (sem a peça «Pés»): também levantam a caixa 100 mm quando não há rodapé
    const uPe = !pes && fundo ? (fundo.un || []).find(u => u.k === "pes" || (MP[u.ref] || {}).tipo === "PES") : null;
    const unPes = uPe ? (+((MP[uPe.ref || vsGet(p, m, "pe")] || {}).comp) || 100) : 0;
    // rodapé «à frente dos pés»: não levanta a caixa, só tapa os pés (dos módulos lá dentro ou do próprio artigo)
    const rodB = rod && rod.p.frente_pes !== "S" ? rod : null, pvcB = rodPvc && rodPvc.p.frente_pes !== "S" ? rodPvc : null;
    // rodapé subido do chão: o móvel começa por cima dele; pés «por fora»: ficam abaixo do volume e a caixa não sobe
    const altRod = o => +o.p.alt + (+o.p.sobe || 0), pesIn = pes && pes.p.fora !== "S" ? pes : null;
    // «Subir (+) ou descer (−) o caixote» (parâmetro do Fundo): move o caixote todo em relação à altura dos pés ou do
    // rodapé. Ex.: módulo com pés de 100 por cima de uma zona com uma guarnição de 70 -> −70 (o caixote fica a 100 do chão).
    const DESL = fundo ? +fundo.p.desl || 0 : 0;
    const ROD = rodB ? altRod(rodB) : pvcB ? altRod(pvcB) : 0, PES0 = !rodB && !pvcB ? (pesIn ? pesAlt(p, m, pesIn) : unPes) : 0, PES = !rodB && !pvcB ? PES0 + DESL : 0, BASE = Math.max(ROD, PES0, pesIn ? pesAlt(p, m, pesIn) : 0) + DESL;
    const cT = espOf(costas, "costas"), inset = costas && costas.p.tipo !== "onset";
    const zb = costas && !inset ? cT : 0, zi0 = costas ? (inset ? (+costas.p.recuo || 0) + cT : cT) : 0;
    const eLE = espOf(latE, "corpo"), eLD = espOf(latD, "corpo");
    const xi0 = bx0 + eLE, xi1 = bx1 - eLD;
    const yF = fundo ? BASE + espOf(fundo, "corpo") : BASE, yT = teto ? yTop - espOf(teto, "corpo") : yTop;
    const S = {H: m.h, L: m.w, P: m.d, LM: xi1 - xi0, PM: CD - zb, HM: yT - yF, ROD, PES, BASE, QT_PAI: 1, LB: bx1 - bx0, HB: yTop - BASE, RT, ET: yTop - yT, ZI: zi0, ESP_LAT: eLE || eLD};
    const ev = (expr, ctx, what) => { const [v, e] = F.tryEval(expr, ctx); if (e) errs.push(`${what}: ${e} («${expr}»)`); return v; };
    // parâmetros da peça como variáveis: números (ALT, N…) e escolhas como 1/0 (TIPO_INSET, LADO_E…)
    const params = o => {
      const r = {}, defs = (T[o.tipo] || {}).params || {};
      for (const [k, d] of Object.entries(defs)) {
        const v = o.p && o.p[k] != null ? o.p[k] : d.def;
        if (d.op) for (const opt of Object.keys(d.op)) r[(k + "_" + opt).toUpperCase()] = v === opt ? 1 : 0;
        else if (typeof v === "number" || /^-?\d+(\.\d+)?$/.test(v)) r[k.toUpperCase()] = +v;
      }
      return r;
    };
    const artigoGroups = new Set();

    // ferragens de uma peça: regras do catálogo (+ trocas da instância) e uniões juntas à mão
    function ferragens(o, t, ctx, scope) {
      const out = [];
      for (const a of t.ferragens || []) {
        const por = a.por || "peca";
        if (por !== scope) continue;
        if (por === "artigo") { if (artigoGroups.has(a.grupo)) continue; artigoGroups.add(a.grupo); }
        const ovr = (o.ferr && o.ferr[a.grupo]) || {};
        if (ovr.off) continue;
        if (a.se && !ev(a.se, ctx, t.n + " / " + a.n)) continue; // regra so para certas variantes (ex.: guarnicao de compra)
        const fp = !ovr.ref && a.vs ? ferrPadrao(p, m, a.vs, semFr) : {};
        let ref = ovr.ref || fp.ref || null;
        if (!ref && a.barra) ref = barraDe(a, ctx);
        if (a.barra) ctx = {...ctx, BARRA: +((MP[ref] || {}).comp) || 0};
        if (!ref && a.escolha) for (const e of a.escolha) { if (!e.se || ev(e.se, ctx, t.n) === true) { ref = e.ref; break; } }
        if (!ref) ref = a.ref || null;
        let q = ovr.q != null && ovr.q !== "" ? +ovr.q : ev(a.qtd, ctx, t.n + " / " + a.n);
        if (!Number.isFinite(q)) q = 0;
        if (q <= 0) continue;
        out.push({grupo: a.grupo, n: a.n, ref, q: Math.round(q * 1000) / 1000, tipo_mp: a.tipo_mp, inst: o.id, regra: fp.regra});
      }
      if (scope === "peca") for (const u of o.un || []) {
        const a = CAT.unioes[u.k] || {n: (MP[u.ref] || {}).d || u.ref || "Ferragem", qtd: "1"};
        const ref = u.ref || (a.vs && vsGet(p, m, a.vs)) || a.ref || null;
        let q = u.q != null && u.q !== "" ? +u.q : ev(a.qtd || "1", ctx, t.n + " / " + a.n);
        if (!Number.isFinite(q) || q <= 0) continue;
        out.push({grupo: "un:" + u.id, n: a.n, ref, q: Math.round(q * 1000) / 1000, tipo_mp: a.tipo_mp, inst: o.id, un: u.id});
      }
      return out;
    }
    // Peca comprada em barra, a unidade (guarnicao de compra em «L»): escolhe-se a barra da mesma familia (a mesma
    // descricao ate ao parentese) com a espessura pedida e o comprimento mais curto que chegue. So entram barras com
    // preco; se nenhuma chegar, fica a mais comprida e a regra da quantidade conta 2 (ou mais) unidades.
    function barraDe(a, ctx) {
      const b = a.barra || {}, vs = REGRAS.vsm[b.chave], base = vs && MP[vs] ? vs : b.ref, B = MP[base]; if (!B) return base || null;
      const raiz = String(B.d || "").split("(")[0].trim(), e = b.esp ? +ev(b.esp, ctx, a.n) || 0 : 0;
      const fam = Object.keys(MP).filter(r => MP[r].un === B.un && raiz && String(MP[r].d || "").startsWith(raiz) && +MP[r].comp > 0);
      const daEsp = e ? fam.filter(r => Math.abs((+MP[r].esp || 0) - e) < 0.5) : fam, comPreco = (daEsp.length ? daEsp : fam).filter(r => +MP[r].preco > 0);
      const lista = (comPreco.length ? comPreco : daEsp.length ? daEsp : fam).sort((x, y) => MP[x].comp - MP[y].comp);
      return lista.find(r => +MP[r].comp >= (+ctx.COMP || 0)) || lista[lista.length - 1] || base;
    }
    // coloca uma placa (ou barra) do catálogo; origin(s) devolve [x0,y0,z0] relativos ao artigo
    function piece(o, tipoKey, ctx0, origin, extra = {}) {
      // «Tipo de peça» (como no imos): a posição é a mesma, mas a peça pode ser de outro tipo
      // (uma porta no sítio da lateral, um painel fixo no sítio da porta…). Material, orla e ferragens seguem esse tipo.
      // extra.mat / extra.esp / extra.noCut: peca comprada feita (nao e placa cortada): so se desenha, o custo vem da ferragem
      const t = T[tipoKey], tk = (o.como && T[o.como]) || t, mi = extra.mat === undefined && tk.material ? matDe(o, tipoKey, tk.material, extra.semFr) : null, material = extra.mat !== undefined ? extra.mat : mi && mi.ref;
      const Esp = extra.esp || (t.forma === "placa" ? esp(material) : (t.h || 20));
      const ctx = {...S, ...params(o), ...ctx0, ESP: Esp};
      const med = extra.medidas || t.medidas;
      const C = ev(med.COMP, ctx, t.n), Lg = med.LARG ? ev(med.LARG, ctx, t.n) : (t.h || 30);
      if (!(C > 0) || !(Lg > 0)) return null;
      const eixos = extra.eixos || t.eixos || "xzy";
      const s = boxFrom(eixos, C, Lg, t.forma === "placa" ? Esp : (eixos[2] === "y" ? (t.h || 20) : 20));
      const [x0, y0, z0] = origin(s, C, Lg, Esp);
      const b = adjBox({x0, y0, z0, x1: x0 + s[0], y1: y0 + s[1], z1: z0 + s[2]}, extra.adj !== undefined ? extra.adj : o.adj);
      const cutL = ext(b, eixos[0]), cutW = ext(b, eixos[1]);
      const rctx = {...ctx, COMP: cutL, LARG: cutW};
      const part = {key: extra.key || o.id, tipo: tipoKey, name: extra.name || t.n, role: extra.role || t.cat, kind: t.forma === "placa" ? (t.desenho === "sapateira" ? "sapateira" : "board") : t.desenho || t.forma,
        desenho: t.desenho, eixos, mod: m.id, inst: extra.instId || o.id, x: X + b.x0, y: Y0 + b.y0, z: Z0 + b.z0, w: ext(b, "x"), h: ext(b, "y"), d: ext(b, "z"), mat: material, mi: mi || undefined,
        cut: t.forma === "placa" && !extra.noCut ? {L: cutL, W: cutW, T: Esp, o: String(o.orla || tk.orla || "0000")} : null,
        como: o.como || undefined,
        hw: extra.noHw ? [] : ferragens(o, tk, rctx, "peca"), sel: extra.sel || {type: "peca", mod: m.id, inst: o.id}, ctx: rctx, ...extra.part};
      parts.push(part);
      return part;
    }
    // variantes «+VARAO» do Martelo: varão (com os suportes dele) 70 mm por baixo da prateleira
    function varaoSob(o, r, yShelf, sel) {
      if (!o.p || o.p.varao !== "S") return;
      const pt = piece(o, "varao", {LM: r.w, PM: r.d, HM: r.h}, () => [r.x, yShelf - 70, r.z + r.d / 2 - 15], {key: o.id + ":vr", name: "Varão (por baixo)", role: "item", sel, instId: o.id, adj: null});
      if (pt) { pt.h = 30; pt.d = 30; }
    }
    function conjunto(o, tipoKey, ctx) { // ferragens «por conjunto» (1 vez por instância) e «por artigo»
      const t = T[tipoKey], c = {...S, ...ctx, ...params(o)};
      const hw = ferragens(o, t, c, "conjunto").concat(ferragens(o, t, c, "artigo"));
      if (hw.length) parts.push({key: o.id + ":hw", tipo: tipoKey, name: t.n + " (ferragens)", role: "hw", kind: "none", mod: m.id, inst: o.id, hw, sel: {type: "peca", mod: m.id, inst: o.id}});
    }
    const vazio = (o, key, name, x, y, z, w, h, d) => parts.push({key: o.id + ":" + key, tipo: o.tipo, name, role: "void", kind: "pilar", mod: m.id, inst: o.id,
      x: X + x, y: Y0 + y, z: Z0 + z, w, h, d, hw: [], sel: {type: "peca", mod: m.id, inst: o.id}});
    // caixa da gaveta (componentes do catálogo). x, y já em coordenadas do artigo; zFace = face de trás da frente:
    // a caixa encosta à frente. «Caixa»: madeira, madeira + frente intermédia, ou lateral metálica (vem com a corrediça).
    // Material da caixa da gaveta (lados, traseira, frente intermedia) e do fundo: NAO e o da frente. Por defeito vale a
    // linha propria do ValueSet (lados de gaveta / fundo de gaveta), prioridade 1; o.matCx / o.matFd = escolhido na peca.
    const CHV_CX = {gaveta: "MATERIAL_LADOS_GAVETA", fundo_gaveta: "MATERIAL_FUNDO_GAVETA"};
    function matCaixa(o, key) {
      const proprio = key === "gaveta" ? o && o.matCx : key === "fundo_gaveta" ? o && o.matFd : null;
      if (proprio && MP[proprio]) return proprio;
      if ((m.vs && m.vs[key]) || (p.vsa && p.vsa[key])) return vsGet(p, m, key);
      return vsmGet(vsmI, CHV_CX[key]) || vsGet(p, m, key);
    }
    function caixaGaveta(o, tipoKey, ctx, x, y, zFace, frenteW, alt, sel, slide, comCorr, ordem) {
      const comp = CAT.componentes[T[tipoKey].componentes] || [];
      const c = {...S, ...params(o), ...ctx, ALT: alt, PAI_COMP: frenteW, PAI_LARG: alt};
      const metal = c.CAIXA_M === 1, ladoE = metal ? 13 : esp(matCaixa(o, "gaveta"));
      const LMc = ev("LM", c, "gaveta"), inner = LMc - 26;
      const depth = Math.max(100, ev((comp.find(k => /Lateral/.test(k.n)) || {}).COMP || "PM - 70", c, "gaveta") || 0), z = zFace - depth;
      const extra = (key, name, bx, mov) => parts.push({key: o.id + ":" + key + (slide || ""), name, role: "drawerbox", kind: "rail", mod: m.id, inst: o.id, slide: mov ? slide : undefined, sel,
        x: bx.x, y: bx.y, z: bx.z, w: bx.w, h: bx.h, d: bx.d, hw: []});
      for (const k of comp) {
        if (k.se && !ev(k.se, c, k.n)) continue;
        const mat = CHV_CX[k.material] ? matCaixa(o, k.material) : matFor(p, m, null, k.material), e = esp(mat);
        const C = ev(k.COMP, {...c, ESP: e}, k.n), W = ev(k.LARG, {...c, ESP: e}, k.n);
        if (!(C > 0 && W > 0)) continue;
        for (let i = 0; i < k.q; i++) {
          let bx;
          if (/Lateral/.test(k.n)) bx = {x: i ? x + inner - ladoE : x, y, z, w: ladoE, h: W, d: C};
          else if (/Costas/.test(k.n)) bx = {x: x + ladoE, y, z, w: C, h: W, d: e};
          else if (/Frente/.test(k.n)) bx = {x: x + ladoE, y, z: z + depth - e, w: C, h: W, d: e};
          else bx = {x: x + ladoE, y, z, w: C, h: e, d: W};
          parts.push({key: o.id + ":" + k.n + i + (slide || ""), name: k.n, role: "drawerbox", kind: "board", mod: m.id, inst: o.id, mat, slide, sel, cx: k.material,
            x: bx.x, y: bx.y, z: bx.z, w: bx.w, h: bx.h, d: bx.d, cut: {L: C, W, T: e, o: String(k.orla || "0000")}, hw: []});
        }
      }
      // acessórios dentro da gaveta (grelha de veludo, porta-talheres…): preço fixo da Matéria-Prima, por unidade.
      // «gav» = em que gaveta do bloco (1 = a de cima; 0 = em todas)
      for (const a of o.acess || []) {
        if (!a.ref || (+a.gav > 0 && +a.gav !== (ordem || 1))) continue;
        const mp = MP[a.ref] || {}, q = +a.q > 0 ? +a.q : 1, nome = mp.d || a.ref;
        const forma = a.forma || (/GRELHA|VELUDO/i.test(nome) ? "grelha" : /TALHER/i.test(nome) ? "talheres" : "tabuleiro");
        parts.push({key: o.id + ":ac" + a.id + (slide || ""), name: "Acessório de gaveta: " + nome, role: "drawerbox", kind: "acess", forma, mod: m.id, inst: o.id, slide, sel,
          x: x + ladoE + 2, y: y + 14, z: z + 20, w: Math.max(40, inner - 2 * ladoE - 4), h: Math.max(20, Math.min(45, alt - 95)), d: Math.max(40, depth - 40),
          hw: [{grupo: "ac:" + a.id, n: nome, ref: a.ref, q, tipo_mp: mp.tipo, inst: o.id, ac: a.id}]});
      }
      const hLat = Math.max(50, alt - 70);
      if (metal) for (const i of [0, 1]) extra("lm" + i, "Lateral metálica (da corrediça)", {x: i ? x + inner - ladoE : x, y, z, w: ladoE, h: hLat, d: depth}, true);
      else if (comCorr) for (const i of [0, 1]) extra("cr" + i, "Corrediça", {x: i ? x + inner + 0.5 : x - 12.5, y: y + 12, z, w: 12, h: 36, d: depth}, false);
    }

    // ----- Estrutura -----
    for (const o of E) {
      const t = T[o.tipo]; if (!t) continue;
      const col = t.coloc;
      if (col === "lateral") piece(o, "lateral", {}, s => [o.p.lado === "D" ? bx1 - s[0] : bx0, PES, zb]);
      else if (col === "teto") piece(o, "teto", {}, s => [xi0, yTop - s[1], zb]);
      else if (col === "fundo") piece(o, "fundo", {}, () => [xi0, BASE, zb]);
      else if (col === "costas") piece(o, "costas", {}, () => inset ? [xi0 - (+o.p.rasgo || 0), yF - (fundo ? +o.p.rasgo || 0 : 0), +o.p.recuo || 0] : [bx0 + 2, BASE + 2, 0], {role: "back"});
      else if (col === "rodape" || col === "rodateto") {
        // à frente (normal), num dos lados ou atrás; «deitado» roda a placa 90°
        const pos = o.p.pos || "F", lado = pos === "E" || pos === "D", deit = o.p.deitado === "S", cima = col === "rodateto";
        const frP = !cima && o.p.frente_pes === "S", x0 = cima || frP ? bx0 : xi0, x1 = cima || frP ? bx1 : xi1, y = cima ? yTop : (+o.p.sobe || 0), len = lado ? CD - zb : x1 - x0;
        piece(o, col, {LM: len, LB: len}, s => pos === "F" ? [x0, y, CD - (+o.p.recuo || 0) - s[2]] : pos === "D" ? [x1 - s[0], y, zb] : [x0, y, zb],
          {eixos: lado ? (deit ? "zxy" : "zyx") : (deit ? "xzy" : "xyz")});
      }
      else if (col === "rodape_pvc") { const pt = piece(o, "rodape_pvc", {}, () => [bx0, +o.p.sobe || 0, CD - (+o.p.recuo || 0) - 12]); if (pt) { pt.h = +o.p.alt; pt.d = 12; } }
      else if (col === "remate_v") piece(o, "remate_v", {}, s => [o.p.lado === "D" ? ax1 - s[0] : ax0, +o.p.sobe || 0, m.d - (+o.p.recuo || 0) - s[2]], o.p.rodar === "S" ? {eixos: "yzx"} : {});
      else if (col === "lateral_acab") piece(o, "lateral_acab", {}, s => [o.p.lado === "D" ? m.w - s[0] : 0, +o.p.sobe || 0, 0]);
      else if (col === "guarnicao") {
        // Guarnicao em «L»: a FRENTE fica sempre a frente do volume (ve-se inteira; as outras pecas ficam atras) e a ABA
        // (enchimento) vai para tras, do lado de DENTRO (encostada a lateral, ao teto ou ao fundo do movel). Esquerda / direita vao de cima a baixo; cima / baixo ficam entre elas.
        // Nao mexe nas medidas da caixa. Produzida = 2 pecas cortadas; de compra = barra em L, a unidade (so desenho + ferragem).
        const pos = o.p.pos || "E", vert = pos === "E" || pos === "D", compra = (o.vm || t.vm_def) === t.compra, ad = o.adj || {};
        const gOf = q => find("guarnicao", i => (i.p.pos || "E") === q);
        const lgOf = g => !g ? 0 : Math.max(0, (+g.p.lg > 0 ? +g.p.lg : m.w) + (g.p.pos === "D" ? +(g.adj || {}).x0 || 0 : +(g.adj || {}).x1 || 0));
        const hx0 = lgOf(gOf("E")), hx1 = m.w - lgOf(gOf("D")), sobe = +o.p.sobe || 0;
        const GL = +o.p.lg > 0 ? +o.p.lg : (vert ? m.w : m.h), GC = +o.p.alt > 0 ? +o.p.alt : (vert ? m.h : hx1 - hx0) - sobe;
        const zf = m.d - (+o.p.recuo || 0), c0 = {GC, GL, COMPRA_L: compra ? 1 : 0};
        const regra = (t.ferragens || []).find(a => a.barra), ovr = (o.ferr || {}).guarnicao_l || {};
        const bar = compra ? (ovr.ref || (regra ? barraDe(regra, {...S, ...params(o), ...c0, COMP: GC}) : null)) : null;
        const semFrG = semFr && E.some(i => ["lateral", "teto", "fundo", "costas"].includes(i.tipo)); // so num roupeiro a serio
        const nome = {E: "esq.", D: "dir.", C: "de cima", B: "de baixo"}[pos];
        const face = piece(o, "guarnicao", c0, s => vert ? [pos === "D" ? m.w - s[0] : 0, sobe, zf] : [hx0 + sobe, pos === "C" ? m.h - s[1] : 0, zf],
          {eixos: vert ? "yxz" : "xyz", name: "Guarnição " + nome, semFr: semFrG, ...(compra ? {esp: +((MP[bar] || {}).esp) || (vert ? 15 : 12), noCut: true, mat: bar || null} : {})});
        if (face && (compra || o.p.aba !== "N")) {
          const LA = compra ? (+t.aba_compra || 25) : (+o.p.la > 0 ? +o.p.la : m.d), adjA = {};
          (vert ? ["y0", "y1"] : ["x0", "x1"]).forEach(k => { if (ad[k]) adjA[k] = ad[k]; }); // a aba acompanha o comprimento da frente
          const oa = {id: o.id, p: {}, vm: (t.aba_cod || {})[o.p.aba], orla: o.p.aba === "C" ? "0000" : undefined, mat: null, adj: adjA, ferr: {}};
          piece(oa, "guarnicao_aba", {GC, GL: LA}, s => vert ? [pos === "D" ? m.w - GL : GL - s[0], sobe, zf - s[2]] : [hx0 + sobe, pos === "C" ? m.h - GL : GL - s[1], zf - s[2]],
            {eixos: vert ? "yzx" : "xzy", key: o.id + ":aba", name: compra ? "Guarnição " + nome + " (aba)" : "Enchimento da guarnição " + nome, role: "estrutura", instId: o.id, adj: adjA, noHw: true, semFr: semFrG,
              sel: {type: "peca", mod: m.id, inst: o.id}, ...(compra ? {esp: 8, noCut: true, mat: bar || null} : {})});
        }
      }
      else if (col === "painel") {
        const ax = {V: "yzx", H: "xzy", F: "yxz"}[o.p.orient] || "yzx";
        piece(o, "painel", {}, () => [+o.p.x || 0, +o.p.y || 0, +o.p.z || 0], {eixos: ax});
      } else if (col === "recorte_pilar") {
        const LX = +o.p.lx, PZ = +o.p.pz, D = o.p.lado === "D";
        piece(o, o.tipo, {}, s => [D ? bx1 - LX - s[0] : bx0 + LX, yF, zi0], {key: o.id + ":a", name: "Recorte pilar (lateral)"});
        piece(o, o.tipo, {}, () => [D ? bx1 - LX : xi0, yF, PZ], {key: o.id + ":b", name: "Recorte pilar (frente)", medidas: t.medidas2, eixos: "yxz", noHw: true});
        vazio(o, "v", "Pilar", D ? bx1 - LX : bx0, 0, 0, LX, m.h, PZ);
      } else if (col === "recorte_viga") {
        const AY = +o.p.ay, PZ = +o.p.pz;
        piece(o, o.tipo, {}, s => [xi0, yTop - AY - s[1], zi0], {key: o.id + ":a", name: "Recorte viga (fundo)"});
        piece(o, o.tipo, {}, () => [xi0, yTop - AY, PZ], {key: o.id + ":b", name: "Recorte viga (frente)", medidas: t.medidas2, eixos: "xyz", noHw: true});
        vazio(o, "v", "Viga", bx0, yTop - AY, 0, bx1 - bx0, AY, PZ);
      } else if (col === "pes") {
        const c = {...S, ...params(o), COMP: bx1 - bx0};
        const hw = ferragens(o, t, c, "conjunto");
        const n = hw[0] ? Math.max(2, Math.round(hw[0].q)) : 4, half = Math.ceil(n / 2), alt = pesAlt(p, m, o), LB = bx1 - bx0;
        for (let i = 0; i < n; i++) {
          const k = i % half, fx = bx0 + (half > 1 ? 50 + k * (LB - 100) / (half - 1) : LB / 2), fz = i < half ? CD - 60 : 60;
          parts.push({key: o.id + ":pe" + i, tipo: "pes", name: "Pé", role: "estrutura", kind: "pe", desenho: "pe", mod: m.id, inst: o.id, x: X + fx - 20, y: Y0 - (o.p.fora === "S" ? alt : 0) + (o.p.fora !== "S" && DESL ? BASE - alt : 0), z: Z0 + fz - 20, w: 40, h: alt, d: 40, hw: i ? [] : hw, sel: {type: "peca", mod: m.id, inst: o.id}});
        }
      }
    }

    // ----- Moldura das frentes (o volume; num sub-artigo, a zona + o que recobre) -----
    const fx0 = isSub ? -ov.l : bx0, fx1 = isSub ? m.w + ov.r : bx1;
    const fyB = isSub ? -ov.b : BASE, fyT = isSub ? m.h + ov.t : yTop;

    // ----- Gavetas exteriores -----
    let zone = 0;
    if (gx) {
      const n = Math.max(1, +gx.p.n), alt = +gx.p.alt > 0 ? +gx.p.alt : (fyT - fyB) / n, fl = +gx.p.fl || 0, fv = +gx.p.fv || 0; zone = n * alt;
      const yBox = Math.max(yF, fyB);
      for (let i = 0; i < n; i++) {
        const slide = m.id + ":gx" + i, sel = {type: "peca", mod: m.id, inst: gx.id};
        // folgas de cada frente: as do conjunto (gx.adj) mais as so desta gaveta (gx.gadj[i])
        const aG = (gx.gadj || {})[i], adjF = aG ? {...(gx.adj || {})} : gx.adj;
        if (aG) for (const [k, v] of Object.entries(aG)) adjF[k] = (adjF[k] || 0) + (+v || 0);
        const f = piece(gx, "gavetas_ext", {N: n, LF: fx1 - fx0, ALT: alt}, () => [fx0 + fl, fyB + i * alt + fv / 2, CD + 1], {key: gx.id + ":f" + i, name: "Frente gaveta " + (i + 1), role: "front", adj: adjF, part: {slide, gav: i, pj: {c: +gx.p.pj_c || 0}}});
        caixaGaveta(gx, "gavetas_ext", {LM: xi1 - xi0, PM: CD - 30}, X + xi0 + 13, Y0 + yBox + 20 + i * alt, f ? f.z : Z0 + CD + 1, f ? f.w : 0, alt, sel, slide, !!f && f.hw.some(x => x.grupo === "corredica"), n - i);
      }
      if (fundo && yF + zone + tBody < yT - 40) // travessa por cima das gavetas
        piece({id: gx.id + "tr", p: {}, adj: {}}, "prateleira_fixa", {LM: xi1 - xi0, PM: CD - zi0}, () => [xi0, yF + zone, zi0], {name: "Travessa (gavetas)", role: "estrutura", noHw: true, sel: {type: "peca", mod: m.id, inst: gx.id}, instId: gx.id, key: gx.id + ":tr"});
    }

    // ----- Interior: árvore de zonas -----
    const yIn = gx ? (fundo ? yF + zone + tBody : Math.max(yF, fyB + zone)) : yF;
    const rect = {x: xi0, y: yIn, z: zi0, w: xi1 - xi0, h: Math.max(0, yT - yIn), d: CD - zi0,
      o: {l: xi0 - bx0, r: bx1 - xi1, b: gx ? 0 : yF - BASE, t: yTop - yT}};
    if (rect.h > 1 && rect.w > 1) lay(m.root, rect, 0);
    if (!tops.length) tops.push(rect);
    function lay(node, r, depth) {
      if (!node.kids) {
        nodes[node.id] = {r};
        if (r.w < 0.5 || r.h < 0.5 || r.d < 0.5) return; // zona «0»: só serve para encostar o divisor
        if (depth === 0) tops.push(r);
        if (node.sub) { laySub(node, r); return; }
        leaves.push({id: node.id, mod: m.id, x: X + r.x, y: Y0 + r.y, z: Z0 + r.z, w: r.w, h: r.h, d: r.d, node});
        items(node, r); return;
      }
      const n = node.kids.length, dir = node.dir, sepT = node.virt ? 0 : tBody;
      const along = dir === "v" ? r.w : dir === "h" ? r.h : r.d, total = along - sepT * (n - 1);
      const ratio = i => (node.ratio || [])[i] || 1;
      const fixed = node.sizes.reduce((s, v) => s + (v || 0), 0), rs = node.sizes.reduce((s, v, i) => s + (v ? 0 : ratio(i)), 0);
      const sizeOf = i => node.sizes[i] || (rs ? Math.max(0, total - fixed) * ratio(i) / rs : 0);
      let pos = dir === "v" ? r.x : dir === "h" ? r.y : r.z;
      // em profundidade a divisão conta-se da frente para trás («75mm:1» = 75 mm a partir da frente)
      const zOf = (p0, len) => r.z + r.d - (p0 - r.z) - len;
      nodes[node.id] = {r, dir, sizes: node.kids.map((_, i) => sizeOf(i)), total, sepT};
      node.kids.forEach((k, i) => {
        const size = sizeOf(i), o = {...r.o};
        let cr;
        if (dir === "v") { if (i) o.l = sepT / 2; if (i < n - 1) o.r = sepT / 2; cr = {...r, x: pos, w: size, o}; }
        else if (dir === "h") { if (i) { o.b = sepT / 2; o.nb = true; } if (i < n - 1) { o.t = sepT / 2; o.nt = true; } cr = {...r, y: pos, h: size, o}; } // nb / nt: há outra zona por baixo / por cima
        else cr = {...r, z: zOf(pos, size), d: size, o};
        if (depth === 0 && dir === "v") tops.push(cr);
        lay(k, cr, depth + 1);
        pos += size;
        if (i < n - 1) {
          if (sepT) {
            const sel = {type: "sep", mod: m.id, node: node.id, index: i}, adj = (node.adj || {})[i] || {};
            // o que se escolheu para a peça deste divisor (variante, orla, ferragens, uniões) fica em node.sx[i]
            const sx = (node.sx || {})[i] || {};
            const so = {id: node.id + ":" + i, p: sx.p || {}, adj, ferr: sx.ferr || {}, un: sx.un, vm: sx.vm, orla: sx.orla != null ? sx.orla : (node.orla || {})[i]};
            const at = pos;
            if (dir === "v") piece(so, "divisoria", {HM: r.h, PM: r.d}, () => [at, r.y, r.z], {role: "divider", sel, key: "dv" + node.id + i, adj});
            else if (dir === "h" && node.pt === "prateleira") piece(so, "prateleira", {LM: r.w, PM: r.d}, s => [r.x + (r.w - s[0]) / 2, at, r.z], {role: "fixshelf", sel, key: "pa" + node.id + i, adj}) && varaoSob(so, r, at, sel);
            else if (dir === "h" && (node.pt === "teto" || node.pt === "fundo")) piece(so, node.pt, {LM: r.w, PM: r.d}, () => [r.x, at, r.z], {role: "fixshelf", sel, key: "tf" + node.id + i, adj, name: T[node.pt].n + " (divisor)"});
            else if (dir === "h") piece(so, "prateleira_fixa", {LM: r.w, PM: r.d + 2}, () => [r.x, at, r.z], {role: "fixshelf", sel, key: "pf" + node.id + i, adj}) && varaoSob(so, r, at, sel);
            else piece(so, "divisao_p", {LM: r.w, HM: r.h}, () => [r.x, r.y, zOf(at, sepT)], {role: "divider", sel, key: "dp" + node.id + i, adj});
          }
          pos += sepT;
        }
      });
    }
    function laySub(node, r) {
      const sub = node.sub, front = hasFronts(sub), ovl = overlay && front;
      // o sub-artigo toma as medidas da zona (valores escritos no próprio objeto para o resto do ecrã os ler)
      // profundidade propria (sub.pd): o modulo pode ser menos fundo do que a zona (ex.: coluna de 400 num roupeiro de 580);
      // fica encostado atras (a parede) ou, com sub.pal = "F", alinhado pela frente. Sem ela, toma a profundidade da zona.
      const dZona = r.d + (ovl ? ESPf + 2 : 0), dSua = +sub.pd > 0 ? clamp(+sub.pd, 100, dZona) : dZona;
      sub.x = X + r.x; sub.elev = Y0 + r.y; sub.w = r.w; sub.h = r.h; sub.d = dSua; sub.dzona = dZona; sub.zin = Z0 + r.z + (sub.pal === "F" ? dZona - dSua : 0); sub.dentro = env.top || m.id; sub.qty = 1;
      const pp = Object.assign({}, p, {vs: {...p.vs, ...m.vs}, vsa: {...p.vsa, ...m.vs}});
      const SL = layout(pp, sub, {sub: true, semFr, vsmI, z: sub.zin, over: ovl ? {...r.o, B: r.o.nb ? r.o.b : r.y + (isSub ? ov.B || 0 : 0), T: r.o.nt ? r.o.t : m.h - (r.y + r.h) + (isSub ? ov.T || 0 : 0)} : null, top: env.top || m.id});
      subs.push({m: sub, L: SL, host: node.id, parent: m}, ...SL.subs);
      SL.errs.forEach(e => errs.push(sub.name + ": " + e));
    }
    function items(node, r) {
      const ctx = {LM: r.w, PM: r.d, HM: r.h}, zF = r.z + r.d;
      const fixBar = (h, d) => { const pt = parts[parts.length - 1]; pt.h = h; pt.d = d; };
      for (const it of node.items) {
        const t = T[it.tipo]; if (!t) continue;
        const sel = {type: "item", mod: m.id, leaf: node.id, item: it.id}, y = r.y + it.y;
        const ex = {sel, role: "item", part: {item: it.id, leaf: node.id}};
        if (it.tipo === "prateleira" || it.tipo === "sapateira") { if (piece(it, it.tipo, ctx, s => [r.x + (r.w - s[0]) / 2, y, r.z], ex)) { if (it.tipo === "sapateira") parts[parts.length - 1].h = itemH(it); else varaoSob(it, r, y, sel); } }
        else if (it.tipo === "gaveta_int") {
          const alt = +it.p.alt, slide = it.id;
          const f = piece(it, "gaveta_int", ctx, s => [r.x + (r.w - s[0]) / 2, y, zF - s[2] - 27], {...ex, name: "Frente gaveta int.", part: {...ex.part, slide}});
          caixaGaveta(it, "gaveta_int", {LM: r.w - 20, PM: r.d - 50}, X + r.x + 13, Y0 + y + 15, f ? f.z : Z0 + zF - 46, f ? f.w : 0, alt, sel, slide, !!f && f.hw.some(x => x.grupo === "corredica"));
        } else if (it.tipo === "varao") piece(it, "varao", ctx, () => [r.x, y, r.z + r.d / 2 - 15], {...ex, part: {...ex.part, h: 30, d: 30}}) && fixBar(30, 30);
        else if (it.tipo === "led") {
          // profundidade pela regra do divisor (frente:trás): «1:1» a meio, «0:1» à frente, «1:0» atrás, «75mm:1» a 75 mm da frente
          const dv = parseDiv(it.p.pos || "1:1"), free = Math.max(0, r.d - 16);
          let off = free / 2;
          if (dv && dv.length === 2) { const [a, b] = dv; off = a.mm != null ? a.mm : b.mm != null ? free - b.mm : free * a.r / (a.r + b.r); }
          const z = zF - clamp(off, 0, free) - 16;
          if (it.p.orient === "V") for (const ld of it.p.lado === "A" ? ["E", "D"] : [it.p.lado]) { // «A» = uma fita em cada lateral
            const pt = piece(it, "led", ctx, () => [ld === "D" ? r.x + r.w - 8 : r.x, r.y + 10, z], {...ex, eixos: "yxz", key: it.id + ":" + ld}); if (pt) { pt.w = 8; pt.d = 16; }
          }
          else piece(it, "led", ctx, () => [r.x + 10, y, z], ex) && fixBar(8, 16);
        }
        else if (it.tipo === "cesto" || it.tipo === "calceiro") piece(it, it.tipo, ctx, () => [r.x + 12, y, r.z + 30], {...ex, eixos: "xzy"}) && (parts[parts.length - 1].h = itemH(it));
        else piece(it, it.tipo, ctx, () => [r.x, y, r.z], ex);
      }
    }

    // ----- Portas -----
    if (portas || correr) {
      const o = portas || correr, n = +o.p.n;
      // «Em baixo / Em cima»: acima do rodapé (ou dos pés) e abaixo do rodateto, ou a cobri-los. Num bloco dentro de
      // uma zona vale o mesmo para o rodapé e o rodateto do próprio bloco.
      const cobreB = !!portas && o.p.cobre_b === "S", cobreC = !!portas && o.p.cobre_c === "S";
      // B / T: do fundo (ou do topo) da zona até ao chão (ou ao cimo) do artigo de fora: é o que a porta cobre quando
      // «cobre o rodapé / rodateto» e esses são do conjunto onde o módulo está metido
      const y0 = gx ? fyB + zone : isSub ? (cobreB ? -(ov.B != null ? ov.B : ov.b) : !(BASE > 0) ? fyB : BASE) : (cobreB ? 0 : fyB);
      const y1 = isSub ? (cobreC ? m.h + (ov.T != null ? ov.T : ov.t) : !(RT > 0) ? fyT : yTop) : (cobreC ? m.h : fyT);
      // num bloco dentro de uma zona, do lado em que há outra zona a folga é só 1,5 mm (metade da junta entre frentes)
      // só quando há MESMO outra zona desse lado (frentes empilhadas); na borda do artigo valem as folgas da porta
      const fl = +o.p.fl || 0, fb = isSub && ov.nb ? 1.5 : (+o.p.fb || 0), fc = isSub && ov.nt ? 1.5 : (+o.p.fc || 0);
      const HF = y1 - y0, LF = fx1 - fx0;
      let spans = [];
      if (portas && o.p.dist === "vao" && tops.length > 1) {
        tops.forEach(r => { const c = r.w > 620 ? 2 : 1; for (let i = 0; i < c; i++) spans.push({x: r.x - tBody / 2 + i * (r.w + tBody) / c, w: (r.w + tBody) / c}); });
        spans[0].w += spans[0].x - fx0; spans[0].x = fx0; const last = spans[spans.length - 1]; last.w = fx1 - last.x;
      } else for (let i = 0; i < n; i++) spans.push({x: fx0 + i * LF / n, w: LF / n});
      spans.forEach((s, i) => {
        let hinge = spans.length === 1 ? (o.p.dob === "D" ? "R" : "L") : (i < spans.length / 2 ? "L" : "R");
        if (spans.length % 2 === 1 && spans.length > 1 && i === (spans.length - 1) / 2) hinge = "L";
        const sliding = !!correr;
        piece(o, o.tipo, {HF, LF, LV: s.w, N: spans.length, FB: fb, FC: fc}, sz => sliding
          ? [fx0 + i * (sz[0] - 30), y0 + 5, CD + 8 + (i % 2) * 28]
          : [s.x + fl, y0 + fb, CD + 1],
        // com outro tipo de peça no sítio da porta (lateral, costas) fica um painel fixo: não abre nem leva dobradiças
        o.como ? {key: o.id + ":po" + i, name: T[o.como].n + " (frente) " + (i + 1), role: "estrutura", sel: {type: "peca", mod: m.id, inst: o.id, door: i}}
          : {key: o.id + ":po" + i, name: "Porta " + (i + 1), role: "door", part: {door: {hinge, sliding, i, pj: {c: +o.p.pj_c || 0, a: +o.p.pj_a || 0}}}, sel: {type: "peca", mod: m.id, inst: o.id, door: i}});
      });
      if (!o.como) conjunto(o, o.tipo, {HF, LF, N: spans.length});
    }
    for (const o of E) if (o.tipo === "pes" || o.tipo === "gavetas_ext") continue; else if (T[o.tipo] && (T[o.tipo].ferragens || []).some(a => a.por === "conjunto" || a.por === "artigo") && !FRONT.has(o.tipo)) conjunto(o, o.tipo, {});
    // ferragens «por artigo» das peças do interior (ex.: transformador LED)
    for (const lf of leaves) for (const it of lf.node.items) if (((T[it.tipo] || {}).ferragens || []).some(a => a.por === "artigo")) conjunto(it, it.tipo, {LM: lf.w, PM: lf.d, HM: lf.h});
    // lacagem das frentes
    if (m.lacagem) parts.forEach(pt => { if (pt.role === "door" || pt.role === "front" || (pt.role === "estrutura" && (pt.tipo === "rodateto" || pt.tipo === "remate_v" || pt.tipo === "guarnicao"))) pt.lacquer = m.lacagem; });
    // ferragens avulsas do artigo
    if (m.avulsas && m.avulsas.length) parts.push({key: m.id + ":av", name: "Ferragens avulsas", role: "hw", kind: "none", mod: m.id, hw: m.avulsas.map(a => ({grupo: "avulsa", n: (MP[a.ref] || {}).d || a.ref, ref: a.ref, q: +a.q || 0})), sel: {type: "module", mod: m.id}});
    for (const pt of parts) if (pt.sel && pt.sel.type === "item" && !pt.item && pt.sel.item) pt.item = pt.sel.item;
    return {parts, leaves, nodes, tops, rect, cd: CD, errs, S, subs, box: {bx0, bx1, yTop, BASE, zi0}};
  }
  // lista plana: artigos do projeto e os que estão dentro de zonas
  function flat(p) {
    const out = [];
    for (const m of p.modules) {
      const L = layout(p, m), q = m.qty || 1;
      out.push({m, L, top: m, qty: q});
      for (const s of L.subs) out.push({m: s.m, L: s.L, top: m, qty: q, host: s.host, parent: s.parent});
      // recortes de pilar / viga: as placas que o pilar ou a viga atravessam ficam com «buracos» (só para o desenho)
      const all = [L, ...L.subs.map(s => s.L)], voids = all.flatMap(l => l.parts.filter(x => x.role === "void"));
      const ov = (a0, a1, b0, b1) => Math.min(a1, b1) - Math.max(a0, b0);
      if (voids.length) for (const l of all) for (const pt of l.parts) {
        if (pt.kind !== "board" || /^recorte/.test(pt.tipo || "") || pt.role === "door" || pt.role === "front") continue;
        const hs = voids.filter(v => ov(pt.x, pt.x + pt.w, v.x, v.x + v.w) > 1 && ov(pt.y, pt.y + pt.h, v.y, v.y + v.h) > 1 && ov(pt.z, pt.z + pt.d, v.z, v.z + v.d) > 1);
        if (hs.length) pt.holes = hs.map(v => ({x: v.x, y: v.y, z: v.z, w: v.w, h: v.h, d: v.d}));
      }
    }
    return out;
  }

  // ---------- Custeio ----------
  function cost(p, fl) {
    const lines = [], hwLines = {}, manual = [], perMod = {};
    const tot = {placas: 0, orlas: 0, ferragens: 0, acabamentos: 0, producao: 0};
    for (const {m, L, top, qty: q} of fl || flat(p)) {
      const nome = top === m ? m.name : `${top.name} › ${m.name}`;
      let pieces = 0, edgeSides = 0, sum = 0;
      const add = (k, v) => { tot[k] += v * q; sum += v * q; };
      for (const part of L.parts) {
        if (part.cut && part.mat && MP[part.mat]) {
          const S = MP[part.mat], area = part.cut.L * part.cut.W / 1e6, c = area * (1 + (S.desp || 0)) * (S.preco || 0);
          add("placas", c); pieces++;
          const code = String(part.cut.o || "0000").padEnd(4, "0");
          let ce = 0, sides = 0, ml = 0;
          [part.cut.L, part.cut.L, part.cut.W, part.cut.W].forEach((len, i) => {
            const dg = code[i]; if (dg !== "1" && dg !== "2") return;
            sides++; ml += len / 1000;
            const Eo = MP[dg === "1" ? (S.orla04 || S.orla10) : (S.orla10 || S.orla04)];
            if (Eo) ce += len / 1000 * (1 + (Eo.desp || 0)) * (Eo.preco || 0) * (part.cut.T + 4) / 1000;
          });
          edgeSides += sides; if (ce) add("orlas", ce);
          if (!S.preco) manual.push({mod: nome, name: `${part.name}: ${part.mat} sem preço`, q});
          lines.push({mod: nome, q, name: part.name, mat: part.mat, L: Math.round(part.cut.L), W: Math.round(part.cut.W), T: part.cut.T, e: sides, o: code, ml, c: c + ce});
          if (part.lacquer && MP[part.lacquer]) add("acabamentos", area * MP[part.lacquer].preco * (1 + (MP[part.lacquer].desp || 0)));
        }
        for (const h of part.hw || []) {
          const S = h.ref && MP[h.ref];
          if (!S || !S.preco) { manual.push({mod: nome, name: h.n + (h.ref ? ` (${h.ref} sem preço)` : " — sem referência"), q: h.q * q}); continue; }
          add("ferragens", h.q * S.preco * (1 + (S.desp || 0)));
          const k = h.ref; hwLines[k] = hwLines[k] || {ref: k, q: 0, grupos: new Set()}; hwLines[k].q += h.q * q; hwLines[k].grupos.add(h.n);
        }
      }
      const esc = PROD.escaloes.filter(e => pieces >= e.minimo_pecas).pop() || PROD.escaloes[0];
      add("producao", pieces * +esc.corte_por_peca + edgeSides * (+esc.pur_4_lados) / 4);
      perMod[m.id] = (perMod[m.id] || 0) + sum;
      if (top !== m) perMod[top.id] = (perMod[top.id] || 0) + sum;
    }
    const custo = Object.values(tot).reduce((a, b) => a + b, 0), margem = custo * p.margin / 100, total = custo + margem + (+p.adjust || 0);
    return {tot, custo, margem, total, lines, hw: hwLines, manual, perMod};
  }

  // ---------- Regras e avisos ----------
  function check(p, fl) {
    const out = [], W = (level, text, sel, fix) => out.push({level, text, sel, fix});
    fl = fl || flat(p);
    const row = p.modules.filter(inRow).sort((a, b) => a.x - b.x);
    let end = 0;
    row.forEach((m, i) => {
      if (i && m.x < end - 1) W("erro", `${m.name} sobrepõe-se ao artigo anterior (${Math.round(end - m.x)} mm)`, {type: "module", mod: m.id});
      end = Math.max(end, m.x + m.w);
    });
    for (const m of p.modules) { const pf = m.estrutura.find(i => i.tipo === "pes" && i.p.fora === "S"); if (pf && m.elev < pesAlt(p, m, pf)) W("aviso", `${m.name}: pés «por fora» ficam abaixo do chão — suba o artigo ${pesAlt(p, m, pf)} mm (base a ${pesAlt(p, m, pf)} mm do chão) ou ponha os pés «dentro do volume»`, {type: "module", mod: m.id}); }
    for (const m of p.modules) if (p.wall.show && m.elev + m.h > p.wall.h - 10) W("erro", `${m.name}: altura ${m.elev + m.h} mm não cabe no pé-direito (${p.wall.h} mm, folga mín. 10 mm)`, {type: "module", mod: m.id});
    for (const {m, L, top} of fl) {
      const nome = top === m ? m.name : `${top.name} › ${m.name}`, sm = {type: "module", mod: m.id};
      L.errs.forEach(e => W("erro", `${nome}: fórmula com erro — ${e}`, sm));
      if (top === m) {
        if (!m.estrutura.length) W("info", `${nome}: volume vazio — insira laterais, teto, fundo… (janela «Peças do artigo»)`, sm);
        else {
          const has = t => m.estrutura.some(i => i.tipo === t);
          if (!has("lateral")) W("info", `${nome}: sem laterais`, sm);
          if (has("portas") && !has("teto") && m.h > 1200) W("aviso", `${nome}: portas de abrir sem teto`, sm);
        }
      }
      if (m.estrutura.some(i => /^recorte/.test(i.tipo))) W("info", `${nome}: tem recorte de pilar/viga — as peças atravessadas aparecem recortadas no 3D; a lista de peças mantém a medida inteira (mão de obra do recorte a confirmar)`, sm);
      for (const lf of L.leaves) {
        const its = [...lf.node.items].sort((a, b) => a.y - b.y);
        its.forEach((it, k) => {
          const t = T[it.tipo], sel = {type: "item", mod: m.id, leaf: lf.id, item: it.id}, H = itemH(it);
          if (["prateleira", "sapateira"].includes(it.tipo) && lf.w > 900) W("aviso", `${nome}: prateleira com ${Math.round(lf.w)} mm de vão pode fletir — dividir a zona`, sel, {label: "Dividir em 2", act: "split2", leaf: lf.id, mod: m.id});
          if (it.tipo === "varao") {
            const below = its.filter(o => o !== it && o.y + itemH(o) <= it.y).reduce((s, o) => Math.max(s, o.y + itemH(o)), 0);
            if (it.y - below < 900) W("aviso", `${nome}: só ${Math.round(it.y - below)} mm livres por baixo do varão (roupa curta precisa de ≥ 900)`, sel);
          }
          if (it.tipo === "gaveta_int" && m.estrutura.some(i => i.tipo === "portas") && (Math.abs(lf.x - m.x - L.rect.x) < 2 || Math.abs(lf.x + lf.w - (m.x + L.rect.x + L.rect.w)) < 2))
            W("info", `${nome}: gaveta interior junto à lateral com porta de abrir — prever calços para a dobradiça`, sel);
          if (t.minW && lf.w < t.minW) W("aviso", `${t.n} precisa de pelo menos ${t.minW} mm de largura`, sel);
          if (t.maxW && lf.w > t.maxW) W("aviso", `${t.n} com ${Math.round(lf.w)} mm de largura: acima do máximo (${t.maxW})`, sel);
          const nx = its[k + 1];
          if (nx && it.tipo !== "led" && nx.tipo !== "led" && it.y + H > nx.y + 0.5) W("erro", `${nome}: ${t.n} e ${T[nx.tipo].n} sobrepostos`, sel);
          if (it.y + H > lf.h + 0.5) W("erro", `${nome}: ${t.n} sai da zona`, sel);
        });
      }
      L.parts.filter(x => x.door && !x.door.sliding).forEach(d => {
        if (d.w > 620) W("aviso", `${nome}: porta com ${Math.round(d.w)} mm de largura (recomendado ≤ 600)`, d.sel, {label: "Mais 1 porta", act: "door+", mod: m.id});
        if (d.h > 2400) W("info", `${nome}: porta com ${Math.round(d.h)} mm — confirmar empeno`, d.sel);
      });
      { // regra do varao preto: avisar (uma vez por artigo ou bloco) que foi a regra a escolher, e que se pode mudar
        const vp = L.parts.find(x => (x.hw || []).some(h => h.regra === "varao_preto" && h.grupo === "varao"));
        if (vp) { const hv = vp.hw.find(h => h.regra === "varao_preto" && h.grupo === "varao");
          W("info", `${nome}: roupeiro sem portas e caixote que não é branco — pela regra o varão é o preto (${hv.ref} · ${(MP[hv.ref] || {}).d || ""}). Pode escolher outro na peça do varão.`, vp.sel); }
      }
      if (L.parts.some(x => (x.hw || []).some(h => !h.ref || !MP[h.ref] || !MP[h.ref].preco))) W("info", `${nome}: tem ferragens sem referência ou sem preço — a confirmar`, sm);
    }
    if (p.wall.show && end > p.wall.len + 0.5) W("erro", `Os artigos ocupam ${Math.round(end)} mm e a parede tem ${p.wall.len} mm`, null, {label: "Ajustar à parede", act: "fit"});
    else if (p.wall.show && p.wall.len - end > 5 && end > 0) W("info", `Sobram ${Math.round(p.wall.len - end)} mm na parede`, null, {label: "Ajustar à parede", act: "fit"});
    return out;
  }
  function fitWall(p) {
    const floor = p.modules.filter(inRow).sort((a, b) => a.x - b.x), sum = floor.reduce((s, m) => s + m.w, 0); if (!sum) return;
    let x = 0; floor.forEach((m, i) => { m.w = i === floor.length - 1 ? p.wall.len - x : Math.round(m.w * p.wall.len / sum); m.x = x; x += m.w; });
  }
  function repack(p) { let x = 0; p.modules.filter(inRow).sort((a, b) => a.x - b.x).forEach(m => { m.x = x; x += m.w; }); }

  // Comando rápido
  function parseCommand(txt) {
    const s = txt.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
    const num = re => { const r = s.match(re); return r ? +r[1] : null; };
    const dims = s.match(/(\d{3,4})\s*[x×*]\s*(\d{3,4})(?:\s*[x×*]\s*(\d{3,4}))?/);
    let key = "roupeiro";
    if (/estante|aberto/.test(s)) key = "estante"; else if (/sapateir/.test(s)) key = "sapateira";
    else if (/superior|suspens|aereo/.test(s)) key = "superior";
    else if (/inferior|cozinha|base/.test(s)) key = /gavet/.test(s) && !/porta/.test(s) ? "inferior_gav" : "inferior";
    else if (/coluna/.test(s)) key = "coluna"; else if (/vazio|peca a peca/.test(s)) key = "vazio";
    const m = TEMPLATES[key].make();
    if (dims) { m.h = +dims[1]; m.w = +dims[2]; if (dims[3]) m.d = +dims[3]; } // Altura × Largura × Profundidade
    const qty = num(/^(\d+)\s*(?:x\s)?\s*[a-z]/), portas = num(/(\d+)\s*portas?/), gav = num(/(\d+)\s*gavet/), prat = num(/(\d+)\s*prateleir/), vaos = num(/(\d+)\s*(?:vaos|divis|colunas|zonas)/);
    const drop = t => { m.estrutura = m.estrutura.filter(i => i.tipo !== t); };
    if (/sem portas?/.test(s)) { drop("portas"); drop("portas_correr"); }
    else if (/correr/.test(s)) { drop("portas"); drop("portas_correr"); m.estrutura.push(inst("portas_correr", {n: portas || 2})); }
    else if (portas != null) { drop("portas"); m.estrutura.push(inst("portas", {n: portas})); }
    if (gav != null && key !== "inferior_gav") { drop("gavetas_ext"); m.estrutura.push(inst("gavetas_ext", {n: gav, alt: key === "inferior" ? 254 : 190})); }
    if (/pes/.test(s)) { drop("rodape"); drop("pes"); m.estrutura.push(inst("pes", {alt: 100})); }
    if (/rodateto|remate/.test(s)) m.estrutura.push(inst("rodateto", {alt: 70}));
    if (vaos && vaos > 1) m.root = cols(vaos);
    const first = m.root.kids ? m.root.kids[0] : m.root;
    const H = layout({vs: CAT.valueset}, m).rect.h;
    if (prat != null) { first.items = first.items.filter(i => i.tipo !== "prateleira"); for (let i = 1; i <= prat; i++) first.items.push(item("prateleira", Math.round(H * i / (prat + 1) - 9))); }
    if (/varao/.test(s) && !first.items.some(i => i.tipo === "varao")) first.items.push(item("varao", Math.max(0, H - 520)));
    if (/led/.test(s) && !/sem led/.test(s) && !first.items.some(i => i.tipo === "led")) first.items.push(item("led", H - 12));
    if (/sem led/.test(s)) walk(m.root, n => { if (n.items) n.items = n.items.filter(i => i.tipo !== "led"); });
    if (/carvalho/.test(s)) m.vs.frente = "PLC0043";
    if (/branco|lacad/.test(s)) m.vs.frente = "PLC0056";
    if (/lacad/.test(s)) m.lacagem = "ACB0001";
    const nm = s.match(/["“](.+?)["”]/); if (nm) m.name = nm[1];
    return {modules: Array.from({length: Math.min(qty || 1, 12)}, (_, i) => { const c = reid(clone(m)); if (qty > 1) c.name = m.name + " " + (i + 1); return c; })};
  }
  function reid(m) {
    m.id = uid("m"); delete m.dentro; delete m.zin; delete m.dzona;
    delete m.martelo; delete m.martelo_preco; delete m.pedido; delete m.refaz;
    m.estrutura.forEach(i => { i.id = uid("e"); });
    walk(m.root, n => { n.id = uid("v"); if (n.items) n.items.forEach(i => { i.id = uid("p"); }); if (n.sub) reid(n.sub); });
    return m;
  }
  // ficheiros e projetos gravados por versões anteriores: preencher o que falta
  function migrate(p) {
    const antes4 = (p.versao || 3) < 4 && !p.novo;
    eachMod(p, m => {
      if (antes4) m.estrutura.forEach(o => { if (o.tipo === "portas" && o.p && +o.p.fc === 2 && +o.p.fb === 2) { o.p.fc = 10; o.p.fb = 10; } });
      if (m.z == null) m.z = 0; if (m.rot == null) m.rot = 0; m.vs = m.vs || {}; m.avulsas = m.avulsas || []; m.ops = m.ops || [];
      // pés de desenhos antigos: 100 era o valor de fábrica (passa a seguir a ferragem); outra altura foi escrita à mão
      m.estrutura.forEach(o => { if (o.tipo === "pes" && o.p && o.p.auto == null) o.p.auto = o.p.alt == null || +o.p.alt === 100 ? "S" : "N"; });
      const fix = o => { o.p = {...defaults(o.tipo), ...(o.p || {})}; o.adj = o.adj || {}; o.ferr = o.ferr || {}; };
      // guarnicoes desenhadas a 11-12 antes da troca de nomes (aba do lado de fora): a que estava como «direita» era a
      // da esquerda e a «de cima» a de baixo; trocam de posicao e o desenho fica igual
      m.estrutura.forEach(o => { if (o.tipo === "guarnicao" && !o.gv) { if (o.p && o.p.lg === 0) o.p.pos = ({E: "D", D: "E", C: "B", B: "C"})[o.p.pos] || o.p.pos; o.gv = 2; } });
      m.estrutura = m.estrutura.filter(o => T[o.tipo]); m.estrutura.forEach(fix);
      walk(m.root, n => { if (n.items) { n.items = n.items.filter(o => T[o.tipo]); n.items.forEach(fix); } if (n.kids && !n.ratio) n.ratio = n.kids.map(() => 1); });
    });
    p.fav = p.fav || []; p.versao = 5; return p;
  }
  // Insere uma peça de estrutura respeitando «único» / «único por lado» / grupos exclusivos
  function addInst(m, tipo, p = {}) {
    const t = T[tipo];
    if (t.unico_por) { const v = p[t.unico_por] || defaults(tipo)[t.unico_por]; if (m.estrutura.some(i => i.tipo === tipo && i.p[t.unico_por] === v)) return {erro: `${t.n} (${t.params[t.unico_por].op[v]}) já existe`}; }
    else if (t.unico && m.estrutura.some(i => i.tipo === tipo)) return {erro: `${t.n} já existe neste artigo`};
    if (t.grupo_unico) {
      const other = m.estrutura.find(i => T[i.tipo].grupo_unico === t.grupo_unico && i.tipo !== tipo);
      if (other) m.estrutura = m.estrutura.filter(i => i !== other);
    }
    const o = inst(tipo, p);
    // variante por defeito ao inserir a mao (ex.: Lateral [2011]); os modelos ja feitos trazem a deles
    const vd = t.vm_def && (t.vm || []).find(v => v.cod === t.vm_def); if (vd) { o.vm = vd.cod; o.orla = vd.orla; }
    if (tipo === "guarnicao") o.gv = 2;
    m.estrutura.push(o); return {inst: o};
  }

  return {CAT, T, MP, PROD, FRONT, uid, clone, clamp, leaf, item, inst, itemH, artigo, caixa, cols, TEMPLATES, BOARDS, boardsAll, mpByTipo, decor, esp, isBoard,
    newProject, walk, eachMod, findMod, findNode, findItem, findInst, splitLeaf, divide, redivide, parseDiv, divExpr, mergeAt, joinGroup, collectItems, putSub, takeSub,
    layout, flat, cost, check, fitWall, repack, parseCommand, reid, migrate, addInst, vsGet, matFor, foot, inRow, defaults, pesAlt, REGRAS, matPadrao, ferrPadrao, hasFronts, corBranca, ticTac, ePuxadorTicTac, ePuxadorJ, puxadorJ, puxadorJGaveta};
})();
