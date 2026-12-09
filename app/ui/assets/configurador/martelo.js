// GERADO por LE_CLAUDE\...\SIMULADOR_3D\construir_martelo.py — não editar aqui: a fonte é o simulador.
"use strict";
// Ligação do configurador 3D ao Martelo (só corre dentro da janela «Configurar 3D» do programa).
// O desenho de cada artigo é traduzido para a «configuração» que o Martelo sabe montar
// (app/domain/configurador_traducao.py): peças da Biblioteca de peças, por código, dentro de zonas.
// O preço que vale é o do custeio do Martelo: aqui não se fazem contas de preço.

(() => {
  if (!window.SIM) { // o 3D não arrancou (por exemplo, placa gráfica sem WebGL): dizer porquê e deixar voltar
    document.body.insertAdjacentHTML("afterbegin", '<div style="position:fixed;inset:0;z-index:99;background:#fbf7f1;padding:40px;font:16px system-ui"><h2>O desenho 3D não arrancou neste computador</h2><p>O ecrã novo precisa de gráficos 3D (WebGL), que aqui não estão disponíveis.</p><p><a href="../passos/passos.html">‹ Voltar aos passos e materiais</a></p></div>');
    return;
  }
  const S = window.SIM, M = S.Model, T = M.T;
  let B = null, nid = 0, IDS = {}, CODIGO = "", gT = null;
  const pend = {};
  const pede = (acao, dados = {}) => new Promise((ok, no) => { const id = ++nid; pend[id] = [ok, no]; B.pedir(id, acao, JSON.stringify(dados)); });
  function resposta(id, texto) {
    const p = pend[id]; if (!p) return; delete pend[id];
    let r; try { r = JSON.parse(texto); } catch (e) { return p[1](new Error("resposta ilegível do Martelo")); }
    if (r.erro) p[1](new Error(r.erro)); else p[0](r.ok);
  }
  const h = (tag, attrs = {}, ...kids) => {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) { if (k === "class") e.className = v; else if (k.startsWith("on")) e.addEventListener(k.slice(2), v); else if (k === "html") e.innerHTML = v; else if (v != null && v !== false) e.setAttribute(k, v); }
    for (const k of kids.flat()) if (k != null && k !== false) e.append(k.nodeType ? k : document.createTextNode(k));
    return e;
  };
  const eur = v => (v || 0).toLocaleString("pt-PT", {minimumFractionDigits: 2, maximumFractionDigits: 2}) + " €";
  const r1 = v => Math.round(v * 10) / 10;

  // ---------- do desenho para a configuração ----------
  // variante escolhida de uma peça (campo «vm» do catálogo = peças da Biblioteca do Martelo)
  const PADRAO = {remate_v: "REMATE_VERTICAL_2220", lateral_acab: "LATERAL_ACABAMENTO_2222", rodape: "RODAPE_2200", rodateto: "RODATETO_2200"};
  function variante(o, tipo) {
    const t = T[tipo], vm = (t && t.vm) || []; if (!vm.length) return null;
    const escolhida = vm.find(v => v.cod === o.vm); if (escolhida) return escolhida;
    if (!o.orla && PADRAO[tipo]) { const v = vm.find(x => x.cod === PADRAO[tipo]); if (v) return v; }
    const orla = String(o.orla || t.orla || "0000"), p = o.p || {};
    const tirada = g => !!((o.ferr || {})[g] || {}).off;
    const serve = v => Object.entries(v.set || {}).every(([k, x]) => (p[k] == null ? ((t.params || {})[k] || {}).def : p[k]) === x)
      && (v.on || []).every(g => !tirada(g)) && (v.off || []).every(tirada);
    const mesma = vm.filter(v => v.orla === orla);
    return mesma.find(v => serve(v) && !v.un) || mesma.find(serve) || mesma[0] || vm.find(serve) || vm[0];
  }
  const DIVISOR = {v: "DIVISORIA", d: "PAINEL"};
  const PT = {prateleira: "PRATELEIRA_AMOVIVEL", teto: "TETO", fundo: "FUNDO"};
  const TIPO_DIV = {DIVISORIA: "divisoria", PAINEL: "painel", PRATELEIRA_AMOVIVEL: "prateleira", PRATELEIRA_FIXA: "prateleira_fixa", TETO: "teto", FUNDO: "fundo"};

  function configDe(m) {
    const fl = S.layouts.find(l => l.m === m); if (!fl) throw new Error("artigo sem desenho");
    const L = fl.L, avisos = [], estrutura = [], pecas = [], divisores = {};
    let n = 0;
    const id = cod => { if (IDS[cod] == null) { avisos.push(`«${cod}» não existe na Biblioteca de peças do Martelo`); return null; } return IDS[cod]; };
    const fora = txt => avisos.push(txt + ": fora da biblioteca, falta orçamentar à mão");
    const junta = (lista, cod, extra = {}) => { const pid = cod && id(cod); if (pid) lista.push({u: "c" + (++n), peca_id: pid, ...extra}); };

    // peças de estrutura de um artigo (o próprio, ou um bloco dentro de uma zona)
    function estruturaDe(art, layout, lista, extra) {
      for (const o of art.estrutura) {
        const t = T[o.tipo], v = variante(o, o.tipo), cod = v && v.cod;
        if (o.tipo === "portas") {
          const portas = layout.parts.filter(p => p.role === "door" && p.inst === o.id && p.cut), grupos = {};
          portas.forEach(p => { const k = Math.round(p.cut.L) + "x" + Math.round(p.cut.W); (grupos[k] = grupos[k] || {c: Math.round(p.cut.L), l: Math.round(p.cut.W), q: 0}).q++; });
          Object.values(grupos).forEach(g => junta(lista, cod || "PORTA_SIMPLES+DOBRADICA+PUXADOR", {...extra, qt: g.q, comp: g.c, larg: g.l}));
        } else if (o.tipo === "gavetas_ext") {
          const fr = layout.parts.filter(p => p.role === "front" && p.inst === o.id && p.cut);
          if (fr.length) junta(lista, cod || "GAVETA_CAIXA_MADEIRA+PUXADOR", {...extra, qt: fr.length, comp: Math.round(fr[0].cut.W), larg: Math.round(fr[0].cut.L)});
        } else if (o.tipo === "painel") {
          const p = layout.parts.find(x => x.inst === o.id && x.cut);
          if (p) junta(lista, cod, {...extra, qt: 1, comp: Math.round(p.cut.L), larg: Math.round(p.cut.W)});
        } else if (o.tipo === "pes") {
          const fundo = art.estrutura.find(x => x.tipo === "fundo"), vf = fundo && variante(fundo, "fundo");
          if (!(vf && /\+PES/.test(vf.cod))) { const q = layout.parts.flatMap(p => p.hw || []).find(x => x.grupo === "pe"); junta(lista, "PES", {...extra, qt: q ? Math.round(q.q) : 4}); }
        } else if (["portas_correr", "rodape_pvc", "recorte_pilar", "recorte_viga"].includes(o.tipo)) fora(t.n);
        else if (cod) junta(lista, cod, {...extra, qt: 1});
        else fora(t ? t.n : o.tipo);
      }
    }
    estruturaDe(m, L, estrutura, {});

    // árvore de zonas
    function no(node, layout) {
      if (!node.kids) {
        const zona = node.id;
        if (node.sub) { const sl = S.layouts.find(l => l.m === node.sub); if (sl) { estruturaDe(node.sub, sl.L, pecas, {zona}); itensDe(node.sub.root, sl.L, zona, true); } }
        else itensDe(node, layout, zona, false);
        return {id: node.id};
      }
      const divisor = node.virt ? "VIRTUAL" : node.dir === "h" ? (PT[node.pt] || "PRATELEIRA_FIXA") : DIVISOR[node.dir];
      const info = layout.nodes[node.id];
      const divisao = node.kids.map((_, i) => { const z = node.sizes[i]; return z ? (z < 0.5 ? "0" : r1(z) + "mm") : String((node.ratio || [])[i] || 1); }).join(":");
      if (divisor !== "VIRTUAL") node.kids.slice(0, -1).forEach((_, i) => {
        const sx = (node.sx || {})[i] || {}, tp = TIPO_DIV[divisor], v = variante({orla: sx.orla, vm: sx.vm}, tp);
        const pid = v && id(v.cod); if (pid) divisores[node.id + ":" + i] = {peca_id: pid};
      });
      void info;
      return {id: node.id, sentido: {v: "V", h: "H", d: "P"}[node.dir], divisao, divisor, filhos: node.kids.map(k => no(k, layout))};
    }
    // peças do interior de uma zona; num bloco, todas as zonas do bloco contam para a zona de fora
    function itensDe(node, layout, zona, dentroDeBloco) {
      const folhas = []; M.walk(node, x => { if (x.items) folhas.push(x); });
      for (const f of folhas) {
        const z = dentroDeBloco ? zona : f.id, conta = {};
        for (const it of f.items) {
          const t = T[it.tipo];
          if (it.tipo === "prateleira") { const v = variante(it, "prateleira"); conta[v.cod] = (conta[v.cod] || 0) + 1; }
          else if (it.tipo === "varao") junta(pecas, "VARAO+SUPORTES", {zona: z, qt: 1, comp: "LM"});
          else if (it.tipo === "gaveta_int") { const v = variante(it, "gaveta_int"); junta(pecas, (v && v.cod) || "GAVETA_CAIXA_MADEIRA", {zona: z, qt: 1, comp: Math.round(+it.p.alt || 180), larg: "LM"}); }
          else if (it.tipo === "led") { junta(pecas, "CALHA_LED", {zona: z, qt: it.p.orient === "V" && it.p.lado === "A" ? 2 : 1, comp: it.p.orient === "V" ? "HM" : "LM"}); avisos.push("Fita LED: só entrou a calha; transformador, cabos e sensor juntam-se no custeio (módulo «SISTEMA ILUMINACAO LED»)"); }
          else if (it.tipo === "calceiro") junta(pecas, "ACESSORIOS_PORTA_CALCAS", {zona: z, qt: 1});
          else fora(t ? t.n : it.tipo);
        }
        for (const [cod, q] of Object.entries(conta)) junta(pecas, cod, {zona: z, qt: q});
      }
    }
    const r = L.rect, temInterior = r.w >= 1 && r.h >= 1 && r.d >= 1; // ex.: um gaveteiro não tem interior livre
    const arvore = temInterior ? no(m.root, L) : undefined;
    const linhas = [m.name.toUpperCase(), ...new Set(avisos)].join("\n- ");
    return {
      config: {
        codigo: String(m.name).slice(0, 20), nome: m.name, qt: m.qty || 1, H: Math.round(m.h), L: Math.round(m.w), P: Math.round(m.d),
        descricao: m.note ? m.name.toUpperCase() + "\n- " + m.note : m.name.toUpperCase(),
        interior: temInterior ? {x: r1(r.x), y: r1(r.y), z: r1(r.z), largura: r1(r.w), altura: r1(r.h), profundidade: r1(r.d)} : undefined,
        espessura_divisor: M.esp(M.vsGet(S.P, m, "corpo")),
        arvore, estrutura, divisores, pecas,
        desenho: JSON.parse(JSON.stringify(m)), // o desenho completo, para o reabrir mais tarde tal como estava
      },
      avisos: [...new Set(avisos)], resumo: linhas,
    };
  }

  window.MARTELO_CFG = {configDe, ids: mapa => { IDS = mapa; }};
  if (!(window.qt && window.QWebChannel)) return; // fora do Martelo (HTML aberto à mão): só fica a tradução, para testes

  // ---------- ecrã ----------
  const css = h("style", {html: `
#mt-bar{position:fixed;top:10px;left:50%;transform:translateX(-50%);z-index:60;display:flex;gap:8px;align-items:center;background:#2b241f;color:#fff;padding:7px 10px;border-radius:12px;box-shadow:0 6px 20px #0003;font-size:13px}
#mt-bar b{margin:0 6px 0 2px}#mt-bar button{border:0;border-radius:8px;padding:7px 12px;font:inherit;cursor:pointer;background:#f3ebe0;color:#2b241f}
#mt-bar button.p{background:#b0402f;color:#fff}#mt-bar button:disabled{opacity:.5;cursor:default}
#mt-bar small{opacity:.8;max-width:340px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mt-t{width:100%;border-collapse:collapse;margin:8px 0}.mt-t td,.mt-t th{padding:7px 8px;border-bottom:1px solid #e6ddd0;text-align:left;vertical-align:top}
.mt-t .n{text-align:right;white-space:nowrap}.mt-av{color:#9a5b00;font-size:12.5px}.mt-ok{color:#2e7d4f}.mt-er{color:#b0402f}`});
  document.head.append(css);
  const estado = h("small", {}, "a ligar ao Martelo…");
  const bPreco = h("button", {title: "Pede ao custeio do Martelo o preço de cada artigo, sem gravar nada", onclick: () => correr(false)}, "Preço do Martelo");
  const bCriar = h("button", {class: "p", title: "Cria no orçamento os artigos que ainda não foram criados (itens normais, com as linhas de custeio)", onclick: () => correr(true)}, "Criar no Martelo");
  const bVoltar = h("button", {title: "Passos, leitura do desenho com IA e materiais do orçamento", onclick: () => { guardaJa(); location.href = "../passos/passos.html"; }}, "‹ Passos e materiais");
  const bar = h("div", {id: "mt-bar"}, bVoltar, h("b", {}, "Martelo"), estado, bPreco, bCriar);
  document.body.append(bar);
  const diz = t => { estado.textContent = t; estado.title = t; if (B) B.dizer(t); };

  async function correr(criar) {
    const mods = S.P.modules; if (!mods.length) return diz("Ainda não há artigos: arraste um da Biblioteca");
    bPreco.disabled = bCriar.disabled = true;
    const linhas = [];
    for (const m of mods) {
      const linha = {m, avisos: []};
      try {
        const c = configDe(m); linha.avisos = c.avisos;
        if (criar && m.martelo && m.martelo.item_id) { linha.preco = m.martelo.preco; linha.nota = "já criado (item " + m.martelo.item_id + ")"; }
        else {
          diz(`${criar ? "A criar" : "A calcular"} ${m.name}…`);
          const r = await pede(criar ? "cfg_criar" : "cfg_simular", {config: c.config});
          linha.preco = r.preco; linha.custo = r.custo; linha.n = r.linhas.length; linha.avisos = linha.avisos.concat(r.avisos || []);
          linha.semMat = [...new Set(r.linhas.filter(l => (l.tipo === "PECA" || l.tipo === "FERRAGEM") && !l.ref).map(l => l.cod))];
          if (criar) { m.martelo = {item_id: r.item_id, preco: r.preco}; linha.nota = "criado (item " + r.item_id + ")" + (r.desenho_guardado === false ? " · desenho não guardado (falta a migração)" : ""); }
          else m.martelo_preco = r.preco;
        }
      } catch (e) { linha.erro = e.message; }
      linhas.push(linha);
    }
    bPreco.disabled = bCriar.disabled = false;
    if (criar) { guardaJa(); S.render(); }
    mostrar(linhas, criar);
  }
  function mostrar(linhas, criou) {
    const total = linhas.reduce((s, l) => s + (l.preco || 0) * (l.m.qty || 1), 0);
    diz(`${criou ? "Criado" : "Preço do Martelo"}: ${eur(total)}`);
    const corpo = document.querySelector("#modal-body"); corpo.innerHTML = "";
    document.querySelector("#modal-title").textContent = (criou ? "Criado no Martelo" : "Preço do Martelo") + " · " + CODIGO;
    const t = h("table", {class: "mt-t"}, h("tr", {}, h("th", {}, "Artigo"), h("th", {}, "A × L × P"), h("th", {}, "Linhas"), h("th", {class: "n"}, "Preço unit."), h("th", {}, "Notas")));
    linhas.forEach(l => t.append(h("tr", {},
      h("td", {}, h("b", {}, l.m.name), l.m.qty > 1 ? ` × ${l.m.qty}` : ""), h("td", {}, `${l.m.h} × ${l.m.w} × ${l.m.d}`), h("td", {}, l.n || ""),
      h("td", {class: "n"}, l.erro ? "—" : eur(l.preco)),
      h("td", {}, l.erro ? h("div", {class: "mt-er"}, "Não deu: " + l.erro) : null, l.nota ? h("div", {class: "mt-ok"}, l.nota) : null,
        (l.semMat || []).length ? h("div", {class: "mt-av"}, "Sem material no ValueSet: " + l.semMat.join(", ")) : null,
        ...l.avisos.map(a => h("div", {class: "mt-av"}, a))))));
    corpo.append(h("p", {class: "muted"}, criou ? "Os artigos ficaram como itens normais no orçamento. Pode continuar no custeio do Martelo." : "É o preço do custeio verdadeiro, com os materiais do orçamento. Nada foi gravado."),
      t, h("p", {}, h("b", {}, "Total: " + eur(total))),
      h("p", {class: "muted"}, "A estimativa da barra de baixo é do simulador e serve só de guia. O que vale é este preço."));
    document.querySelector("#modal").showModal();
  }

  // ---------- rascunho (fica neste computador, por orçamento) ----------
  function guardaJa() { clearTimeout(gT); if (B) pede("cfg_guardar", {projeto: S.P}).catch(() => {}); }
  window.guardaJa = guardaJa;
  window.SIM_ON_SAVE = () => { clearTimeout(gT); gT = setTimeout(guardaJa, 900); };

  async function iniciar() {
    try {
      const d = await pede("cfg_inicio");
      IDS = d.pecas || {}; CODIGO = d.codigo || "";
      if (d.rascunho && d.rascunho.projeto) S.P = d.rascunho.projeto;
      else { const p = M.newProject(); p.modules = []; p.title = "Orçamento " + CODIGO; p.client = d.cliente || ""; p.wall.len = 3000; S.P = p; }
      S.render(); S.view.fit();
      const dlg = document.querySelector("#helpdlg"); if (dlg && dlg.open) dlg.close();
      diz(`${CODIGO} · ${Object.keys(IDS).length} peças da Biblioteca`);
    } catch (e) { diz("Sem ligação ao Martelo: " + e.message); }
  }
  new QWebChannel(qt.webChannelTransport, c => { B = c.objects.martelo; B.resposta.connect(resposta); iniciar(); });
})();
