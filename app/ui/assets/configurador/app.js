// GERADO por LE_CLAUDE\...\SIMULADOR_3D\construir_martelo.py — não editar aqui: a fonte é o simulador.
"use strict";
// Interface do simulador (v3): artigo = volume geral + peças do catálogo. Estado, desfazer, painéis, paleta gerada
// pelo catálogo, arrastar e largar, cotas editáveis, recuos/aumentos nas 4 arestas, ValueSet em 3 níveis, ferragens e custeio.

(() => {
  const $ = s => document.querySelector(s);
  const h = (tag, attrs = {}, ...kids) => {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (k === "class") e.className = v; else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
      else if (k === "html") e.innerHTML = v; else if (v !== false && v != null) e.setAttribute(k, v === true ? "" : v);
    }
    for (const k of kids.flat()) if (k != null && k !== false) e.append(k.nodeType ? k : document.createTextNode(k));
    return e;
  };
  const eur = v => (v || 0).toLocaleString("pt-PT", {minimumFractionDigits: 2, maximumFractionDigits: 2}) + " €";
  const mm = v => Math.round(v).toLocaleString("pt-PT");
  // modo cliente (classe «modo-cliente» no body): o ecrã não mostra custos, preços de compra nem referências ao lado deles.
  // O que é só de dentro leva a classe «so-interno» (escondida por CSS); textos de listas usam cliente().
  const cliente = () => document.body.classList.contains("modo-cliente");
  const interno = e => { e.classList.add("so-interno"); return e; };
  const {clone, clamp, T, MP, CAT} = Model;
  const KEY = "martelo-sim3d-v3";
  const tName = t => (T[t] || {}).n || t;
  const mpName = r => r ? (MP[r] ? `${r} · ${MP[r].d}` : r + " (não existe)") : "sem referência";
  const AXN = {x: ["Esquerda", "Direita"], y: ["Baixo", "Cima"], z: ["Trás", "Frente"]};
  // tipos de divisor, como o «Tipo» do imos
  const PT_H = ["prateleira", "teto", "fundo"];
  const CORRER_AJUDA = "Gaveta de correr (prateleira de correr): frente de gaveta, fundo [2222] e corrediça. Edita-se como uma gaveta normal (altura, puxador, corrediça); só a caixa é diferente.";
  const DIVT = {h: {prateleira: "Prateleira amovível", fixa: "Prateleira fixa", fundo: "Fundo", teto: "Teto (topo)", virt: "Virtual (só zonas)"}, v: {fixa: "Divisória", virt: "Virtual (só zonas)"}, d: {fixa: "Painel", virt: "Virtual (só zonas)"}};
  const dims3 = o => `${mm(o.h)} × ${mm(o.w)} × ${mm(o.d)}`; // sempre Altura × Largura × Profundidade
  // famílias de peças que se podem esconder no 3D (menu «Ver» e botão direito do rato)
  const CATS = {laterais: "Laterais", teto: "Teto", fundo: "Fundo", costas: "Costas", prateleiras: "Prateleiras", divisorias: "Divisórias", gavetas: "Gavetas", remates: "Rodapé, rodateto, remates e pés", interior: "Varões, LED e acessórios"};
  const NA_BIBLIOTECA = ["vazio", "caixa", "cantoE", "cantoD"];
  // Modelos de fábrica que entram na biblioteca do utilizador como modelos normais: dá para pôr notas, mudar de grupo,
  // alterar e tirar. Regra do Paulo (14-12-2026): os módulos criados por IA entram sempre assim, para ele os rever.
  // Um modelo tirado fica só marcado (oculto), para não voltar a aparecer.
  const SEMENTES = ["lavColunaE", "lavColunaD", "lavInf1", "lavMaq", "lavSup1", "lavSup2", "lavDesp", "lavObjMaq", "lavLEsq", "lavLDir"]; // modelos de fábrica que aparecem na Biblioteca; os outros são os do utilizador
  // coluna da esquerda com largura ajustável (arrastar a borda direita)
  (function () {
    const g = document.querySelector("#left-grip"), main = document.querySelector("main"); if (!g || !main) return;
    const poe = w => { main.style.setProperty("--lw", Math.max(200, Math.min(700, Math.round(w))) + "px"); window.dispatchEvent(new Event("resize")); };
    try { const w = +localStorage.getItem("cfg3d_lw"); if (w) poe(w); } catch (e) { /* sem memória local */ }
    g.addEventListener("pointerdown", ev => {
      ev.preventDefault(); g.setPointerCapture(ev.pointerId); g.style.background = "rgba(180,60,50,.35)";
      const x0 = ev.clientX, w0 = g.parentElement.getBoundingClientRect().width; let w = w0;
      const move = e => { w = w0 + e.clientX - x0; poe(w); };
      const up = () => { g.removeEventListener("pointermove", move); g.removeEventListener("pointerup", up); g.style.background = ""; try { localStorage.setItem("cfg3d_lw", String(Math.round(w))); } catch (e) { /* idem */ } };
      g.addEventListener("pointermove", move); g.addEventListener("pointerup", up);
    });
    g.addEventListener("dblclick", () => { main.style.removeProperty("--lw"); window.dispatchEvent(new Event("resize")); try { localStorage.removeItem("cfg3d_lw"); } catch (e) { /* idem */ } });
  })();
  // coluna da direita (painel do artigo / peça): também se alarga, arrastando a borda esquerda
  (function () {
    const g = document.querySelector("#right-grip"), main = document.querySelector("main"); if (!g || !main) return;
    const poe = w => { main.style.setProperty("--rw", Math.max(260, Math.min(760, Math.round(w))) + "px"); window.dispatchEvent(new Event("resize")); };
    try { const w = +localStorage.getItem("cfg3d_rw"); if (w) poe(w); } catch (e) { /* sem memória local */ }
    g.addEventListener("pointerdown", ev => {
      ev.preventDefault(); g.setPointerCapture(ev.pointerId); g.style.background = "rgba(180,60,50,.35)";
      const x0 = ev.clientX, w0 = g.parentElement.getBoundingClientRect().width; let w = w0;
      const move = e => { w = w0 - (e.clientX - x0); poe(w); };
      const up = () => { g.removeEventListener("pointermove", move); g.removeEventListener("pointerup", up); g.style.background = ""; try { localStorage.setItem("cfg3d_rw", String(Math.round(w))); } catch (e) { /* idem */ } };
      g.addEventListener("pointermove", move); g.addEventListener("pointerup", up);
    });
    g.addEventListener("dblclick", () => { main.style.removeProperty("--rw"); window.dispatchEvent(new Event("resize")); try { localStorage.removeItem("cfg3d_rw"); } catch (e) { /* idem */ } });
  })();
  // pesquisa: várias palavras por qualquer ordem, separadas por espaço ou por «%» (regra de todas as caixas de pesquisa)
  const semAcento = t => String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toUpperCase();
  const termos = q => semAcento(q).split(/[\s%]+/).filter(Boolean);
  // explicações (tooltips) dos botões e campos, pela etiqueta: assim todos os sítios onde aparecem ficam explicados
  const DICAS = {
    "⟳ Rodar 90°": "Roda o artigo 90° no chão, para construções em L ou em U (tecla R)",
    "Duplicar": "Faz uma cópia deste artigo ao lado, com as mesmas peças e medidas",
    "Gravar na biblioteca": "Guarda este artigo como modelo, para o voltar a usar noutros orçamentos (separador «Biblioteca»)",
    "Espelhar": "Troca a esquerda com a direita: colunas, dobradiças e lado das portas",
    "Remover": "Tira este artigo (ou esta peça) do desenho. Ctrl+Z desfaz",
    "Juntar": "Junta à lista a referência escolhida",
    "Ir para a zona": "Escolhe a zona onde este bloco está metido",
    "Pôr solto no ambiente": "Tira o bloco da zona e deixa-o como artigo solto, com as medidas que tem agora",
    "Tirar da zona": "Remove este bloco da zona (a zona fica vazia)",
    "Meter numa zona…": "Mete este artigo dentro de uma zona de outro artigo: passa a ter as medidas da zona",
    "Isolar": "Mostra só este artigo no 3D (tecla I)", "Mostrar todos": "Volta a mostrar todos os artigos",
    "Caixa completa": "Laterais, teto, fundo, costas e rodapé de uma vez", "Caixa sem rodapé": "Laterais, teto, fundo e costas, sem rodapé",
    "Voltar à automática": "Deita fora o texto escrito à mão e volta à descrição feita a partir do desenho",
    "+ Operação manual": "Junta mão de obra, montagem ou CNC a este artigo: fica como linha «operação manual» no custeio do Martelo",
    "Editar": "Muda a descrição, a máquina, o tempo ou a quantidade",
    "Guardar": "Guarda e fecha", "Cancelar": "Fecha sem guardar",
    "Nome": "Nome do artigo: é o código do item no orçamento",
    "Altura A": "Altura total do artigo, em mm (com rodapé ou pés e rodateto)", "Largura L": "Largura total do artigo, em mm (com remates e laterais de acabamento)",
    "Profund. P": "Profundidade total do artigo, em mm (com as portas)", "Quantidade": "Quantos artigos iguais a este leva o orçamento",
    "Elevação": "Altura do chão à base do artigo, em mm (móveis suspensos)", "Da parede": "Distância da parede de trás ao artigo, em mm",
    "Lacagem das frentes": "Acabamento de lacagem para portas e frentes de gaveta deste artigo",
    "Cêntimos por peça": "Colas, parafusos, cavilhas e tampas: valor por cada peça cortada deste artigo (com as dos blocos lá dentro). Conta uma só vez por artigo",
    "Descrição": "Texto da linha no custeio", "Máquina": "A tarifa por hora desta máquina dá o custo da operação",
    "Tempo por unidade (min)": "Minutos para fazer UMA unidade", "Esquerda": "mm a recuar (−) ou a aumentar (+) na aresta da esquerda",
    "Direita": "mm a recuar (−) ou a aumentar (+) na aresta da direita", "Trás": "mm a recuar (−) ou a aumentar (+) na aresta de trás",
    "Frente": "mm a recuar (−) ou a aumentar (+) na aresta da frente",
  };
  const dica = t => typeof t === "string" ? (DICAS[t] || DICAS[t.replace(/\s*\(.*$/, "")] || null) : null;
  // caixa para escolher uma ferragem pela DESCRIÇÃO: abre a pesquisa das Matérias-Primas
  const btnProcura = (texto, pick, tip) => h("button", {class: "btn small ghost", title: tip || "Abre a pesquisa das Matérias-Primas: procure pela descrição, com várias palavras separadas por espaço ou por % (ex.: pe%nivelador%100)", onclick: () => searchMP("", pick, true)}, texto);
  const catOf = p => p.role === "door" || p.role === "void" ? "" : (p.role === "front" || p.role === "drawerbox" || p.tipo === "gaveta_int") ? "gavetas" : (p.tipo === "lateral" || p.tipo === "lateral_acab") ? "laterais"
    : p.tipo === "teto" ? "teto" : p.tipo === "fundo" ? "fundo" : p.tipo === "costas" ? "costas" : ["prateleira", "prateleira_fixa", "sapateira"].includes(p.tipo) ? "prateleiras"
    : p.role === "divider" ? "divisorias" : ["rodape", "rodape_pvc", "rodateto", "remate_v", "guarnicao", "guarnicao_aba", "pes"].includes(p.tipo) ? "remates" : p.role === "item" ? "interior" : "";

  // ---------- Estado ----------
  let P = Model.migrate(load(KEY + "-proj") || Model.newProject());
  let lib = window.qt ? [] : load(KEY + "-lib") || [];
  let versaoVar = "";
  let variants = load(KEY + "-var") || [];
  let sel = null, hover = null, hist = [], redo = [];
  const ui = {doorMode: "open", cotas: true, zonas: true, snap: true, view: "orbit", left: "proj", lastTotal: null, drag: null, hideFronts: false,
    pick: "auto", wire: false, hideWall: false, isolate: null, hidden: new Set(), hideCat: new Set(), shelfSplit: true, pickZone: null,
    div: {dir: "v", expr: "1:1", tipo: "fixa", ang: 0}, cfgChips: false, modalFn: null};
  function load(k) { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } }
  const CHIPS0 = ["prateleira", "prateleira_fixa", "divisoria", "gaveta_int", "varao", "led", "sapateira", "varao_extraivel", "calceiro"];
  let zoneChips = [...new Set((load(KEY + "-chips") || CHIPS0).map(k=>k==="cesto"?"varao_extraivel":k))];
  function save() { try { localStorage.setItem(KEY + "-chips", JSON.stringify(zoneChips)); localStorage.setItem(KEY + "-proj", JSON.stringify(P)); if (!window.qt) localStorage.setItem(KEY + "-lib", JSON.stringify(lib)); localStorage.setItem(KEY + "-var" + versaoVar, JSON.stringify(variants)); } catch (e) {} if (window.SIM_ON_SAVE) window.SIM_ON_SAVE(); }
  function snap() { hist.push(JSON.stringify(P)); if (hist.length > 120) hist.shift(); redo = []; }
  function change(fn) {
    const antes=portasAntes(), fechados=P.modules.filter(Model.temPortas);
    snap(); fn(); Model.regraCorrer(P); save(); render();
    confirmarLarguras(antes);
    for(const top of fechados) {
      if(!P.modules.includes(top) || Model.temPortas(top)) continue;
      const ferragens=layouts.filter(l=>l.top===top).flatMap(l=>l.L.parts)
        .flatMap(p=>p.hw||[]).filter(f=>["varao","suporte_varao"].includes(f.grupo) && f.regra==="prioridade_2");
      if(!ferragens.length) continue;
      const refs=[...new Set(ferragens.map(f=>mpName(f.ref)))];
      const aviso=top.name+" · Sem portas e com interior diferente de branco. O desenho passou a usar a prioridade 2 do ValueSet para a ferragem do varão (Silk preto). "+refs.join(" · ")+". O orçamento mantém-se até atualizar.";
      if(!askDlg.open) escolher(aviso,[["Entendido",()=>{},"primary"]]);
      else toast(aviso);
    }
  }
  function undo() { if (!hist.length) return toast("Nada para desfazer"); redo.push(JSON.stringify(P)); P = JSON.parse(hist.pop()); validateSel(); save(); render(); toast("Desfeito"); }
  function redoIt() { if (!redo.length) return; hist.push(JSON.stringify(P)); P = JSON.parse(redo.pop()); validateSel(); save(); render(); }
  // artigo pelo id: do projeto ou dentro de uma zona (sub-artigo); topId = o artigo do projeto a que pertence
  const modOf = id => (Model.findMod(P, id) || {}).m;
  const topId = id => { const f = Model.findMod(P, id); return f ? f.top.id : null; };
  const isSub = m => { const f = m && Model.findMod(P, m.id); return !!(f && f.host); };
  function validateSel() {
    if (!sel) return;
    const m = modOf(sel.mod); if (!m) { sel = null; return; }
    if (sel.type === "item" && !Model.findItem(P, sel.item)) sel = {type: "module", mod: m.id};
    if (sel.type === "peca" && !Model.findInst(m, sel.inst)) sel = {type: "module", mod: m.id};
    if ((sel.type === "leaf" || sel.type === "sep" || sel.type === "grupo") && !Model.findNode(m, sel.leaf || sel.node)) sel = {type: "module", mod: m.id};
    if (sel.type === "grupo" && !Model.findNode(m, sel.node).node.kids) sel = {type: "leaf", mod: m.id, leaf: sel.node};
  }
  // objeto editável da seleção (instância da estrutura, peça do vão ou divisão)
  function target(s, create) {
    const t = alvo(s, create);
    if (t && /:led$/.test(s.key || "") && ["prateleira", "prateleira_fixa"].includes(t.tipo) && t.o?.p?.led === "S")
      return {...t, ledSob: true, adj: t.o.ledAdj || (create ? (t.o.ledAdj = {}) : {})};
    return t;
  }
  function alvo(s, create) {
    if (!s) return null; const m = modOf(s.mod); if (!m) return null;
    if (s.type === "peca") {
      const o = Model.findInst(m, s.inst); if (!o) return o;
      // gavetas exteriores: com uma frente escolhida, as arestas (folgas) são só dessa gaveta; «Todas» = as do conjunto
      const gi = o.tipo === "gavetas_ext" && !ui.gavTodas && s.key ? (/:f(\d+)$/.exec(s.key) || [])[1] : null;
      if (gi == null) return {m, o, tipo: o.tipo, adj: o.adj};
      const adj = (o.gadj || {})[gi] || (create ? ((o.gadj = o.gadj || {})[gi] = {}) : {});
      return {m, o, tipo: o.tipo, adj, gav: +gi};
    }
    if (s.type === "item") { const f = Model.findItem(P, s.item); return f && {m, o: f.item, tipo: f.item.tipo, leaf: f.leaf, adj: f.item.adj}; }
    if (s.type === "sep") {
      const f = Model.findNode(m, s.node); if (!f) return null; const node = f.node;
      let adj = node.adj && node.adj[s.index];
      if (!adj && create) { node.adj = node.adj || {}; adj = node.adj[s.index] = {}; }
      const tp = node.dir === "v" ? "divisoria" : node.dir === "d" ? "divisao_p" : PT_H.includes(node.pt) ? node.pt : "prateleira_fixa";
      node.sx = node.sx || {}; const x = node.sx[s.index] = node.sx[s.index] || {};
      x.p = {...Model.defaults(tp), ...(x.p || {})}; x.ferr = x.ferr || {}; x.adj = adj || {};
      return {m, o: x, tipo: node.dir === "v" ? "divisoria" : node.dir === "d" ? "divisao_p" : PT_H.includes(node.pt) ? node.pt : "prateleira_fixa", sep: node, adj: x.adj};
    }
    return null;
  }

  // ---------- Vista ----------
  const view = new View3D($("#viewport"));
  let layouts = [], costNow = null, warns = [];
  let encostos={grupos:[],juntas:[]};
  function compute() {
    layouts = Model.flat(P); // artigos do projeto + os que estão dentro de zonas
    encostos=ui.view==='plan' && !ui.isolate?Model.encostosPlanta(layouts):{grupos:[],juntas:[]};
    costNow = Model.cost(P, layouts);
    const seen = new Map(); warns = [];
    for (const w of Model.check(P, layouts)) { const k = w.level + w.text; if (seen.has(k)) seen.get(k).n++; else { const c = {...w, n: 1}; seen.set(k, c); warns.push(c); } }
    warns.forEach(w => { if (w.n > 1) w.text += ` (×${w.n})`; });
    const order = {erro: 0, aviso: 1, info: 2}; warns.sort((a, b) => order[a.level] - order[b.level]);
  }
  function matches(p, s) {
    const q = p.sel || {}; if (!s) return false;
    if (s.type === "peca") return q.type === "peca" && q.inst === s.inst;
    if (s.type === "item") return q.type === "item" && q.item === s.item;
    if (s.type === "sep") return q.type === "sep" && q.node === s.node && q.index === s.index;
    return false;
  }
  const partsOf = s => { const out = []; for (const {L} of layouts) for (const p of L.parts) if (matches(p, s)) out.push(p); return out; };
  function partKeysFor(s) { return new Set(partsOf(s).map(p => p.key)); }
  function edgePart() {
    if (!sel || !["peca", "item", "sep"].includes(sel.type)) return null;
    const ps = partsOf(sel).filter(p => p.w && p.kind !== "none" && p.role !== "drawerbox" && p.kind !== "pe");
    return ps.find(p => p.key === sel.key) || ps.find(p => p.cut) || ps[0] || null;
  }
  // ---------- Arestas da peça escolhida: folga, encosto ou choque ----------
  // Estado de uma aresta em relação ao que a rodeia (a zona onde a peça está, o volume do artigo e as outras placas):
  //   g > 0  folga de g mm até ao limite mais próximo        -> «dentro» (verde)
  //   g < 0  entra g mm noutra peça ou sai da zona / volume  -> «fora» (vermelho)
  //   g = 0  encostada (alinhada com a zona ou a tocar noutra peça) -> «ancorado» (amarelo)
  const IMAN = 6, SZ = {x: "w", y: "h", z: "d"};
  function estadoAresta(p, a, end) {
    if (!p || !p.w) return null;
    const outros = ["x", "y", "z"].filter(k => k !== a), E = end ? p[a] + p[SZ[a]] : p[a], meio = p[a] + p[SZ[a]] / 2;
    const lims = [], junta = (c, nome) => lims.push({g: Math.round((end ? c - E : E - c) * 10) / 10, nome});
    const top = topId(p.mod), q = p.sel || {}, m = modOf(p.mod);
    // a zona (peça do interior ou divisor) ou, numa peça de estrutura, o volume do artigo
    let cx = null, nomeCx = "limite da zona";
    if (q.type === "item") { const lf = leafById(q.leaf); if (lf) cx = lf; }
    else if (q.type === "sep" && m) { const lay = layouts.find(l => l.m === m), info = lay && lay.L.nodes[q.node]; if (info) cx = {x: m.x + info.r.x, y: m.elev + info.r.y, z: (isSub(m) ? m.zin || 0 : 0) + info.r.z, w: info.r.w, h: info.r.h, d: info.r.d}; }
    else if (m) { cx = {x: m.x, y: m.elev, z: isSub(m) ? m.zin || 0 : 0, w: m.w, h: m.h, d: m.d}; nomeCx = "limite do volume"; }
    if (cx) junta(end ? cx[a] + cx[SZ[a]] : cx[a], nomeCx);
    // as outras placas do artigo que ficam nesse lado e à frente desta aresta
    for (const l of layouts) if (l.top.id === top) for (const o of l.L.parts) {
      if (o === p || o.key === p.key || o.inst === p.inst || o.kind !== "board" || !o.w || ["door", "front", "drawerbox", "void", "hw"].includes(o.role)) continue;
      if (!outros.every(k => Math.min(p[k] + p[SZ[k]], o[k] + o[SZ[k]]) - Math.max(p[k], o[k]) > 1)) continue;
      if (end ? o[a] > meio : o[a] + o[SZ[a]] < meio) junta(end ? o[a] : o[a] + o[SZ[a]], `«${o.name}»`);
    }
    if (!lims.length) return null;
    const perto = lims.reduce((b, x) => x.g < b.g || (x.g === b.g && x.nome[0] === "«") ? x : b); // em empate, diz a peça
    return {g: Math.abs(perto.g) < 0.3 ? 0 : perto.g, nome: perto.nome, estado: Math.abs(perto.g) < 0.3 ? "ancorado" : perto.g > 0 ? "dentro" : "fora"};
  }
  const txtAresta = st => !st ? "" : st.estado === "ancorado" ? `ancorada: ${st.nome}` : st.estado === "dentro" ? `folga de ${mm(st.g)} mm (${st.nome})` : `passa ${mm(-st.g)} mm (${st.nome})`;
  // Põe uma aresta em «v» mm (− recua, + aumenta). Com o íman, se ficar a menos de IMAN mm de um limite, encosta-se a ele.
  function poeAresta(adj, a, end, v, iman) {
    const k = a + end, poe = x => { if (x) adj[k] = x; else delete adj[k]; };
    poe(v); compute();
    let st = estadoAresta(edgePart(), a, end);
    if (iman && st && st.g && Math.abs(st.g) <= IMAN) { v = Math.round((v + st.g) * 10) / 10; poe(v); compute(); st = estadoAresta(edgePart(), a, end); }
    return {v, st};
  }
  // cores das pegas: azul = aresta por mexer; verde / vermelho / amarelo = a aresta que se arrasta ou que já foi mexida
  function coresArestas(t) {
    const p = edgePart(); if (!p || !t) return null;
    const out = {}, dg = ui.drag && ui.drag.mode === "edge" ? ui.drag.axis + ui.drag.end : null, ax = p.eixos || "xzy";
    for (const a of [ax[0], ax[1]].filter(a => !p.arestas || p.arestas.includes(a))) for (const end of [0, 1]) {
      const k = a + end; if (k !== dg && !(t.adj || {})[k]) continue;
      const st = estadoAresta(p, a, end); if (st) out[k] = st.estado;
    }
    return out;
  }

  function build3d(extra = {}) {
    const openSlides = new Set();
    if (sel && sel.type === "item") { const f = Model.findItem(P, sel.item); if (f && f.item.tipo === "gaveta_int") openSlides.add(f.item.id); }
    const m = selMod(), gx = m && m.estrutura.find(i => i.tipo === "gavetas_ext");
    if (gx && ui.doorMode === "open" && (sel.type === "module" || (sel.type === "peca" && sel.inst === gx.id))) for (let i = 0; i < +gx.p.n; i++) openSlides.add(m.id + ":gx" + i);
    const t = target(sel);
    // porta escolhida: fechar as portas para as pegas das arestas ficarem em cima da porta
    view.doorMode = t && ["portas", "portas_correr"].includes(t.tipo) && ui.doorMode !== "hidden" ? "closed" : ui.doorMode;
    view.build(P, layouts, {
      sel, selKeys: partKeysFor(sel), hoverKeys: partKeysFor(hover && hover.sel), hoverLeaf: hover && hover.leaf,
      edgePart: edgePart(), edgeAdj: t && t.adj, edgeCor: coresArestas(t), hideFronts: ui.hideFronts, wire: ui.wire, hideWall: ui.hideWall, isolate: ui.isolate, hide: isHidden,
      juntas:encostos.juntas, openSlides, labels: [...(ui.cotas ? cotas() : []), ...(mostrarZonas() ? zonasNum() : [])], dimLines: ui.cotas ? dimLines() : null, ...extra,
    });
  }
  const isHidden = p => ui.hidden.has(p.key) || ui.hideCat.has(catOf(p));
  function render() { if (ui.isolate && !P.modules.some(m => m.id === ui.isolate)) ui.isolate = null; compute(); build3d(); renderLeft(); renderInspector(); renderPrice(); renderWarnings(); renderInicio(); renderTop(); if (ui.modalFn && $("#modal").open) ui.modalFn(); }
  function renderLive(extra) { compute(); build3d(extra); renderPrice(); }

  // ---------- Números das zonas (só para ver) ----------
  // Zonas do artigo: 1, 2, 3… (vertical: da esquerda para a direita; horizontal: de baixo para cima; profundidade: da frente).
  // Subzonas: «subzona/zona» (1/1, 2/1, 3/1); mais fundo, «1/2/1». Um módulo metido numa zona continua a conta dela.
  // Não mexe em peças, regras nem ferragens: são só etiquetas por cima do 3D.
  const mostrarZonas=()=>ui.view==="plan"?!!ui.zonasPlanta:ui.zonas;
  function zonasNum() {
    const out = [];
    const rec = (m, node, path) => {
      if (node.kids) return node.kids.forEach((k, i) => rec(m, k, [i + 1, ...path]));
      if (node.sub) return rec(node.sub, node.sub.root, path);
      if (!path.length) return;
      const lay = layouts.find(l => l.m === m), lf = lay && lay.L.leaves.find(x => x.id === node.id); if (!lf) return;
      out.push({mod: m.id, p: [lf.x + lf.w / 2, lf.y + lf.h / 2, lf.z + lf.d], text: path.join("/"), cls: "zona" + (path.length > 1 ? " sub" : "")});
    };
    for (const top of P.modules) if (!ui.isolate || ui.isolate === top.id) rec(top, top.root, []);
    return out;
  }

  // ---------- Cotas ----------
  function selMod() { return sel && modOf(sel.mod); }
  const hasDoors = m => m.estrutura.some(i => i.tipo === "portas" || i.tipo === "portas_correr");
  function cotas() {
    const out = [], sm = selMod();
    const floor = P.modules.filter(Model.inRow);
    const fr = ui.view === "front", yW = fr ? -110 : 0;
    for (const m of P.modules) out.push({mod: m.id, p: [m.x + m.w / 2, m.elev < 1 ? yW : m.elev - 60, m.d + 170], text: mm(m.w), value: m.w, cls: "w", edit: v => change(() => setWidth(m, v))});
    if(ui.view==="plan") for(const m of P.modules) {
      const frente=["↓","→","↑","←"][((m.rot||0)/90%4+4)%4]||"";
      out.push({mod:m.id,p:[m.x+m.w/2,m.elev+m.h,m.d/2],text:m.name+" · "+mm(m.w)+" × "+mm(m.d)+" "+frente,cls:"dep"});
    }
    if (floor.length) {
      const x0 = Math.min(...floor.map(m => m.x)), x1 = Math.max(...floor.map(m => m.x + m.w)), d = Math.max(...floor.map(m => m.d));
      let resumo="Total "+mm(x1-x0);
      if(ui.view==="plan" && !ui.isolate){
        let fim=x0, livre=0;
        for(const m of floor.slice().sort((a,b)=>a.x-b.x)){
          if(m.x>fim){
            livre+=m.x-fim;
            out.push({p:[(fim+m.x)/2,0,d+80],text:"Livre "+mm(m.x-fim),cls:"dep"});
          }
          fim=Math.max(fim,m.x+m.w);
        }
        resumo="Fila "+mm(x1-x0)+" · ocupado "+mm(x1-x0-livre)+" · livre "+mm(livre);
      }
      out.push({p: [(x0 + x1) / 2, fr ? -280 : 0, d + 420], text: resumo + (P.wall.show ? ` · parede ${mm(P.wall.len)}` : ""), cls: "total" + (P.wall.show && Math.abs(x1 - x0 - P.wall.len) > 1 ? " bad" : "")});
    }
    const m = (sm && modOf(topId(sm.id))) || P.modules[0];
    if (m) {
      out.push({mod: m.id, p: [m.x - 140, m.elev + m.h / 2, m.d], text: mm(m.h), value: m.h, cls: "hgt", edit: v => change(() => { m.h = clamp(Math.round(v), 300, 3400); })});
      if (!fr) out.push({mod: m.id, p: [m.x + m.w + 120, m.elev, m.d / 2], text: "P " + mm(m.d), value: m.d, cls: "dep", edit: v => change(() => { m.d = clamp(Math.round(v), 250, 1200); })});
    }
    // recorte escolhido: medidas do pilar / da viga, editáveis com duplo clique
    const tr = target(sel);
    if (tr && /^recorte/.test(tr.tipo)) {
      const v = partsOf(sel).find(p => p.role === "void"), o = tr.o, pil = tr.tipo === "recorte_pilar";
      if (v) {
        const yy = pil ? v.y + Math.min(1300, v.h / 2) : v.y + v.h / 2, set = (k, lo, hi) => val => change(() => { o.p[k] = clamp(Math.round(val), lo, hi); });
        if (pil) out.push({mod: v.mod, p: [v.x + v.w / 2, yy + 90, v.z + v.d + 15], text: "Pilar L " + mm(v.w), value: v.w, cls: "lw", edit: set("lx", 30, 1500)});
        else out.push({mod: v.mod, p: [v.x + v.w / 2, yy, v.z + v.d + 15], text: "Viga A " + mm(v.h), value: v.h, cls: "lw", edit: set("ay", 30, 1500)});
        out.push({mod: v.mod, p: [v.x + v.w / 2, yy - (pil ? 30 : 110), v.z + v.d / 2], text: (pil ? "Pilar" : "Viga") + " P " + mm(v.d), value: v.d, cls: "lw", edit: set("pz", 30, 1000)});
      }
    }
    // medida da peça escolhida (comprimento × largura de corte)
    const ep = edgePart();
    if (ep && ep.cut) out.push({mod: ep.mod, p: [ep.x + ep.w / 2, ep.y + ep.h + 40, ep.z + ep.d], text: `${mm(ep.cut.L)} × ${mm(ep.cut.W)}`, cls: "lw"});
    if (sm && !(ui.doorMode === "closed" && ui.view === "orbit" && hasDoors(sm))) {
      const L = layouts.find(l => l.m === sm).L;
      for (const lf of L.leaves) {
        const its = [...lf.node.items].sort((a, b) => a.y - b.y);
        let prevTop = 0, prev = null;
        const z = lf.z + lf.d, gaps = [];
        its.forEach(it => { gaps.push({a: prevTop, b: it.y, it, prev}); prevTop = it.y + Model.itemH(it); prev = it; });
        gaps.push({a: prevTop, b: lf.h, it: null, prev});
        for (const g of gaps) {
          const gap = g.b - g.a; if (gap < 40) continue;
          out.push({mod: sm.id, p: [lf.x + lf.w - Math.min(70, lf.w / 4), lf.y + (g.a + g.b) / 2, z], text: mm(gap), value: Math.round(gap), cls: "gap",
            edit: v => change(() => {
              if (g.it) g.it.y = Math.max(0, g.a + v);
              else if (g.prev) g.prev.y = Math.max(0, lf.h - v - Model.itemH(g.prev));
            })});
        }
        const f = Model.findNode(sm, lf.id);
        if (f && f.parent && f.parent.dir === "v") out.push({mod: sm.id, p: [lf.x + lf.w / 2, lf.y + 60, z], text: "↔ " + mm(lf.w), value: Math.round(lf.w), cls: "lw", edit: v => change(() => setKidSize(sm, f.parent, f.index, v))});
        if (f && f.parent && f.parent.dir === "h") out.push({mod: sm.id, p: [lf.x + 50, lf.y + lf.h / 2, z], text: "↕ " + mm(lf.h), value: Math.round(lf.h), cls: "lw", edit: v => change(() => setKidSize(sm, f.parent, f.index, v))});
        if (f && f.parent && f.parent.dir === "d") out.push({mod: sm.id, p: [lf.x + lf.w / 2, lf.y + 30, lf.z + lf.d / 2], text: "⤢ " + mm(lf.d), value: Math.round(lf.d), cls: "lw", edit: v => change(() => setKidSize(sm, f.parent, f.index, v))});
      }
    }
    return out;
  }
  function dimLines() {
    const out = [];
    for (const m of P.modules) {
      const y = m.elev < 1 ? (ui.view === "front" ? -110 : 0) : m.elev - 60, z = m.d + 170;
      out.push({mod: m.id, a: [m.x + 4, y, z], b: [m.x + m.w - 4, y, z], ticks: [0, 0, 40]});
    }
    const sm = selMod(), m = (sm && modOf(topId(sm.id))) || P.modules[0];
    if (m) out.push({mod: m.id, a: [m.x - 140, m.elev, m.d], b: [m.x - 140, m.elev + m.h, m.d], ticks: [40, 0, 0]});
    return out;
  }
  function setWidth(m, v) {
    v = clamp(Math.round(v), 150, 6000);
    const d = v - m.w, right = m.x + m.w;
    if (Model.inRow(m)) P.modules.forEach(o => { if (o !== m && Model.inRow(o) && o.x >= right - 1) o.x += d; });
    m.w = v;
  }
  // caminho da raiz até uma zona: [{parent, index}] (os grupos por onde se passa e em que filho)
  function caminhoZona(m, id) {
    let out = null;
    const rec = (node, cam) => { if (node.id === id) { out = cam; return; } (node.kids || []).forEach((k, i) => { if (!out) rec(k, [...cam, {parent: node, index: i}]); }); };
    rec(m.root, []); return out || [];
  }
  function setKidSize(m, parent, index, v) {
    const L = Model.layout(P, m), info = L.nodes[parent.id]; if (!info) return;
    const sizes = info.sizes.slice(), n = sizes.length;
    v = Math.max(40, Math.round(v));
    let j = parent.sizes.findIndex((s, k) => k !== index && !s);
    if (j < 0) j = index < n - 1 ? index + 1 : index - 1;
    const delta = v - sizes[index];
    if (sizes[j] - delta < 60) return toast("Não cabe: o vão vizinho ficaria com menos de 60 mm");
    parent.sizes[index] = v;
    if (parent.sizes[j]) parent.sizes[j] = Math.round(sizes[j] - delta);
  }
  const espBody = m => Model.esp(Model.vsGet(P, m, "corpo"));

  // ---------- Inserir peças ----------
  const probeH = tipo => Model.itemH(Model.item(tipo, 0));
  function fits(tipo, lf) {
    const t = T[tipo];
    if (!t || t.coloc !== "vao") return {ok: true};
    const need = Math.max(t.minVao || 0, probeH(tipo));
    if (lf.h < need) return {ok: false, why: `vão com ${mm(lf.h)} mm de altura (mín. ${need})`};
    if (t.minW && lf.w < t.minW) return {ok: false, why: `vão com ${mm(lf.w)} mm de largura (mín. ${t.minW})`};
    if (t.maxW && lf.w > t.maxW) return {ok: false, why: `vão com ${mm(lf.w)} mm de largura (máx. ${t.maxW})`};
    return {ok: true};
  }
  function bestY(tipo, lf) {
    const H = probeH(tipo), items = [...lf.node.items].sort((a, b) => a.y - b.y);
    if (tipo === "varao_extraivel") return Math.max(0,lf.h-H);
    if (tipo === "led") return Math.max(0, lf.h - H - 2);
    if (tipo === "varao") { const top = items.filter(i => i.tipo === "prateleira").map(i => i.y).filter(y => y > 900).sort((a, b) => a - b)[0]; return (top || lf.h) - 70; }
    if (tipo === "gaveta_int") { let y = 0; for (const it of items) if (it.y < y + H + 4 && it.y + Model.itemH(it) > y) y = it.y + Model.itemH(it) + 4; return y; }
    let best = {a: 0, b: lf.h}, prev = 0, bestLen = -1;
    for (const it of items) { if (it.y - prev > bestLen) { bestLen = it.y - prev; best = {a: prev, b: it.y}; } prev = it.y + Model.itemH(it); }
    if (lf.h - prev > bestLen) best = {a: prev, b: lf.h};
    return snapY((best.a + best.b) / 2 - H / 2);
  }
  function snapY(y) { return ui.snap ? Math.round(y / 32) * 32 : Math.round(y); }
  function leafById(id) { for (const {L} of layouts) { const l = L.leaves.find(x => x.id === id); if (l) return l; } return null; }
  function addItem(tipo, leafId, y, pExtra) {
    const lf = leafById(leafId); if (!lf) return;
    if(tipo==="varao_extraivel" && pExtra?.ref && (!MP[pExtra.ref] || MP[pExtra.ref].fam==="PLACAS"))
      return toast("Escolha uma ferragem para o varão extraível.");
    if(tipo==="varao_extraivel" && !pExtra?.ref)
      return searchMP("",ref=>addItem(tipo,leafId,y,{ref}),true,"varao");
    // divisória, prateleira fixa e painel dividem sempre a zona; a prateleira amovível também (pode desligar-se no painel da zona)
    if (tipo === "divisoria" || tipo === "prateleira_fixa" || tipo === "divisao_p" || (tipo === "prateleira" && ui.shelfSplit)) return splitAt(lf, tipo, y);
    const f = fits(tipo, lf); if (!f.ok) return toast(`${tName(tipo)} não cabe: ${f.why}`);
    change(() => {
      const it = Model.item(tipo, 0);
      if (pExtra) Object.assign(it.p, pExtra);
      it.y = clamp(y == null ? bestY(tipo, lf) : y, 0, Math.max(0, lf.h - Model.itemH(it)));
      lf.node.items.push(it);
      ajustarGrupoInterior(lf.node,it);
      sel = {type: "item", mod: lf.mod, leaf: lf.id, item: it.id};
    });
  }
  function inserirPeca(m,tipo,par){
    const r=Model.addInst(m,tipo,par);
    if(r.inst && ["costas","lateral","fundo","teto"].includes(tipo))
      aplicarOrlasInset(m,tipo==="costas"?null:r.inst);
    return r;
  }
  function addStruct(m, tipo) {
    if (!m) return toast("Escolha primeiro um artigo (clique no móvel) ou arraste a peça para cima dele");
    const t = T[tipo], par = {};
    if (t.unico_por) { // lateral, remate vertical, recorte de pilar: entra no lado que ainda está livre
      const k = t.unico_por, free = Object.keys(t.params[k].op).find(v => !m.estrutura.some(i => i.tipo === tipo && i.p[k] === v));
      if (!free) return toast(`${t.n}: já existe em todas as posições`);
      par[k] = free;
    }
    let r;
    // rodapé num volume cujos módulos já têm pés: entra «à frente dos pés», a tapar todos os módulos
    if (tipo === "rodape" || tipo === "rodape_pvc") { let comPes = false; Model.walk(m.root, x => { if (x.sub && (x.sub.estrutura || []).some(i => i.tipo === "pes")) comPes = true; }); if (comPes) par.frente_pes = "S"; }
    change(() => { r = inserirPeca(m, tipo, par); if (r.inst) sel = {type: "peca", mod: m.id, inst: r.inst.id}; });
    toast(r.erro ? r.erro : `${tName(tipo)} inserido em ${m.name}`);
  }
  function splitAt(lf, tipo, pos) {
    const m = modOf(lf.mod), t = espBody(m);
    change(() => {
      const dir = tipo === "divisoria" ? "v" : tipo === "divisao_p" ? "d" : "h";
      const node = Model.splitLeaf(m, lf.id, dir, 2);
      if (tipo === "prateleira") node.pt = "prateleira"; // amovível: leva suportes em vez de ligadores
      const along = dir === "v" ? lf.w : dir === "h" ? lf.h : lf.d;
      if (dir === "d" && pos != null) pos = along - t - pos; // o sítio vem medido de trás; a divisão conta-se da frente
      const first = pos == null ? null : clamp(Math.round(pos / 10) * 10, 60, along - t - 60);
      if (first) node.sizes[0] = first;
      if (dir === "h") {
        const cut = first || (along - t) / 2;
        const items = node.kids[0].items; node.kids[0].items = []; node.kids[1].items = [];
        items.forEach(it => { if (it.y + Model.itemH(it) <= cut) node.kids[0].items.push(it); else if (it.y >= cut + t) { it.y -= cut + t; node.kids[1].items.push(it); } });
      }
      sel = {type: "sep", mod: m.id, node: node.id, index: 0};
    });
  }
  // divisão linear ao estilo do imos («1:1», «500mm:1», «3{1}»): vertical, horizontal ou em profundidade
  function divideLeaf(lf, dir, expr, tipo, ang) { // tipo: «fixa», «virt», «prateleira», «teto», «fundo» (true = virtual)
    const virt = tipo === true || tipo === "virt";
    const m = modOf(lf.mod);
    if (single(expr)) { const f = Model.findNode(m, lf.id); return f && f.parent ? joinZones(m, f.parent) : toast("Esta zona já é uma só"); }
    if (!Model.parseDiv(expr)) return toast("Divisão inválida. Exemplos: 1:1 · 500mm:1 · 1:2:1 · 3{1}");
    change(() => {
      const node = Model.divide(m, lf.id, dir, expr, virt);
      if (node && dir === "h" && PT_H.includes(tipo)) node.pt = tipo;
      if (node && dir === "h" && +ang) { node.ang = clamp(Math.round(ang * 10) / 10, -60, 60); ui.div.ang = 0; }
      if (dir === "h" && node) { // as peças que já lá estavam ficam na zona de baixo se couberem
        const en = Model.flat(P).find(x => x.m === m), info = en && en.L.nodes[node.id];
        if (info) node.kids[0].items = node.kids[0].items.filter(it => it.y + Model.itemH(it) <= info.sizes[0]);
      }
      sel = {type: "leaf", mod: m.id, leaf: node.kids[0].id};
    });
  }
  // ---------- Zonas: juntar, copiar e colar ----------
  const single = v => /^\s*\d+([.,]\d+)?\s*(mm)?\s*$/i.test(String(v || ""));
  const zoneInfo = (m, nodeId) => { const e = layouts.find(l => l.m === m); return e && e.L.nodes[nodeId]; };
  const firstLeaf = n => { while (n.kids) n = n.kids[0]; return n; };
  const selOfNode = (m, n) => { n = firstLeaf(n); return n.sub ? {type: "module", mod: n.sub.id} : {type: "leaf", mod: m.id, leaf: n.id}; };
  function joinNow(m, par) { // sem «change»: para usar dentro de outra alteração
    const info = zoneInfo(m, par.id); let offs = null;
    if (info && par.dir === "h") { offs = []; let a = 0; info.sizes.forEach(z => { offs.push(a); a += z + info.sepT; }); }
    const lf = Model.joinGroup(m, par.id, offs); if (lf) sel = selOfNode(m, lf);
  }
  function joinZones(m, par) { change(() => joinNow(m, par)); toast("As zonas deste grupo voltaram a ser uma só (Ctrl+Z desfaz)"); }
  // a zona raiz de um bloco que está dentro de uma zona conta como a zona de fora (leva a estrutura do bloco atrás)
  function outer(m, nodeId) {
    const f = Model.findNode(m, nodeId), fm = Model.findMod(P, m.id);
    return f && !f.parent && fm && fm.host ? {m: fm.host.m, id: fm.host.node.id} : {m, id: nodeId};
  }
  // os módulos (blocos metidos em zonas) à volta de uma zona, de dentro para fora: para copiar o módulo inteiro
  // e não só a zona interior onde se clicou
  function blocosAVolta(modId) {
    const out = []; let fm = Model.findMod(P, modId);
    while (fm && fm.host && out.length < 3) { out.push({sub: fm.m, m: fm.host.m, id: fm.host.node.id}); fm = Model.findMod(P, fm.host.m.id); }
    return out;
  }
  // Preço de um artigo nas listas: dentro do Martelo é o preço de venda do custeio verdadeiro (o da coluna «Preço
  // Unitário» do orçamento), quando já foi calculado; fora do Martelo é a estimativa do simulador.
  const noMartelo = () => !!window.MARTELO_CFG;
  function precoArtigo(m) {
    if (!noMartelo()) return eur((costNow.perMod[m.id] || 0) * (1 + P.margin / 100));
    const gravado=m.martelo?.preco, sim=m.martelo_preco;
    if (gravado != null && sim != null && Math.abs(gravado-sim)>=0.005) return "Grav. "+eur(gravado);
    if (sim != null && gravado == null) return "Sim. " + eur(sim);
    return gravado != null ? eur(gravado) : "por calcular";
  }
  function copyZone(m0, nodeId0) {
    const {m, id} = outer(m0, nodeId0), f = Model.findNode(m, id), info = zoneInfo(m, id); if (!f || !info) return;
    let n = 0; Model.walk(f.node, x => { if (!x.kids) n++; });
    ui.clip = {node: clone(f.node), w: info.r.w, h: info.r.h, d: info.r.d, n};
    renderInspector(); toast(`Copiado: ${n > 1 ? n + " zonas" : "1 zona"} (${dims3(info.r)}). Escolha a zona de destino e «Colar» (Ctrl+V)`);
  }
  function pasteZone(m0, leafId0) {
    const c = ui.clip; if (!c) return toast("Copie primeiro uma zona (Ctrl+C)");
    const {m, id} = outer(m0, leafId0), f = Model.findNode(m, id), info = zoneInfo(m, id); if (!f || !info) return;
    change(() => {
      const node = clone(c.node), r = info.r, k = {v: r.w / c.w, h: r.h / c.h, d: r.d / c.d};
      Model.walk(node, n => {
        n.id = Model.uid("v");
        if (n.kids) n.sizes = n.sizes.map(z => z >= 1 ? Math.max(40, Math.round(z * k[n.dir])) : z);
        if (n.items) n.items.forEach(it => { it.id = Model.uid("p"); it.y = Math.max(0, Math.round(it.y * k.h)); });
        if (n.sub) Model.reid(n.sub);
      });
      if (f.parent) f.parent.kids[f.index] = node; else m.root = node;
      sel = selOfNode(m, node);
    });
    toast("Colado: a zona ficou igual à copiada, ajustada a estas medidas (Ctrl+Z desfaz)");
  }
  // peças de estrutura dentro de uma zona: a zona passa a ser um bloco com as suas próprias peças
  const ZSLOTS = new Set(["lateral", "teto", "fundo", "costas", "rodape", "guarnicao", "portas", "portas_correr", "gavetas_ext"]);
  const remates=["rodape","rodape_pvc","rodateto"];
  const faces={C:["teto","Topo"],B:["fundo","Fundo"],E:["lateral","Esq."],D:["lateral","Dir."],F:["portas","Frente"],T:["costas","Trás"]};
  function blocoZona(host,f) {
    if(host) return host;
    const b=Model.artigo({name:"Zona com peças"});
    Model.putSub(f.node,b);
    return b;
  }
  function cuboPecas(host,f) {
    const wrap=h("div",{}), escolha=h("div",{class:"row wrap"});
    const existente=k=>host?.estrutura.find(o=>o.tipo===faces[k][0] && (o.tipo!=="lateral" || o.p.lado===k) && !o.cego);
    const selecionar=k=>{
      const [tipo,nome]=faces[k], atual=existente(k);
      const abrir=(m,o)=>{sel={type:"peca",mod:m.id,inst:o.id};};
      if(tipo==="portas" && host?.estrutura.some(o=>o.tipo==="portas_correr"))
        return toast("A frente já está ocupada.");
      if(atual) { abrir(host,atual); render(); return; }
      if(tipo==="portas" && reporFrente(host,tipo)) return;
      const botoes=[tipo,...(COMO[tipo]||[])].map(t=>[COMO_N[t]||T[t].n,()=>{
        change(()=>{
          const m=blocoZona(host,f);
          const op=tipo==="lateral"?{lado:k}:tipo==="portas"?{n:1}:{};
          const r=inserirPeca(m,tipo,op);
          if(!r.inst) return toast(r.erro);
          if(t!==tipo) {r.inst.como=t; delete r.inst.vm; delete r.inst.orla;}
          abrir(m,r.inst);
        });
      },tipo===t?"primary":""]);
      escolher(nome+" · escolher tipo de peça",botoes);
    };
    const cubo=(topo,esq,dir,invertido)=>{
      const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");
      svg.setAttribute("viewBox","0 0 124 116");
      svg.style.cssText="width:48%;max-width:160px";
      for(const [k,pontos,x,y] of [[topo,"62,3 120,24 62,45 4,24",62,28],[esq,"4,24 62,45 62,112 4,91",33,72],[dir,"62,45 120,24 120,91 62,112",91,72]]) {
        const g=document.createElementNS(svg.namespaceURI,"g"), pol=document.createElementNS(svg.namespaceURI,"polygon"), texto=document.createElementNS(svg.namespaceURI,"text");
        const ativo=existente(k);
        g.setAttribute("role","button");g.setAttribute("tabindex","0");g.style.cursor="pointer";
        g.setAttribute("aria-label","Face "+faces[k][1]+(ativo?" · "+T[ativo.como||ativo.tipo].n:" · vazia"));
        pol.setAttribute("points",pontos);pol.setAttribute("fill",ativo?"#eac2aa":"#f8f2eb");pol.setAttribute("stroke","#986949");
        texto.setAttribute("x",x);texto.setAttribute("y",invertido?122-y:y);
        texto.setAttribute("text-anchor","middle");texto.setAttribute("font-size","12");texto.setAttribute("fill","#522d20");
        if(invertido) pol.setAttribute("transform","translate(0 116) scale(1 -1)");
        texto.textContent=faces[k][1];
        g.append(pol,texto);svg.append(g);
        g.onclick=()=>selecionar(k);
        g.onkeydown=e=>{if(["Enter"," "].includes(e.key)){e.preventDefault();selecionar(k);}};
      }
      return svg;
    };
    escolha.append(cubo("C","F","D",false),cubo("B","E","T",true));
    wrap.append(escolha,h("small",{class:"muted"},"Escolha uma face. As faces preenchidas abrem a peça existente."));
    return wrap;
  }
  function linhaRemate(host,f,tipo) {
    const linha=h("div",{style:"padding:6px 0"},h("b",{},T[tipo].n));
    const grid=h("div",{style:"display:grid;grid-template-columns:1fr 1fr;gap:4px"});
    for(const [pos,nome] of Object.entries(T.rodape.params.pos.op)) {
      const o=host?.estrutura.find(i=>i.tipo===tipo && (i.p.pos||"F")===pos);
      const cb=h("input",{type:"checkbox",checked:!!o,"aria-label":T[tipo].n+" · "+nome,onchange:()=>change(()=>{
        const m=blocoZona(host,f);
        if(o) {
          m.estrutura=m.estrutura.filter(i=>i!==o);
          if(sel?.inst===o.id) sel={type:"module",mod:m.id};
        } else {
          const r=inserirPeca(m,tipo,{pos});
          if(r.erro) return toast(r.erro);
          if(!host) sel={type:"module",mod:m.id};
        }
      })});
      grid.append(h("div",{class:"row"},cb,btn(nome,()=>{
        if(!o) return cb.click();
        sel={type:"peca",mod:host.id,inst:o.id};render();
      },o?"":"ghost")));
    }
    linha.append(grid);
    return linha;
  }

  function zoneSlots(m, f) {
    const host = isSub(m) && !f.parent ? m : null, wrap = h("div", {class: "slots"});
    wrap.append(cuboPecas(host,f));
    for(const tipo of remates) wrap.append(linhaRemate(host,f,tipo));
    for (const [tipo, par, nome] of SLOTS.filter(x => ZSLOTS.has(x[0]) && !remates.includes(x[0]))) {
      const t = T[tipo], o = host && host.estrutura.find(i => i.tipo === tipo && (!par || Object.entries(par).every(([k, v]) => i.p[k] === v)));
      const open = () => { sel = {type: "peca", mod: host.id, inst: o.id}; render(); };
      const cb = h("input", {type: "checkbox", checked: o ? true : null, "aria-label": nome, onchange: () => {
        if (o) return change(()=>retirarPeca(host,o));
        if(reporFrente(host,tipo)) return;
        let r; change(() => {
          let b = host;
          if (!b) { b = Model.artigo({name: "Zona com peças", w: 600, h: 600, d: 500}); Model.putSub(f.node, b); sel = {type: "leaf", mod: b.id, leaf: b.root.id}; }
          // numa zona, a guarnição nasce com a largura da zona (0 = a do artigo); pode mudar-se no painel ou nas arestas
          r = inserirPeca(b, tipo, tipo === "guarnicao" ? {...par, lg: 0} : par || {});
        });
        if (r && r.erro) toast(r.erro);
      }});
      wrap.append(h("div", {class: "slot" + (o ? "" : " off"), title: t.ajuda || ""}, cb, h("b", {onclick: () => { if (o) open(); else cb.click(); }}, nome, o && o.como ? h("small", {class: "muted"}, " → " + COMO_N[o.como].toLowerCase()) : null),
        o && ((T[o.como] || t).vm || t.variantes) ? orlaSelect(o, T[o.como] || t) : h("span", {}), o ? h("button", {class: "x", title: "Abrir esta peça (para mudar o tipo de peça, o material ou as arestas)", onclick: open}, "›") : h("span", {})));
    }
    return wrap;
  }

  // «bloco»: em baixo entra o módulo gaveteiro da biblioteca, numa zona só dele; «make» dá o que fica por cima.
  // «soVao»: só nos botões «Encher o vão» (peças soltas na zona escolhida); não tem cartão nos «Interiores prontos».
  const PRESETS = {
    prat: {n: "Só prateleiras", make: H => { const n = Math.max(1, Math.round(H / 360) - 1); return Array.from({length: n}, (_, i) => ["prateleira", Math.round(H * (i + 1) / (n + 1)) - 9]); }},
    longa: {n: "Maleiro + varão + 2 prateleiras", make: H => [["prateleira", H - 380], ["varao", H - 450], ["prateleira", 600], ["prateleira", 300]]},
    dupla: {n: "2 varões + 2 prateleiras", make: H => [["prateleira", H - 380], ["varao", H - 450], ["prateleira", Math.round(H / 2) - 50], ["varao", Math.round(H / 2) - 120]]},
    mgav: {n: "Maleiro + varão + bloco 3 gavetas", bloco: true, make: H => [["prateleira", H - 380], ["varao", H - 450]]},
    pgav: {n: "Prateleiras + bloco 3 gavetas", bloco: true, make: H => PRESETS.prat.make(H)},
    gav: {n: "Gavetas soltas + prateleiras", soVao: true, make: H => [["gaveta_int", 0], ["gaveta_int", 190], ["gaveta_int", 380], ...(n => Array.from({length: n}, (_, i) => ["prateleira", 600 + Math.round((H - 600) * (i + 1) / (n + 1))]))(Math.max(0, Math.round((H - 600) / 360)))]},
    sapatos: {n: "Sapatos", soVao: true, make: H => Array.from({length: Math.max(1, Math.floor((H - 100) / 220))}, (_, i) => ["sapateira", 60 + i * 220])},
  };
  function fillLeaf(lf, key) {
    const list = PRESETS[key].make(lf.h).filter(([t, y]) => y >= 0 && y + probeH(t) <= lf.h);
    lf.node.items = list.map(([t, y]) => Model.item(t, Math.round(y)));
  }
  // ---------- Interiores prontos por coluna ----------
  // O gaveteiro (laterais, teto, fundo e 3 gavetas, recuado da frente) é um modelo da biblioteca do utilizador: não há
  // modelo de fábrica. Procura-se pelo nome, porque o id muda de biblioteca para biblioteca.
  const BLOCO_GAVETAS = "BLOCO_3_GVT_INT";
  const blocoGavetas = () => lib.find(L => !L.oculto && L.m && semAcento(L.n).trim().replace(/\s+/g, "_") === BLOCO_GAVETAS);
  // Coluna = zona onde cabe um interior: uma zona simples, uma zona já dividida só por prateleiras (conta inteira), ou
  // uma coluna que já levou um interior pronto com bloco de gavetas (marca «pronto»: conta inteira, com o bloco).
  // Divisões verticais, em profundidade e virtuais percorrem-se por dentro, tal como os módulos metidos em zonas.
  // Ficam de fora o que não é caixote normal (módulo do Martelo, objeto, canto cego) e as zonas tapadas por gavetas exteriores.
  function colunasDe(m, node = m.root, out = []) {
    if (m.mmod || m.objeto || m.maquina || m.canto) return out;
    if (node.kids && node.pronto) { out.push({m, node}); return out; }
    if (!node.kids) { if (node.sub) colunasDe(node.sub, node.sub.root, out); else if (leafById(node.id)) out.push({m, node}); return out; }
    let simples = true; Model.walk(node, n => { if (n.sub || n.virt || (n.kids && n.dir !== "h") || ["teto", "fundo"].includes(n.pt)) simples = false; });
    if (simples) out.push({m, node}); else node.kids.forEach(k => colunasDe(m, k, out));
    return out;
  }
  // a coluna onde está a seleção (mesmo dentro do bloco de gavetas dela); com um artigo ou um grupo escolhido, as colunas que ele tem
  function colunasSel() {
    const m = selMod(); if (!m) return [];
    const id = sel.leaf || sel.node, f = id && Model.findNode(m, id), no = f ? f.node : m.root;
    const temDentro = node => { let r = false; Model.walk(node, n => { if (n.sub && (n.sub === m || temDentro(n.sub.root))) r = true; }); return r; };
    const dentro = colunasDe(modOf(topId(m.id))).find(c => (c.m === m && Model.findNode({root: c.node}, no.id)) || temDentro(c.node));
    return dentro ? [dentro] : colunasDe(m, no);
  }
  function aplicarInterior(key) {
    const m = selMod(); if (!m) return toast("Escolha primeiro um artigo");
    const pr = PRESETS[key], B = pr.bloco && blocoGavetas(), hb = B ? B.m.h : 0;
    if (pr.bloco && !B) return toast(`Falta na sua Biblioteca o modelo «${BLOCO_GAVETAS}» (bloco de 3 gavetas interiores): grave-o ou importe-o com esse nome`);
    const top = modOf(topId(m.id));
    const cols = (ui.intTodas ? colunasDe(top) : colunasSel()).map(c => ({...c, r: (zoneInfo(c.m, c.node.id) || {}).r})).filter(c => c.r); // medidas do desenho, antes de mexer
    if (!cols.length) return toast("Aqui não há nenhuma coluna onde caiba um interior pronto");
    if (cols.length > 1 && !ui.intTodas) return toast(`Há ${cols.length} colunas: clique dentro de uma no desenho, ou marque «Aplicar a todas as colunas»`);
    let fora = 0;
    change(() => {
      for (const {node, r} of cols) {
        const alto = r.h - hb; // o que sobra por cima do bloco de gavetas
        if (B && alto < 300) { fora++; continue; } // coluna baixa de mais para o bloco: fica como estava
        const lista = pr.make(alto).filter(([t, y]) => y >= 0 && y + probeH(t) <= alto), cabe = lista.filter(([t]) => fits(t, {...r, h: alto}).ok);
        if (cabe.length < lista.length) fora++;
        // só o interior: a zona fica (com os ajustes dela); sai o que a dividia e o que tinha dentro
        for (const k of ["kids", "items", "dir", "sizes", "ratio", "pt", "sx", "virt", "pronto", "distribGav", "passoPrat", "folgaGavetas"]) delete node[k];
        const itens = cabe.map(([t, y]) => Model.item(t, Math.round(y)));
        if (!B) { node.items = itens; continue; }
        // bloco da biblioteca metido numa zona, como em «Módulo nesta zona»: divisão virtual «<altura do bloco>mm:1»
        const sub = Object.assign(clone(B.m), {libId: B.id}), baixo = Model.leaf([]);
        Model.reid(sub); Model.migrate({modules: [sub]});
        if (sub.adaptarVao == null) Model.adaptarModelo(P, sub, true);
        Model.putSub(baixo, sub);
        Object.assign(node, {dir: "h", virt: true, pronto: true, sizes: [hb, null], ratio: [1, 1], adj: node.adj || {}, kids: [baixo, Model.leaf(itens)]});
      }
      const c = cols[0];
      sel = cols.length > 1 ? {type: "module", mod: top.id} : {type: "leaf", mod: c.m.id, leaf: (c.node.kids ? c.node.kids[1] : c.node).id};
    });
    toast(`«${pr.n}» ${cols.length === 1 ? "nesta coluna" : "em " + cols.length + " colunas"}` + (fora ? ` · em ${fora} não coube tudo` : "") + " (Ctrl+Z desfaz)");
  }
  function svgInterior(key) {
    const pr = PRESETS[key], hb = pr.bloco ? 610 : 0, H = 2200, W = 34, A = 46, y = v => (A - 1 - v / H * (A - 2)).toFixed(1);
    let s = `<svg viewBox="0 0 ${W} ${A}" width="${W}" height="${A}"><rect x=".5" y=".5" width="${W - 1}" height="${A - 1}" fill="#fff" stroke="#6b5847"/>`;
    if (hb) for (let i = 0; i < 3; i++) s += `<rect x="3" y="${y((i + 1) * hb / 3)}" width="${W - 6}" height="${(hb / 3 / H * (A - 2)).toFixed(1)}" fill="#e9dfd2" stroke="#6b5847" stroke-width=".6"/>`;
    for (const [t, v] of pr.make(H - hb))
      s += `<line x1="${t === "varao" ? 3 : 1}" x2="${W - (t === "varao" ? 3 : 1)}" y1="${y(v + hb)}" y2="${y(v + hb)}" stroke="${t === "varao" ? "#b3382c" : "#6b5847"}" stroke-width="${t === "varao" ? 1.6 : 1.1}"/>`;
    return s + "</svg>";
  }
  function painelInteriores() {
    const cols = colunasSel(), todas = colunasDe(modOf(topId(selMod().id))).length, B = blocoGavetas();
    const cb = h("input", {type: "checkbox", checked: ui.intTodas ? true : null, onchange: () => { ui.intTodas = cb.checked; renderInspector(); }});
    const onde = ui.intTodas ? `Um clique põe o interior nas ${todas} colunas deste artigo.`
      : cols.length === 1 ? "Um clique põe o interior na coluna escolhida."
      : cols.length ? `Este artigo tem ${cols.length} colunas: clique dentro de uma no desenho para a escolher, ou marque a opção de baixo.` : "Aqui não há colunas onde caiba um interior pronto.";
    const dicaDe = pr => !pr.bloco ? `Põe «${pr.n}» na coluna escolhida e tira o interior que lá estava (Ctrl+Z desfaz)`
      : B ? `Divide a coluna em duas zonas: em baixo entra o módulo «${B.n}» da sua biblioteca (${mm(B.m.h)} mm de altura), por cima o resto. Tira o interior que lá estava (Ctrl+Z desfaz)`
      : `Precisa do modelo «${BLOCO_GAVETAS}» (bloco de 3 gavetas interiores) na sua Biblioteca`;
    return [h("h4", {}, "Interiores prontos"),
      h("p", {class: "muted"}, onde + " Se a coluna já tiver interior, é substituído; portas, frentes e ajustes ficam."),
      h("div", {class: "intgrid"}, ...Object.entries(PRESETS).filter(([, pr]) => !pr.soVao).map(([k, pr]) => h("button", {class: "intcard" + (pr.bloco && !B ? " off" : ""), "aria-label": pr.n, title: dicaDe(pr), html: svgInterior(k), onclick: () => aplicarInterior(k)}, pr.n))),
      h("label", {class: "inc", title: "Com isto ligado, o interior entra em todas as colunas do artigo de uma vez (as tapadas por gavetas exteriores ficam como estão)"}, cb, " Aplicar a todas as colunas")];
  }
  // ---------- «Falta alguma coisa?»: lembretes do desenho, nunca bloqueiam ----------
  function faltas(mods) {
    const out = [], portaAbrir = o => o.tipo === "portas" && !o.como && !o.cego;
    for (const top of mods || P.modules) {
      if (top.objeto || top.mmod) continue;
      const fl = layouts.filter(l => l.top === top); if (!fl.length) continue;
      const pecas = fl.flatMap(l => l.m.estrutura), tem = t => pecas.some(o => o.tipo === t), sm = {type: "module", mod: top.id};
      // porta de abrir sem puxador: tic-tac e «J» fresado são puxadores; portas de aro (perfil) e de correr não entram
      for (const {m, L} of fl) for (const o of m.estrutura.filter(o => portaAbrir(o) && !o.aro)) {
        const sem = L.parts.filter(p => p.inst === o.id && p.role === "door" && p.w > 0 && !(p.hw || []).some(x => x.grupo === "puxador" || x.uniao === "puxador")).length;
        if (sem) out.push({text: `${top.name}: ${sem === 1 ? "1 porta" : sem + " portas"} sem puxador`, sel: {type: "peca", mod: m.id, inst: o.id}});
      }
      // roupeiro de abrir (alto e pousado no chão) sem rodapé; com pés à vista é só um lembrete
      if (pecas.some(portaAbrir) && top.h >= 1500 && !(top.elev > 0) && !tem("rodape") && !tem("rodape_pvc") && !pecas.some(o => o.tipo === "guarnicao" && o.p.pos === "B")) {
        const pes = tem("pes") || fl.some(l => l.L.parts.some(p => p.kind === "pe" || (p.hw || []).some(x => x.grupo === "pe" || x.uniao === "pes")));
        out.push({text: pes ? `${top.name}: sem rodapé (tem pés à vista) — só para lembrar` : `${top.name}: roupeiro de abrir sem rodapé`, sel: sm});
      }
      // coluna vazia atrás de portas de abrir (nichos abertos e zonas pequenas não contam)
      for (const c of colunasDe(top)) {
        const r = (zoneInfo(c.m, c.node.id) || {}).r;
        if (c.m.lavandaria || c.node.kids || (c.node.items || []).length || !r || r.w < 150 || r.h < 300 || !(c.m.estrutura.some(portaAbrir) || top.estrutura.some(portaAbrir))) continue;
        out.push({text: `${top.name}: coluna vazia (${mm(r.h)} × ${mm(r.w)} mm) — falta o interior?`, sel: {type: "leaf", mod: c.m.id, leaf: c.node.id}});
      }
      // caixote (2 laterais) sem frentes nem nada lá dentro
      let interior = false; fl.forEach(l => Model.walk(l.m.root, n => { if ((n.items || []).length || (n.kids && !n.virt)) interior = true; }));
      if (!interior && !pecas.some(o => Model.FRONT.has(o.tipo)) && fl.some(l => l.m.estrutura.filter(o => o.tipo === "lateral").length >= 2))
        out.push({text: `${top.name}: caixote sem frentes nem interior`, sel: sm});
    }
    return out;
  }

  // ---------- Rato no 3D ----------
  const vp = $("#viewport");
  vp.addEventListener("contextmenu", e => e.preventDefault());
  addEventListener("contextmenu", e => { if (e.target.closest && e.target.closest("#ctx, #viewport")) e.preventDefault(); }, true);
  vp.addEventListener("wheel", e => { if (porCima(e)) return; e.preventDefault(); view.zoom(e.deltaY > 0 ? 1.1 : 0.9); }, {passive: false});
  // botões que vivem por cima do 3D (avisos, zoom): o clique é deles, não do desenho
  const porCima = e => !!(e.target && e.target.closest && e.target.closest("#warn, .zoom, #hint, #inicio"));
  vp.addEventListener("pointerdown", e => {
    if (porCima(e)) return;
    try { vp.setPointerCapture(e.pointerId); } catch (err) {}
    const pk = e.button === 0 && !e.shiftKey ? view.pick(e.clientX, e.clientY) : null;
    ui.drag = {x: e.clientX, y: e.clientY, lx: e.clientX, ly: e.clientY, btn: e.button, shift: e.shiftKey, pk, moved: false, mode: null};
    const d = ui.drag;
    if (pk && pk.handle) d.mode = "handle";
    else if (pk && pk.part) {
      const q = pk.part.sel || {};
      if (q.type === "item" && sel && sel.type === "item" && sel.item === q.item) d.mode = "item";
      else if (q.type === "item") d.mode = "item-maybe";
      else if (q.type === "sep") d.mode = "sep";
      // também quando o que está escolhido é um módulo de dentro (lavandaria, cozinha): arrasta-se o artigo inteiro
      else if (sel && sel.type === "module" && topId(sel.mod) === topId(pk.part.mod)) d.mode = "module";
    }
  });
  vp.addEventListener("pointermove", e => {
    const d = ui.drag;
    if (!d) { hoverAt(e); return; }
    const dx = e.clientX - d.lx, dy = e.clientY - d.ly; d.lx = e.clientX; d.ly = e.clientY;
    if (!d.moved && Math.hypot(e.clientX - d.x, e.clientY - d.y) < 4) return;
    if (!d.moved) { d.moved = true; startDrag(d, e); }
    if (d.mode && d.mode !== "orbit") { dragMove(d, e); return; }
    if (d.btn === 2 || d.btn === 1 || d.shift) view.panBy(dx, dy); else view.orbit(dx, dy);
  });
  vp.addEventListener("pointerup", e => {
    const d = ui.drag; ui.drag = null; if (!d) return;
    if (!d.moved) { if (d.btn === 2) openCtx(e); else if (d.btn === 0) clickAt(d.pk, e); return; }
    if (d.mode && d.mode !== "orbit" && d.started) { save(); render(); confirmarLarguras(d.antes); }
  });
  vp.addEventListener("dblclick", e => {
    if (porCima(e)) return;
    const pk = view.pick(e.clientX, e.clientY);
    if (pk && pk.handle && pk.handle.handle === "edge") return editEdge(pk.handle.axis, pk.handle.end);
    if(ui.pick==="auto" && pk?.percurso?.length) return;
    const lf = view.pickLeaf(e.clientX, e.clientY);
    if (lf) { sel = {type: "leaf", mod: lf.leaf.mod, leaf: lf.leaf.id}; render(); }
  });
  function editEdge(axis, end) {
    const t = target(sel); if (!t) return;
    const cur = t.adj[axis + end] || 0;
    ask(`${AXN[axis][end]}: recuar (número negativo) ou aumentar (positivo), em mm`, String(cur), v => {
      if (v.trim() === "") return;
      const n = Math.round(+v.replace(",", ".")); if (!Number.isFinite(n)) return toast("Medida inválida");
      change(() => { const tt = target(sel, true); if (n) tt.adj[axis + end] = n; else delete tt.adj[axis + end]; });
    });
  }
  let hovT = 0;
  function hoverAt(e) {
    const now = performance.now(); if (now - hovT < 40) return; hovT = now;
    const pk = view.pick(e.clientX, e.clientY);
    let nh = null;
    if (pk && pk.part && pk.part.sel && pk.part.sel.type !== "module" && (pk.part.sel.type !== "peca" || (sel && sel.mod === pk.part.mod))) nh = {sel: pk.part.sel};
    else if (pk && pk.leaf) nh = {leaf: pk.leaf.id};
    else if (pk && pk.part && sel && sel.mod === pk.part.mod && pk.leafHit) nh = {leaf: pk.leafHit.id};
    const k = JSON.stringify(nh);
    const hd = pk && pk.handle;
    vp.style.cursor = hd ? (hd.handle === "edge" ? (hd.axis === "y" ? "ns-resize" : "ew-resize") : /^[hy]/.test(hd.handle) ? "ns-resize" : hd.handle === "x" ? "move" : "ew-resize") : nh && nh.sel && (nh.sel.type === "item" || nh.sel.type === "sep") ? "grab" : "";
    if (hd && hd.handle === "edge") { const t = target(sel), st = estadoAresta(edgePart(), hd.axis, hd.end); hint(`${AXN[hd.axis][hd.end]}: ${(t && t.adj[hd.axis + hd.end]) || 0} mm` + (st ? ` · ${txtAresta(st)}` : "") + " · arrastar = recuar/aumentar · duplo clique = escrever"); }
    if (k !== JSON.stringify(hover)) { hover = nh; build3d(); }
  }
  // zonas que ficam umas atrás das outras no sítio do clique (divisão em profundidade)
  function behind(pk) {
    const f = pk.leaf || pk.leafHit || (pk.leaves || [])[0]; if (!f) return [];
    const ov = (a0, a1, b0, b1) => Math.min(a1, b1) - Math.max(a0, b0);
    return (pk.leaves || []).filter(l => l === f || (topId(l.mod) === topId(f.mod) && Math.abs(l.z - f.z) > 1 && ov(l.x, l.x + l.w, f.x, f.x + f.w) > 0.5 * Math.min(l.w, f.w) && ov(l.y, l.y + l.h, f.y, f.y + f.h) > 0.5 * Math.min(l.h, f.h)));
  }
  // Percorre uma vez cada zona e peça intersectada, só no artigo sob o cursor.
  function avancarSelecao(pk){
    const mid=pk.part?.mod || pk.leaf?.mod;
    if(!mid || !sel || topId(sel.mod)!==topId(mid) || !pk.percurso?.length) return false;
    const top=topId(mid), opcoes=[{type:"module",mod:top}], vistos=new Set([top]);
    const incluir=(k,x)=>{if(!vistos.has(k)){vistos.add(k);opcoes.push(x);}};
    for(const {part:p,leaf:l} of pk.percurso){
      const mod=p?.mod||l?.mod;
      if(!mod || topId(mod)!==top) continue;
      incluir(mod,{type:"module",mod});
      if(l) incluir("z"+l.id,{type:"leaf",mod,leaf:l.id});
      if(p?.sel && ["peca","item","sep"].includes(p.sel.type))
        incluir("p"+p.key,{...p.sel,key:p.key});
    }
    const i=opcoes.findIndex(x=>x.type===sel.type && x.mod===sel.mod &&
      (x.type==="module" || (x.type==="leaf"?x.leaf===sel.leaf:x.key===sel.key)));
    if(i<0 || opcoes.length<2) return false;
    sel=opcoes[(i+1)%opcoes.length];render();return true;
  }
  function clickAt(pk, e) {
    if (ui.pickZone) { // a escolher a zona de destino de um artigo que já está no ambiente
      const mv = modOf(ui.pickZone), hit = e && view.pickLeaf(e.clientX, e.clientY); ui.pickZone = null;
      if (mv && hit) return moveIntoZone(mv, hit.leaf);
      toast("Cancelado: era preciso clicar dentro de uma zona de outro artigo"); render(); return;
    }
    if (!pk) { sel = null; render(); return; }
    if (pk.handle) return;
    if(ui.pick==="auto" && avancarSelecao(pk)) return;
    // «Escolher»: ir direto ao artigo, à zona ou à peça, sem ter de clicar várias vezes
    if (ui.pick === "zona") {
      const ring = pk.leaves && pk.leaves.length ? pk.leaves : pk.leaf ? [pk.leaf] : [];
      if (ring.length) { const i = sel && sel.type === "leaf" ? ring.findIndex(l => l.id === sel.leaf) : -1, lf = ring[(i + 1) % ring.length]; sel = {type: "leaf", mod: lf.mod, leaf: lf.id}; render(); return; }
    } else if (ui.pick === "peca" && pk.part) {
      const q0 = pk.part.sel || {};
      if (["peca", "item", "sep"].includes(q0.type)) { sel = {...q0, key: pk.part.key}; render(); return; }
    } else if (ui.pick === "artigo") {
      const mid = pk.part ? pk.part.mod : pk.leaf ? pk.leaf.mod : null;
      if (mid) { const top = topId(mid); sel = {type: "module", mod: sel && sel.type === "module" && sel.mod === top && mid !== top ? mid : top}; render(); return; }
    }
    if (pk.leaf) {
      let lf = pk.leaf;
      // clicar outra vez na zona já escolhida passa para a que está atrás dela
      if (sel && sel.type === "leaf") { const ring = behind(pk), i = ring.findIndex(l => l.id === sel.leaf); if (i >= 0) lf = ring[(i + 1) % ring.length]; }
      sel = {type: "leaf", mod: lf.mod, leaf: lf.id}; render(); return;
    }
    const p = pk.part, q = p.sel || {};
    if (q.type === "item") sel = {type: "item", mod: q.mod, leaf: q.leaf, item: q.item, key: p.key};
    else if (q.type === "sep") sel = {type: "sep", mod: q.mod, node: q.node, index: q.index, key: p.key};
    else if (q.type === "peca") {
      // 1.º clique escolhe o artigo; depois o bloco que está dentro da zona (se for o caso); depois a peça
      const top = topId(q.mod);
      if (!sel || topId(sel.mod) !== top) sel = {type: "module", mod: top};
      else if (q.mod !== top && sel.mod !== q.mod) sel = {type: "module", mod: q.mod};
      else sel = {type: "peca", mod: q.mod, inst: q.inst, key: p.key};
    } else sel = {type: "module", mod: topId(p.mod) || p.mod};
    render();
  }
  function startDrag(d, e) {
    if (d.mode === "item-maybe") { d.mode = "item"; const q = d.pk.part.sel; sel = {type: "item", mod: q.mod, leaf: q.leaf, item: q.item, key: d.pk.part.key}; }
    if (!d.mode) { d.mode = "orbit"; return; }
    snap(); d.started = true; d.antes=portasAntes();
    if (d.mode === "item") {
      const f = Model.findItem(P, sel.item); const lf = leafById(f.leaf.id);
      const pt = view.planeZ(e.clientX, e.clientY, lf.z + lf.d, lf.mod);
      d.grab = pt ? pt.y - (lf.y + f.item.y) : 0;
    }
    const grabFloor = m => { const pt = view.planeY(e.clientX, e.clientY, 0); d.grab = pt ? {x: pt.x - m.x, z: pt.z - (m.z || 0)} : {x: 0, z: 0}; d.m = m; d.elev0 = m.elev; };
    if (d.mode === "module") grabFloor(modOf(topId(sel.mod)));
    if (d.mode === "handle") {
      const hd = d.pk.handle;
      if (hd.handle === "edge") {
        d.mode = "edge"; d.axis = hd.axis; d.end = hd.end; d.part = hd.part;
        const t = target(sel, true); d.adj = t.adj; d.base = d.adj[d.axis + d.end] || 0; d.start = edgeCoord(d, e);
      } else {
        d.m = modOf(hd.mod); d.kind = hd.handle; if (d.kind === "x") grabFloor(d.m);
        if (d.kind === "y") { const pt = view.planeZ(e.clientX, e.clientY, d.m.d / 2, d.m.id); d.grabY = pt ? pt.y - d.m.elev : d.m.h; }
      }
    }
    if (d.mode === "sep") { const q = d.pk.part.sel; sel = {type: "sep", mod: q.mod, node: q.node, index: q.index, key: d.pk.part.key}; }
  }
  function edgeCoord(d, e) {
    const p = d.part;
    const pt = d.axis === "z" ? view.planeY(e.clientX, e.clientY, p.y + p.h, p.mod) : view.planeZ(e.clientX, e.clientY, p.z + p.d, p.mod);
    return pt ? pt[d.axis] : null;
  }
  function dragMove(d, e) {
    if (d.mode === "edge") {
      const c = edgeCoord(d, e); if (c == null || d.start == null) return;
      let v = d.base + (d.end ? 1 : -1) * (c - d.start);
      v = e.altKey ? Math.round(v) : Math.round(v / 5) * 5;
      // íman: perto de outra peça ou do limite da zona, a aresta encosta-se (Alt = livre). Só depois de se mexer de facto.
      const r = poeAresta(d.adj, d.axis, d.end, v, !e.altKey && v !== d.base); v = r.v;
      renderLive(); hint(`${AXN[d.axis][d.end]}: ${v > 0 ? "+" : ""}${v} mm` + (r.st ? ` · ${txtAresta(r.st)}` : "") + (r.st && r.st.estado === "ancorado" ? " (íman)" : "") + " · passo 5 mm, Alt = 1 mm sem íman");
    } else if (d.mode === "item") {
      const f = Model.findItem(P, sel.item); if (!f) return;
      if(f.item.tipo==="gaveta_int" && f.leaf.distribGav) return hint("Para mover a gaveta, volte às medidas manuais.");
      let lf = leafById(f.leaf.id);
      const other = view.pickLeaf(e.clientX, e.clientY);
      if (other && other.leaf.id !== lf.id && fits(f.item.tipo, other.leaf).ok) {
        if(other.leaf.node.distribGav && f.item.tipo!=="led") return hint("A zona está reservada às gavetas.");
        f.leaf.items = f.leaf.items.filter(i => i !== f.item);
        other.leaf.node.items.push(f.item);
        sel = {type: "item", mod: other.leaf.mod, leaf: other.leaf.id, item: f.item.id};
        compute(); lf = leafById(other.leaf.id);
      }
      const pt = view.planeZ(e.clientX, e.clientY, lf.z + lf.d, lf.mod); if (!pt) return;
      let y = pt.y - lf.y - d.grab;
      y = e.altKey ? Math.round(y) : snapY(y);
      f.item.y = clamp(y, 0, Math.max(0, lf.h - Model.itemH(f.item)));
      renderLive(); hint(`${tName(f.item.tipo)}: ${mm(f.item.y)} mm do fundo do vão · Alt = sem grelha`);
    } else if (d.mode === "sep") {
      const m = modOf(sel.mod), L = layouts.find(l => l.m === m).L, info = L.nodes[sel.node], node = Model.findNode(m, sel.node).node, t = info.sepT;
      const dir = info.dir, z0 = isSub(m) ? (m.zin || 0) : 0;
      const pt = dir === "d" ? view.planeY(e.clientX, e.clientY, m.elev + info.r.y + 20, m.id) : view.planeZ(e.clientX, e.clientY, z0 + info.r.z + info.r.d, m.id); if (!pt) return;
      const sizes = info.sizes, i = sel.index, pair = sizes[i] + sizes[i + 1];
      let start = dir === "v" ? info.r.x : dir === "h" ? info.r.y : info.r.z;
      for (let k = 0; k < i; k++) start += sizes[k] + t;
      const local = dir === "d" ? (info.r.z + info.r.d - (pt.z - z0)) - (start - info.r.z) : (dir === "v" ? pt.x - m.x : pt.y - m.elev) - start, step = dir === "h" ? 32 : 10;
      let a = e.altKey ? Math.round(local) : Math.round(local / step) * step;
      a = clamp(a, 60, pair - 60);
      node.sizes[i] = a; node.sizes[i + 1] = pair - a;
      renderLive(); hint(`${dir === "v" ? "Divisória" : dir === "h" ? "Prateleira fixa" : "Divisor em profundidade"}: zonas ${mm(a)} | ${mm(pair - a)} mm`);
    } else if (d.mode === "module" || (d.mode === "handle" && d.kind === "x")) {
      // mover o artigo no chão, com íman nos 6 lados: esquerda/direita, frente/trás e por cima dos outros artigos
      const m = d.m, pt = view.planeY(e.clientX, e.clientY, 0); if (!pt) return;
      let x = Math.round(pt.x - d.grab.x), z = Math.round(pt.z - d.grab.z), elev = d.elev0, em = null;
      const f = Model.foot(m);
      if (!e.altKey) {
        const cx = [0, P.wall.len - f.w], cz = [0];
        P.modules.forEach(o => { if (o === m) return; const g = Model.foot(o); cx.push(g.x + g.w, g.x - f.w, g.x, g.x + g.w - f.w); cz.push(g.z + g.d, g.z, g.z - f.d, g.z + g.d - f.d); });
        const near = (v, list) => { let b = null; for (const c of list) if (Math.abs(c - v) < 60 && (b == null || Math.abs(c - v) < Math.abs(b - v))) b = c; return b == null ? Math.round(v / 10) * 10 : b; };
        x = near(x, cx); z = Math.max(0, near(z, cz));
        // por cima: se ficar em cima da pegada de outro artigo e chocasse com ele, pousa no topo dele
        for (const o of P.modules) {
          if (o === m) continue;
          const g = Model.foot(o), ox = Math.min(x + f.w, g.x + g.w) - Math.max(x, g.x), oz = Math.min(z + f.d, g.z + g.d) - Math.max(z, g.z);
          if (ox > 0 && oz > 0 && ox * oz > 0.5 * Math.min(f.w * f.d, g.w * g.d) && o.elev < elev + m.h && o.elev + o.h > elev) { elev = o.elev + o.h; em = o; }
        }
      }
      m.x = x; m.z = Math.max(0, z); m.elev = elev;
      renderLive(); hint(em ? `${m.name}: pousado em cima de «${em.name}» (a ${mm(elev)} mm do chão) · Alt = livre` : `${m.name}: X = ${mm(m.x)} · afastado da parede ${mm(m.z)} mm · íman ligado (Alt = livre)`);
    } else if (d.mode === "handle") {
      const m = d.m, rot = !!m.rot, r10 = v => Math.round(v / 10) * 10;
      if (d.kind === "y") { // subir / descer, com íman: chão, topo e base dos outros artigos, teto da sala
        const pt = view.planeZ(e.clientX, e.clientY, m.d / 2, m.id); if (!pt) return;
        let v = r10(pt.y - d.grabY);
        if (!e.altKey) {
          const c = [0, P.wall.h - m.h]; P.modules.forEach(o => { if (o !== m) c.push(o.elev + o.h, o.elev - m.h, o.elev, o.elev + o.h - m.h); });
          let b = null; for (const k of c) if (Math.abs(k - v) < 60 && (b == null || Math.abs(k - v) < Math.abs(b - v))) b = k; if (b != null) v = b;
        }
        m.elev = clamp(v, 0, 3400); renderLive(); hint(`${m.name}: base a ${mm(m.elev)} mm do chão · íman em altura (Alt = livre)`); return;
      }
      if (d.kind === "w" || d.kind === "wl" || d.kind === "h" || d.kind === "hb") {
        const pt = view.planeZ(e.clientX, e.clientY, m.d / 2, m.id); if (!pt) return;
        if (d.kind === "w") { setWidth(m, r10(pt.x - m.x)); hint(`Largura ${mm(m.w)} mm (as peças acompanham o volume)`); }
        if (d.kind === "wl") { // lado esquerdo: o direito fica onde está
          const right = m.x + m.w, w = clamp(r10(right - pt.x), 150, 3500);
          if (!rot) m.x = right - w; m.w = w; hint(`Largura ${mm(m.w)} mm (pelo lado esquerdo)`);
        }
        if (d.kind === "h") { m.h = clamp(r10(pt.y - m.elev), 150, 3400); hint(`Altura ${mm(m.h)} mm`); }
        if (d.kind === "hb") { const top = m.elev + m.h, e0 = clamp(r10(pt.y), 0, top - 150); m.elev = e0; m.h = top - e0; hint(`Base a ${mm(m.elev)} mm do chão · altura ${mm(m.h)} mm`); }
      } else {
        const pt = view.planeY(e.clientX, e.clientY, m.elev + m.h / 2, m.id); if (!pt) return;
        if (d.kind === "d") { m.d = clamp(r10(pt.z), 150, 1200); hint(`Profundidade ${mm(m.d)} mm (pela frente)`); }
        if (d.kind === "db") { // lado de trás: a frente fica onde está
          const nd = clamp(r10(m.d - pt.z), 150, 1200), dif = m.d - nd;
          if (!rot) m.z = Math.max(0, (m.z || 0) + dif); m.d = nd; hint(`Profundidade ${mm(m.d)} mm (por trás) · afastado da parede ${mm(m.z || 0)} mm`);
        }
      }
      renderLive();
    }
  }

  // ---------- Arrastar da paleta / biblioteca ----------
  let dragPayload = null;
  function makeDraggable(el, payload) {
    el.draggable = true;
    el.addEventListener("dragstart", e => { dragPayload = payload; e.dataTransfer.setData("text/plain", "x"); e.dataTransfer.effectAllowed = "copy"; if (payload.kind === "item") showFitMap(payload.tipo); });
    el.addEventListener("dragend", () => { dragPayload = null; build3d(); });
  }
  function fitMap(tipo) { const map = new Map(); for (const {L} of layouts) for (const lf of L.leaves) map.set(lf.id, fits(tipo, lf).ok); return map; }
  function showFitMap(tipo) { build3d({highlightLeaves: fitMap(tipo)}); }
  let dragT = 0;
  vp.addEventListener("dragover", e => {
    if (!dragPayload) return; e.preventDefault();
    const now = performance.now(); if (now - dragT < 35) return; dragT = now;
    const g = ghostFor(dragPayload, e);
    build3d({ghost: g && g.box, dropLeaf: g && g.leaf, highlightLeaves: dragPayload.kind === "item" ? fitMap(dragPayload.tipo) : null});
    if (g && g.msg) hint(g.msg);
  });
  vp.addEventListener("drop", e => {
    e.preventDefault(); if (!dragPayload) return;
    const pl = dragPayload; dragPayload = null;
    const g = ghostFor(pl, e);
    if (pl.kind === "item") { if (g && g.leaf && g.ok) addItem(pl.tipo, g.leaf, g.y); else { build3d(); toast(g && g.msg ? g.msg : "Largue dentro de um vão"); } }
    else if (pl.kind === "peca") { if (g && g.mod) addStruct(modOf(g.mod), pl.tipo); else { build3d(); toast("Largue a peça em cima de um artigo"); } }
    else if (pl.kind === "module") { if (g && g.zone) insertInZone(pl.make(), g.zone); else insertModule(pl.make(), g ? g.x : null); }
  });
  function ghostFor(pl, e) {
    if (pl.kind === "peca") {
      const pk = view.pick(e.clientX, e.clientY);
      const mid = pk && (pk.part ? pk.part.mod : pk.leaf ? pk.leaf.mod : null), m = mid && modOf(mid);
      if (!m) return {msg: `Leve «${tName(pl.tipo)}» até cima de um artigo`};
      return {mod: m.id, box: {mod: m.id, x: m.x, y: m.elev, z: isSub(m) ? (m.zin || 0) : 0, w: m.w, h: m.h, d: m.d, ok: true}, msg: `${tName(pl.tipo)} → ${m.name}`};
    }
    if (pl.kind === "item") {
      const hit = view.pickLeaf(e.clientX, e.clientY); if (!hit) return {msg: "Leve a peça até dentro de um vão"};
      const lf = hit.leaf, pt = hit.lp, t = espBody(modOf(lf.mod));
      if (pl.tipo === "divisoria") {
        const x = clamp(Math.round((pt.x - lf.x) / 10) * 10, 80, lf.w - 80 - t);
        return {leaf: lf.id, ok: true, y: x, box: {mod: lf.mod, x: lf.x + x, y: lf.y, z: lf.z, w: t, h: lf.h, d: lf.d, ok: true}, msg: `Divisória: zonas ${mm(x)} | ${mm(lf.w - x - t)} mm`};
      }
      if (pl.tipo === "divisao_p") {
        const z = clamp(Math.round((pt.z - lf.z) / 10) * 10, 60, lf.d - 60 - t);
        return {leaf: lf.id, ok: true, y: z, box: {mod: lf.mod, x: lf.x, y: lf.y, z: lf.z + z, w: lf.w, h: lf.h, d: t, ok: true}, msg: `Divisor em profundidade: atrás ${mm(z)} | à frente ${mm(lf.d - z - t)} mm`};
      }
      if (pl.tipo === "prateleira_fixa") {
        const y = clamp(snapY(pt.y - lf.y), 80, lf.h - 80 - t);
        return {leaf: lf.id, ok: true, y, box: {mod: lf.mod, x: lf.x, y: lf.y + y, z: lf.z, w: lf.w, h: t, d: lf.d, ok: true}, msg: `Prateleira fixa a ${mm(y)} mm: divide a zona em duas`};
      }
      const H = probeH(pl.tipo), f = fits(pl.tipo, lf);
      const y = clamp(snapY(pt.y - lf.y - H / 2), 0, Math.max(0, lf.h - H));
      return {leaf: lf.id, ok: f.ok, y, box: {mod: lf.mod, x: lf.x + 2, y: lf.y + y, z: lf.z + 10, w: lf.w - 4, h: Math.max(H, 12), d: lf.d - 20, ok: f.ok},
        msg: f.ok ? `${tName(pl.tipo)} a ${mm(y)} mm do fundo da zona (${mm(lf.w)} × ${mm(lf.h)})` : `${tName(pl.tipo)} não cabe: ${f.why}`};
    }
    const m = pl.preview || (pl.preview = pl.make());
    // por cima de uma zona do artigo escolhido: o módulo entra na zona e toma as medidas dela
    const zh = !e.shiftKey && sel && view.pickLeaf(e.clientX, e.clientY);
    if (zh && topId(zh.leaf.mod) === topId(sel.mod)) {
      const lf = zh.leaf;
      return {zone: lf, box: {mod: lf.mod, x: lf.x, y: lf.y, z: lf.z, w: lf.w, h: lf.h, d: lf.d, ok: true}, msg: `${m.name} → dentro desta zona (fica com ${dims3(lf)}) · Shift = pôr na fila`};
    }
    const pt = view.planeY(e.clientX, e.clientY, 0); if (!pt) return null;
    const x = Math.round(pt.x - m.w / 2);
    return {x, box: {x, y: m.elev, z: 0, w: m.w, h: m.h, d: m.d, ok: true}, msg: `${m.name} ${dims3(m)} (A × L × P) — largar para inserir na fila`};
  }
  function insertModule(m, x) {
    change(() => {
      if(!m.libId && !m.martelo) aplicarOrlasInset(m);
      Model.reid(m); Model.migrate({modules: [m]}); m.z = 0; m.rot = 0;
      if(m.adaptarVao==null && !m.libId) Model.adaptarModelo(P,m,true);
      if(window.MARTELO_CFG?.proximoNome && !m.objeto && (m.lavandaria || /^(?:LAV[_ ]|LAVANDARIA)/i.test(m.name)))
        m.name=window.MARTELO_CFG.proximoNome("LAV");
      else if(window.MARTELO_CFG?.proximoNome && /^(?:RP[_ ]|ROUPEIRO|CANTO CEGO)/i.test(m.name))
        m.name=window.MARTELO_CFG.proximoNome();
      if (m.elev > 0) { m.x = x != null ? Math.max(0, Math.round(x / 10) * 10) : 0; P.modules.push(m); }
      else {
        const floor = P.modules.filter(Model.inRow).sort((a, b) => a.x - b.x);
        let idx = floor.length;
        if (x != null) { idx = floor.findIndex(o => x + m.w / 2 < o.x + o.w / 2); if (idx < 0) idx = floor.length; }
        floor.splice(idx, 0, m); P.modules.push(m);
        let cx = Math.max(0, floor.length ? Math.min(0, ...floor.map(o => o.x)) : 0);
        floor.forEach(o => { o.x = cx; cx += o.w; });
      }
      sel = {type: "module", mod: m.id};
    });
    toast(`${m.name} inserido`);
  }
  // módulo da biblioteca dentro de uma zona: toma as medidas da zona (e volta a tomá-las quando ela muda)
  function insertInZone(sub, lf, escolha) {
    const porta=sub.estrutura.find(o=>o.tipo==="portas" && !o.como && !o.cego);
    if(!escolha && lf.w<600 && Model.podeAdaptar(sub) && +porta?.p.n===2) {
      return escolher("Esta zona tem "+(+lf.w.toFixed(2))+" mm de largura. Pretende mudar de duas portas para uma? O interior mantém-se.",[
        ["Uma porta",()=>insertInZone(sub,lf,1),"primary"],
        ["Manter duas portas",()=>insertInZone(sub,lf,2),"ghost"]
      ]);
    }
    sub=clone(sub);
    if(escolha===1) {
      const folha=sub.estrutura.find(o=>o.id===porta.id);
      folha.p.n=1; folha.p.dist="iguais";
    }
    const host = modOf(lf.mod), f = host && Model.findNode(host, lf.id); if (!f) return;
    change(() => {
      if(!sub.libId && !sub.martelo) aplicarOrlasInset(sub);
      Model.reid(sub); Model.migrate({modules:[sub]});
      if(sub.adaptarVao==null || (sub.adaptarVao && escolha))
        Model.adaptarModelo(P,sub,true,escolha===2);
      Model.putSub(f.node,sub); sel={type:"module",mod:sub.id};
    });
    toast(`${sub.name} inserido na zona (${mm(lf.h)} × ${mm(lf.w)} mm)`);
  }
  // artigo que já está no ambiente → para dentro de uma zona de outro artigo (fica com as medidas da zona)
  function moveIntoZone(mv, lf) {
    const host = modOf(lf.mod), f = host && Model.findNode(host, lf.id);
    if (!f || !mv) return;
    if (isSub(mv) || topId(lf.mod) === mv.id) { render(); return toast("Escolha uma zona de outro artigo"); }
    change(() => { P.modules = P.modules.filter(o => o !== mv); mv.orig = {w: mv.w, h: mv.h, d: mv.d}; mv.elev = 0; Model.putSub(f.node, mv); sel = {type: "module", mod: mv.id}; });
    toast(`${mv.name} passou para dentro de «${modOf(topId(lf.mod)).name}» (${dims3(lf)})`);
  }
  function startPickZone(m) {
    if (!m || isSub(m)) return toast("Escolha primeiro um artigo solto do ambiente");
    if (P.modules.length < 2) return toast("É preciso haver outro artigo com uma zona livre");
    ui.pickZone = m.id; sel = null; render(); toast(`Clique agora na zona de destino para «${m.name}» (Esc cancela)`);
  }
  // o contrário: tira o bloco da zona e deixa-o solto no ambiente, com as medidas que tinha
  function extractSub(m) {
    const f = Model.findMod(P, m.id); if (!f || !f.host) return;
    change(() => {
      delete f.host.node.sub; delete m.dentro; delete m.zin; delete m.mvx; delete m.mvz; delete m.mvy;
      if (m.orig) { Object.assign(m, m.orig); delete m.orig; } // volta às medidas que tinha antes de entrar na zona
      const fs = P.modules.map(Model.foot); m.x = fs.length ? Math.max(...fs.map(g => g.x + g.w)) + 100 : 0; m.z = 0; m.elev = 0; m.rot = 0;
      P.modules.push(m); sel = {type: "module", mod: m.id};
    });
    toast(`${m.name} ficou solto no ambiente`);
  }

  // ---------- Menus: botão direito do rato e «Ver» ----------
  const ctx = h("div", {id: "ctx"}); document.body.append(ctx);
  function closeMenu() { ctx.classList.remove("show"); ctx._re = null; }
  function menu(x, y, items) {
    ctx.innerHTML = "";
    for (const it of items) {
      if (it === "-") { ctx.append(h("hr")); continue; }
      ctx.append(h("button", {onclick: ev => { ev.stopPropagation(); const re = it.keep && ctx._re; if (!it.keep) closeMenu(); it.on(); if (re) re(); }}, h("span", {class: "ck"}, it.check ? "✓" : ""), it.label));
    }
    ctx.classList.add("show");
    const r = ctx.getBoundingClientRect();
    ctx.style.left = Math.max(6, Math.min(x, innerWidth - r.width - 6)) + "px"; ctx.style.top = Math.max(6, Math.min(y, innerHeight - r.height - 6)) + "px";
  }
  addEventListener("pointerdown", e => { if (ctx.classList.contains("show") && !ctx.contains(e.target) && e.target.id !== "t-ver") closeMenu(); }, true);
  const anyHidden = () => ui.hidden.size || ui.hideCat.size || ui.isolate || ui.hideWall;
  function showAll() { ui.hidden.clear(); ui.hideCat.clear(); ui.isolate = null; ui.hideWall = false; render(); toast("Tudo à vista"); }
  function toggleIsolate(id) {
    const t = id || (selMod() && topId(selMod().id));
    if (ui.isolate && (!t || ui.isolate === t)) { ui.isolate = null; render(); return toast("Todos os artigos à vista"); }
    if (!t) return toast("Escolha primeiro o artigo a isolar");
    ui.isolate = t; render(); toast(`Só «${modOf(t).name}» à vista (I ou «Isolar» para voltar)`);
  }
  function viewItems() {
    const tog = k => () => { ui.hideCat.has(k) ? ui.hideCat.delete(k) : ui.hideCat.add(k); render(); };
    return [{label: "Linhas (wireframe), para ver o interior", check: ui.wire, keep: true, on: () => { ui.wire = !ui.wire; render(); }},
      {label: "Paredes", check: !ui.hideWall, keep: true, on: () => { ui.hideWall = !ui.hideWall; render(); }},
      {label: "Frentes de gaveta", check: !ui.hideFronts, keep: true, on: () => { ui.hideFronts = !ui.hideFronts; render(); }}, "-",
      ...Object.entries(CATS).map(([k, n]) => ({label: n, check: !ui.hideCat.has(k), keep: true, on: tog(k)})), "-",
      {label: "Mostrar tudo" + (ui.hidden.size ? ` (${ui.hidden.size} peça(s) escondida(s))` : ""), on: showAll}];
  }
  function openCtx(e) {
    const pk = view.pick(e.clientX, e.clientY) || {}, p = pk.part, lf = pk.leaf || pk.leafHit;
    const mid = p ? p.mod : lf ? lf.mod : null, top = mid && modOf(topId(mid)), items = [];
    if (p && p.role !== "void") {
      items.push({label: `Esconder esta peça (${p.name})`, on: () => { ui.hidden.add(p.key); if (sel && sel.type !== "module") sel = top ? {type: "module", mod: top.id} : null; render(); }});
      const c = catOf(p); if (c) items.push({label: `Esconder: ${CATS[c].toLowerCase()}`, on: () => { ui.hideCat.add(c); render(); }});
    }
    if (p && p.sel && p.sel.type !== "module") items.push({label: `Escolher esta peça (${p.name})`, on: () => { sel = {...p.sel, key: p.key}; render(); }});
    const ring = behind(pk);
    (ring.length > 1 ? ring : lf ? [lf] : []).forEach((l, i) => items.push({label: (ring.length > 1 ? `Escolher a zona ${i + 1} (da frente para trás) · ` : "Escolher esta zona · ") + dims3(l), on: () => { sel = {type: "leaf", mod: l.mod, leaf: l.id}; render(); }}));
    if (lf) {
      items.push({label: `Copiar esta zona · ${dims3(lf)}`, on: () => copyZone(modOf(lf.mod), lf.id)});
      blocosAVolta(lf.mod).forEach(b => items.push({label: `Copiar o módulo inteiro «${b.sub.name}» · ${dims3(b.sub)}`, on: () => copyZone(b.m, b.id)}));
      if (ui.clip) items.push({label: `Colar aqui a zona copiada (${ui.clip.n} zona${ui.clip.n > 1 ? "s" : ""})`, on: () => pasteZone(modOf(lf.mod), lf.id)});
    }
    if (top) {
      if (items.length) items.push("-");
      items.push({label: `Escolher o artigo «${top.name}»`, on: () => { sel = {type: "module", mod: top.id}; render(); }},
        {label: ui.isolate === top.id ? "Mostrar todos os artigos" : "Isolar este artigo", on: () => toggleIsolate(top.id)},
        {label: "Rodar 90°", on: () => { sel = {type: "module", mod: top.id}; rotateSel(); }},
        {label: "Meter dentro de uma zona de outro artigo…", on: () => startPickZone(top)},
        {label: "Duplicar", on: () => { sel = {type: "module", mod: top.id}; duplicateSel(); }});
    }
    if (items.length) items.push("-");
    ctx._re = null; menu(e.clientX, e.clientY, items.concat(viewItems().map(it => it === "-" ? it : {...it, keep: false})));
  }
  function openVer() {
    if (ctx.classList.contains("show")) return closeMenu();
    const r = $("#t-ver").getBoundingClientRect(), open = () => menu(r.left, r.bottom + 4, viewItems());
    open(); ctx._re = open;
  }

  // ---------- Ações ----------
  function ajustarGrupoInterior(node,it) {
    if(!node.distribGav || it.tipo!=="gaveta_int") return;
    const n=node.items.filter(t=>t.tipo==="gaveta_int").length;
    if(n) node.distribGav.expr=Array(n).fill("1").join(":");
    else delete node.distribGav;
  }
  function removeSel() {
    if (!sel) return;
    const m = modOf(sel.mod);
    if (sel.type === "item") change(() => { const f = Model.findItem(P, sel.item); f.leaf.items = f.leaf.items.filter(i => i !== f.item); ajustarGrupoInterior(f.leaf,f.item); sel = {type: "leaf", mod: m.id, leaf: f.leaf.id}; });
    else if (sel.type === "peca") change(() => { m.estrutura = m.estrutura.filter(i => i.id !== sel.inst); sel = {type: "module", mod: m.id}; });
    else if (sel.type === "sep") change(() => { Model.mergeAt(m, sel.node, sel.index); sel = {type: "module", mod: m.id}; });
    else if (sel.type === "leaf") change(() => { const f = Model.findNode(m, sel.leaf); f.node.items = []; delete f.node.distribGav; });
    else if (sel.type === "module") {
      const f = Model.findMod(P, m.id);
      if (f.host) return change(() => { Model.takeSub(f.host.node); sel = {type: "leaf", mod: f.host.m.id, leaf: f.host.node.id}; });
      change(() => { const right = m.x + m.w, row = Model.inRow(m); P.modules = P.modules.filter(o => o !== m); if (row) P.modules.forEach(o => { if (Model.inRow(o) && o.x >= right - 1) o.x -= m.w; }); sel = null; });
    }
  }
  function duplicateSel() {
    if (!sel) return;
    const m = modOf(sel.mod);
    if (sel.type === "item") return change(() => {
      const f = Model.findItem(P, sel.item), lf = leafById(f.leaf.id), it = clone(f.item), H = Model.itemH(it); it.id = Model.uid("p");
      it.y = clamp(f.item.y + H + (it.tipo === "prateleira" ? 320 : 4), 0, lf.h - H); f.leaf.items.push(it); ajustarGrupoInterior(f.leaf,it); sel = {...sel, item: it.id, key: null};
    });
    if (sel.type === "peca") { const o = Model.findInst(m, sel.inst); if (T[o.tipo].coloc !== "painel") return toast("Só os painéis livres se duplicam; as outras peças da estrutura são únicas"); return change(() => { const c = clone(o); c.id = Model.uid("e"); c.p.x = (+c.p.x || 0) + 50; m.estrutura.push(c); sel = {type: "peca", mod: m.id, inst: c.id}; }); }
    if (sel.type === "module") {
      if (isSub(m)) return toast("Este bloco está dentro de uma zona: grave-o na biblioteca e arraste-o para outra zona");
      const c = Model.reid(clone(m)); c.name = /^(?:RP|LAV)_\d+$/i.test(m.name) && window.MARTELO_CFG?.proximoNome ? window.MARTELO_CFG.proximoNome(/^LAV/i.test(m.name) ? "LAV" : "RP") : m.name + " (cópia)";
      change(() => { const right = m.x + Model.foot(m).w; if (Model.inRow(m)) P.modules.forEach(o => { if (Model.inRow(o) && o.x >= right - 1) o.x += m.w; }); c.x = right; P.modules.push(c); sel = {type: "module", mod: c.id}; });
    }
  }
  // Biblioteca do utilizador. Um artigo que veio de um modelo lembra-se dele (m.libId): «Gravar na biblioteca»
  // pergunta se é para ATUALIZAR esse modelo ou para gravar um modelo novo. Os artigos já inseridos não mudam.
  function semearLib() {
    for (const k of SEMENTES) {
      const t = Model.TEMPLATES[k]; if (!t || lib.some(x => x.fab === k)) continue;
      lib.push({id: Model.uid("L"), fab: k, code: "MOD-" + String(Math.max(0, ...lib.map(x => +String(x.code || "").replace(/\D/g, "") || 0)) + 1).padStart(3, "0"),
        n: t.n, cat: t.cat, m: copiaParaLib(t.make(), t.n), date: new Date().toLocaleDateString("pt-PT")});
    }
  }
  function copiaParaLib(m, nome) {
    const c = clone(m); c.name = nome; c.x = 0; c.z = 0; c.rot = 0; c.elev = c.dentro ? 0 : c.elev;
    Model.eachMod({modules:[c]},mod=>{
      delete mod.texturas3d;
      delete mod.vsGrupos;
      delete mod.vsLocal;
      for(const o of [...mod.estrutura,...Model.guardadas(mod).map(r=>r.peca)]) {
        if(o.aro) o.aro.preco=0;
        delete o.aroAnterior;
      }
    });
    ["dentro", "zin", "mvx", "mvz", "mvy", "martelo", "martelo_preco", "vsLocal", "pendente3d", "medidasPorConfirmar", "pedido", "refaz", "libId", "orig", "proposta3d", "iaRevista", "duvidas3d"].forEach(k => delete c[k]);
    return c;
  }
  // grupos da biblioteca do utilizador: os de base e os que ele for criando
  const GRUPOS_LIB = ["Roupeiros", "Cozinhas", "Lavandarias", "WC", "Blocos para zonas", "Outros"];
  function escolherGrupo(msg, feito) {
    const todos = [...new Set([...GRUPOS_LIB, ...lib.map(x => x.cat).filter(Boolean)])];
    setTimeout(() => escolher(msg, [...todos.map(g => [g, () => feito(g), ""]),
      ["Grupo novo…", () => setTimeout(() => ask("Nome do grupo novo:", "", g => { if (g.trim()) feito(g.trim()); }), 60), "primary"]]), 60);
  }
  // Um bloco dentro de um volume vazio que só serve para o posicionar (ex.: divisão em profundidade «75mm:1» para o
  // recuar da frente): ao gravar, pergunta se o modelo leva esse volume, senão o recuo perde-se.
  function volumeAVolta(m) {
    let fora = null, f = Model.findMod(P, m.id);
    while (f && f.host && f.host.m && !(f.host.m.estrutura || []).length) {
      let subs = 0, pecas = 0; Model.walk(f.host.m.root, n => { if (n.sub) subs++; pecas += (n.items || []).length; });
      if (subs !== 1 || pecas || !f.host.m.root.kids) break;
      fora = f.host.m; f = Model.findMod(P, fora.id);
    }
    return fora;
  }
  function saveToLib(m, semPergunta) {
    const fora = !semPergunta && volumeAVolta(m);
    if (fora) return escolher(`«${m.name}» está dentro de um volume que o posiciona (recuo da frente ou folgas). O que quer gravar?`, [
      ["Com o volume à volta (leva o recuo)", () => setTimeout(() => saveToLib(fora, true), 60), "primary"],
      ["Só este bloco (sem o recuo)", () => setTimeout(() => saveToLib(m, true), 60), ""],
    ]);
    const gravarNovo = () => ask("Nome do modelo na biblioteca:", m.name, name => {
      if (!name.trim()) return;
      escolherGrupo(`Em que grupo fica «${name.trim()}»?`, grupo => {
        const L = {id: Model.uid("L"), code: "MOD-" + String(Math.max(0, ...lib.map(x => +String(x.code || "").replace(/\D/g, "") || 0)) + 1).padStart(3, "0"), n: name.trim(), cat: grupo, m: copiaParaLib(m, name.trim()), date: new Date().toLocaleDateString("pt-PT")};
        lib.push(L); m.libId = L.id;
        save(); ui.left = "lib"; render(); toast(`Gravado na biblioteca: ${L.n} (${grupo})`);
      });
    });
    const antigo = lib.find(x => x.id === m.libId) || lib.find(x => x.n.toLowerCase() === String(m.name).toLowerCase());
    if (!antigo) return gravarNovo();
    escolher(`Já existe o modelo «${antigo.n}» na biblioteca. O que quer fazer com este artigo?`, [
      [`Atualizar «${antigo.n}»`, () => {
        antigo.m = copiaParaLib(m, antigo.n); antigo.date = new Date().toLocaleDateString("pt-PT"); m.libId = antigo.id;
        save(); ui.left = "lib"; render(); toast(`Modelo «${antigo.n}» atualizado. Os artigos onde já estava inserido não mudam.`);
      }, "primary"],
      ["Gravar como modelo novo", gravarNovo, ""],
    ]);
  }
  // abre um modelo da biblioteca como artigo solto, para o alterar e voltar a gravar
  function editarModelo(L) {
    const m = clone(L.m); insertModule(m, null);
    const novo = P.modules[P.modules.length - 1]; novo.libId = L.id; save(); render();
    toast(`«${L.n}» aberto para alterar. No fim: «Gravar na biblioteca» › Atualizar.`);
  }
  function runFix(fx) {
    if (fx.act === "fit") change(() => Model.fitWall(P));
    if (fx.act === "split2") { const m = modOf(fx.mod); change(() => { const node = Model.splitLeaf(m, fx.leaf, "v", 2); node.kids[1].items = node.kids[0].items.map(i => ({...clone(i), id: Model.uid("p")})); }); }
    if (fx.act === "door+") { const m = modOf(fx.mod), o = m.estrutura.find(i => i.tipo === "portas"); if (o) change(() => { o.p.n = +o.p.n + 1; }); }
  }

  // ---------- Teclado ----------
  let colunaRato = null;
  addEventListener("mouseover", e => { const b = e.target.closest && e.target.closest(".pbody"); if (b) colunaRato = b; });
  addEventListener("keydown", e => { // Page Up / Page Down: a coluna lateral onde o rato esta (ou a da direita)
    if ((e.key !== "PageDown" && e.key !== "PageUp") || /SELECT|TEXTAREA/.test(document.activeElement.tagName)) return;
    const b = (colunaRato && colunaRato.isConnected ? colunaRato : null) || document.querySelector("#right-panel .pbody"); if (!b) return;
    e.preventDefault(); b.scrollTop += (e.key === "PageDown" ? 1 : -1) * b.clientHeight * 0.85;
  });
  addEventListener("keydown", e => {
    if (/INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)) return;
    const k = e.key.toLowerCase();
    if ((e.ctrlKey || e.metaKey) && k === "z") { e.preventDefault(); e.shiftKey ? redoIt() : undo(); }
    else if ((e.ctrlKey || e.metaKey) && k === "y") { e.preventDefault(); redoIt(); }
    else if ((e.ctrlKey || e.metaKey) && k === "c") { if (sel && sel.type === "leaf") { e.preventDefault(); copyZone(modOf(sel.mod), sel.leaf); } }
    else if ((e.ctrlKey || e.metaKey) && k === "v") { if (sel && sel.type === "leaf" && ui.clip) { e.preventDefault(); pasteZone(modOf(sel.mod), sel.leaf); } }
    else if ((e.ctrlKey || e.metaKey) && k === "d") { e.preventDefault(); duplicateSel(); }
    else if (k === "delete" || k === "backspace") { e.preventDefault(); removeSel(); }
    else if (k === "escape") { closeMenu(); if (ui.pickZone) { ui.pickZone = null; return toast("Cancelado"); } if (!sel) return; sel = sel.type === "item" ? {type: "leaf", mod: sel.mod, leaf: sel.leaf} : sel.type === "module" ? null : {type: "module", mod: sel.mod}; render(); }
    else if (k === "arrowup" || k === "arrowdown") {
      if (sel && sel.type === "item") { e.preventDefault(); const f = Model.findItem(P, sel.item), lf = leafById(f.leaf.id), st = e.shiftKey ? 1 : 32; change(() => { f.item.y = clamp(f.item.y + (k === "arrowup" ? st : -st), 0, lf.h - Model.itemH(f.item)); }); }
    }
    else if (k === "f") view.fit();
    else if (k === "r") rotateSel();
    else if (k === "g") { ui.hideFronts = !ui.hideFronts; render(); }
    else if (k === "w") { ui.wire = !ui.wire; render(); }
    else if (k === "i") toggleIsolate();
    else if (k === "h") { if (sel && sel.type !== "module" && sel.type !== "leaf") { partsOf(sel).forEach(p => ui.hidden.add(p.key)); sel = {type: "module", mod: sel.mod}; render(); toast("Peça escondida («Ver» › Mostrar tudo para a repor)"); } else toast("Escolha primeiro uma peça para esconder"); }
    else if (k === "1") setView("orbit"); else if (k === "2") setView("front"); else if (k === "3") setView("plan");
    else if (k === "o") { ui.doorMode = ui.doorMode === "open" ? "closed" : "open"; render(); }
  });
  function setView(v) { ui.view = v; view.setView(v); render(); view.fit(); }
  function rotateSel() {
    const m = selMod(), t = m && modOf(topId(m.id)); if (!t) return toast("Escolha primeiro um artigo");
    change(() => { t.rot = ((t.rot || 0) + 90) % 360; });
    toast(`${t.name} rodado ${t.rot}° (para construções em L ou em U)`);
  }

  // ---------- Painel esquerdo ----------
  function svgFront(m, w = 92, hgt = 70) {
    const L0 = Model.layout(P, {...clone(m), x: 0, elev: 0}), L = {parts: L0.parts.concat(...L0.subs.map(x => x.L.parts))};
    const sc = Math.min(w / m.w, hgt / m.h), ox = (w - m.w * sc) / 2;
    const Y = y => hgt - y * sc;
    let s = `<svg viewBox="0 0 ${w} ${hgt}" width="${w}" height="${hgt}"><rect x="${ox}" y="${Y(m.h)}" width="${m.w * sc}" height="${m.h * sc}" fill="${m.estrutura.length ? Model.decor(Model.vsGet(P, m, "corpo")).c : "none"}" stroke="#6b5847" stroke-width=".8" ${m.estrutura.length ? "" : 'stroke-dasharray="3 2"'}/>`;
    for (const p of L.parts) {
      if (p.role === "door" || p.role === "drawerbox" || p.tipo === "costas" || !p.w || p.kind === "none") continue;
      if (p.role === "front") { s += `<rect x="${ox + p.x * sc}" y="${Y(p.y + p.h)}" width="${p.w * sc}" height="${p.h * sc}" fill="${Model.decor(p.mat).c}" stroke="#6b5847" stroke-width=".5"/>`; continue; }
      if (p.kind === "varao") { s += `<line x1="${ox + p.x * sc}" x2="${ox + (p.x + p.w) * sc}" y1="${Y(p.y + 15)}" y2="${Y(p.y + 15)}" stroke="#555" stroke-width="1.3"/>`; continue; }
      if (p.kind === "led") { s += `<line x1="${ox + p.x * sc}" x2="${ox + (p.x + p.w) * sc}" y1="${Y(p.y)}" y2="${Y(p.y)}" stroke="#f0b33a" stroke-width="1.3"/>`; continue; }
      s += `<rect x="${ox + p.x * sc}" y="${Y(p.y + p.h)}" width="${Math.max(.6, p.w * sc)}" height="${Math.max(.6, p.h * sc)}" fill="${p.role === "item" && p.kind !== "board" ? "#9b8f80" : "#6b5847"}" opacity=".85"/>`;
    }
    L.parts.filter(p => p.role === "door").forEach(p => { s += `<rect x="${ox + p.x * sc}" y="${Y(p.y + p.h)}" width="${p.w * sc}" height="${p.h * sc}" fill="none" stroke="#b0402f" stroke-width=".7" stroke-dasharray="2 1.5"/>`; });
    return s + "</svg>";
  }
  function renderLeft() {
    document.querySelectorAll("[data-left]").forEach(b => b.classList.toggle("on", b.dataset.left === ui.left));
    const body = $("#left-body"); body.innerHTML = "";
    if (ui.left === "proj") {
      body.append(h("div", {class: "sec-title"}, "Artigos do projeto", h("span", {class: "count"}, P.modules.length)));
      if(P.modules.filter(editavelEmGrupo).length>=2) body.append(btn("Editar vários módulos",editarConjunto));
      [...P.modules].sort((a, b) => a.elev - b.elev || a.x - b.x).forEach(m => {
        const on = sel && sel.mod === m.id;
        body.append(h("div", {class: "mcard" + (on ? " on" : ""), onclick: () => { sel = {type: "module", mod: m.id}; render(); }},
          h("div", {class: "thumb", html: svgFront(m, 54, 46)}),
          h("div", {class: "mc-txt"}, h("b", {}, m.name), h("small", {}, dims3(m) + (m.qty > 1 ? ` · ${m.qty} un.` : "") + ` · ${layouts.filter(l=>l.top===m).reduce((n,l)=>n+l.L.parts.filter(p=>p.cut).length,0)} peças`)),
          h("div", {class: "mc-price", title: noMartelo() ? "Preço de venda do Martelo, sem IVA (carregue em «Preço de…» para o calcular)" : "Estimativa"}, precoArtigo(m))));
      });
      body.append(h("button", {class: "add-dash", onclick: () => { ui.left = "lib"; renderLeft(); }}, "＋ Adicionar artigo da biblioteca"));
      body.append(h("div", {class: "sec-title", style: "margin-top:16px"}, "Comando rápido"));
      const inp = h("textarea", {class: "cmd", rows: 3, placeholder: "ex.: 2 roupeiros 2600x1200x600 3 portas 3 gavetas varão led"});
      body.append(inp, h("div", {class: "row"},
        h("button", {class: "btn small primary", onclick: () => runCommand(inp.value)}, "Inserir"),
        h("button", {class: "btn small ghost", onclick: () => { inp.value = "estante 2200x800x350 5 prateleiras \"Estante escritório\""; }}, "Exemplo")));
      body.append(h("p", {class: "muted"}, "Escreva como falaria ao telefone: tipo, Altura×Largura×Profundidade, n.º de portas, gavetas, prateleiras, vãos, varão, LED, correr, pés, rodateto, lacado. «vazio» cria um volume para construir peça a peça."));
    }
    if (ui.left === "lib") {
      const cfg=window.MARTELO_CFG;
      if (cfg?.transferir) body.append(h("div",{class:"row wrap"},
        btn("Importar modelo",()=>cfg.transferir("modelo_importar")),
        cfg.legado ? btn("Biblioteca anterior",()=>cfg.transferir("modelo_anterior")) : null));

      body.append(h("p", {class: "muted"}, "Arraste um artigo para o 3D: entra na fila onde o largar. Se o largar em cima de uma zona do artigo escolhido, entra dentro dessa zona e toma as medidas dela (ex.: um bloco de gavetas)."));
      // pesquisa: nome, código, grupo ou medidas, por qualquer ordem
      const semAc = t => String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
      const busca = h("input", {type: "search", value: ui.libQ || "", placeholder: "Procurar na biblioteca…", title: "Várias palavras por qualquer ordem, separadas por espaço ou por %: nome, código, grupo, medidas ou notas do modelo (ex.: rp 2 portas%gvt · nicho tv)", "aria-label": "Procurar na biblioteca", style: "width:100%;margin:0 0 8px;padding:8px 10px;border:1px solid var(--line);border-radius:8px;font:inherit"});
      const zonaLib = h("div", {});
      const usados=new Map();
      Model.eachMod(P,m=>{if(m.libId) usados.set(m.libId,(usados.get(m.libId)||0)+1);});
      const filtro=h("input",{type:"checkbox",checked:!!ui.libUsados,onchange:()=>{ui.libUsados=filtro.checked;desenhaLib();}});
      body.append(busca,h("label",{class:"row"},filtro,"Só modelos usados no projeto"),zonaLib);
      const desenhaLib = () => {
        zonaLib.innerHTML = "";
        const toks = semAc(ui.libQ).split(/[\s%]+/).filter(Boolean), serve = (...txt) => { const t = semAc(txt.join(" ")); return toks.every(k => t.includes(k)); };
        const groups = {};
        for (const [k, t] of Object.entries(Model.TEMPLATES)) if (NA_BIBLIOTECA.includes(k) && serve(t.n, t.cat)) (groups[t.cat] = groups[t.cat] || []).push({n: t.n, make: t.make, m: t.make()});
        // recortes: não são artigos, entram no artigo escolhido (as peças tocadas ficam recortadas e contam para a CNC)
        for (const k of ["recorte_pilar", "recorte_viga"]) if (T[k] && serve(T[k].n, "recortes pilar viga")) (groups["Recortes (pilar / viga)"] = groups["Recortes (pilar / viga)"] || []).push({n: T[k].n, peca: k});
        for (const g of GRUPOS_LIB) if (!toks.length) groups[g] = groups[g] || [];
        for (const L of lib) if (!L.oculto && serve(L.n, L.code, L.cat, dims3(L.m), L.nota)) (groups[L.cat] = groups[L.cat] || []).push({n: L.n, code: L.code, make: () => Object.assign(clone(L.m), {libId: L.id}), m: L.m, id: L.id, L});
        if(ui.libUsados) for(const cat of Object.keys(groups)){
          groups[cat]=groups[cat].filter(t=>t.id && usados.has(t.id));
          if(!groups[cat].length) delete groups[cat];
        }
        let total = 0;
        for (const [cat, list] of Object.entries(groups)) {
          if (!list.length && !GRUPOS_LIB.includes(cat)) continue;
          total += list.length;
          const titulo = h("div", {class: "sec-title"}, cat, h("span", {class: "count"}, list.length));
          const vazio = list.length ? null : h("p", {class: "muted", style: "margin:0 0 10px"}, "Vazio. Grave aqui um artigo com «Gravar na biblioteca», ou arraste para aqui um modelo de outro grupo.");
          // mudar um modelo de grupo: arrastá-lo para cima do título, dos cartões ou do «Vazio» de outro grupo
          const gruposDoUtilizador = new Set([...GRUPOS_LIB, ...lib.map(x => x.cat).filter(Boolean)]);
          const alvoDeGrupo = el => { if (!el || !gruposDoUtilizador.has(cat)) return;
            const serve = () => dragPayload && dragPayload.libId && (lib.find(x => x.id === dragPayload.libId) || {}).cat !== cat;
            el.addEventListener("dragover", e => { if (!serve()) return; e.preventDefault(); e.dataTransfer.dropEffect = "copy"; titulo.style.outline = "2px dashed var(--red)"; titulo.style.outlineOffset = "3px"; });
            el.addEventListener("dragleave", () => { titulo.style.outline = ""; });
            el.addEventListener("drop", e => { if (!serve()) return; e.preventDefault(); e.stopPropagation(); const L = lib.find(x => x.id === dragPayload.libId); dragPayload = null; L.cat = cat; save(); renderLeft(); toast(`«${L.n}» passou para ${cat}`); }); };
          titulo.title = gruposDoUtilizador.has(cat) ? "Arraste para aqui um modelo de outro grupo para o mudar para este" : "";
          alvoDeGrupo(titulo); alvoDeGrupo(vazio);
          zonaLib.append(titulo);
          if (!list.length) { zonaLib.append(vazio); continue; }
          const grid = h("div", {class: "libgrid"});
          list.forEach(t => {
            if (t.peca) {
              const c = h("div", {class: "libcard", title: T[t.peca].ajuda + ". Clique para o pôr no artigo escolhido, ou arraste para cima do artigo", onclick: () => addStruct(selMod() ? modOf(topId(selMod().id)) : (P.modules.length === 1 ? P.modules[0] : null), t.peca)},
                h("div", {class: "thumb", style: "display:grid;place-items:center;font-size:30px"}, t.peca === "recorte_pilar" ? "▛" : "▀"), h("b", {}, t.n), h("small", {}, "entra no artigo escolhido"));
              makeDraggable(c, {kind: "peca", tipo: t.peca});
              return grid.append(c);
            }
            const c = h("div", {class: "libcard", "aria-label": t.n, onclick: () => { const lf = sel && sel.type === "leaf" && leafById(sel.leaf); if (lf) insertInZone(t.make(), lf); else insertModule(t.make(), null); }},
              h("div", {class: "thumb", html: svgFront(t.m)}), h("b", {}, t.n), h("small", {}, dims3(t.m) + (t.code ? ` · ${t.code}` : "")),
              t.L && t.L.nota ? h("small", {style: "font-family:inherit;font-style:italic"}, t.L.nota) : null,
              t.id ? h("button", {class: "x", style: "right:74px" + (t.L.nota ? ";background:#f3dfc4" : ""), title: "Notas do modelo: para que serve, quando se usa, palavras para a pesquisa" + (t.L.nota ? " — " + t.L.nota : ""), onclick: ev => { ev.stopPropagation(); ask(`Notas de «${t.n}» (para que serve, quando se usa, palavras para a pesquisa):`, t.L.nota || "", v => { const n = String(v || "").trim(); if (n) t.L.nota = n; else delete t.L.nota; save(); renderLeft(); }); }}, "✍") : null,
              t.id ? h("button", {class: "x", style: "right:50px", title: "Mudar de grupo (também dá para arrastar o cartão para outro grupo)", onclick: ev => { ev.stopPropagation(); escolherGrupo(`Em que grupo fica «${t.n}»?`, g => { t.L.cat = g; save(); renderLeft(); }); }}, "▤") : null,
              t.id ? h("button", {class: "x", style: "right:26px", title: "Alterar este modelo: abre-o como artigo solto; no fim, «Gravar na biblioteca» › Atualizar", onclick: ev => { ev.stopPropagation(); editarModelo(t.L); }}, "✎") : null,
              t.id ? h("button", {class: "x", title: "Tirar da biblioteca", onclick: ev => { ev.stopPropagation(); ask(`Tirar «${t.n}» da biblioteca deste navegador?`, null, () => { if (t.L.fab) t.L.oculto = true; else lib = lib.filter(x => x.id !== t.id); save(); renderLeft(); }); }}, "×") : null);
            // ao passar o rato: o modelo em grande, com a descrição (nome inteiro, medidas, código e o que leva)
            c.addEventListener("mouseenter", () => zoomLib(c, t));
            ["mouseleave", "pointerdown"].forEach(e => c.addEventListener(e, fechaZoomLib));
            makeDraggable(c, {kind: "module", make: t.make, libId: t.id});
            if(t.m.canto && !t.m.canto.caixotes && !t.id && selMod() && !isSub(selMod()) && !selMod().mmod) {
              c.append(btn("Aplicar ao artigo",ev=>{
                ev.stopPropagation();
                const atual=selMod();
                if(!atual || isSub(atual) || atual.mmod) return;
                escolher("Substituir o desenho de «"+atual.name+"» por «"+t.n+"»? Mantém as medidas, o vínculo e o ValueSet do artigo. O custeio fica inalterado até gravar.",[
                  ["Aplicar ao desenho",()=>change(()=>{
                    const novo=t.make();
                    novo.canto.largura=Math.round(atual.w*0.58);
                    for(const it of novo.root.items) it.y=Math.round(it.y*atual.h/novo.h);
                    for(const k of ["id","martelo","name","w","h","d","qty","vs","vsChaves","vsLocal","x","z","rot","elev","pedido","note","medidasPorConfirmar"])
                      if(atual[k]!==undefined) novo[k]=atual[k];
                    P.modules[P.modules.indexOf(atual)]=novo;
                    sel={type:"module",mod:novo.id};
                  }),"primary"]
                ]);
              },"ghost"));
            }
            if(t.L){
              if(usados.has(t.id)) c.append(h("small",{},"No projeto × "+usados.get(t.id)));
              c.append(btn("Criar variante",ev=>{
                ev.stopPropagation();
                ask("Nome da nova variante",t.n+" (variante)",nome=>{
                  nome=nome.trim();
                  if(!nome || lib.some(x=>semAc(x.n)===semAc(nome))) return toast("Escolha um nome novo.");
                  const code="MOD-"+String(1+Math.max(0,...lib.map(x=>+String(x.code||"").replace(/\D/g,"")||0))).padStart(3,"0");
                  lib.push({id:Model.uid("L"),code,n:nome,cat:t.L.cat,nota:t.L.nota,m:copiaParaLib(t.m,nome),date:new Date().toLocaleDateString("pt-PT")});
                  ui.libUsados=false;ui.libQ=nome;save();renderLeft();toast("Variante criada. Use o lápis para a editar.");
                });
              },"ghost"));
            }
            if (t.L && cfg?.transferir) c.append(btn("Exportar cópia",ev=>{
              ev.stopPropagation(); cfg.transferir("modelo_exportar",t.L);
            },"ghost"));
            grid.append(c);
          });
          alvoDeGrupo(grid);
          zonaLib.append(grid);
        }
        if ((toks.length || ui.libUsados) && !total) zonaLib.append(h("p", {class: "muted"}, "Nada na biblioteca com essas palavras."));
      };
      busca.addEventListener("input", () => { ui.libQ = busca.value; desenhaLib(); });
      desenhaLib();
      if (!lib.length) body.append(h("p", {class: "muted"}, "Ainda não há artigos seus. Escolha um artigo e carregue em «Gravar na biblioteca»."));
    }
    if (ui.left === "parts") {
      const lf = sel && sel.type === "leaf" ? leafById(sel.leaf) : null, m = selMod();
      body.append(h("p", {class: "muted"}, "Peças do catálogo (" + Object.keys(T).length + " tipos). Arraste para o 3D ou clique para inserir no artigo / vão escolhido."));
      for (const [cat, catN] of Object.entries(CAT.categorias)) {
        const list = Object.entries(T).filter(([, t]) => t.cat === cat);
        if (!list.length) continue;
        body.append(h("div", {class: "sec-title"}, catN, h("span", {class: "count"}, list.length)));
        const grid = h("div", {class: "partgrid"});
        list.forEach(([k, t]) => {
          const interior = cat === "interior";
          let f = {ok: true};
          if (interior && lf) f = fits(k, lf);
          let swap = "";
          if (!interior && m) {
            const ex = m.estrutura.some(i => i.tipo === k); if (ex && (t.unico && !t.unico_por)) f = {ok: false, why: "já existe neste artigo"};
            const other = t.grupo_unico && m.estrutura.find(i => i.tipo !== k && T[i.tipo].grupo_unico === t.grupo_unico);
            if (f.ok && other) swap = `troca: ${T[other.tipo].n.toLowerCase()}`;
          }
          const tip = f.ok ? (swap || t.ajuda || "") : f.why;
          const c = h("div", {class: "part" + (f.ok ? "" : " off"), title: tip, onclick: () => {
            if (!f.ok) return toast(f.why);
            if (interior) { if (!lf) return toast("Escolha primeiro uma zona (clique dentro do móvel) ou arraste a peça"); addItem(k, lf.id); }
            else addStruct(m, k);
          }}, h("span", {class: "ico", html: ICONS[k] || ""}), h("b", {}, t.n), h("small", {}, tip));
          makeDraggable(c, {kind: interior ? "item" : "peca", tipo: k});
          grid.append(c);
        });
        body.append(grid);
      }
      body.append(h("div", {class: "sec-title", style: "margin-top:14px"}, "Encher o vão"));
      const row = h("div", {class: "chips"});
      for (const [k, pr] of Object.entries(PRESETS)) if (!pr.bloco) row.append(h("button", {class: "chip", onclick: () => { if (!lf) return toast("Escolha primeiro um vão"); change(() => fillLeaf(lf, k)); }}, pr.n));
      body.append(row);
      body.append(h("p", {class: "muted"}, "O catálogo (medidas por fórmula, material, ferragens e regras) está em catalogo_pecas.json: é a mesma fonte que a skill do Martelo vai usar."));
    }
    if (ui.left === "var") {
      body.append(h("p", {class: "muted"}, "Guarde variantes para comparar soluções com o cliente (ex.: com e sem gavetas, carvalho vs branco)."));
      body.append(h("button", {class: "btn primary block", onclick: () => {
        ask("Nome da variante:", "Variante " + String.fromCharCode(65 + variants.length), n => {
          if (!n.trim()) return;
          variants.push({id: Model.uid("V"), n, p: clone(P), total: costNow.total, img: view.snapshot(), date: new Date().toLocaleTimeString("pt-PT", {hour: "2-digit", minute: "2-digit"})});
          save(); renderLeft(); toast("Variante guardada");
        });
      }}, "＋ Guardar o projeto atual como variante"));
      variants.forEach(v => {
        const diff = costNow.total - v.total;
        body.append(h("div", {class: "varcard"},
          h("img", {src: v.img, alt: ""}),
          h("div", {}, h("b", {}, v.n), h("small", {}, `${v.date} · ${v.p.modules.length} artigos`), h("div", {class: "vprice"}, (noMartelo() ? "Estimativa local · " : "") + eur(v.total), h("span", {class: "delta " + (diff > 0 ? "up" : diff < 0 ? "down" : "")}, diff ? (diff > 0 ? "atual +" : "atual −") + eur(Math.abs(diff)) : "igual ao atual"))),
          h("div", {class: "vact"},
            h("button", {class: "btn small", onclick: () => change(() => { P = clone(v.p); sel = null; })}, "Abrir"),
            h("button", {class: "btn small ghost", onclick: () => { ask(`Tirar a variante «${v.n}»?`, null, () => { variants = variants.filter(x => x !== v); save(); renderLeft(); }); }}, "×"))));
      });
    }
  }
  function runCommand(txt) {
    if (!txt.trim()) return;
    const r = Model.parseCommand(txt);
    change(() => {
      let x = Math.max(0, ...P.modules.filter(o => o.elev < 1).map(o => o.x + o.w));
      r.modules.forEach(m => { if (m.elev < 1) { m.x = x; x += m.w; } P.modules.push(m); });
      sel = {type: "module", mod: r.modules[0].id};
    });
    toast(`${r.modules.length} artigo(s) criado(s) a partir do texto`);
  }

  // ---------- Inspetor ----------
  const field = (label, input, hint) => h("label", {class: "fld", title: dica(label) || (typeof hint === "string" ? hint : null)}, h("span", {}, label), input, hint ? h("small", {}, hint) : null);
  const num = (val, onset, o = {}) => {
    const i = h("input", {type: "number", value: Math.round(val * 10) / 10, step: o.step || 1, min: o.min, max: o.max, placeholder: o.ph});
    if (o.empty) i.value = "";
    i.addEventListener("change", () => { if (i.value !== "" || o.allowEmpty) change(() => onset(i.value === "" ? null : +i.value)); });
    return i;
  };
  // Medida do artigo (A, L, P) que aceita uma conta («4460-650»). Guarda-se a conta em m.fx[k]; para tudo o resto vale
  // o resultado (m.h / m.w / m.d). Se a medida mudar por outro caminho (arrastar, encostar), a conta deixa de valer.
  const medida = (label, m, k, onset) => {
    let f = m.fx && m.fx[k];
    if (f && !(Math.abs(Formulas.tryEval(f, {})[0] - m[k]) < 0.05)) { delete m.fx[k]; f = null; }
    const valor = String(Math.round(m[k] * 10) / 10);
    const i = h("input", {type: "text", inputmode: "decimal", value: valor, style: f ? "font-style:italic;color:var(--red)" : null});
    if (f) { i.addEventListener("focus", () => { i.value = f; i.select(); }); i.addEventListener("blur", () => { if (i.value === f) i.value = valor; }); }
    i.addEventListener("change", () => {
      const s = i.value.trim().replace(/^=/, "").replace(/,/g, "."), [v, erro] = Formulas.tryEval(s, {});
      if (!s || s === f) return;
      if (erro || !(v > 0)) { i.value = valor; toast("Conta inválida: " + s); return; }
      change(() => { onset(v); m.fx = m.fx || {}; if (/^[\d.]+$/.test(s)) delete m.fx[k]; else m.fx[k] = s; });
    });
    const fld = field(label, i, f ? "ƒ = " + f : null);
    fld.title = (f ? "Calculado pela conta «" + f + "» = " + valor + " mm. Clique para a mudar. " : "") + (dica(label) || "") + ". Aceita uma conta, por exemplo 4460-650.";
    return fld;
  };
  const txt = (val, onset) => { const i = h("input", {type: "text", value: val || ""}); i.addEventListener("change", () => change(() => onset(i.value))); return i; };
  const selectBox = (val, opts, onset) => {
    const s = h("select", {}, ...Object.entries(opts).map(([k, v]) => h("option", {value: k, selected: k === (val || "") ? true : null}, v)));
    s.addEventListener("change", () => change(() => onset(s.value)));
    return s;
  };
  const seg = (val, opts, onset) => h("div", {class: "seg"}, ...Object.entries(opts).map(([k, v]) => h("button", {class: String(val) === k ? "on" : "", onclick: () => change(() => onset(k))}, v)));
  const btn = (label, fn, cls = "", tip) => h("button", {class: "btn small " + cls, title: tip || dica(label), onclick: fn}, label);
  const stepper = (val, onset, min, max) => h("div", {class: "stepper"}, h("button", {onclick: () => val > min && change(() => onset(val - 1))}, "−"), h("b", {}, val), h("button", {onclick: () => val < max && change(() => onset(val + 1))}, "+"));
  // lista de referências de um tipo de Matéria-Prima (placas: só as com preço)
  function refOpts(tipoMp, first) {
    const list = tipoMp === "PLACAS" ? Model.boardsAll() : Model.mpByTipo(tipoMp);
    const o = {}; if (first) Object.assign(o, first);
    list.forEach(r => { o[r] = mpLine(r); });
    return o;
  }
  // Lista curta (o que o orçamento já usa) + «Procurar nas Matérias-Primas…». O que se encontra fica na lista deste orçamento.
  const okTipo = (r, tipoMp) => !!MP[r] && (tipoMp === "PLACAS" ? MP[r].fam === "PLACAS" : !tipoMp || MP[r].tipo === tipoMp);
  const mpLine = r => { const S = MP[r]; return S ? (cliente() ? S.d : `${r} · ${S.d}${S.preco ? ` · ${S.preco.toFixed(2)} €/${(S.un || "").toLowerCase()}` : " · sem preço"}`) : r + " (não existe)"; };
  function usedRefs(tipoMp) {
    const out = new Set(), add = v => { if (typeof v === "string" && v[0] !== "=" && okTipo(v, tipoMp)) out.add(v); };
    [CAT.valueset, P.vs].forEach(o => Object.values(o || {}).forEach(add));
    Model.eachMod(P, m => { Object.values(m.vs || {}).forEach(add); m.estrutura.forEach(o => add(o.mat)); Model.walk(m.root, n => (n.items || []).forEach(o => add(o.mat))); });
    (P.fav || []).forEach(add);
    return [...out].sort();
  }
  function refPicker(tipoMp, cur, first, onset, aria, rascunho=false) {
    const all = tipoMp === "PLACAS" ? Model.boardsAll() : Model.mpByTipo(tipoMp || "FERRAGENS");
    const list = tipoMp !== "PLACAS" && all.length <= 40 ? [...new Set([...all, ...usedRefs(tipoMp)])] : usedRefs(tipoMp);
    const opts = {...(first || {})}; list.forEach(r => { if (!(r in opts)) opts[r] = mpLine(r); });
    if (cur && !opts[cur]) opts[cur] = mpLine(cur);
    opts["?"] = "🔍 Procurar nas Matérias-Primas…";
    const sb = h("select", {"aria-label": aria || "Referência"}, ...Object.entries(opts).map(([k, v]) => h("option", {value: k, selected: k === (cur || "") ? true : null}, v)));
    sb.addEventListener("change", () => {
      if (sb.value !== "?") return rascunho ? onset(sb.value) : change(() => onset(sb.value));
      sb.value = cur || "";
      searchMP(tipoMp, rascunho ? onset : r => change(() => { P.fav = P.fav || []; if (!P.fav.includes(r)) P.fav.push(r); onset(r); }));
    });
    return sb;
  }
  const mpDlg = h("dialog", {id: "mpdlg"}); document.body.append(mpDlg);
  const askDlg = h("dialog", {id: "askdlg"}); document.body.append(askDlg);
  // def = texto por defeito (pergunta com caixa de texto) ou null (só confirmar); cb recebe o texto, ou true
  // ---------- «Quer mudar também nas outras?» ----------
  // Ao trocar o material ou uma ferragem de uma peça, o resto do artigo que usava o mesmo fica para trás com
  // facilidade (outras portas, remates, laterais de acabamento; os outros pés ou puxadores). Aqui pergunta-se.
  function todasAsPecas(top) { // [{o, mod}] de todo o artigo: o próprio e os blocos dentro das zonas
    const out = [];
    Model.eachMod(P, (mm, t) => { if (t.id !== top.id) return; mm.estrutura.forEach(o => out.push({o, mod: mm})); Model.walk(mm.root, n => (n.items || []).forEach(o => out.push({o, mod: mm}))); });
    return out;
  }
  function perguntarOutras(titulo, texto, grupos, aplicar) {
    askDlg.innerHTML = "";
    const cbs = grupos.map(g => h("input", {type: "checkbox", checked: true}));
    askDlg.append(h("div", {class: "dbody"}, h("h3", {style: "margin:0 0 6px"}, titulo), h("p", {}, texto),
      ...grupos.map((g, i) => h("label", {class: "inc", style: "display:flex;gap:8px;padding:3px 0"}, cbs[i], `${g.nome} (${g.itens.length})`)),
      h("div", {class: "row wrap", style: "justify-content:flex-end;margin-top:12px"},
        h("button", {class: "btn small ghost", onclick: () => askDlg.close()}, "Não, só esta"),
        h("button", {class: "btn small primary", onclick: () => { askDlg.close(); const esc = grupos.filter((g, i) => cbs[i].checked).flatMap(g => g.itens); if (esc.length) change(() => esc.forEach(aplicar)); toast(`Mudado em mais ${esc.length} peça(s)`); }}, "Mudar também nas escolhidas"))));
    askDlg.showModal();
  }
  const agrupar = (lista, nomeDe) => { const g = {}; lista.forEach(x => { const n = nomeDe(x); (g[n] = g[n] || {nome: n, itens: []}).itens.push(x); }); return Object.values(g); };
  function sugerirMaterial(o, m, antes, depois, valor) {
    const top = modOf(topId(m.id)); if (!top) return;
    const outras = todasAsPecas(top).filter(x => { if (x.o === o) return false; const t2 = T[x.o.como] || T[x.o.tipo]; return t2 && t2.material && Model.matFor(P, x.mod, x.o, t2.material) === antes; });
    if (!outras.length) return;
    perguntarOutras("Mudar também nas outras peças?", `Trocou ${mpName(antes)} por ${mpName(depois)}. Neste artigo há mais peças com o material anterior:`,
      agrupar(outras, x => tName(x.o.tipo) + (x.o.como ? " → " + COMO_N[x.o.como].toLowerCase() : "")), x => { x.o.mat = valor || depois; });
  }
  function sugerirFerragem(o, m, tipoMp, nome, antes, depois) {
    const top = modOf(topId(m.id)); if (!top) return;
    const porId = new Map(todasAsPecas(top).map(x => [x.o.id, x])), vistos = new Set(), outras = [];
    for (const {L, top: t} of layouts) if (t.id === top.id) for (const p of L.parts) for (const x of p.hw || []) {
      if (x.ref !== antes || (tipoMp && x.tipo_mp !== tipoMp) || !porId.has(x.inst)) continue;
      const k = x.inst + "|" + x.grupo; if (vistos.has(k)) continue; vistos.add(k);
      outras.push({o: porId.get(x.inst).o, grupo: x.grupo, un: x.un});
    }
    if (!outras.length) return;
    perguntarOutras("Mudar também nas outras?", `Trocou «${nome}»: ${mpName(antes)} por ${mpName(depois)}. Neste artigo há mais peças com a ferragem anterior:`,
      agrupar(outras, x => tName(x.o.tipo)), x => {
        if (x.un) { const u = (x.o.un || []).find(z => z.id === x.un); if (u) u.ref = depois; }
        else { x.o.ferr = x.o.ferr || {}; (x.o.ferr[x.grupo] = x.o.ferr[x.grupo] || {}).ref = depois; }
      });
  }
  // pergunta com vários botões (cada um: [texto, função, classe])
  function escolher(msg, botoes, cancelar=true) {
    askDlg.innerHTML = "";
    askDlg.append(h("div", {class: "dbody"}, h("p", {}, msg), h("div", {class: "row wrap", style: "justify-content:flex-end;margin-top:12px"},
      cancelar && h("button", {class: "btn small ghost", onclick: () => askDlg.close()}, "Cancelar"),
      ...botoes.map(([txt, fn, cls]) => h("button", {class: "btn small " + (cls || ""), onclick: () => { askDlg.close(); fn(); }}, txt)))));
    askDlg.showModal();
  }
  function ask(msg, def, cb) {
    askDlg.innerHTML = "";
    const inp = def == null ? null : h("input", {type: "text", value: def, "aria-label": msg});
    const ok = () => { const v = inp ? inp.value : true; askDlg.close(); cb(v); };
    if (inp) inp.addEventListener("keydown", ev => { if (ev.key === "Enter") { ev.preventDefault(); ok(); } });
    askDlg.append(h("div", {class: "dbody"}, h("p", {}, msg), inp, h("div", {class: "row", style: "justify-content:flex-end;margin-top:12px"},
      h("button", {class: "btn small ghost", onclick: () => askDlg.close()}, "Cancelar"), h("button", {class: "btn small primary", onclick: ok}, inp ? "OK" : "Sim"))));
    askDlg.showModal(); if (inp) { inp.focus(); inp.select(); }
  }
  function searchMP(tipoMp, pick, semPlacas, pesquisa="") {
    mpDlg.innerHTML = "";
    const norm = semAcento;
    const inp = h("input", {type: "search", placeholder: semPlacas ? "ex.: pe nivelador · dobradica%35 · FER0105 · puxador" : "ex.: carvalho 19 · branco mdf · FER0105 · puxador", "aria-label": "Procurar nas Matérias-Primas"});
    inp.value=pesquisa;
    const allCb = h("input", {type: "checkbox"}), res = h("div", {class: "mpres"}), info = h("small", {class: "muted"});
    const run = () => {
      const toks = termos(inp.value);
      const pool = Object.keys(MP).filter(r => MP[r].fam !== "ORLA" && (allCb.checked || (okTipo(r, tipoMp) && !(semPlacas && MP[r].fam === "PLACAS"))));
      const hit = pool.filter(r => { const t = norm(`${r} ${MP[r].d} ${MP[r].tipo || ""} ${MP[r].fam || ""} ${MP[r].esp ? MP[r].esp + "MM" : ""}`); return toks.every(k => t.includes(k)); });
      res.innerHTML = ""; info.textContent = `${hit.length} de ${pool.length} referências` + (hit.length > 60 ? " · a mostrar as primeiras 60: escreva mais para afinar" : "");
      hit.slice(0, 60).forEach(r => res.append(h("button", {class: "mprow", onclick: () => { mpDlg.close(); pick(r); }}, h("b", {}, r), h("span", {}, MP[r].d),
        h("small", {}, (MP[r].tipo || MP[r].fam || "") + (cliente() ? "" : MP[r].preco ? ` · ${MP[r].preco.toFixed(2)} €/${(MP[r].un || "").toLowerCase()}` : " · sem preço")))));
      if (!hit.length) res.append(h("p", {class: "muted"}, "Nada encontrado. Experimente menos palavras ou ligue «todas as Matérias-Primas»."));
    };
    inp.addEventListener("input", run); allCb.addEventListener("change", run);
    inp.addEventListener("keydown", ev => { if (ev.key === "Enter") { const b = res.querySelector("button"); if (b) b.click(); } });
    mpDlg.append(h("div", {class: "dhead"}, h("h2", {}, "Procurar nas Matérias-Primas" + (tipoMp ? ` (${tipoMp === "PLACAS" ? "placas" : tipoMp.toLowerCase()})` : "")), h("button", {class: "hbtn", onclick: () => mpDlg.close()}, "Fechar")),
      h("div", {class: "dbody"}, inp, h("div", {class: "row wrap"}, h("label", {class: "inc"}, allCb, "procurar em todas as Matérias-Primas (não só neste tipo)"), info), res,
        h("p", {class: "muted"}, "Escreva várias palavras, por qualquer ordem, separadas por espaço ou por % (ex.: «branco 19» ou «pe%nivelador»). Procura na referência, na descrição, no tipo e na família.")));
    mpDlg.showModal(); run(); inp.focus();
  }
  // ValueSet: projeto (sem herança) ou artigo (herda do projeto)
  const vsShow = v => typeof v === "string" && v[0] === "=" ? "= " + (CAT.valueset_nomes[v.slice(1)] || v.slice(1)) : mpName(v);
  function vsEditor(obj, inheritFrom) {
    const wrap = h("div", {});
    for (const [k, n] of Object.entries(CAT.valueset_nomes)) {
      const tipoMp = CAT.valueset_tipos[k], cur = obj[k] || "";
      const first = inheritFrom ? {"": "herdar → " + vsShow(inheritFrom[k] || CAT.valueset[k])} : {};
      // ligação a outra chave do mesmo tipo (ex.: frentes = material do corpo)
      for (const [k2, n2] of Object.entries(CAT.valueset_nomes)) if (k2 !== k && CAT.valueset_tipos[k2] === tipoMp) first["=" + k2] = "= igual a «" + n2 + "»";
      wrap.append(field(n, refPicker(tipoMp, cur || (inheritFrom ? "" : CAT.valueset[k]), first, v => { if (v) obj[k] = v; else delete obj[k]; }, n)));
    }
    return wrap;
  }
  // janela do ValueSet: orçamento (esquerda) e artigo escolhido (direita)
  function showVS() {
    if (window.MARTELO_CFG?.editor) return window.MARTELO_CFG.editor(sel && Model.findMod(P, sel.mod)?.top);
    const M = $("#modal-body"), m = selMod(); M.innerHTML = "";
    $("#modal-title").textContent = "ValueSet: materiais e ferragens por defeito";
    M.append(h("p", {class: "muted"}, "Ordem de prioridade: peça → artigo → orçamento. «= igual a…» liga uma linha a outra (ex.: frentes iguais ao corpo). Cada lista mostra só o que este orçamento já usa; «🔍 Procurar nas Matérias-Primas…» encontra qualquer outra referência e junta-a à lista deste orçamento."));
    M.append(h("div", {class: "vs2"},
      h("div", {}, h("h4", {}, "Orçamento (todos os artigos)"), vsEditor(P.vs, null)),
      h("div", {}, h("h4", {}, m ? "Artigo: " + m.name : "Artigo"), m ? vsEditor(m.vs, P.vs) : h("p", {class: "muted"}, "Escolha um artigo no 3D para definir o ValueSet dele."))));
    ui.modalFn = showVS; $("#modal").showModal();
  }
  // janela «Peças do artigo»: liga/desliga cada peça da estrutura e escolhe a variante de orla
  // tipos de peça que cada posição aceita em vez do normal (o «Tipo de peça» do imos)
  const COMO = {lateral: ["portas", "costas"], costas: ["lateral", "portas"], portas: ["lateral", "costas"], teto: ["lateral", "costas","prateleira"], fundo: ["lateral", "costas","prateleira"]};
  const COMO_N = {prateleira:"Prateleira",lateral: "Lateral", costas: "Costas", portas: "Porta"};
  const SLOTS = [["lateral", {lado: "E"}, "Lateral esquerda"], ["lateral", {lado: "D"}, "Lateral direita"], ["teto", null, "Teto"], ["fundo", null, "Fundo"], ["costas", null, "Costas"],
    ["lateral_acab", {lado: "E"}, "Lateral de acabamento esq."], ["lateral_acab", {lado: "D"}, "Lateral de acabamento dir."],
    ["rodape", null, "Rodapé (placa)"], ["rodape_pvc", null, "Rodapé PVC"], ["pes", null, "Pés"], ["rodateto", null, "Rodateto"], ["remate_v", {lado: "E"}, "Remate vertical esq."], ["remate_v", {lado: "D"}, "Remate vertical dir."],
    ["guarnicao", {pos: "E"}, "Guarnição esq."], ["guarnicao", {pos: "D"}, "Guarnição dir."], ["guarnicao", {pos: "C"}, "Guarnição de cima"], ["guarnicao", {pos: "B"}, "Guarnição de baixo"],
    ["portas", null, "Portas de abrir"], ["portas_correr", null, "Portas de correr"], ["gavetas_ext", null, "Gavetas exteriores"]];
  // Variante da peça: as mesmas opções da Biblioteca de peças do Martelo (campo «vm» do catálogo). Uma variante pode mudar
  // a orla, um parâmetro (costas inset/onset, caixa da gaveta), ligar/desligar ferragens da regra e juntar uniões (pés, pendurais).
  function vmMatch(o, t, v) {
    if (String(o.orla || t.orla || "0000") !== v.orla) return false;
    for (const [k, x] of Object.entries(v.set || {})) if (o.p[k] !== x) return false;
    for (const g of v.off || []) if (!((o.ferr || {})[g] || {}).off) return false;
    for (const g of v.on || []) if (((o.ferr || {})[g] || {}).off) return false;
    const has = k => (o.un || []).some(u => u.k === k);
    for (const k of v.un || []) if (!has(k)) return false;
    for (const k of new Set(t.vm.flatMap(x => x.un || []))) if (has(k) && !(v.un || []).includes(k)) return false;
    return true;
  }
  function orlasInset(m){
    if(!m || !Model.podeAdaptar(m) || !m.estrutura.some(o=>o.tipo==="costas" && !o.como && o.p.tipo==="inset")) return [];
    const alvos={teto:"TETO_2100",lateral:"LATERAL_2111",fundo:"FUNDO_2200"};
    const ajustes=[];
    for(const o of m.estrutura){
      const t=T[o.tipo];
      if(!alvos[o.tipo] || o.como || o.cego || o.canto) continue;
      const atual=t.vm.find(v=>v.cod===o.vm);
      const orla=String(o.orla||atual?.orla||t.orla);
      if(orla[1]!=="0" || (o.vm && !/^(TETO|LATERAL|FUNDO)(_|\[)20/.test(o.vm))) continue;
      const pes=o.tipo==="fundo" && (/\+PES/.test(o.vm||"") || o.un?.some(u=>u.k==="pes"));
      const v=t.vm.find(x=>x.cod===alvos[o.tipo]+(pes?"+PES":""));
      if(v) ajustes.push({o,v});
    }
    return ajustes;
  }
  function aplicarOrlasInset(m,apenas=null){
    for(const {o,v} of orlasInset(m)) if(!apenas || o===apenas) vmApply(o,T[o.tipo],v);
  }
  function vmApply(o, t, v) {
    o.vm = v.cod;
    if (v.orla === String(t.orla)) delete o.orla; else o.orla = v.orla;
    Object.assign(o.p, v.set || {});
    o.ferr = o.ferr || {};
    for (const g of v.off || []) (o.ferr[g] = o.ferr[g] || {}).off = true;
    for (const g of v.on || []) if (o.ferr[g]) { delete o.ferr[g].off; if (!Object.keys(o.ferr[g]).length) delete o.ferr[g]; }
    const all = new Set(t.vm.flatMap(x => x.un || []));
    o.un = (o.un || []).filter(u => !all.has(u.k) || (v.un || []).includes(u.k));
    for (const k of v.un || []) if (!o.un.some(u => u.k === k)) o.un.push({id: Model.uid("u"), k});
  }
  function orlaSelect(o, t) {
    if (t.vm && t.vm.length && o.p) {
      let i = t.vm.findIndex(v => v.cod === o.vm && vmMatch(o, t, v)); if (i < 0) i = t.vm.findIndex(v => vmMatch(o, t, v));
      const opts = {};
      if (i < 0) opts[""] = `(à medida) [${String(o.orla || t.orla || "0000")}]`;
      t.vm.forEach((v, k) => { opts["v" + k] = v.n + (v.un || v.on && v.on.length || (v.set || {}).varao === "S" ? " (composta)" : ""); });
      const sv = selectBox(i < 0 ? "" : "v" + i, opts, x => { if (x) {
        vmApply(o,t,t.vm[+x.slice(1)]);
        if(t===T.costas && o.p.tipo==="inset") Model.eachMod(P,m=>{if(m.estrutura.includes(o)) aplicarOrlasInset(m);});
      } });
      sv.title = "As mesmas variantes da Biblioteca de peças do Martelo. Orlas [C1 C2 L1 L2]: 0 = sem orla, 1 = 0,4 mm, 2 = 1,0 mm"; sv.setAttribute("aria-label", "Variante da peça");
      return sv;
    }
    const cur = String(o.orla || t.orla || "0000"), opts = {};
    for (const c of [...new Set([...(t.variantes || []), String(t.orla || "0000"), cur])]) opts[c] = `[${c}]` + (c === String(t.orla) ? " normal" : "");
    const s = selectBox(cur, opts, v => { if (v === String(t.orla)) delete o.orla; else o.orla = v; });
    s.title = "Orlas [C1 C2 L1 L2]: 0 = sem orla, 1 = 0,4 mm, 2 = 1,0 mm"; s.setAttribute("aria-label", "Variante de orla");
    return s;
  }
  function slotsTable(m) {
    const wrap = h("div", {class: "slots"});
    wrap.append(cuboPecas(m));
    for (const [tipo, par, nome] of SLOTS) {
      if(remates.includes(tipo)) {wrap.append(linhaRemate(m,null,tipo));continue;}
      const t = T[tipo], o = m.estrutura.find(i => i.tipo === tipo && (!par || Object.entries(par).every(([k, v]) => i.p[k] === v)));
      const cb = h("input", {type: "checkbox", checked: o ? true : null, "aria-label": nome, onchange: () => {
        if (o) change(()=>retirarPeca(m,o));
        else if(!reporFrente(m,tipo)) { let r; change(() => { r = inserirPeca(m, tipo, par || {}); }); if (r.erro) toast(r.erro); }
      }});
      const tx = (o && o.como && T[o.como]) || t;
      const extra = !o ? h("span", {}) : tx.vm || tx.variantes ? orlaSelect(o, tx) : h("small", {class: "muted"}, o.tipo === "pes" ? `${Model.pesAlt(P, m, o)} mm` : o.p.alt != null ? `${o.p.alt} mm` : "");
      wrap.append(h("div", {class: "slot" + (o ? "" : " off"), title: t.ajuda || ""}, cb,
        h("b", {onclick: () => { if (o) { sel = {type: "peca", mod: m.id, inst: o.id}; render(); } else cb.click(); }}, nome, o && o.como ? h("small", {class: "muted"}, " → " + COMO_N[o.como].toLowerCase()) : null),
        extra, o ? h("button", {class: "x", title: "Abrir esta peça", onclick: () => { sel = {type: "peca", mod: m.id, inst: o.id}; render(); }}, "›") : h("span", {})));
    }
    return wrap;
  }
  function biggestLeaf(m) { const L = (layouts.find(l => l.m === m) || {}).L; return L && [...L.leaves].sort((a, b) => b.w * b.h - a.w * a.h)[0]; }

  // ---------- Caminho na árvore de zonas (como no imos): todos os níveis, cada um clicável ----------
  const DIRI = {v: "‖", h: "═", d: "⤢"}, DIRT = {v: "dividido na largura (esquerda → direita)", h: "dividido na altura (baixo → cima)", d: "dividido em profundidade (frente → trás)"};
  function pathIn(m, id) { // nós desde a raiz do artigo até ao nó «id»
    const out = [];
    (function rec(n, parent, index) { out.push({node: n, parent, index}); if (n.id === id) return true; for (let i = 0; n.kids && i < n.kids.length; i++) if (rec(n.kids[i], n, i)) return true; out.pop(); return false; })(m.root, null, 0);
    return out;
  }
  const selDoNo = (m, n) => n.kids ? {type: "grupo", mod: m.id, node: n.id} : n.sub ? {type: "module", mod: n.sub.id} : {type: "leaf", mod: m.id, leaf: n.id};
  function caminho(tg) {
    const cr = h("div", {class: "crumbs"}), go = s => () => { sel = s; render(); };
    cr.append(h("a", {onclick: go(null)}, "Projeto"));
    if (!sel) return cr;
    const chain = []; let f = Model.findMod(P, sel.mod);
    while (f) { chain.unshift(f); f = f.host ? Model.findMod(P, f.host.m.id) : null; } // do artigo do projeto até ao bloco escolhido
    chain.forEach((c, k) => {
      const a = c.m, next = chain[k + 1];
      cr.append(" › ", h("a", {class: "art", title: k ? "Bloco dentro de uma zona" : "Artigo", onclick: go({type: "module", mod: a.id})}, (k ? "▣ " : "") + a.name));
      const alvo = next ? next.host.node.id : sel.type === "leaf" || sel.type === "item" ? sel.leaf : sel.type === "grupo" || sel.type === "sep" ? sel.node : null;
      if (!alvo) return;
      for (const st of pathIn(a, alvo)) {
        const n = st.node;
        if (st.parent) cr.append(" › ", h("a", {title: n.kids ? "Esta zona está dividida: abre o grupo" : n.sub ? "Zona com um bloco lá dentro" : "Zona", onclick: go(selDoNo(a, n))}, `zona ${st.index + 1}/${st.parent.kids.length}`));
        else if (!n.kids && !n.sub) cr.append(" › ", h("a", {onclick: go(selDoNo(a, n))}, "zona"));
        if (n.kids) cr.append(" › ", h("a", {class: "cgr", title: `Grupo de ${n.kids.length} zonas, ${DIRT[n.dir]}: abre o divisor`, onclick: go({type: "grupo", mod: a.id, node: n.id})}, `${DIRI[n.dir]} ${Model.divExpr(n)}`));
      }
    });
    if (tg) cr.append(" › ", h("span", {}, tName(tg.tipo)));
    if (cr.lastElementChild) cr.lastElementChild.classList.add("aqui");
    return cr;
  }
  // divisor em ângulo (como o «Tipo de definição: Ângulo» da divisão linear do imos): o campo do ângulo de um grupo horizontal
  const ANG_TIP = "Inclina o divisor na largura, em graus (de −60 a 60). Positivo = desce para a direita; negativo = desce para a esquerda; 0 ou vazio = direito. Só a zona de baixo é cortada pelo divisor; a aresta em ângulo entra no corte sutado da CNC de 5 eixos. A zona de cima continua com o chão direito";
  function campoAngulo(node, rotulo) {
    const iA = num(node.ang || 0, v => { v = clamp(Math.round((v || 0) * 10) / 10, -60, 60); if (v) node.ang = v; else delete node.ang; }, {allowEmpty: true, step: 1});
    iA.title = ANG_TIP;
    return field(rotulo, iA, node.ang ? "em ângulo · corta a zona de baixo" : "0 = direito");
  }
  // Recuos da zona (os «recuos de zona» do imos): a zona fica mais pequena do lado indicado e o resto não muda.
  // Não é mover: o lado oposto fica onde está. Guardam-se em node.rec (mm; negativo recua, positivo aumenta para fora).
  function recuosZona(box, node) {
    const rec = node.rec || {};
    const cp = (k, nome, lado) => {
      const i = num(rec[k] || 0, v => { v = clamp(Math.round(v || 0), -3000, 3000); const r = {...(node.rec || {})}; if (v) r[k] = v; else delete r[k]; if (Object.keys(r).length) node.rec = r; else delete node.rec; }, {allowEmpty: true, step: 10});
      i.title = `Recuo da zona ${lado}, em mm (de −3000 a 3000). Negativo recua: −50 = a zona fica 50 mm mais pequena desse lado (igual a uma divisão virtual com 50 mm vazios). Positivo aumenta: +50 = a zona cresce 50 mm para fora desse lado. O lado oposto não mexe. 0 ou vazio = sem recuo. Ao crescer, as zonas vizinhas e as peças à volta não são encurtadas: se a zona entrar numa peça, é preciso acertá-la à mão`;
      return field(nome, i, "mm · − recua · + aumenta");
    };
    box.append(h("h4", {}, "Recuos da zona"),
      h("div", {class: "grid2"}, cp("x0", "Esquerda", "do lado esquerdo"), cp("x1", "Direita", "do lado direito")),
      h("div", {class: "grid2"}, cp("y1", "Cima", "em cima"), cp("y0", "Baixo", "em baixo")),
      h("div", {class: "grid2"}, cp("z1", "Frente", "à frente"), cp("z0", "Trás", "atrás")),
      h("p", {class: "note"}, "Negativo recua, positivo aumenta (ex.: Direita −50 = 50 mm mais estreita; Direita +50 = 50 mm mais larga, para fora; Cima −50 = o cimo desce 50 e o fundo fica). O que está dentro acompanha; as zonas vizinhas e as peças à volta não mudam (ao crescer, a zona pode entrar numa peça vizinha). É diferente de «Mover o módulo», que só muda a posição sem mudar as medidas."));
    if (node.rec) box.append(h("div", {class: "row"}, btn("Repor recuos", () => change(() => { delete node.rec; }), "ghost", "Tira os seis recuos: a zona volta ao tamanho que tinha")));
  }
  // painel de um grupo de zonas: o divisor, as medidas de cada zona e a entrada em cada uma
  function grupoPanel(box, m, L) {
    const f = Model.findNode(m, sel.node), node = f.node, info = L.nodes[node.id], DIRN = {v: "largura", h: "altura", d: "profundidade"}; if (!info) return;
    const r = info.r, n = node.kids.length;
    box.append(h("h3", {}, "Grupo de zonas"), h("p", {class: "muted"}, `A × L × P: ${dims3(r)} mm · ${n} zonas, ${DIRT[node.dir]}`));
    box.append(field(`Divisão linear (${DIRN[node.dir]})`, txt(Model.divExpr(node), v => { if (single(v)) joinNow(m, node); else if (!Model.redivide(m, node.id, v)) toast("Divisão inválida. Exemplos: 1:1 · 500mm:1 · 1:2:1 · 1 = voltar a uma só zona"); }),
      "1 = parte do espaço que sobra · mm = medida fixa · 0 = encostado · só «1» = desfazer a divisão"));
    box.append(field("Tipo de divisor", selectBox(node.virt ? "virt" : node.dir === "h" && PT_H.includes(node.pt) ? node.pt : "fixa", DIVT[node.dir], v => { node.virt = v === "virt"; if (PT_H.includes(v)) node.pt = v; else delete node.pt; })));
    if (node.dir === "h") box.append(campoAngulo(node, "Ângulo do divisor (°)"));
    box.append(h("h4", {}, "Zonas deste grupo"));
    node.kids.forEach((k, i) => {
      const zero = node.sizes[i] && node.sizes[i] < 0.5, que = k.kids ? `dividida (${DIRI[k.dir]} ${Model.divExpr(k)})` : k.sub ? `bloco «${k.sub.name}»` : (k.items || []).length ? `${k.items.length} peça(s)` : "vazia";
      box.append(h("div", {class: "frow"}, h("div", {class: "fn"}, h("b", {}, `Zona ${i + 1}`), h("small", {}, zero ? "encostada (0)" : que)),
        zero ? h("span", {}) : num(info.sizes[i], v => setKidSize(m, node, i, v)),
        zero ? h("span", {}) : btn("Abrir ›", () => { sel = selDoNo(m, k); render(); }, "ghost")));
    });
    box.append(h("div", {class: "row wrap"}, btn("Zonas iguais", () => change(() => { node.sizes = node.sizes.map(() => null); node.ratio = node.sizes.map(() => 1); }), "ghost"),
      btn(`Copiar o grupo (${n} zonas)`, () => copyZone(m, node.id), "ghost"), btn(`Juntar as ${n} zonas numa só`, () => joinZones(m, node), "danger")));
    recuosZona(box, node);
    if (f.parent) box.append(h("div", {class: "row"}, btn("‹ Subir um nível", () => { sel = {type: "grupo", mod: m.id, node: f.parent.id}; render(); }, "ghost")));
    box.append(h("p", {class: "muted"}, "O caminho em cima mostra todos os níveis: clique em qualquer um para lá ir."));
  }

  function portasAntes(){
    const lista=[];
    for(const {m,L} of layouts) {
      const o=m.estrutura.find(i=>i.tipo==="portas" && !i.como && !i.cego);
      if(o && +o.p.n===1 && Model.podeAdaptar(m) && L.parts.filter(p=>p.inst===o.id && p.role==="door").length===1)
        lista.push({m,o,w:m.w});
    }
    return lista;
  }
  function confirmarLarguras(antes){
    const perguntas=[];
    for(const {m,o,w} of antes) {
      if(m.w<=w || !m.estrutura.includes(o)) continue;
      const atual=layouts.find(l=>l.m===m);
      if(!atual) continue;
      const folhas=atual.L.parts.filter(p=>p.inst===o.id && p.role==="door");
      const auto=o.folhasAuto && m.adaptarVao;
      if(!folhas.length || (folhas.length>1 && !auto)) continue;
      const largura=folhas.reduce((s,p)=>s+p.w,0)+(folhas.length-1)*2*(+o.p.fl||0);
      if(largura<=610+1e-7) continue;
      if(auto) { delete o.folhasAuto; o.p.n=1; }
      perguntas.push({m,o,largura,auto});
    }
    if(!perguntas.length) return;
    if(perguntas.some(q=>q.auto)) {save(); render();}
    function seguinte(){
      if(askDlg.open) {askDlg.addEventListener("close",seguinte,{once:true});return;}
      const {m,o,largura}=perguntas.shift();
      const n=Math.min(8,Math.ceil((largura+2*(+o.p.fl||0))/(610+2*(+o.p.fl||0))));
      escolher(m.name+" · A folha teria "+(+largura.toFixed(2))+" mm, acima de 610 mm. Pretende dividir a frente? O interior mantém-se.",[
        ["Mudar para "+n+" portas",()=>change(()=>{o.p.n=n;o.p.dist="iguais";}),"primary"],
        ["Manter 1 porta",()=>{},"ghost"]
      ],false);
      if(perguntas.length) askDlg.addEventListener("close",seguinte,{once:true});
    }
    seguinte();
  }

  // Acessórios antigos contam do topo. A numeração visível começa em baixo.
  function perdeAcessorio(o,n){
    return (o.acess||[]).some(a=>+a.gav>0 && +o.p.n+1-Number(a.gav)>n);
  }
  function ajustarGavetas(o,n){
    const antigo=+o.p.n;
    for(const a of o.acess||[]) if(+a.gav>0) a.gav=+a.gav+n-antigo;
    o.p.n=n;
    if(o.distribGav) o.distribGav.expr=Array(n).fill("1").join(":");
    for(const mapa of [o.alturas,o.gadj,o.caixas,o.opcoesGaveta])
      for(const i of Object.keys(mapa||{})) if(+i>=n) delete mapa[i];
  }
  const nomesFrente=["Sem frente neste nível","Portas de abrir","Gavetas exteriores","Portas e gavetas"];
  function painelFrente(m,L){
    if(!Model.frenteSeparavel(m)) return [];
    const atual=Model.modoFrente(m);
    const guardadas=Model.guardadas(m).map(r=>T[r.peca.tipo].n);
    const medida=r=>[r.h,r.w,r.d].map(v=>+v.toFixed(2)).join(" × ")+" mm";
    const previa=h("div",{});
    const seletor=h("select",{"aria-label":"Frente do módulo"},
      ...nomesFrente.map((nome,i)=>h("option",{value:i,selected:i===atual},nome)));
    seletor.onchange=()=>{
      previa.replaceChildren();
      const modo=+seletor.value;
      if(modo===atual) return;
      const plano=Model.preverFrente(P,m,modo);
      const cancelar=btn("Cancelar",()=>{seletor.value=String(atual);previa.replaceChildren();},"ghost");
      if(plano.erro) return previa.append(h("p",{class:"note"},plano.erro),cancelar);
      previa.append(h("p",{class:"note"},"Após a troca · "+plano.portas+" porta(s) · "+plano.gavetas+" gaveta(s) exteriores. Interior útil (A × L × P) "+medida(plano.rect)+". Só as frentes ativas entram no custeio."),
        h("div",{class:"row"},btn("Aplicar frente",()=>change(()=>Model.trocarFrente(m,modo)),"primary"),cancelar));
    };
    return [field("Frente do módulo",seletor,"Interior útil (A × L × P) "+medida(L.rect)),
      ...(guardadas.length?[h("small",{},"Guardado para repor · "+guardadas.join(" · "))]:[]),previa];
  }
  function retirarPeca(m,o){
    const bit=o.tipo==="portas"?1:o.tipo==="gavetas_ext"?2:0;
    if(bit && Model.frenteSeparavel(m)) Model.trocarFrente(m,Model.modoFrente(m)&~bit);
    else m.estrutura=m.estrutura.filter(i=>i!==o);
  }
  function reporFrente(m,tipo){
    if(!m || !Model.guardadas(m).some(r=>r.peca.tipo===tipo) || !Model.frenteSeparavel(m)) return false;
    const modo=Model.modoFrente(m)|(tipo==="portas"?1:2);
    const plano=Model.preverFrente(P,m,modo);
    if(plano.erro) {render();toast(plano.erro);return true;}
    change(()=>Model.trocarFrente(m,modo));
    return true;
  }

  function opcoesRapidas(m,L){
    if(!Model.podeAdaptar(m) || m.maquina) return [];
    const porta=m.estrutura.find(o=>o.tipo==="portas"), gav=m.estrutura.find(o=>o.tipo==="gavetas_ext");
    if(porta?.como || gav?.como) return [];
    const grid=h("div",{class:"grid2"});
    const abrir=o=>{sel={type:"peca",mod:m.id,inst:o.id};render();};
    function alturaBloco(o,n){
      const altas=Array.from({length:n},(_,i)=>+(o?.alturas?.[i]??o?.p.alt??T.gavetas_ext.params.alt.def));
      const soma=altas.reduce((s,v)=>s+v,0);
      return altas.includes(0)?Math.max(soma,L.alturaGavetas):soma;
    }
    function quantidade(tipo,o,nome){
      const portas=tipo==="portas", atual=+(o?.p.n||0);
      const porVao=portas && o?.p.dist==="vao" && L.tops.length>1;
      const input=h("select",{"aria-label":"Opções rápidas · "+nome},
        ...Array.from({length:T[tipo].params.n.max+1},(_,n)=>h("option",{value:n,selected:n===atual&&!porVao},n?String(n):"Sem")),
        porVao?h("option",{value:"vao",selected:true},"Por vão"):false);
      input.onchange=()=>{
        const n=+input.value;
        input.value=porVao?"vao":String(atual);
        if(!Number.isInteger(n)) return;
        if(!n) return escolher("Retirar "+nome.toLowerCase()+" deste módulo? O interior mantém-se.",[
          ["Retirar",()=>change(()=>retirarPeca(m,o)),"primary"]]);
        const novaFrente=()=>{
          if(Model.frenteSeparavel(m)){
            const plano=Model.preverFrente(P,m,Model.modoFrente(m)|(portas?1:2),{tipo,n});
            if(plano.erro) return toast(plano.erro);
          }
          change(()=>inserirPeca(m,tipo,{n}));
        };
        const anterior=!o && Model.guardadas(m).find(r=>r.peca.tipo===tipo)?.peca;
        if(anterior && Model.frenteSeparavel(m)){
          if(+anterior.p.n===n) return reporFrente(m,tipo);
          return escolher("Há uma frente guardada com "+anterior.p.n+" peça(s). Pode repor os ajustes e depois mudar a quantidade ou criar uma frente nova com "+n+" peça(s).",[
            ["Repor ajustes",()=>reporFrente(m,tipo),"primary"],
            ["Substituir por nova",novaFrente,"ghost"]]);
        }
        if(portas && !o && gav && (gav.distribGav || alturaBloco(gav,+gav.p.n)>=L.alturaGavetas))
          return toast("Reserve altura para as portas antes de as inserir.");
        if(!portas && !o?.distribGav && alturaBloco(o,n)+(porta?1:0)>L.alturaGavetas)
          return toast("Sem altura disponível. Ajuste as alturas das gavetas ou reserve uma zona.");
        if(!portas && o && perdeAcessorio(o,n))
          return toast("Mude primeiro os acessórios das gavetas que pretende retirar.");
        if(!o) return novaFrente();
        const aplicar=()=>change(()=>{
          if(portas) {delete o.folhasAuto;o.p.n=n;o.p.dist="iguais";}
          else ajustarGavetas(o,n);
        });
        if(!portas && o && (n<atual || (o.distribGav && o.distribGav.expr!==Array(atual).fill("1").join(":"))))
          return escolher("Alterar para "+n+" gaveta(s)? Mantêm-se as inferiores. Os ajustes das retiradas perdem-se."+(o.distribGav?" A divisão passa a igual.":""),[["Aplicar",aplicar,"primary"]]);
        aplicar();
      };
      grid.append(field(nome,input));
    }
    quantidade("portas",porta,"Portas de abrir");
    quantidade("gavetas_ext",gav,"Gavetas exteriores");
    const acoes=h("div",{class:"row wrap"});
    if(porta) acoes.append(btn("Editar portas",()=>abrir(porta),"ghost"));
    if(gav) acoes.append(btn("Editar gavetas",()=>abrir(gav),"ghost"));
    for(const [indice,lf] of L.leaves.entries()){
      const node=lf.node;
      const internas=node.items.filter(i=>i.tipo==="gaveta_int").sort((a,b)=>a.y-b.y);
      if(!internas.length) continue;
      const nome="Gavetas interiores"+(L.leaves.length>1?" · zona "+(indice+1):"");
      if(node.distribGav && node.items.every(i=>["gaveta_int","led"].includes(i.tipo))){
        const input=h("select",{"aria-label":"Opções rápidas · "+nome},
          ...Array.from({length:Math.max(8,internas.length)},(_,i)=>h("option",{value:i+1,selected:i+1===internas.length},String(i+1))));
        input.onchange=()=>{
          const n=+input.value;
          input.value=String(internas.length);
          const novo={...node.distribGav,expr:Array(n).fill("1").join(":")};
          const plano=Model.planoGavetas(novo,lf.h,n);
          if(plano.erro || plano.filas.some(f=>f.h<70)) return toast("Sem altura para esta distribuição.");
          const aplicar=()=>change(()=>{
            const retiradas=internas.slice(n);
            node.items=node.items.filter(i=>!retiradas.includes(i));
            let ultima=internas[internas.length-1];
            for(let i=internas.length;i<n;i++){
              const it=Model.item("gaveta_int",ultima.y+Model.itemH(ultima)+4);
              it.p.caixa=internas[0].p.caixa;
              node.items.push(it);
              ultima=it;
            }
            node.distribGav=novo;
          });
          if(n<internas.length || node.distribGav.expr!==Array(internas.length).fill("1").join(":"))
            escolher("Repartir a zona em "+n+" gavetas iguais?"+(n<internas.length?" As gavetas de cima e os respetivos acessórios serão retirados.":""),[["Aplicar",aplicar,"primary"]]);
          else aplicar();
        };
        grid.append(field(nome,input));
      }
      acoes.append(btn(nome+" · "+internas.length,()=>{
        sel={type:"item",mod:m.id,leaf:lf.id,item:internas[0].id};render();
      },"ghost"));
    }
    const unica=porta && L.parts.filter(p=>p.inst===porta.id && p.role==="door").length===1;
    return [h("h4",{},"Opções rápidas"),...painelFrente(m,L),grid,
      ...(unica?[field("Lado das dobradiças",seg(porta.p.dob,T.portas.params.dob.op,v=>porta.p.dob=v))]:[]),acoes];
  }

  function botoesFichas(box,m,tipo){
    if(!window.MARTELO_CFG?.abrirFicha) return;
    const top=Model.findMod(P,m.id).top;
    const fl=layouts.filter(l=>l.top===top);
    const botoes=[];
    const editar=f=>{
      if(f.tipo==="gavetas_ext"){
        const o=Model.findInst(modOf(f.mod),f.inst);
        paineisGavetas.set(o,{[f.gav]:true}); ui.gavTodas=false;
      }
      sel={...f.sel,key:f.key}; render(); $("#inspector").scrollTop=0;
    };
    if(tipo!=="led" && fl.some(l=>l.L.problemasGavetas.length || l.L.parts.some(p=>p.slide && ["gavetas_ext","gaveta_int"].includes(p.tipo))))
      botoes.push(btn("Ficha de gavetas",()=>MARTELO_CFG.abrirFicha(top,"gavetas",editar)));
    if((!tipo || tipo==="led") && fl.some(l=>l.L.parts.some(p=>p.tipo==="led" && p.kind!=="none" && p.w>0 && p.h>0)))
      botoes.push(btn("Ficha LED",()=>MARTELO_CFG.abrirFicha(top,"led")));
    if(botoes.length) box.append(h("div",{class:"row wrap"},botoes));
  }

  function painelEncostos(box,m){
    if(ui.view!=="plan" || ui.isolate) return;
    const top=m && Model.findMod(P,m.id)?.top;
    const nomes={rodape:"Rodapé de placa",rodape_pvc:"Rodapé PVC/alumínio",rodateto:"Rodateto",remate_v:"Remate vertical",tampo:"Tampo de acabamento"};
    const medida=n=>Number(n.toFixed(2)).toLocaleString("pt-PT");
    const dimensoes=c=>{
      const dims=c.tipo==="remate_v"?[c.larg,c.comp]:[c.comp,c.larg];
      if(c.espessura) dims.push(c.espessura);
      return dims.map(medida).join(" × ")+" mm";
    };
    for(const g of encostos.grupos){
      if(top && !g.artigos.includes(top)) continue;
      const painel=h("div",{class:"note",style:"overflow-wrap:anywhere","data-encostos":g.artigos.length},
        h("b",{},"Encostados · "+g.artigos.map(a=>a.name).join(" + ")),
        h("p",{},"Proposta em planta · custeio por artigo sem alteração"));
      const superficie=g.cortes.filter(c=>c.tipo==="superficie");
      if(superficie.length){
        const area=superficie.reduce((s,c)=>s+c.comp*c.larg,0)/1e6;
        painel.append(h("b",{},"Tampo sobre os módulos · "+area.toLocaleString("pt-PT",{maximumFractionDigits:4})+" m²"),
          h("div",{},superficie.map(c=>dimensoes(c)).join(" + ")),
          h("small",{},"Área de referência sem balanço. Não somar aos tampos existentes."));
      }
      const pecas=g.cortes.filter(c=>c.tipo!=="superficie");
      const comuns=pecas.filter(c=>c.artigos.length>1);
      const mostrar=c=>h("div",{style:"margin:6px 0"},h("b",{},nomes[c.tipo]+" · "+dimensoes(c)),
        h("div",{},c.artigos.map(a=>a.name).join(" + ")+" · "+(c.ref||"sem referência")+
          (c.pos?" · "+T.rodape.params.pos.op[c.pos]:"")+(c.rodado?" · 90°":"")));
      if(comuns.length) painel.append(h("h4",{},"Peças contínuas"),...comuns.map(mostrar));
      const separadas=pecas.filter(c=>c.artigos.length===1);
      if(separadas.length) painel.append(h("details",{},h("summary",{},"Troços separados ("+separadas.length+")"),...separadas.map(mostrar)));
      if(g.alternativas.length) painel.append(h("details",{},h("summary",{},"Alternativa contínua entre os extremos"),
        h("p",{},"Conserva os recuos exteriores. Verificar laterais, juntas e comprimento de fornecimento. Fora dos totais."),
        ...g.alternativas.map(c=>h("div",{},mostrar(c),h("small",{},"Inclui "+medida(c.extra)+" mm nas juntas internas.")))));
      if(pecas.length && !comuns.length && !g.alternativas.length) painel.append(h("small",{},"Sem peças compatíveis para unir."));
      if(g.totais.length) painel.append(h("details",{},h("summary",{},"Totais da proposta por referência"),
        ...g.totais.map(t=>h("p",{},nomes[t.tipo]+" · "+(t.ref||"sem referência")+
          (t.area?"":" · "+medida(t.larg)+" mm")+(t.espessura?" · esp. "+medida(t.espessura)+" mm":"")+
          " · "+t.qt+" pç · "+t.valor.toLocaleString("pt-PT",{maximumFractionDigits:5})+(t.area?" m²":" m")))));
      for(const aviso of g.avisos) painel.append(h("p",{},aviso));
      box.append(painel);
    }
  }

  const editavelEmGrupo=m=>Model.frenteSeparavel(m) && !m.retorno;
  function editarConjunto(){
    const lista=P.modules.filter(editavelEmGrupo);
    const dlg=h("dialog",{"aria-label":"Editar módulos",style:"width:min(540px,94vw);max-height:85vh;overflow:auto;padding:20px;border:0;border-radius:12px"});
    const campos=[["h","Altura",150,3400],["d","Profundidade",150,1200],["elev","Elevação",0,2500]];
    const entradas=campos.map(([,nome,min,max])=>h("input",{type:"number",min,max,placeholder:"Manter","aria-label":nome}));
    const caixas=lista.map(m=>h("input",{type:"checkbox","aria-label":m.name}));
    const previa=h("div",{class:"note"}), aplicar=h('button',{class:'btn small primary'},'Aplicar ao desenho');
    function ler(){
      const valores=entradas.map(el=>el.value===""?null:el.valueAsNumber);
      const alvos=lista.filter((m,i)=>caixas[i].checked);
      aplicar.disabled=alvos.length<2 || valores.every(v=>v===null) || entradas.some(el=>!el.validity.valid);
      previa.replaceChildren(h("b",{},alvos.length+" selecionados · altura / profundidade / elevação (mm)"),
        ...alvos.map(m=>h("div",{},m.name+" · "+campos.map(([k])=>m[k]).join(" / ")+" → "+campos.map(([k],i)=>valores[i]??m[k]).join(" / "))));
      return {valores,alvos};
    }
    aplicar.addEventListener("click",()=>{
      const {valores,alvos}=ler();
      if(aplicar.disabled) return;
      dlg.close();
      change(()=>{for(const m of alvos) campos.forEach(([k],i)=>{if(valores[i]!==null)m[k]=valores[i];});});
    });
    dlg.append(h("h3",{},"Editar módulos"),h("p",{},"Escolha pelo menos dois módulos. Campos vazios mantêm a medida atual. Ctrl+Z desfaz o conjunto."),
      ...lista.map((m,i)=>h("label",{class:"row"},caixas[i],m.name+" · "+dims3(m))),
      h("div",{class:"grid3"},...campos.map(([,nome],i)=>field(nome,entradas[i]))),previa,
      h("div",{class:"row"},btn("Cancelar",()=>dlg.close()),aplicar));
    dlg.addEventListener("input",ler);dlg.onclose=()=>dlg.remove();document.body.append(dlg);ler();dlg.showModal();
  }
  function renderInspector() {
    const box = $("#inspector"); box.innerHTML = "";
    const m = selMod();
    const tg = target(sel);
    box.append(caminho(tg));
    if(m){
      const top=Model.findMod(P,m.id)?.top;
      if(top && !top.objeto && window.MARTELO_CFG?.conferirSelecionado)
        box.append(btn("Conferir peças",()=>window.MARTELO_CFG.conferirSelecionado(top),"ghost so-interno","Comparar o desenho com a simulação de "+top.name));
      const ajustes=orlasInset(m);
      if(ajustes.length) box.append(btn("Aplicar orlas da costa inset ("+ajustes.length+")",
        ()=>change(()=>aplicarOrlasInset(m)),"ghost",ajustes.map(x=>x.v.n).join(" · ")));
    }
    if(!sel || sel.type==="module") painelEncostos(box,m);

    if (!sel) {
      box.append(h("h3", {}, "Projeto"));
      if(P.modules.filter(editavelEmGrupo).length>=2)
        box.append(btn("Editar vários módulos",editarConjunto));
      box.append(field("Título", txt(P.title, v => P.title = v)), field("Cliente / obra", txt(P.client, v => P.client = v)));
      box.append(h("div", {class: "grid3"}, field("Parede (mm)", num(P.wall.len, v => P.wall.len = v)), field("Pé-direito", num(P.wall.h, v => P.wall.h = v)),
        field("Mostrar", selectBox(P.wall.show ? "1" : "", {"1": "Sim", "": "Não"}, v => P.wall.show = !!v))));
      box.append(h("div", {class: "row"}, btn("Ajustar larguras à parede", () => change(() => Model.fitWall(P))), btn("Encostar artigos", () => change(() => Model.repack(P)), "ghost")));
      box.append(h("h4", {}, "ValueSet do orçamento"), h("p", {class: "muted"}, "Materiais e ferragens por defeito. Mudam todos os artigos e peças que estão a «herdar». O botão «ValueSet» por cima do 3D mostra o do orçamento e o do artigo lado a lado."));
      box.append(noMartelo() ? btn("Editar materiais do orçamento", showVS, "primary") : vsEditor(P.vs, null));
      if (!noMartelo()) box.append(h("h4", {}, "Preço"));
      if (!noMartelo()) box.append(h("div", {class: "grid2"}, field("Margem %", num(P.margin, v => P.margin = v)), field("Ajuste manual €", num(P.adjust || 0, v => P.adjust = v), "desconto (−) ou extra (+)")));
      box.append(h("div", {class: "row"}, btn("Exportar JSON", exportJSON, "ghost"), btn("Importar JSON", importJSON, "ghost"), btn("Projeto de exemplo", () => { ask("Trocar o projeto atual pelo exemplo? (pode desfazer com Ctrl+Z)", null, () => change(() => { P = Model.newProject(); sel = null; })); }, "ghost")));
      return;
    }
    if (!m) return;
    const L = layouts.find(l => l.m === m).L;
    const modPrice = (costNow.perMod[m.id] || 0) * (1 + P.margin / 100);

    if (sel.type === "module") {
      const sub = isSub(m), host = sub && Model.findMod(P, m.id).host;
      box.append(h("div", {class: "insp-head"}, h("div", {class: "thumb", html: svgFront(m, 64, 56)}), h("div", {}, h("h3", {}, m.name), h("small", {}, `A × L × P: ${dims3(m)}` + (noMartelo() ? (sub ? "" : " · " + precoArtigo(m)) : " · " + eur(modPrice))))));
      box.append(field("Nome", txt(m.name, v => m.name = v)));
      if (m.mmod) box.append(h("p", {class: "note"}, `Módulo do Martelo «${m.mmod.nome}»: o desenho é aproximado. O custo vem do módulo da Biblioteca de Módulos, com as medidas deste bloco; as peças mudadas aqui não mudam o custo.`));
      if (sub) {
        // medidas da zona onde o módulo está: altura e largura mudam a divisão do artigo de fora; a profundidade pode ser só dele
        const cam = caminhoZona(host.m, host.node.id), gH = [...cam].reverse().find(c => c.parent.dir === "h"), gV = [...cam].reverse().find(c => c.parent.dir === "v");
        const campo = (rot, val, g, eixo) => g
          ? field(rot, num(val, v => setKidSize(host.m, g.parent, g.index, v)), "muda a zona")
          : field(rot, (() => { const i = num(val, () => {}); i.disabled = true; i.title = `A zona ocupa toda a ${eixo} de «${host.m.name}»: para a mudar, divida o artigo ou mude a medida dele`; return i; })(), "a do artigo");
        // Altura: com divisão horizontal por cima, muda essa divisão (como a largura). Sem ela, encurtar divide a zona
        // em «<A>mm:1» virtual: o módulo fica em baixo e por cima fica uma zona vazia (ou ao contrário, «Encostado: Em cima»).
        // Voltar à altura toda junta-as.
        const vazia = k => !k.kids && !k.sub && !(k.items || []).length;
        const parVazio = gH && gH.parent.virt && gH.parent.kids.length === 2 && vazia(gH.parent.kids[1 - gH.index]); // zona criada ao encurtar
        const alturaZona = () => {
          const i = num(m.h, v => {
            if (!(v > 0)) return;
            v = Math.round(v);
            if (gH) {
              const pai = gH.parent, outra = pai.kids[1 - gH.index], tot = (Model.layout(P, host.m).nodes[pai.id]?.sizes || []).reduce((a, b) => a + b, 0);
              if (parVazio && v >= tot - 0.5) { Model.mergeAt(host.m, pai.id, 0); return; }
              return setKidSize(host.m, pai, gH.index, v);
            }
            if (v > m.h + 0.5) return toast(`A altura máxima é a de «${host.m.name}» (${mm(m.h)} mm). Para subir, mude a altura dele.`);
            if (v >= m.h - 0.5) return;
            if (m.h - v < 60) return toast("Não cabe: a zona vazia por cima ficaria com menos de 60 mm");
            Model.divide(host.m, host.node.id, "h", v + "mm:1", true);
          });
          i.title = gH ? "Altura da zona deste módulo: muda a divisão do artigo de fora" : `Encurtar cria por cima uma zona vazia (virtual); o módulo fica em baixo. Máximo: a altura de «${host.m.name}»`;
          return field("Altura A", i, gH ? "muda a zona" : "a do artigo · pode encurtar");
        };
        // módulo encurtado: fica encostado em baixo (zona vazia por cima) ou em cima (zona vazia por baixo)
        const encosto = () => parVazio ? field("Encostado", seg(gH.index === 0 ? "B" : "C", {B: "Em baixo", C: "Em cima"}, v => {
          if ((v === "C") === (gH.index === 1)) return;
          const pai = gH.parent; pai.kids.reverse(); pai.sizes.reverse(); if (pai.ratio) pai.ratio.reverse();
        }), "Onde fica o módulo; a zona vazia fica do outro lado") : null;
        const iP = num(m.d, v => { if (v == null || !(v > 0) || v >= (m.dzona || m.d) - 0.5) { delete m.pd; delete m.pal; } else m.pd = clamp(Math.round(v), 100, 1200); }, {allowEmpty: true});
        iP.title = "Profundidade só deste módulo (menos fundo do que a zona). Vazio = a profundidade da zona";
        box.append(h("h4", {}, "Medidas desta zona"), h("div", {class: "grid3"}, alturaZona(), campo("Largura L", m.w, gV, "largura"), field("Profund. P", iP, m.pd ? `própria (zona: ${mm(m.dzona || m.d)})` : "a da zona")));
        if (parVazio) box.append(encosto());
        if (m.pd) box.append(field("Módulo menos fundo: fica encostado", seg(m.pal === "F" ? "F" : "T", {T: "Atrás (parede)", F: "À frente"}, v => { if (v === "F") m.pal = "F"; else delete m.pal; })),
          h("div", {class: "row"}, btn("Voltar à profundidade da zona", () => change(() => { delete m.pd; delete m.pal; }), "ghost")));
        // Mover o módulo inteiro (como o «deslocar zona» do imos): só muda a posição; as medidas, as peças e o custo ficam iguais.
        const mover = (k, tip) => { const i = num(m[k] || 0, v => { v = clamp(Math.round(v || 0), -3000, 3000); if (v) m[k] = v; else delete m[k]; }, {allowEmpty: true, step: 10}); i.title = tip; return i; };
        const dzZ = m.dzona || m.d, atras = (m.pal === "F" ? dzZ - m.d : 0) + (m.mvz || 0), frente = dzZ - m.d - atras;
        const onde = v => v > 0.5 ? `${mm(v)} mm para dentro` : v < -0.5 ? `${mm(-v)} mm para fora` : "à face";
        box.append(h("h4", {}, "Mover o módulo"), h("div", {class: "grid3"},
          field("Frente (+) / trás (−)", mover("mvz", "Desloca o módulo inteiro em profundidade, em mm, sem mudar as medidas: positivo = para a frente, negativo = para trás (parede). 0 ou vazio = no sítio"), "mm · profundidade"),
          field("Direita (+) / esquerda (−)", mover("mvx", "Desloca o módulo inteiro na largura, em mm, sem mudar as medidas nem a zona: positivo = para a direita, negativo = para a esquerda. 0 ou vazio = no sítio"), "mm · largura"),
          field("Cima (+) / baixo (−)", mover("mvy", "Desloca o módulo inteiro na vertical, em mm, sem mudar as medidas nem a zona: positivo = para cima, negativo = para baixo. 0 ou vazio = no sítio"), "mm · vertical")),
          h("p", {class: "note"}, `Atrás: ${onde(atras)} da zona · à frente: ${onde(frente)}.` + (m.mvx ? ` Largura: ${mm(Math.abs(m.mvx))} mm para a ${m.mvx > 0 ? "direita" : "esquerda"}.` : "") + (m.mvy ? ` Vertical: ${mm(Math.abs(m.mvy))} mm para ${m.mvy > 0 ? "cima" : "baixo"}.` : "") + " Só muda a posição: as peças e o preço ficam iguais."));
        if (m.mvx || m.mvz || m.mvy) box.append(h("div", {class: "row"}, btn("Repor a posição", () => change(() => { delete m.mvx; delete m.mvz; delete m.mvy; }), "ghost", "Tira o deslocamento: o módulo volta ao sítio da zona")));
        recuosZona(box, host.node);
      }
      if(m.lavandaria) {
        const nomes={barra:"Travessas Albeam · 2",suporte:"Suportes · 4",resguardo:m.lavandaria.partes?"Fundo de alumínio · 1":"Resguardo · 1",tanque:"Tanque (opcional) · 1"};
        if(m.lavandaria.partes) box.append(h("h3",{},"Lavandaria"),h("p",{class:"muted"},"Caixote da máquina: fundo de alumínio de proteção. A máquina é só desenho e não vai para o custeio."),
          field("Máquina no desenho",seg(m.maquina?"S":"N",{S:"Mostrar",N:"Esconder"},v=>{ if(v==="S") m.maquina=true; else delete m.maquina; })));
        else box.append(h("h3",{},"Lavandaria"),h("p",{class:"muted"},"Tanque só desenhado (sem recorte): entra no custeio apenas se escolher a referência. Barras Albeam pelo consumo ao metro, suportes à unidade. Resguardo pela largura do módulo."));
        for(const {id,opcoes,auto,ref} of Model.opcoesLavandaria(m,Model.findMod(P,m.id)?.top||m)) {
          const opts={"":auto?"Automático · "+mpName(auto):"Escolher referência…"};
          for(const x of opcoes) opts[x.ref]="P"+x.p+" · "+x.nome+" · "+x.ref;
          if(ref && !opts[ref]) opts[ref]=mpName(ref);
          box.append(field(nomes[id],selectBox(m.lavandaria[id],opts,v=>m.lavandaria[id]=v)),
            btnProcura("Procurar "+nomes[id].split(" ·")[0],r=>change(()=>m.lavandaria[id]=r)));
          if(!MP[ref]) box.append(h("small",{class:"conf"},id==="tanque"?"Sem referência: fica só no desenho, fora do custeio":"Falta referência válida para custeio"));
        }
      }
      if(m.canto) {
        const rem=m.estrutura.find(o=>o.canto);
        // coluna em dois caixotes: o lado e as larguras do artigo passam para os caixotes
        const caixotes=[]; Model.walk(m.root,n=>{ if(n.sub?.canto) caixotes.push(n.sub); });
        box.append(h("h4",{},"Canto cego · lado tapado visto de frente"),
          seg(m.canto.lado,{E:"Esquerdo",D:"Direito"},v=>{
            m.canto.lado=v;
            if(rem) rem.p.lado=v;
            for(const c of caixotes) { c.canto.lado=v; for(const lateral of c.estrutura.filter(o=>o.cego)) lateral.p.lado=v; }
            m.name=m.name.replace(/coluna de canto (esquerda|direita)$/,"coluna de canto "+(v==="E"?"esquerda":"direita"));
            for(const lateral of m.estrutura.filter(o=>o.cego)) lateral.p.lado=v;
            const porta=m.estrutura.find(o=>o.tipo==="portas");
            if(porta) porta.p.dob=v;
            if(/^Canto cego (esquerdo|direito)$/.test(m.name)) m.name="Canto cego "+(v==="E"?"esquerdo":"direito");
          }),h("div",{class:"grid2"},
            m.canto.painel
              ? field("Painel de canto (mm)",num(m.canto.largura,v=>{ m.canto.largura=Math.max(1,v); if(rem) rem.p.lr=m.canto.largura; for(const c of caixotes) c.canto.largura=m.canto.largura; }))
              : field("Zona cega incl. remate",num(m.canto.largura,v=>m.canto.largura=Math.max(1,v))),
            rem && !m.canto.painel && field("Remate (mm)",num(rem.p.lr,v=>rem.p.lr=Math.max(1,v))),
            caixotes.some(c=>c.canto.lateral) && field("Lateral de canto (mm)",num(caixotes.find(c=>c.canto.lateral).canto.lateral,v=>{ for(const c of caixotes) c.canto.lateral=Math.max(1,v); })),
            field("Reserva superior (mm)",num(m.canto.topo,v=>m.canto.topo=Math.max(0,v)))),
          h("p",{class:"muted"},"A porta e o remate cobrem os pés e a reserva superior. Ao inserir rodateto, vale a altura da peça."));
      }
      if(sub) {box.append(...opcoesRapidas(m,L));botoesFichas(box,m);}
      if (sub) box.append(h("p", {class: "note"}, `Está dentro de uma zona de «${host.m.name}»: a altura e a largura são as da zona (mudam com ela); a profundidade pode ser só deste módulo.`),
        h("div", {class: "row wrap"}, btn("Ir para a zona", () => { sel = {type: "leaf", mod: m.id, leaf: (biggestLeaf(m) || {}).id}; if (!sel.leaf) sel = {type: "module", mod: host.m.id}; render(); }, "ghost"), btn("Pôr solto no ambiente", () => extractSub(m), "ghost"), btn("Gravar na biblioteca", () => saveToLib(m)), btn("Tirar da zona", removeSel, "danger")));
      else {
        box.append(h("div", {class: "grid3"}, medida("Altura A", m, "h", v => m.h = clamp(v, 150, 3400)), medida("Largura L", m, "w", v => setWidth(m, v)), medida("Profund. P", m, "d", v => m.d = clamp(v, 150, 1200))));
        box.append(h("div", {class: "grid3"}, field("Quantidade", num(m.qty, v => m.qty = Math.max(1, Math.round(v)))), field("Elevação", num(m.elev, v => m.elev = clamp(v, 0, 2500)), "suspensos")));
        if (!m.mmod && !m.objeto && !m.canto) {
          const pf = Model.perfil(m), hs = (pf || []).map(q => q[1]);
          box.append(h("div", {class: "row wrap"}, btn("Forma do volume (sutado)…", () => formaVolume(m), pf ? "primary" : "ghost", "Roupeiro por baixo de escadas ou com o teto inclinado (de um lado ao outro, ou a descer para trás num sótão): desenhe a linha de cima do volume, vista de frente ou de lado. Parede de trás em ângulo ou canto chanfrado: desenhe a linha de trás, vista de cima"),
            pf ? h("small", {class: "muted"}, (m.contorno.vista === "cima" ? "Parede de trás em ângulo: profundidade de " : "Sutado" + (m.contorno.vista === "lado" ? " para trás" : "") + ": altura de ") + Math.round(Math.max(...hs)) + " a " + Math.round(Math.min(...hs)) + " mm") : null));
        }
        box.append(...opcoesRapidas(m,L));
        botoesFichas(box,m);
        // Mover o artigo sem arrastar: posição escrita, passos de 10 e 100 mm e encosto em L a outro artigo.
        const passo = (dx, dz) => btn((dx || dz) > 0 ? "+" + (dx || dz) : String(dx || dz), () => change(() => { m.x = Math.max(0, Math.round(m.x + dx)); m.z = Math.max(0, Math.round((m.z || 0) + dz)); }), "ghost");
        box.append(h("h4", {}, "Mover no chão"),
          h("div", {class: "grid3"}, field("Da esquerda", num(m.x, v => m.x = Math.max(0, Math.round(v))), "posição X"), field("Da parede", num(m.z || 0, v => m.z = Math.max(0, Math.round(v))), "para a frente")),
          h("div", {class: "row wrap"}, h("span", {class: "muted"}, "Esquerda / direita:"), passo(-100, 0), passo(-10, 0), passo(10, 0), passo(100, 0)),
          h("div", {class: "row wrap"}, h("span", {class: "muted"}, "Parede / frente:"), passo(0, -100), passo(0, -10), passo(0, 10), passo(0, 100)));
        const outros = P.modules.filter(o => o !== m && !(o.elev > 0));
        if (outros.length) {
          // encostar em L: este artigo (rodado) fica à frente de outro, alinhado pela ponta direita ou esquerda dele
          const alvo = outros.reduce((a, b) => Model.foot(b).w > Model.foot(a).w ? b : a);
          const emL = lado => change(() => { const f = Model.foot(m), g = Model.foot(alvo); m.x = Math.max(0, Math.round(lado === "D" ? g.x + g.w - f.w : g.x)); m.z = Math.max(0, Math.round(g.z + g.d)); });
          const aoLado = lado => change(() => { const f = Model.foot(m), g = Model.foot(alvo); m.x = Math.max(0, Math.round(lado === "D" ? g.x + g.w : g.x - f.w)); m.z = Math.round(g.z); });
          box.append(h("div", {class: "row wrap"}, h("span", {class: "muted"}, `Encostar a «${alvo.name}»:`),
            Object.assign(btn("Em L à direita", () => emL("D"), "ghost"), {title: "Põe este artigo à frente do outro, na ponta direita (rode-o primeiro 90°)"}),
            Object.assign(btn("Em L à esquerda", () => emL("E"), "ghost"), {title: "Põe este artigo à frente do outro, na ponta esquerda (rode-o primeiro 90°)"}),
            Object.assign(btn("Ao lado, à direita", () => aoLado("D"), "ghost"), {title: "Encosta este artigo ao lado direito do outro, na mesma parede"}),
            Object.assign(btn("Ao lado, à esquerda", () => aoLado("E"), "ghost"), {title: "Encosta este artigo ao lado esquerdo do outro, na mesma parede"})));
        }
        box.append(h("div", {class: "row wrap"}, btn(`⟳ Rodar 90° (${m.rot || 0}°)`, rotateSel, "ghost"), btn("Meter numa zona…", () => startPickZone(m), "ghost"), btn(ui.isolate === m.id ? "Mostrar todos" : "Isolar", () => toggleIsolate(m.id), "ghost"), btn("Gravar na biblioteca", () => saveToLib(m))),
          h("p", {class: "muted"}, "Para mover com o rato: clique no artigo para o escolher e arraste-o pelo chão (ou pela pega azul em baixo). Pegas vermelhas: medidas nos 6 lados · azul em cima: subir/descer. O íman encosta aos lados, à frente, atrás e por cima dos outros artigos (Alt = livre)."));
        if (window.MARTELO_CFG && MARTELO_CFG.descricaoAuto) { // dentro do Martelo: o texto que vai para a linha do item no orçamento
          let auto = ""; try { auto = MARTELO_CFG.descricaoAuto(m); } catch (e) { auto = String(m.name).toUpperCase(); }
          let agora = m.desc || auto; try { if (m.desc && MARTELO_CFG.descricaoMista) agora = MARTELO_CFG.descricaoMista(m); } catch (e) {}
          const ta = h("textarea", {class: "cmd", rows: Math.min(14, Math.max(4, agora.split("\n").length + 1)), "aria-label": "Descrição no orçamento"}); ta.value = agora;
          ta.addEventListener("change", () => change(() => { const v = ta.value.trim(); if (!v || v === auto) { delete m.desc; delete m.descAuto; } else { m.desc = v; m.descAuto = auto; } }));
          box.append(h("h4", {}, "Descrição no orçamento"), ta,
            h("p", {class: "muted"}, m.desc ? "Escrita à mão: o título e as linhas que mudou ficam. O que mudar depois no desenho (rodapé, rodateto, puxador, gavetas, varões…) entra ou sai sozinho nas linhas em que não mexeu, e vai para o item ao criar ou atualizar." : "Automática: segue o desenho (materiais, ferragens, gavetas, remates). Pode mudá-la aqui: a 1.ª linha é o título, as outras começam por «- »."));
          if (m.desc) box.append(h("div", {class: "row"}, btn("Voltar à automática", () => change(() => { delete m.desc; delete m.descAuto; }), "ghost")));
        }
      }
      // janela das peças da estrutura
      box.append(h("h4", {}, `Peças do artigo (${m.estrutura.length})`));
      if (!m.estrutura.length) box.append(h("p", {class: "muted"}, "Volume vazio. Ligue as peças uma a uma ou comece com a caixa completa:"),
        h("div", {class: "row"}, btn("Caixa completa", () => change(() => { m.estrutura = Model.caixa({}); })), btn("Caixa sem rodapé", () => change(() => { m.estrutura = Model.caixa({rod: 0}); }), "ghost")));
      if(Model.podeAdaptar(m)) {
        box.append(field("Adaptar o módulo ao vão",seg(m.adaptarVao?"S":"N",{S:"Automático",N:"Manual"},
          v=>Model.adaptarModelo(P,m,v==="S")),
          "Ajusta as portas iguais à largura e as posições interiores à altura. Uma edição manual fixa essa medida."));
        if(m.adaptarVao) {
          const porta=m.estrutura.find(o=>o.folhasAuto);
          if(porta) box.append(h("small",{},"Portas de abrir · "+porta.p.n+" · até 610 mm por folha"));
          for(const lf of L.leaves) if(lf.node.passoPrat)
            box.append(h("small",{},"Prateleiras · "+lf.node.items.length+" · intervalo de referência "+mm(lf.node.passoPrat)+" mm"));
        }
      }
      box.append(slotsTable(m));
      const slotTypes = new Set(SLOTS.map(x => x[0]));
      m.estrutura.filter(o => !slotTypes.has(o.tipo)).forEach(o => {
        const t = T[o.tipo], sum = o.tipo === "painel" ? `${t.params.orient.op[o.p.orient].split(" ")[0]} · ${o.p.dim_c} × ${o.p.dim_l}` : Object.entries(t.params || {}).map(([k, d]) => d.op ? d.op[o.p[k] ?? d.def] : `${o.p[k] ?? d.def ?? ""}`).join(" · ");
        box.append(h("div", {class: "inst", onclick: () => { sel = {type: "peca", mod: m.id, inst: o.id}; render(); }},
          h("span", {class: "ico", html: ICONS[o.tipo] || ""}), h("b", {}, t.n), h("small", {}, sum),
          h("button", {class: "x", title: "Tirar esta peça", onclick: ev => { ev.stopPropagation(); change(() => { m.estrutura = m.estrutura.filter(i => i !== o); }); }}, "×")));
      });
      box.append(h("div", {class: "chips"}, ...["painel", "recorte_pilar", "recorte_viga"].map(k => h("button", {class: "chip", title: T[k].ajuda, onclick: () => addStruct(m, k)}, "+ " + T[k].n))));
      box.append(h("h4", {}, "Interior"));
      const big = biggestLeaf(m);
      if (big) box.append(h("div", {class: "chips"},
        zoneChips.includes("varao_extraivel") && h("button",{class:"chip",onclick:()=>addItem("varao_extraivel",big.id)},"+ Varão extraível"), ...zoneChips.filter(k => T[k] && k!=="varao_extraivel").slice(0, 6).map(k => h("button", {class: "chip", title: "Na zona maior deste artigo: " + (T[k].ajuda || ""), onclick: () => addItem(k, big.id)}, "+ " + T[k].n)),
        h("button", {class: "chip", title: CORRER_AJUDA, onclick: () => addItem("gaveta_int", big.id, null, {caixa: "C", alt: 70})}, "+ Gaveta de correr"),
        h("button", {class: "chip", title: "Escolhe a zona maior deste artigo, para a dividir ou lhe pôr peças", onclick: () => { sel = {type: "leaf", mod: m.id, leaf: big.id}; render(); }}, "Abrir a zona ›")));
      box.append(h("div", {class: "row"}, h("span", {class: "muted"}, "Dividir em colunas:"), ...[1, 2, 3, 4].map(n => btn(String(n), () => change(() => {
        const items = Model.collectItems(m.root);
        m.root = n === 1 ? Model.leaf(items) : Model.cols(n, i => i === 0 ? items : []);
        const po = m.estrutura.find(i => i.tipo === "portas"); if (po && n > 1) po.p.dist = "vao";
      }), "ghost", n === 1 ? "Um só vão (tira as divisórias; as peças do interior ficam)" : `Divide o interior em ${n} colunas iguais, com divisórias`))));
      box.append(...painelInteriores());
      box.append(h("details", {class: "ptable"}, h("summary", {}, "ValueSet do artigo (materiais e ferragens)"), h("p", {class: "muted"}, "Vazio = herda do orçamento."), noMartelo() && !sub ? btn("Editar ou importar ValueSet", showVS, "primary") : null, vsEditor(m.vs, P.vs),
        field("Lacagem das frentes", selectBox(m.lacagem, Object.assign({"": "Sem lacagem"}, refOpts("LACAR"), ...Object.keys(MP).filter(r => /^ACB/.test(r)).map(r => ({[r]: mpName(r)}))), v => m.lacagem = v))));
      box.append(avulsasEditor(m));
      box.append(opsEditor(m, sub));
      { const dv = !sub && diversasEditor(m); if (dv) box.append(dv); }
      if (!sub && m.proposta3d) {
        box.append(h("h4",{},"Leitura IA · " + (m.proposta3d.divisoes || []).length + " divisões"),
          h("p",{class:"muted"},(m.duvidas3d || []).join(" · ")),
          btn(m.iaRevista ? "Revisto · voltar a verificar" : "Confirmar revisão da proposta",()=>change(()=>{m.iaRevista=!m.iaRevista;})));
      }
      if (!sub) box.append(h("div", {class: "row wrap"}, btn("Duplicar", duplicateSel), btn("Gravar na biblioteca", () => saveToLib(m)), btn("Espelhar", () => change(() => mirror(m)), "ghost"), btn("Remover", removeSel, "danger")));
      box.append(partsTable(L));
      return;
    }
    if (sel.type === "grupo") return grupoPanel(box, m, L);
    if (sel.type === "leaf") {
      const lf = leafById(sel.leaf); if (!lf) return;
      const f = Model.findNode(m, lf.id), par = f.parent, DIRN = {v: "largura", h: "altura", d: "profundidade"};
      box.append(h("h3", {}, "Zona"), h("p", {class: "muted"}, `A × L × P: ${dims3(lf)} mm (interior: HM × LM × PM)`));
      box.append(...painelInteriores());
      if (par) {
        box.append(h("div", {class: "row wrap"}, h("span", {class: "muted"}, par.dir === "d" ? "Zonas deste grupo (frente → trás):" : par.dir === "h" ? "Zonas deste grupo (baixo → cima):" : "Zonas deste grupo (esq. → dir.):"),
          ...par.kids.map((k, i) => par.sizes[i] && par.sizes[i] < 0.5 ? h("span", {class: "muted", title: "zona «0»: encostada"}, "0") : btn(String(i + 1), () => { const n = firstLeaf(k); sel = n.sub ? {type: "module", mod: n.sub.id} : {type: "leaf", mod: m.id, leaf: n.id}; render(); }, i === f.index ? "primary" : "ghost"))));
        box.append(field(`Divisão linear do grupo (${DIRN[par.dir]})`, txt(Model.divExpr(par), v => { if (single(v)) joinNow(m, par); else if (!Model.redivide(m, par.id, v)) toast("Divisão inválida. Exemplos: 1:1 · 500mm:1 · 1:2:1 · 1 = voltar a uma só zona"); }), (par.dir === "v" ? "da esquerda para a direita" : par.dir === "h" ? "de baixo para cima" : "da frente para trás") + " · «1» = voltar a uma só zona"));
        box.append(h("div", {class: "grid2"}, field(`${DIRN[par.dir][0].toUpperCase() + DIRN[par.dir].slice(1)} desta zona`, h("div", {class: "row"},
          num(par.dir === "v" ? lf.w : par.dir === "h" ? lf.h : lf.d, v => setKidSize(m, par, f.index, v)),
          btn(par.sizes[f.index] ? "Automática" : "é automática", () => change(() => { par.sizes[f.index] = null; }), "ghost"))),
          field("Divisor do grupo (tipo)", selectBox(par.virt ? "virt" : par.dir === "h" && PT_H.includes(par.pt) ? par.pt : "fixa", DIVT[par.dir], v => { par.virt = v === "virt"; if (PT_H.includes(v)) par.pt = v; else delete par.pt; }))));
        if (par.dir === "h") box.append(campoAngulo(par, "Ângulo do divisor do grupo (°)"));
        box.append(h("div", {class: "row wrap"}, btn("Abrir o grupo (divisor) ›", () => { sel = {type: "grupo", mod: m.id, node: par.id}; render(); }, "ghost"), btn(`Juntar as ${par.kids.length} zonas numa só`, () => joinZones(m, par), "ghost")));
      }
      // copiar e colar: esta zona ou um dos grupos a que pertence
      const chain = []; { let q = f; while (q && q.parent && chain.length < 3) { chain.push(q.parent); q = Model.findNode(m, q.parent.id); } }
      const cnt = n => { let c = 0; Model.walk(n, x => { if (!x.kids) c++; }); return c; };
      box.append(h("h4", {}, "Copiar e colar"), h("div", {class: "row wrap"}, btn("Copiar esta zona", () => copyZone(m, lf.id)),
        ...chain.map(g => btn(`Copiar o grupo de ${cnt(g)} zonas`, () => copyZone(m, g.id), "ghost")),
        ...blocosAVolta(m.id).map(b => btn(`Copiar o módulo inteiro «${b.sub.name}»`, () => copyZone(b.m, b.id), "ghost")),
        ui.clip ? btn(`Colar aqui (${ui.clip.n} zona${ui.clip.n > 1 ? "s" : ""})`, () => pasteZone(m, lf.id), "primary") : null),
        h("p", {class: "muted"}, ui.clip ? "Colar substitui o que está nesta zona e ajusta as medidas. Ctrl+C / Ctrl+V também funcionam." : "Copie uma zona (ou o grupo: a coluna toda com as prateleiras; ou o módulo inteiro, com portas e laterais) e cole noutra zona, deste ou de outro artigo. Ctrl+C / Ctrl+V."));
      recuosZona(box, lf.node);
      box.append(h("h4", {}, "Dividir esta zona"));
      const dv = ui.div, exprIn = h("input", {type: "text", value: dv.expr, "aria-label": "Divisão linear", placeholder: "1:1"});
      exprIn.addEventListener("input", () => { dv.expr = exprIn.value; });
      if (!DIVT[dv.dir][dv.tipo]) dv.tipo = "fixa";
      exprIn.addEventListener("keydown", ev => { if (ev.key === "Enter") divideLeaf(lf, dv.dir, dv.expr, dv.tipo, dv.ang); });
      const segUi = (val, opts, set) => h("div", {class: "seg"}, ...Object.entries(opts).map(([k, v]) => h("button", {class: String(val) === k ? "on" : "", onclick: () => { set(k); renderInspector(); }}, v)));
      box.append(field("Sentido", segUi(dv.dir, {v: "‖ Vertical", h: "═ Horizontal", d: "⤢ Profundidade"}, k => dv.dir = k)));
      const tipoSel = h("select", {"aria-label": "Tipo de divisor"}, ...Object.entries(DIVT[dv.dir]).map(([k, v]) => h("option", {value: k, selected: k === dv.tipo ? true : null}, v)));
      tipoSel.addEventListener("change", () => { dv.tipo = tipoSel.value; });
      box.append(field("Tipo de divisor", tipoSel));
      if (dv.dir === "h") { // divisor em ângulo: o «Dividir» aplica-o ao grupo criado
        const angIn = h("input", {type: "number", value: dv.ang || 0, step: 1, min: -60, max: 60, "aria-label": "Ângulo do divisor", title: ANG_TIP});
        angIn.addEventListener("input", () => { dv.ang = +angIn.value || 0; });
        box.append(field("Ângulo (°)", angIn, "0 = divisor direito · positivo desce para a direita, negativo para a esquerda"));
      }
      box.append(field("Divisão linear", h("div", {class: "row"}, exprIn, btn("Dividir", () => divideLeaf(lf, dv.dir, dv.expr, dv.tipo, dv.ang), "primary")), "1 = parte do espaço que sobra · mm = medida fixa · 0 = encostado desse lado, sem folga · só «1» = sem divisão" + (dv.dir === "d" ? " · em profundidade conta-se da frente («75mm:1» = recua 75 mm da frente)" : dv.dir === "h" ? " · de baixo para cima" : " · da esquerda para a direita")));
      box.append(h("div", {class: "chips"}, ...["1", "1:1", "1:1:1", "75mm:1"].map(x => h("button", {class: "chip", onclick: () => divideLeaf(lf, dv.dir, x, dv.tipo, dv.ang)}, x))));
      box.append(h("h4", {}, "Módulo nesta zona (do ambiente ou da biblioteca)"));
      const libOpts = {"": "escolher…"}; const makers = {};
      for (const o of P.modules) if (o.id !== topId(m.id)) libOpts["p:" + o.id] = `${o.name} (já está no ambiente: passa para aqui)`;
      for (const [k, t] of Object.entries(Model.TEMPLATES)) if (NA_BIBLIOTECA.includes(k)) { libOpts["t:" + k] = t.n; makers["t:" + k] = t.make; }
      for (const Lb of lib) { libOpts["l:" + Lb.id] = Lb.n + " (meu)"; makers["l:" + Lb.id] = () => Object.assign(clone(Lb.m), {libId: Lb.id}); }
      const ls = h("select", {"aria-label": "Módulo da biblioteca"}, ...Object.entries(libOpts).map(([k, v]) => h("option", {value: k}, v)));
      ls.addEventListener("change", () => { if (/^p:/.test(ls.value)) moveIntoZone(modOf(ls.value.slice(2)), lf); else if (ls.value) insertInZone(makers[ls.value](), lf); });
      box.append(ls, h("p", {class: "muted"}, "O módulo toma as medidas da zona (ex.: bloco de gavetas, bloco de 2 portas). Também pode arrastá-lo da Biblioteca para cima da zona, ou escolher um artigo do ambiente › «Meter numa zona…» e clicar aqui."));
      box.append(h("h4", {}, "Peças de estrutura nesta zona"), h("p", {class: "muted"}, isSub(m) && !f.parent ? `Esta zona é o bloco «${m.name}»: ligue ou desligue as peças dele.` : "Teto, fundo, laterais, costas, portas ou gavetas só para esta zona: ao ligar a primeira, a zona passa a ser um bloco com as suas próprias peças."), zoneSlots(m, f));
      box.append(h("h4", {}, "Peças nesta zona", h("button", {class: "cfg", title: "Escolher as peças que aparecem aqui", onclick: () => { ui.cfgChips = !ui.cfgChips; renderInspector(); }}, "⚙ configurar")));
      const its = [...lf.node.items].sort((a, b) => b.y - a.y);
      if (!its.length) box.append(h("p", {class: "muted"}, "Vazia. Arraste peças da aba «Peças» ou use os botões abaixo."));
      its.forEach(it => box.append(h("div", {class: "irow", onclick: () => { sel = {type: "item", mod: m.id, leaf: lf.id, item: it.id}; render(); }},
        h("span", {class: "ico", html: ICONS[it.tipo] || ""}), h("b", {}, tName(it.tipo)), h("small", {}, `a ${mm(it.y)} mm`),
        h("button", {class: "x", onclick: ev => { ev.stopPropagation(); change(() => { lf.node.items = lf.node.items.filter(i => i !== it); }); }}, "×"))));
      const inner = Object.entries(T).filter(([k,t]) => k!=="cesto" && t.cat === "interior");
      if (ui.cfgChips) box.append(h("div", {class: "cfgbox"}, h("p", {class: "muted"}, "Peças que aparecem como botão quando uma zona está escolhida:"),
        ...inner.map(([k, t]) => h("label", {class: "inc"}, h("input", {type: "checkbox", checked: zoneChips.includes(k) ? true : null, onchange: ev => { zoneChips = ev.target.checked ? [...zoneChips, k] : zoneChips.filter(x => x !== k); save(); renderInspector(); }}), t.n))));
      box.append(h("label", {class: "inc"}, h("input", {type: "checkbox", checked: ui.shelfSplit ? true : null, onchange: ev => { ui.shelfSplit = ev.target.checked; }}), "A prateleira amovível também divide a zona em duas (como a fixa e a divisória)"));
      box.append(h("div", {class: "chips"}, ...inner.filter(([k]) => zoneChips.includes(k)).map(([k, t]) => { const ft = fits(k, lf); return h("button", {class: "chip" + (ft.ok ? "" : " off"), title: ft.ok ? t.ajuda : ft.why, onclick: () => addItem(k, lf.id)}, "+ " + t.n); }),
        h("button", {class: "chip", title: CORRER_AJUDA, onclick: () => addItem("gaveta_int", lf.id, null, {caixa: "C", alt: 70})}, "+ Gaveta de correr")));
      box.append(h("div", {class: "row wrap"}, btn("Distribuir prateleiras por igual", () => change(() => {
        const sh = lf.node.items.filter(i => i.tipo === "prateleira").sort((a, b) => a.y - b.y), n = sh.length; sh.forEach((s, i) => s.y = snapY(lf.h * (i + 1) / (n + 1) - 9));
      }), "ghost"), btn("Esvaziar zona", removeSel, "danger")));
      return;
    }
    if (tg) inspectPiece(box, tg, m, L);
  }

  function distribuicaoGavetas(box,o,m,L,lf,n,frentes) {
    const ext=!lf, dono=ext?o:lf.node, d=dono.distribGav;
    const zona=ext?(d?.dentro?L.alturaInterior:L.alturaGavetas):lf.h;
    const iguais=Array(n).fill("1").join(":");
    if(!d) {
      box.append(btn("Adaptar ao vão",()=>{
        if(ext ? m.root.sub || m.root.dir || m.root.items?.length || m.estrutura.some(x=>/^portas/.test(x.tipo)||x.pratCorrer)
               : lf.node.items.some(x=>!["gaveta_int","led"].includes(x.tipo)))
          return toast("Reserve primeiro uma zona para as gavetas, sem outras peças.");
        const entre=ext?+o.p.fv||0:lf.node.folgaGavetas??4, lado=ext?+o.p.fl||0:3;
        const novo={expr:iguais,entre,topo:ext?entre/2:0,base:ext?entre/2:0,esq:lado,dir:lado,frente:ext?0:27,tras:0};
        const plano=Model.planoGavetas(novo,zona,n);
        if(plano.erro) return toast(plano.erro);
        change(()=>dono.distribGav=novo);
      },"primary","Distribuir e acompanhar as mudanças de altura do vão."));
      return;
    }
    const plano=Model.planoGavetas(d,zona,n);
    const divisao=txt(d.expr,v=>{
      const tentativa=Model.planoGavetas({...d,expr:v},zona,n);
      if(tentativa.erro) return toast(tentativa.erro);
      d.expr=v.trim();
    });
    divisao.setAttribute("aria-label","Distribuição das frentes");
    box.append(field("Divisão do topo para a base",divisao,"1:1:2 · 150mm:1:1 · 3*1. Para três frentes com folgas explícitas use 3mm:1:3mm:1:3mm:1:3mm."),
      h("div",{class:"row wrap"},btn("Repartir por igual",()=>change(()=>d.expr=iguais)),
        btn("Voltar às medidas manuais",()=>change(()=>delete dono.distribGav),"ghost","Recupera as alturas e posições anteriores.")));
    if(ext) box.append(field("Construção",selectBox(d.dentro?"I":"E",{E:"Por fora",I:"Por dentro"},v=>d.dentro=v==="I")));
    const grid=h("div",{class:"grid2"});
    const folga=(k,t)=>grid.append(field(t,num(d[k],v=>d[k]=Math.max(0,v),{min:0,step:0.5})));
    box.append(h("h4",{},"Folgas e recuos do conjunto (mm)"));
    if(plano.intercalada) box.append(h("small",{},"Folgas verticais na divisão, do topo para a base · "+plano.folgas.join(" / ")+" mm"));
    else { folga("topo","Em cima");folga("base","Em baixo");folga("entre","Entre frentes"); }
    folga("esq","Esquerda");folga("dir","Direita");folga("frente","Recuo frontal");folga("tras","Reserva atrás");
    box.append(grid,h("p",{class:"muted"},"Alturas finais do topo para a base · "+[...frentes].reverse().map(f=>+f.h.toFixed(2)).join(" / ")+" mm. As arestas de cada frente somam-se às folgas."));
    if(!ext && n<8) box.append(btn("Acrescentar gaveta e repartir",()=>{
      const novo={...d,expr:iguais+":1"};
      const teste=Model.planoGavetas(novo,zona,n+1);
      if(teste.erro || teste.filas.some(f=>f.h<70)) return toast("Sem altura para mais uma gaveta.");
      change(()=>{
        const primeira=lf.node.items.find(t=>t.tipo==="gaveta_int");
        const it=Model.item("gaveta_int",Math.max(...lf.node.items.filter(t=>t.tipo==="gaveta_int").map(t=>t.y+Model.itemH(t)))+4);
        it.p.caixa=primeira.p.caixa;
        lf.node.items.push(it);
        dono.distribGav=novo;
        sel={type:"item",mod:m.id,leaf:lf.id,item:it.id};
      });
    }));
  }

  const paineisGavetas=new WeakMap();
  function editorGavetas(box, o, m, L) {
    const ext = o.tipo === "gavetas_ext";
    const lf = ext ? null : leafById(sel.leaf);
    if (!ext && !lf) return;
    if(!ext) {
      const tem=o.un?.some(u=>u.k==="puxador");
      box.append(field("Puxador desta gaveta",selectBox(tem?"sim":"nao",{nao:"Não",sim:"Sim"},v=>{
        if(v==="sim" && !tem) (o.un ||= []).push(o.puxAnterior||{id:Model.uid("u"),k:"puxador"});
        if(v==="nao" && tem) {
          o.puxAnterior=o.un.find(u=>u.k==="puxador");
          o.un=o.un.filter(u=>u.k!=="puxador");
        }
        delete o.vm;
      })));
    }
    const internas = lf ? lf.node.items.filter(i=>i.tipo==="gaveta_int").sort((a,b)=>a.y-b.y) : [];
    if(lf?.node.distribGav) box.append(h("small",{},"Gaveta "+(internas.indexOf(o)+1)+" de "+internas.length+" · a primeira fica em baixo."));
    const n = ext ? Math.max(1,Math.min(8,Math.round(+o.p.n||1))) : internas.length;
    const zona = ext ? L.alturaGavetas : lf.h;
    const frentes = L.parts.filter(p=>ext ? p.inst===o.id && p.role==="front" :
      p.tipo==="gaveta_int" && p.leaf===lf.id).sort((a,b)=>a.y-b.y);
    const adapt=ext?o.distribGav:lf.node.distribGav;
    box.append(h("h4",{}, "Distribuição das gavetas"),
      h("p",{class:"muted"},n+" gaveta(s) · zona "+mm(ext && adapt?.dentro?L.alturaInterior:zona)+" mm"));
    distribuicaoGavetas(box,o,m,L,lf,n,frentes);
    if (ext) {
      if(!adapt)
      box.append(btn("Ocupar zona por igual",()=> {
        if (m.root.sub || m.root.dir || m.root.items?.length || m.estrutura.some(i=>/^portas/.test(i.tipo)))
          return toast("Há peças ou portas na zona. Divida o vão antes de ocupar toda a altura.");
        if (zona/n-(+o.p.fv||0)<70) return toast("Reduza o número de gavetas ou a folga.");
        change(()=>{ o.p.alt=0; delete o.alturas; });
      },"primary"),h("p",{class:"muted"},"De baixo para cima. Altura inclui a folga entre frentes. Use 0 para repartir o espaço restante. As arestas mantêm os ajustes."));
      box.append(h("p",{class:"muted"},"A gaveta 1 fica em baixo. Abra uma frente para alterar apenas essa gaveta."));
      if(!paineisGavetas.has(o)) paineisGavetas.set(o,{});
      const abertos=paineisGavetas.get(o);
      const escolhida=Number(/:f(\d+)$/.exec(sel.key||"")?.[1]??0);
      for (let i=n-1;i>=0;i--) {
        const grid=h("div",{class:"grid2"});
        const f=frentes.find(p=>p.gav===i);
        const ajuste=(k,label)=>field(label,num(o.gadj?.[i]?.[k]??0,v=>{
          ((o.gadj ||= {})[i] ||= {})[k]=v;
        },{step:0.5,min:-1000}));
        const nomeCaixa=Model.T.gavetas_ext.params.caixa.op[f?.caixa]||"";
        const resumo="Gaveta "+(i+1)+" · "+(f?+f.h.toFixed(2)+" mm · "+nomeCaixa:"Sem frente válida");
        const painel=h("details",{class:"ptable",open:abertos[i]??(i===escolhida)},h("summary",{},resumo),grid);
        painel.addEventListener("toggle",()=>{if(painel.isConnected) abertos[i]=painel.open;});
        box.append(painel);
        grid.append(h("div",{style:"grid-column:1/-1"},"Recobrimento adicional (mm) · negativo para recuar"),
          ajuste("y0","Em baixo"),ajuste("y1","Em cima"));
        grid.append(ajuste("x0","Esquerda"),ajuste("x1","Direita"));
        if(!adapt) grid.append(field("Gaveta "+(i+1)+" (mm)",num(o.alturas?.[i] ?? o.p.alt,v=>{
          (o.alturas ||= {})[i]=Math.max(0,v);
        },{min:0}), f ? "Frente "+Math.round(f.h)+" mm" : "Sem frente válida"));
        grid.append(field("Tipo da gaveta "+(i+1),selectBox(o.caixas?.[i]||"",{"":"Como o conjunto",N:"Madeira",F:"Madeira + frente interm.",M:"Lateral metálica",C:"De correr (frente + fundo)"},v=>{
          if(v) (o.caixas ||= {})[i]=v; else if(o.caixas) { delete o.caixas[i]; if(!Object.keys(o.caixas).length) delete o.caixas; }
        }),"De correr: só frente, fundo e corrediça"));
        const opt=o.opcoesGaveta?.[i]||{};
        const local=(k,v)=>{ ((o.opcoesGaveta ||= {})[i] ||= {})[k]=v; };
        grid.append(field("Puxador "+(i+1),selectBox(opt.pux||"",{"":"Como o conjunto",sim:"Sim",nao:"Não"},v=>local("pux",v))),
          field("Corrediça "+(i+1),refPicker("CORREDICAS",opt.guia||"",{"":"Como o conjunto"},v=>local("guia",v),"Corrediça da gaveta "+(i+1))));

      }
      if (!adapt && o.alturas) box.append(btn("Repor altura comum",()=>change(()=>delete o.alturas),"ghost"));
    } else if(!adapt) {
      const gap=lf.node.folgaGavetas ?? 4;
      box.append(field("Folga ao repartir (mm)",num(gap,v=>lf.node.folgaGavetas=Math.max(0,v),{min:0})),
        btn("Ocupar zona por igual",()=>{
          if (lf.node.items.some(i=>!["gaveta_int","led"].includes(i.tipo)))
            return toast("Há outras peças neste vão. Divida a zona para reservar o espaço das gavetas.");
          const g=lf.node.folgaGavetas ?? 4, altura=(zona-(n-1)*g)/n;
          if(altura<70) return toast("Reduza o número de gavetas ou a folga.");
          change(()=>internas.forEach((it,i)=>{it.y=i*(altura+g); it.p.alt=altura;}));
        },"primary"),h("p",{class:"muted"},"Ajusta as gavetas à altura atual. Para alterar só esta gaveta, edite a altura e a posição. As arestas mantêm os ajustes."));
    }
    for (const msg of L.problemasGavetas) box.append(h("p",{style:"color:#ab3021"},msg));
    for (const msg of L.notasGavetas || []) box.append(h("p",{class:"muted"},msg));
    { const profs=[...new Set(frentes.map(x=>x.profCorr).filter(Boolean))]; if(profs.length) box.append(h("p",{class:"muted"},"Profundidade das caixas · "+profs.join(" / ")+" mm. Consulte a ficha para ver as referências de custeio.")); }
  }

  // Inspetor de uma peça (da estrutura, do vão ou divisão)
  function inspectPiece(box, tg, m, L) {
    const {o, tipo} = tg, t = T[tipo], parts = partsOf(sel), main = parts.find(p => p.cut && p.key === sel.key && !p.batente) || parts.find(p => p.cut && !p.batente) || parts[0];
    const tv = tipo==="sapateira"?T.prateleira:(o.como && T[o.como]) || t; // tipo que manda na variante, no material e nas ferragens
    box.append(h("div", {class: "insp-head"}, h("span", {class: "ico big", html: ICONS[tipo] || ""}), h("div", {}, h("h3", {}, t.n + (sel.type === "peca" && o.p.lado ? ` ${t.params.lado.op[o.p.lado].toLowerCase()}` : sel.type === "peca" && tipo === "guarnicao" ? ` ${({E: "esquerda", D: "direita", C: "de cima", B: "de baixo"})[o.p.pos] || ""}` : "")), h("small", {}, tipo==="led" && noMartelo() ? "Selecione a posição da calha nesta zona. Os acessórios são calculados para o artigo." : t.ajuda || ""))));
    if(tipo==="varao_extraivel"){
      box.append(h("p",{},o.p.ref+" · "+(MP[o.p.ref]?.d||"Referência em falta")),
        btn("Alterar varão extraível",()=>searchMP("",ref=>change(()=>o.p.ref=ref),true,"varao")));
    }
    const ledSob = ["prateleira","prateleira_fixa"].includes(tipo) && o.p?.led === "S"; // prateleira com «LED por baixo»
    if(["led","gavetas_ext","gaveta_int"].includes(tipo) || ledSob) botoesFichas(box,m,ledSob?"led":tipo);
    if ((tipo === "led" || ledSob) && window.MARTELO_CFG?.opcoesLed) {
      const artigo = Model.findMod(P, m.id).top;
      box.append(h("h4", {}, "Iluminação do artigo"),
        h("p", {class:"muted",style:"overflow-wrap:anywhere"}, artigo.name + " · " + (artigo.luz?.tipo || "por configurar")),
        btn("Configurar sistema LED", () => window.MARTELO_CFG.opcoesLed(artigo), "primary"));
    }
    if (sel.type === "peca" && COMO[tipo]) {
      const ops = {"": `${t.n} (normal)`}; COMO[tipo].forEach(k => { ops[k] = COMO_N[k]; });
      box.append(h("h4", {}, "Tipo de peça"), field("Nesta posição fica", selectBox(o.como || "", ops, v => { if (v) o.como = v; else delete o.como; delete o.orla; delete o.vm; o.mat = null; o.ferr = {}; }),
        "Como no imos: a posição é a mesma, a peça é que muda (ex.: uma porta no sítio da lateral, ou um painel fixo no sítio da porta). Material, variante e ferragens passam a ser os desse tipo."));
    }
    const interiorAdapt=tipo==="gaveta_int" && tg.leaf?.distribGav;
    if (sel.type === "item" && !interiorAdapt) {
      const lf = leafById(tg.leaf.id), H = Model.itemH(o);
      box.append(h("div", {class: "grid2"}, field("Altura do fundo do vão", num(o.y, v => o.y = clamp(v, 0, lf.h - H)))));
      box.append(h("div", {class: "row"}, btn("▲ 32", () => change(() => o.y = clamp(o.y + 32, 0, lf.h - H)), "ghost"), btn("▼ 32", () => change(() => o.y = clamp(o.y - 32, 0, lf.h - H)), "ghost"), btn("Topo", () => change(() => o.y = lf.h - H), "ghost"), btn("Fundo", () => change(() => o.y = 0), "ghost")));
    }
    if (tg.sep) {
      const info = L.nodes[sel.node], node = tg.sep;
      box.append(h("p", {class: "muted"}, `Separa duas zonas: ${mm(info.sizes[sel.index])} | ${mm(info.sizes[sel.index + 1])} mm. Arraste no 3D para mudar.`));
      box.append(field("Divisão linear do grupo", txt(Model.divExpr(node), v => { if (!Model.redivide(m, node.id, v)) toast("Divisão inválida. Exemplos: 1:1 · 500mm:1"); })));
      box.append(h("div", {class: "grid2"},
        field(info.dir === "v" ? "Zona à esquerda" : info.dir === "h" ? "Zona de baixo" : "Zona da frente", num(info.sizes[sel.index], v => setKidSize(m, node, sel.index, v))),
        field(info.dir === "v" ? "Zona à direita" : info.dir === "h" ? "Zona de cima" : "Zona de trás", num(info.sizes[sel.index + 1], v => setKidSize(m, node, sel.index + 1, v)))));
      box.append(h("div", {class: "row"}, btn("Zonas iguais", () => change(() => { node.sizes = node.sizes.map(() => null); node.ratio = node.sizes.map(() => 1); }), "ghost"), btn("Tornar virtual (sem peça)", () => change(() => { node.virt = true; sel = {type: "module", mod: m.id}; }), "ghost")));
    }
    if(remates.includes(tipo)) box.append(linhaRemate(m,null,tipo),h("small",{},"Selecione várias faces. Clique no nome de uma face para editar só essa peça."));
    if (tipo==="gavetas_ext" || tipo==="gaveta_int") editorGavetas(box,o,m,L);
    // parâmetros do catálogo
    const pars = Object.entries(o.cego ? {} : t.params || {}).filter(([k])=>!o.canto || !["lado","rodar"].includes(k));
    if(o.tipo==="teto" && o.recuoTampo!=null)
      box.append(field("Recuo da frente (mm)",num(o.recuoTampo,v=>o.recuoTampo=Math.max(0,v))));
    if(o.cego) box.append(h("p",{class:"note"},"A largura acompanha a zona cega. Ajuste-a nas propriedades do artigo."));
    if(m.canto && tipo==="prateleira") box.append(field("Largura",seg(o.parcial?"P":"T",{P:"Meia prateleira",T:"Inteira"},v=>o.parcial=v==="P")));
    if (pars.length) {
      box.append(h("h4", {}, "Parâmetros"));
      const g = h("div", {class: "grid2"});
      pars.forEach(([k, d]) => {
        if(remates.includes(tipo) && k==="pos") return;
        if(interiorAdapt && k==="alt") return;
        if(k==="led_pos" && o.p.led!=="S") return; // a profundidade do LED só aparece com «LED por baixo: Sim»
        if(tipo==="gavetas_ext" && o.distribGav && ["alt","fl","fv"].includes(k)) return;
        if (tipo==="gavetas_ext" && k==="alt" && o.alturas) return;
        if (tipo==="gavetas_ext" && ["fl","fv","alt"].includes(k)) {
          g.append(field(k==="alt" ? "Altura comum (0 = repartir)" : d.n+" (mm)",num(+o.p[k],v=>o.p[k]=Math.max(0,v),{min:0,step:0.5})));
          return;
        }
        if (tg.sep && k === "desl") return; // (só o fundo do caixote sobe ou desce; um fundo que divide zonas não)
        if (d.op) g.append(field(d.n, seg(o.p[k] ?? d.def, d.op, v => { if (k === t.unico_por && sel.type === "peca" && m.estrutura.some(i => i !== o && i.tipo === tipo && i.p[k] === v)) return toast("Já existe uma peça igual nessa posição"); o.p[k] = v;
          if(tipo==="portas_correr" && k==="aro" && v!=="N") { // aro como nos roupeiros de correr do imos: rodapé de 118 e rodateto de 50 (mudam-se depois nas peças)
            const rp=m.estrutura.find(i=>i.tipo==="rodape" && (i.p.pos||"F")==="F"); if(rp && v==="S" && +rp.p.alt===75) rp.p.alt=118; if(rp && v==="G" && [75,118].includes(+rp.p.alt)) rp.p.alt=70;
            if(!m.estrutura.some(i=>i.tipo==="rodateto")) Model.addInst(m,"rodateto",{alt:v==="G"?70:50});
            // no aro, o rodapé e o rodateto da frente levam orla a toda a volta [2222]; com guarnição «L», a peça da frente
            // é a «Guarnição Produzida [2222]» e a aba do «L» é o enchimento [2200] onde entram as calhas
            for(const [tp,c] of v==="G"?[["rodape","GUARNICAO_PRODUZIDA_2222"],["rodateto","GUARNICAO_PRODUZIDA_2222"]]:[["rodape","RODAPE_2222"],["rodateto","RODATETO_2222"]]) { const i=m.estrutura.find(i=>i.tipo===tp && (i.p.pos||"F")==="F"), v=i && T[tp].vm.find(x=>x.cod===c); if(v) vmApply(i,T[tp],v); }
          }
          if(tipo==="costas" && k==="tipo"){
            const alvo=t.vm.find(x=>x.set?.tipo===v && x.orla===String(o.orla||t.orla) && vmMatch(o,t,x));
            if(alvo) o.vm=alvo.cod;
            else delete o.vm;
            if(v==="inset") aplicarOrlasInset(m);
          }
          if(k==="caixa" && ["gaveta_int","gavetas_ext"].includes(tipo)) delete o.vm;
        })));
        else if (d.txt) g.append(h("div", {}, field(d.n, txt(o.p[k], v => { o.p[k] = v.trim() || d.def; }), d.ajuda),
          d.atalhos ? h("div", {class: "chips"}, ...d.atalhos.map(x => h("button", {class: "chip" + (o.p[k] === x ? " on" : ""), onclick: () => change(() => { o.p[k] = x; })}, x))) : null));
        else if (d.min != null && d.max != null && d.max - d.min <= 10) g.append(field(d.n, stepper(+o.p[k], v => {
          if (tipo==="gavetas_ext" && k==="n") {
            if(perdeAcessorio(o,v)) return toast("Mude primeiro os acessórios das gavetas que pretende retirar.");
            ajustarGavetas(o,v);
          } else o.p[k] = v;
        }, d.min, d.max)));
        else g.append(field(d.n + " (mm)", num(+o.p[k], v => o.p[k] = v, {step: d.def % 1 ? 0.5 : 1})));
      });
      box.append(g);
    }
    if (tipo === "guarnicao") {
      // Mover a guarnição (o.mv = {x, y}, mm): só posição — a frente e a aba andam juntas; cortes e custeio ficam iguais.
      const cm = (k, nome, tip) => {
        const i = num((o.mv || {})[k] || 0, v => { v = clamp(Math.round(v || 0), -3000, 3000); const n = {...(o.mv || {})}; if (v) n[k] = v; else delete n[k]; if (Object.keys(n).length) o.mv = n; else delete o.mv; }, {allowEmpty: true, step: 5});
        i.title = tip + ". Só muda a posição: a frente e a aba andam juntas e as medidas de corte e o custeio ficam iguais (de −3000 a 3000; 0 ou vazio = no sítio). É diferente de «Afastar do início», que afasta a guarnição do chão / da esquerda e a encurta quando o comprimento é o total";
        return field(nome, i, "mm");
      };
      box.append(h("h4", {}, "Mover a guarnição"), h("div", {class: "grid2"},
        cm("x", "Esquerda (−) / Direita (+)", "Desloca a guarnição para a esquerda (negativo) ou para a direita (positivo), em mm"),
        cm("y", "Baixo (−) / Cima (+)", "Desloca a guarnição para baixo (negativo) ou para cima (positivo), em mm")));
    }
    if(tipo==="portas" && !o.como) {
      box.append(h("h4",{},"Construção da porta"),field("Fornecimento",
        selectBox(o.aro?"aro":"placa",{placa:"Painel de madeira",aro:"Aro de alumínio + vidro"},v=>{
          if(v==="aro") o.aro=o.aroAnterior||{perfil:"V01-52",cor:"Natural",vidro:"Incolor",nome:"Porta Giuditta",preco:0};
          else {o.aroAnterior=o.aro;delete o.aro;}
        })));
      if(o.aro) {
        const ar=o.aro;
        const preco=h("input",{type:"number",min:0,step:"0.01",value:ar.preco||""});
        preco.onchange=()=>change(()=>ar.preco=Math.max(0,+preco.value||0));
        box.append(field("Perfil (mm)",selectBox(ar.perfil,{"V01-52":"V01-52 · 51,8 × 21,2 · aba 7,7",V07:"V07 · 20 × 20"},v=>ar.perfil=v)),
          field("Acabamento",selectBox(ar.cor,{Natural:"Alumínio natural",Preto:"Preto mate",Branco:"Branco"},v=>ar.cor=v)),
          field("Vidro",selectBox(ar.vidro,{Incolor:"Transparente",Fume:"Fumado",Espelho:"Espelho"},v=>ar.vidro=v)),
          field("Descrição local",txt(ar.nome,v=>ar.nome=v.trim())),
          interno(field("Compra por porta sem IVA (€)",preco,"Uma unidade por folha. Se a compra já inclui os acessórios, mantenha a opção sem extras.")),
          field("Ferragens adicionais por porta",selectBox(ar.extras||"nenhum",{nenhum:"Sem extras",dobradica:"Dobradiças",puxador:"Puxador",ambos:"Dobradiças e puxador"},v=>ar.extras=v)),
          h("small",{},parts.filter(p=>p.aro).map(p=>Math.round(p.h)+" × "+Math.round(p.w)+" mm").join(" · ")),
          h("small",{},ar.preco>0?"Confirme a cotação após mudar medidas ou opções.":"Falta o preço de compra."));
        if(!ar.extras || ar.extras==="nenhum") return;
      }
    }
    // puxador «J» fresado: comprimento e altura pedidos pelo cliente (só desenho e descrição; o preço é sempre o mesmo)
    if (tipo === "portas" && parts.some(p => (p.hw || []).some(x => Model.ePuxadorJ(x.ref)))) {
      const editarJ = (campo,valor) => {
        const novo=Math.max(0,+valor||0);
        if(novo===(+o.p[campo]||0)) return;
        o.p[campo]=novo;
        const top=Model.findMod(P,m.id)?.top||m;
        const ids=new Set(layouts.filter(l=>l.top===top).flatMap(l=>l.L.parts)
          .filter(p=>p.role==="door" && p.hw?.some(x=>Model.ePuxadorJ(x.ref))).map(p=>p.inst));
        const outras=todasAsPecas(top).filter(x=>x.o!==o && x.o.tipo==="portas" && ids.has(x.o.id) && (+x.o.p[campo]||0)!==novo);
        if(!outras.length) return;
        const medida=campo==="pj_a"?"altura":"comprimento";
        perguntarOutras("Puxador J · "+top.name,"Aplicar também a mesma medida de "+medida+" ("+novo+" mm) às restantes portas com puxador J deste artigo?",
          agrupar(outras,x=>x.mod.name),x=>{x.o.p[campo]=novo;});
      };
      const todasAsPortas = (a, fn) => { (a.estrutura || []).filter(i => i.tipo === "portas").forEach(fn); Model.walk(a.root, x => { if (x.sub) todasAsPortas(x.sub, fn); }); };
      box.append(h("h4", {}, "Puxador «J» fresado"),
        h("div", {class: "grid2"},
          field("Comprimento (mm)", num(+o.p.pj_c || 0, v => editarJ("pj_c",v), {step: 10}), "0 = por defeito (200 mm, à altura dos puxadores)"),
          field("Altura a partir do chão (mm)", num(+o.p.pj_a || 0, v => editarJ("pj_a",v), {step: 10}), "onde começa o puxador · 0 = desde a base da porta")),
        h("p", {class: "muted"}, "Fresado na aresta da porta, do lado oposto às dobradiças. As medidas são as que o cliente pede: mudam o desenho e a descrição do item; o preço é o mesmo."),
        h("div", {class: "row"}, Object.assign(btn("Aplicar a todas as portas do roupeiro", () => change(() => { const f = Model.findMod(P, m.id), c = +o.p.pj_c || 0, a = +o.p.pj_a || 0; todasAsPortas(f ? f.top : m, i => { i.p.pj_c = c; i.p.pj_a = a; }); }), "ghost"), {title: "Copia este comprimento e esta altura para as portas de todos os módulos deste roupeiro"})));
    }
    if (tipo === "gavetas_ext" && parts.some(p => (p.hw || []).some(x => Model.ePuxadorJ(x.ref)))) {
      box.append(h("h4", {}, "Puxador «J» fresado"),
        h("div", {class: "grid2"}, field("Comprimento (mm)", num(+o.p.pj_c || 0, v => o.p.pj_c = Math.max(0, +v || 0), {step: 10}), "0 = a largura toda da frente")),
        h("p", {class: "muted"}, "Fresado na aresta de cima de cada frente, ao comprido (com comprimento, fica centrado). Muda o desenho e a descrição do item; o preço é o mesmo."));
    }
    // medidas e fórmulas
    if(tipo==="gavetas_ext") {
      box.append(h("h4",{},"Medidas de corte das frentes"));
      for(const p of L.parts.filter(p=>p.inst===o.id && p.role==="front" && p.cut).sort((a,b)=>b.gav-a.gav))
        box.append(h("p",{},"Gaveta "+(p.gav+1)+" · "+mm(p.cut.L)+" × "+mm(p.cut.W)+" × "+p.cut.T+" mm"));
    }
    else if (main && main.cut) box.append(h("h4", {}, "Medida de corte"), h("p", {}, h("b", {}, `${mm(main.cut.L)} × ${mm(main.cut.W)} × ${main.cut.T} mm`), parts.filter(p => p.cut && p.role !== "drawerbox").length > 1 ? ` (${parts.filter(p => p.cut && p.role !== "drawerbox").length} peças)` : ""),
      h("div", {class: "formula"}, `COMP = ${t.medidas.COMP} · LARG = ${t.medidas.LARG || "—"}`));
    else if (main) box.append(h("div", {class: "formula"}, `COMP = ${t.medidas.COMP} → ${mm(main.w)} mm`));
    // «Dividir» (o.div): partir a peça em pedaços quando não cabe na placa (mesma sintaxe da divisão das zonas)
    if (sel.type === "peca" && Model.DIVIDE.has(tipo) && main && main.cut && !o.pratCorrer && !o.costaTanque && !o.cego) {
      const dir = (o.div || {}).dir || ui.dirPeca || "v", ped = parts.filter(p => p.cut && p.dv);
      const TIP = "Parte a peça em pedaços encostados (sem folga), cada um com a sua medida de corte e a sua linha no custeio; as orlas ficam iguais às da peça inteira. Ex.: 1:1:1:1 = 4 pedaços iguais · 1200mm:1 = um de 1200 mm e o resto. Vazio ou 1 = peça inteira";
      const ex = h("input", {type: "text", value: (o.div || {}).expr || "", placeholder: "1 (inteira)", "aria-label": "Dividir a peça", title: TIP});
      const aplicar = v => { v = String(v || "").trim(); if (!v || v === "1") return change(() => { delete o.div; }); if (!Model.parseDiv(v)) return toast("Divisão não reconhecida: use 1:1, 1:1:1:1, 1200mm:1…"); change(() => { o.div = {dir, expr: v}; }); };
      ex.addEventListener("change", () => aplicar(ex.value));
      const sentido = h("div", {class: "seg"}, ...Object.entries({v: "‖ Vertical", h: "═ Horizontal"}).map(([k, v]) => h("button", {class: dir === k ? "on" : "", title: k === "v" ? "Cortes verticais: pedaços lado a lado (numa lateral, ao longo da profundidade)" : "Cortes horizontais: pedaços uns por cima dos outros (num teto ou fundo, ao longo da profundidade)", onclick: () => { ui.dirPeca = k; if (o.div) change(() => { o.div.dir = k; }); else renderInspector(); }}, v)));
      box.append(h("h4", {}, "Dividir"), field("Sentido", sentido), field("Divisão linear", ex, "1 = parte do que sobra · mm = medida fixa · vazio ou 1 = peça inteira" + (dir === "v" ? " · da esquerda para a direita" : " · de baixo para cima")),
        h("div", {class: "chips"}, ...["1", "1:1", "1:1:1", "1:1:1:1"].map(x => h("button", {class: "chip", title: x === "1" ? "Peça inteira (tira a divisão)" : "Dividir em " + x.split(":").length + " pedaços iguais", onclick: () => aplicar(x)}, x))));
      if (ped.length) box.append(h("p", {class: "muted"}, ped.length + " pedaços: " + ped.map(p => mm(p.cut.L) + " × " + mm(p.cut.W)).join(" · ") + " mm"));
    }
    // variante de orla (como na biblioteca de peças do Martelo: Lateral [2000], [2222]…)
    if (!o.aro && main && (main.cut || tipo === "guarnicao")) box.append(h("h4", {}, tv.vm ? "Variante (Biblioteca de peças do Martelo)" : "Variante (orlas)"), field(`${tv.n} [C1 C2 L1 L2]`, orlaSelect(o, tv), "0 = sem orla · 1 = orla 0,4 mm · 2 = orla 1,0 mm; pesa no custo" + (t.vm ? " · «composta» junta ferragens (pés, pendurais, suportes, dobradiças…)" : "")));
    // material (3 níveis)
    if (!o.aro && tv.material && (!tg.sep || tg.sep.dir==="h") && !(tipo === "guarnicao" && main && !main.cut)) { // (a guarnição de compra não é placa: não tem material)
      // por defeito: a linha do ValueSet da variante escolhida (prioridade 1), ou o material do caixote num roupeiro sem portas
      const mi = (main && main.mi) || {}, vops = prioridadesDaPeca(m,mi.chave), regraMat = o.mat ? mi.defRegra : mi.regra;
      const her = (o.mat ? mi.def : main && main.mat) || Model.vsGet(P, m, tv.material), lvl = m.vs[tv.material] ? "do artigo" : "do orçamento";
      const linha = mi.chave ? mi.chave.replace(/^MATERIAL_/, "").replace(/_/g, " ").toLowerCase() : "";
      const origem = regraMat === "sem_frentes" ? "regra: sem portas → material do caixote" : linha && vops.length ? `ValueSet «${linha}», prioridade ${o.prioridade||1}` : `ValueSet ${lvl}`;
      const topoVS=Model.findMod(P,m.id)?.top || m;
      const contextoVS={...topoVS,vsChaves:{...topoVS.vsChaves,...m.vsChaves},vsLocal:{...topoVS.vsLocal,...m.vsLocal},vsGrupos:{...topoVS.vsGrupos,...m.vsGrupos}};
      const rotulo=(ref,ch)=>{const nome=Model.nomeLocal(contextoVS,ch,ref);return nome?ref+" · "+nome:mpName(ref);};
      const first = {"": `mat_default (${origem}) → ${rotulo(her,mi.chave)}`};
      vops.forEach((x, i) => { if (MP[x.ref] && x.ref !== her) first[x.ref] = `prioridade ${x.p || i + 1} de «${linha}» → ${rotulo(x.ref,mi.chave)}`; });
      for (const [k2, n2] of Object.entries(CAT.valueset_nomes)) if (CAT.valueset_tipos[k2] === "PLACAS" && k2 !== tv.material) first["=" + k2] = `igual a «${n2}» → ${rotulo(Model.vsGet(P, m, k2),Model.REGRAS.mapa[k2]?.[0])}`;
      for (const chave of Object.keys(Model.REGRAS.vsm).filter(c => c.startsWith("MATERIAL_")).sort()) {
        const ref = Model.vsGet(P, contextoVS, "@" + chave);
        if (MP[ref]) first["=@" + chave] = "Seguir " + chave.slice(9).replaceAll("_", " ") + " → " + rotulo(ref,chave);
      }
      box.append(h("h4", {}, tipo === "gavetas_ext" || tipo === "gaveta_int" ? "Material da frente da gaveta" : "Material da peça"), field(linha ? `ValueSet: ${linha}` : `${CAT.valueset_nomes[tv.material]} (ValueSet ${lvl})`, refPicker("PLACAS", o.mat || "", first, v => {
        const antes = o.mat ? Model.matFor(P, m, o, tv.material) : her; o.mat = v || null; const depois = v ? Model.matFor(P, m, o, tv.material) : antes;
        if (antes !== depois) setTimeout(() => sugerirMaterial(o, m, antes, depois, v || null), 0);
      }, "Material da peça"),
        "Por defeito (mat_default) vale a prioridade 1 da linha do ValueSet desta peça. Pode escolher outra prioridade da mesma linha, ficar igual a outra linha (ex.: corpo) ou levar qualquer placa das Matérias-Primas (🔍)."));
      if(tipo==="sapateira") {
        const f=o.batente||{}, regua=parts.find(p=>p.batente);
        const muda=d=>{o.batente={...f,...d};};
        const tipos={"FRENTE_GAVETA":"Frente de gaveta"};
        for(const v of T.painel?.vm||[]) if(v.cod.startsWith("PAINEL")) tipos[v.cod]=v.n;
        const materiais={"":"mat_default → "+rotulo(regua?.mi.def,regua?.mi.chave)};
        for(const [k,n] of Object.entries(first)) if(k.startsWith("=")) materiais[k]=n;
        for(const x of prioridadesDaPeca(m,regua?.mi.chave)) materiais[x.ref]="P"+x.p+" · "+x.nome+" · "+x.ref;
        box.append(h("h4",{},"Régua frontal da sapateira"),
          field("Largura (mm)",num(f.alt||70,x=>muda({alt:Math.max(1,x)}),{min:1})),
          field("Tipo de peça",selectBox(f.vm||"FRENTE_GAVETA",tipos,vm=>muda({vm,orla:T.painel?.vm?.find(v=>v.cod===vm)?.orla||"2222"}))),
          field("Material da régua",refPicker("PLACAS",f.mat||"",materiais,mat=>muda({mat:mat||null}),"Material da régua")));
      }
      if (tipo === "gavetas_ext" || tipo === "gaveta_int") materialCaixaGaveta(box, o, m);
      if (regraMat === "sem_frentes") box.append(h("p", {class: "note"}, "Regra: num roupeiro sem portas não há material de frentes. Remates, rodapé, rodateto, lateral e painéis de acabamento ficam no material do caixote. Pode escolher outro aqui em cima."));
    }
    // 4 arestas
    const ap = tg.ledSob ? parts.find(p => p.key === sel.key) || main : main; // fita LED por baixo: as arestas são as da fita
    if (ap && ap.w && ap.kind !== "pe") {
      const ax = ap.eixos || t.eixos || "xzy";
      box.append(h("h4", {}, tg.ledSob ? "Arestas da fita LED: encurtar (−) ou alongar (+)" : "Arestas: recuar (−) ou aumentar (+)"), h("p", {class: "muted"}, "Também no 3D: arraste as pegas azuis da peça; duplo clique para escrever. A pega muda de cor: verde = com folga (dentro da zona), amarelo = ancorada (encostada à zona ou a outra peça; o íman encosta sozinho a menos de 6 mm), vermelho = passa da zona ou entra noutra peça. Alt = sem íman."));
      if (tipo === "gavetas_ext" && +o.p.n > 1) {
        // folgas de cada frente: por gaveta (a que está escolhida no 3D) ou do conjunto todo
        const gi = (/:f(\d+)$/.exec(sel.key || "") || [])[1];
        box.append(field("Estas folgas valem para", seg(ui.gavTodas || gi == null ? "T" : "G", {G: gi == null ? "Uma gaveta (clique nela no 3D)" : `Só a gaveta ${+gi + 1}`, T: "Todas as gavetas"}, v => { ui.gavTodas = v === "T"; }),
          "Cada frente pode ter folgas diferentes: clique na frente da gaveta no 3D e mude as arestas dela (a 1 é a de baixo). «Todas as gavetas» muda o conjunto; as duas somam-se."));
        const outras = Object.entries(o.gadj || {}).filter(([, a]) => Object.keys(a || {}).length).map(([i]) => +i + 1).sort((a, b) => a - b);
        if (outras.length) box.append(h("p", {class: "muted"}, "Gavetas com folgas próprias: " + outras.join(", ") + "."));
      }
      const g = h("div", {class: "edges"}), aj = tg.adj || {};
      for (const a of [ax[0], ax[1]].filter(a => !ap.arestas || ap.arestas.includes(a))) for (const end of [0, 1]) {
        const k = a + end;
        g.append(field(AXN[a][end], num(aj[k] || 0, v => { const tt = target(sel, true); if (v) tt.adj[k] = Math.round(v); else delete tt.adj[k]; })));
      }
      box.append(g);
      if (Object.keys(aj).length) box.append(btn("Repor arestas", () => change(() => { const tt = target(sel, true); Object.keys(tt.adj).forEach(k => delete tt.adj[k]); }), "ghost"));
    }
    // No Martelo os componentes LED são geridos uma única vez por artigo.
    if (tipo === "led" && window.MARTELO_CFG?.opcoesLed) {
      box.append(h("div",{class:"row"},btn("Duplicar",duplicateSel),btn("Remover",removeSel,"danger")));
      return;
    }
    if ((tv.ferragens || []).length) {
      box.append(h("h4", {}, "Ferragens (pela regra, editáveis)"));
      const got = {};
      for (const {L: LL} of layouts) for (const p of LL.parts) if (p.inst === o.id || matches(p, sel)) for (const x of p.hw || []) if (x.inst === o.id) { const g = got[x.grupo] = got[x.grupo] || {q: 0, ref: x.ref}; g.q += x.q; g.ref = x.ref; g.regra = x.regra; }
      tv.ferragens.forEach(a => {
        if(o.aro && o.aro.extras!=="ambos" && o.aro.extras!==a.grupo) return;
        const ov = o.ferr[a.grupo] || {}, cur = got[a.grupo];
        if (a.se && !cur && !o.ferr[a.grupo]) return; // ferragem que só entra com certa opção da peça (ex.: calha puxador): fora dela não se mostra
        const baseRegra=a.grupo==="pe"?m.estrutura.find(x=>x.tipo==="fundo"):o;
        const textoRegra=rotuloRegra(baseRegra,a.grupo==="pe"?"fundo":tipo,a.grupo,
          "regra: " + (a.por==="artigo"?"1 por artigo":a.por==="conjunto"?a.qtd+" (por conjunto)":a.qtd),ov.q);
        // as outras prioridades da mesma linha do ValueSet (dobradiças, corrediças, varão…): escolhem-se aqui
        const RG = Model.REGRAS, chv = (a.vs && (a.vs[0] === "@" ? a.vs.slice(1) : (RG.mapa[a.vs] || [])[0])) || (RG.grupos || {})[a.grupo], fops = prioridadesDaPeca(m,chv);
        const def = cur && cur.ref && !ov.ref ? cur.ref : a.ref || "";
        const first = {"": (cur && cur.regra?.startsWith("prioridade_") && !ov.ref ? "ValueSet · prioridade "+cur.regra.split("_")[1] : a.vs && fops.length ? "mat_default (ValueSet, prioridade "+(ov.prioridade??a.prioridade??1)+")" : "pela regra") + (def ? ` → ${def}` : a.vs ? " → ValueSet" : "")};
        fops.forEach((x, i) => { if (MP[x.ref]) first[x.ref] = `P${x.p || i + 1} · ${x.nome || MP[x.ref].d} · ${x.ref}`; });
        const conf = !(cur && cur.ref && MP[cur.ref] && MP[cur.ref].preco);
        const setOv = fn => { const x = o.ferr[a.grupo] = o.ferr[a.grupo] || {}; fn(x); Object.keys(x).forEach(k => (x[k] == null || x[k] === "" || x[k] === false) && delete x[k]); if (!Object.keys(x).length) delete o.ferr[a.grupo]; };
        const S = cur && cur.ref && MP[cur.ref];
        const qi = num(ov.q != null ? ov.q : 0, v => setOv(x => x.q = v), {step: 0.1, ph: "regra", empty: ov.q == null, allowEmpty: true}); qi.setAttribute("aria-label", "Quantidade de " + a.n); qi.title = "Quantidade (vazio = pela regra)";
        const rs = refPicker(a.tipo_mp, ov.ref || "", first, v => {
          const antes = cur && cur.ref; setOv(x => x.ref = v || null);
          if (v && antes && v !== antes) setTimeout(() => sugerirFerragem(o, m, a.tipo_mp, a.n, antes, v), 0);
        }, "Referência de " + a.n);
        box.append(h("div", {class: "frow" + (ov.off ? " off" : "")},
          h("div", {class: "fn"}, h("b", {}, a.n, h("span", {class: "fq"}, ov.off ? "tirada" : cur ? ` ${Math.round(cur.q * 100) / 100} ${S ? (S.un || "").toLowerCase() : "un"}` : " 0 pela regra")),
            h("small", {}, ov.off ? "" : S ? (cliente() ? S.d : `${cur.ref} · ${S.d}${S.preco ? ` · ${S.preco.toFixed(2)} €` : ""}`) : cur ? "sem referência" : "", !ov.off && cur && conf ? h("span", {class: "conf"}, " · a confirmar") : null,
              !ov.off && !ov.ref && cur?.regra?.startsWith("prioridade_") ? h("span", {class: "muted"}, " · ValueSet prioridade "+cur.regra.split("_")[1]) : null),
            h("span", {class: "formula"}, textoRegra)),
          rs, qi,
          h("label", {class: "inc"}, h("input", {type: "checkbox", checked: ov.off ? null : true, onchange: ev => change(() => setOv(x => x.off = !ev.target.checked))}), "incluir")));
      });
    }
    if ((tv.ferragens || []).length && !tg.sep) box.append(h("div", {class: "row"}, btn("Peça simples (sem ferragens)", () => change(() => { tv.ferragens.forEach(a => { (o.ferr[a.grupo] = o.ferr[a.grupo] || {}).off = true; }); }), "ghost"), btn("Repor as da regra", () => change(() => { o.ferr = {}; }), "ghost")));
    if (tipo === "gavetas_ext" || tipo === "gaveta_int") acessoriosEditor(box, o, tipo);
    unioesEditor(box, o, tipo);
    if (t.componentes) box.append(h("p", {class: "muted"}, "Componentes: " + CAT.componentes[t.componentes].map(c => `${c.q}× ${c.n} (${c.COMP} × ${c.LARG})${c.se ? " [se " + c.se + "]" : ""}`).join(" · ")));
    const acts = [btn("Remover", removeSel, "danger")];
    if (sel.type === "item" || (sel.type === "peca" && t.coloc === "painel")) acts.unshift(btn("Duplicar", duplicateSel));
    box.append(h("div", {class: "row wrap"}, ...acts));
  }
  // Caixa da gaveta (lados, traseira, frente intermédia) e fundo: material próprio, que não é o da frente.
  // Por defeito (mat_default) vale a linha do ValueSet «lados de gaveta» / «fundo de gaveta», prioridade 1.
  function materialCaixaGaveta(box, o, m) {
    const ps = []; for (const {L} of layouts) for (const p of L.parts) if (p.inst === o.id && p.role === "drawerbox" && p.cx) ps.push(p);
    for (const [campo, key, chave, titulo] of [["matCx", "gaveta", "MATERIAL_LADOS_GAVETA", "Material da caixa da gaveta"], ["matFd", "fundo_gaveta", "MATERIAL_FUNDO_GAVETA", "Material do fundo da gaveta"]]) {
      const usado = (ps.find(p => p.cx === key) || {}).mat, vops = Model.REGRAS.ops[chave] || [], linha = chave.replace(/^MATERIAL_/, "").replace(/_/g, " ").toLowerCase();
      const guardado = o[campo], RG = Model.REGRAS, top = (Model.findMod(P, m.id) || {}).top || m;
      // o que valeria sem material próprio: ValueSet do artigo, senão a prioridade 1 da linha (item primeiro, orçamento depois)
      const linhaVS = (RG.itens[(top.martelo || {}).item_id] || {})[chave] || RG.vsm[chave];
      const her = (!guardado && usado) || ((m.vs && m.vs[key]) || !(linhaVS && MP[linhaVS]) ? Model.vsGet(P, m, key) : linhaVS);
      const first = {"": `mat_default (${vops.length ? `ValueSet «${linha}», prioridade 1` : "ValueSet"}) → ${mpName(her)}`};
      vops.forEach((x, i) => { if (MP[x.ref] && x.ref !== her) first[x.ref] = `prioridade ${x.p || i + 1} de «${linha}» → ${mpName(x.ref)}`; });
      box.append(h("h4", {}, titulo), field(`ValueSet: ${linha}`, refPicker("PLACAS", guardado || "", first, v => { o[campo] = v || null; }, titulo),
        key === "gaveta" ? "Lados, traseira e frente intermédia da caixa. Não segue o material da frente: por defeito vale a linha «lados de gaveta» do ValueSet. Pode escolher outra prioridade ou qualquer placa das Matérias-Primas (🔍)."
          : "Fundo da caixa da gaveta. Por defeito vale a linha «fundo de gaveta» do ValueSet."));
    }
  }
  // Acessórios dentro da gaveta: grelha de veludo, porta-talheres… (preço fixo da Matéria-Prima, por unidade)
  function acessoriosEditor(box, o, tipo) {
    o.acess = o.acess || [];
    const n = tipo === "gavetas_ext" ? Math.max(1, +o.p.n || 1) : 1;
    box.append(h("h4", {}, "Acessórios dentro da gaveta"));
    o.acess.forEach((a, i) => {
      const mp = MP[a.ref];
      const linha = h("div", {class: "frow"}, h("div", {class: "fn"}, h("b", {}, mp ? mp.d : a.ref),
        interno(h("small", {}, a.ref + (mp && mp.preco ? ` · ${mp.preco.toFixed(2)} € cada` : " · sem preço nas Matérias-Primas")))));
      const ctl = h("div", {class: "row wrap"});
      if (n > 1) {
        const ops = {0: "todas as gavetas"}; for (let k = 1; k <= n; k++) ops[k] = k===1?"1 · em baixo":k===n?k+" · em cima":k+" · a contar de baixo";
        const sg = h("select", {"aria-label": "Em que gaveta", title: "Em que gaveta do bloco entra"}, ...Object.entries(ops).map(([k, v]) => h("option", {value: k, selected: +k === (+a.gav>0?n+1-a.gav:0) ? true : null}, v)));
        sg.addEventListener("change", () => change(() => { a.gav = +sg.value?n+1-Number(sg.value):0; })); ctl.append(sg);
      }
      const des = {"": "desenho automático", grelha: "grelha (quadrículas)", talheres: "porta-talheres", tabuleiro: "tabuleiro simples"};
      const sd = h("select", {"aria-label": "Desenho no 3D", title: "Como aparece desenhado no 3D"}, ...Object.entries(des).map(([k, v]) => h("option", {value: k, selected: k === (a.forma || "") ? true : null}, v)));
      sd.addEventListener("change", () => change(() => { a.forma = sd.value || undefined; }));
      const qi = num(a.q != null ? a.q : 1, v => a.q = v, {step: 1}); qi.title = "Quantidade por gaveta";
      linha.append(h("button", {class: "x", title: "Tirar este acessório", onclick: () => change(() => o.acess.splice(i, 1))}, "×"));
      qi.style.maxWidth = "70px"; ctl.append(sd, qi);
      box.append(linha, ctl);
    });
    box.append(h("div", {class: "row wrap"}, btn("🔍 Juntar acessório das Matérias-Primas…", () => searchMP("", r => change(() => o.acess.push({id: Model.uid("a"), ref: r, q: 1, gav: n > 1 ? n : 0}))))),
      h("p", {class: "muted"}, "Ex.: grelha de veludo, porta-talheres. Entra no custeio com o preço da Matéria-Prima" + (n > 1 ? "; num bloco de gavetas escolhe-se em qual entra (por defeito, a 1.ª de baixo)" : "") + ". Abra a gaveta no 3D para o ver."));
  }
  // «Situação de união» (como no imos): juntar ferragens a esta peça (pés no fundo, fechadura na porta…)
  function prioridadesDaPeca(m,ch) {
    const top=Model.findMod(P,m.id)?.top || m, r=Model.REGRAS;
    return m.vsGrupos?.[ch] || top.vsGrupos?.[ch] || r.opsItem?.[top.martelo?.item_id]?.[ch]
      || r.prioridades?.[ch] || r.ops[ch] || [];
  }
  function rotuloRegra(o,tipo,grupo,padrao,manual) {
    if(manual!=null && manual!=="") return "Quantidade manual";
    if(!o || o.aro) return padrao;
    const cod=Model.REGRAS.variante?.(o,tipo)?.cod;
    const dados=Model.REGRAS.montagem?.[cod];
    if(!dados || !(grupo in dados)) return padrao;
    const r=dados[grupo];
    if(!r) return "Regra dos Itens por confirmar";
    return "Itens · "+r.expr+(r.porTopo?" × "+r.topos+" topos":"");
  }
  function unioesEditor(box, o, tipo) {
    o.un = o.un || [];
    box.append(h("h4", {}, "Uniões: ferragens juntas a esta peça"));
    o.un.forEach((u, i) => {
      const a = CAT.unioes[u.k] || {n: (MP[u.ref] || {}).d || u.ref, tipo_mp: (MP[u.ref] || {}).tipo};
      const opcoes={"": a.vs ? "do ValueSet" : a.ref ? "normal → " + a.ref : "sem referência"};
      const chave=Model.REGRAS.mapa[a.vs]?.[0] || Model.REGRAS.grupos?.[u.k];
      if(chave) for(const x of prioridadesDaPeca(selMod(),chave))
        if(MP[x.ref]) opcoes[x.ref]="P"+x.p+" · "+(x.nome||MP[x.ref].d)+" · "+x.ref;
      const rs = refPicker(a.tipo_mp || "FERRAGENS", u.ref || "", opcoes, v => {
        const antes = refU; u.ref = v || null;
        if (v && antes && v !== antes) setTimeout(() => sugerirFerragem(o, mU, a.tipo_mp, a.n, antes, v), 0);
      }, "Referência de " + a.n);
      const textoRegra=rotuloRegra(o,tipo,u.k==="pes"?"pe":u.k,"regra: "+a.qtd+" por peça",u.q);
      const qi = num(u.q != null ? u.q : 0, v => u.q = v, {step: 0.1, ph: "regra", empty: u.q == null, allowEmpty: true}); qi.title = "Quantidade (vazio = pela regra" + (a.qtd ? " · " + textoRegra : "") + ")";
      const mU = selMod(), refU = u.ref || (a.vs && mU && Model.vsGet(P, mU, a.vs)) || a.ref, SU = refU && MP[refU];
      box.append(h("div", {class: "frow"}, h("div", {class: "fn"}, h("b", {}, a.n), a.qtd ? h("span", {class: "formula"}, textoRegra) : null,
        h("small", {title: u.ref ? "Escolhida nesta peça" : a.vs ? "Vem do ValueSet (pode mudar aqui ao lado)" : "Referência normal desta união"},
          SU ? (cliente() ? SU.d : `${refU} · ${SU.d}${SU.preco ? ` · ${SU.preco.toFixed(2)} €` : ""}`) : refU ? refU + " (não existe nas Matérias-Primas)" : "sem referência: a confirmar",
          !u.ref && a.vs ? " · do ValueSet" : "")), rs, qi,
        h("button", {class: "x", title: "Tirar esta união", onclick: () => change(() => o.un.splice(i, 1))}, "×")));
    });
    const ops = {"": "＋ juntar união…"};
    for (const [k, a] of Object.entries(CAT.unioes)) if ((a.aplica || []).includes(tipo)) ops[k] = a.n;
    for (const [k, a] of Object.entries(CAT.unioes)) if (!ops[k]) ops[k] = a.n + " (outras peças)";
    for(const chave of ["FERRAGEM_DOBRADICA","FERRAGEM_PUXADOR","FERRAGEM_CORREDICA"])
      for(const x of prioridadesDaPeca(selMod(),chave)) if(MP[x.ref])
        ops["vs:"+chave+":"+x.p+":"+x.ref]=chave.slice(9)+" · P"+x.p+" · "+(x.nome||MP[x.ref].d)+" · "+x.ref;
    const us = h("select", {"aria-label": "Juntar união"}, ...Object.entries(ops).map(([k, v]) => h("option", {value: k}, v)));
    us.addEventListener("change", () => { if (us.value) change(() => o.un.push(us.value.startsWith("vs:")?{id:Model.uid("u"),ref:us.value.split(":").slice(3).join(":"),q:1}:{id: Model.uid("u"), k: us.value})); });
    us.title = "Uniões do catálogo (com regra de quantidade): pés, fechadura, niveladores…";
    box.append(h("div", {class: "row wrap unadd"}, us, btnProcura("🔍 ou procurar outra ferragem…", r => change(() => o.un.push({id: Model.uid("u"), ref: r, q: 1})))));
    // pés juntos a esta peça: dizem a altura a que a caixa sobe
    const mP = selMod(), uPe = o.un.find(u => u.k === "pes" || (MP[u.ref] || {}).tipo === "PES");
    if (uPe && mP) { const rp = uPe.ref || Model.vsGet(P, mP, "pe"), cp = +((MP[rp] || {}).comp) || 0;
      box.append(h("p", {class: "note", title: "A altura vem do campo «Comp MP» da ferragem, nas Matérias-Primas do Martelo"}, `Altura dos pés: ${cp || 100} mm` + (cp ? ` (Comp MP de ${rp})` : " (a ferragem não tem Comp MP: usa 100)") + ". A caixa sobe esta altura. Para outra altura, escolha outro pé aqui em cima, ou use a peça «Pés» da Estrutura com «Escrita à mão».")); }
  }
  function avulsasEditor(m) {
    const d = h("details", {class: "ptable", open: m.avulsas.length ? true : null}, h("summary", {}, `Ferragens soltas do artigo (${m.avulsas.length})`));
    // Vidro do tampo: escolhe-se entre os vidros ao m² das Matérias-Primas; a área vem das medidas do artigo.
    const vidros = m.tampoJF ? Model.mpByTipo("VIDRO").filter(r => /^M[2²]$/i.test(MP[r].un || "")).sort((a, b) => String(MP[a].d).localeCompare(String(MP[b].d))) : [];
    const doTampo = m.avulsas.filter(a => a.vidroJF);
    if (doTampo.length && vidros.length) {
      const atual = doTampo[0].ref, opts = {};
      for (const r of vidros) opts[r] = MP[r].d + (cliente() ? "" : " · " + r + (MP[r].preco ? " · " + eur(MP[r].preco) + "/m²" : " · sem preço"));
      if (!opts[atual]) opts[atual] = ((MP[atual] || {}).d || atual) + " · " + atual;
      const sv = h("select", {"aria-label": "Tipo de vidro do tampo", title: "Vidros ao m² das Matérias-Primas. A escolha aplica-se a todos os vidros do tampo."}, ...Object.entries(opts).map(([k, v]) => h("option", {value: k, selected: k === atual ? true : null}, v)));
      sv.onchange = () => change(() => { for (const a of doTampo) a.ref = sv.value; });
      d.append(h("div", {class: "field"}, h("label", {}, "Tipo de vidro do tampo"), sv));
    }
    m.avulsas.forEach((a, i) => d.append(h("div", {class: "frow", title: `${a.ref} · ${(MP[a.ref] || {}).d || "não existe nas Matérias-Primas"}`}, h("div", {class: "fn"}, h("b", {}, (MP[a.ref] || {}).d || a.ref), interno(h("small", {}, a.ref))), h("span", {class: "so-interno"}, MP[a.ref] && MP[a.ref].preco ? eur(MP[a.ref].preco) : h("span", {class: "conf"}, "sem preço")),
      num(a.q, v => a.q = v, {step: 0.1}), h("button", {class: "x", title: "Tirar esta ferragem solta", onclick: () => change(() => m.avulsas.splice(i, 1))}, "×"))));
    const q = h("input", {type: "number", value: 1, step: 0.1, style: "width:70px", title: "Quantidade a juntar", "aria-label": "Quantidade"});
    d.append(h("div", {class: "row"}, q, btnProcura("🔍 Procurar ferragem pela descrição…", r => change(() => m.avulsas.push({ref: r, q: +q.value || 1})))));
    d.append(h("p", {class: "muted"}, "Ponha a quantidade e procure pela descrição (várias palavras, separadas por espaço ou %). Ex.: um fundo sem pés → junte os pés que quiser. Também pode usar a peça «Pés» da Estrutura."));
    return d;
  }
  // Operações manuais do artigo (mão de obra, montagem, CNC): no Martelo ficam como linhas «operação manual» do custeio
  const maquinas = () => { const l = window.MARTELO_CFG && MARTELO_CFG.maquinas ? MARTELO_CFG.maquinas() : []; return l.length ? l : [{codigo: "MANUAL", nome: "Manual"}, {codigo: "MONTAGEM", nome: "Montagem"}]; };
  const custoOp = (maq, min, q) => { const t = (maquinas().find(x => x.codigo === maq) || {}).custo_hora; return t == null ? null : (+min || 0) * (+q || 1) * t / 60; };
  function opsEditor(m, sub) {
    m.ops = m.ops || [];
    const R = Model.CAT.operacoes_regra || {};
    const d = h("details", {class: "ptable", open: m.ops.length ? true : null}, h("summary", {}, `Operações manuais (${m.ops.length})`));
    d.append(h("p", {class: "muted"}, "Mão de obra, montagem ou CNC que este artigo leva a mais. Indique o tempo de UMA unidade: o Martelo multiplica pela quantidade e pela tarifa da máquina."));
    m.ops.forEach((o, i) => { const c = custoOp(o.maq, o.min, o.q); d.append(h("div", {style: "display:flex;gap:6px;align-items:center;justify-content:space-between;padding:6px 0;border-bottom:1px dashed #e7ddd0;font-size:12px"},
      h("div", {}, h("b", {}, o.d), h("small", {class: "muted", style: "display:block"}, `${o.maq} · ${o.min} min × ${o.q}` + (c != null && !cliente() ? ` = ${eur(c)}` : ""))),
      h("span", {style: "white-space:nowrap"}, btn("Editar", () => opDialog(m, o), "ghost"), h("button", {class: "x", title: "Tirar esta operação", onclick: () => change(() => m.ops.splice(i, 1))}, "×")))); });
    d.append(h("div", {class: "row"}, btn("+ Operação manual", () => opDialog(m, null))));
    if (!sub && (R.gaveteiro || R.gaveta)) {
      const cb = h("input", {type: "checkbox", checked: m.ops_auto !== false ? true : null});
      cb.addEventListener("change", () => change(() => { if (cb.checked) delete m.ops_auto; else m.ops_auto = false; }));
      const g = R.gaveteiro || {}, gv = R.gaveta || {}, cg = custoOp(g.maq, g.min, 1), cv = custoOp(gv.maq, gv.min, 1);
      d.append(h("label", {style: "display:flex;gap:6px;align-items:flex-start;margin-top:8px;font-size:12px"}, cb,
        h("span", {}, "Montagem das gavetas automática: em cada bloco de gavetas entra «" + g.d + "» (" + g.min + " min" + (cg != null && !cliente() ? ", " + eur(cg) : "") + ") e «" + gv.d + "» por cada gaveta (" + gv.min + " min" + (cv != null && !cliente() ? ", " + eur(cv) : "") + ")." + (R.porta_correr ? " Nas portas de correr entra «" + R.porta_correr.d + "» por cada porta (" + R.porta_correr.min + " min)." : ""))));
    }
    return d;
  }
  // ---------- Forma do volume (roupeiro sutado, visto de frente ou de lado) ----------
  // Parte do retângulo do artigo. Clicar na linha de cima cria um ponto; arrasta-se o ponto ou escreve-se a medida
  // (posição, altura ou inclinação do troço). Só a linha de cima se edita (o chão e os lados ficam direitos), só com
  // linhas retas e numa só vista por artigo: «Frente» (de um lado ao outro), «Lado» (da frente para trás) ou «Cima»
  // (a linha de TRÁS do volume, em planta: parede em ângulo; aqui a medida de cada ponto é a profundidade, não a altura).
  // «OK» grava m.contorno num só passo do anular / refazer; com as alturas todas iguais o artigo volta a ser um retângulo.
  function formaVolume(m) {
    const pf0 = Model.perfil(m), W = 640, HP = 360, MG = 46, NOMES = {frente: "Frente", lado: "Lado", cima: "Cima"};
    let vista = pf0 ? m.contorno.vista : "frente", LW, HMAX, sc, arrasta = null, pedida = null;
    // HMAX = o máximo de cada ponto: a altura do artigo ou, visto de cima, a profundidade
    const medida = () => { LW = Math.round(vista === "lado" ? m.d : m.w); HMAX = Math.round(vista === "cima" ? m.d : m.h); sc = Math.min((W - 2 * MG) / LW, (HP - 2 * MG) / HMAX); };
    medida();
    let pts = (pf0 || [[0, HMAX], [LW, HMAX]]).map(q => [Math.round(q[0]), Math.round(q[1])]);
    const X = x => MG + x * sc, Y = y => HP - MG - y * sc;
    const corpo = $("#modal-body"); corpo.innerHTML = ""; $("#modal-title").textContent = "Forma do volume (sutado)";
    const tela = h("div", {id: "fv-tela", style: "touch-action:none;user-select:none", title: "Clique na linha vermelha (a de cima) para criar um ponto. Arraste um ponto para o mover, ao milímetro."});
    const lista = h("div", {id: "fv-lista", style: "display:grid;grid-template-columns:auto 1fr 1fr 1fr auto;gap:6px 8px;align-items:center;margin:10px 0;font-size:12px"}), msg = h("small", {class: "muted", id: "fv-msg"});
    const nota = h("p", {class: "note"}), vistas = h("div", {class: "seg", id: "fv-vista", style: "max-width:480px;margin-bottom:8px"});
    const reto = () => pts.every(q => q[1] === pts[0][1]);
    const acerta = () => {
      pts.sort((a, b) => a[0] - b[0]); pts[0][0] = 0; pts[pts.length - 1][0] = LW;
      pts.forEach((q, i) => { if (i && i < pts.length - 1) q[0] = clamp(Math.round(q[0]), pts[i - 1][0] + 10, LW - 10 * (pts.length - 1 - i)); q[1] = clamp(Math.round(q[1]) || 0, 50, HMAX); });
    };
    const mudaVista = v => {
      if (v === vista) return;
      // um só sutamento por artigo: outra vista substitui a forma que já estava desenhada (pede-se um segundo clique)
      if (!reto() && pedida !== v) { pedida = v; msg.textContent = "Mudar de vista apaga a forma desenhada (só há um sutamento por artigo). Clique outra vez em «" + NOMES[v] + "» para confirmar."; return; }
      vista = v; medida(); pts = [[0, HMAX], [LW, HMAX]]; desenha();
    };
    const desenha = () => {
      acerta(); pedida = null;
      const lado = vista === "lado", cima = vista === "cima", MED = cima ? "profundidade" : "altura";
      vistas.innerHTML = "";
      vistas.append(
        h("button", {class: lado || cima ? "" : "on", "data-vista": "frente", title: "Roupeiro por baixo de escadas, ou com o teto inclinado de um lado ao outro: a linha de cima vista de frente", onclick: () => mudaVista("frente")}, "Frente"),
        h("button", {class: lado ? "on" : "", "data-vista": "lado", title: "Sótão com o teto a descer para trás: a linha de cima vista de lado, da frente (à esquerda) para as costas (à direita). A frente do móvel continua a ser um retângulo", onclick: () => mudaVista("lado")}, "Lado"),
        h("button", {class: cima ? "on" : "", "data-vista": "cima", title: "Parede de trás em ângulo ou canto chanfrado: a linha de TRÁS do volume vista de cima, com a frente do móvel em baixo. A frente continua direita", onclick: () => mudaVista("cima")}, "Cima"),
        h("button", {"data-vista": "cima-frente", disabled: true, title: "Frente em ângulo (chanfro à frente, com portas rodadas): na próxima fase"}, "Cima · frente"));
      nota.textContent = cima ? "Linha de TRÁS do volume (a parede), vista de cima: a frente do móvel fica em baixo e é sempre direita. As costas acompanham a parede (uma por troço); teto, fundo e prateleiras são recortados; laterais e divisórias ficam menos fundas; portas e frentes não mudam. Os lados ficam direitos. A profundidade máxima é a do artigo (" + HMAX + " mm): para aumentar, mude primeiro a «Profund. P»."
        : (lado ? "Linha de cima do volume, vista de lado: a frente do móvel fica à esquerda e as costas à direita. O teto acompanha a rampa; laterais e divisórias são recortadas, as costas ficam mais baixas e as portas continuam retangulares."
        : "Linha de cima do volume, vista de frente. O teto e o rodateto acompanham a rampa; laterais, divisórias, costas e portas são recortadas.")
        + " O chão e os lados ficam direitos. A altura máxima é a do artigo (" + HMAX + " mm): para subir, mude primeiro a «Altura A».";
      const poli = [[0, 0], [LW, 0], ...[...pts].reverse()].map(q => X(q[0]) + "," + Y(q[1])).join(" ");
      let s = `<svg viewBox="0 0 ${W} ${HP}" width="100%" style="max-width:${W}px;display:block;margin:auto;background:#fbf8f3;border:1px solid #e0d6c8;border-radius:8px">` +
        `<rect x="${X(0)}" y="${Y(HMAX)}" width="${LW * sc}" height="${HMAX * sc}" fill="none" stroke="#b9ab99" stroke-dasharray="4 3"/>` +
        `<polygon points="${poli}" fill="#eadfce" stroke="#6b5847" stroke-width="1.2"/>`;
      pts.slice(1).forEach((b, i) => {
        const a = pts[i], len = Math.hypot(b[0] - a[0], b[1] - a[1]), ang = Math.abs(Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI), xy = `x1="${X(a[0])}" y1="${Y(a[1])}" x2="${X(b[0])}" y2="${Y(b[1])}"`;
        s += `<line ${xy} stroke="#b0402f" stroke-width="3"/><line data-seg="${i}" ${xy} stroke="transparent" stroke-width="18" style="cursor:copy"/>` +
          `<text x="${(X(a[0]) + X(b[0])) / 2}" y="${(Y(a[1]) + Y(b[1])) / 2 - 10}" text-anchor="middle" font-size="11" fill="#3d332a">${Math.round(len)} mm${ang > 0.05 ? " · " + ang.toFixed(1).replace(".", ",") + "°" : ""}</text>`;
      });
      pts.forEach((q, i) => { s += `<circle data-pt="${i}" cx="${X(q[0])}" cy="${Y(q[1])}" r="7" fill="#fff" stroke="#b0402f" stroke-width="2" style="cursor:grab"/>`; });
      s += `<text x="${X(0) - 6}" y="${Y(pts[0][1] / 2)}" text-anchor="end" font-size="11" fill="#3d332a">${pts[0][1]}</text>` +
        `<text x="${X(LW) + 6}" y="${Y(pts[pts.length - 1][1] / 2)}" font-size="11" fill="#3d332a">${pts[pts.length - 1][1]}</text>` +
        `<text x="${X(LW / 2)}" y="${Y(0) + 16}" text-anchor="middle" font-size="11" fill="#3d332a">${lado ? "frente ← " + LW + " mm (profundidade) → costas" : cima ? "frente do móvel · " + LW + " mm" : LW + " mm"}</text>`;
      tela.innerHTML = s + "</svg>";
      lista.innerHTML = "";
      lista.append(h("b", {}, "Ponto"), h("b", {}, lado ? "Distância à frente (mm)" : "Posição X (mm)"), h("b", {}, cima ? "Profundidade (mm)" : "Altura (mm)"), h("b", {}, cima ? "Ângulo (°)" : "Inclinação (°)"), h("span", {}));
      pts.forEach((q, i) => {
        const ponta = !i || i === pts.length - 1;
        const campo = (k, tip) => { const inp = h("input", {type: "number", value: q[k], step: 1, title: tip, "aria-label": tip});
          inp.addEventListener("change", () => { q[k] = +inp.value || 0; desenha(); }); return inp; };
        const ix = campo(0, ponta ? "Os dois cantos ficam nos lados do volume: só a " + MED + " muda" : lado ? "Distância deste ponto à frente do artigo, em mm" : "Distância deste ponto ao lado esquerdo do artigo, em mm");
        ix.disabled = ponta;
        // inclinação do troço que chega a este ponto: escrever o ângulo acerta a altura deste ponto
        const tipA = (cima ? "Ângulo da parede no troço que vem do ponto anterior até este, em graus (0 = paralela à frente; negativo = a aproximar-se da frente)" : "Inclinação do troço que vem do ponto anterior até este, em graus (negativa = a descer)") + ". Escrever aqui acerta a " + MED + " deste ponto";
        const a = i ? pts[i - 1] : null, ia = h("input", {type: "number", class: "fv-ang", step: 0.1, title: tipA, "aria-label": tipA, value: a ? +(Math.atan2(q[1] - a[1], q[0] - a[0]) * 180 / Math.PI).toFixed(1) : ""});
        if (!a) { ia.disabled = true; ia.title = "O primeiro ponto não tem troço antes dele"; }
        else ia.addEventListener("change", () => { q[1] = a[1] + Math.tan(clamp(+ia.value || 0, -89, 89) * Math.PI / 180) * (q[0] - a[0]); desenha(); });
        lista.append(h("span", {}, ponta ? (lado ? (i ? "Costas" : "Frente") : (i ? "Canto direito" : "Canto esquerdo")) : "Ponto " + i), ix, campo(1, (cima ? "Profundidade do volume neste ponto, a contar da frente do artigo" : "Altura do volume neste ponto, a contar do chão do artigo") + " (de 50 a " + HMAX + " mm)"), ia,
          h("button", {class: "btn small ghost", disabled: ponta ? true : null, title: ponta ? "Os cantos não se tiram: mude-lhes a " + MED : "Tirar este ponto", onclick: () => { pts.splice(i, 1); desenha(); }}, "×"));
      });
      const hs = pts.map(q => q[1]);
      msg.textContent = reto() ? "Retângulo (sem sutamento)." : (cima ? "Parede de trás em ângulo: profundidade de " : "Sutado" + (lado ? " para trás" : "") + ": altura de ") + Math.max(...hs) + " a " + Math.min(...hs) + " mm.";
    };
    const mm = ev => { const r = tela.firstChild.getBoundingClientRect(), k = W / r.width; return [((ev.clientX - r.left) * k - MG) / sc, (HP - MG - (ev.clientY - r.top) * k) / sc]; };
    tela.addEventListener("pointerdown", ev => {
      const d = ev.target.dataset || {};
      if (d.seg != null) {
        const i = +d.seg, a = pts[i], b = pts[i + 1], x = Math.round(mm(ev)[0]);
        if (x - a[0] < 10 || b[0] - x < 10) { msg.textContent = "Sem espaço para outro ponto aqui: tem de haver 10 mm entre pontos."; return; }
        pts.splice(i + 1, 0, [x, Math.round(a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]))]); arrasta = i + 1; desenha();
      } else if (d.pt != null) arrasta = +d.pt;
      if (arrasta != null) try { tela.setPointerCapture(ev.pointerId); } catch (e) {}
    });
    tela.addEventListener("pointermove", ev => {
      if (arrasta == null) return;
      const [x, y] = mm(ev), i = arrasta;
      if (i && i < pts.length - 1) pts[i][0] = clamp(Math.round(x), pts[i - 1][0] + 10, pts[i + 1][0] - 10);
      pts[i][1] = y; desenha();
    });
    for (const e of ["pointerup", "pointercancel"]) tela.addEventListener(e, () => { arrasta = null; });
    const fecha = () => $("#modal").close();
    corpo.append(vistas, nota, tela, lista, msg,
      h("div", {class: "row wrap", style: "justify-content:flex-end;margin-top:12px"},
        btn("Repor retângulo", () => { pts = [[0, HMAX], [LW, HMAX]]; desenha(); }, "ghost", "Volta ao retângulo do artigo (tira o sutamento)"),
        btn("Cancelar", fecha, "ghost", "Fecha sem mudar o artigo"),
        btn("OK", () => { fecha(); change(() => {
          const alto = Math.max(...pts.map(q => q[1]));
          if (vista === "cima") m.d = alto; else m.h = alto; // a altura (ou a profundidade) do artigo é sempre a do ponto maior (a caixa que envolve o volume)
          if (pts.every(q => q[1] === alto)) delete m.contorno; else m.contorno = {vista, pts: pts.map(q => [q[0], q[1]])};
        }); }, "primary", "Aplica a forma ao artigo (um passo no anular / refazer)")));
    desenha();
    ui.modalFn = null; $("#modal").showModal();
  }
  function opDialog(m, o) {
    const maqs = maquinas(), v = o ? {...o} : {d: "", maq: (maqs.find(x => x.codigo === "MANUAL") || maqs[0]).codigo, min: 0, q: 1};
    const corpo = $("#modal-body"); corpo.innerHTML = ""; $("#modal-title").textContent = o ? "Editar operação manual" : "Inserir operação manual";
    const iD = h("input", {type: "text", value: v.d, placeholder: "Ex.: cortar perfis de alumínio", "aria-label": "Descrição"});
    const iM = h("select", {"aria-label": "Máquina"}, ...maqs.map(x => h("option", {value: x.codigo, selected: x.codigo === v.maq ? true : null}, `${x.codigo} - ${x.nome}`)));
    const iT = h("input", {type: "number", value: v.min, min: 0, step: 1, "aria-label": "Tempo por unidade"}), iQ = h("input", {type: "number", value: v.q, min: 1, step: 1, "aria-label": "Quantidade"});
    const prev = h("p", {class: "note"}), err = h("p", {class: "conf"});
    const calc = () => { const mi = +iT.value || 0, q = +iQ.value || 1, t = (maqs.find(x => x.codigo === iM.value) || {}).custo_hora;
      prev.textContent = t == null || cliente() ? `${mi} min por unidade × ${q}. O custo é calculado pelo Martelo, com a tarifa da máquina.`
        : `Previsão para QT = 1: ${eur(mi * t / 60)}  (${mi} min/un × ${eur(t)}/h ÷ 60)` + (q !== 1 ? `  ·  Total para QT ${q}: ${eur(mi * q * t / 60)}` : ""); };
    [iM, iT, iQ].forEach(e => e.addEventListener("input", calc)); calc();
    const guarda = () => {
      const d = iD.value.trim(), mi = +iT.value, q = Math.max(1, Math.round(+iQ.value || 1));
      if (!d) { err.textContent = "A descrição é obrigatória."; return; }
      if (!(mi > 0)) { err.textContent = "Indique o tempo em minutos (maior do que 0)."; return; }
      $("#modal").close();
      change(() => { const n = {d, maq: iM.value, min: mi, q}; if (o) Object.assign(o, n); else (m.ops = m.ops || []).push({id: Model.uid("o"), ...n}); });
    };
    corpo.append(h("p", {class: "muted"}, "Trabalho avulso (manual, montagem, embalamento ou CNC). Indique o tempo de UMA unidade; o Martelo multiplica-o pela quantidade."),
      field("Descrição", iD), field("Máquina", iM), h("div", {class: "grid2"}, field("Tempo por unidade (min)", iT), field("Quantidade", iQ)), prev, err,
      h("div", {class: "row"}, btn("Guardar", guarda), btn("Cancelar", () => $("#modal").close(), "ghost")));
    $("#modal").showModal(); iD.focus();
  }
  // Ferragens diversas (colas, parafusos, cavilhas, tampas): um valor por cada peça cortada do artigo, sem ter de pensar nele
  // modelo da biblioteca em grande, ao lado do cartão
  function fechaZoomLib() { const z = document.getElementById("libzoom"); if (z) z.remove(); }
  function zoomLib(card, t) {
    fechaZoomLib();
    const r = card.getBoundingClientRect(), pr = document.querySelector("#left-panel").getBoundingClientRect(), W = 320, H = 400;
    const z = h("div", {id: "libzoom", style: `position:fixed;z-index:60;pointer-events:none;width:${W}px;left:${Math.min(window.innerWidth - W - 8, pr.right + 8)}px;top:${Math.max(8, Math.min(window.innerHeight - H - 8, r.top - 60))}px;background:#fffdf9;border:1px solid #d9c3ad;border-radius:12px;box-shadow:0 12px 36px #0003;padding:12px;font-size:12px`},
      h("div", {style: "height:250px;display:grid;place-items:center", html: svgFront(t.m, 290, 250)}),
      h("b", {style: "display:block;font-size:13px;margin-top:8px;word-break:break-word"}, t.n),
      h("div", {style: "color:#6d5f52;margin-top:3px"}, `A × L × P: ${dims3(t.m)}` + (t.code ? ` · Código: ${t.code}` : "")),
      h("div", {style: "margin-top:3px"}, resumoArtigo(t.m).trim()),
      t.L && t.L.nota ? h("div", {style: "margin-top:6px;padding:6px 8px;background:#f8efe2;border-radius:8px;white-space:pre-wrap"}, "Notas: " + t.L.nota) : null,
      h("div", {style: "color:#8a7c70;margin-top:6px"}, "Arraste para o 3D ou clique. Com uma zona escolhida, o clique mete-o dentro da zona."));
    document.body.append(z);
  }
  // resumo de um modelo da biblioteca, para o tooltip do cartão
  function resumoArtigo(m) {
    try {
      const c = {}; const conta = a => { (a.estrutura || []).forEach(o => { c[o.tipo] = (c[o.tipo] || 0) + (o.tipo === "portas" || o.tipo === "gavetas_ext" ? Math.max(1, +o.p.n || 1) : 1); });
        Model.walk(a.root, n => { (n.items || []).forEach(it => { c[it.tipo] = (c[it.tipo] || 0) + 1; }); if (n.sub) conta(n.sub); }); };
      conta(m);
      const p = (k, um, mais) => c[k] ? `${c[k]} ${c[k] > 1 ? mais : um}` : null;
      const l = [p("portas", "porta", "portas"), p("gavetas_ext", "gaveta exterior", "gavetas exteriores"), p("gaveta_int", "gaveta interior", "gavetas interiores"),
        p("prateleira", "prateleira", "prateleiras"), p("prateleira_fixa", "prateleira fixa", "prateleiras fixas"), p("varao", "varão", "varões"), c.pes ? "pés" : null, c.rodape || c.rodape_pvc ? "rodapé" : null].filter(Boolean);
      return l.length ? "\nLeva: " + l.join(" · ") : "";
    } catch (e) { return ""; }
  }
  function pecasDoArtigo(m) { return layouts.filter(l => (l.top === m || l.m === m) && !l.m.mmod).flatMap(l => l.L.parts).filter(p => p.cut).length; }
  function diversasEditor(m) {
    const DV = Model.CAT.diversas; if (!DV || !MP[DV.ref]) return null;
    const cent = m.div != null ? +m.div : +DV.cent, n = pecasDoArtigo(m), qt = Math.round(n * cent) / 100;
    return h("details", {class: "ptable so-interno", open: true}, h("summary", {}, "Ferragens diversas (colas, parafusos, cavilhas, tampas)"),
      field("Cêntimos por peça", num(cent, v => { if (v == null || +v === +DV.cent) delete m.div; else m.div = Math.max(0, +v); }, {min: 0, step: 1}),
        cent > 0 ? `${n} peças × ${cent} cênt. = ${eur(qt * (MP[DV.ref].preco || 1))} → ${qt} × «${MP[DV.ref].d}» (${DV.ref}) no custeio · conta as peças dos blocos lá dentro, uma só vez · 0 = não leva` : "0 = este artigo não leva ferragens diversas"));
  }
  function mirror(m) {
    Model.walk(m.root, n => { if (n.kids && n.dir === "v") { n.kids.reverse(); n.sizes.reverse(); } });
    m.estrutura.forEach(o => { if (o.tipo === "portas") o.p.dob = o.p.dob === "E" ? "D" : "E"; });
  }
  function partsTable(L) {
    const rows = L.parts.filter(p => p.cut);
    const t = h("details", {class: "ptable"}, h("summary", {}, `Lista de peças deste artigo (${rows.length})`));
    const tb = h("table", {}, h("tr", {}, h("th", {}, "Peça"), h("th", {}, "C × L × E"), h("th", {}, "Mat.")));
    rows.forEach(p => tb.append(h("tr", {}, h("td", {}, p.name + (p.cut.o && p.cut.o !== "0000" ? ` [${p.cut.o}]` : "")), h("td", {}, `${mm(p.cut.L)} × ${mm(p.cut.W)} × ${p.cut.T}`), h("td", {title: mpName(p.mat)}, p.mat))));
    const hw = {}; L.parts.forEach(p => (p.hw || []).forEach(x => { const k = (x.ref || "?") + "|" + x.n; hw[k] = hw[k] || {n: x.n, ref: x.ref, q: 0}; hw[k].q += x.q; }));
    if (Object.keys(hw).length) {
      tb.append(h("tr", {}, h("th", {}, "Ferragem"), h("th", {}, "Qt"), h("th", {}, "Ref.")));
      Object.values(hw).forEach(x => tb.append(h("tr", {}, h("td", {}, x.n), h("td", {}, Math.round(x.q * 100) / 100), h("td", {class: x.ref && MP[x.ref] && MP[x.ref].preco ? "" : "conf"}, x.ref || "a confirmar"))));
    }
    t.append(tb); return t;
  }

  // ---------- Preço ----------
  let shownTotal = 0, animT = null;
  function renderPrice() {
    const c = costNow, bar = $("#price-parts");
    bar.innerHTML = "";
    const parts = [["Placas", c.tot.placas], ["Orlas", c.tot.orlas], ["Ferragens", c.tot.ferragens], ["Acabamentos", c.tot.acabamentos], ["Produção", c.tot.producao], ["Margem " + P.margin + "%", c.margem]];
    if (P.adjust) parts.push(["Ajuste", +P.adjust]);
    parts.forEach(([n, v]) => bar.append(h("div", {class: "pp"}, h("small", {}, n), h("b", {}, eur(v)))));
    const conf = c.manual.length;
    if (noMartelo()) {
      $("#price-sub").textContent = P.modules.length ? P.modules.length + " artigos 3D · " + c.lines.length + " peças desenhadas" : "Sem artigos 3D para validar";
      return;
    }
    $("#price-sub").textContent = `${P.modules.reduce((s, m) => s + (m.qty || 1), 0)} artigos · ${c.lines.length} peças · ${conf ? conf + " a confirmar" : "tudo com referência"}`;
    const prev = ui.lastTotal; ui.lastTotal = c.total;
    if (prev != null && Math.abs(prev - c.total) > 0.005) {
      const d = c.total - prev, el = $("#delta");
      el.textContent = (d > 0 ? "+" : "−") + eur(Math.abs(d)); el.className = "delta show " + (d > 0 ? "up" : "down");
      clearTimeout(el._t); el._t = setTimeout(() => el.classList.remove("show"), 1800);
    }
    const from = shownTotal, to = c.total, t0 = performance.now();
    cancelAnimationFrame(animT);
    const step = now => { const k = Math.min(1, (now - t0) / 380); shownTotal = from + (to - from) * (1 - Math.pow(1 - k, 3)); $("#total").textContent = eur(shownTotal); if (k < 1) animT = requestAnimationFrame(step); };
    animT = requestAnimationFrame(step);
  }
  function showCost() {
    if (window.MARTELO_CFG?.custos) return window.MARTELO_CFG.custos();
    const c = costNow, M = $("#modal-body"); M.innerHTML = "";
    $("#modal-title").textContent = "Custeio e lista de peças";
    const t = h("table", {class: "big"}, h("tr", {}, ...["Artigo", "Peça", "Material", "Comp.", "Larg.", "Esp.", "Orlas", "Qt", "€"].map(x => h("th", {}, x))));
    c.lines.forEach(l => t.append(h("tr", {}, h("td", {}, l.mod), h("td", {}, l.name), h("td", {title: mpName(l.mat)}, l.mat), h("td", {}, l.L), h("td", {}, l.W), h("td", {}, l.T), h("td", {}, `[${l.o}]`), h("td", {}, l.q), h("td", {}, eur(l.c * l.q)))));
    const hw = h("table", {class: "big"}, h("tr", {}, ...["Ferragem", "Ref.", "Usada em", "Qt", "Un.", "€"].map(x => h("th", {}, x))));
    Object.values(c.hw).forEach(x => { const S = MP[x.ref]; hw.append(h("tr", {}, h("td", {}, S.d), h("td", {}, x.ref), h("td", {}, [...x.grupos].join(", ")), h("td", {}, (Math.round(x.q * 100) / 100).toLocaleString("pt-PT")), h("td", {}, S.un), h("td", {}, eur(x.q * S.preco * (1 + (S.desp || 0)))))); });
    M.append(h("div", {class: "kpis"}, ...[["Custo", c.custo], ["Margem", c.margem], ["Ajuste", +P.adjust || 0], ["Total s/ IVA", c.total]].map(([n, v]) => h("div", {}, h("small", {}, n), h("b", {}, eur(v))))));
    if (c.manual.length) M.append(h("div", {class: "warnbox"}, h("b", {}, "A confirmar (sem referência ou sem preço; preço à mão no custeio): "), c.manual.map(x => `${x.mod}: ${x.name}` + (x.q > 1 ? ` (×${Math.round(x.q * 100) / 100})` : "")).join(" · ")));
    M.append(h("h4", {}, "Ferragens"), hw, h("h4", {}, "Peças (placa)"), t);
    M.append(h("div", {class: "row"}, btn("Copiar peças para Excel", () => {
      const tsv = ["Artigo\tPeça\tMaterial\tComp\tLarg\tEsp\tOrla\tQt"].concat(c.lines.map(l => [l.mod, l.name, l.mat, l.L, l.W, l.T, "[" + l.o + "]", l.q].join("\t"))).join("\n");
      navigator.clipboard.writeText(tsv).then(() => toast("Copiado: cole no Excel"));
    }), h("span", {class: "muted"}, `Estimativa de ensaio com ${Object.keys(MP).length} Matérias-Primas ativas do Martelo. Não substitui o custeio do Martelo.`)));
    ui.modalFn = null; $("#modal").showModal();
  }

  // ---------- Avisos ----------
  function renderWarnings() {
    const w = $("#warn"), n = warns.filter(x => x.level !== "info").length;
    w.innerHTML = "";
    w.append(h("button", {class: "wchip " + (warns.some(x => x.level === "erro") ? "err" : n ? "warn" : "ok"), onclick: () => w.classList.toggle("open")},
      warns.length ? `${warns.some(x => x.level === "erro") ? "⛔" : "⚠"} ${warns.length} ${warns.length === 1 ? "aviso" : "avisos"}` : P.modules.length ? "✓ Sem avisos geométricos" : "Sem desenho"));
    const list = h("div", {class: "wlist"});
    warns.forEach(x => list.append(h("div", {class: "witem " + x.level, onclick: () => { if (x.sel) { sel = x.sel; render(); } }},
      h("span", {}, x.text), x.fix ? h("button", {class: "btn small", onclick: ev => { ev.stopPropagation(); runFix(x.fix); }}, x.fix.label) : null)));
    // segunda pastilha, ao lado: lembretes «Falta alguma coisa?» (só aparece quando há algum)
    const fa = faltas();
    if (fa.length) w.append(h("button", {class: "wchip lemb", title: "Lembretes do desenho: coisas que costumam fazer falta (puxador, rodapé, interior). Não bloqueiam nada. Clique para ver a lista", onclick: () => w.classList.toggle("openf")}, `Falta alguma coisa? (${fa.length})`));
    else w.classList.remove("openf");
    w.append(list);
    if (fa.length) w.append(h("div", {class: "wlist fl"}, ...fa.map(x => h("div", {class: "witem info", title: "Clique para escolher no desenho", onclick: () => { sel = x.sel; render(); }}, h("span", {}, x.text)))));
  }
  // ---------- Ecrã de entrada: projeto sem artigos ----------
  // Cartões com modelos da biblioteca que já existe (primeiro os do utilizador, depois os de fábrica) e o «Móvel vazio».
  // Um clique cria o artigo como o cartão da Biblioteca. Desaparece quando há artigos.
  function renderInicio() {
    let box = $("#inicio");
    if (P.modules.length) { if (box) box.remove(); return; }
    if (!box) { box = h("div", {id: "inicio"}); vp.append(box); }
    box.innerHTML = "";
    const daLib = L => ({n: L.n, m: L.m, make: () => Object.assign(clone(L.m), {libId: L.id})});
    const meus = lib.filter(L => !L.oculto && !L.fab);
    const modelos = [...meus.filter(L => L.cat === "Roupeiros"), ...meus.filter(L => L.cat !== "Roupeiros")].map(daLib)
      .concat(NA_BIBLIOTECA.filter(k => k !== "vazio" && Model.TEMPLATES[k]).map(k => ({n: Model.TEMPLATES[k].n, m: Model.TEMPLATES[k].make(), make: Model.TEMPLATES[k].make})),
        lib.filter(L => !L.oculto && L.fab).map(daLib)).slice(0, 9);
    const cartao = (t, nome, medidas) => h("button", {class: "libcard", "aria-label": nome, title: `Cria um artigo a partir de «${nome}». Depois muda-se tudo: medidas, portas e interior`,
      onclick: () => insertModule(t.make(), null)}, h("div", {class: "thumb", html: svgFront(t.m, 110, 78)}), h("b", {}, nome), h("small", {}, medidas));
    box.append(h("h2", {}, "Começar por um modelo"),
      h("p", {class: "muted"}, "Este orçamento ainda não tem artigos. Escolha um modelo: entra com estas medidas e depois muda-se tudo. ",
        btn("Ver a biblioteca toda ›", () => { ui.left = "lib"; renderLeft(); }, "ghost", "Abre o separador «Biblioteca», à esquerda, com todos os modelos e a pesquisa")),
      h("div", {class: "libgrid"}, ...modelos.map(t => cartao(t, t.n, "A × L × P: " + dims3(t.m) + " mm")),
        cartao({m: Model.TEMPLATES.vazio.make(), make: Model.TEMPLATES.vazio.make}, "Móvel vazio", "para construir peça a peça")));
  }
  function renderTop() {
    document.querySelectorAll("[data-view]").forEach(b => b.classList.toggle("on", b.dataset.view === ui.view));
    document.querySelectorAll("[data-doors]").forEach(b => b.classList.toggle("on", b.dataset.doors === ui.doorMode));
    $("#t-cotas").classList.toggle("on", ui.cotas); $("#t-zonas").classList.toggle("on", mostrarZonas()); $("#t-snap").classList.toggle("on", ui.snap); $("#t-fronts").classList.toggle("on", ui.hideFronts);
    document.querySelectorAll("[data-pick]").forEach(b => b.classList.toggle("on", b.dataset.pick === ui.pick));
    $("#t-wire").classList.toggle("on", ui.wire); $("#t-iso").classList.toggle("on", !!ui.isolate); $("#t-ver").classList.toggle("on", !!anyHidden());
    $("#t-undo").disabled = !hist.length; $("#t-redo").disabled = !redo.length;
    $("#t-cliente").classList.toggle("on", cliente());
    $("#ptitle").textContent = P.title; $("#pclient").textContent = P.client;
  }

  // ---------- Diversos ----------
  let hintT;
  function hint(t) { const e = $("#hint"); e.textContent = t; e.classList.add("show"); clearTimeout(hintT); hintT = setTimeout(() => e.classList.remove("show"), 1600); }
  let toastT;
  function toast(t) { const e = $("#toast"); e.textContent = t; e.classList.add("show"); clearTimeout(toastT); toastT = setTimeout(() => e.classList.remove("show"), 2200); }
  function exportJSON() { const a = h("a", {href: URL.createObjectURL(new Blob([JSON.stringify({projeto: P, biblioteca: lib}, null, 1)], {type: "application/json"})), download: "SIMULADOR_" + P.title.replace(/\W+/g, "_") + ".json"}); a.click(); }
  function importJSON() {
    const i = h("input", {type: "file", accept: ".json"});
    i.onchange = () => i.files[0].text().then(t => { const o = JSON.parse(t), pr = o.projeto || o; if (![2, 3, 4, 5].includes(pr.versao)) return toast("Ficheiro da v1: o formato mudou, não dá para abrir aqui"); change(() => { P = Model.migrate(pr); if (o.biblioteca) lib = o.biblioteca; sel = null; }); toast("Importado"); });
    i.click();
  }

  document.querySelectorAll("[data-left]").forEach(b => b.onclick = () => { ui.left = b.dataset.left; renderLeft(); });
  document.querySelectorAll("[data-view]").forEach(b => b.onclick = () => setView(b.dataset.view));
  document.querySelectorAll("[data-doors]").forEach(b => b.onclick = () => { ui.doorMode = b.dataset.doors; render(); });
  const PICKN = {auto: "automático: artigo, depois bloco, depois peça", artigo: "o clique escolhe o artigo (outra vez: o bloco)", zona: "o clique escolhe a zona (outra vez: a que está atrás)", peca: "o clique escolhe logo a peça"};
  document.querySelectorAll("[data-pick]").forEach(b => b.onclick = () => { ui.pick = b.dataset.pick; renderTop(); toast("Escolher: " + PICKN[ui.pick]); });
  $("#t-cotas").onclick = () => { ui.cotas = !ui.cotas; render(); };
  $("#t-zonas").onclick = () => { if(ui.view==="plan") ui.zonasPlanta=!ui.zonasPlanta; else ui.zonas = !ui.zonas; render(); };
  $("#t-snap").onclick = () => { ui.snap = !ui.snap; renderTop(); toast(ui.snap ? "Grelha de 32 mm ligada" : "Grelha desligada (posições ao mm)"); };
  $("#t-undo").onclick = undo; $("#t-redo").onclick = redoIt;
  // modo cliente: fica guardado como as larguras das colunas (memória local da página, quando existe)
  function modoCliente(on) {
    document.body.classList.toggle("modo-cliente", on);
    try { if (on) localStorage.setItem("cfg3d_cliente", "1"); else localStorage.removeItem("cfg3d_cliente"); } catch (e) { /* sem memória local */ }
    render(); toast(on ? "Modo cliente ligado: só o preço (F9 desliga)" : "Modo cliente desligado: custos e margens à vista");
  }
  $("#t-cliente").onclick = () => modoCliente(!cliente());
  addEventListener("keydown", e => { if (e.key === "F9") { e.preventDefault(); modoCliente(!cliente()); } }, true);
  try { if (localStorage.getItem("cfg3d_cliente")) document.body.classList.add("modo-cliente"); } catch (e) { /* sem memória local */ }
  $("#t-fronts").onclick = () => { ui.hideFronts = !ui.hideFronts; render(); toast(ui.hideFronts ? "Frentes de gaveta escondidas: vê-se a caixa da gaveta" : "Frentes de gaveta à vista"); };
  $("#t-vs").onclick = showVS; $("#t-rot").onclick = rotateSel;
  $("#t-wire").onclick = () => { ui.wire = !ui.wire; render(); toast(ui.wire ? "Só linhas: vê-se o interior (W)" : "Peças cheias"); };
  $("#t-iso").onclick = () => toggleIsolate(); $("#t-ver").onclick = openVer;
  $("#t-fit").onclick = () => view.fit();
  $("#t-zin").onclick = () => view.zoom(0.85); $("#t-zout").onclick = () => view.zoom(1.18);
  $("#t-photo").onclick = () => { const a = h("a", {href: view.snapshot(), download: "SIMULADOR_vista.png"}); a.click(); };
  $("#cost-btn").onclick = showCost;
  $("#modal-close").onclick = () => $("#modal").close();
  $("#help").onclick = () => $("#helpdlg").showModal();
  $("#help-close").onclick = () => $("#helpdlg").close();

  const ICONS = window.SIM_ICONS || {}; ICONS.lateral_acab = ICONS.lateral_acab || ICONS.lateral;
  render(); view.fit();
  if (!localStorage.getItem(KEY + "-seen")) { setTimeout(() => $("#helpdlg").showModal(), 500); localStorage.setItem(KEY + "-seen", "1"); }
  semearLib();
  window.SIM = {caminhoZona, setKidSize: (m, parent, index, v) => change(() => setKidSize(m, parent, index, v)), estadoAresta: (a, end) => estadoAresta(edgePart(), a, end), poeAresta: (a, end, v, iman) => { const t = target(sel, true); return t ? poeAresta(t.adj, a, end, v, iman) : null; }, coresArestas: () => coresArestas(target(sel)), edgePart: () => edgePart(),
    get P() { return P; }, set P(v) { P = Model.migrate(v); sel = null; }, get sel() { return sel; }, set sel(v) { sel = v; }, get layouts() { return layouts; }, get cost() { return costNow; }, get warns() { return warns; }, get lib() { return lib; }, set lib(v) { lib = Array.isArray(v) ? v : []; semearLib(); },
    change, refPicker, copiaParaLib, limpaHistorico() { hist = []; redo = []; },
    variantesDaVersao(id) { variants = load(KEY + "-var-" + id) || []; versaoVar = "-" + id; },
    view, render, renderLeft, Model, faltas, formaVolume, undo, redoIt, colunasDe, aplicarInterior, pecasDoArtigo, target, partsOf, addItem, addStruct, divideLeaf, insertInZone, insertModule, leafById, ui, moveIntoZone, extractSub, openCtx, clickAt, copyZone, pasteZone, joinZones, searchMP};
})();
