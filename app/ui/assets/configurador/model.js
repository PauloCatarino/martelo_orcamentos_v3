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
  T.varao_extraivel={n:"Varão extraível",cat:"interior",forma:"barra",coloc:"vao",eixos:"xyz",h:40,
    params:{},medidas:{},ferragens:[],ajuda:"Montagem ao centro, no sentido da profundidade. Escolha um conjunto nas Matérias-Primas."};
  const remates=["rodape","rodape_pvc","rodateto"];
  // O catálogo antigo só tinha o perfil frontal. As quatro faces são independentes.
  T.rodape_pvc.unico_por="pos";
  T.rodape_pvc.params.pos=T.rodape.params.pos;
  const FRONT = new Set(["portas", "portas_correr", "gavetas_ext"]);
  // peças que se podem partir em pedaços («Dividir», o.div) quando não cabem na placa
  const DIVIDE = new Set(["lateral", "lateral_acab", "teto", "fundo", "costas", "painel", "rodape", "rodateto"]);
  // Cabe na placa do material? Regra do plano de corte (plano_corte.py, rotacao=True): a peça pode rodar na placa.
  // Material sem medidas de placa conhecidas: não se sabe, por isso cabe.
  function cabeNaPlaca(L, W, mp) {
    const c = +(mp && mp.comp) || 0, l = +(mp && mp.larg) || 0;
    return !(c > 0 && l > 0) || (L <= c + 0.5 && W <= l + 0.5) || (W <= c + 0.5 && L <= l + 0.5);
  }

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
  // Apenas nas novas instâncias. Os projetos anteriores conservam as suas escolhas.
  function inst(tipo, p = {}) {
    const o={id:uid("e"),tipo,p:defaults(tipo),mat:null,adj:{},ferr:{}};
    if(tipo==="portas") Object.assign(o.p,{cobre_b:"S",cobre_c:"S"});
    if(tipo==="remate_v") {
      Object.assign(o.p,{lr:100,rodar:"S"});
      Object.assign(o,{vm:"REMATE_VERTICAL_2222",orla:"2222"});
    }
    Object.assign(o.p,p);
    return o;
  }
  const item = (tipo, y, p = {}) => ({id: uid("p"), tipo, y, p: {...defaults(tipo), ...p}, mat: null, adj: {}, ferr: {}});
  function itemH(it) { const t = T[it.tipo]; return (it.p && it.p.alt) || t.h || 19; }

  function caixa(o = {}) {
    const E = [inst("lateral", {lado: "E"}), inst("lateral", {lado: "D"}), inst("teto"), inst("fundo"), inst("costas")];
    if (o.pes) E.push(inst("pes", {alt: o.pes})); else if (o.rod !== 0) E.push(inst("rodape", {alt: o.rod || 75}));
    if (o.gav) E.push(inst("gavetas_ext", {n: o.gav, alt: o.gavAlt ?? 190}));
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
  // A expressão lê-se do topo para a base. No desenho os índices começam em baixo.
  function planoGavetas(d, altura, n) {
    if(!d) return null;
    const erro=msg=>({erro:msg});
    if(n<1) return erro("Selecione pelo menos uma gaveta.");
    const expr=String(d.expr).trim(), termos=expr==="1"?[{r:1}]:parseDiv(expr);
    if(!termos || !Number.isFinite(altura)) return erro("Divisão inválida. Use 1:1:1 ou 150mm:1:1.");
    const intercalada=termos.length===2*n+1 && termos.every((t,i)=>i%2 || t.mm!=null);
    const fr=intercalada?termos.filter((_,i)=>i%2):termos;
    if(fr.length!==n) return erro("A divisão tem de corresponder às "+n+" gaveta(s) da zona.");
    const folgas=intercalada ? termos.filter((_,i)=>!(i%2)).map(t=>t.mm===ZERO?0:t.mm) :
      [d.topo,...Array(n-1).fill(d.entre),d.base];
    const livre=altura-folgas.reduce((a,b)=>a+b,0)-fr.reduce((a,b)=>a+(b.mm||0),0);
    const peso=fr.reduce((a,b)=>a+(b.r||0),0);
    if(!(livre>0 && peso>0)) return erro("As alturas e folgas excedem o espaço da zona.");
    let y=altura-folgas[0];
    const filas=fr.map((t,i)=>{
      const h=t.mm||livre*t.r/peso;
      y-=h;
      const fila={y,h};
      y-=folgas[i+1];
      return fila;
    }).reverse();
    if(filas.some(f=>!Number.isFinite(f.h)||f.h<35)) return erro("Uma frente ficou com menos de 35 mm. Reveja a divisão.");
    return {filas,folgas,intercalada};
  }

  // Fichas de caixa. As peças e orlas continuam a vir do catálogo e da variante aplicada.
  const FICHAS_GAVETA={
    N:{minAlt:70}, F:{minAlt:70}, M:{minAlt:70,metal:true}, C:{minAlt:35}
  };
  function gavetaLocal(o,i) {
    const caixa=o.caixas?.[i], local=o.opcoesGaveta?.[i];
    if(!caixa && !local) return o;
    const ferr={...o.ferr};
    if(local?.pux) ferr.puxador={...ferr.puxador,off:local.pux==="nao"};
    if(local?.guia) ferr.corredica={...ferr.corredica,ref:local.guia,off:false};
    return {...o,vm:caixa||local?.pux?null:o.vm,p:{...o.p,caixa:caixa||o.p.caixa},ferr};
  }

  function interioresDistribuidos(node,altura,avisos) {
    if(!node.distribGav) return node.items;
    const gav=node.items.filter(t=>t.tipo==="gaveta_int").sort((a,b)=>a.y-b.y);
    if(!gav.length) return node.items;
    const plano=planoGavetas(node.distribGav,altura,gav.length);
    if(plano.erro || node.items.some(t=>!["gaveta_int","led"].includes(t.tipo))) {
      avisos?.push(plano.erro||"Há outras peças na zona das gavetas. Reveja a divisão.");
      return node.items;
    }
    return node.items.map(t=>{
      if(t.tipo!=="gaveta_int") return t;
      const {y,h}=plano.filas[gav.indexOf(t)];
      return {...t,y,p:{...t.p,alt:h}};
    });
  }

  const divExpr = node => node.kids.map((_, i) => node.sizes[i] ? (node.sizes[i] < 0.5 ? "0" : Math.round(node.sizes[i] * 10) / 10 + "mm") : String((node.ratio || [])[i] || 1)).join(":");
  function divide(m, leafId, dir, expr, virt) {
    const parts = parseDiv(expr), f = findNode(m, leafId); if (!parts || !f || f.node.kids) return null;
    const kids = parts.map(() => leaf([])); kids[0].items = f.node.items; if (f.node.sub) kids[0].sub = f.node.sub;
    const node = {id: f.node.id, dir, sizes: parts.map(t => t.mm || null), ratio: parts.map(t => t.r || 1), kids, adj: {}, virt: !!virt};
    if (f.node.rec) node.rec = f.node.rec; // os recuos da zona ficam no grupo que a substitui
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
  function cantoCego(lado) {
    const estrutura=caixa({pes:75,portas:1,dob:lado});
    const porta=estrutura.find(o=>o.tipo==="portas");
    Object.assign(porta.p,{cobre_b:"S",cobre_c:"S"});
    porta.ferr.dobradica={prioridade:3};
    for(const lat of estrutura.filter(o=>o.tipo==="lateral")) Object.assign(lat,{vm:"LATERAL_2011",orla:"2011"});
    const costas=estrutura.find(o=>o.tipo==="costas");
    Object.assign(costas,{vm:"COSTA_ONS_0000",orla:"0000"});
    costas.p.tipo="onset";
    estrutura.find(o=>o.tipo==="pes").ferr.pe={q:6};
    const cego=Object.assign(inst("lateral",{lado}),{cego:true,vm:"LATERAL_2011",orla:"2011"});
    const remate=inst("remate_v",{lado,lr:150,rodar:"N"});
    remate.canto=true;
    estrutura.push(cego,remate);
    const itens=[300,700,1100,1500,1950].map((y,i)=>({
      ...item("prateleira",y), parcial:i>0 && i<4
    }));
    itens.push(item("varao",1880));
    return artigo({name:"Canto cego "+(lado==="E"?"esquerdo":"direito"),w:1000,h:2600,d:600,
      estrutura,root:leaf(itens),canto:{lado,largura:580,topo:70}});
  }
  function lavandaria() {
    const estrutura=caixa({pes:100,portas:1}).filter(o=>!["teto","costas"].includes(o.tipo));
    for(const o of estrutura) {
      if(o.tipo==="lateral") Object.assign(o,{vm:"LATERAL_2111",orla:"2111"});
      if(o.tipo==="fundo") Object.assign(o,{vm:"FUNDO_2200+PES",orla:"2200"});
    }
    estrutura.push(Object.assign(inst("painel",{orient:"F"}),{
      costaTanque:true,como:"lateral",vm:"LATERAL_2222",orla:"2222"}));
    return artigo({name:"Lavandaria · Tanque Sanidusa",w:600,h:850,d:600,estrutura,
      lavandaria:{tanque:"",resguardo:"",barra:"",suporte:""}});
  }
  // Lavandaria · coluna alta para canto cego. São dois caixotes: o de baixo com as laterais a 1900 mm e o de cima com
  // o que sobra. O artigo leva os pés, a porta (altura total, dobradiça de canto = prioridade 3) e o painel de canto
  // (material das frentes, largura fixa: quando a largura do móvel muda, quem muda é a porta). Cada caixote leva a
  // sua lateral de canto (material do caixote, largura fixa). O caixote de cima vai montado de fábrica (35 min).
  function colunaCantoLavandaria(lado) {
    const caixote=(nome,itens)=>{
      const E=caixa({rod:0});
      for(const o of E) {
        if(o.tipo==="lateral") Object.assign(o,{vm:"LATERAL_2011",orla:"2011"});
        if(o.tipo==="costas") { Object.assign(o,{vm:"COSTA_ONS_0000",orla:"0000"}); o.p.tipo="onset"; }
      }
      E.push(Object.assign(inst("lateral",{lado}),{cego:true,vm:"LATERAL_2000",orla:"2000"}));
      return artigo({name:nome,w:1160,h:600,d:560,estrutura:E,root:leaf(itens||[]),
        canto:{lado,largura:640,lateral:530,topo:0,aberto:true,semRemate:true}});
    };
    const baixo=caixote("Caixote de baixo",[360,740,1120,1500].map(y=>({...item("prateleira",y),parcial:true})));
    const cima=caixote("Caixote de cima");
    const pes=inst("pes",{alt:100}); pes.ferr.pe={q:6,prioridade:2};
    const porta=inst("portas",{n:1,dob:lado}); Object.assign(porta.p,{cobre_b:"N",cobre_c:"S"});
    porta.ferr.dobradica={prioridade:3};
    const painel=inst("remate_v",{lado,lr:640,rodar:"N",sobe:100}); painel.canto=true;
    return artigo({name:"Lavandaria · coluna de canto "+(lado==="E"?"esquerda":"direita"),w:1160,h:2500,d:600,
      estrutura:[pes,porta,painel],canto:{lado,largura:640,topo:0,painel:true,caixotes:true},
      ops:[{d:"MONTAGEM MODULO DE CIMA (DE FABRICA)",maq:"MANUAL",min:35,q:1}],
      root:{id:uid("v"),dir:"h",virt:true,sizes:[1900,null],ratio:[1,1],adj:{},kids:[withSub(baixo),withSub(cima)]}});
  }
  // Lavandaria · módulos simples (14-12-2026): laterais 2111, teto 2100, fundo 2200 e costa inset. Os pés vão pela
  // prioridade 2 (pé boné), como na coluna de canto. Cada módulo leva a sua operação manual de montagem.
  function caixoteLavandaria(o={}) {
    const E=caixa({rod:0,portas:o.portas,dob:o.dob||"E"});
    for(const x of E) {
      if(x.tipo==="lateral") Object.assign(x,{vm:"LATERAL_2111",orla:"2111"});
      if(x.tipo==="teto") Object.assign(x,{vm:"TETO_2100",orla:"2100"});
      if(x.tipo==="fundo") Object.assign(x,{vm:"FUNDO_2200",orla:"2200"});
      if(x.tipo==="costas") {
        // Superiores de parede: costa inset sem pendurais (fixam-se à parede pelas travessas).
        Object.assign(x,{vm:"COSTA_INS_0000+RASGO",orla:"0000"});
        x.p.tipo="inset"; if(o.parede) x.p.recuo=20;
      }
      if(x.tipo==="portas" && o.pes) x.p.cobre_b="N";
    }
    if(o.pes) { const pes=inst("pes",{alt:o.pes}); pes.ferr.pe={q:4,prioridade:2}; E.push(pes); }
    return E;
  }
  const montagemLav=min=>[{d:"MONTAGEM MODULO",maq:"MANUAL",min,q:1}];
  function lavInferior() {
    return artigo({name:"Lavandaria · inferior 1 porta",tit:"Módulo inferior de lavandaria 1 porta",w:600,h:880,d:600,estrutura:caixoteLavandaria({portas:1,pes:80}),
      root:leaf([item("prateleira",390)]),ops:montagemLav(30)});
  }
  // Superior de parede: atrás da costa leva 2 travessas verticais [2200] e por baixo um fundo de acabamento [2222].
  // Os remates esquerdo e direito não entram: aplicam-se no desenho, conforme o sítio.
  function lavSuperior(n) {
    const E=caixoteLavandaria({portas:n,parede:true});
    for(const lado of ["travE","travD"]) E.push(Object.assign(inst("painel",{orient:"F"}),{vm:"TRAVESSA_2200",orla:"2200",segue:lado}));
    E.push(Object.assign(inst("painel",{orient:"H"}),{como:"fundo",vm:"FUNDO_ACABAMENTO_2222",orla:"2222",segue:"fundoAcab"}));
    return artigo({name:"Lavandaria · superior "+n+(n>1?" portas":" porta"),tit:"Módulo superior de parede "+n+(n>1?" portas":" porta"),w:n>1?1000:600,h:900,d:350,elev:1500,estrutura:E,
      root:n>1?cols(2,()=>[item("prateleira",420)]):leaf([item("prateleira",420)]),ops:montagemLav(30)});
  }
  function lavDespenseiro() {
    return artigo({name:"Lavandaria · coluna despenseiro 1 porta",tit:"Coluna alta despenseiro 1 porta",w:600,h:2500,d:600,estrutura:caixoteLavandaria({portas:1,pes:80}),
      // 5 prateleiras amovíveis pelo divisor 1:1:1:1:1:1 (mais fácil de editar)
      root:{id:uid("v"),dir:"h",pt:"prateleira",sizes:Array(6).fill(null),ratio:Array(6).fill(1),adj:{},kids:Array.from({length:6},()=>leaf([]))},ops:montagemLav(40)});
  }
  // Coluna da máquina: em baixo um caixote com o gavetão (300 mm) e a gaveta de correr (frente de 70 mm, fundo e
  // corrediça); em cima o caixote da máquina, em acabamento [2222], com o fundo de alumínio de proteção.
  function lavMaquina() {
    const EB=caixoteLavandaria();
    EB.push(Object.assign(inst("gavetas_ext",{n:2,alt:300}),{alturas:{0:300,1:70},caixas:{1:"C"}}));
    const baixo=artigo({name:"Gavetão + gaveta de correr",w:650,h:370,d:600,estrutura:EB});
    const EC=caixa({rod:0}).filter(x=>x.tipo!=="costas");
    for(const x of EC) {
      if(x.tipo==="lateral") Object.assign(x,{vm:"LATERAL_ACABAMENTO_2222",orla:"2222"});
      if(x.tipo==="teto") Object.assign(x,{vm:"TAMPO_ACABAMENTO_2222",orla:"2222"});
      if(x.tipo==="fundo") Object.assign(x,{vm:"FUNDO_ACABAMENTO_2222",orla:"2222"});
    }
    const cima=artigo({name:"Caixote da máquina",w:650,h:960,d:600,estrutura:EC,maquina:true,
      lavandaria:{resguardo:"",partes:["resguardo"]}});
    const pes=inst("pes",{alt:80}); pes.ferr.pe={q:4,prioridade:2};
    // Montagem própria deste módulo (decisão do Paulo, 14-12-2026): gaveteiro 30 min e 15 min por gaveta.
    return artigo({name:"Lavandaria · coluna máquina + gavetão",tit:"Coluna para máquina de lavar com gavetão e gaveta de correr",w:650,h:1410,d:600,estrutura:[pes],
      ops_auto:false,ops:[{d:"MONTAGEM GAVETEIRO",maq:"MANUAL",min:30,q:1},{d:"MONTAGEM GAVETA",maq:"MANUAL",min:15,q:2}],
      root:{id:uid("v"),dir:"h",virt:true,sizes:[370,null],ratio:[1,1],adj:{},kids:[withSub(baixo),withSub(cima)]}});
  }
  function opcoesLavandaria(m,top=m) {
    const r=REGRAS, item=r.opsItem?.[top.martelo?.item_id]||{};
    const keys=Object.keys({...r.vsm,...r.ops,...r.prioridades,...item,...top.vsGrupos,...m.vsGrupos,...top.vsChaves,...m.vsChaves});
    const tipo={barra:/^FERRAGEM_(?:PERFIL_?(?:LL|LAVA)|BARRA.*ALBEAM)/,suporte:/TERMINAIS.*(?:LL|LAVA)|SUPORTE.*ALBEAM/,resguardo:/FUNDO_ALUMINIO/,tanque:/TANQUE/};
    return Object.entries(tipo).filter(([id])=>!m.lavandaria.partes || m.lavandaria.partes.includes(id)).map(([id,regra])=>{
      const opcoes=[];
      for(const ch of keys.filter(k=>regra.test(k))) {
        const lista=m.vsGrupos?.[ch]||top.vsGrupos?.[ch]||item[ch]||r.prioridades?.[ch]||r.ops?.[ch]||[];
        const local=m.vsChaves?.[ch]||top.vsChaves?.[ch]||(!lista.length && (r.itens?.[top.martelo?.item_id]?.[ch]||r.vsm[ch]));
        for(const x of local?[{ref:local,p:1,nome:MP[local]?.d},...lista.filter(y=>y.p>1)]:lista)
          if(x.ref && !opcoes.some(y=>y.ref===x.ref)) opcoes.push({...x,nome:x.nome||MP[x.ref]?.d||x.ref});
      }
      const candidatas=opcoes.filter(x=>id==="resguardo"?
        String(x.nome).match(/(?:^|[^0-9])([1-9][0-9]{2,3})(?![0-9])/g)?.some(t=>Number(t.replace(/[^0-9]/g,""))===m.w)
        :Number(x.p)===1);
      const auto=candidatas.length===1?candidatas[0].ref:"";
      return {id,opcoes,auto,ref:m.lavandaria[id]||auto};
    });
  }
  // Lavandaria em L (proposta para o Paulo validar, 14-12-2026). Um item é um artigo a direito, por isso o L são dois
  // artigos: no 3D roda-se o do lado direito; no custeio ficam dois itens. Interiores L166 19 mm, costas L166 8 mm,
  // frentes MDF B3002, pés boné H120 e rodapé PVC/alumínio H120. Sem gavetas.
  const VS_LAV_REFS={corpo:"PLC0029",frente:"PLC0056",costas:"PLC0027",rodape_pvc:"FER0065"};
  // só entram as referências que existem nas matérias-primas deste posto; o resto segue o ValueSet do orçamento
  const vsLavL=()=>Object.fromEntries(Object.entries(VS_LAV_REFS).filter(([,r])=>MP[r]));
  const mpLav=r=>MP[r]?r:null;
  function lavNoL(a,w,d,rodape) {
    const acerta=m=>{ m.vs=vsLavL();
      for(const o of m.estrutura||[]) if(o.tipo==="pes") { o.p.alt=120; o.ferr.pe=mpLav("FER0059")?{q:(o.ferr.pe&&o.ferr.pe.q)||4,ref:"FER0059"}:{q:(o.ferr.pe&&o.ferr.pe.q)||4,prioridade:2}; }
      if(m.root) walk(m.root,n=>{ if(n.sub) { n.sub.d=Math.min(n.sub.d,d); acerta(n.sub); } }); };
    a.w=w; a.d=d; acerta(a);
    if(rodape) a.estrutura.push(inst("rodape_pvc",{alt:120,frente_pes:"S"}));
    return withSub(a);
  }
  const zonasV=(sizes,kids)=>({id:uid("v"),dir:"v",virt:true,sizes,ratio:sizes.map(()=>1),adj:{},kids});
  function lavandariaLEsquerda() {
    const D=630;
    const espaco=()=>withSub(artigo({name:"Espaço da máquina",w:610,h:850,d:D,estrutura:[],maquina:true,vs:vsLavL()}));
    // em baixo: 2 máquinas + tanque; por cima, o varão a todo o comprimento (sem tampo)
    const baixo=zonasV([610,610,null],[espaco(),espaco(),lavNoL(lavandaria(),600,D,true)]);
    const maquinas={id:uid("v"),dir:"h",virt:true,sizes:[850,null],ratio:[1,1],adj:{},kids:[baixo,leaf([item("varao",1000)])]};
    // canto cego à direita: porta de 540 e 550 tapados pelo lado direito do L
    const canto=colunaCantoLavandaria("D");
    const larguraCanto=m=>{ if(m.canto) m.canto.largura=550; for(const o of m.estrutura||[]) if(o.tipo==="remate_v" && o.canto) o.p.lr=550;
      if(m.root) walk(m.root,n=>{ if(n.sub) larguraCanto(n.sub); }); };
    larguraCanto(canto);
    return artigo({name:"Lavandaria em L · lado esquerdo",tit:"Lavandaria em L, lado esquerdo: remate, 2 máquinas, tanque, 2 colunas de prateleiras e coluna de canto cego",
      w:4070,h:2500,d:D,vs:vsLavL(),
      // rodapé só à frente dos módulos com pés (tanque e colunas); as máquinas assentam no chão.
      // Na coluna de canto o rodapé visível são 490 mm (até ao lado direito do L): vai como ferragem solta.
      estrutura:[inst("remate_v",{lado:"E",lr:100,rodar:"N"})],
      avulsas:[{ref:"FER0065",q:0.49}].filter(a=>MP[a.ref]),
      root:zonasV([1820,530,530,null],[maquinas,lavNoL(lavDespenseiro(),530,D,true),lavNoL(lavDespenseiro(),530,D,true),lavNoL(canto,1090,D)])});
  }
  function lavandariaLDireita() {
    const D=600;
    // módulo aberto, todo em material de acabamento (MDF B3002, para lacar), sem portas, com 5 prateleiras amovíveis
    const E=caixoteLavandaria({pes:120});
    for(const x of E) {
      if(x.tipo==="lateral") Object.assign(x,{vm:"LATERAL_ACABAMENTO_2222",orla:"2222"});
      if(x.tipo==="teto") Object.assign(x,{vm:"TAMPO_ACABAMENTO_2222",orla:"2222"});
      if(x.tipo==="fundo") Object.assign(x,{vm:"FUNDO_ACABAMENTO_2222",orla:"2222"});
      if(x.tipo!=="pes") x.mat=mpLav("PLC0056");
    }
    const aberto=artigo({name:"Módulo aberto para lacar",w:660,h:2500,d:D,estrutura:E,ops:montagemLav(40),
      root:{id:uid("v"),dir:"h",pt:"prateleira",sizes:Array(6).fill(null),ratio:Array(6).fill(1),adj:{},kids:Array.from({length:6},()=>leaf([]))}});
    const abertoZona=lavNoL(aberto,660,D);
    // as prateleiras também são em MDF B3002
    if(mpLav("PLC0056")) { abertoZona.sub.vs.corpo="PLC0056"; aberto.root.sx=Object.fromEntries([0,1,2,3,4].map(i=>[i,{mat:"PLC0056"}])); }
    return artigo({name:"Lavandaria em L · lado direito",tit:"Lavandaria em L, lado direito: 2 colunas de prateleiras e módulo aberto para lacar",
      w:1960,h:2500,d:D,vs:vsLavL(),
      estrutura:[inst("rodape_pvc",{alt:120,frente_pes:"S"})],
      // dobra do rodapé na lateral de acabamento (0,6 m) e 2 cantos (o do L e o da dobra); o canto H120 ainda não existe: vai o de H150
      avulsas:[{ref:"FER0065",q:0.6},{ref:"FER0064",q:2}].filter(a=>MP[a.ref]),
      root:zonasV([650,650,null],[lavNoL(lavDespenseiro(),650,D),lavNoL(lavDespenseiro(),650,D),abertoZona])});
  }
  // Fichas dos sistemas de portas de correr. dh = quanto a porta tem a menos do que a altura interior; prof = o que o
  // sistema tira à profundidade do interior; calhas = por cima e por baixo; amortecedores = peças desenhadas (o custeio conta 1 conjunto esq/dir por porta).
  const SISTEMAS_CORRER = {F2: {n: "Emuca FLOW 2", dh: 12, rec: 7.75, entre: 9, int: 13, calhas: 2, amortecedores: 4, cuSup: ["FER0055"], cuInf: ["FER0056"], pesoMax: 50, largMin: 400, largMax: 1100, ga: 20, gp: 160, ench: 160,
    prof(e) { return this.rec + 2 * e + this.entre + this.int; }}}; // medidas lidas na imos_LE2 (29-12): recuo da porta da frente, folga entre filas, folga ate ao interior
  const TEMPLATES = {
    lavLEsq:{n:"Lavandaria em L · lado esquerdo (4070 × 630)",cat:"Lavandarias",make:lavandariaLEsquerda},
    lavLDir:{n:"Lavandaria em L · lado direito (1960 × 600)",cat:"Lavandarias",make:lavandariaLDireita},
    // «1 porta + tanque Sanidusa» saiu da Biblioteca a pedido do Paulo (14-12-2026): vale a cópia que ele editou.
    // A função fica para os desenhos já gravados e para os ensaios.
    lavandaria:{n:"1 porta + tanque Sanidusa",cat:"Lavandarias",make:lavandaria},
    lavColunaE:{n:"Coluna alta canto cego esquerdo",cat:"Lavandarias",make:()=>colunaCantoLavandaria("E")},
    lavColunaD:{n:"Coluna alta canto cego direito",cat:"Lavandarias",make:()=>colunaCantoLavandaria("D")},
    lavInf1:{n:"Inferior 1 porta",cat:"Lavandarias",make:lavInferior},
    lavMaq:{n:"Coluna máquina + gavetão + gaveta de correr",cat:"Lavandarias",make:lavMaquina},
    lavSup1:{n:"Superior de parede 1 porta",cat:"Lavandarias",make:()=>lavSuperior(1)},
    lavSup2:{n:"Superior de parede 2 portas",cat:"Lavandarias",make:()=>lavSuperior(2)},
    lavDesp:{n:"Coluna alta despenseiro 1 porta",cat:"Lavandarias",make:lavDespenseiro},
    lavObjMaq:{n:"Máquina de lavar (só desenho, fora do custeio)",cat:"Lavandarias",make:()=>artigo({name:"Máquina de lavar",w:600,h:850,d:600,objeto:"maquina"})},
    cantoE:{n:"Canto cego esquerdo",cat:"Roupeiros",make:()=>cantoCego("E")},
    cantoD:{n:"Canto cego direito",cat:"Roupeiros",make:()=>cantoCego("D")},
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
    if (f.node.rec) merged.rec = f.node.rec;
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
  function chaveTextura(ch,ref,prioridade) {
    return JSON.stringify([ch,ref,Number(prioridade)||1]);
  }
  function nomeLocal(m,ch,ref,prioridade,opcoes,gravadas) {
    if(!ch || !ref) return "";
    const local=m.vsLocal?.[ch];
    if(local?.ref_le===ref) return local.descricao_no_orcamento||local.nome_opcao||"";
    const item=m.vsGrupos?.[ch]||opcoes?.[ch]||REGRAS.opsItem?.[m.martelo?.item_id]?.[ch];
    const guardada=(gravadas||m.texturas3d)?.[chaveTextura(ch,ref,prioridade)];
    const nome=lista=>lista?.find(x=>x.ref===ref && (!prioridade||Number(x.p)===Number(prioridade)))?.nome;
    const atual=nome(item);
    if(atual && atual!==ref && !/^PLACAS? LIVRES?$/i.test(atual.trim())) return atual;
    if(typeof guardada==="string" && guardada) return guardada;
    return [atual,nome(REGRAS.prioridades?.[ch]),nome(REGRAS.ops?.[ch])].find(x=>x && x!==ref)||"";
  }
  function vsGet(p, m, key, n = 0) {
    if (key.startsWith("@")) {
      const chave = key.slice(1), simples = simplesDe(chave);
      if (m.vsChaves?.[chave]) return m.vsChaves[chave];
      if (simples && m.vs?.[simples] && n < 4) return vsGet(p, m, simples, n + 1);
      return REGRAS.itens?.[m.martelo?.item_id]?.[chave] || REGRAS.vsm[chave];
    }
    const exata = (REGRAS.mapa[key] || []).find(c => m.vsChaves?.[c]);
    // «corpo» usa a lateral como referência de espessura e dos remates sem portas.
    // Uma escolha isolada para o teto ou fundo nunca define o caixote inteiro.
    if (exata && (key !== "corpo" || exata==="MATERIAL_LATERAIS" || exata==="MATERIAL_CAIXOTE"))
      return m.vsChaves[exata];
    return vsGeral(p,m,key,n);
  }
  // Escolha comum ao grupo, sem aplicar a exceção de outra linha.
  function vsGeral(p,m,key,n=0) {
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
    const v = REGRAS.variante ? REGRAS.variante(o || {}, (o && o.como) || tipoKey) : null, pref = !(o && o.como) && T[tipoKey]?.chave_material, // linha propria da peca (porta de correr), se o ValueSet a tiver
      chave = (pref && !semFr && vsmGet(vsmI, pref) ? pref : null) || (v && REGRAS.chaves[v.cod]) || null;
    if (semFr && (key === "frente" || /ACABAMENTO|REMATES|RODAPES|RODATETOS|FRENTES|PORTAS/.test(chave || ""))) return {ref: vsGet(p, m, "corpo"), chave, regra: "sem_frentes"};
    if (chave) {
      if (m.vsChaves?.[chave]) return {ref: m.vsChaves[chave], chave};
      const simples = simplesDe(chave);
      if (simples && ((m.vs && m.vs[simples]) || (p.vsa && p.vsa[simples]))) return {ref: vsGeral(p,m,simples), chave};
      const ref = vsmGet(vsmI, chave); if (ref) return {ref, chave};
    }
    if (key==="corpo" && tipoKey!=="lateral") return {ref:vsGeral(p,m,key), chave};
    return {ref: vsGet(p, m, key), chave};
  }
  // Ferragem por defeito de uma linha do ValueSet -> {ref, regra}
  //  roupeiro sem portas com caixote que nao e branco: varao (e suportes) pretos; o utilizador pode escolher outro
  function ferrPadrao(p, m, key) {
    return {ref:vsGet(p,m,key)};
  }

  // Gavetas abertas não transformam um closet num roupeiro com portas.
  function temPortas(m) {
    if(m.estrutura.some(o=>["portas","portas_correr"].includes(o.tipo))) return true;
    let tem=false;
    walk(m.root,n=>{if(n.sub && temPortas(n.sub)) tem=true;});
    return tem;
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
  // Recuos da zona (node.rec = {x0, x1, y0, y1, z0, z1}, mm; negativo recua, positivo aumenta): com negativo o espaco util da zona encolhe desse lado, como uma
  // divisao virtual com uma faixa vazia, sem criar zonas. x0 = esquerda, x1 = direita, y0 = baixo, y1 = cima, z0 = tras, z1 = frente.
  function recuar(r, rec) {
    const v = k => -(+rec[k] || 0); // > 0 recua para dentro; < 0 a zona cresce para fora desse lado (os vizinhos nao mudam)
    const x0 = Math.min(v("x0"), r.w), x1 = Math.min(v("x1"), r.w - x0), y0 = Math.min(v("y0"), r.h), y1 = Math.min(v("y1"), r.h - y0), z0 = Math.min(v("z0"), r.d), z1 = Math.min(v("z1"), r.d - z0);
    const o = {...r.o}; // do lado recuado a zona deixa de tocar na peca de fora (igual a zona de dentro de uma divisao virtual)
    if (x0) o.l = 0; if (x1) o.r = 0; if (y0) { o.b = 0; o.nb = true; } if (y1) { o.t = 0; o.nt = true; }
    return {...r, x: r.x + x0, w: r.w - x0 - x1, y: r.y + y0, h: r.h - y0 - y1, z: r.z + z0, d: r.d - z0 - z1, o};
  }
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
  function podeAdaptar(m) {
    return !m.canto && !m.mmod && !m.lavandaria && !m.objeto &&
      !m.estrutura.some(o=>o.tipo==="portas_correr" || o.cego);
  }

  // As frentes inativas pertencem ao desenho. Só a estrutura ativa gera peças e ferragens.
  const tiposFrente=["portas","gavetas_ext"];
  function frenteSeparavel(m) {
    if(!podeAdaptar(m) || m.maquina || m.tampoJF || m.estrutura.some(o=>tiposFrente.includes(o.tipo) && o.como)) return false;
    let livre=true;
    eachMod({modules:[m]},a=>{ if(a.estrutura.some(o=>o.tipo==="portas_correr")) livre=false; });
    return livre;
  }
  function modoFrente(m) {
    return tiposFrente.reduce((modo,t,i)=>modo+(m.estrutura.some(o=>o.tipo===t)?1<<i:0),0);
  }
  function guardadas(m) {
    return Array.isArray(m.frentesGuardadas)?m.frentesGuardadas.filter(r=>tiposFrente.includes(r?.peca?.tipo) && r.peca.p):[];
  }
  function trocarFrente(m,modo) {
    if(!frenteSeparavel(m) || ![0,1,2,3].includes(modo)) return false;
    const todas=[...m.estrutura];
    for(const {pos,peca} of guardadas(m).sort((a,b)=>a.pos-b.pos))
      if(!todas.some(o=>o.tipo===peca.tipo)) todas.splice(pos,0,peca);
    const reserva=[];
    m.estrutura=todas.filter((peca,pos)=>{
      const i=tiposFrente.indexOf(peca.tipo);
      if(i<0 || (modo & (1<<i))) return true;
      reserva.push({pos,peca});
      return false;
    });
    if(reserva.length) m.frentesGuardadas=reserva;
    else delete m.frentesGuardadas;
    tiposFrente.forEach((tipo,i)=>{
      if((modo & (1<<i)) && !m.estrutura.some(o=>o.tipo===tipo))
        addInst(m,tipo,tipo==="portas"?{n:clamp(Math.ceil(m.w/(610+2*defaults(tipo).fl)),1,8)}:{});
    });
    return true;
  }
  function preverFrente(p,m,modo,nova=null) {
    const top=findMod(p,m.id)?.top;
    if(!top) return {erro:"Selecione novamente o módulo."};
    // layout atualiza submódulos e regras adaptativas. A prévia usa uma cópia completa do artigo.
    const sim={...p,modules:[clone(top)]};
    const antes=check(sim).filter(a=>a.level==="erro");
    const copia=findMod(sim,m.id).m;
    if(!trocarFrente(copia,modo)) return {erro:"A frente deste módulo não é independente."};
    if(nova){
      const o=copia.estrutura.find(i=>i.tipo===nova.tipo);
      if(!o || !tiposFrente.includes(nova.tipo)) return {erro:"Frente indisponível."};
      const pos=copia.estrutura.indexOf(o);
      const tmp={estrutura:[]};
      addInst(tmp,nova.tipo,{n:nova.n});
      copia.estrutura[pos]=tmp.estrutura[0];
    }
    const fl=flat(sim), L=fl.find(l=>l.m===copia)?.L;
    if(!L) return {erro:"Não foi possível calcular o vão."};
    const portas=L.parts.filter(t=>t.tipo==="portas" && t.role==="door");
    const gavetas=L.parts.filter(t=>t.tipo==="gavetas_ext" && t.role==="front");
    if((modo&1) && (!portas.length || portas.some(t=>t.h<=0 || t.w<=0)))
      return {erro:"As gavetas ocupam o vão das portas. Reduza primeiro a altura das gavetas."};
    const interior=copia.root;
    if((interior.kids || interior.sub || interior.items?.length) && (L.rect.h<1 || L.rect.d<1))
      return {erro:"Esta frente não deixa espaço para o interior atual."};
    const novo=check(sim,fl).find(a=>a.level==="erro" && !antes.some(b=>b.text===a.text && b.sel?.mod===a.sel?.mod));
    if(novo) return {erro:novo.text};
    return {rect:L.rect,portas:portas.length,gavetas:gavetas.length};
  }

  // Captura as proporções no modelo, antes de o volume receber as medidas do destino.
  function adaptarModelo(p,m,ativo,manterDuas=false) {
    if(!podeAdaptar(m)) return;
    if(!ativo) {
      m.adaptarVao=false;
      for(const o of m.estrutura) delete o.folhasAuto;
      walk(m.root,node=>{
        delete node.passoPrat;
        for(const it of node.items||[]) delete it.posAuto;
      });
      return;
    }
    for(const o of m.estrutura) delete o.folhasAuto;
    const original=layout(p,m);
    m.adaptarVao=true;
    const porta=m.estrutura.find(o=>o.tipo==="portas" && !o.como && !o.aro && o.p.dist!=="vao");
    if(porta && !manterDuas && !Object.keys(porta.adj||{}).length)
      porta.folhasAuto={min:+porta.p.n,ultima:+porta.p.n};
    for(const lf of original.leaves) {
      const its=lf.node.items;
      if(!its.length || !its.every(it=>["prateleira","varao","sapateira","led"].includes(it.tipo))) continue;
      for(const it of its) {
        const acima=it.tipo==="varao" && its.find(q=>q.tipo==="prateleira" && q.y>=it.y && q.y-it.y<=120);
        const y=acima?acima.y:it.y;
        it.posAuto={fracao:y/lf.h,recuo:y-it.y,ultima:it.y};
      }
      if(its.every(it=>it.tipo==="prateleira") && its.length>1) {
        const passo=lf.h/(its.length+1);
        if([...its].sort((a,b)=>a.y-b.y).every((it,i)=>Math.abs(it.y-passo*(i+1))<12))
          lf.node.passoPrat=passo;
      }
    }
  }

  function ajustarInterior(node,altura) {
    const its=node.items;
    if(!its.length) return;
    for(const it of its) {
      if(it.posAuto && it.y!==it.posAuto.ultima) delete it.posAuto;
    }
    if(node.passoPrat && its.some(it=>!it.posAuto || it.tipo!=="prateleira")) delete node.passoPrat;
    if(node.passoPrat) {
      const ordenadas=[...its].sort((a,b)=>a.y-b.y);
      const n=Math.max(1,Math.min(24,Math.round(altura/node.passoPrat)-1));
      // Só retiramos suplementos gerados e ainda iguais ao modelo.
      const assinatura=it=>JSON.stringify({...it,id:null,y:null,posAuto:null});
      while(ordenadas.length>n) {
        const fim=ordenadas.at(-1);
        if(fim.posAuto.gerada!==assinatura(fim)) break;
        its.splice(its.indexOf(fim),1);ordenadas.pop();
      }
      while(ordenadas.length<n) {
        const nova=clone(ordenadas[0]);
        nova.id=uid("p");
        for(const u of nova.un||[]) u.id=uid("u");
        nova.posAuto.gerada=assinatura(nova);
        its.push(nova);ordenadas.push(nova);
      }
      ordenadas.forEach((it,i)=>it.posAuto.fracao=(i+1)/(ordenadas.length+1));
    }
    for(const it of its) if(it.posAuto) {
      const pos=it.posAuto;
      it.y=pos.ultima=clamp(Math.round((altura*pos.fracao-pos.recuo)*10)/10,0,Math.max(0,altura-itemH(it)));
    }
  }

  // ---------- Contorno do volume (roupeiro «sutado», visto de frente ou de lado) ----------
  // m.contorno = {vista: "frente" | "lado", pts: [[u, h], …]} = perfil de CIMA do volume, em mm, com as alturas contadas
  // do chão do artigo. «frente»: u vai de 0 (lado esquerdo) à largura, e o perfil é esticado na profundidade.
  // «lado»: u vai de 0 (a frente) à profundidade (as costas), e o perfil é esticado na largura (sótão a descer para trás).
  // «cima»: pts = [[x, p], …] = a PROFUNDIDADE do volume (contada da frente) a x mm do lado esquerdo: é a linha de TRÁS
  // (parede em ângulo, canto chanfrado), esticada na altura; a frente fica direita.
  // O chão e os lados ficam direitos. Sem o campo (ou com todas as alturas iguais à do artigo) o volume é o retângulo
  // de sempre e nada muda. Um só contorno por artigo. As zonas do interior continuam a ser caixas direitas: as PEÇAS
  // é que são recortadas pelo perfil, no fim do layout (sutar).
  const MIN_CORTE_SUTADO = 3; // minutos de CNC de 5 eixos por metro de corte sutado (Paulo, 27-12-2026)
  function perfil(m) {
    const c = m && m.contorno; if (!c || !["frente", "lado", "cima"].includes(c.vista) || !Array.isArray(c.pts)) return null;
    const ext = c.vista === "lado" ? m.d : m.w, lim = c.vista === "cima" ? m.d : m.h;
    const lidos = c.pts.map(q => [clamp(+q[0] || 0, 0, ext), clamp(+q[1] || 0, 1, lim)]).sort((a, b) => a[0] - b[0]);
    if (lidos.length < 2) return null;
    // o primeiro ponto fica num lado e o último no outro (a medida do artigo pode ter mudado depois)
    const pts = [[0, lidos[0][1]]];
    for (const q of lidos.slice(1, -1)) if (q[0] - pts[pts.length - 1][0] >= 1 && ext - q[0] >= 1) pts.push(q);
    pts.push([ext, lidos[lidos.length - 1][1]]);
    return pts.every(q => q[1] >= lim - 0.05) ? null : pts;
  }
  function altPerfil(pf, x) {
    x = clamp(x, pf[0][0], pf[pf.length - 1][0]);
    for (let i = 1; i < pf.length; i++) if (x <= pf[i][0]) { const a = pf[i - 1], b = pf[i]; return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]); }
    return pf[pf.length - 1][1];
  }
  // altura do volume (mm, do chão do artigo) a u mm do lado esquerdo (vista de frente) ou da frente (vista de lado)
  function alturaEm(m, x) { const pf = perfil(m); return pf ? altPerfil(pf, x) : m.h; }
  // o perfil nas coordenadas do desenho: U = eixo ao longo do qual o perfil corre; E = eixo em que é esticado
  function perfilAbs(m, X, Z0) {
    const pf = perfil(m); if (!pf) return null;
    const pts = pf.map(q => [X + q[0], q[1]]);
    if (m.contorno.vista === "cima") return {U: "x", E: "y", V: "z", pts};
    return m.contorno.vista === "lado" ? {U: "z", E: "x", pts: pf.map(q => [Z0 + m.d - q[0], q[1]]).reverse()} : {U: "x", E: "z", pts};
  }
  // Retângulo [u0,u1] × [y0,y1] (alturas do chão do artigo) cortado pelo perfil descido de k mm.
  // Devolve "inteiro" (fica todo por baixo), null (não sobra nada) ou {t: [uIni, uFim], cima: [[u, y], …]} = o maior
  // troço seguido que fica e a sua linha de cima.
  function cortaRet(pts, k, u0, u1, y0, y1) {
    const lim = u => altPerfil(pts, u) - k, px = [u0, ...pts.map(q => q[0]).filter(v => v > u0 + 0.01 && v < u1 - 0.01), u1], hs = px.map(lim);
    if (Math.min(...hs) >= y1 - 0.05) return "inteiro";
    const cruza = yy => { const out = []; for (let i = 1; i < px.length; i++) { const a = hs[i - 1] - yy, b = hs[i] - yy; if (a * b < 0) out.push(px[i - 1] + (px[i] - px[i - 1]) * a / (a - b)); } return out; };
    const yy = y0 + Math.min(1, (y1 - y0) / 2), cortes = [...px, ...cruza(yy)].sort((a, b) => a - b);
    let t = null, ini = null;
    for (let i = 1; i < cortes.length; i++) {
      const ok = lim((cortes[i - 1] + cortes[i]) / 2) >= yy;
      if (ok && ini == null) ini = cortes[i - 1];
      if (ini != null && (!ok || i === cortes.length - 1)) { const fim = ok ? cortes[i] : cortes[i - 1]; if (!t || fim - ini > t[1] - t[0]) t = [ini, fim]; ini = null; }
    }
    if (!t || t[1] - t[0] < 1) return null;
    const c = [...px, ...cruza(y1), t[0], t[1]].filter(v => v >= t[0] - 0.001 && v <= t[1] + 0.001).sort((a, b) => a - b).filter((v, i, l) => !i || v - l[i - 1] > 0.01);
    return {t, cima: c.map(u => [u, Math.min(y1, lim(u))])};
  }
  // Caixa do desenho (zona, volume, seleção) cortada pelo contorno do artigo «top», para o 3D a mostrar com a forma
  // real: devolve {poly, polyEixo, x, y, z, w, h, d} (como uma peça recortada) ou null quando fica um retângulo.
  function caixaSutada(top, c, kInt) {
    const g = perfilAbs(top, top.x, 0); if (!g) return null;
    const cima = g.V === "z", UW = g.U === "x" ? "w" : "d", VW = cima ? "d" : "h", lim = cima ? top.d : top.h;
    const abs = v => cima ? top.d - v : top.elev + v, y0 = cima ? top.d - c.z - c.d : c.y - top.elev, y1 = y0 + c[VW], k = Math.max(0, Math.min(lim - y1, kInt || 0));
    const r = cortaRet(g.pts, k, c[g.U], c[g.U] + c[UW], y0, y1);
    if (!r || r === "inteiro") return null;
    const hmax = Math.max(...r.cima.map(q => q[1]));
    return {...c, [g.U]: r.t[0], [UW]: r.t[1] - r.t[0], [VW]: hmax - y0, ...(cima ? {z: top.d - hmax} : {}), polyEixo: cima ? "y" : g.U,
      poly: [[r.t[0], abs(y0)], [r.t[1], abs(y0)], ...[...r.cima].reverse().map(q => [q[0], abs(q[1])])]};
  }
  // Recorta as peças do artigo (e dos módulos lá dentro) pelo perfil. Cada peça guarda a folga que tinha até ao cimo do
  // retângulo (a porta 10 mm, o interior a espessura do teto…) e fica a essa distância da rampa, medida na vertical.
  //  · teto e rodateto ACOMPANHAM a rampa: uma peça por troço do perfil, em paralelogramo (pontas a prumo);
  //  · as outras placas ficam com o polígono (poly) que sobra por baixo do perfil: canto cortado nas costas e nas portas,
  //    topo em bisel nas laterais e divisórias, ponta em bisel nas prateleiras;
  //  · varão e fita LED encurtam até onde o perfil os deixa passar;
  //  · vista de lado: portas e frentes ficam retangulares (a frente do móvel é um retângulo).
  // A medida de corte (cut) passa a ser a do retângulo que envolve a peça recortada; sut = mm de corte sutado.
  // Prateleira, varão ou fita LED que fica toda fora do perfil: sai do desenho e do custeio, com aviso (sutado.fora).
  // Gaveta, acessório ou outra peça que deixa de caber: NÃO se tira nem se recorta; fica desenhada e sai um aviso de erro.
  function sutar(m, g, listas, o) {
    const {U, E, pts} = g, {Y0, kInt} = o, avisos = [], vistos = new Set(), DIM = {x: "w", y: "h", z: "d"}, UW = DIM[U], EW = DIM[E];
    // V = a medida que o perfil limita: a altura (y) ou, visto de cima, a profundidade contada da FRENTE (z ao contrário).
    // v0de(p) = onde a peça começa nessa medida; abs(v) = a coordenada do desenho; poeV = põe a peça entre v0 e v0 + ext.
    const cima = g.V === "z", V = cima ? "z" : "y", VW = DIM[V], H = o.H != null ? o.H : cima ? m.d : m.h, B = cima ? (o.Z0 || 0) + m.d : Y0;
    const v0de = p => cima ? B - p.z - p.d : p.y - B, abs = v => cima ? B - v : B + v;
    const poeV = (p, v0, ext) => { if (cima) p.z = B - v0 - ext; else p.y = B + v0; p[VW] = ext; };
    const tampa = cima ? "costas" : "teto", NAO_CABE = cima ? " não cabe à frente da parede em ângulo: mude a profundidade ou tire a peça" : " não cabe por baixo da rampa: mude a altura ou tire a peça";
    const avisa = (level, text, sel) => { if (!vistos.has(text)) { vistos.add(text); avisos.push({level, text, sel}); } };
    const P = u => altPerfil(pts, u), us = pts.map(q => q[0]);
    const fino = p => p.cut && p.eixos ? p.eixos[2] : p.h <= p.w && p.h <= p.d ? "y" : p.w <= p.d ? "x" : "z";
    const encurta = (p, eixo, novo) => {
      const d = p[DIM[eixo]] - novo, i = p.cut && p.eixos ? p.eixos.indexOf(eixo) : -1;
      p[DIM[eixo]] = novo; p.rc = true;
      if (i === 0) p.cut.L -= d; else if (i === 1) p.cut.W -= d;
    };
    // o que vive encostado ao teto: o teto, o rodateto e a guarnição de cima, do artigo e de cada módulo dentro das zonas.
    // Num módulo só acompanha se a rampa lhe tocar (um bloco por baixo de outra zona fica direito).
    const mods = [m, ...o.subs.map(s => s.m)], kL = listas.map(() => kInt);
    listas.forEach((topo, li) => {
    // módulo dentro de módulo: herda a folga do módulo de fora (o teto dele é a peça onde as de dentro param)
    if (li) kL[li] = Math.max(kL[li], kL[mods.findIndex(x => x.id === o.subs[li - 1].parent.id)] || 0);
    const dono = mods[li] || m, posDe = p => ((dono.estrutura.find(i => i.id === p.inst) || {}).p || {}).pos;
    const toca = p => !li || Math.min(...[p[U], ...us.filter(v => v > p[U] && v < p[U] + p[UW]), p[U] + p[UW]].map(P)) < v0de(p) + p[VW] - 0.05;
    // visto de cima quem acompanha a parede são as costas (uma por troço), como o teto acompanha a rampa
    // o.so / o.plano / o.H: corte por um divisor de zona em ângulo — só as peças de o.so (as da zona de baixo); quem
    // acompanha o plano é a peça do divisor (o.plano); o.H = a altura do divisor no lado alto
    const segue = p => o.so && !li ? p === o.plano : !p.segue && p.mod === dono.id && p.cut && toca(p) && (cima ? p.tipo === "costas" && p.role === "back" : (p.tipo === "teto" && p.role !== "fixshelf") || p.tipo === "rodateto" || (/^guarnicao/.test(p.tipo) && posDe(p) === "C"));
    for (const t of topo.filter(segue)) {
      const a = t[U], b = a + t[UW], e = t[VW], k = Math.max(0, H - (v0de(t) + e));
      if (t.tipo === tampa || t === o.plano) kL[li] = Math.max(kL[li], k + e);
      if (t.tipo !== tampa && t.eixos[0] !== U) { // peça atravessada ao perfil (rodateto do lado, num sutado de frente): só desce
        const y = Y0 + Math.min(P(a), P(b)) - k - e; if (Math.abs(y - t.y) > 0.05) { t.y = y; t.rc = true; } t.segue = true; continue;
      }
      const cortes = [a, ...us.filter(v => v > a + 0.5 && v < b - 0.5), b];
      const seg = cortes.slice(1).map((u1, i) => { const u0 = cortes[i], h0 = P(u0) - k, h1 = P(u1) - k; return {u0, u1, h0, h1, ang: Math.atan2(h1 - h0, u1 - u0), len: Math.hypot(u1 - u0, h1 - h0)}; });
      topo.splice(topo.indexOf(t), 1, ...seg.map((s, i) => {
        // pontas em ângulo: nas duas pontas de um troço inclinado e em cada junta entre troços com ângulos diferentes
        const inc = Math.abs(s.h1 - s.h0) > 0.5, dif = j => seg[j] ? Math.abs(seg[j].ang - s.ang) > 1e-4 : inc;
        const ev = e / Math.cos(s.ang), iu = t.eixos.indexOf(U), cut = {...t.cut}, mais = s.len + e * Math.abs(Math.tan(s.ang)) - t[UW];
        if (iu === 0) cut.L += mais; else if (iu === 1) cut.W += mais;
        const novo = {...t, key: t.key + (i ? ":s" + i : ""), name: t.name + (inc ? (cima ? " (em ângulo)" : " (rampa)") : ""), [U]: s.u0, [UW]: s.u1 - s.u0,
          segue: true, rc: true, ang: s.ang, sut: (dif(i - 1) + dif(i + 1)) * (fino(t) === E ? ev : t[EW]), cut, hw: i ? [] : t.hw};
        poeV(novo, Math.min(s.h0, s.h1) - ev, Math.abs(s.h1 - s.h0) + ev);
        if (inc) { novo.poly = [[s.u0, abs(s.h0 - ev)], [s.u1, abs(s.h1 - ev)], [s.u1, abs(s.h1)], [s.u0, abs(s.h0)]]; novo.polyEixo = cima ? "y" : U; }
        return novo;
      }));
    }
    });
    for (const [li, parts] of listas.entries()) for (const p of parts) {
      if (p.segue || p.kind === "none" || p.role === "void" || !(p.w > 0) || !(p.h > 0) || (o.so && !li && !o.so.has(p))) continue;
      const u0 = p[U], u1 = u0 + p[UW], y0 = v0de(p), y1 = y0 + p[VW], k = Math.max(0, Math.min(H - y1, kL[li]));
      // visto de cima, o pé de trás não se corta: chega-se à frente até caber (só desenho)
      if (cima && p.kind === "pe") { const livre = Math.min(P(u0), P(u1)) - 20; if (y1 > livre) p.z += y1 - livre; continue; }
      const frente = p.door || p.role === "front", placa = p.cut && !(U === "z" && frente);
      // varão, LED e (de lado) portas não levam bisel: conta só onde cabem com a altura toda
      const r = cortaRet(pts, k, u0, u1, placa ? y0 : y1 - 1, y1);
      if (r === "inteiro") continue;
      if (p.poly) { avisa("erro", p.name + " já foi cortada por um divisor em ângulo: um segundo corte na mesma peça (outro divisor ou a forma do volume) não é suportado", p.sel); continue; }
      const fora = () => {
        if (p.role === "item" && p.item && !p.slide && (p.cut || p.kind === "varao" || p.kind === "led")) { p.fora = true; avisa("aviso", p.name + " fica fora do contorno: não se desenha nem entra no custeio. Tire a peça ou mude a altura", p.sel); }
        else avisa("erro", (p.slide ? "Gaveta" : p.name) + NAO_CABE, p.sel);
      };
      if (!cima && U === "x" && p.door && p.door.sliding) avisa("erro", "Portas de correr num artigo sutado de frente não são suportadas: use portas de abrir ou divida o artigo", p.sel);
      if (U === "z" && frente && p.cut) { // vista de lado: a porta fica retangular, com a altura que a rampa deixa à frente
        const cimo = pts[pts.length - 1][1] - k; // a altura do volume na frente (o último ponto do perfil, em z)
        if (cimo <= y0 + 1) fora(); else if (cimo < y1 - 0.05) encurta(p, "y", cimo - y0);
        continue;
      }
      if (p.slide || !(p.cut || p.kind === "varao" || p.kind === "led")) { fora(); continue; }
      if (!r) { fora(); continue; }
      if (!p.cut) { // varão e LED: encurtam ao comprido; atravessados ao perfil, ou cabem inteiros ou saem
        if (p[UW] < Math.max(p.w, p.d) && r.t[1] - r.t[0] < u1 - u0 - 0.05) { fora(); continue; }
        p[U] = r.t[0]; encurta(p, U, r.t[1] - r.t[0]); continue;
      }
      const linha = r.cima, hmax = Math.max(...linha.map(q => q[1]));
      p[U] = r.t[0]; encurta(p, U, r.t[1] - r.t[0]); if (cima) p.z += p.d - (hmax - y0); encurta(p, V, hmax - y0);
      if (!linha.some(q => q[1] < hmax - 0.05)) continue; // ficou só mais curta ou mais baixa: continua a ser um retângulo
      // corte sutado: numa peça de frente para o perfil é a aresta inclinada; nas outras é um bisel ao comprido da peça
      let aresta = 0;
      for (let i = 1; i < linha.length; i++) if (Math.abs(linha[i][1] - linha[i - 1][1]) > 0.05) aresta += Math.hypot(linha[i][0] - linha[i - 1][0], linha[i][1] - linha[i - 1][1]);
      p.sut = fino(p) === E ? aresta : p[EW];
      if (!cima && U === "x" && p.role === "door" && p.door) {
        const esq = linha[0][1], dir = linha[linha.length - 1][1], dob = p.door.hinge === "L" ? esq : dir;
        if (dob < Math.max(esq, dir) - 1) avisa("aviso", p.name + " sutada com as dobradiças do lado mais baixo (" + Math.round(dob - y0) + " mm): troque o lado de abrir, se puder", p.sel);
      }
      p.poly = [[r.t[0], abs(y0)], [r.t[1], abs(y0)], ...[...linha].reverse().map(q => [q[0], abs(q[1])])]; p.polyEixo = cima ? "y" : U;
    }
    // um módulo numa zona que a rampa atravessa não leva aviso: as peças dele são recortadas ou acompanham a rampa, e o
    // que não se pode recortar (gaveta, acessório) já deu o seu erro acima
    const foraItens = new Set(listas.flat().filter(p => p.fora && p.key === p.item).map(p => p.item));
    for (const parts of listas) for (let i = parts.length - 1; i >= 0; i--) if (parts[i].fora || (parts[i].role === "item" && foraItens.has(parts[i].item))) parts.splice(i, 1);
    return {avisos, fora: [...foraItens], k: kInt, corte: listas.flat().reduce((n, p) => n + (p.sut || 0), 0)};
  }

  function layout(p, m, env) {
    env = env || {};
    const parts = [], leaves = [], nodes = {}, errs = [], tops = [], subs = [], planos = [];
    // Painéis que seguem as medidas do artigo (superiores de lavandaria): travessas atrás da costa e fundo de acabamento.
    for(const o of m.estrutura) if(o.tipo==="painel" && o.segue) {
      if(o.segue==="fundoAcab") Object.assign(o.p,{dim_c:m.w,dim_l:m.d,x:0,y:-19,z:0});
      else Object.assign(o.p,{dim_c:Math.max(0,m.h-38),dim_l:100,x:o.segue==="travE"?19:Math.max(19,m.w-119),y:19,z:0});
    }
    // Medidas da moldura da ilha e do tampo liso ao reutilizar o módulo.
    if (m.tampoJF && m.w>200 && m.d>200) {
      const medidas = {
        centro:[m.w/2-100,100,200,m.d-200], inteiro:[0,0,m.w,m.d], tras:[0,0,m.w,100], frente:[0,m.d-100,m.w,100],
        esq:[0,100,100,m.d-200], dir:[m.w-100,100,100,m.d-200]
      };
      for(const o of m.estrutura) if(o.tipo==="painel" && Object.hasOwn(medidas,o.faixaJF)) {
        const [x,z,dim_c,dim_l]=medidas[o.faixaJF];
        Object.assign(o.p,{x,z,dim_c,dim_l,y:m.h-19});
      }
      for(const a of m.avulsas||[]) if(a.vidroJF) {
        const dois=m.tampoJF==="duplo";
        a.q=Math.max(0,m.w-(dois?400:200))*(m.d-200)/(dois?2e6:1e6);
      }
    }
    const E = m.estrutura, X = m.x, Y0 = m.elev, Z0 = env.z || 0, isSub = !!env.sub, ov = env.over || {l: 0, r: 0, b: 0, t: 0};
    const find = (t, f) => E.find(i => i.tipo === t && !i.cego && (!f || f(i)));
    const latE = find("lateral", i => i.p.lado === "E"), latD = find("lateral", i => i.p.lado === "D");
    const teto = find("teto"), fundo = find("fundo"), costas = find("costas"), pes = find("pes");
    const portas = find("portas"), correr = find("portas_correr"), gx = find("gavetas_ext"), rt = find("rodateto");
    const remE = find("remate_v", i => i.p.lado === "E"), remD = find("remate_v", i => i.p.lado === "D");
    // artigo «sem frentes» (roupeiro sem portas): decide-se no artigo de fora e vale para os blocos la dentro
    const semFr = env.semFr != null ? env.semFr : !hasFronts(m);
    const semPortas=env.semPortas ?? !temPortas(m);
    const vsmI = env.vsmI || (m.martelo && REGRAS.itens[m.martelo.item_id]) || null; // ValueSet do item (artigo ja criado no orcamento)
    // com material proprio na peca fica tambem o que seria por defeito (def), para o painel mostrar as prioridades da linha
    const opItem={...(env.opItem || REGRAS.opsItem?.[m.martelo?.item_id]),...m.vsGrupos};
    const texturas3d=env.texturas3d||m.texturas3d;
    function associarTextura(parte,chave,prioridade) {
      parte.nomeLocal=nomeLocal(m,chave,parte.mat,prioridade,opItem,texturas3d);
      if(chave && parte.nomeLocal) parte.chaveTextura=chaveTextura(chave,parte.mat,prioridade);
    }
    function porPrioridade(chave, prioridade) {
      const linha=lista=>lista?.[chave]?.find(x=>Number(x.p)===Number(prioridade));
      const opcao=linha(opItem)||linha(REGRAS.prioridades)||linha(REGRAS.ops);
      if(!opcao?.ref || !MP[opcao.ref]) errs.push("Prioridade em falta · "+chave+" · "+prioridade);
      return {ref:opcao?.ref||null,chave,regra:"prioridade_"+prioridade};
    }
    const matDe = (o, tipoKey, key, sf = semFr) => {
      const df = matPadrao(p, m, o, tipoKey, key, sf, vsmI);
      if(!o?.mat && o?.prioridade>1) return porPrioridade(df.chave||REGRAS.mapa[key]?.[0],o.prioridade);
       return o && o.mat ? {ref: o.mat.startsWith("=@") ? m.vsChaves?.[o.mat.slice(2)] || vsmGet(vsmI,o.mat.slice(2)) || matFor(p,m,o,key) : matFor(p, m, o, key), chave: df.chave, def: df.ref, defRegra: df.regra} : df; };
    const espOf = (o, key) => o ? esp(matDe(o, o.tipo, T[o.como]?.material||key).ref) : 0;
    const ESPf = portas?.aro && !portas.como ? (portas.aro.perfil==="V07"?20:21.2) : esp(correr && !correr.como ? matDe(correr, "portas_correr", "frente").ref : vsGet(p, m, "frente")), tBody = esp(vsGet(p, m, "corpo"));
    const zf = zoneFronts(m) && !(m.frentesInternas && semPortas), overlay = zf && !portas && !correr && !gx; // frentes por zona recobrem a caixa
    const CD = correr ? m.d - (SISTEMAS_CORRER[correr.p.sis] || SISTEMAS_CORRER.F2).prof(ESPf) : (portas || gx || zf) ? m.d - ESPf - 2 : m.d;
    // por fora da caixa: lateral de acabamento (espessura) e remate vertical (largura; rodado 90° só a espessura)
    const acE = find("lateral_acab", i => i.p.lado === "E"), acD = find("lateral_acab", i => i.p.lado === "D");
    const remW = o => !o || o.canto ? 0 : o.p.rodar === "S" ? espOf(o, "frente") : +o.p.lr;
    const ax0 = espOf(acE, "frente"), ax1 = m.w - espOf(acD, "frente");
    // Aro das portas de correr (como no imos): uma guarnicao vertical de cada lado, o caixote fica entre elas e as portas
    // correm a frente dele, entre o rodape e o rodateto, que passam para a frente do artigo.
    const aroC = correr && ["S", "G"].includes(correr.p.aro) && !correr.como ? SISTEMAS_CORRER[correr.p.sis] || SISTEMAS_CORRER.F2 : null;
    const bx0 = ax0 + remW(remE) + (aroC ? aroC.ga : 0), bx1 = ax1 - remW(remD) - (aroC ? aroC.ga : 0);
    const canto=m.canto, esq=canto?.lado==="E";
    const fechado=canto ? clamp(+canto.largura,1,Math.max(1,bx1-bx0-20)) : 0;
    const juntaCanto=esq ? bx0+fechado : bx1-fechado;
    const RT = rt ? Math.max(...E.filter(o=>o.tipo==="rodateto").map(o=>+o.p.alt)) : (+canto?.topo||0), yTop = m.h - RT;
    // pés juntos ao fundo como união (sem a peça «Pés»): também levantam a caixa 100 mm quando não há rodapé
    const uPe = !pes && fundo ? (fundo.un || []).find(u => u.k === "pes" || (MP[u.ref] || {}).tipo === "PES") : null;
    const unPes = uPe ? (+((MP[uPe.ref || vsGet(p, m, "pe")] || {}).comp) || 100) : 0;
    // rodapé «à frente dos pés»: não levanta a caixa, só tapa os pés (dos módulos lá dentro ou do próprio artigo)
    const bases=E.filter(o=>["rodape","rodape_pvc"].includes(o.tipo) && o.p.frente_pes!=="S");
    // rodapé subido do chão: o móvel começa por cima dele; pés «por fora»: ficam abaixo do volume e a caixa não sobe
    const altRod = o => +o.p.alt + (+o.p.sobe || 0), pesIn = pes && pes.p.fora !== "S" ? pes : null;
    // «Subir (+) ou descer (−) o caixote» (parâmetro do Fundo): move o caixote todo em relação à altura dos pés ou do
    // rodapé. Ex.: módulo com pés de 100 por cima de uma zona com uma guarnição de 70 -> −70 (o caixote fica a 100 do chão).
    const DESL = fundo ? +fundo.p.desl || 0 : 0;
    const ROD = Math.max(0,...bases.map(altRod)), PES0 = !bases.length ? (pesIn ? pesAlt(p, m, pesIn) : unPes) : 0, PES = !bases.length ? PES0 + DESL : 0, BASE = Math.max(ROD, PES0, pesIn ? pesAlt(p, m, pesIn) : 0) + DESL;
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
    // A regra dos Itens trabalha por peça. O número de módulos só entra no total.
    function quantidadeBiblioteca(o, tipo, grupo, ctx, padrao) {
      const cod=REGRAS.variante?.(o,tipo)?.cod;
      const dados=REGRAS.montagem?.[cod];
      const antiga=grupo==="pe" && REGRAS.pes?.[cod];
      if(!dados?.hasOwnProperty(grupo) && !antiga) return padrao;
      const r=dados?.[grupo] ?? (antiga ? {expr:antiga} : null);
      if(r && (!r.porTopo || [1,2].includes(r.topos))) {
        const {COMP,LARG,ESP}=ctx;
        const medida=r.dim==="ESP"?ESP:r.dim==="COMP"?COMP:LARG;
        const [valor,erro]=F.tryEval(r.expr,{COMP,LARG,ESP,QT_PAI:1,MEDIDA_TOPO:medida,NUM_TOPOS:r.topos||0});
        const q=Math.max(0,Math.ceil(valor))*(r.porTopo?r.topos:1);
        if(!erro && Number.isSafeInteger(q) && q<=100) return q;
      }
      errs.push(cod+" · confirme a regra de "+({pe:"pés",dobradica:"dobradiças",suporte:"suportes"})[grupo]+" nos Itens. Quantidade provisória.");
      return padrao;
    }
    function ferragens(o, t, ctx, scope) {
      const out = [];
      for (const a of t.ferragens || []) {
        if(o.aro && (!(["dobradica","puxador"].includes(a.grupo)) || ![a.grupo,"ambos"].includes(o.aro.extras))) continue;
        const por = a.por || "peca";
        if (por !== scope) continue;
        if (por === "artigo") { if (artigoGroups.has(a.grupo)) continue; artigoGroups.add(a.grupo); }
        const ovr = (o.ferr && o.ferr[a.grupo]) || {};
        if (ovr.off) continue;
        if (a.se && !ev(a.se, ctx, t.n + " / " + a.n)) continue; // regra so para certas variantes (ex.: guarnicao de compra)
        let prioridade=ovr.prioridade??a.prioridade;
        const varaoAberto=semPortas && ["varao","suporte_varao"].includes(a.vs);
        const chave=(a.vs?.[0]==="@"?a.vs.slice(1):null)||REGRAS.grupos?.[a.grupo]||REGRAS.mapa[a.vs]?.[0];
        if(varaoAberto && !prioridade && (opItem?.[chave] || REGRAS.ops[chave] || REGRAS.prioridades?.[chave])) {
          const interior=m.vsChaves?.MATERIAL_LATERAIS || vsGet(p,m,"corpo");
          prioridade=corBranca(interior)?1:2;
        }
        const corVS=a.grupo==="corredica" && !ctx.CAIXA_M && REGRAS.vsm.FERRAGEM_CORREDICA;
        const fp = !ovr.ref && (prioridade>1 || (varaoAberto && prioridade===1)) ? porPrioridade(chave,prioridade) : !ovr.ref && corVS ? {ref:m.vsChaves?.FERRAGEM_CORREDICA||m.vs?.corredica||opItem?.FERRAGEM_CORREDICA?.find(x=>x.p===1)?.ref||corVS} : !ovr.ref && a.vs ? ferrPadrao(p, m, a.vs, semFr) : {};
        let ref = ovr.ref || fp.ref || null;
        // «filtro»: dentro da linha do ValueSet, a 1.ª prioridade cuja descrição serve («!» = a que não serve). Ex.: a linha
        // SISTEMA_CORRER_PUXADOR tem calhas puxador e puxadores de embutir; cada ferragem só quer os seus.
        if (!ovr.ref && a.filtro) {
          const neg = a.filtro[0] === "!", re = new RegExp(neg ? a.filtro.slice(1) : a.filtro, "i"), serve = r => !!MP[r] && re.test(MP[r].d || "") !== neg;
          const ops = [...(opItem?.[chave] || REGRAS.prioridades?.[chave] || [])].sort((x, y) => (+x.p || 0) - (+y.p || 0)).map(x => x.ref).filter(serve);
          ref = ops[0] || (ref && serve(ref) ? ref : null) || (a.senao && vsGet(p, m, a.senao)) || null;
        }
        if (!ref && a.barra) ref = barraDe(a, ctx);
        if (a.barra) ctx = {...ctx, BARRA: +((MP[ref] || {}).comp) || 0};
        if (!ref && a.escolha) for (const e of a.escolha) { if (!e.se || ev(e.se, ctx, t.n) === true) { ref = e.ref; break; } }
        if (!ref) ref = a.ref || null;
        let q = ovr.q != null && ovr.q !== "" ? +ovr.q : ev(a.qtd, ctx, t.n + " / " + a.n);
        if((ovr.q==null || ovr.q==="") && !o.aro && (a.grupo==="dobradica" || a.grupo==="suporte")) {
          const tipo=a.grupo==="dobradica"?"portas":"prateleira";
          q=quantidadeBiblioteca(o,tipo,a.grupo,{...ctx,COMP:Math.round(ctx.COMP),LARG:Math.round(ctx.LARG)},q);
        }
        if (!Number.isFinite(q)) q = 0;
        if (q <= 0) continue;
        out.push({grupo: a.grupo, n: a.n, ref, q: Math.round(q * 1000) / 1000, tipo_mp: a.tipo_mp, inst: o.id, regra: fp.regra});
      }
      if (scope === "peca") for (const u of o.un || []) {
        // O fundo composto e a peça de pés representam o mesmo conjunto.
        if(o===fundo && pes && u.k==="pes" && /[+]PES/.test(REGRAS.variante?.(o,o.tipo)?.cod||"")) continue;
        const a = CAT.unioes[u.k] || {n: (MP[u.ref] || {}).d || u.ref || "Ferragem", qtd: "1"};
        const ref = u.ref || (a.vs && vsGet(p, m, a.vs)) || a.ref || null;
        let q = u.q != null && u.q !== "" ? +u.q : ev(a.qtd || "1", ctx, t.n + " / " + a.n);
        if(u.k==="pes" && (u.q==null || u.q===""))
          q=quantidadeBiblioteca(o,o.tipo,"pe",ctx,q);
        if (!Number.isFinite(q) || q <= 0) continue;
        out.push({grupo: o.tipo==="gaveta_int" && u.k==="puxador"?"puxador":"un:" + u.id, n: a.n, ref, q: Math.round(q * 1000) / 1000, tipo_mp: a.tipo_mp, inst: o.id, un: u.id, uniao:u.k});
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
      const t = T[tipoKey], tk = tipoKey==="sapateira" ? T.prateleira : (o.como && T[o.como]) || t, mi = extra.mat === undefined && tk.material ? matDe(o, tipoKey==="sapateira"?"prateleira":tipoKey, tk.material, extra.semFr) : null, material = extra.mat !== undefined ? extra.mat : mi && mi.ref;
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
      const chaveLocal=o.mat?.startsWith("=@")?o.mat.slice(2):mi?.chave;
      associarTextura(part,chaveLocal,o.prioridade);
      const pedacos = dividida(o, tipoKey, part, eixos, extra);
      if (pedacos) { parts.push(...pedacos); return pedacos[0]; }
      parts.push(part);
      return part;
    }
    // «Dividir» (o.div = {dir: "v" | "h", expr}): a placa parte-se em pedaços encostados (sem folga), com a mesma sintaxe
    // das zonas. «v» = cortes verticais (pedaços lado a lado na largura; numa lateral, na profundidade); «h» = cortes
    // horizontais (pedaços uns por cima dos outros; num teto ou fundo, na profundidade). Cada pedaço é uma peça: desenho,
    // medida de corte e linha de custeio próprios, orlas iguais às da peça inteira. As ferragens ficam no 1.º pedaço.
    function dividida(o, tipoKey, part, eixos, extra) {
      if (!o.div || !DIVIDE.has(tipoKey) || !part.cut || extra.key || extra.role === "front" || o.pratCorrer || o.costaTanque || o.cego) return null;
      const tk = parseDiv(o.div.expr); if (!tk) return null;
      const plano = eixos.slice(0, 2), a = o.div.dir === "h" ? (plano.includes("y") ? "y" : "z") : (plano.includes("x") ? "x" : "z");
      const dim = {x: "w", y: "h", z: "d"}[a], total = part[dim], ck = eixos[0] === a ? "L" : "W";
      const fixo = tk.reduce((s, t) => s + (t.mm || 0), 0), rs = tk.reduce((s, t) => s + (t.r || 0), 0);
      const tam = tk.map(t => t.mm || (total - fixo) * t.r / rs);
      if (fixo >= total || tam.some(v => v < 1)) { errs.push(part.name + ": a divisão «" + o.div.expr + "» não cabe em " + Math.round(total) + " mm (fica inteira)"); return null; }
      let pos = part[a];
      return tam.map((v, i) => { const q = {...part, key: part.key + ":dv" + i, name: part.name + " " + (i + 1) + "/" + tam.length, [a]: pos, [dim]: v, cut: {...part.cut, [ck]: v}, hw: i ? [] : part.hw, dv: {i, n: tam.length}}; pos += v; return q; });
    }
    // variantes «+VARAO» do Martelo: varão (com os suportes dele) 70 mm por baixo da prateleira
    function varaoSob(o, r, yShelf, sel) {
      if (!o.p || o.p.varao !== "S") return;
      const pt = piece(o, "varao", {LM: r.w, PM: r.d, HM: r.h}, () => [r.x, yShelf - 70, r.z + r.d / 2 - 15], {key: o.id + ":vr", name: "Varão (por baixo)", role: "item", sel, instId: o.id, adj: null});
      if (pt) { pt.h = 30; pt.d = 30; }
    }
    // «LED por baixo» da prateleira (amovível ou fixa): calha encostada à face de baixo, a acompanhar a largura.
    // Segue a fita LED de zona: comprimento = largura do vão − 20 mm (meia prateleira = meio vão); profundidade pela regra
    // do divisor frente:trás (`led_pos`, por defeito 50mm:1). As arestas da fita (ledAdj) só mexem no comprimento.
    // É uma peça «led» como as outras: o sistema LED do artigo (martelo.js) conta-a pelas peças desenhadas.
    function ledSob(o, r, sel, shelf, meia) {
      if (!shelf || !o.p || o.p.led !== "S") return;
      const lm = meia ? r.w / 2 : r.w, comp = lm - 20, c = {LM: lm, PM: r.d, HM: r.h, ORIENT_V: 0, ORIENT_H: 1};
      const free = Math.max(0, shelf.d - 16), dv = parseDiv(o.p.led_pos || "50mm:1");
      let off = free / 2;
      if (dv && dv.length === 2) { const [a, b] = dv; off = a.mm != null ? a.mm : b.mm != null ? free - b.mm : free * a.r / (a.r + b.r); }
      const x = shelf.x - X + (shelf.w - comp) / 2, z = shelf.z - Z0 + shelf.d - clamp(off, 0, free) - 16;
      const pt = piece(o, "led", c, () => [x, shelf.y - Y0 - 8, z], {key: o.id + ":led", name: "Fita LED (por baixo)", role: "item", sel, instId: o.id, eixos: "xzy",
        adj: o.ledAdj && {x0: o.ledAdj.x0, x1: o.ledAdj.x1}, part: {ledSob: true, arestas: "x"}});
      if (!pt) return;
      pt.h = 8; pt.d = 16;
      const hw = ferragens(o, T.led, {...S, ...c}, "artigo"); // transformador, cabo e sensor: 1 por artigo, como na fita de zona
      if (hw.length) parts.push({key: o.id + ":ledhw", tipo: "led", name: "Fita LED (ferragens)", role: "hw", kind: "none", mod: m.id, inst: o.id, hw, sel});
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
    function matCaixa(o, key, chave = CHV_CX[key]) {
      const proprio = key === "gaveta" ? o && o.matCx : key === "fundo_gaveta" ? o && o.matFd : null;
      if (proprio && MP[proprio]) return proprio;
      if (m.vsChaves?.[chave]) return m.vsChaves[chave];
      if ((m.vs && m.vs[key]) || (p.vsa && p.vsa[key])) return vsGet(p, m, key);
      return vsmGet(vsmI, chave) || vsGet(p, m, key);
    }
    const problemasGavetas = [], notasGavetas = [];
    // Corrediças: comprimento lido da matéria-prima («… (500MM) …») e família = a mesma descrição sem o comprimento.
    const compCorr = r => +(MP[r] || {}).comp || +((String((MP[r] || {}).d || "").match(/\((\d{3})\s*MM\)/i) || [])[1]) || 0;
    const famCorr = r => String((MP[r] || {}).d || "").toUpperCase().replace(/\(\d{3}\s*MM\)/, "").replace(/\s+/g, " ").trim();
    function caixaGaveta(o, tipoKey, ctx, x, y, f, sel, slide, comCorr, ordem) {
      // Interseção com a frente final, incluindo os ajustes de cada aresta.
      const esquerda = f && Math.max(x, f.x + 13);
      const direita = f && Math.min(x + ctx.LM - 26, f.x + f.w - 13);
      // Gaveta de correr (só frente + fundo): cabe em frentes baixas.
      const codigo=Object.keys(FICHAS_GAVETA).find(k=>ctx["CAIXA_"+k]===1)||o.p?.caixa||"N";
      const ficha=FICHAS_GAVETA[codigo]||FICHAS_GAVETA.N, minAlt=ficha.minAlt;
      if(f) f.sistemaGaveta={codigo,nome:T[tipoKey].params.caixa.op[codigo],livre:Math.max(0,f.z-(ctx.trasCaixa??Z0+zi0))};
      if (!f || direita - esquerda < 60 || f.h < minAlt || ctx.PM <= 70) {
        problemasGavetas.push("Sem espaço para a caixa de " + (f?.name || "gaveta") + ". Reveja as medidas e folgas.");
        return;
      }
      x = esquerda;
      ctx = {...ctx, LM: direita - esquerda + 26};
      const frenteW=f.w, zFace=f.z;
      const inferior=Math.max(f.y,ctx.baseCaixa??f.y,Y0+yF);
      const superior=Math.min(f.y+f.h,ctx.limiteCaixa??Infinity,Y0+yT);
      const alt=superior-inferior;
      y=inferior+(tipoKey==="gavetas_ext"?20:15);
      const livre=f.sistemaGaveta.livre;
      if(alt<minAlt || livre<100) {
        problemasGavetas.push("Sem espaço útil para a caixa de "+f.name+".");
        return;
      }
      ctx.PM=Math.min(ctx.PM,livre+70);
      const comp = CAT.componentes[T[tipoKey].componentes] || [];
      const c = {...S, ...params(o), ...ctx, ALT: alt, PAI_COMP: frenteW, PAI_LARG: alt};
      const metal = !!ficha.metal, ladoE = metal ? 13 : esp(matCaixa(o, "gaveta"));
      // A profundidade física e a referência de orçamento podem diferir.
      const guia=(f.hw || []).find(h => h.grupo === "corredica" && h.ref);
      if(guia && compCorr(guia.ref)>livre-10 && metal)
        problemasGavetas.push(f.name+" · a corrediça excede a profundidade útil. Reveja a referência e os recuos.");
      const corr = !metal && guia;
      if (corr) {
        const util = livre - 10, pedida = [500, 450, 400, 350, 300, 250].find(v => v <= util) || 0;
        const atual = compCorr(corr.ref), manual = !!(o.ferr && o.ferr.corredica && o.ferr.corredica.ref);
        const prof = manual && atual && atual <= util ? atual : pedida;
        if (prof && atual && atual !== prof) {
          const fam=famCorr(corr.ref);
          const refs=Object.keys(MP).filter(r=>compCorr(r)>0 && famCorr(r)===fam)
            .sort((a,b)=>compCorr(a)-compCorr(b));
          const nova=refs.find(r=>compCorr(r)>=prof) || refs.at(-1);
          if(compCorr(nova)!==prof) {
            corr.estimativa=true;
            notasGavetas.push(f.name+" · caixa de "+prof+" mm. Só para custeio, "+nova+" de "+compCorr(nova)+" mm"+
              (compCorr(nova)<prof?" (sem medida superior na família).":"."));
          } else if(manual) notasGavetas.push(f.name+" · a corrediça escolhida não cabe. Passou para "+prof+" mm ("+nova+").");
          if(nova!==corr.ref) {corr.ref=nova;corr.ajustada=true;}
        } else if(!prof && atual) {
          problemasGavetas.push(f.name+" · sem profundidade para uma corrediça standard. Reveja o vão.");
        }
        if (prof) { c.PM = prof + 70; f.profCorr = prof; }
      }
      const LMc = ev("LM", c, "gaveta"), inner = LMc - 26;
      const depth = Math.max(100, ev((comp.find(k => /Lateral/.test(k.n)) || {}).COMP || "PM - 70", c, "gaveta") || 0), z = zFace - depth;
      f.sistemaGaveta.profundidade=depth;
      f.sistemaGaveta.guia=guia && compCorr(guia.ref);
      const extra = (key, name, bx, mov) => parts.push({key: o.id + ":" + key + (slide || ""), name, role: "drawerbox", kind: "rail", mod: m.id, inst: o.id, slide: mov ? slide : undefined, sel,
        x: bx.x, y: bx.y, z: bx.z, w: bx.w, h: bx.h, d: bx.d, hw: []});
      const varianteCaixa=REGRAS.variante?.(o,tipoKey)?.cod;
      const orlaLateral=REGRAS.montagem?.[varianteCaixa]?.lateral;
      for (const k of comp) {
        if (k.se && !ev(k.se, c, k.n)) continue;
        const mat = CHV_CX[k.material] ? matCaixa(o, k.material, /Costas/.test(k.n) ? "MATERIAL_TRASEIRA_GAVETA" : CHV_CX[k.material]) : matFor(p, m, null, k.material), e = esp(mat);
        const C = ev(k.COMP, {...c, ESP: e}, k.n), W = ev(k.LARG, {...c, ESP: e}, k.n);
        if (!(C > 0 && W > 0)) continue;
        for (let i = 0; i < k.q; i++) {
          let bx;
          if (/Lateral/.test(k.n)) bx = {x: i ? x + inner - ladoE : x, y, z, w: ladoE, h: W, d: C};
          else if (/Costas/.test(k.n)) bx = {x: x + ladoE, y, z, w: C, h: W, d: e};
          else if (/Frente/.test(k.n)) bx = {x: x + ladoE, y, z: z + depth - e, w: C, h: W, d: e};
          else bx = {x: x + ladoE, y, z, w: C, h: e, d: W};
          if(bx.y+bx.h>superior+.01 || bx.z<zFace-livre-.01 || bx.z+bx.d>zFace+.01) {
            problemasGavetas.push("Caixa fora do vão de "+f.name+". Reveja a profundidade e as folgas.");
            continue;
          }
          parts.push({key: o.id + ":" + k.n + i + (slide || ""), name: k.n, role: "drawerbox", kind: "board", mod: m.id, inst: o.id, mat, slide, sel, cx: k.material,
            x: bx.x, y: bx.y, z: bx.z, w: bx.w, h: bx.h, d: bx.d, cut: {L: C, W, T: e, o: String((/Lateral/.test(k.n) ? orlaLateral : null) ?? k.orla ?? "0000")}, hw: []});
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
      const hLat = Math.min(alt - 20, Math.max(50, alt - 70));
      if (metal) for (const i of [0, 1]) extra("lm" + i, "Lateral metálica (da corrediça)", {x: i ? x + inner - ladoE : x, y, z, w: ladoE, h: hLat, d: depth}, true);
      else if (comCorr) for (const i of [0, 1]) extra("cr" + i, "Corrediça", {x: i ? x + inner + 0.5 : x - 12.5, y: y + 12, z, w: 12, h: 36, d: depth}, false);
    }

    // ----- Estrutura -----
    for (const o of E) {
      const t = T[o.tipo]; if (!t) continue;
      const col = t.coloc;
      if(o.costaTanque) piece(o,"painel",{DIM_C:xi1-xi0,DIM_L:250},()=>[xi0,yF,0],
        {medidas:{COMP:"DIM_C",LARG:"DIM_L"},eixos:"xyz",name:"Costa baixa · lateral 250 mm"});
      else if (col === "lateral" && !o.cego) piece(o, "lateral", {}, s => [o.p.lado === "D" ? bx1 - s[0] : bx0, PES, zb]);
      else if (col === "teto") {
        // Os dois tampos do bloco aberto usam a frente do volume como referência.
        const ex=o.recuoTampo!=null ? {PM:m.d-zb-Number(o.recuoTampo)} : {};
        piece(o, "teto", ex, s => [xi0, yTop - s[1], zb],o.recuoTampo>0?{name:"Subtampo"}:{});
      }
      else if (col === "fundo") piece(o, "fundo", {}, () => [xi0, BASE, zb]);
      else if (col === "costas") piece(o, "costas", {}, () => inset ? [xi0 - (+o.p.rasgo || 0), yF - (fundo ? +o.p.rasgo || 0 : 0), +o.p.recuo || 0] : [bx0 + 2, BASE + 2, 0], {role: "back"});
      else if (remates.includes(col)) {
        const pos=o.p.pos||"F", lado=pos==="E"||pos==="D", pvc=col==="rodape_pvc";
        const cima=col==="rodateto", deit=o.p.deitado==="S", fora=cima||pvc||o.p.frente_pes==="S"||(aroC&&pos==="F");
        const x0=fora?bx0:xi0, x1=fora?bx1:xi1, y=cima?yTop:(+o.p.sobe||0);
        // Frente e traseira passam inteiras. As laterais ficam entre elas.
        const recuo=i=>+i.p.recuo||0;
        const ocupado=face=>{
          const i=E.find(i=>(cima?i.tipo===col:["rodape","rodape_pvc"].includes(i.tipo)) && (i.p.pos||"F")===face);
          if(!i) return 0;
          return recuo(i)+(i.tipo==="rodape_pvc"?12:i.p.deitado==="S"?+i.p.alt-(cima?0:2):espOf(i,T[i.tipo].material));
        };
        const inicio=zb+(lado?ocupado("T"):0);
        const len=lado?CD-ocupado("F")-inicio:x1-x0;
        if(len<=0) { errs.push(t.n+" sem comprimento disponível. Reveja os recuos."); continue; }
        const pt=piece(o,col,{LM:len,LB:len,L:len},s=>{
          const e=pvc?12:lado?s[0]:s[2];
          return [lado?(pos==="E"?x0+recuo(o):x1-recuo(o)-e):x0,y,
            lado?inicio:pos==="F"?(aroC?m.d:CD)-recuo(o)-e:zb+recuo(o)];
        },{eixos:lado?(deit?"zxy":"zyx"):(deit?"xzy":"xyz"),name:t.n+" · "+T.rodape.params.pos.op[pos]});
        if(pt && pvc) {
          pt.h=+o.p.alt;
          if(lado) pt.w=12; else pt.d=12;
          pt.comprimento=lado?pt.d:pt.w;
        }
      }
      else if (col === "remate_v" && o.canto && canto) {
        piece(o,"remate_v",{},s=>[esq?juntaCanto-s[0]:juntaCanto,+o.p.sobe||0,CD+1-(+o.p.recuo||0)],
          {name:"Remate do canto cego"});
      }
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
        // «Mover a guarnicao» (o.mv = {x, y}, mm): so posicao; a frente e a aba andam juntas, as medidas de corte nao mudam
        const mvx = +(o.mv || {}).x || 0, mvy = +(o.mv || {}).y || 0, mv = q => [q[0] + mvx, q[1] + mvy, q[2]];
        const face = piece(o, "guarnicao", c0, s => mv(vert ? [pos === "D" ? m.w - s[0] : 0, sobe, zf] : [hx0 + sobe, pos === "C" ? m.h - s[1] : 0, zf]),
          {eixos: vert ? "yxz" : "xyz", name: "Guarnição " + nome, semFr: semFrG, ...(compra ? {esp: +((MP[bar] || {}).esp) || (vert ? 15 : 12), noCut: true, mat: bar || null} : {})});
        if (face && (compra || o.p.aba !== "N")) {
          const LA = compra ? (+t.aba_compra || 25) : (+o.p.la > 0 ? +o.p.la : m.d), adjA = {};
          (vert ? ["y0", "y1"] : ["x0", "x1"]).forEach(k => { if (ad[k]) adjA[k] = ad[k]; }); // a aba acompanha o comprimento da frente
          const oa = {id: o.id, p: {}, vm: (t.aba_cod || {})[o.p.aba], orla: ({C: "0000", D: "2200"})[o.p.aba], mat: null, adj: adjA, ferr: {}};
          piece(oa, "guarnicao_aba", {GC, GL: LA}, s => mv(vert ? [pos === "D" ? m.w - GL : GL - s[0], sobe, zf - s[2]] : [hx0 + sobe, pos === "C" ? m.h - GL : GL - s[1], zf - s[2]]),
            {eixos: vert ? "yzx" : "xzy", key: o.id + ":aba", name: compra ? "Guarnição " + nome + " (aba)" : "Enchimento da guarnição " + nome, role: "estrutura", instId: o.id, adj: adjA, noHw: true, semFr: semFrG,
              sel: {type: "peca", mod: m.id, inst: o.id}, ...(compra ? {esp: 8, noCut: true, mat: bar || null} : {})});
        }
      }
      else if (o.cego && canto) {
        // «canto.lateral»: largura fixa da lateral de canto, a contar da lateral do lado tapado (senão vai até à junta)
        const fixa=+canto.lateral>0 ? +canto.lateral : Infinity;
        const inicio=esq?xi0:Math.max(juntaCanto,xi1-fixa), fim=esq?Math.min(juntaCanto,xi0+fixa):xi1;
        piece(o,"lateral",{DIM_C:yT-yF,DIM_L:fim-inicio},s=>[inicio,yF,CD-s[2]],
          {medidas:{COMP:"DIM_C",LARG:"DIM_L"},eixos:"yxz",name:"Lateral do canto cego"});
      }
      else if (col === "painel") {
        const ax = {V: "yzx", H: "xzy", F: "yxz"}[o.p.orient] || "yzx";
        if (!o.pratCorrer) piece(o, "painel", {}, () => [+o.p.x || 0, +o.p.y || 0, +o.p.z || 0], {eixos: ax});
      } else if (col === "recorte_pilar") {
        const LX = +o.p.lx, PZ = +o.p.pz, D = o.p.lado === "D";
        piece(o, o.tipo, {}, s => [D ? bx1 - LX - s[0] : bx0 + LX, yF, zi0], {key: o.id + ":a", name: "Recorte pilar (lateral)"});
        // a peca da frente cobre a espessura da peca de lado (fecha o canto do «L»), seja o pilar a esquerda ou a direita
        piece(o, o.tipo, {}, s => [D ? xi1 - s[0] : xi0, yF, PZ], {key: o.id + ":b", name: "Recorte pilar (frente)", medidas: t.medidas2, eixos: "yxz", noHw: true});
        vazio(o, "v", "Pilar", D ? bx1 - LX : bx0, 0, 0, LX, m.h, PZ);
      } else if (col === "recorte_viga") {
        const AY = +o.p.ay, PZ = +o.p.pz;
        piece(o, o.tipo, {}, s => [xi0, yTop - AY - s[1], zi0], {key: o.id + ":a", name: "Recorte viga (fundo)"});
        // como no pilar: a peca da frente desce e cobre a espessura da peca de baixo (fecha o canto do «L»)
        piece(o, o.tipo, {}, s => [xi0, yTop - AY - s[2], PZ], {key: o.id + ":b", name: "Recorte viga (frente)", medidas: t.medidas2, eixos: "xyz", noHw: true});
        vazio(o, "v", "Viga", bx0, yTop - AY, 0, bx1 - bx0, AY, PZ);
      } else if (col === "pes") {
        const base=parts.find(p=>p.inst===fundo?.id && p.cut);
        const c={...S,...params(o),COMP:base?.cut.L??S.LM,LARG:base?.cut.W??S.PM,ESP:base?.cut.T??tBody};
        const hw = ferragens(o, t, c, "conjunto");
        if(!hw.length) continue;
        if(fundo && (o.ferr?.pe?.q==null || o.ferr.pe.q===""))
          hw[0].q=quantidadeBiblioteca(fundo,"fundo","pe",c,hw[0].q);
        const n = Math.round(hw[0].q), half = Math.ceil(n / 2), alt = pesAlt(p, m, o), LB = bx1 - bx0;
        for (let i = 0; i < n; i++) {
          const k = i % half, fx = bx0 + (half > 1 ? 50 + k * (LB - 100) / (half - 1) : LB / 2), fz = i < half ? CD - 60 : 60;
          parts.push({key: o.id + ":pe" + i, tipo: "pes", name: "Pé", role: "estrutura", kind: "pe", desenho: "pe", mod: m.id, inst: o.id, x: X + fx - 20, y: Y0 - (o.p.fora === "S" ? alt : 0) + (o.p.fora !== "S" && DESL ? BASE - alt : 0), z: Z0 + fz - 20, w: 40, h: alt, d: 40, hw: i ? [] : hw, sel: {type: "peca", mod: m.id, inst: o.id}});
        }
      }
    }

    // ----- Moldura das frentes (o volume; num sub-artigo, a zona + o que recobre) -----
    const fx0 = canto && esq ? juntaCanto : isSub ? -ov.l : bx0;
    const fx1 = canto && !esq ? juntaCanto : isSub ? m.w + ov.r : bx1;
    const fyB = isSub ? -ov.b : BASE, fyT = isSub ? m.h + ov.t : yTop;

    // ----- Gavetas exteriores -----
    let zone = 0;
    if (gx) {
      const n = clamp(Math.round(+gx.p.n || 1), 1, 8), fl = Math.max(0,+gx.p.fl || 0), fv = Math.max(0,+gx.p.fv || 0);
      const alturas = Array.from({length:n}, (_,i) => Math.max(0, +(gx.alturas?.[i] ?? gx.p.alt) || 0));
      const livres = alturas.filter(v => !v).length;
      const resto = fyT - fyB - alturas.reduce((s,v) => s+v,0);
      const d=gx.distribGav, dentro=d?.dentro;
      const yBase=dentro?yF:fyB, yLim=dentro?yT:fyT;
      const plano=planoGavetas(d,yLim-yBase,n);
      if(plano?.erro) problemasGavetas.push(plano.erro+" Mostram-se as medidas manuais.");
      if(plano?.filas && (m.root.sub || m.root.dir || m.root.items?.length || portas || correr))
        problemasGavetas.push("A distribuição adaptativa requer uma zona reservada às gavetas.");
      let anterior = -Infinity;
      for (let i = 0; i < n; i++) {
        const fila=plano?.filas?.[i], local=gavetaLocal(gx,i);
        const alt = fila?.h ?? (alturas[i] || Math.max(0, resto / livres));
        const baixo=fila?yBase+fila.y:fyB+zone+fv/2;
        const alto=baixo+alt-(fila?0:fv);
        const esquerda=fila?(dentro?xi0:fx0)+d.esq:fx0+fl;
        const direita=fila?(dentro?xi1:fx1)-d.dir:fx1-fl;
        if(fila && direita<=esquerda) problemasGavetas.push("As folgas laterais excedem a largura disponível.");
        // tipo de caixa só desta gaveta (ex.: gavetão normal + gaveta de correr por cima)
        const cxI = gx.caixas?.[i], flags = cxI ? {CAIXA_N: +(cxI === "N"), CAIXA_F: +(cxI === "F"), CAIXA_M: +(cxI === "M"), CAIXA_C: +(cxI === "C")} : {};
        const slide = m.id + ":gx" + i, sel = {type: "peca", mod: m.id, inst: gx.id};
        // folgas de cada frente: as do conjunto (gx.adj) mais as so desta gaveta (gx.gadj[i])
        const aG = (gx.gadj || {})[i], adjF = aG ? {...(gx.adj || {})} : gx.adj;
        if (aG) for (const [k, v] of Object.entries(aG)) adjF[k] = (adjF[k] || 0) + (+v || 0);
        const f = piece(local, "gavetas_ext", {N:n, LF:fila?direita-esquerda:fx1-fx0, ALT:alt, ...(fila?{FL:0,FV:0}:{}), ...flags},
          s => [esquerda, baixo, fila?(dentro?CD-s[2]:CD+1)-d.frente:gx.faceFrente?m.d-s[2]:CD+1], {key: gx.id + ":f" + i, name: "Frente gaveta " + (i + 1), role: "front", adj: adjF, part: {slide, passo: alt, gav: i, caixa: cxI || gx.p.caixa || "N", pj: {c: +gx.p.pj_c || 0}}});
        if (f) {
          const foraLados=fila && (f.x<X+(dentro?xi0:fx0)-.01 || f.x+f.w>X+(dentro?xi1:fx1)+.01);
          if (foraLados || f.y < anterior - 0.01 || f.y + f.h > Y0 + yLim + 0.01 || f.y < Y0 + yBase - 0.01)
            problemasGavetas.push(f.name + " sobreposta ou fora da zona.");
          anterior = f.y + f.h;
        }
        caixaGaveta(local, "gavetas_ext", {LM: xi1 - xi0, PM: CD - 30,baseCaixa:Y0+baixo,limiteCaixa:Y0+alto,trasCaixa:Z0+zi0+(fila?d.tras:0), ...flags}, X + xi0 + 13, (f?.y ?? Y0) + 20, f, sel, slide, !!f && f.hw.some(x => x.grupo === "corredica"), n - i);
        zone += alt;
      }
      if(plano?.filas) zone=fyT-fyB;
      if (zone > fyT - fyB + 0.01) problemasGavetas.push("Gavetas exteriores excedem a altura disponível.");
    }
    // ----- Gaveta de correr: frente baixa + fundo + corrediça, por cima das gavetas exteriores -----
    for (const o of E) if (o.tipo === "painel" && o.pratCorrer) {
      const alt = Math.max(40, +o.altFrente || 70), fl = 1.5, fv = 3, matF = matFor(p, m, null, "frente"), y0 = fyB + zone + fv / 2;
      const medidas = {COMP: "DIM_C", LARG: "DIM_L"};
      piece(o, "painel", {DIM_C: fx1 - fx0 - 2 * fl, DIM_L: alt - fv}, () => [fx0 + fl, y0, CD + 1], {medidas, eixos: "xyz", name: "Frente da gaveta de correr", role: "front", mat: matF, noHw: true});
      piece(o, "painel", {DIM_C: xi1 - xi0 - 26, DIM_L: Math.max(0, CD - zi0 - 60)}, () => [xi0 + 13, y0 + 12, zi0 + 30], {medidas, eixos: "xzy", key: o.id + ":fd", name: "Fundo da gaveta de correr", mat: matF, noHw: true});
      zone += alt;
      if (zone > fyT - fyB + 0.01) problemasGavetas.push("A gaveta de correr excede a altura disponível.");
    }

    // ----- Interior: árvore de zonas -----
    const espCego=canto ? espOf(E.find(i=>i.cego),"corpo") : 0;
    const yIn = gx ? Math.max(yF, fyB + zone) : yF;
    const rect = {x: xi0, y: yIn, z: zi0, w: xi1 - xi0, h: Math.max(0, yT - yIn), d: CD - zi0 - espCego,
      o: {l: xi0 - bx0, r: bx1 - xi1, b: gx ? 0 : yF - BASE, t: yTop - yT}};
    if (gx && rect.h <= 1 && (m.root.sub || m.root.dir || m.root.items?.length || portas || correr))
      problemasGavetas.push("Gavetas ocupam o espaço de outras peças ou portas. Verifique o custeio.");
    if (rect.h > 1 && rect.w > 1) lay(m.root, rect, 0);
    if (!tops.length) tops.push(rect);
    function lay(node, r, depth) {
      if (node.rec) r = recuar(r, node.rec);
      if (!node.kids) {
        nodes[node.id] = {r};
        if (r.w < 0.5 || r.h < 0.5 || r.d < 0.5) return; // zona «0»: só serve para encostar o divisor
        if (depth === 0) tops.push(r);
        if (node.sub) { laySub(node, r); return; }
        leaves.push({id: node.id, mod: m.id, x: X + r.x, y: Y0 + r.y, z: Z0 + r.z, w: r.w, h: r.h, d: r.d, node});
        if(m.adaptarVao) ajustarInterior(node,r.h);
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
        const n0 = parts.length, s0 = subs.length;
        lay(k, cr, depth + 1);
        pos += size;
        // divisor em ângulo (node.ang): guarda-se o que está na zona de BAIXO, para o cortar no fim do layout
        if (i < n - 1 && dir === "h" && +node.ang) planos.push({node, i, r, at: pos, size, sepT, n1: parts.length, alvo: parts.slice(n0), listas: subs.slice(s0)});
        if (i < n - 1) {
          if (sepT) {
            const sel = {type: "sep", mod: m.id, node: node.id, index: i}, adj = (node.adj || {})[i] || {};
            // o que se escolheu para a peça deste divisor (variante, orla, ferragens, uniões) fica em node.sx[i]
            const sx = (node.sx || {})[i] || {};
            const so = {id: node.id + ":" + i, p: sx.p || {}, mat:sx.mat, adj, ledAdj: sx.ledAdj, ferr: sx.ferr || {}, un: sx.un, vm: sx.vm, orla: sx.orla != null ? sx.orla : (node.orla || {})[i]};
            const at = pos;
            if (dir === "v") piece(so, "divisoria", {HM: r.h, PM: r.d}, () => [at, r.y, r.z], {role: "divider", sel, key: "dv" + node.id + i, adj});
            else if (dir === "h" && node.pt === "prateleira") piece(so, "prateleira", {LM: r.w, PM: r.d}, s => [r.x + (r.w - s[0]) / 2, at, r.z], {role: "fixshelf", sel, key: "pa" + node.id + i, adj}) && (ledSob(so, r, sel, parts[parts.length - 1]), varaoSob(so, r, at, sel));
            else if (dir === "h" && (node.pt === "teto" || node.pt === "fundo")) piece(so, node.pt, {LM: r.w, PM: r.d}, () => [r.x, at, r.z], {role: "fixshelf", sel, key: "tf" + node.id + i, adj, name: T[node.pt].n + " (divisor)"});
            else if (dir === "h") piece(so, "prateleira_fixa", {LM: r.w, PM: r.d + 2}, () => [r.x, at, r.z], {role: "fixshelf", sel, key: "pf" + node.id + i, adj}) && (ledSob(so, r, sel, parts[parts.length - 1]), varaoSob(so, r, at, sel));
            else piece(so, "divisao_p", {LM: r.w, HM: r.h}, () => [r.x, r.y, zOf(at, sepT)], {role: "divider", sel, key: "dp" + node.id + i, adj});
          }
          pos += sepT;
          // a peça do divisor (e a fita LED / o varão por baixo dela), acabados de criar
          const pl = planos[planos.length - 1];
          if (pl && pl.node === node && pl.i === i) { const novas = parts.slice(pl.n1); pl.peca = novas.find(q => q.sel && q.sel.type === "sep" && q.cut) || null; pl.alvo.push(...novas.filter(q => q !== pl.peca)); }
        }
      });
    }
    function laySub(node, r) {
      const sub = node.sub, front = hasFronts(sub), ovl = overlay && front;
      // o sub-artigo toma as medidas da zona (valores escritos no próprio objeto para o resto do ecrã os ler)
      // profundidade propria (sub.pd): o modulo pode ser menos fundo do que a zona (ex.: coluna de 400 num roupeiro de 580);
      // fica encostado atras (a parede) ou, com sub.pal = "F", alinhado pela frente. Sem ela, toma a profundidade da zona.
      const dZona = r.d + (ovl ? ESPf + 2 : 0), dSua = +sub.pd > 0 ? clamp(+sub.pd, 100, dZona) : dZona;
      // deslocamento (sub.mvx, sub.mvz; mm): move o modulo inteiro sem mudar as medidas dele nem as da zona, como o deslocar zona do imos.
      // mvz > 0 = para a frente, < 0 = para tras; mvx > 0 = para a direita, < 0 = para a esquerda. So posicao: as pecas e o custo ficam iguais.
      const mvx = clamp(Math.round(+sub.mvx || 0), -3000, 3000), mvz = clamp(Math.round(+sub.mvz || 0), -3000, 3000), mvy = clamp(Math.round(+sub.mvy || 0), -3000, 3000); // mvy > 0 = para cima
      sub.x = X + r.x + mvx; sub.elev = Y0 + r.y + mvy; sub.w = r.w; sub.h = r.h; sub.d = dSua; sub.dzona = dZona; sub.zin = Z0 + r.z + (sub.pal === "F" ? dZona - dSua : 0) + mvz; sub.dentro = env.top || m.id; sub.qty = 1;
      // Retornos do closet em U. Largura ao longo da parede lateral.
      if(Math.abs(sub.retorno)===90) { sub.w=r.d+(overlay?ESPf+2:0); sub.d=r.w; }
      const pp = Object.assign({}, p, {vs: {...p.vs, ...m.vs}, vsa: {...p.vsa, ...m.vs}});
      const SL = layout(pp, m.vsChaves || m.vsLocal || m.vsGrupos ? {...sub, vsLocal:{...m.vsLocal,...sub.vsLocal},vsGrupos:{...m.vsGrupos,...sub.vsGrupos}, vsChaves:{...m.vsChaves,...sub.vsChaves}} : sub, {sub: true, semFr, semPortas, vsmI, opItem, texturas3d, z: sub.zin, over: ovl ? {...r.o, B: r.o.nb ? r.o.b : r.y + (isSub ? ov.B || 0 : 0), T: r.o.nt ? r.o.t : m.h - (r.y + r.h) + (isSub ? ov.T || 0 : 0)} : null, top: env.top || m.id});
      subs.push({m: sub, L: SL, host: node.id, parent: m}, ...SL.subs);
      SL.errs.forEach(e => errs.push(sub.name + ": " + e));
    }
    function items(node, r) {
      const ctx = {LM: r.w, PM: r.d, HM: r.h}, zF = r.z + r.d;
      const fixBar = (h, d) => { const pt = parts[parts.length - 1]; pt.h = h; pt.d = d; };
      const intervalosGavetas = [];
      for (const it of interioresDistribuidos(node,r.h,problemasGavetas)) {
        const t = T[it.tipo]; if (!t) continue;
        const sel = {type: "item", mod: m.id, leaf: node.id, item: it.id}, y = r.y + it.y;
        const ex = {sel, role: "item", part: {item: it.id, leaf: node.id}};
        if (canto && it.tipo==="prateleira" && it.parcial) {
          ledSob(it, r, sel, piece(it,it.tipo,{...ctx,LM:r.w/2},s=>[esq?r.x+1:r.x+r.w-1-s[0],y,r.z],ex), true);
        }
        else if (it.tipo === "prateleira" || it.tipo === "sapateira") { if (piece(it, it.tipo, ctx, s => [r.x + (r.w - s[0]) / 2, y, r.z], ex)) { if (it.tipo === "sapateira") {
            const placa=parts[parts.length-1], frente=it.batente||{};
            const cod=frente.vm||"FRENTE_GAVETA", chave=REGRAS.chaves[cod]||"MATERIAL_FRENTES_GAVETA";
            const padrao=m.vsChaves?.[chave]||vsmGet(vsmI,chave)||vsGet(p,m,"frente");
            const mat=frente.mat?matFor(p,m,frente,"frente"):padrao;
            const altura=Math.max(1,+frente.alt||70), espessura=esp(mat);
            placa.h=itemH(it);
            placa.cut.o=it.orla||REGRAS.variante?.(it,"prateleira")?.orla||T.prateleira.orla||"2000";
            parts.push({...placa,key:it.id+":batente",inst:it.id+":batente",name:"Régua da sapateira",batente:true,
              profundidadePrat:placa.d,h:altura,d:espessura,eixos:"xyz",mat,mi:{chave,def:padrao},hw:[],
              chaveTextura:undefined,cut:{L:placa.cut.L,W:altura,T:espessura,o:frente.orla||"2222"}});
            associarTextura(parts[parts.length-1],frente.mat?.startsWith("=@")?frente.mat.slice(2):chave);
          } else { ledSob(it, r, sel, parts[parts.length - 1]); varaoSob(it, r, y, sel); } } }
        else if (it.tipo === "gaveta_int") {
          const slide = it.id;
          const d=node.distribGav;
          const largura=d?r.w-d.esq-d.dir:r.w-6;
          if(largura<=0) problemasGavetas.push("As folgas laterais excedem a largura interior.");
          const f = piece(it, "gaveta_int", {...ctx,LM:largura+6}, s => [r.x+(d?d.esq:(r.w-s[0])/2),y,zF-s[2]-(d?.frente??27)], {...ex, name: "Frente gaveta int.", part: {...ex.part, slide}});
          if (f) {
            if ((d && (f.x<X+r.x-.01 || f.x+f.w>X+r.x+r.w+.01)) ||
                f.y < Y0+r.y-0.01 || f.y+f.h > Y0+r.y+r.h+0.01 ||
                intervalosGavetas.some(g=>f.y < g.y+g.h-0.01 && g.y < f.y+f.h-0.01))
              problemasGavetas.push("Frente interior sobreposta ou fora da zona. Reveja as folgas.");
            intervalosGavetas.push(f);
          }
          caixaGaveta(it, "gaveta_int", {LM: r.w - 20, PM: r.d - 50,baseCaixa:Y0+y,limiteCaixa:Y0+r.y+r.h,trasCaixa:Z0+r.z+(d?.tras||0)}, X + r.x + 13, (f?.y ?? Y0 + y) + 15, f, sel, slide, !!f && f.hw.some(x => x.grupo === "corredica"));
        } else if(it.tipo==="varao_extraivel"){
          const ref=it.p.ref, comp=Number(MP[ref]?.comp);
          const prof=Math.max(1,Math.min(comp>0?comp:r.d-20,r.d));
          parts.push({key:it.id+":ext",inst:it.id,item:it.id,leaf:node.id,tipo:it.tipo,mod:m.id,sel,role:"item",kind:"varao_extraivel",
            name:t.n,x:X+r.x+r.w/2-12,y:Y0+y,z:Z0+zF-prof,w:24,h:40,d:prof,
            hw:[{grupo:it.tipo,n:t.n,ref,q:1,inst:it.id}]});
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
      const o = portas || correr;
      const rc = aroC ? {x: bx0, y: BASE, w: bx1 - bx0, h: yTop - BASE} : rect; // zona das portas de correr; com aro: entre as guarnicoes, do rodape ao rodateto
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
      if(portas?.folhasAuto && m.adaptarVao) {
        const regra=portas.folhasAuto;
        if(+o.p.n!==regra.ultima || o.p.dist==="vao" || o.como || o.aro || Object.keys(o.adj||{}).length)
          delete portas.folhasAuto;
        else o.p.n=regra.ultima=clamp(Math.ceil(LF/(610+2*fl)),regra.min,8);
      }
      const n=+o.p.n;
      let spans = [];
      if (portas && o.p.dist === "vao" && tops.length > 1) {
        tops.forEach(r => { const c = r.w > 620 ? 2 : 1; for (let i = 0; i < c; i++) spans.push({x: r.x - tBody / 2 + i * (r.w + tBody) / c, w: (r.w + tBody) / c}); });
        spans[0].w += spans[0].x - fx0; spans[0].x = fx0; const last = spans[spans.length - 1]; last.w = fx1 - last.x;
      } else for (let i = 0; i < n; i++) spans.push({x: fx0 + i * LF / n, w: LF / n});
      spans.forEach((s, i) => {
        let hinge = spans.length === 1 ? (o.p.dob === "D" ? "R" : "L") : (i < spans.length / 2 ? "L" : "R");
        if (spans.length % 2 === 1 && spans.length > 1 && i === (spans.length - 1) / 2) hinge = "L";
        const sliding = !!correr;
        // Portas de correr (ficha do sistema): correm DENTRO do móvel, entre o teto e o fundo. HI / LI = interior do
        // caixote; DH = o que a porta tem a menos na altura; a sobreposição entre portas vem da peça (20 mm por defeito).
        const sc = sliding ? SISTEMAS_CORRER[o.p.sis] || SISTEMAS_CORRER.F2 : null, sob = sliding ? (o.p.sob != null ? +o.p.sob || 0 : 20) : 0;
        piece(o, o.tipo, {HF, LF, LV: s.w, N: spans.length, FB: fb, FC: fc, ...(sliding ? {HI: rc.h, LI: rc.w, DH: sc.dh, SOB: sob} : {})}, sz => sliding
          ? [rc.x + i * (sz[0] - sob), rc.y + sc.dh / 2, CD + sc.int + ((i + 1) % 2) * (ESPf + sc.entre)] // 1.a porta a frente, 2.a atras, e repete
          : [s.x + fl, y0 + fb, CD + 1],
        // com outro tipo de peça no sítio da porta (lateral, costas) fica um painel fixo: não abre nem leva dobradiças
        o.como ? {key: o.id + ":po" + i, name: T[o.como].n + " (frente) " + (i + 1), role: "estrutura", sel: {type: "peca", mod: m.id, inst: o.id, door: i}}
          : {key: o.id + ":po" + i, name: "Porta " + (i + 1), role: "door", ...(o.aro?{noCut:true,noHw:!o.aro.extras || o.aro.extras==="nenhum",mat:null,esp:ESPf}:{}), part: {aro:o.aro,door: {hinge, sliding, i, n: spans.length, pux: sliding ? o.p.pux : undefined, pj: {c: +o.p.pj_c || 0, a: +o.p.pj_a || 0}}}, sel: {type: "peca", mod: m.id, inst: o.id, door: i}});
      });
      if (correr && !o.como) {
        // Sistema de correr à vista no 3D: 2 calhas em cima e 2 em baixo e os amortecedores nos topos das de cima.
        // Só desenho: o custeio conta-os em martelo.js. Os carros e o puxador desenham-se com a porta (view3d).
        const sc = SISTEMAS_CORRER[o.p.sis] || SISTEMAS_CORRER.F2, sel = {type: "peca", mod: m.id, inst: o.id};
        const fer = (key, name, kind, x, y, z, w, h, d) => parts.push({key: o.id + ":" + key, tipo: o.tipo, name, role: "estrutura", kind, mod: m.id, inst: o.id, x: X + x, y: Y0 + y, z: Z0 + z, w, h, d, hw: [], sel});
        for (const f of [0, 1]) {
          const z = CD + sc.int + f * (ESPf + sc.entre) + (ESPf - 16) / 2, cima = rc.y + rc.h - sc.dh / 2;
          fer("cs" + f, "Calha superior", "rail", rc.x + 0.5, cima + 1, z, rc.w - 1, sc.dh / 2 - 1, 16);
          fer("ci" + f, "Calha inferior", "rail", rc.x + 0.5, rc.y, z, rc.w - 1, sc.dh / 2 - 1, 16);
          for (let l = 0; l < sc.amortecedores / 2; l++) fer("am" + f + l, "Amortecedor", "barra_escura", l ? rc.x + rc.w - 121 : rc.x + 1, cima, z - 2, 120, sc.dh / 2, 20);
        }
        if (aroC) {
          // Aro: 2 guarnições verticais (de cima a baixo, gp de fundo) e 2 enchimentos onde entram as calhas, por baixo e por
          // cima das portas, atrás do rodapé e do rodateto. Peças de corte: o custeio conta-as em martelo.js (ramo portas_correr).
          const base = {role: "estrutura", instId: o.id, noHw: true, sel}, ps = k => ({id: o.id, p: {}, mat: null, adj: {}, ferr: {}, ...k});
          const frente = cima => { const i = E.find(i => (cima ? i.tipo === "rodateto" : ["rodape", "rodape_pvc"].includes(i.tipo)) && (i.p.pos || "F") === "F");
            return i ? (+i.p.recuo || 0) + (i.tipo === "rodape_pvc" ? 12 : espOf(i, T[i.tipo].material)) : 0; };
          for (const lado of ["E", "D"]) piece(ps({vm: "REMATE_VERTICAL_2222", orla: "2222"}), "guarnicao", {GC: m.h, GL: aroC.gp, COMPRA_L: 0}, s => [lado === "E" ? bx0 - aroC.ga : bx1 + aroC.ga - s[0], 0, m.d - s[2]],
            {...base, eixos: "yzx", key: o.id + ":gv" + lado, name: "Remate vertical " + (lado === "E" ? "esq." : "dir.")});
          const ench = {vm: "ENCHIMENTO_GUARNICAO_2200", orla: "2200"}, fb = frente(false), ft = frente(true);
          // enchimento maior do que a placa: parte-se sozinho em pedacos iguais (1:1, ou mais se for preciso)
          const partir = pt => { const c = +(MP[pt && pt.mat] || {}).comp || 0;
            if (!pt || !pt.cut || !c || cabeNaPlaca(pt.cut.L, pt.cut.W, MP[pt.mat])) return;
            const n = Math.ceil(pt.cut.L / c), w = pt.w / n; parts.splice(parts.indexOf(pt), 1);
            for (let i = 0; i < n; i++) parts.push({...pt, key: pt.key + ":dv" + i, name: pt.name + " " + (i + 1) + "/" + n, x: pt.x + i * w, w, cut: {...pt.cut, L: pt.cut.L / n}, dv: {i, n}}); };
          if (rc.y >= tBody) partir(piece(ps(ench), "guarnicao_aba", {GC: rc.w, GL: m.d - fb - CD}, (s, C, Lg, e) => [rc.x, rc.y - e, CD],
            {...base, eixos: "xzy", key: o.id + ":enB", name: "Enchimento de baixo (calhas)"}));
          if (m.h - rc.y - rc.h >= tBody) partir(piece(ps(ench), "guarnicao_aba", {GC: rc.w, GL: Math.min(aroC.ench, m.d - ft - zb)}, s => [rc.x, rc.y + rc.h, m.d - ft - s[2]],
            {...base, eixos: "xzy", key: o.id + ":enC", name: "Enchimento de cima (calhas)"}));
        }
      }
      if (!o.como && !o.aro) {
        if (!correr) conjunto(o, o.tipo, {HF, LF, N: spans.length});
        else {
          // ferragens da porta de correr que se escolhem no painel: puxador (de embutir ou calha), esticadores e calha U.
          // CUS / CUI: o rodízio de cima / de baixo pede a calha U de reforço (regra do sistema).
          const sc = SISTEMAS_CORRER[o.p.sis] || SISTEMAS_CORRER.F2, sob = o.p.sob != null ? +o.p.sob || 0 : 20, N = spans.length;
          conjunto(o, o.tipo, {HF, LF, N, COMP: rc.h - sc.dh, LARG: (rc.w + sob * (N - 1)) / N,
            CUS: sc.cuSup.includes(REGRAS.vsm.SISTEMA_CORRER_RODIZIO_SUP) ? 1 : 0, CUI: sc.cuInf.includes(REGRAS.vsm.SISTEMA_CORRER_RODIZIO_INF) ? 1 : 0});
          // o 3D desenha o que vai para o custeio: forma do puxador (redondo ou retangular), esticadores e calha U
          const hw = (parts.find(x => x.key === o.id + ":hw") || {}).hw || [], g = k => hw.find(x => x.grupo === k && x.q > 0), px = g("puxador"), es = g("esticador");
          for (const pt of parts) if (pt.inst === o.id && pt.door && pt.door.sliding) Object.assign(pt.door, {
            est: es ? Math.round(es.q / N) : 0, estL: es ? +((MP[es.ref] || {}).comp) || 0 : 0,
            puxR: !!px && /TAP|REDOND|Ø/i.test((MP[px.ref] || {}).d || ""), puxD: px ? +((MP[px.ref] || {}).comp) || 0 : 0,
            cuS: !!g("calha_u_sup"), cuI: !!g("calha_u_inf")});
        }
      }
    }
    for (const o of E) if (o.tipo === "pes" || o.tipo === "gavetas_ext") continue; else if (T[o.tipo] && (T[o.tipo].ferragens || []).some(a => a.por === "conjunto" || a.por === "artigo") && !FRONT.has(o.tipo)) conjunto(o, o.tipo, {});
    // ferragens «por artigo» das peças do interior (ex.: transformador LED)
    for (const lf of leaves) for (const it of lf.node.items) if (((T[it.tipo] || {}).ferragens || []).some(a => a.por === "artigo")) conjunto(it, it.tipo, {LM: lf.w, PM: lf.d, HM: lf.h});
    // lacagem das frentes
    if (m.lacagem) parts.forEach(pt => { if (pt.role === "door" || pt.role === "front" || (pt.role === "estrutura" && (pt.tipo === "rodateto" || pt.tipo === "remate_v" || pt.tipo === "guarnicao"))) pt.lacquer = m.lacagem; });
    // O preço é lançado só pelas avulsas. Estas superfícies são apenas visuais.
    if(m.tampoJF==="duplo" && m.w>400 && m.d>200) {
      for(const a of m.avulsas||[]) if(a.vidroJF && a.q>0) {
        const w=(m.w-400)/2;
        parts.push({key:m.id+":vidro"+a.vidroJF,name:"Vidro "+a.vidroJF,kind:"glass",
          role:"glass",mod:m.id,mat:a.ref,x:X+100+(a.vidroJF==="D"?w+200:0),
          y:Y0+m.h-6,z:Z0+100,w,h:6,d:m.d-200,hw:[],sel:{type:"module",mod:m.id}});
      }
    }
    // ferragens avulsas do artigo
    if (m.avulsas && m.avulsas.length) parts.push({key: m.id + ":av", name: "Ferragens avulsas", role: "hw", kind: "none", mod: m.id, hw: m.avulsas.map(a => ({grupo: "avulsa", n: (MP[a.ref] || {}).d || a.ref, ref: a.ref, q: +a.q || 0})), sel: {type: "module", mod: m.id}});
    for (const pt of parts) if (pt.sel && pt.sel.type === "item" && !pt.item && pt.sel.item) pt.item = pt.sel.item;
    // Verificar o volume fechado, independentemente da abertura usada na vista.
    const caixas=parts.filter(p=>p.role==="drawerbox" && p.cut);
    const obstaculos=parts.filter(p=>p.cut && p.role!=="door" && p.role!=="front");
    const cruza=(a,b)=>a.x<b.x+b.w-.1 && b.x<a.x+a.w-.1 &&
      a.y<b.y+b.h-.1 && b.y<a.y+a.h-.1 && a.z<b.z+b.d-.1 && b.z<a.z+a.d-.1;
    const conflitos=new Set();
    for(const caixa of caixas) for(const obst of obstaculos) {
      if(caixa.slide===obst.slide || !cruza(caixa,obst)) continue;
      conflitos.add("Caixa em colisão com "+obst.name+". Ajuste o vão antes de orçamentar.");
    }
    problemasGavetas.push(...conflitos);
    const tanque=m.lavandaria?{x:X+xi0,y:Y0+yTop,z:Z0,base:Y0+yF,w:xi1-xi0,d:CD,partes:m.lavandaria.partes}:null;
    // Máquina de lavar: só desenho (objeto solto, ou dentro do caixote da máquina). Nunca vai para o custeio.
    const maquina=m.objeto==="maquina"?{x:X,y:Y0,z:Z0,w:m.w,h:m.h,d:m.d}
      :m.maquina?{x:X+xi0,y:Y0+yF,z:Z0,w:xi1-xi0,h:yT-yF,d:CD}:null;
    // roupeiro sutado: o perfil é do artigo de fora e recorta também as peças dos módulos lá dentro
    const pf = isSub ? null : perfilAbs(m, X, Z0);
    // Divisor de zona em ângulo (node.ang, em graus; só na divisão horizontal): o divisor fica inclinado na largura e
    // as peças da zona de BAIXO são cortadas por ele, com a maquinaria do sutado. Positivo = desce para a direita;
    // negativo = desce para a esquerda (o lado alto fica onde estava). A zona de cima continua com o chão direito.
    const angulos = [];
    for (const pl of planos) {
      const a = clamp(+pl.node.ang, -60, 60), desce = Math.tan(Math.abs(a) * Math.PI / 180) * pl.r.w, topo = pl.at + pl.sepT, x0 = X + pl.r.x, x1 = x0 + pl.r.w;
      const selG = {type: "grupo", mod: m.id, node: pl.node.id};
      if (desce > pl.size - 50) { errs.push("Divisor em ângulo: " + a + "° é demais para a zona de baixo (" + Math.round(pl.size) + " mm de altura, desce " + Math.round(desce) + " mm). Fica direito"); continue; }
      const res = sutar(m, {U: "x", E: "z", pts: a > 0 ? [[x0, topo], [x1, topo - desce]] : [[x0, topo - desce], [x1, topo]]}, [parts, ...pl.listas.map(s => s.L.parts)], {Y0, kInt: 0, subs: pl.listas, H: topo, so: new Set(pl.alvo), plano: pl.peca});
      const cima = pl.node.kids[pl.i + 1];
      if (cima.kids || cima.sub || (cima.items || []).length) res.avisos.push({level: "aviso", text: "A zona por cima do divisor em ângulo continua com o chão direito: as peças dela não acompanham o ângulo", sel: selG});
      angulos.push(res);
    }
    const sutadoArt = pf ? sutar(m, pf, [parts, ...subs.map(s => s.L.parts)], {Y0, Z0, kInt: pf.V === "z" ? zi0 : m.h - yT, subs}) : null;
    const sutado = !angulos.length ? sutadoArt : {avisos: [...angulos, sutadoArt || {avisos: []}].flatMap(x => x.avisos), fora: [...angulos, sutadoArt || {fora: []}].flatMap(x => x.fora), k: sutadoArt ? sutadoArt.k : 0,
      corte: [parts, ...subs.map(s => s.L.parts)].flat().reduce((n, q) => n + (q.sut || 0), 0)};
    return {sutado, tanque,maquina,problemasGavetas,notasGavetas, alturaGavetas: fyT - fyB, alturaInterior:yT-yF, parts, leaves, nodes, tops, rect, cd: CD, errs, S, subs, box: {bx0, bx1, yTop, BASE, zi0}};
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
      if(m.estrutura.some(o=>o.tipo==="costas" && o.p.tipo==="inset")) {
        for(const pt of L.parts) {
          if(["lateral","teto","fundo"].includes(pt.tipo) && pt.cut && String(pt.cut.o||"0000").padStart(4,"0")[1]==="0")
            W("aviso",nome+" · "+pt.tipo+" com costa inset e rasgo. Confirme a orla traseira no segundo dígito.",pt.sel||sm);
        }
      }
      if(m.canto) {
        const rem=m.estrutura.find(o=>o.canto);
        // coluna em dois caixotes: o artigo leva a porta e o painel de canto; cada caixote leva a sua lateral de canto
        const caixotes=[]; walk(m.root,n=>{ if(n.sub?.canto) caixotes.push(n.sub); });
        const temCega=m.estrutura.some(o=>o.cego) || (caixotes.length>0 && caixotes.every(c=>c.estrutura.some(o=>o.cego)));
        if((!rem && !m.canto.semRemate) || !temCega || (!m.canto.aberto && !m.estrutura.some(o=>o.tipo==="portas")))
          W("erro",nome+" · falta remate, lateral cega ou porta",sm);
        if(m.canto.largura>=m.w || (m.canto.painel ? m.canto.largura<(+rem?.p.lr||0) : m.canto.largura<=(+rem?.p.lr||0)))
          W("erro",nome+" · reveja a largura da zona cega e do remate",sm);
      }
      const portas = L.parts.filter(pt => pt.role === "door" && !pt.door?.sliding && pt.w > 0);
      for(const pt of portas) if(pt.w>610+1e-7) {
        const dica=portas.length===1?"considere dividir em duas portas":"reveja a divisão das portas";
        W("aviso", `${nome}: ${pt.name} com ${+pt.w.toFixed(2)} mm, acima de 610 mm por folha — ${dica}`,
          pt.sel||sm,{label:"Mais 1 porta",act:"door+",mod:m.id});
      }
      for(const pt of L.parts) {
        const guia=pt.hw?.find(x=>x.grupo==="corredica");
        const comprimento=guia?.estimativa ? 0 : +MP[guia?.ref]?.comp;
        if(comprimento>0 && pt.ctx?.PM>0 && comprimento>pt.ctx.PM)
          W("aviso",nome+" · corrediça "+guia.ref+" de "+comprimento+" mm para profundidade de "+Math.round(pt.ctx.PM)+" mm. Confirme a referência e a folga.",pt.sel||sm);
      }
      // peça maior do que a placa do material dela (só com as medidas da placa nas Matérias-Primas)
      for (const pt of L.parts) if (pt.cut && pt.mat && MP[pt.mat] && !cabeNaPlaca(pt.cut.L, pt.cut.W, MP[pt.mat]))
        W("aviso", `${nome}: ${pt.name} com ${Math.round(pt.cut.L)} × ${Math.round(pt.cut.W)} mm não cabe na placa ${pt.mat} (${Math.round(MP[pt.mat].comp)} × ${Math.round(MP[pt.mat].larg)} mm)` + (DIVIDE.has(pt.tipo) ? " — divida a peça: painel da peça › Dividir" : ""), pt.sel || sm);
      (L.sutado?.avisos || []).forEach(a => W(a.level, nome + " · " + a.text, a.sel || sm));
      L.problemasGavetas.forEach(e => W("erro", nome + " · " + e, sm));
      (L.notasGavetas || []).forEach(e => W("aviso", nome + " · " + e, sm));
      L.errs.forEach(e => W("erro", `${nome}: fórmula com erro — ${e}`, sm));
      if (top === m) {
        if (!m.estrutura.length && !L.subs.length && !L.parts.some(p=>p.cut)) W("info", `${nome}: volume vazio — insira laterais, teto, fundo… (janela «Peças do artigo»)`, sm);
        else {
          const has = t => m.estrutura.some(i => i.tipo === t);
          if (!has("lateral") && !L.subs.some(s=>s.m.estrutura.some(o=>o.tipo==="lateral"))) W("info", `${nome}: sem laterais`, sm);
          if (has("portas") && !has("teto") && m.h > 1200) W("aviso", `${nome}: portas de abrir sem teto`, sm);
        }
      }
      for (const lf of L.leaves) {
        const its = [...interioresDistribuidos(lf.node,lf.h)].sort((a, b) => a.y - b.y);
        its.forEach((it, k) => {
          const t = T[it.tipo], sel = {type: "item", mod: m.id, leaf: lf.id, item: it.id}, H = itemH(it);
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
      const varaos=L.parts.find(x=>x.hw?.some(h=>h.grupo==="varao" && h.regra==="prioridade_2"));
      if(varaos && !temPortas(top)) W("info",nome+" · Varão pela prioridade 2 do ValueSet. Confirme o acabamento Silk preto.",varaos.sel);
      if (L.parts.some(x => (x.hw || []).some(h => !h.ref || !MP[h.ref] || !MP[h.ref].preco))) W("info", `${nome}: tem ferragens sem referência ou sem preço — a confirmar`, sm);
    }
    if (p.wall.show && end > p.wall.len + 0.5) W("erro", `Os artigos ocupam ${Math.round(end)} mm e a parede tem ${p.wall.len} mm`, null, {label: "Ajustar à parede", act: "fit"});
    else if (p.wall.show && p.wall.len - end > 5 && end > 0) W("info", `Sobram ${Math.round(p.wall.len - end)} mm na parede`, null, {label: "Ajustar à parede", act: "fit"});
    return out;
  }
  // Encostos em planta. A tolerância só absorve arredondamentos das medidas em mm.
  function encostosPlanta(fl) {
    const eps=.01, perto=(a,b)=>Math.abs(a-b)<=eps;
    const posicoes=["F","D","T","E"];
    const volumes=[];
    for(const {m,L,top} of fl) {
      if(m!==top || m.objeto || m.maquina || m.retorno || (m.rot||0)%90) continue;
      let excluir=false;
      eachMod({modules:[m]},a=>{if(a.estrutura.some(o=>o.tipo==="portas_correr")) excluir=true;});
      if(excluir) continue;
      const r=(((m.rot||0)/90)%4+4)%4, x=m.x,z=m.z||0,y=m.elev||0;
      const w=r%2?m.d:m.w, d=r%2?m.w:m.d;
      const especial=m.canto || m.tampoJF || m.lavandaria || m.mmod || m.estrutura.some(o=>o.tipo.startsWith("recorte"));
      volumes.push({m,L,r,especial,x,z,y,X:x+w,Z:z+d,Y:y+m.h,vizinhos:[]});
    }
    const juntas=[];
    function ligar(a,b,face,i,f) {
      if(f-i<=eps || Math.min(a.Y,b.Y)-Math.max(a.y,b.y)<=eps) return;
      const eixo=face==="D"?"x":"z",valor=eixo==="x"?a.X:a.Z;
      juntas.push({altura:Math.max(a.Y,b.Y),eixo,valor,i,f});
      a.vizinhos.push({outro:b,face,i,f});
      b.vizinhos.push({outro:a,face:eixo==="x"?"E":"T",i,f});
    }
    volumes.forEach((a,k)=>{
      for(const b of volumes.slice(k+1)){
        const x=Math.max(a.x,b.x), X=Math.min(a.X,b.X), z=Math.max(a.z,b.z), Z=Math.min(a.Z,b.Z);
        if(perto(a.X,b.x)) ligar(a,b,"D",z,Z);
        if(perto(b.X,a.x)) ligar(b,a,"D",z,Z);
        if(perto(a.Z,b.z)) ligar(a,b,"F",x,X);
        if(perto(b.Z,a.z)) ligar(b,a,"F",x,X);
      }
    });
    const vistos=new Set(), grupos=[];
    for(const primeiro of volumes){
      if(vistos.has(primeiro) || !primeiro.vizinhos.length) continue;
      const membros=[primeiro], avisos=new Set(), segmentos=[];
      vistos.add(primeiro);
      for(const a of membros) for(const {outro} of a.vizinhos)
        if(!vistos.has(outro)){vistos.add(outro);membros.push(outro);}
      for(const a of membros){
        const {m,L,r}=a;
        if(+m.qty>1) avisos.add("Medidas para uma unidade desenhada de cada artigo.");
        if(a.especial) {
          avisos.add(m.name+" · forma especial, conferir em separado. Sem desconto automático nas peças vizinhas.");
          continue;
        }
        // Superfície sobre os volumes, sem balanço. Nunca converte tetos entre laterais em tampos.
        const transversal=r%2;
        segmentos.push({tipo:"superficie",ref:"",m,i:transversal?a.z:a.x,f:transversal?a.Z:a.X,
          linha:transversal?a.x:a.z,y:a.Y,larg:m.d,chave:["superficie",r]});
        for(const p of L.parts){
          const o=m.estrutura.find(v=>v.id===p.inst);
          if(!o || o.como || p.h<=0 || p.d<=0 || p.w<=0) continue;
          const tampo=o.vm?.startsWith("TAMPO_") && p.cut && p.eixos==="xzy";
          const vertical=o.tipo==="remate_v";
          if(!tampo && !vertical && !remates.includes(o.tipo)) continue;
          const tipo=tampo?"tampo":o.tipo, pvc=tipo==="rodape_pvc";
          if(!pvc && !p.cut) continue;
          const ref=pvc?p.hw?.find(h=>h.grupo==="rodape_pvc")?.ref:p.mat;
          const pos=vertical||tampo?"F":o.p.pos||"F", face=posicoes[(posicoes.indexOf(pos)+r)%4];
          const dx=p.x-m.x,dz=p.z;
          const x=a.x+[dx,dz,m.w-dx-p.w,m.d-dz-p.d][r];
          const z=a.z+[dz,m.w-dx-p.w,m.d-dz-p.d,dx][r];
          const X=x+(transversal?p.d:p.w), Z=z+(transversal?p.w:p.d);
          const eixo=face==="F"||face==="T";
          const i=eixo?x:z,f=eixo?X:Z,linha=eixo?z:x,esp=eixo?Z-z:X-x;
          let trechos=[[i,f]];
          if(!vertical && !tampo) for(const v of a.vizinhos){
            if(v.outro.especial || v.face!==face || v.outro.y>p.y+eps || v.outro.Y<p.y+p.h-eps) continue;
            const novos=[];
            for(const [ini,fim] of trechos){
              if(v.f<=ini+eps || v.i>=fim-eps) {novos.push([ini,fim]);continue;}
              if(v.i>ini+eps) novos.push([ini,v.i]);
              if(v.f<fim-eps) novos.push([v.f,fim]);
              avisos.add("Troços entre módulos descontados na proposta. Confirmar os encontros.");
            }
            trechos=novos;
          }
          const larg=pvc?p.h:vertical?p.cut.L:p.cut.W;
          const chave=[tipo,face,ref||m.id,o.vm||"",p.cut?.o,p.cut?.T,o.p.deitado,o.p.rodar,m.lacagem||""];
          if(!ref) avisos.add(m.name+" · falta referência, sem união automática.");
          const rodado=vertical && o.p.rodar==="S";
          if(rodado){
            chave.push(m.id);
            avisos.add("Remates rodados a 90° medidos em separado.");
          }
          for(const [ini,fim] of trechos)
            segmentos.push({tipo,ref,m,i:ini,f:fim,linha,y:p.y,larg,esp,altura:p.h,chave,
              pos:vertical?o.p.lado:tampo?null:pos,espessura:p.cut?.T,rodado,largRodado:rodado?p.cut.W:null});
        }
      }
      const cortes=[];
      for(const s of segmentos.sort((a,b)=>a.i-b.i)){
        const chave=JSON.stringify(s.chave);
        const anterior=cortes.find(c=>c.chave===chave && perto(c.f,s.i) && perto(c.linha,s.linha) &&
          perto(c.y,s.y) && perto(c.larg,s.larg) && perto(c.esp||0,s.esp||0) && perto(c.altura||0,s.altura||0) &&
          c.ultimo.vizinhos.some(v=>v.outro.m===s.m));
        const ultimo=membros.find(a=>a.m===s.m);
        if(anterior){
          anterior.f=s.f;anterior.ultimo=ultimo;anterior.artigos.push(s.m);
        } else cortes.push({...s,chave,ultimo,artigos:[s.m]});
      }
      const totais=new Map();
      for(const c of cortes){
        delete c.ultimo;
        c.comp=c.rodado?c.largRodado:c.f-c.i;
        if(c.tipo==="superficie") continue;
        const area=c.tipo==="tampo" || c.tipo==="remate_v";
        const chave=JSON.stringify([c.tipo,c.ref,c.espessura,area?null:c.larg]);
        const t=totais.get(chave)||{tipo:c.tipo,ref:c.ref,area,espessura:c.espessura,larg:c.larg,valor:0,qt:0};
        t.valor+=area?c.comp*c.larg/1e6:c.comp/1000;
        t.qt++;
        totais.set(chave,t);
      }
      // Alternativas para filas direitas. Mantêm os extremos exteriores e
      // cobrem apenas intervalos interiores entre peças da mesma secção.
      const alternativas=[];
      if(membros.every(a=>!a.especial && a.r===primeiro.r && perto(a.y,primeiro.y) &&
          perto(a.Y,primeiro.Y) && perto(a.m.d,primeiro.m.d) &&
          perto(a.r%2?a.x:a.z,primeiro.r%2?primeiro.x:primeiro.z))){
        const fila=membros.slice().sort((a,b)=>a.r%2?a.z-b.z:a.x-b.x);
        const emLinha=fila.every((a,k)=>!k || perto(a.r%2?a.z:a.x,a.r%2?fila[k-1].Z:fila[k-1].X));
        if(emLinha) for(const base of cortes){
          if(!base.ref || base.rodado || !(base.tipo==="tampo" || ["F","T"].includes(base.pos)) ||
              base.tipo==="remate_v" || !base.artigos.includes(fila[0].m)) continue;
          const lista=cortes.filter(c=>c.chave===base.chave && perto(c.linha,base.linha) && perto(c.y,base.y) &&
            perto(c.larg,base.larg) && perto(c.esp,base.esp) && perto(c.altura,base.altura));
          if(lista.length<2 || !lista.every((c,k)=>!k || c.i>=lista[k-1].f-eps)) continue;
          const artigos=lista.flatMap(c=>c.artigos);
          if(artigos.length!==fila.length || artigos.some((m,k)=>m!==fila[k].m)) continue;
          const comp=lista.at(-1).f-base.i, extra=comp-lista.reduce((n,c)=>n+c.comp,0);
          if(extra>eps) alternativas.push({...base,comp,extra,artigos});
        }
      }
      grupos.push({artigos:membros.map(a=>a.m),cortes,alternativas,totais:[...totais.values()],avisos:[...avisos]});
    }
    return {grupos,juntas};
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
    m.id = uid("m"); delete m.dentro; delete m.zin; delete m.dzona; delete m.mvx; delete m.mvz; delete m.mvy;
    delete m.martelo; delete m.martelo_preco; delete m.pedido; delete m.refaz;
    for(const i of [...m.estrutura,...guardadas(m).map(r=>r.peca)]) i.id=uid("e");
    walk(m.root, n => { n.id = uid("v"); if (n.items) n.items.forEach(i => { i.id = uid("p"); }); if (n.sub) reid(n.sub); });
    return m;
  }
  // ficheiros e projetos gravados por versões anteriores: preencher o que falta
  // Roupeiros de correr: o caixote ja fica recuado das portas, por isso o bloco de gavetas so recua 30 mm da frente
  // (divisao em profundidade «75mm:1» -> «30mm:1»). Uma vez por bloco (recCorrer); depois vale o que o utilizador escrever.
  function regraCorrer(p) {
    for (const top of p.modules || []) {
      let correr = false; eachMod({modules: [top]}, a => { if (a.estrutura.some(o => o.tipo === "portas_correr")) correr = true; });
      if (correr) eachMod({modules: [top]}, a => { const r = a.root;
        if (a.recCorrer || !r || r.dir !== "d" || !(r.sizes?.[0] > ZERO)) return;
        let gav = false; eachMod({modules: [a]}, b => { if (b.estrutura.some(o => /^gaveta/.test(o.tipo))) gav = true; });
        if (gav) { r.sizes[0] = 30; a.recCorrer = true; } });
    }
    return p;
  }
  function migrate(p) {
    const antes4 = (p.versao || 3) < 4 && !p.novo;
    eachMod(p, m => {
      if(m.canto && m.estrutura.some(o=>o.cego && o.tipo==="painel")) {
        for(const o of m.estrutura) {
          if(o.tipo==="lateral" && !o.vm && !o.orla) Object.assign(o,{vm:"LATERAL_2011",orla:"2011"});
          if(o.tipo==="costas" && !o.vm && !o.orla) {
            o.p.tipo="onset";o.vm="COSTA_ONS_0000";o.orla="0000";
          }
          if(o.cego && o.tipo==="painel") {
            Object.assign(o,{tipo:"lateral",vm:"LATERAL_2011",orla:"2011",p:{lado:m.canto.lado}});
            if(o.mat==="=@MATERIAL_LATERAIS") o.mat=null;
          }
          if(o.tipo==="portas" && o.ferr?.dobradica?.ref==="FER0014" && !o.ferr.dobradica.prioridade) {
            delete o.ferr.dobradica.ref;
            o.ferr.dobradica.prioridade=3;
          }
        }
      }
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
    p.fav = p.fav || []; p.versao = 5; return regraCorrer(p);
  }
  // Insere uma peça de estrutura respeitando «único» / «único por lado» / grupos exclusivos
  function addInst(m, tipo, p = {}) {
    const t = T[tipo];
    if(remates.includes(tipo)) {
      const base=m.estrutura.find(o=>o.tipo===tipo);
      const pos=p.pos||"F";
      if(m.estrutura.some(o=>(tipo==="rodateto"?o.tipo===tipo:["rodape","rodape_pvc"].includes(o.tipo)) && (o.p.pos||"F")===pos))
        return {erro:"Já existe uma peça nesta posição."};
      if(base) {
        const o=clone(base);
        o.id=uid("e"); o.adj={}; o.p={...o.p,recuo:0,...p,pos};
        for(const u of o.un||[]) u.id=uid("u");
        m.estrutura.push(o);
        return {inst:o};
      }
    }
    if (t.unico_por) { const v = p[t.unico_por] || defaults(tipo)[t.unico_por]; if (m.estrutura.some(i => i.tipo === tipo && i.p[t.unico_por] === v)) return {erro: `${t.n} (${t.params[t.unico_por].op[v]}) já existe`}; }
    else if (t.unico && m.estrutura.some(i => i.tipo === tipo)) return {erro: `${t.n} já existe neste artigo`};
    if (t.grupo_unico && !remates.includes(tipo)) {
      const other = m.estrutura.find(i => T[i.tipo].grupo_unico === t.grupo_unico && i.tipo !== tipo);
      if (other) m.estrutura = m.estrutura.filter(i => i !== other);
    }
    if(tiposFrente.includes(tipo) && m.frentesGuardadas) {
      m.frentesGuardadas=guardadas(m).filter(r=>r.peca.tipo!==tipo);
      if(!m.frentesGuardadas.length) delete m.frentesGuardadas;
    }
    const o = inst(tipo, p);
    // variante por defeito ao inserir a mao (ex.: Lateral [2011]); os modelos ja feitos trazem a deles
    const vd = t.vm_def && (t.vm || []).find(v => v.cod === t.vm_def); if (vd) { o.vm = vd.cod; o.orla = vd.orla; }
    if (tipo === "guarnicao") o.gv = 2;
    m.estrutura.push(o); return {inst: o};
  }

  return {perfil, alturaEm, caixaSutada, MIN_CORTE_SUTADO, SISTEMAS_CORRER,opcoesLavandaria,nomeLocal, CAT, T, MP, PROD, FRONT, temPortas, uid, clone, clamp, leaf, item, inst, itemH, artigo, caixa, cols, TEMPLATES, BOARDS, boardsAll, mpByTipo, decor, esp, isBoard,
    newProject, walk, eachMod, findMod, findNode, findItem, findInst, splitLeaf, divide, redivide, parseDiv, DIVIDE, cabeNaPlaca, planoGavetas, gavetaLocal, interioresDistribuidos, divExpr, mergeAt, joinGroup, collectItems, putSub, takeSub,
    encostosPlanta, frenteSeparavel, modoFrente, guardadas, trocarFrente, preverFrente, podeAdaptar, adaptarModelo, layout, flat, cost, check, fitWall, repack, parseCommand, reid, migrate, regraCorrer, addInst, vsGet, vsGeral, matFor, foot, inRow, defaults, pesAlt, REGRAS, matPadrao, ferrPadrao, hasFronts, corBranca, ticTac, ePuxadorTicTac, ePuxadorJ, puxadorJ, puxadorJGaveta};
})();
