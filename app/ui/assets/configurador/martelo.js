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
  let B = null, nid = 0, IDS = {}, CODIGO = "", gT = null, MODS = [], MAQ = []; // MODS: Biblioteca de Módulos do Martelo; MAQ: máquinas das operações manuais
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
  const PADRAO = {remate_v: "REMATE_VERTICAL_2220", lateral_acab: "LATERAL_ACABAMENTO_2222", rodape: "RODAPE_2200", rodateto: "RODATETO_2200", guarnicao: "GUARNICAO_PRODUZIDA_2222", guarnicao_aba: "ENCHIMENTO_GUARNICAO_2000"};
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
  // chaves do ValueSet: a do desenho -> as do Martelo (a primeira é a que se lê do orçamento)
  const VSMAP = {
    corpo: ["MATERIAL_LATERAIS", "MATERIAL_CAIXOTE", "MATERIAL_FUNDOS", "MATERIAL_TETOS", "MATERIAL_PRATELEIRAS", "MATERIAL_PRATELEIRAS_AMOVIVEIS", "MATERIAL_PRATELEIRAS_FIXAS", "MATERIAL_DIVISORIAS"],
    frente: ["MATERIAL_PORTAS", "MATERIAL_FRENTES"], costas: ["MATERIAL_COSTAS"],
    gaveta: ["MATERIAL_LADOS_GAVETA", "MATERIAL_GAVETAS", "MATERIAL_TRASEIRA_GAVETA"], fundo_gaveta: ["MATERIAL_FUNDO_GAVETA"],
    dobradica: ["FERRAGEM_DOBRADICA"], puxador: ["FERRAGEM_PUXADOR"], pe: ["FERRAGEM_PE_NIVELADOR"], varao: ["FERRAGEM_VARAO"],
    suporte_varao: ["FERRAGEM_SUPORTE_LATERAL_VARAO", "FERRAGEM_SUPORTE_VARAO"], suporte_prateleira: ["FERRAGEM_SUPORTE_PRATELEIRA"],
  };
  let ORC_VS = {}, ORC_VS_SIM = {}; // ValueSet do orçamento: pelas chaves do Martelo e pelas do desenho
  // material ou ferragem escolhidos só para uma peça: vão para o Martelo como «trocas» dessa peça
  const CHV = {dobradica: "FERRAGEM_DOBRADICA", puxador: "FERRAGEM_PUXADOR", pe: "FERRAGEM_PE_NIVELADOR", pes: "FERRAGEM_PE_NIVELADOR", suporte: "FERRAGEM_SUPORTE_PRATELEIRA",
    corredica: "FERRAGEM_CORREDICA", varao: "FERRAGEM_VARAO", suporte_varao: "FERRAGEM_SUPORTE_LATERAL_VARAO", guarnicao_l: "FERRAGEM_GUARNICAO_COMPRA_L"};
  let TOPO = null; // o artigo (item) que se esta a traduzir: o ValueSet do item e o dele
  // «parts» = pecas desenhadas: o que uma REGRA escolheu (roupeiro sem portas -> material do caixote, varao preto)
  // tambem tem de ir como troca, porque o custeio sozinho iria buscar a prioridade 1 da linha da peca
  function trocasDe(o, art, parts) {
    const t = {}, minhas = (parts || []).filter(p => p.inst === o.id);
    if (o.mat) { const ref = o.mat[0] === "=" ? M.vsGet(S.P, art, o.mat.slice(1)) : o.mat; if (ref) t["*MATERIAL"] = ref; }
    else {
      const pr = minhas.find(p => p.mi && p.mi.regra && p.mat);
      const natural = pr && pr.mi.chave ? (M.REGRAS.itens[((TOPO || {}).martelo || {}).item_id] || {})[pr.mi.chave] || M.REGRAS.vsm[pr.mi.chave] : null;
      if (pr && pr.mat !== natural) t["*MATERIAL"] = pr.mat;
    }
    // caixa e fundo da gaveta com material próprio (não é o da frente): trocam as linhas da caixa
    if (o.matCx) { t.MATERIAL_LADOS_GAVETA = o.matCx; t.MATERIAL_TRASEIRA_GAVETA = o.matCx; }
    if (o.matFd) t.MATERIAL_FUNDO_GAVETA = o.matFd;
    for (const [g, x] of Object.entries(o.ferr || {})) if (x && x.ref && CHV[g]) t[CHV[g]] = x.ref;
    for (const u of o.un || []) if (u.ref && CHV[u.k]) t[CHV[u.k]] = u.ref;
    for (const x of minhas.flatMap(p => p.hw || [])) if (x.regra && x.ref && CHV[x.grupo] && !t[CHV[x.grupo]]) t[CHV[x.grupo]] = x.ref;
    return Object.keys(t).length ? t : undefined;
  }
  const pecasComMaterial = m => { let n = false; M.walk(m.root, x => { if ((x.items || []).some(o => o.mat && o.tipo === "prateleira")) n = true; }); return n; };
  const DIVISOR = {v: "DIVISORIA", d: "PAINEL"};
  const PT = {prateleira: "PRATELEIRA_AMOVIVEL", teto: "TETO", fundo: "FUNDO"};
  const TIPO_DIV = {DIVISORIA: "divisoria", PAINEL: "painel", PRATELEIRA_AMOVIVEL: "prateleira", PRATELEIRA_FIXA: "prateleira_fixa", TETO: "teto", FUNDO: "fundo"};

  // ---------- descrição do item no orçamento ----------
  // Título e linhas «- …» como o Paulo escreve à mão: interiores, frentes, puxador, dobradiças, gavetas, pés, remates.
  // Sai do que está desenhado (materiais e ferragens verdadeiros); no painel do artigo pode ser mudada à mão (m.desc).
  function descricaoAuto(m) {
    const ls = S.layouts.filter(l => l.top === m || l.m === m), parts = ls.flatMap(l => l.L.parts), arts = ls.map(l => l.m);
    const MPd = ref => String((M.MP[ref] || {}).d || ref || "").trim();
    const hw = parts.flatMap(p => p.hw || []);
    const refs = f => [...new Set(hw.filter(f).map(x => x.ref).filter(Boolean))];
    const maisUsado = f => { const c = {}; parts.filter(p => p.cut && p.mat && f(p)).forEach(p => { c[p.mat] = (c[p.mat] || 0) + p.cut.L * p.cut.W; }); return Object.keys(c).sort((a, b) => c[b] - c[a])[0]; };
    const frente = p => p.role === "door" || p.role === "front" || (p.tipo === "gaveta_int" && p.role === "item");
    const porFora = p => ["lateral_acab", "remate_v", "rodateto", "rodape", "guarnicao", "guarnicao_aba"].includes(p.tipo);
    const pecas = t => arts.flatMap(a => a.estrutura.filter(o => o.tipo === t));
    const abrir = parts.filter(p => p.tipo === "portas" && p.role === "door").length, correr = parts.filter(p => p.tipo === "portas_correr" && p.cut).length;
    const gav = parts.filter(p => p.slide && p.cut && p.role !== "drawerbox" && frente(p)).length;
    const linhas = [];
    const corpo = maisUsado(p => !frente(p) && !porFora(p) && p.role !== "drawerbox" && p.role !== "back"), fr = maisUsado(frente);
    if (corpo) linhas.push("Interiores " + MPd(corpo));
    if (fr) linhas.push("Frentes " + MPd(fr));
    // puxador «J» com medidas pedidas pelo cliente: vão escritas (só quando alguém as definiu numa porta)
    const medidasJ = r => { if (!M.ePuxadorJ(r)) return ""; const s = [...new Set(pecas("portas").filter(o => +o.p.pj_c > 0).map(o => `${+o.p.pj_c} mm, ` + (+o.p.pj_a > 0 ? `a ${+o.p.pj_a} mm do chão` : "desde a base da porta"))), ...new Set(pecas("gavetas_ext").filter(o => +o.p.pj_c > 0 && !((o.ferr || {}).puxador || {}).off).map(o => `gavetas: ${+o.p.pj_c} mm`))]; return s.length ? " (" + s.join(" / ") + ")" : ""; };
    refs(x => x.tipo_mp === "PUXADOR").forEach(r => linhas.push("Puxador " + MPd(r) + medidasJ(r)));
    refs(x => x.tipo_mp === "DOBRADICAS").forEach(r => linhas.push("Dobradiças " + MPd(r)));
    if (gav) { const c = refs(x => x.grupo === "corredica"); linhas.push(`${gav} Gaveta${gav > 1 ? "s" : ""}` + (c.length ? " # Corrediças " + c.map(MPd).join(" / ") : "")); }
    const ac = {}; hw.filter(x => x.ac && x.ref).forEach(x => { ac[x.ref] = (ac[x.ref] || 0) + x.q; });
    Object.entries(ac).forEach(([r, q]) => linhas.push(`${Math.round(q)} Gaveta${q > 1 ? "s" : ""} com ${MPd(r)}`));
    const nVar = parts.filter(p => p.kind === "varao").length; if (nVar) linhas.push(`${nVar} Var${nVar > 1 ? "ões" : "ão"}`);
    if (parts.some(p => p.tipo === "led")) linhas.push("Fita LED");
    refs(x => x.grupo === "pe" || (x.tipo_mp === "PES" && x.un)).forEach(r => linhas.push("Pés " + MPd(r)));
    pecas("rodape").slice(0, 1).forEach(o => linhas.push("Rodapé H" + o.p.alt));
    pecas("rodape_pvc").slice(0, 1).forEach(o => linhas.push("Rodapé PVC/Alumínio H" + o.p.alt));
    pecas("rodateto").slice(0, 1).forEach(o => linhas.push("Rodateto H" + o.p.alt));
    const la = pecas("lateral_acab").length; if (la) linhas.push(la > 1 ? "Laterais Acabamento" : "Lateral Acabamento");
    // (só os remates de parede: os enchimentos de 35 mm do bloco de gavetas são outra variante da mesma peça e não contam aqui)
    const rv = pecas("remate_v").filter(o => !/ENCHIMENTO|GUARNICAO/i.test(o.vm || "")).length; if (rv) linhas.push(rv > 1 ? "Remates Verticais (Parede)" : "Remate Vertical (Parede)");
    const gn = pecas("guarnicao").length; if (gn) linhas.push(gn > 1 ? "Guarnições" : "Guarnição");
    if (pecas("recorte_pilar").length) linhas.push("Recorte Pilar 'L'");
    if (pecas("recorte_viga").length) linhas.push("Recorte Viga");
    [...new Set(arts.filter(a => a.mmod).map(a => a.mmod.nome))].forEach(n => linhas.push("Módulo " + n));
    const np = abrir || correr;
    const titulo = np ? `ROUPEIRO ${np} PORTA${np > 1 ? "S" : ""} ${abrir ? "ABRIR" : "CORRER"}` : String(m.name).toUpperCase();
    return [titulo, ...linhas.map(l => "- " + l)].join("\n");
  }
  // Descrição escrita à mão que acompanha o desenho. O utilizador muda o título ou uma linha (ex.: «Puxador tic-tac») e
  // essas ficam; mas o que mudar depois no desenho (juntar rodapé, tirar o varão, mais gavetas) entra ou sai sozinho nas
  // linhas em que ele não mexeu. m.descAuto = a descrição automática do momento em que escreveu (a base da comparação);
  // sem ela (descrições antigas), só se juntam as linhas de assuntos que a descrição ainda não tem.
  const linhasDe = t => String(t || "").split(/\r?\n/).map(x => x.trim()).filter(Boolean);
  const assunto = l => { const n = l.replace(/^-\s*/, "").replace(/^\d+\s+/, "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); return /^var/.test(n) ? "var" : /^(recor|modul)/.test(n) ? n : n.slice(0, 5); };
  function descricaoMista(m) {
    const auto = descricaoAuto(m); if (!(m.desc && m.desc.trim())) return auto;
    if (m.descAuto === auto) return m.desc.trim();
    const U = linhasDe(m.desc), N = linhasDe(auto), aU = new Set(U.slice(1).map(assunto));
    const B = m.descAuto ? linhasDe(m.descAuto).slice(1) : N.slice(1).filter(l => aU.has(assunto(l)));
    const sB = new Set(B), sN = new Set(N.slice(1));
    const R = U.filter((l, i) => i === 0 || !(sB.has(l) && !sN.has(l))); // o desenho deixou de ter: sai, se não foi mexida
    const meus = new Set(U.slice(1).filter(l => !sB.has(l)).map(assunto)); // assuntos que o utilizador escreveu ou mudou
    for (let i = 1; i < N.length; i++) {
      const l = N[i]; if (sB.has(l) || R.includes(l) || meus.has(assunto(l))) continue;
      let pos = -1;
      for (let k = i - 1; k >= 1 && pos < 0; k--) { const j = R.indexOf(N[k]); if (j >= 0) pos = j + 1; } // a seguir à linha automática anterior
      for (let k = i + 1; k < N.length && pos < 0; k++) { const j = R.indexOf(N[k]); if (j >= 0) pos = j; }
      R.splice(pos < 0 ? R.length : pos, 0, l);
    }
    return R.join("\n");
  }
  // depois de criar ou atualizar o item: a descrição escrita à mão fica já com o que o desenho mudou
  const assentaDescricao = m => { if (m.desc && m.desc.trim()) { const mista = descricaoMista(m); m.desc = mista; m.descAuto = descricaoAuto(m); } };
  // texto do painel -> formato do Martelo (cada linha «- …» fica recuada com um TAB, como nos itens feitos à mão)
  const descricaoDe = m => {
    let t = descricaoMista(m); if (m.note) t += "\n- " + m.note;
    return t.split(/\r?\n/).map(l => l.trim()).filter(Boolean).map((l, i) => i && l[0] === "-" ? "\t- " + l.replace(/^-\s*/, "") : l).join("\n");
  };

  function configDe(m) {
    const fl = S.layouts.find(l => l.m === m); if (!fl) throw new Error("artigo sem desenho");
    TOPO = m;
    const L = fl.L, avisos = [], estrutura = [], pecas = [], divisores = {}, extras = [], modulos = [];
    const moduloDe = (b, medidas) => modulos.push({u: String(modulos.length + 1), modulo_id: b.mmod.id, nome: b.mmod.nome, ...medidas});
    if (m.mmod) { // o artigo inteiro é um módulo do Martelo
      moduloDe(m, {comp: "H", larg: "L", esp: "P"});
      return {config: {codigo: String(m.name).slice(0, 20), nome: m.name, qt: m.qty || 1, H: Math.round(m.h), L: Math.round(m.w), P: Math.round(m.d),
        descricao: descricaoDe(m), modulos, operacoes: (m.ops || []).map((o, i) => ({u: "o" + (i + 1), descricao: o.d, maquina: o.maq, minutos: +o.min, qt: +o.q || 1})),
        desenho: JSON.parse(JSON.stringify(m))}, avisos: [], resumo: m.name};
    }
    let n = 0;
    const id = cod => { if (IDS[cod] == null) { avisos.push(`«${cod}» não existe na Biblioteca de peças do Martelo`); return null; } return IDS[cod]; };
    const fora = txt => avisos.push(txt + ": fora da biblioteca, falta orçamentar à mão");
    // matéria-prima solta (sem peça da biblioteca): acessórios de gaveta, uniões de referência livre, ferragens soltas
    const solta = (lista, ref, extra = {}) => { if (ref && extra.qt > 0) lista.push({u: "c" + (++n), ref, ...extra, qt: Math.round(extra.qt * 1000) / 1000}); };
    const soltasDe = (o, lista, extra, vezes) => {
      for (const a of o.acess || []) if (a.ref) solta(lista, a.ref, {...extra, qt: (+a.q > 0 ? +a.q : 1) * (+a.gav > 0 ? 1 : vezes)});
      for (const u of o.un || []) if (u.ref && !u.k) solta(lista, u.ref, {...extra, qt: (+u.q > 0 ? +u.q : 1) * vezes});
    };
    const junta = (lista, cod, extra = {}) => { const pid = cod && id(cod); if (pid) lista.push({u: "c" + (++n), peca_id: pid, ...extra}); };
    // operações manuais (mão de obra, montagem, CNC): as escritas no artigo e as da regra das gavetas
    const operacoes = [], RG = M.CAT.operacoes_regra || {}, autoOps = m.ops_auto !== false;
    const opera = (zona, r, qt) => { if (r && r.d && +r.min > 0 && qt > 0) operacoes.push({u: "o" + (++n), zona, descricao: r.d, maquina: r.maq, minutos: +r.min, qt}); };
    const opsDe = (art, zona) => { for (const o of art.ops || []) opera(zona, {d: o.d, maq: o.maq, min: o.min}, +o.q || 1); };
    const partes = S.layouts.filter(l => l.top === m || l.m === m).flatMap(l => l.L.parts);
    const acab = cod => /ACABAMENTO/.test(cod || ""); // painéis de acabamento: vão sempre com a medida desenhada

    // peças de estrutura de um artigo (o próprio, ou um bloco dentro de uma zona)
    function estruturaDe(art, layout, lista, extra0) {
      for (const o of art.estrutura) {
        const t = T[o.tipo], v = variante(o, o.como || o.tipo), cod = v && v.cod;
        const extraO = {...extra0, trocas: trocasDe(o, art, layout.parts)}, extra = extraO;
        soltasDe(o, lista, extra0, Math.max(1, layout.parts.filter(p => p.inst === o.id && p.cut && p.role !== "drawerbox").length));
        if (o.como) { // «tipo de peça» trocado: vai a peça desse tipo, com as medidas do sítio onde está
          const grupos = {};
          layout.parts.filter(p => p.inst === o.id && p.cut).forEach(p => { const k = Math.round(p.cut.L) + "x" + Math.round(p.cut.W); (grupos[k] = grupos[k] || {c: Math.round(p.cut.L), l: Math.round(p.cut.W), q: 0}).q++; });
          Object.values(grupos).forEach(g => junta(lista, cod, {...extra, qt: g.q, comp: g.c, larg: g.l}));
        } else if (o.tipo === "portas") {
          const portas = layout.parts.filter(p => p.role === "door" && p.inst === o.id && p.cut), grupos = {};
          portas.forEach(p => { const k = Math.round(p.cut.L) + "x" + Math.round(p.cut.W); (grupos[k] = grupos[k] || {c: Math.round(p.cut.L), l: Math.round(p.cut.W), q: 0}).q++; });
          Object.values(grupos).forEach(g => junta(lista, cod || "PORTA_SIMPLES+DOBRADICA+PUXADOR", {...extra, qt: g.q, comp: g.c, larg: g.l}));
        } else if (o.tipo === "gavetas_ext") {
          const fr = layout.parts.filter(p => p.role === "front" && p.inst === o.id && p.cut);
          // frentes com folgas diferentes (por gaveta): uma linha por cada medida
          const gr = {}; fr.forEach(p => { const k = Math.round(p.cut.W) + "x" + Math.round(p.cut.L); (gr[k] = gr[k] || {c: Math.round(p.cut.W), l: Math.round(p.cut.L), q: 0}).q++; });
          Object.values(gr).forEach(g => junta(lista, cod || "GAVETA_CAIXA_MADEIRA+PUXADOR", {...extra, qt: g.q, comp: g.c, larg: g.l}));
          if (fr.length && autoOps) { opera(extra0.zona, RG.gaveteiro, 1); opera(extra0.zona, RG.gaveta, fr.length); }
        } else if (o.tipo === "painel") {
          const p = layout.parts.find(x => x.inst === o.id && x.cut);
          if (p) junta(lista, cod, {...extra, qt: 1, comp: Math.round(p.cut.L), larg: Math.round(p.cut.W)});
        } else if (o.tipo === "pes") {
          const fundo = art.estrutura.find(x => x.tipo === "fundo"), vf = fundo && variante(fundo, "fundo");
          if (!(vf && /\+PES/.test(vf.cod))) { const q = layout.parts.flatMap(p => p.hw || []).find(x => x.grupo === "pe"); junta(lista, "PES", {...extra, qt: q ? Math.round(q.q) : 4}); }
        } else if (o.tipo === "rodape_pvc") {
          const p = layout.parts.find(x => x.inst === o.id && x.w);
          const tr = {...(extra.trocas || {})}; if (!tr.FERRAGEM_RODAPE_PVC_ALUM && art.vs && art.vs.rodape_pvc) tr.FERRAGEM_RODAPE_PVC_ALUM = art.vs.rodape_pvc;
          if (p) junta(lista, IDS["RODAPE_PVC/ALUM+GRAMPAS"] != null ? "RODAPE_PVC/ALUM+GRAMPAS" : "RODAPE_PVC/ALUM", {...extra, qt: 1, comp: IDS["RODAPE_PVC/ALUM+GRAMPAS"] != null ? undefined : Math.round(p.w), trocas: Object.keys(tr).length ? tr : undefined});
        } else if (o.tipo === "recorte_pilar" || o.tipo === "recorte_viga") {
          // recorte de pilar / viga = módulo «RECORTE…» da Biblioteca de Módulos (2 peças em «L» + operação de CNC);
          // a operação conta as peças que o pilar ou a viga atravessam (as que aparecem recortadas no 3D)
          const viga = o.tipo === "recorte_viga", N = x => String(x || "").toUpperCase();
          const cand = MODS.filter(md => /RECORTE/.test(N(md.codigo) + " " + N(md.nome)));
          const md = cand.find(x => viga === /VIGA/.test(N(x.nome)) ) || cand[0];
          const pa = layout.parts.find(p => p.key === o.id + ":a" && p.cut), pb = layout.parts.find(p => p.key === o.id + ":b" && p.cut), vz = layout.parts.find(p => p.inst === o.id && p.role === "void");
          if (!md || !pa || !pb) fora(t.n);
          else {
            const todas = [layout, ...((layout.subs || []).map(x => x.L))].flatMap(l => l.parts);
            // só conta como CNC o recorte em «L» (o pilar/viga apanha só parte do comprimento E parte da largura da peça);
            // quando atravessa a peça de ponta a ponta é um corte direito (peça mais estreita), sem CNC
            const emL = p => { const ax = [["x", "w"], ["y", "h"], ["z", "d"]].sort((u, v) => p[u[1]] - p[v[1]]).slice(1);
              return ax.every(([k, t]) => !(vz[k] <= p[k] + 1 && vz[k] + vz[t] >= p[k] + p[t] - 1)); };
            const toca = !vz ? [] : todas.filter(p => (p.holes || []).some(hh => hh.x === vz.x && hh.y === vz.y && hh.z === vz.z && hh.w === vz.w && hh.h === vz.h) && emL(p));
            modulos.push({u: "r" + o.id, modulo_id: md.id, nome: (viga ? "RECORTE VIGA" : "RECORTE PILAR 'L'") + (toca.length ? ` (${toca.length} peças na CNC)` : ""),
              comp: Math.round(pa.cut.L), larg: Math.round(pb.cut.W), esp: Math.round(pa.cut.W), qts: {OPERACAO_MANUAL: toca.length}});
            if (!toca.length) avisos.push(t.n + ": não toca em nenhuma peça, por isso não leva operação de CNC");
          }
        } else if (o.tipo === "portas_correr") fora(t.n);
        else if (o.tipo === "guarnicao") {
          // Guarnição em «L». De compra: uma só linha (a ferragem da Biblioteca), à unidade, com a barra escolhida pela regra
          // (2 unidades se o comprimento passar da barra). Produzida: a frente (variante escolhida) e a aba («Enchimento
          // Guarnição»), cada uma com a medida desenhada.
          const meus = layout.parts.filter(x => x.inst === o.id), face = meus.find(x => x.key === o.id), aba = meus.find(x => x.key === o.id + ":aba");
          if (cod && cod === t.compra) {
            const b = face && (face.hw || []).find(x => x.grupo === "guarnicao_l");
            if (b && b.q > 0) junta(lista, cod, {...extra0, qt: Math.round(b.q * 1000) / 1000, trocas: b.ref ? {FERRAGEM_GUARNICAO_COMPRA_L: b.ref} : undefined});
            else avisos.push("Guarnição de compra sem barra (foi tirada nas ferragens): não entra no custeio");
          } else if (cod && face && face.cut) {
            junta(lista, cod, {...extra0, trocas: trocasDe(o, art, meus.filter(x => x !== aba)), qt: 1, comp: Math.round(face.cut.L), larg: Math.round(face.cut.W)});
            const ca = aba && aba.cut && (t.aba_cod || {})[o.p.aba];
            if (ca) junta(lista, ca, {...extra0, trocas: trocasDe({id: o.id}, art, [aba]), qt: 1, comp: Math.round(aba.cut.L), larg: Math.round(aba.cut.W)});
          } else fora(t.n);
        }
        else if (["remate_v", "lateral_acab", "rodape", "rodateto"].includes(o.tipo) && cod) {
          // remates, laterais de acabamento, rodapé e rodateto vão com a medida desenhada (largura do remate, altura do
          // rodapé…): as fórmulas da biblioteca têm medidas fixas (remate 100, rodapé 75) ou nenhuma (painel de acabamento)
          const p = layout.parts.find(x => x.inst === o.id && x.cut);
          junta(lista, cod, {...extra, qt: 1, comp: p ? Math.round(p.cut.L) : undefined, larg: p ? Math.round(p.cut.W) : undefined});
        }
        else if (cod) { const p = acab(cod) && layout.parts.find(x => x.inst === o.id && x.cut); junta(lista, cod, {...extra, qt: 1, ...(p ? {comp: Math.round(p.cut.L), larg: Math.round(p.cut.W)} : {})}); }
        else fora(t ? t.n : o.tipo);
      }
    }
    estruturaDe(m, L, estrutura, {});
    for (const a of m.avulsas || []) solta(estrutura, a.ref, {qt: +a.q || 0}); // «Ferragens soltas do artigo»
    opsDe(m);
    { // ferragens diversas (colas, parafusos, cavilhas, tampas): tantos cêntimos por cada peça cortada do artigo
      const DV = M.CAT.diversas || {}, cent = m.div != null ? +m.div : +DV.cent || 0, np = S.pecasDoArtigo ? S.pecasDoArtigo(m) : 0;
      if (DV.ref && cent > 0 && np && M.MP[DV.ref]) solta(estrutura, DV.ref, {qt: Math.round(np * cent) / 100}); // uma só vez por artigo mãe (os blocos lá dentro só contam as peças)
    }

    // árvore de zonas
    function no(node, layout) {
      if (!node.kids) {
        if (node.sub && node.sub.mmod) moduloDe(node.sub, {comp: Math.round(node.sub.h), larg: Math.round(node.sub.w), esp: Math.round(node.sub.d)});
        else if (node.sub) { // um bloco na zona: a divisão dele leva as medidas do próprio bloco (com as portas, pode ser mais fundo do que a zona)
          const zid = "b" + node.sub.id;
          extras.push({id: zid, nome: node.sub.name, comp: Math.round(node.sub.h), larg: Math.round(node.sub.w), esp: Math.round(node.sub.d)});
          blocoDe(node.sub, zid);
        } else itensFolha(node, node.id);
        return {id: node.id};
      }
      const divisor = node.virt ? "VIRTUAL" : node.dir === "h" ? (PT[node.pt] || "PRATELEIRA_FIXA") : DIVISOR[node.dir];
      const divisao = node.kids.map((_, i) => { const z = node.sizes[i]; return z ? (z < 0.5 ? "0" : r1(z) + "mm") : String((node.ratio || [])[i] || 1); }).join(":");
      if (divisor !== "VIRTUAL") node.kids.slice(0, -1).forEach((_, i) => {
        const sx = (node.sx || {})[i] || {}, tp = TIPO_DIV[divisor], v = variante({orla: sx.orla, vm: sx.vm}, tp);
        const pid = v && id(v.cod); if (pid) divisores[node.id + ":" + i] = {peca_id: pid, trocas: trocasDe({id: node.id + ":" + i, ferr: sx.ferr, un: sx.un}, m, layout.parts)};
      });
      return {id: node.id, sentido: {v: "V", h: "H", d: "P"}[node.dir], divisao, divisor, filhos: node.kids.map(k => no(k, layout))};
    }
    // Um bloco dentro de uma zona (e os blocos dentro dele, a qualquer profundidade). As peças de estrutura do bloco
    // entram na zona «zonaBloco»; cada zona interior com peças e cada bloco lá dentro ganham a sua própria zona
    // (zonas_extra), com as medidas certas, para as fórmulas LM / PM / HM darem a medida verdadeira.
    const TIPO_SEP = {divisoria: "divisoria", prateleira_fixa: "prateleira_fixa", prateleira: "prateleira", divisao_p: "painel", teto: "teto", fundo: "fundo"};
    function blocoDe(sub, zonaBloco) {
      const sl = S.layouts.find(l => l.m === sub); if (!sl) return;
      estruturaDe(sub, sl.L, pecas, {zona: zonaBloco});
      opsDe(sub, zonaBloco);
      for (const a of sub.avulsas || []) solta(pecas, a.ref, {zona: zonaBloco, qt: +a.q || 0}); // ferragens soltas do bloco
      // divisores dentro do bloco (prateleira fixa, divisória…): peças com a medida que têm
      sl.L.parts.filter(p => p.sel && p.sel.type === "sep" && p.cut).forEach(p => {
        const fn = M.findNode(sub, p.sel.node), sx = fn ? ((fn.node.sx || {})[p.sel.index] || {}) : {}, tp = TIPO_SEP[p.tipo], v = tp && variante({orla: sx.orla, vm: sx.vm, p: sx.p}, tp);
        if (v) junta(pecas, v.cod, {zona: zonaBloco, qt: 1, comp: Math.round(p.cut.L), larg: Math.round(p.cut.W), trocas: trocasDe({id: p.sel.node + ":" + p.sel.index, ferr: sx.ferr, un: sx.un}, sub, sl.L.parts)});
      });
      M.walk(sub.root, n => {
        if (n.kids) return;
        if (n.sub && n.sub.mmod) { moduloDe(n.sub, {comp: Math.round(n.sub.h), larg: Math.round(n.sub.w), esp: Math.round(n.sub.d)}); return; }
        if (n.sub) { // bloco dentro do bloco
          const zid = "b" + n.sub.id;
          extras.push({id: zid, nome: n.sub.name, comp: Math.round(n.sub.h), larg: Math.round(n.sub.w), esp: Math.round(n.sub.d)});
          blocoDe(n.sub, zid); return;
        }
        if (!(n.items || []).length) return;
        const lf = sl.L.leaves.find(l => l.id === n.id); if (!lf) return;
        const zid = "z" + n.id;
        extras.push({id: zid, nome: sub.name + " · interior", comp: Math.round(lf.h), larg: Math.round(lf.w), esp: Math.round(lf.d)});
        itensFolha(n, zid);
      });
    }
    // peças do interior de uma zona final
    function itensFolha(folha, z) {
      const conta = {}; let ng = 0;
      for (const it of folha.items || []) {
        const t = T[it.tipo];
        soltasDe(it, pecas, {zona: z}, 1);
        if (it.tipo === "gaveta_int") ng++;
        if (it.tipo === "prateleira") {
          const v = variante(it, "prateleira"), tr = trocasDe(it, m, partes), trF = tr && Object.fromEntries(Object.entries(tr).filter(([k]) => k !== "*MATERIAL"));
          if (acab(v.cod)) { const p = partes.find(x => x.sel && x.sel.item === it.id && x.cut); junta(pecas, v.cod, {zona: z, qt: 1, comp: p ? Math.round(p.cut.L) : "LM", larg: p ? Math.round(p.cut.W) : "PM", trocas: tr}); }
          else if (trF && Object.keys(trF).length) junta(pecas, v.cod, {zona: z, qt: 1, trocas: trF}); // ferragem escolhida (ou da regra): vai sozinha, com a troca
          else conta[v.cod] = (conta[v.cod] || 0) + 1;
        }
        else if (it.tipo === "varao") junta(pecas, "VARAO+SUPORTES", {zona: z, qt: 1, comp: "LM", trocas: trocasDe(it, m, partes)});
        else if (it.tipo === "gaveta_int") { const v = variante(it, "gaveta_int"); junta(pecas, (v && v.cod) || "GAVETA_CAIXA_MADEIRA", {zona: z, qt: 1, comp: Math.round(+it.p.alt || 180), larg: "LM", trocas: trocasDe(it, m, partes)}); }
        else if (it.tipo === "led") { junta(pecas, "CALHA_LED", {zona: z, qt: it.p.orient === "V" && it.p.lado === "A" ? 2 : 1, comp: it.p.orient === "V" ? "HM" : "LM"}); avisos.push("Fita LED: só entrou a calha; transformador, cabos e sensor juntam-se no custeio (módulo «SISTEMA ILUMINACAO LED»)"); }
        else if (it.tipo === "calceiro") junta(pecas, "ACESSORIOS_PORTA_CALCAS", {zona: z, qt: 1});
        else fora(t ? t.n : it.tipo);
      }
      for (const [cod, q] of Object.entries(conta)) junta(pecas, cod, {zona: z, qt: q});
      if (ng && autoOps) { opera(z, RG.gaveteiro, 1); opera(z, RG.gaveta, ng); } // gavetas interiores de uma zona = um gaveteiro
    }
    // materiais do artigo diferentes dos do orçamento: vão para o ValueSet do item, nas chaves do Martelo
    const vs = {};
    for (const [k, ref] of Object.entries(m.vs || {})) {
      if (typeof ref !== "string" || ref[0] === "=" || ref === ORC_VS_SIM[k]) continue;
      (VSMAP[k] || []).filter(ch => ORC_VS[ch] != null).forEach(ch => { vs[ch] = {ref}; });
    }
    if (pecasComMaterial(m)) avisos.push("Há prateleiras com material próprio: nas prateleiras esse material ainda não passa para o Martelo (mude-o no custeio)");
    const r = L.rect, temInterior = r.w >= 1 && r.h >= 1 && r.d >= 1; // ex.: um gaveteiro não tem interior livre
    const arvore = temInterior ? no(m.root, L) : undefined;
    const linhas = [m.name.toUpperCase(), ...new Set(avisos)].join("\n- ");
    return {
      config: {
        codigo: String(m.name).slice(0, 20), nome: m.name, qt: m.qty || 1, H: Math.round(m.h), L: Math.round(m.w), P: Math.round(m.d),
        descricao: descricaoDe(m),
        interior: temInterior ? {x: r1(r.x), y: r1(r.y), z: r1(r.z), largura: r1(r.w), altura: r1(r.h), profundidade: r1(r.d)} : undefined,
        espessura_divisor: M.esp(M.vsGet(S.P, m, "corpo")),
        vs, arvore, estrutura, divisores, pecas, zonas_extra: extras, modulos, operacoes,
        desenho: JSON.parse(JSON.stringify(m)), // o desenho completo, para o reabrir mais tarde tal como estava
      },
      avisos: [...new Set(avisos)], resumo: linhas,
    };
  }

  // regras do ValueSet do Martelo no motor do desenho: a linha de cada peca, as prioridades e o ValueSet de cada item
  function ligaRegras(d) {
    const itens = {}; (d.itens || []).forEach(it => { if (it.vs && Object.keys(it.vs).length) itens[it.id] = it.vs; });
    Object.assign(M.REGRAS, {chaves: d.chaves || {}, mapa: VSMAP, grupos: CHV, ops: d.vs_ops || {}, variante, vsm: d.vs || {}, itens});
  }
  // ---------- fotografias do artigo para o PDF «Desenhos 3D» (Relatórios do Martelo) ----------
  // Duas imagens em perspetiva: portas fechadas e portas abertas. Nas abertas as portas ficam quase transparentes,
  // porque o que interessa é ver o interior. A câmara fica do lado que tem lateral de acabamento (o lado que se vê
  // na obra); entre paredes fica mais de frente, para não mostrar a lateral em cru. Sem cotas nem números de zonas.
  function fotoDe(m, aberto, W, H) {
    const V = S.view, ui = S.ui, f = M.foot(m);
    ui.isolate = m.id; ui.cotas = false; ui.zonas = false; ui.hideWall = true; ui.doorMode = aberto ? "open" : "closed"; S.sel = null; S.render();
    V.renderer.setPixelRatio(1); V.renderer.setSize(W, H, false); V.persp.aspect = W / H; V.persp.updateProjectionMatrix(); V.aspect = W / H;
    const lados = m.estrutura.filter(o => o.tipo === "lateral_acab").map(o => o.p.lado);
    const sinal = lados.includes("D") && !lados.includes("E") ? 1 : -1, angulo = lados.length ? (aberto ? 0.4 : 0.52) : (aberto ? 0.3 : 0.36);
    V.mode = "orbit"; V.cam = V.persp; V.theta = sinal * angulo; V.phi = 0.16;
    const folga = aberto ? 1 : 0;
    V.fit({x0: f.x - folga * 420, x1: f.x + f.w + folga * 420, y1: m.elev + m.h, d: f.d + folga * 500});
    for (let i = 0; i < 90; i++) V.tick(); // as portas abrem aos poucos: chegar ao fim do movimento
    if (aberto) {
      for (const {pivot} of V.doorObjs || []) pivot.traverse(o => { if (o.material && !Array.isArray(o.material)) { o.material = o.material.clone(); o.material.transparent = true; o.material.opacity = o.isMesh ? 0.16 : 0.3; o.material.depthWrite = false; } });
    }
    return V.snapshot();
  }
  function fotos(itemId, W, H) {
    const m = S.P.modules.find(x => x.martelo && x.martelo.item_id === itemId); if (!m) return null;
    return {fechado: fotoDe(m, false, W || 1700, H || 1500), aberto: fotoDe(m, true, W || 1700, H || 1500)};
  }
  window.MARTELO_CFG = {configDe, descricaoAuto, descricaoMista, ligaRegras, fotos, pronto: false, ids: mapa => { IDS = mapa; }, vs: mapa => { ORC_VS = mapa || {}; }, mods: lista => { MODS = lista || []; }, maquinas: lista => { if (lista) MAQ = lista; return MAQ; }};
  if (!(window.qt && window.QWebChannel)) return; // fora do Martelo (HTML aberto à mão): só fica a tradução, para testes

  // ---------- ecrã ----------
  // Uma faixa por baixo do cabeçalho: os itens do orçamento em separadores (um artigo = um item),
  // e os botões do Martelo. «Todos» mostra os artigos lado a lado; um separador mostra só esse.
  document.head.append(h("style", {html: `
#mt-row{display:flex;gap:8px;align-items:center;padding:6px 12px;background:#2b241f;color:#fff;font-size:13px}
#mt-row button{border:0;border-radius:8px;padding:7px 11px;font:inherit;cursor:pointer;background:#f3ebe0;color:#2b241f;white-space:nowrap}
#mt-row button.p{background:#b0402f;color:#fff}#mt-row button:disabled{opacity:.5;cursor:default}
#mt-tabs{display:flex;gap:5px;overflow-x:auto;flex:1;min-width:0;padding:1px}
#mt-tabs button{background:#4a3f37;color:#f3ebe0;text-align:left;line-height:1.15;padding:5px 11px}
#mt-tabs button small{display:block;font-size:11px;opacity:.8}
#mt-tabs button.on{background:#fffdf9;color:#2b241f;box-shadow:inset 0 -3px 0 #b0402f}
#mt-tabs button.sd{background:#3a322c;font-style:italic}
#mt-tabs button.mais{background:none;border:1px dashed #8a7c70;color:#f3ebe0}
#mt-est{opacity:.85;max-width:300px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mt-t{width:100%;border-collapse:collapse;margin:8px 0}.mt-t td,.mt-t th{padding:7px 8px;border-bottom:1px solid #e6ddd0;text-align:left;vertical-align:top}
.mt-t .n{text-align:right;white-space:nowrap}.mt-av{color:#9a5b00;font-size:12.5px}.mt-ok{color:#2e7d4f}.mt-er{color:#b0402f}`}));
  let ITENS = [], ativo = "todos"; // "todos", o id de um artigo do desenho, ou "item:<id>" (item do Martelo sem desenho 3D)
  const estado = h("span", {id: "mt-est"}, "a ligar ao Martelo…");
  const tabs = h("div", {id: "mt-tabs"});
  const bPreco = h("button", {title: "Pede ao custeio do Martelo o preço, sem gravar nada", onclick: () => correr(false)}, "Preço do Martelo");
  const bCriar = h("button", {class: "p", title: "Cria no orçamento os artigos que ainda não foram criados (itens normais, com as linhas de custeio)", onclick: () => correr(true)}, "Criar no Martelo");
  const bVoltar = h("button", {title: "Desenho do cliente, leitura com IA, materiais do orçamento e medidas dos roupeiros", onclick: () => { guardaJa(); location.href = "../passos/passos.html"; }}, "‹ Pedido e materiais");
  const bTodos = h("button", {title: "Cria os artigos novos e atualiza TODOS os que já estão no orçamento", style: "display:none", onclick: () => correr(true, true)}, "Atualizar todos");
  const row = h("div", {id: "mt-row"}, bVoltar, tabs, estado, bPreco, bCriar, bTodos);
  document.querySelector("header").after(row);
  const tag = document.querySelector("header .tag"); if (tag) tag.textContent = "● Ligado ao Martelo";
  const diz = t => { estado.textContent = t; estado.title = t; if (B) B.dizer(t); };

  const artigoDe = id => S.P.modules.find(m => m.id === id);
  // o artigo escolhido no 3D (ou o artigo a que pertence a zona / peça / bloco escolhido)
  const escolhidoNo3D = () => S.sel && S.sel.mod ? S.P.modules.find(x => x.id === S.sel.mod || (S.Model.findMod(S.P, S.sel.mod) || {top: {}}).top.id === x.id) : null;
  // os botões «Preço» e «Criar / Atualizar» trabalham sobre: o separador aberto, ou (em «Todos») o artigo escolhido no 3D
  const alvo = () => artigoDe(ativo) || escolhidoNo3D() || null;
  const semDesenho = () => ITENS.filter(it => !S.P.modules.some(m => m.martelo && m.martelo.item_id === it.id));
  function novoArtigo(nome, H, L, P, qt, extra) {
    const m = M.artigo({name: nome, w: Math.round(L), h: Math.round(H), d: Math.round(P), qty: qt || 1});
    Object.assign(m, extra || {});
    const fs = S.P.modules.map(M.foot); m.x = fs.length ? Math.max(...fs.map(g => g.x + g.w)) + 300 : 0;
    S.P.modules.push(m); return m;
  }
  function proximoNome() { const n = Math.max(0, ...S.P.modules.map(m => +(/^R(\d+)$/.exec(m.name) || [0, 0])[1]), ...ITENS.map(it => +(/^R(\d+)$/.exec(it.nome) || [0, 0])[1])) + 1; return "R" + n; }

  function escolhe(qual) {
    ativo = qual;
    const m = artigoDe(qual);
    if (m) { S.ui.isolate = m.id; S.sel = {type: "module", mod: m.id}; }
    else { S.ui.isolate = null; S.sel = null; }
    S.render(); S.view.fit(); desenhaTabs(); precoAtivo();
    const it = /^item:/.test(qual) && ITENS.find(x => x.id === +qual.slice(5));
    if (it) mostraSemDesenho(it);
  }
  let tabsTxt = "", tituloQuer = "";
  // o simulador volta a escrever o título do projeto sempre que redesenha: aqui manda o item que se está a montar
  const elTitulo = document.querySelector("#ptitle");
  const poeTitulo = () => { if (tituloQuer && elTitulo.textContent !== tituloQuer) elTitulo.textContent = tituloQuer; };
  new MutationObserver(poeTitulo).observe(elTitulo, {childList: true, characterData: true, subtree: true});
  function desenhaTabs() {
    if (ativo !== "todos" && !artigoDe(ativo) && !/^item:/.test(ativo)) ativo = "todos";
    const mods = S.P.modules, sd = semDesenho(), total = mods.length + sd.length;
    const txt = JSON.stringify([ativo, (alvo() || {}).id, mods.map(m => [m.id, m.name, m.h, m.w, m.d, m.qty, m.martelo, m.martelo_preco]), sd.map(i => i.id)]);
    { const ma = artigoDe(ativo); tituloQuer = ma ? `A montar: ${ma.name}  ·  item ${mods.indexOf(ma) + 1} de ${total}` : `Orçamento ${CODIGO}  ·  ${total} ${total === 1 ? "item" : "itens"}`; poeTitulo(); }
    if (txt === tabsTxt) return; tabsTxt = txt;
    tabs.innerHTML = "";
    tabs.append(h("button", {class: ativo === "todos" ? "on" : "", title: "Ver todos os artigos lado a lado", onclick: () => escolhe("todos")}, "Todos", h("small", {}, `${total} ${total === 1 ? "item" : "itens"}`)));
    mods.forEach(m => {
      const criado = m.martelo && m.martelo.item_id, preco = criado ? m.martelo.preco : m.martelo_preco;
      tabs.append(h("button", {class: ativo === m.id ? "on" : "", title: `${m.name}: ${m.h} × ${m.w} × ${m.d} (A × L × P)` + (criado ? ` · item ${m.martelo.item_id} do orçamento` : " · ainda não está no orçamento"), onclick: () => escolhe(m.id)},
        m.name, h("small", {}, (criado ? "no Martelo" : "novo") + (preco ? " · " + eur(preco) : ""))));
    });
    sd.forEach(it => tabs.append(h("button", {class: "sd" + (ativo === "item:" + it.id ? " on" : ""), title: "Item que já está no orçamento, feito sem o configurador 3D", onclick: () => escolhe("item:" + it.id)},
      it.nome, h("small", {}, "sem desenho 3D · " + eur(it.preco)))));
    tabs.append(h("button", {class: "mais", title: "Juntar um artigo novo: só o volume, para lhe pôr as medidas, as divisões e os módulos", onclick: () => { const m = novoArtigo(proximoNome(), 2500, 1000, 600, 1); guardaJa(); escolhe(m.id); }}, "+ Artigo"));
    const m = alvo();
    bTodos.style.display = m && !artigoDe(ativo) ? "" : "none"; // em «Todos» com um artigo escolhido: fica também o botão para todos
    bCriar.textContent = m ? (m.martelo && m.martelo.item_id ? `Atualizar ${m.name} no Martelo` : `Criar ${m.name} no Martelo`) : "Criar / atualizar todos";
    bCriar.title = m && m.martelo && m.martelo.item_id ? "Refaz as linhas de custeio SÓ deste item a partir do desenho (o item continua o mesmo; os outros artigos não mudam)" : m ? "Cria SÓ este artigo no orçamento, como item normal" : "Cria no orçamento os artigos novos, como itens normais, e atualiza os que já lá estão";
    bPreco.textContent = m ? `Preço de ${m.name}` : "Preço de todos";
  }
  function mostraSemDesenho(it) {
    const corpo = document.querySelector("#modal-body"); corpo.innerHTML = "";
    document.querySelector("#modal-title").textContent = `${it.nome} · item do orçamento sem desenho 3D`;
    corpo.append(h("p", {}, `Este item já está no orçamento (${it.H || "?"} × ${it.L || "?"} × ${it.P || "?"} mm, ${eur(it.preco)}), mas foi feito sem o configurador 3D: não tem desenho para abrir aqui.`),
      h("p", {class: "muted"}, "Pode desenhá-lo de novo no 3D. Fica como um artigo NOVO, com as mesmas medidas; o item antigo continua no orçamento até o remover no Martelo."),
      h("div", {class: "row"}, h("button", {class: "btn primary", onclick: () => { document.querySelector("#modal").close(); const m = novoArtigo(it.nome, it.H || 2500, it.L || 1000, it.P || 600, it.qt || 1, {refaz: it.id}); guardaJa(); escolhe(m.id); }}, "Desenhar de novo no 3D"),
        h("button", {class: "btn ghost", onclick: () => document.querySelector("#modal").close()}, "Fechar")));
    document.querySelector("#modal").showModal();
  }

  // pergunta sim / não numa janela própria (o navegador interno não tem confirm())
  function confirma(texto, sim) {
    return new Promise(ok => {
      const d = h("dialog", {style: "max-width:520px;border:0;border-radius:14px;padding:18px;box-shadow:0 20px 60px #0004"});
      const fecha = v => { d.close(); d.remove(); ok(v); };
      d.append(h("p", {}, texto), h("div", {class: "row", style: "justify-content:flex-end;gap:8px"},
        h("button", {class: "btn small ghost", onclick: () => fecha(false)}, "Cancelar"), h("button", {class: "btn small primary", onclick: () => fecha(true)}, sim || "Sim")));
      document.body.append(d); d.showModal();
    });
  }

  async function correr(criar, todos) {
    const um = todos ? null : alvo(), mods = um ? [um] : S.P.modules;
    if (!mods.length) return diz("Ainda não há artigos: use «+ Artigo» ou a aba Biblioteca");
    bPreco.disabled = bCriar.disabled = bTodos.disabled = true;
    const linhas = [];
    for (const m of mods) {
      const linha = {m, avisos: []};
      try {
        const c = configDe(m); linha.avisos = c.avisos;
        if (criar && m.martelo && m.martelo.item_id) {
          diz(`A atualizar ${m.name}…`);
          let r = await pede("cfg_atualizar", {item_id: m.martelo.item_id, config: c.config});
          if (r.alterado) {
            if (!(await confirma(`${m.name}: ${r.alterado}`, "Substituir mesmo assim"))) { linha.preco = m.martelo.preco; linha.nota = "não atualizado: ficou como está no custeio"; linhas.push(linha); continue; }
            r = await pede("cfg_atualizar", {item_id: m.martelo.item_id, config: c.config, forcar: true});
          }
          linha.preco = r.preco; linha.n = r.linhas.length; linha.avisos = linha.avisos.concat(r.avisos || []);
          linha.semMat = [...new Set(r.linhas.filter(l => (l.tipo === "PECA" || l.tipo === "FERRAGEM") && !l.ref && !/^OPERACAO/.test(l.cod || "")).map(l => l.cod))];
          m.martelo.preco = r.preco; const it = ITENS.find(x => x.id === m.martelo.item_id); if (it) it.preco = r.preco;
          linha.nota = "atualizado (item " + m.martelo.item_id + ")"; assentaDescricao(m);
        } else {
          diz(`${criar ? "A criar" : "A calcular"} ${m.name}…`);
          const r = await pede(criar ? "cfg_criar" : "cfg_simular", {config: c.config});
          linha.preco = r.preco; linha.custo = r.custo; linha.n = r.linhas.length; linha.avisos = linha.avisos.concat(r.avisos || []);
          linha.semMat = [...new Set(r.linhas.filter(l => (l.tipo === "PECA" || l.tipo === "FERRAGEM") && !l.ref && !/^OPERACAO/.test(l.cod || "")).map(l => l.cod))];
          if (criar) { assentaDescricao(m); m.martelo = {item_id: r.item_id, preco: r.preco}; ITENS.push({id: r.item_id, nome: m.name, H: m.h, L: m.w, P: m.d, qt: m.qty, preco: r.preco}); linha.nota = "criado (item " + r.item_id + ")" + (r.desenho_guardado === false ? " · desenho não guardado (falta a migração)" : ""); }
          else m.martelo_preco = r.preco;
        }
      } catch (e) { linha.erro = e.message; }
      linhas.push(linha);
    }
    bPreco.disabled = bCriar.disabled = bTodos.disabled = false; // (o «Criar» ficava apagado depois de pedir o preço)
    if (criar) guardaJa();
    tabsTxt = ""; desenhaTabs(); precoAtivo(); if (S.renderLeft) S.renderLeft();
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
    corpo.append(h("p", {class: "muted"}, criou ? "Ficaram como itens normais no orçamento. Pode continuar no custeio do Martelo." : "É o preço do custeio verdadeiro, com os materiais do orçamento. Nada foi gravado."),
      t, h("p", {}, h("b", {}, "Total: " + eur(total))));
    document.querySelector("#modal").showModal();
  }

  // ---------- rascunho (fica neste computador, por orçamento) ----------
  let libTxt = "";
  function guardaJa() {
    clearTimeout(gT); if (!B) return;
    const dados = {projeto: S.P}, lt = JSON.stringify(S.lib || []);
    if (lt !== libTxt) { dados.biblioteca = S.lib || []; libTxt = lt; } // os modelos gravados ficam num ficheiro deste computador
    pede("cfg_guardar", dados).catch(() => {});
  }
  window.guardaJa = guardaJa;
  window.SIM_ON_SAVE = () => { clearTimeout(gT); gT = setTimeout(guardaJa, 900); desenhaTabs(); clearTimeout(pT); pT = setTimeout(precoAtivo, 1500); };

  // ---------- barra de baixo: o preço do Martelo, sempre atualizado ----------
  document.head.append(h("style", {html: `.price .tot,.price #price-parts{display:none!important}
#mt-det{display:flex;gap:18px;flex:1;min-width:0;overflow:hidden;white-space:nowrap}#mt-det div{line-height:1.25}#mt-det small{display:block;opacity:.7;font-size:11px}#mt-det b{font-size:14px}
#mt-preco{margin-left:auto;text-align:right;line-height:1.2}#mt-preco small{display:block;opacity:.75}#mt-preco b{font-size:24px}#mt-preco.velho b{opacity:.45}`}));
  const elPreco = h("div", {id: "mt-preco"}, h("small", {}, "Preço do Martelo"), h("b", {}, "—"));
  const elDet = h("div", {id: "mt-det"});
  document.querySelector(".price #cost-btn").before(elDet, elPreco);
  // detalhe do preço do item: custo, margem e de onde vem o custo (tudo do custeio do Martelo)
  function poeDetalhe(m, r) {
    elDet.innerHTML = ""; if (!r) return;
    const soma = tipos => r.linhas.filter(l => tipos.includes(l.tipo)).reduce((s, l) => s + (l.custo || 0), 0);
    const pecas = soma(["PECA"]), ferr = soma(["FERRAGEM", "ACESSORIO"]), outros = Math.max(0, (r.custo || 0) - pecas - ferr), marg = (r.preco || 0) - (r.custo || 0);
    const q = m.qty || 1, cel = (rot, val, tit) => h("div", {title: tit || ""}, h("small", {}, rot), h("b", {}, val));
    elDet.append(cel("Peças", eur(pecas), "Custo das linhas de peça no custeio (placa, orlas e o que a peça leva)"), cel("Ferragens", eur(ferr), "Custo das linhas de ferragem e acessórios"),
      outros > 0.005 ? cel("Outros", eur(outros), "Operações, mão de obra e outras linhas") : null,
      cel("Custo", eur(r.custo), "Custo produzido do item"), cel(`Margens (${r.custo ? Math.round(marg / r.custo * 100) : 0} %)`, eur(marg), "Preço menos custo: margens e custos administrativos do orçamento"),
      cel("Linhas", String(r.linhas.length), "Linhas de custeio que o item vai ter"),
      q > 1 ? cel(`Total × ${q}`, eur((r.preco || 0) * q), "Preço unitário vezes a quantidade") : null);
  }
  { const lb = document.querySelector(".price .lbl b"); if (lb) lb.textContent = "Preço do custeio do Martelo"; }
  let pT = null, pN = 0;
  function poePreco(rotulo, valor, velho) { elPreco.firstChild.textContent = rotulo; elPreco.lastChild.textContent = valor == null ? "—" : eur(valor); elPreco.classList.toggle("velho", !!velho); }
  async function precoAtivo() {
    if (!B) return;
    const escolhido = S.sel && S.P.modules.find(x => x.id === S.sel.mod || (S.Model.findMod(S.P, S.sel.mod) || {top: {}}).top.id === x.id);
    const m = artigoDe(ativo) || escolhido || (S.P.modules.length === 1 ? S.P.modules[0] : null), n = ++pN;
    if (!m) { // «Todos» sem nenhum artigo escolhido: a soma do que já se sabe
      const tot = S.P.modules.reduce((s, x) => s + ((x.martelo && x.martelo.preco) || x.martelo_preco || 0) * (x.qty || 1), 0) + semDesenho().reduce((s, it) => s + (it.preco || 0) * (it.qt || 1), 0);
      elDet.innerHTML = ""; elDet.append(h("div", {}, h("small", {}, "Itens"), h("b", {}, String(S.P.modules.length + semDesenho().length))));
      return poePreco("Soma dos itens (preço do Martelo)", tot, false);
    }
    poePreco(`${m.name} · a calcular…`, m.martelo_preco || (m.martelo && m.martelo.preco), true);
    try {
      const r = await pede("cfg_simular", {config: configDe(m).config});
      if (n !== pN) return; // entretanto houve outra alteração
      m.martelo_preco = r.preco; poeDetalhe(m, r); if (S.renderLeft) S.renderLeft();
      const gravado = m.martelo && m.martelo.item_id ? m.martelo.preco : null;
      poePreco(`${m.name} · preço do Martelo` + (gravado != null && Math.abs(gravado - r.preco) > 0.005 ? ` (no orçamento: ${eur(gravado)} — por atualizar)` : ""), r.preco, false);
      tabsTxt = ""; desenhaTabs();
    } catch (e) { if (n === pN) { poePreco(`${m.name} · sem preço: ${e.message}`, null, true); elDet.innerHTML = ""; } }
  }
  let selAntes = null;
  setInterval(() => { // nomes e medidas mudam no painel: os separadores acompanham; e o preço segue o artigo escolhido no 3D
    desenhaTabs();
    const top = S.sel ? ((S.Model.findMod(S.P, S.sel.mod) || {top: {}}).top.id || null) : null;
    if (top !== selAntes) { selAntes = top; if (!artigoDe(ativo)) precoAtivo(); }
  }, 700);

  async function iniciar() {
    try {
      const d = await pede("cfg_inicio");
      IDS = d.pecas || {}; CODIGO = d.codigo || ""; ITENS = d.itens || []; ORC_VS = d.vs || {}; MODS = d.modulos || []; MAQ = d.maquinas || [];
      if (Array.isArray(d.biblioteca)) { S.lib = d.biblioteca; libTxt = JSON.stringify(d.biblioteca); }
      if (d.rascunho && d.rascunho.projeto) S.P = d.rascunho.projeto;
      else { const p = M.newProject(); p.modules = []; p.title = "Orçamento " + CODIGO; p.client = d.cliente || ""; p.wall.show = false; p.wall.len = 30000; S.P = p; }
      const P = S.P, ids = new Set(ITENS.map(it => it.id));
      P.wall.show = false; // dentro do Martelo cada artigo é um item: a parede e os avisos de «não cabe na parede» não fazem sentido
      // os materiais do orçamento mandam: o desenho mostra-os (cores, espessuras) e o painel da direita também
      ORC_VS_SIM = {};
      for (const [k, chaves] of Object.entries(VSMAP)) { const ch = chaves.find(c => ORC_VS[c] && M.MP[ORC_VS[c]]); if (ch) ORC_VS_SIM[k] = ORC_VS[ch]; }
      P.vs = {...M.CAT.valueset, ...P.vs, ...ORC_VS_SIM};
      // itens apagados no Martelo deixam de estar ligados (o desenho fica, como artigo novo)
      P.modules.forEach(m => { if (m.martelo && !ids.has(m.martelo.item_id)) delete m.martelo; });
      // itens do orçamento que têm desenho guardado e ainda não estão neste rascunho
      for (const it of ITENS) if (it.desenho && !P.modules.some(m => m.martelo && m.martelo.item_id === it.id)) {
        const m = it.desenho; M.migrate({modules: [m]}); m.martelo = {item_id: it.id, preco: it.preco};
        const fs = P.modules.map(M.foot); m.x = fs.length ? Math.max(...fs.map(g => g.x + g.w)) + 300 : 0; m.z = 0; m.rot = 0; m.elev = m.elev || 0;
        P.modules.push(m);
      }
      P.modules.forEach(m => { if (m.martelo) { const it = ITENS.find(x => x.id === m.martelo.item_id); if (it) m.martelo.preco = it.preco; } });
      ligaRegras(d);
      // roupeiros escritos no «Pedido» que ainda não têm artigo: entram como caixa com as medidas do desenho do cliente
      let primeiro = null;
      for (const a of d.pedido || []) if (!P.modules.some(m => m.pedido === a.u)) { const m = novoArtigo(a.n, a.H, a.L, a.P, a.qt, {pedido: a.u}); primeiro = primeiro || m; }
      const dlg = document.querySelector("#helpdlg"); if (dlg && dlg.open) dlg.close();
      diz(`${CODIGO} · ${Object.keys(IDS).length} peças da Biblioteca`);
      const alvo = primeiro || P.modules.find(m => !(m.martelo && m.martelo.item_id));
      escolhe(alvo ? alvo.id : "todos");
      if (primeiro) guardaJa();
      window.MARTELO_CFG.pronto = true; // (o exportador dos «Desenhos 3D» espera por isto)
    } catch (e) { diz("Sem ligação ao Martelo: " + e.message); }
  }
  new QWebChannel(qt.webChannelTransport, c => { B = c.objects.martelo; B.resposta.connect(resposta); iniciar(); });
})();
