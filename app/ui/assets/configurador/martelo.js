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
  // Objetos só de desenho (ex.: máquina de lavar): aparecem no 3D e nunca vão para o custeio.
  const soDesenho = m => !!(m && m.objeto);
  function variante(o, tipo) {
    const t = T[tipo], vm = (t && t.vm) || []; if (!vm.length) return null;
    if(tipo==="gavetas_ext" || tipo==="gaveta_int") {
      const caixa=o.p?.caixa==="F"?"N":o.p?.caixa||"N";
      const pux=tipo==="gavetas_ext"?!o.ferr?.puxador?.off:!!o.un?.some(u=>u.k==="puxador");
      const v=vm.find(x=>x.set?.caixa===caixa && !!(x.on||x.un||[]).includes("puxador")===pux);
      if(v) return v;
    }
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
    rodape_pvc: ["FERRAGEM_RODAPE_PVC_ALUM"], led: ["ILUMINACAO_CALHA_LED"], transformador: ["ILUMINACAO_TRANSFORMADOR"], corredica: ["FERRAGEM_CORREDICA"],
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
    if (o.mat) { const ref = o.mat[0] === "=" ? minhas.find(p=>p.mat)?.mat || M.vsGet(S.P, art, o.mat.slice(1)) : o.mat; if (ref) t["*MATERIAL"] = o.mat.startsWith("=@") ? {ref,seguir:o.mat.slice(2)} : ref; }
    else {
      const pr = minhas.find(p => p.mi && p.mi.regra && p.mat);
      const natural = pr && pr.mi.chave ? (M.REGRAS.itens[((TOPO || {}).martelo || {}).item_id] || {})[pr.mi.chave] || M.REGRAS.vsm[pr.mi.chave] : null;
      if (pr && pr.mat !== natural) t["*MATERIAL"] = pr.mat;
      const pc = !pr && M.CAT.tipos[o.tipo]?.chave_material && minhas.find(p => p.mat && p.mi && p.mi.chave === M.CAT.tipos[o.tipo].chave_material);
      if (pc) t["*MATERIAL"] = pc.mat; // linha propria da peca (porta de correr -> MATERIAL_PORTAS_CORRER)
    }
    // caixa e fundo da gaveta com material próprio (não é o da frente): trocam as linhas da caixa
    if (o.matCx) { t.MATERIAL_LADOS_GAVETA = o.matCx; t.MATERIAL_TRASEIRA_GAVETA = o.matCx; }
    if (o.matFd) t.MATERIAL_FUNDO_GAVETA = o.matFd;
    for (const [g, x] of Object.entries(o.ferr || {})) if (x && x.ref && CHV[g]) t[CHV[g]] = x.ref;
    for (const u of o.un || []) if (u.ref && CHV[u.k]) t[CHV[u.k]] = u.ref;
    for (const x of minhas.flatMap(p => p.hw || [])) if (x.regra && x.ref && CHV[x.grupo] && !t[CHV[x.grupo]]) t[CHV[x.grupo]] = x.ref;
    return Object.keys(t).length ? t : undefined;
  }
  const DIVISOR = {v: "DIVISORIA", d: "PAINEL"};
  const PT = {prateleira: "PRATELEIRA_AMOVIVEL", teto: "TETO", fundo: "FUNDO"};
  const TIPO_DIV = {DIVISORIA: "divisoria", PAINEL: "painel", PRATELEIRA_AMOVIVEL: "prateleira", PRATELEIRA_FIXA: "prateleira_fixa", TETO: "teto", FUNDO: "fundo"};

  // ---------- descrição do item no orçamento ----------
  // Título e linhas «- …» como o Paulo escreve à mão: interiores, frentes, puxador, dobradiças, gavetas, pés, remates.
  // Sai do que está desenhado (materiais e ferragens verdadeiros); no painel do artigo pode ser mudada à mão (m.desc).
  function descricaoAuto(m) {
    const ls = S.layouts.filter(l => l.top === m || l.m === m), parts = ls.flatMap(l => l.L.parts), arts = ls.map(l => l.m);
    const MPd = (ref,f=()=>true) => String(parts.find(p=>p.mat===ref && p.nomeLocal && f(p))?.nomeLocal || (M.MP[ref] || {}).d || ref || "").trim();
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
    if(m.canto?.painel) linhas.push("Canto cego "+(m.canto.lado==="E"?"esquerdo":"direito")+" · painel de canto "+m.canto.largura+" mm");
    else if(m.canto) linhas.push("Canto cego "+(m.canto.lado==="E"?"esquerdo":"direito")+
      " · zona cega "+m.canto.largura+" mm"+pecas("remate_v").filter(o=>o.canto).map(o=>" · remate "+o.p.lr+" mm").join(""));
    { const pf = M.perfil(m), hs = (pf || []).map(q => q[1]); if (pf) linhas.push((m.contorno.vista === "cima" ? "Roupeiro com a parede de trás em ângulo: profundidade de " : "Roupeiro sutado" + (m.contorno.vista === "lado" ? " para trás" : "") + ": altura de ") + Math.round(Math.max(...hs)) + " a " + Math.round(Math.min(...hs)) + " mm"); }
    if (corpo) linhas.push("Interiores " + MPd(corpo,p=>!frente(p)&&!porFora(p)));
    for(const ar of new Set(parts.filter(p=>p.aro).map(p=>p.aro)))
      linhas.push([ar.nome,"aro "+ar.perfil,ar.cor,"vidro "+ar.vidro].join(" · "));
    if (fr) linhas.push("Frentes " + MPd(fr,frente));
    // puxador «J» com medidas pedidas pelo cliente: vão escritas (só quando alguém as definiu numa porta)
    const medidasJ = r => { if (!M.ePuxadorJ(r)) return ""; const s = [...new Set(pecas("portas").filter(o => +o.p.pj_c > 0).map(o => `${+o.p.pj_c} mm, ` + (+o.p.pj_a > 0 ? `a ${+o.p.pj_a} mm do chão` : "desde a base da porta"))), ...new Set(pecas("gavetas_ext").filter(o => +o.p.pj_c > 0 && !((o.ferr || {}).puxador || {}).off).map(o => `gavetas: ${+o.p.pj_c} mm`))]; return s.length ? " (" + s.join(" / ") + ")" : ""; };
    refs(x => x.tipo_mp === "PUXADOR").forEach(r => linhas.push("Puxador " + MPd(r) + medidasJ(r)));
    refs(x => x.tipo_mp === "DOBRADICAS").forEach(r => linhas.push("Dobradiças " + MPd(r)));
    if (gav) { const c = refs(x => x.grupo === "corredica"); linhas.push(`${gav} Gaveta${gav > 1 ? "s" : ""}` + (c.length ? " # Corrediças " + c.map(MPd).join(" / ") : "")); }
    const ac = {}; hw.filter(x => x.ac && x.ref).forEach(x => { ac[x.ref] = (ac[x.ref] || 0) + x.q; });
    Object.entries(ac).forEach(([r, q]) => linhas.push(`${Math.round(q)} Gaveta${q > 1 ? "s" : ""} com ${MPd(r)}`));
    const nVar = parts.filter(p => p.kind === "varao").length; if (nVar) linhas.push(`${nVar} Var${nVar > 1 ? "ões" : "ão"}`);
    if (parts.some(p => p.tipo === "led")) linhas.push((m.luz || sistemaLed(m, parts)?.op)?.separado ? "LED opcional em item separado" : "Fita LED");
    refs(x => x.grupo === "pe" || (x.tipo_mp === "PES" && x.un)).forEach(r => linhas.push("Pés " + MPd(r)));
    for(const [tipo,nome] of [["rodape","Rodapé"],["rodape_pvc","Rodapé PVC/Alumínio"],["rodateto","Rodateto"]]) {
      const lista=pecas(tipo);
      for(const o of lista) linhas.push(nome+" H"+o.p.alt+(lista.length>1 || (o.p.pos||"F")!=="F"?" · "+T.rodape.params.pos.op[o.p.pos||"F"]:""));
    }
    const la = pecas("lateral_acab").length; if (la) linhas.push(la > 1 ? "Laterais Acabamento" : "Lateral Acabamento");
    // (só os remates de parede: os enchimentos de 35 mm do bloco de gavetas são outra variante da mesma peça e não contam aqui)
    const rv = pecas("remate_v").filter(o => !o.canto && !/ENCHIMENTO|GUARNICAO/i.test(o.vm || "")).length; if (rv) linhas.push(rv > 1 ? "Remates Verticais (Parede)" : "Remate Vertical (Parede)");
    const gn = pecas("guarnicao").length; if (gn) linhas.push(gn > 1 ? "Guarnições" : "Guarnição");
    if (pecas("recorte_pilar").length) linhas.push("Recorte Pilar 'L'");
    if (pecas("recorte_viga").length) linhas.push("Recorte Viga");
    [...new Set(arts.filter(a => a.mmod).map(a => a.mmod.nome))].forEach(n => linhas.push("Módulo " + n));
    const np = abrir || correr;
    // sem portas nem gavetas exteriores e com o nome a ser só um código (RP_01, R2, «Artigo novo»): «CLOSET SEM PORTAS»;
    // um nome que diz o que é («Estante», «Caixa») continua a ser o título
    const closet = !np && !pecas("gavetas_ext").length && /^(?:[A-Z]{1,4}_?\d+|Artigo novo)$/i.test(String(m.name).trim());
    // artigo de lavandaria (o próprio ou um módulo lá dentro): «LAVANDARIA» em vez de «ROUPEIRO n PORTAS»
    const lav = arts.some(a => a.lavandaria || a.maquina || /^(?:lavandaria|LAV_\d+$)/i.test(String(a.name || "")));
    const titulo = m.tit ? String(m.tit).toUpperCase() : np && m.canto?.caixotes ? `COLUNA DE CANTO ${np} PORTA${np > 1 ? "S" : ""} ABRIR` : lav ? "LAVANDARIA" : np ? `ROUPEIRO ${np} PORTA${np > 1 ? "S" : ""} ${abrir ? "ABRIR" : "CORRER"}` : m.root?.kids?.some(n=>n.sub?.retorno) ? "CLOSET EM U SEM PORTAS" : closet ? "CLOSET SEM PORTAS" : String(m.name).toUpperCase();
    return [titulo, ...[...new Set(linhas)].map(l => "- " + l)].join("\n"); // linhas iguais (um rodapé por módulo em zonas): uma só vez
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
    const R = U.filter((l, i) => i === 0 || !(sB.has(l) && (!sN.has(l) || U.indexOf(l) < i))); // o desenho deixou de ter, ou está repetida: sai, se não foi mexida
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

  const texturas = new Map(), pendentesIVIS = new Set();
  function textura(ref, descricao="") {
    const chave=JSON.stringify([ref,descricao]);
    if (!B) return Promise.resolve(null);
    if (!texturas.has(chave)) {
      pendentesIVIS.add(chave);
      texturas.set(chave, pede("cfg_textura", {ref,descricao}).then(url => {
      if (!url) return null;
      return new Promise(ok => new THREE.TextureLoader().load(url, t => {
        t.colorSpace = THREE.SRGBColorSpace;
        t.wrapS = t.wrapT = THREE.RepeatWrapping;
        ok(t);
      }, undefined, () => ok(null)));
    }).catch(() => null).finally(()=>pendentesIVIS.delete(chave)));
    }
    return texturas.get(chave);
  }

  function materiaisDe(m) {
    const vs = {};
    for (const k of Object.keys(m.vs || {})) {
      if (!m.vs[k]) continue;
      const ref = (VSMAP[k]?.[0]?.startsWith("MATERIAL_") ? M.vsGeral : M.vsGet)(S.P, m, k);
      if (!M.MP[ref]) throw Error("Referência inválida ou ligação circular em " + k);
      const chaves = (VSMAP[k] || []).filter(ch => ch in ORC_VS);
      if (!chaves.length && k === "rodape_pvc") continue;
      if (!chaves.length) throw Error("Sem linha no ValueSet para " + k + ". Reveja o artigo.");
      for (const ch of chaves) vs[ch] = {ref};
    }
    for (const [ch, ref] of Object.entries(m.vsChaves || {})) {
      if (!M.MP[ref]) throw Error("Referência indisponível em " + ch);
      vs[ch] = m.vsLocal?.[ch]?.ref_le===ref ? {ref,local:m.vsLocal[ch]} : {ref};
    }
    for(const [ch,grupo] of Object.entries(m.vsGrupos||{})) {
      if(!grupo.length) continue;
      (vs[ch] ||= {ref:null}).grupo=grupo;
    }
    const herdar = Object.keys(ORC_VS).filter(ch => !(ch in vs) && M.MP[ORC_VS[ch]] &&
      categoria(ch)!=="OUTROS");
    return {vs, herdar, base_vs:ORC_VS};
  }

  const categorias = {MATERIAIS:"Materiais", FERRAGENS:"Ferragens", SISTEMAS_CORRER:"Sistemas de correr",
    ILUMINACAO:"Iluminação", ORLAS:"Orlas", ACABAMENTOS:"Acabamentos", ACESSORIOS:"Acessórios", OUTROS:"Outros"};
  function categoria(ch) {
    const g=M.REGRAS.vsGrupos?.[ch];
    if (categorias[g]) return g;
    if (/SISTEMAS?_CORRER/.test(ch)) return "SISTEMAS_CORRER";
    return ({MATERIAL:"MATERIAIS",FERRAGEM:"FERRAGENS",ILUMINACAO:"ILUMINACAO",
      ORLA:"ORLAS",ACABAMENTO:"ACABAMENTOS",ACESSORIO:"ACESSORIOS"})[ch.split("_")[0]] || "OUTROS";
  }

  const mudouNoImpacto=l=>l.valores && (l.referencias?.length || l.valores[0]!==l.valores[1] || l.valores[2]!==l.valores[3]);
  function reverImpacto(plano) {
    return new Promise(resolve=>{
      const dlg=h("dialog",{"aria-label":"Impacto no orçamento",style:"width:min(1120px,94vw);max-height:88vh;overflow:auto;border:0;border-radius:12px;padding:22px"});
      const diferenca=(a,b)=>{const d=Math.round((b-a)*100)/100;return (d>0?"+":"")+eur(d);};
      const calculadas=plano.linhas.filter(l=>l.valores);
      const fora=plano.linhas.filter(l=>!l.valores);
      const linhas=calculadas.filter(mudouNoImpacto);
      const [ca,cb,pa,pb]=plano.totais;
      const terminar=aceite=>{dlg.close();dlg.remove();resolve(aceite);};
      const voltar=h("button",{class:"btn",title:"Voltar às escolhas sem gravar",onclick:()=>terminar(false)},"Voltar sem gravar");
      const gravar=h("button",{class:"btn primary",title:"Altera apenas os padrões da versão. Os itens ficam intactos.",onclick:()=>terminar(true)},"Confirmar e gravar ValueSet");
      dlg.append(h("h3",{},"Impacto no orçamento · "+CODIGO),
        h("p",{},"Comparação dos desenhos gravados com os padrões atuais e propostos. Quantidades incluídas. Os rascunhos locais ficam de fora."),
        h("div",{style:"display:flex;gap:24px;flex-wrap:wrap;padding:12px 0"},
          h("b",{},calculadas.length+" de "+plano.linhas.length+" itens simulados · "+linhas.length+" com diferença"),
          !!calculadas.length && h("b",{class:"so-interno"},"Variação de custo "+diferenca(ca,cb)),
          !!calculadas.length && h("b",{},"Variação de preço "+diferenca(pa,pb))));
      const lista=h("details",{open:true},h("summary",{},"Prioridades a alterar"));
      for(const c of plano.alteracoes) lista.append(h("div",{},c.chave.replaceAll("_"," ")+" · "+c.antes+" → "+c.depois+(c.local?" · edição local":"")));
      dlg.append(lista);
      if(calculadas.length) {
        const tabela=h("table",{class:"mt-t",style:"width:100%;margin:12px 0;font-variant-numeric:tabular-nums"},
          h("tr",{},...["Item","Qt.","Custo atual","Proposto","Dif. custo","Preço atual","Proposto","Dif. preço"].map((t,i)=>h("th",{class:i>1&&i<5?"so-interno":""},t))));
        function linha(nome,qt,[a,b,c,d],total=false) {
          tabela.append(h("tr",{},...[nome,qt,eur(a),eur(b),diferenca(a,b),eur(c),eur(d),diferenca(c,d)].map((t,i)=>
            h(total?"th":"td",{class:i>1&&i<5?"so-interno":"",style:"text-align:"+(i?"right;white-space:nowrap":"left")},t))));
        }
        for(const l of [...linhas,...calculadas.filter(l=>!mudouNoImpacto(l))]) {
          linha(l.nome+(l.led?" · LED":""),l.qt,l.valores);
          if(l.referencias?.length) tabela.append(h("tr",{},h("td",{colspan:8},l.referencias.join(" · "))));
          if(l.avisos?.length) tabela.append(h("tr",{},h("td",{colspan:8},"A rever · "+l.avisos.join(" · "))));
        }
        linha("Total simulado","",plano.totais,true);
        dlg.append(h("div",{style:"overflow:auto;max-height:38vh"},tabela));
      }
      if(fora.length) dlg.append(h("details",{open:true},h("summary",{},"Fora dos totais · "+fora.length),
        ...fora.map(l=>h("div",{},l.nome+" × "+l.qt+" · "+l.motivo))));
      if(!calculadas.length) dlg.append(h("p",{},"Sem itens para calcular. Não há estimativa de custo ou preço."));
      dlg.append(h("p",{},"A confirmação grava só o ValueSet do orçamento. Os custeios e preços dos itens mantêm-se até uma atualização individual ou em lote."),
        h("div",{class:"row",style:"justify-content:flex-end;gap:8px"},voltar,gravar));
      dlg.oncancel=e=>{e.preventDefault();terminar(false);};
      document.body.append(dlg);dlg.showModal();voltar.focus();
    });
  }

  function editor(m) {
    let copiado=null, parafuso="";
    const unioes="FERRAGEM_UNIOES";
    const liquido=x=>{
      const valor=x?.preco_liquido;
      return valor==null || valor==="" || !Number.isFinite(+valor)?"Sem preço":
        (+valor).toLocaleString("pt-PT",{minimumFractionDigits:2,maximumFractionDigits:4})+" €"+(x.unidade?"/"+x.unidade:"");
    };
    const dlg=h("dialog",{style:"width:min(1280px,94vw);max-height:88vh;overflow:auto;border:0;border-radius:12px;padding:22px"});
    const base={...ORC_VS}, inicial={...m?.vsChaves};
    let artigo=!!m, grupo="", copia={...(m?inicial:base)}, ocupado=false;
    let locais=artigo?{...m.vsLocal}:{}, grupos=artigo?{...m.vsGrupos}:{};
    const destino=h("select",{"aria-label":"Destino do ValueSet"},
      m && h("option",{value:"item"},"Artigo · "+m.name+" (rascunho)"),h("option",{value:"orc"},"Orçamento · "+CODIGO));
    const filtro=h("input",{placeholder:"Pesquisar linha, referência ou descrição…",style:"width:100%;padding:8px"});
    const tabs=h("div",{class:"row",style:"flex-wrap:wrap"});
    const info=h("div",{class:"muted",role:"status"});
    const aplicar=h("button",{class:"btn primary"});
    const importar=h("button",{class:"btn"},"Importar modelo ValueSet");
    const grid=h("div",{style:"display:grid;grid-template-columns:minmax(155px,1fr) minmax(0,2fr) minmax(0,2fr);gap:8px;align-items:center"});
    const anterior=()=>artigo ? inicial : base;
    const alteradas=()=>[...new Set([...Object.keys(anterior()),...Object.keys(copia),...Object.keys(grupos)])].filter(k=>(k===unioes && parafuso) || grupos[k] !== (artigo?m.vsGrupos?.[k]:undefined) || copia[k]!==anterior()[k] || locais[k] !== (artigo?m.vsLocal?.[k]:undefined));
    const normal=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim();
    function linhas() {
      resumo.textContent="";
      const mudancas=alteradas();
      impacto.style.display=artigo?"":"none";
      aplicar.textContent=(artigo?"Aplicar ao artigo e simular":"Rever impacto no orçamento")+" ("+mudancas.length+")";
      aplicar.disabled=!mudancas.length || !!(bloqueio && !artigo);
      aplicar.title=artigo?"Altera o rascunho deste artigo e simula o preço.":bloqueio || "Compara os itens da versão antes de confirmar a alteração dos padrões.";
      const chaves=[...new Set([...Object.keys(base),...Object.keys(inicial),...Object.keys(copia),...Object.keys(grupos)])].sort();
      tabs.replaceChildren(...Object.entries({"":"Todos",...categorias,edit:"Editadas"}).map(([k,n])=>{
        const qtd=k==="edit"?mudancas.length:chaves.filter(ch=>!k||categoria(ch)===k).length;
        return h("button",{class:"btn small "+(grupo===k?"primary":"ghost"),onclick:()=>{grupo=k;linhas();}},n+" ("+qtd+")");
      }));
      importar.disabled=grupo==="edit";
      importar.textContent="Importar modelo · "+(categorias[grupo]||"todas as categorias");
      grid.replaceChildren(...["Linha","Orçamento",m?"Artigo · "+m.name:""].map(x=>h("b",{},x)));
      for(const ch of chaves) {
        if(grupo && (grupo==="edit"?!mudancas.includes(ch):categoria(ch)!==grupo)) continue;
        const nome=ch.replaceAll("_"," "), ref=copia[ch]||base[ch];
        const orcOps=M.REGRAS.prioridades?.[ch] || M.REGRAS.ops[ch] || [];
        const disponiveis=[...(grupos[ch] || (artigo && M.REGRAS.opsItem?.[m.martelo?.item_id]?.[ch]) || orcOps)];
        if(ch===unioes && artigo && !grupos[ch] && !disponiveis.some(x=>x.p===2)) {
          const herdadas=orcOps.filter(x=>x.p===2);
          if(herdadas.length===1) disponiveis.push({...herdadas[0],nome:herdadas[0].nome+" (do orçamento)"});
        }
        const local=locais[ch];
        const alternativas=local?[{...local,ref:local.ref_le,p:1,nome:local.descricao_no_orcamento},...disponiveis.filter(x=>x.p>1)]:disponiveis;
        const atual=alternativas.find(x=>x.ref===ref) || M.REGRAS.ops[ch]?.find(x=>x.ref===ref)
          || (M.MP[ref] && {nome:M.MP[ref].d,preco_liquido:M.MP[ref].preco,unidade:M.MP[ref].un});
        const etiqueta=r=>r ? ((M.REGRAS.ops[ch]||[]).find(x=>x.ref===r)?.nome || M.MP[r]?.d || "indisponível")+" · "+r : "—";
        if(!normal([nome,...alternativas.map(x=>[x.ref,x.nome].join(" ")),etiqueta(ref),etiqueta(base[ch]),etiqueta(inicial[ch])].join(" ")).includes(normal(filtro.value))) continue;
        const k=Object.keys(VSMAP).find(k=>VSMAP[k].includes(ch));
        const herda=m?.vs?.[k]?M.vsGet(S.P,{...m,vsChaves:{}},k):base[ch];
        const titulo=h("small",{},(mudancas.includes(ch)?"● ":"")+nome);
        const opcoesVS=alternativas.length>1 || grupos[ch] ? h("details",{style:"grid-column:1/-1;background:#f8f4ef;border-radius:8px;padding:6px 12px;margin-bottom:6px"},
          h("summary",{style:"cursor:pointer;font-weight:600"},nome+" · "+alternativas.length+" opções"),
          h("div",{style:"display:grid;grid-template-columns:48px 1fr 100px 150px;gap:8px;padding:6px;color:#604c3e"},"Prior.","Descrição","Referência","Preço líquido"),
          ...alternativas.map(x=>h("div",{style:"display:grid;grid-template-columns:48px 1fr 100px 150px;gap:8px;padding:6px;border-top:1px solid #dfd6cc"},
            h("b",{},"P"+(x.p??"—")),x.nome||M.MP[x.ref]?.d||"Sem descrição",h("code",{},x.ref||"—"),h("strong",{},liquido(x))))) : null;
        grid.append(titulo);
        const op=Object.fromEntries((M.REGRAS.ops[ch]||[]).map(x=>[x.ref,x.ref+" · "+x.nome]));
        if(artigo) {grid.append(h("small",{},etiqueta(base[ch])));}
        if(!artigo && !ref) {grid.append(h("span",{},"—"),h("small",{},etiqueta(inicial[ch])));continue;}
        const tipo=categoria(ch)==="MATERIAIS"?"PLACAS":M.MP[ref]?.tipo||"FERRAGENS";
        const opts=artigo?{"":"Herdar · "+(herda?etiqueta(herda):"sem padrão"),...op}:{"":"Sem alteração",...op};
        if(base[ch]) opts[base[ch]]=etiqueta(base[ch]);
        const guardado=artigo && ITENS.find(x=>x.id===m.martelo?.item_id)?.vs_nomes?.[ch];
        if(guardado?.nome && guardado.ref===ref) opts[ref]=guardado.nome+" · "+ref+" · local";
        if(locais[ch]) opts[ref]=ref+" · "+(locais[ch].descricao_no_orcamento||locais[ch].nome_opcao||ref)+" · "+liquido(locais[ch]);
        for(const x of alternativas) if(x.ref && !locais[ch] && !guardado?.nome && !opts[x.ref]) opts[x.ref]=x.nome+" · "+x.ref;
        if(grupos[ch]) for(const x of alternativas) if(x.ref && !locais[ch]) opts[x.ref]=x.nome+" · "+x.ref+" · P"+(x.p??"—");
        const el=S.refPicker(tipo,copia[ch]||"",opts,v=>{
          if(ch===unioes) parafuso="";
          delete locais[ch]; if(!v) delete grupos[ch];
          if(v) copia[ch]=v; else if(!artigo && base[ch]) copia[ch]=base[ch]; else delete copia[ch];
          linhas();
        },nome,true);
        el.style.cssText="width:100%;min-width:0;padding:6px";
        const editar=h("button",{class:"btn small",title:"Editar só nesta versão",onclick:async()=>{
          const origem=copia[ch]||herda;
          if(!origem) {info.textContent="Selecione primeiro uma matéria-prima.";return;}
          try {
            ocupado=true;dlg.inert=true;
            const local=await pede("cfg_linha_local",{chave:ch,ref:origem,item:artigo?m.martelo?.item_id:null,
              local:locais[ch]||grupos[ch]?.find(x=>x.ref===origem),destino:destino.selectedOptions[0].textContent});
            if(!local) return;
            if(!M.MP[local.ref_le]) throw Error("Referência inválida. Volte a selecionar uma matéria-prima.");
            if(ch===unioes) parafuso="";
            copia[ch]=local.ref_le;locais[ch]=local;linhas();
          } catch(e) {info.textContent=e.message;} finally {ocupado=false;dlg.inert=false;}
        }},"Editar");
        el.title=(el.selectedOptions[0]?.textContent||"")+" · "+liquido(atual);
        if(ch.startsWith("MATERIAL_")) {
          el.title+=" · Ctrl+C copia o material. Ctrl+V cola nesta linha.";
          el.addEventListener("keydown",ev=>{
            if(!ev.ctrlKey || !["c","v"].includes(ev.key.toLowerCase())) return;
            ev.preventDefault();ev.stopPropagation();
            if(ev.key.toLowerCase()==="c") {
              const dados=local||atual?.material||(grupos[ch]&&atual);
              copiado=ref?{ref,dados:dados?JSON.parse(JSON.stringify(dados)):null}:null;
              info.textContent=copiado?"Copiado "+ref+" · "+(atual?.nome||etiqueta(ref)):"Selecione um material.";
              return;
            }
            if(!copiado || !M.MP[copiado.ref]) {info.textContent="Copie primeiro um material disponível.";return;}
            copia[ch]=copiado.ref;
            if(copiado.dados) {
              const {id,ordem,codigo_opcao,operacoes,modelo_codigo,...dados}=copiado.dados;
              locais[ch]={...dados,chave:ch,ref_le:copiado.ref,prioridade:1,editado_localmente:true,origem_dados:"EDITADO_LOCALMENTE"};
            } else delete locais[ch];
            linhas();info.textContent=copiado.ref+" colado em "+nome+". Reveja antes de aplicar.";
          });
        }
        grid.append(h("div",{style:"min-width:0"},h("div",{style:"display:flex;gap:4px;min-width:0"},el,editar),
          h("small",{style:"display:block;overflow-wrap:anywhere;color:#594433"},(atual?.nome||etiqueta(ref))+" · "+liquido(atual))));
        if(!artigo) grid.append(h("small",{},m?etiqueta(inicial[ch]||herda):""));
        if(opcoesVS) grid.append(opcoesVS);
        if(ch===unioes && !disponiveis.some(x=>x.p===2)) {
          const painel=h("div",{style:"grid-column:1/-1;padding:8px;background:#fff2dc;color:#663c11;border-radius:6px"},
            "P2 · Parafusos sem referência. ");
          if(artigo) painel.append("Escolha os parafusos no ValueSet do orçamento.");
          else if(grupos[ch] || locais[ch] || ref!==base[ch]) painel.append("Conclua a escolha da prioridade 1 antes de acrescentar os parafusos.");
          else painel.append(S.refPicker("FERRAGENS",parafuso,{"":"Selecionar parafusos nas Matérias-Primas…"},v=>{
            parafuso=v;linhas();
          },"Parafusos P2",true));
          grid.append(painel);
        }
      }
    }
    const descartar=async()=>!alteradas().length || await confirma("Descartar alterações por aplicar neste destino?","Descartar");
    destino.onchange=async()=>{
      if(await descartar()) {
        parafuso=""; artigo=destino.value==="item"; copia={...anterior()}; grupos=artigo?{...m.vsGrupos}:{}; locais=artigo?{...m.vsLocal}:{}; grupo=""; filtro.value=""; info.textContent=""; linhas();
      } else destino.value=artigo?"item":"orc";
    };
    importar.onclick=async()=>{
      ocupado=true; dlg.inert=true; importar.disabled=true;
      try {
        const modelo=await pede("cfg_escolher_vs");
        if(!modelo||!dlg.open) return;
        const entradas=Object.keys(modelo.grupos||modelo.refs).map(ch=>[ch,modelo.refs[ch]]).filter(([ch])=>!grupo||categoria(ch)===grupo);
        const falta=entradas.filter(([,r])=>r&&!M.MP[r]);
        const indisponiveis=entradas.flatMap(([ch])=>(modelo.grupos?.[ch]||[]).filter(x=>x.ref&&!M.MP[x.ref]).map(x=>x.ref));
        const validas=entradas.filter(x=>!falta.includes(x));
        if(validas.length && alteradas().length && !await confirma("Substituir as escolhas coincidentes pelas do modelo?","Carregar")) return;
        for(const [ch,r] of validas) {
          if(ch===unioes) parafuso="";
          if(r) copia[ch]=r; else delete copia[ch];
          if(modelo.grupos?.[ch]) grupos[ch]=modelo.grupos[ch];
          delete locais[ch];
        }
        filtro.value="";
        info.textContent=modelo.codigo+" · "+validas.reduce((n,[k])=>n+(grupos[k]?.length||1),0)+" linhas carregadas. "+
          (falta.length?"Sem referência ativa, mantidas como estavam: "+falta.map(([k])=>k).join(", "):"")+
          (indisponiveis.length?" · Verifique as referências indisponíveis "+[...new Set(indisponiveis)].join(", "):"");
        linhas();
      } catch(e) {info.textContent=e.message;} finally {ocupado=false; dlg.inert=false; importar.disabled=grupo==="edit";}
    };
    const impacto=h("button",{class:"btn"},"Simular diferença");
    const resumo=h("div",{role:"status",style:"white-space:pre-line;max-height:105px;overflow:auto"});
    impacto.onclick=async()=>{
      if(ocupado) return;
      if(!artigo || !m || soDesenho(m)) return;
      ocupado=true;dlg.inert=true;resumo.textContent="A comparar…";
      try {
        const antes=configDe(m).config;
        const anteriores=[m.vsChaves,m.vsLocal,m.vsGrupos];
        let depois;
        try {
          m.vsChaves={...copia};m.vsLocal={...locais};m.vsGrupos={...grupos};
          S.render();
          depois=configDe(m).config;
        } finally {
          [m.vsChaves,m.vsLocal,m.vsGrupos]=anteriores;
          S.render();
        }
        const x=await pede("cfg_simular",{config:antes});
        const y=await pede("cfg_simular",{config:depois});
        const dif=(y.preco-x.preco)*(m.qty||1);
        resumo.textContent="Estimativa sem opção LED separada · "+m.name+" · "+eur(x.preco)+" → "+eur(y.preco)+"/un · "+eur(dif);
      } catch(e) {resumo.textContent="Comparação indisponível · "+e.message;}
      finally {dlg.inert=false;ocupado=false;}
    };
    aplicar.onclick=async()=>{
      if(ocupado||(!artigo && bloqueio)||!alteradas().length) return;
      if(artigo) {
        if(!S.P.modules.includes(m)) {info.textContent="Volte a selecionar o artigo.";return;}
        S.change(()=>{m.vsChaves={...copia};m.vsLocal={...locais};m.vsGrupos={...grupos};delete m.martelo_preco;});
        dlg.close(); precoAtivo(m); return;
      }
      const escolhas=Object.fromEntries(alteradas().map(ch=>[ch,{ref:copia[ch],local:locais[ch],grupo:grupos[ch]}]));
      ocupado=true;dlg.inert=true;
      try {
        if(parafuso) escolhas[unioes]={ref:base[unioes],parafuso};
        info.textContent="A comparar os itens gravados…";
        const plano=await pede("cfg_impacto_valueset",{escolhas,base});
        info.textContent="";
        if(!dlg.open || !await reverImpacto(plano) || !dlg.open) return;
        const d=await pede("cfg_valueset",{escolhas,base,token:plano.token});
        ++pN; ORC_VS=d.vs; M.REGRAS.vsm=d.vs; M.REGRAS.ops=d.vs_ops; M.REGRAS.prioridades=d.vs_prioridades;
        for (const [k,chaves] of Object.entries(VSMAP)) {
          const ch=chaves.find(c=>M.MP[ORC_VS[c]]);
          if (ch) S.P.vs[k]=ORC_VS_SIM[k]=ORC_VS[ch];
        }
        const afetados=new Set(plano.linhas.filter(mudouNoImpacto).map(l=>l.artigo));
        S.P.modules.forEach(x=>{
          delete x.martelo_preco;
          if(afetados.has(x.martelo?.item_id)) x.pendente3d=true;
        });
        S.limpaHistorico(); S.render(); guardaJa(); precoAtivo(); dlg.close();
        diz("ValueSet gravado. Simule e atualize os artigos para confirmar os novos preços.");
      } catch(e) {info.textContent=e.message;} finally {ocupado=false;dlg.inert=false;}
    };
    const fechar=async()=>{if(!ocupado && await descartar()) dlg.close();};
    dlg.oncancel=e=>{e.preventDefault();fechar();};
    const topo=h("div",{style:"position:sticky;top:0;background:white;z-index:1;display:grid;gap:8px;padding:8px 0"},
      h("div",{class:"row",style:"flex-wrap:wrap"},h("b",{},"ValueSet"),destino,aplicar,h("button",{class:"btn",onclick:fechar},"Fechar")),
      h("small",{},"Nos materiais, use Ctrl+C e Ctrl+V nos seletores para copiar entre linhas. O modelo inclui as linhas ativas e as respetivas prioridades. Expanda as opções de cada chave para as consultar. A pesquisa só filtra a vista. As peças com referência própria mantêm-na. O sistema LED já configurado mantém as suas escolhas. Grave o artigo no Martelo para atualizar o custeio."),
      tabs,h("div",{class:"row"},importar,filtro,impacto),info,resumo);
    dlg.append(topo,grid); filtro.oninput=linhas; linhas();
    dlg.onclose=()=>dlg.remove(); document.body.append(dlg); dlg.showModal();
  }

  // Acessórios por artigo. Os comprimentos são estimativas para orçamento.
  // Só contam portas que cobrem uma calha. As portas de outro bloco não consomem sensores.
  function gruposLed(partes) {
    const barras=partes.filter(p=>p.tipo==="led" && p.kind!=="none" && p.w>0 && p.h>0);
    const conjuntos=new Map();
    for (const p of partes) if (p.role==="door" && !p.door?.sliding) {
      const k=p.mod+"|"+p.inst;
      if (!conjuntos.has(k)) conjuntos.set(k,[]);
      conjuntos.get(k).push(p);
    }
    const grupos=[];
    for (const portas of conjuntos.values()) {
      portas.sort((a,b)=>a.x-b.x);
      for (let i=0;i<portas.length;i++) {
        const a=portas[i], prox=portas[i+1];
        const b=prox && a.door?.hinge==="L" && prox.door?.hinge==="R" ? portas[++i] : null;
        const fim=(b||a).x+(b||a).w;
        const leds=barras.filter(p=>p.x<fim && p.x+p.w>a.x && p.y<a.y+a.h && p.y+p.h>a.y);
        if (!leds.length) continue;
        const x=b ? (a.x+a.w+b.x)/2 : a.door?.hinge==="R" ? a.x+50 : fim-50;
        // O remate pode coincidir com a aresta da porta. Só um teto suporta o S41.
        const topo=a.y+a.h;
        const remate=partes.filter(p=>p.tipo==="rodateto" && p.x<=x && p.x+p.w>=x &&
          p.y<=topo && p.y+p.h>=topo-40);
        const distancia=p=>Math.max(0,p.y-topo,topo-p.y-p.h);
        const apoio=partes.filter(p=>p.tipo==="teto" && p.cut && p.h>0 && p.d>0 &&
          p.x<=x && p.x+p.w>=x && (p.y+p.h>=topo-40 || remate.some(r=>Math.abs(p.y+p.h-r.y)<=1)) && p.y<=topo+60)
          .sort((p,q)=>distancia(p)-distancia(q) || Math.abs(p.y+p.h-topo)-Math.abs(q.y+q.h-topo))[0];
        grupos.push({x,apoio,porta:a});
      }
    }
    return grupos;
  }
  function medirLed(m, partes, op) {
    const barras = partes.filter(p => p.tipo === "led" && p.kind !== "none" && p.w > 0 && p.h > 0);
    const grupos = gruposLed(partes);
    const comprimentos = barras.map(p => Math.round(Math.max(p.w,p.h)));
    const sob = barras.map(p => !!p.ledSob); // calhas por baixo de prateleiras («LED por baixo»)
    const metros = comprimentos.reduce((a,b)=>a+b,0)/1000;
    const fios = barras.reduce((s,p)=>s+Math.max(0,m.h+(m.elev||0)-p.y-(p.h>p.w?p.h:0)),0)*1.2/1000;
    const sensores = op.tipo==="sem" ? 0 : +op.quantidade || (FICHAS_LED[op.tipo]?.ref && !FICHAS_LED[op.tipo].porPorta ? 1 : Math.max(1,grupos.length));
    const watts = metros * (+op.wm || 12) + sensores*(+op.ws||0);
    // calhas verticais aos pares na mesma zona (lateral esquerda e direita): cada par leva um cabo distribuidor Y
    const verticais = {};
    for (const p of barras) if (p.h > p.w) { const k = p.sel?.leaf ?? ""; verticais[k] = (verticais[k] || 0) + 1; }
    const pares = Object.values(verticais).reduce((n, q) => n + Math.floor(q / 2), 0);
    return {comprimentos,sob,metros,fios,sensores,watts,necessario:watts*1.2,grupos,pares};
  }
  const potenciaLed = d => Number((d||"").match(/(\d+(?:[.,]\d+)?)\s*W\b/i)?.[1]?.replace(",",".") || 0);
  function sugestaoLed(refs, necessario) {
    return refs.map(([ref,x])=>{
      const w=potenciaLed(x.d), n=Math.max(1,Math.ceil(necessario/w));
      return {ref,n,w,total:n*w};
    }).filter(x=>x.w>0).sort((a,b)=>a.n-b.n || a.total-b.total)[0];
  }
  const FICHAS_LED={
    S41:{nome:"S41 · movimento PIR",ref:"FER0038",porPorta:true,limite:60},
    S15:{nome:"S15 · toque",ref:"FER0122"},
    S3:{nome:"S3 · toque",ref:"FER0121"},
    sem:{nome:"Sem sensor"}
  };
  const SENSORES_LED=Object.fromEntries(Object.entries(FICHAS_LED).filter(([,f])=>f.ref).map(([k,f])=>[k,f.ref]));
  // cabo distribuidor Y: por defeito o FER0031, se existir nas matérias-primas e for à unidade
  const caboYPadrao = () => /^(UN|PC|PÇ|UD)/i.test(M.MP.FER0031?.un || "") ? "FER0031" : "";
  // o sistema LED de um artigo: o que está gravado (m.luz) por cima dos valores por defeito
  function ledPadrao(m, partes) {
    const op = {separado:true,tipo:gruposLed(partes).length?"S41":"S15",wm:12,ws:3,cavidade:3,
      maq:"CNC_5_EIXOS",minCalha:2,minFio:2,calha:"FER0144",rede:"FER0033",cabo:"FER0142",...m.luz};
    op.sensor ||= SENSORES_LED[op.tipo];
    if (!m.luz) {
      const ref=M.vsGet(S.P,m,"@ILUMINACAO_CALHA_LED");
      if (M.MP[ref]) op.calha=ref;
      else if (!M.MP[op.calha]) op.calha=M.vsGet(S.P,m,"led");
    }
    if (op.caboY === undefined) op.caboY = caboYPadrao();
    return op;
  }
  // O LED de um artigo fica num só sítio. Com «Configurar sistema LED» gravado vale o que lá está. Sem isso, e havendo
  // calha desenhada, vale o sistema por defeito em ITEM LED SEPARADO: a calha não entra também no custeio do móvel.
  // Se o sistema por defeito não se conseguir montar (falta uma referência ou a máquina), devolve null e a calha
  // fica no móvel como antes, com aviso.
  function sistemaLed(m, partes, componentes) {
    const temLed = partes.some(p => p.tipo === "led" && p.kind !== "none" && p.w > 0 && p.h > 0);
    if (!m.luz && !temLed) return null;
    const op = m.luz ? {...m.luz} : {...ledPadrao(m, partes), autoTrafo: true};
    if (op.autoTrafo) {
      const oferta=Object.entries(M.MP).filter(([,x])=>/TRANSFORMADOR|PROLINE|DRIVER/i.test(x.d) &&
        /24\s*V/i.test(x.d) && potenciaLed(x.d) && /^(UN|PC|PÇ|UD)/i.test(x.un));
      const candidato=sugestaoLed(oferta,medirLed(m,partes,op).necessario);
      if (candidato) { op.trafo=candidato.ref; op.nTrafo=candidato.n; }
    }
    if (m.luz) return {op, plano: planoLed(m, partes, op, componentes)};
    try { const plano = planoLed(m, partes, op, componentes); return plano ? {op, plano, padrao: true} : null; }
    catch (e) { if(componentes) return {op,erro:e.message}; return null; }
  }
  function opcoesLed(m) {
    if (!m) return diz("Selecione primeiro o artigo.");
    const partes = S.layouts.filter(l=>l.top===m).flatMap(l=>l.L.parts);
    const sensoresRef=SENSORES_LED;
    const op = ledPadrao(m, partes);
    const automatico = !m.luz?.trafo || m.luz?.autoTrafo === true;
    const dlg=h("dialog",{style:"width:min(720px,94vw);max-height:88vh;overflow:auto;border:0;border-radius:12px;padding:22px"});
    const resumo=h("p",{style:"padding:12px;background:#f6eee5;line-height:1.6"});
    const form=h("div",{style:"display:grid;grid-template-columns:1fr 1.6fr;gap:8px;align-items:center"});
    const refs=Object.entries(M.MP).filter(([r,x])=>!M.isBoard(r) && /LED|PIR|SENSOR|TOUCH|TOQUE|TRANSFORMADOR|DRIVER|VERSALINE|PROLINE|CABO|ESSANI/i.test(x.d));
    const transf=refs.filter(([,x])=>/TRANSFORMADOR|PROLINE|DRIVER/i.test(x.d) && /24\s*V/i.test(x.d) && potenciaLed(x.d) && /^(UN|PC|PÇ|UD)/i.test(x.un));
    const dica=h("button",{class:"btn small",type:"button"});
    let autoTrafo=automatico;
    const atualizar=()=>{
      const v=medirLed(m,partes,op);
      const sugestao=sugestaoLed(transf,v.necessario);
      const falta=v.sensores && (op.ws==null || op.ws==="");
      resumo.textContent=v.comprimentos.length+" calha(s) · "+v.metros.toFixed(2)+" m · "+v.sensores+" sensor(es) · "+v.watts.toFixed(1)+" W · com reserva de 20%: "+v.necessario.toFixed(1)+" W · fio até ao topo (+20%): "+v.fios.toFixed(2)+" m.";
      if (v.sensores && +op.ws===3) resumo.textContent+=" Consumo estimado de 3 W por sensor.";
      if (v.watts>FICHAS_LED[op.tipo]?.limite) resumo.textContent+=" S41 · confirme a distribuição por circuito.";
      if (op.tipo==="S41" && (v.grupos.length!==v.sensores || v.grupos.some(g=>!g.apoio)))
        resumo.textContent+=" Confirme a posição dos sensores sem porta ou teto correspondente.";
      if (falta) resumo.textContent+=" Potência parcial. Introduza o consumo próprio por sensor.";
      if (v.pares) resumo.textContent+=" "+v.pares+" par(es) de calhas verticais (laterais esq. e dir.): "+(op.caboY ? v.pares+" cabo(s) distribuidor Y." : "sem cabo distribuidor Y.");
      dica.disabled=!sugestao || !v.metros || !!falta;
      dica.textContent=sugestao ? "Usar "+sugestao.n+" × "+sugestao.w+" W · "+sugestao.ref : "Sem candidato 24 V";
      const usar=()=>{op.trafo=trafo.value=sugestao.ref;op.nTrafo=numero.value=sugestao.n;};
      if (!dica.disabled && autoTrafo) usar();
      dica.onclick=()=>{autoTrafo=true;usar();};
    };
    function campo(nome,k,opts,placeholder="") {
      const el=opts ? h("select",{},...opts.map(([v,n])=>h("option",{value:v},n))) : h("input",{type:"number",min:"0",step:"any",placeholder});
      el.style.cssText="min-width:0;width:100%;padding:6px";
      el.setAttribute("aria-label",nome); el.value=op[k]??"";
      el.oninput=()=>{
        op[k]=el.value;
        if (k==="tipo") {
          op.sensor=sensor.value=sensoresRef[op.tipo] || "";
          op.ws=consumo.value="3"; op.quantidade=quantidade.value="";
        }
        if (k==="sensor") {
          const tipo=Object.keys(sensoresRef).find(t=>sensoresRef[t]===op.sensor);
          if (tipo && tipo!==op.tipo) {
            op.tipo=comando.value=tipo; op.ws=consumo.value="3"; op.quantidade=quantidade.value="";
          }
        }
        if (k==="trafo" || k==="nTrafo") autoTrafo=false;
        atualizar();
      };
      form.append(h("label",{},nome),el); return el;
    }
    const lista=(padrao,k)=>[["","Escolher referência…"],...refs.filter(([r,x])=>r===op[k]||padrao.test(x.d)).map(([r,x])=>[r,r+" · "+x.d+" ("+x.un+")"])];
    op.modo=op.separado?"sim":"nao";
    campo("Preço","modo",[["sim","Item LED separado"],["nao","Incluído no móvel"]]);
    campo("Calha integrada · 24 V / 3000 K","calha",lista(/VERSALINE|CALHA|FITA/i,"calha"));
    campo("Potência da calha (W/m)","wm");
    const comando=campo("Comando","tipo",[...Object.keys(SENSORES_LED).map(k=>[k,FICHAS_LED[k].nome]),...(op.tipo==="S40"?[["S40","S40 · anterior"]]:[]),["sem","Sem sensor"]]);
    const quantidade=campo("Grupos de portas / sensores","quantidade",null,"Auto · pares ou 1 toque");
    const sensor=campo("Referência sensor","sensor",lista(/PIR|SENSOR|TOUCH|TOQUE/i,"sensor"));
    const consumo=campo("Consumo estimado por sensor (W)","ws",null,"Confirmar na ficha");
    const trafo=campo("Transformador","trafo",lista(/TRANSFORMADOR|PROLINE|DRIVER/i,"trafo"));
    op.nTrafo ||= 1;
    const numero=campo("N.º de transformadores","nTrafo");
    form.append(h("span",{},"Sugestão com reserva"),dica);
    campo("Cabo (1 por transformador)","rede",lista(/CABO|LIGAÇÃO/i,"rede"));
    campo("Cabo de ligação (1 por calha)","cabo",lista(/CABO|LIGAÇÃO/i,"cabo"));
    campo("Cabo distribuidor Y (1 por par de calhas verticais, laterais esq. e dir.)","caboY",[["","Sem cabo distribuidor Y"],...lista(/DISTRIBUIDOR/i,"caboY").slice(1)]);
    campo("Máquina para os rasgos","maq",[["","Escolher máquina…"],...MAQ.filter(x=>x.custo_hora>0).map(x=>[x.codigo,x.codigo+" · "+x.nome])]);
    campo("Rasgo de calha (min/m)","minCalha");
    campo("Rasgo de fio (min/m)","minFio");
    { const cav=campo("Cavidade por sensor (€ de custo)","cavidade"); cav.classList.add("so-interno"); cav.previousSibling.classList.add("so-interno"); }
    const erro=h("p",{style:"color:#962a1a"});
    const aplicar=()=>{
      op.separado=op.modo==="sim"; op.autoTrafo=autoTrafo;
      try {
        const plano=planoLed(m,partes,op);
        if (!plano) throw Error("Falta inserir a calha no desenho.");
        S.change(()=>{m.luz=op;}); dlg.close(); precoAtivo();
      } catch(e) {erro.textContent=e.message;}
    };
    dlg.append(h("b",{},"Iluminação · "+m.name),resumo,form,erro,h("div",{class:"row"},
      h("button",{class:"btn primary",onclick:aplicar},"Aplicar e simular"),
      h("button",{class:"btn",onclick:()=>dlg.close()},"Cancelar")));
    atualizar(); dlg.onclose=()=>dlg.remove(); document.body.append(dlg); dlg.showModal();
  }
  function planoLed(m,partes,op,componentes) {
    const v=medirLed(m,partes,op);
    if (!v.comprimentos.length) return null;
    const estrutura=[], operacoes=[];
    function adiciona(k,n,qt,comp,ref=op[k]) {
      if (!qt) return;
      const mp=M.MP[ref];
      if (!mp) throw Error("LED · escolha "+n);
      if (comp ? !/^ML/i.test(mp.un) : !/^(UN|PC|PÇ|UD)/i.test(mp.un)) throw Error(n+" · confirme a unidade "+(comp?"ML":"UN"));
      componentes?.push({nome:n,ref,qt,comp});
      estrutura.push({u:"led"+estrutura.length,ref,qt,comp});
    }
    if (!(+op.wm>0) || (v.sensores && (!Number.isInteger(v.sensores) || v.sensores<1 || op.ws==null || op.ws==="" || !(+op.ws>=0)))) throw Error("Confirme o consumo da calha e dos sensores e a quantidade inteira.");
    v.comprimentos.forEach((mm,i) => adiciona("calha",v.sob?.[i]?"calha por baixo de prateleira":"calha",1,mm));
    adiciona("sensor","sensor",v.sensores);
    const nTrafo=Number(op.nTrafo ?? 1);
    if (!Number.isInteger(nTrafo) || nTrafo<1) throw Error("Confirme a quantidade de transformadores.");
    adiciona("trafo","transformador",nTrafo);
    adiciona("rede","cabo do transformador",nTrafo);
    adiciona("cabo","cabo da calha",v.comprimentos.length);
    // LED vertical nas duas laterais: um cabo distribuidor Y por par (desenhos antigos sem o campo usam o de defeito)
    const caboY = op.caboY === undefined ? caboYPadrao() : op.caboY;
    if (v.pares && caboY) adiciona("caboY","cabo distribuidor Y",v.pares,undefined,caboY);
    const hora=MAQ.find(x=>x.codigo===op.maq)?.custo_hora;
    if (!(hora>0)) throw Error("Escolha uma máquina com custo/hora.");
    function cnc(descricao,minutos,qt) {
      if (!(minutos>0)) throw Error("Falta indicar o custo ou tempo de "+descricao);
      operacoes.push({u:"cnc"+operacoes.length,descricao,maquina:op.maq,minutos,qt});
    }
    cnc("Rasgo LED · "+v.metros.toFixed(2)+" m",op.minCalha*v.metros,1);
    if (v.fios>0) cnc("Passagem de fio · "+v.fios.toFixed(2)+" m",op.minFio*v.fios,1);
    if (v.sensores) cnc("Cavidade sensor "+op.tipo,60*op.cavidade/hora,v.sensores);
    return {nome:"LED "+m.name,codigo:("LED-"+m.name).slice(0,20),qt:m.qty||1,H:m.h,L:m.w,P:m.d,estrutura,operacoes,
      descricao:"Iluminação "+m.name+" · "+v.metros.toFixed(2)+" m · "+v.sensores+" sensor(es) · "+v.watts.toFixed(1)+" W estimados"};
  }

  function candidatosIA(a) {
    const d = a.proposta3d, divs = d.divisoes || [];
    const soma = k => divs.reduce((n,x)=>n+(Number(x[k]) || 0),0);
    return S.lib.filter(l=>!l.oculto && l.m?.root && /roupeir/i.test(l.cat || "") && !l.m.mmod).map(l=>{
      const m = l.m;
      let portas=0, gavetas=0, prateleiras=0, varoes=0, led=false, correr=false;
      function contar(b) {
        for (const o of b.estrutura || []) {
          if (o.tipo==="portas" || o.tipo==="portas_correr") portas+=+o.p.n||1;
          if (o.tipo==="portas_correr") correr=true;
          if (o.tipo==="gavetas_ext") gavetas+=+o.p.n||1;
        }
        M.walk(b.root,n=>{
          if (n.sub) contar(n.sub);
          for (const o of n.items || []) {
            if (o.tipo==="gaveta_int") gavetas++;
            if (o.tipo==="prateleira") prateleiras++;
            if (o.tipo==="varao") varoes++;
            if (o.tipo==="led" || o.p?.led==="S") led=true;
          }
        });
      }
      contar(m);
      const dimensoes = Math.abs(m.w-a.L)/a.L+Math.abs(m.h-a.H)/a.H+Math.abs(m.d-a.P)/a.P;
      const distancia = dimensoes*5 + (led!==d.led ? 2 : 0) + (divs.length ?
        Math.abs(portas-soma("portas"))*20 + Math.abs(gavetas-soma("gavetas"))*3 +
        Math.abs(prateleiras-soma("prateleiras")) + Math.abs(varoes-soma("varoes")-soma("varoes_extraiveis"))*2 : 0);
      return {l,distancia,correr, resumo:[portas+" portas",gavetas+" gavetas",prateleiras+" prateleiras",varoes+" varões",led?"LED":"sem LED"].join(" · ")};
    }).filter(x=>x.correr===!!d.correr).sort((a,b)=>a.distancia-b.distancia).slice(0,3);
  }
  async function modelosIA(a) {
    const propostas=candidatosIA(a);
    if (!propostas.length) return null;
    return new Promise(ok=>{
      const dlg=h("dialog",{style:"padding:22px;border:0;border-radius:12px;max-width:680px"});
      function fim(l) { dlg.close(); dlg.remove(); ok(l); }
      dlg.append(h("b",{},a.n+" · "+a.H+" × "+a.L+" × "+a.P+" mm"),
        h("p",{},"Modelos de roupeiro por semelhança. Confirme a disposição, os materiais e as ferragens após adaptar."),
        h("p",{},(a.duvidas || []).join(" · ")));
      for (const x of propostas) dlg.append(h("p",{},h("button",{class:"btn",onclick:()=>fim(x.l)},x.l.n+" · "+x.resumo)));
      dlg.append(h("button",{class:"btn ghost",onclick:()=>fim(null)},"Começar com volume vazio"));
      dlg.oncancel=e=>{e.preventDefault();fim(null);};
      document.body.append(dlg); dlg.showModal();
    });
  }
  // Guardar só nomes da representação, sem os transformar em escolhas de custeio.
  function comTexturas(m) {
    const texturas3d={};
    for(const l of S.layouts) if(l.top===m || l.m===m) {
      for(const p of l.L.parts) if(p.chaveTextura && p.nomeLocal)
        texturas3d[p.chaveTextura]=p.nomeLocal;
    }
    return {...m,texturas3d:Object.keys(texturas3d).length?texturas3d:m.texturas3d};
  }
  function configDe(m) {
    const fl = S.layouts.find(l => l.m === m); if (!fl) throw new Error("artigo sem desenho");
    for(const l of S.layouts.filter(l=>l.top===m || l.m===m)) {
      const erro=l.L.problemasGavetas?.find(x=>/^(Caixa em colisão|Caixa fora do vão|Sem espaço.*caixa)/.test(x));
      if(erro) throw Error(l.m.name+" · "+erro);
    }
    TOPO = m;
    if(soDesenho(m)) throw Error(m.name+" é só desenho: não vai para o custeio.");
    const item_base=m.martelo?.item_id;
    const L = fl.L, avisos = [], estrutura = [], pecas = [], divisores = {}, extras = [], modulos = [];
    if(m.tampoJF==="duplo"){
      if(!(m.w>400 && m.d>200)) throw Error("Sem espaço para a travessa central e os dois vidros.");
      const vidros=m.avulsas.filter(a=>a.vidroJF);
      if(vidros.length!==2 || !["E","D"].every(k=>vidros.some(a=>a.vidroJF===k && a.q>0 &&
          M.MP[a.ref]?.tipo==="VIDRO" && /^M[2²]$/i.test(M.MP[a.ref].un))))
        throw Error("O tampo requer dois vidros em m². Verifique as referências e a área.");
      if(!["esq","dir","frente","tras","centro"].every(k=>m.estrutura.filter(o=>o.faixaJF===k && o.vm==="TRAVESSA_2222").length===1))
        avisos.push("Rever as cinco travessas [2222], incluindo a central de 200 mm.");
      avisos.push("Dois vidros pela abertura livre. Confirmar encaixes, maquinação e grelhas. FER0096 cobre apenas o fundo de veludo.");
    }
    if(m.tampoJF==="vidro"){
      if(m.w<=200 || m.d<=200) throw Error("Sem abertura para o vidro entre travessas de 100 mm.");
      if(m.estrutura.filter(o=>o.faixaJF).length!==4 || !m.avulsas?.some(a=>a.vidroJF))
        avisos.push("Ilha incompleta. Confirme as quatro travessas e a linha de vidro.");
      avisos.push("Vidro estimado pela abertura livre. Confirmar encaixe, maquinação e custo das grelhas. FER0096 é apenas o fundo de veludo.");
    }
    if(!Object.keys(ORC_VS).length) avisos.push("ValueSet do orçamento vazio. Confirme os preços e referências antes de atualizar.");
    const faltas=L.errs.filter(e=>e.includes("Prioridade em falta"));
    if(faltas.length) throw Error([...new Set(faltas)].join(" · ")+" · reveja o ValueSet ou escolha outra referência.");
    if(m.medidasPorConfirmar) avisos.push("Medidas incompletas no pedido. Confirme as dimensões propostas.");
    if (m.proposta3d && !m.iaRevista) avisos.push("Proposta IA por rever: " +
      (m.duvidas3d?.join(" · ") || "confirme interior, medidas e ferragens"));
    for (const w of S.warns || []) {
      if (w.level !== "info" && w.sel?.mod && M.findMod(S.P,w.sel.mod)?.top===m) avisos.push(w.text);
    }
    const moduloDe = (b, medidas) => modulos.push({u: String(modulos.length + 1), modulo_id: b.mmod.id, nome: b.mmod.nome, ...medidas});
    if (m.mmod) { // o artigo inteiro é um módulo do Martelo
      moduloDe(m, {comp: "H", larg: "L", esp: "P"});
      return {config: {item_base, codigo: String(m.name).slice(0, 20), nome: m.name, qt: m.qty || 1, H: Math.round(m.h), L: Math.round(m.w), P: Math.round(m.d),
        ...materiaisDe(m), descricao: descricaoDe(m), modulos, operacoes: (m.ops || []).map((o, i) => ({u: "o" + (i + 1), descricao: o.d, maquina: o.maq, minutos: +o.min, qt: +o.q || 1})),
        desenho: JSON.parse(JSON.stringify({...comTexturas(m),pendente3d:undefined,vsChaves:m.vsChaves || {}}))}, avisos, resumo: m.name};
    }
    let n = 0;
    const id = cod => { if (IDS[cod] == null) { avisos.push(`«${cod}» não existe na Biblioteca de peças do Martelo`); return null; } return IDS[cod]; };
    const fora = txt => avisos.push(txt + ": fora da biblioteca, falta orçamentar à mão");
    // matéria-prima solta (sem peça da biblioteca): acessórios de gaveta, uniões de referência livre, ferragens soltas
    const solta = (lista, ref, extra = {}) => { if (ref && extra.qt > 0) lista.push({u: "c" + (++n), ref, ...extra, qt: Math.round(extra.qt * 1000) / 1000}); };
    const soltasDe = (o, lista, extra, vezes, v) => {
      for (const a of o.acess || []) if (a.ref) solta(lista, a.ref, {...extra, qt: (+a.q > 0 ? +a.q : 1) * (+a.gav > 0 ? 1 : vezes)});
      for (const u of o.un || []) if (u.ref && !u.k) solta(lista, u.ref, {...extra, qt: (+u.q > 0 ? +u.q : 1) * vezes});
      // unioes do catalogo (pes, fechadura, avento, pendurais, ligadores…) juntas a mao numa peca cuja variante nao as traz
      // (ex.: fundo «…ACABAMENTO» com pe nivelador): vao como ferragem solta, com a referencia e a quantidade do desenho.
      // O sensor S41 fica de fora: quem o conta e o sistema LED.
      if (v !== undefined) for (const u of o.un || []) if (u.k && u.k !== "sensor_s41" && ![...(v?.un || []), ...(v?.on || [])].includes(u.k)) {
        const hs = [L, ...((L.subs || []).map(x => x.L))].flatMap(l => l.parts).filter(p => p.inst === o.id).flatMap(p => p.hw || []).filter(x => x.un === u.id && x.q > 0);
        if (hs.length && hs[0].ref) solta(lista, hs[0].ref, {...extra, qt: hs.reduce((s, x) => s + x.q, 0)});
      }
    };
    const gavetas=[],orlasPrevistas=[],perfisPrevistos=[];
    const junta = (lista, cod, extra = {}) => {
      const pid=cod && id(cod);
      if(!pid) return;
      const u="c"+(++n);
      const {orlaPrevista,...campos}=extra;
      if(orlaPrevista && /^[012]{4}$/.test(orlaPrevista))
        orlasPrevistas.push({u,cod,orla:orlaPrevista});
      lista.push({u, peca_id:pid, ...campos});
      return u;
    };
    function registaGavetas(u,frentes,modulo) {
      const slides=new Set(frentes.map(f=>f.slide));
      const caixas=partes.filter(p=>p.mod===modulo && p.role==="drawerbox" && p.cut && slides.has(p.slide));
      const nome="Grupo "+(gavetas.length+1)+" · "+frentes.map(f=>f.name).join(", ");
      gavetas.push({u,frentes,caixas,nome});
    }
    // Corrediça trocada pela regra da profundidade (a de 500 mm não cabia): segue para o custeio a referência aplicada.
    function comCorredica(trocas, frente) {
      const c = frente && (frente.hw || []).find(x => x.grupo === "corredica" && x.ajustada && x.ref);
      return c ? {...(trocas || {}), FERRAGEM_CORREDICA: c.ref} : trocas;
    }
    // Gaveta de correr: a mesma gaveta (frente, corrediça e puxador pelas mesmas regras), mas a caixa é só um fundo [2222].
    // Vai peça a peça: FRENTE_GAVETA + FUNDO_GAVETA_2222 + CORREDICA (+ PUXADOR quando a frente o tem).
    function gavetaCorrer(lista, extra0, o, art, todas, frentes, trocas) {
      const falta = ["FRENTE_GAVETA", "FUNDO_GAVETA_2222", "CORREDICA"].filter(c => !id(c));
      if (falta.length) avisos.push("Gaveta de correr: falta na Biblioteca de peças " + falta.join(", ") + ".");
      const tr = trocas || {}, so = ch => tr[ch] ? {[ch]: tr[ch]} : undefined;
      for (const f of frentes) {
        const fd = todas.find(p => p.inst === o.id && p.slide === f.slide && p.role === "drawerbox" && p.cut && /de correr/.test(p.name));
        junta(lista, "FRENTE_GAVETA", {...extra0, qt: 1, comp: Math.round(f.h), larg: Math.round(f.w), trocas: tr["*MATERIAL"] ? {"*MATERIAL": tr["*MATERIAL"]} : undefined});
        if (fd) junta(lista, "FUNDO_GAVETA_2222", {...extra0, qt: 1, comp: Math.round(fd.cut.L), larg: Math.round(fd.cut.W)});
        else avisos.push("Gaveta de correr sem fundo desenhado: reveja as medidas.");
        const corr = (f.hw || []).find(x => x.grupo === "corredica" && x.q > 0);
        if (corr) junta(lista, "CORREDICA", {...extra0, qt: Math.round(corr.q), trocas: so("FERRAGEM_CORREDICA")}); // sem escolha à mão vale a prioridade 1 do orçamento
        const pux = (f.hw || []).find(x => x.grupo === "puxador" && x.q > 0);
        if (pux) { if (id("PUXADOR")) junta(lista, "PUXADOR", {...extra0, qt: Math.round(pux.q), trocas: so("FERRAGEM_PUXADOR")}); else if (pux.ref) solta(lista, pux.ref, {...extra0, qt: pux.q}); }
      }
    }
    // operações manuais (mão de obra, montagem, CNC): as escritas no artigo e as da regra das gavetas
    const operacoes = [], RG = M.CAT.operacoes_regra || {}, autoOps = m.ops_auto !== false;
    const opera = (zona, r, qt) => { if (r && r.d && +r.min > 0 && qt > 0) operacoes.push({u: "o" + (++n), zona, descricao: r.d, maquina: r.maq, minutos: +r.min, qt}); };
    const opsDe = (art, zona) => { for (const o of art.ops || []) opera(zona, {d: o.d, maq: o.maq, min: o.min}, +o.q || 1); };
    const partes = S.layouts.filter(l => l.top === m || l.m === m).flatMap(l => l.L.parts);
    const acab = cod => /ACABAMENTO/.test(cod || ""); // painéis de acabamento: vão sempre com a medida desenhada
    const sisLed = sistemaLed(m, partes); // o LED do artigo: gravado, por defeito (item separado) ou nenhum

    // peças de estrutura de um artigo (o próprio, ou um bloco dentro de uma zona)
    function estruturaDe(art, layout, lista, extra0) {
      if(art.lavandaria) {
        const {w,d,y,base}=layout.tanque, soPartes=art.lavandaria.partes;
        if(!soPartes && (w<=160 || d<=200 || y-base<=300)) throw Error("Sem espaço para a representação do tanque.");
        const nomes={barra:"Barra Albeam",suporte:"Suporte Albeam",tanque:"Tanque Sanidusa",resguardo:"Resguardo do fundo"};
        for(const {id,ref,opcoes} of M.opcoesLavandaria(art,m)) {
          // Tanque: é só representação no desenho (sem recorte). Só entra no custeio se tiver referência escolhida.
          if(id==="tanque" && !ref) continue;
          // Caixote da máquina: o fundo de alumínio sem referência não trava o artigo; fica o aviso.
          if(soPartes && (!ref || !M.MP[ref])) { avisos.push(art.name+" · fundo de alumínio de proteção sem referência: escolha na secção Lavandaria do caixote da máquina."); continue; }
          if(!ref || !M.MP[ref]) throw Error(art.name+" · "+nomes[id]+" sem referência. Escolha na secção Lavandaria do artigo.");
          if(id==="resguardo" && art.lavandaria.resguardo===ref) {
            // A escolha feita à mão mantém-se quando a largura muda: avisar em vez de trocar sozinho.
            const nome=String(opcoes.find(x=>x.ref===ref)?.nome||M.MP[ref].d||"");
            const medidas=(nome.match(/(?:^|[^0-9])([1-9][0-9]{2,3})(?![0-9])/g)||[]).map(t=>Number(t.replace(/[^0-9]/g,"")));
            if(medidas.length && !medidas.includes(art.w))
              avisos.push(art.name+" · resguardo escolhido à mão ("+ref+" · "+nome+") não indica a largura atual de "+art.w+" mm. Confirmar ou escolher outro na secção Lavandaria.");
          }
          const ml=/^ML/i.test(M.MP[ref].un||"");
          solta(lista,ref,{...extra0,qt:id==="suporte"?4:id==="barra"?2:1,...(id==="barra" && ml?{comp:Math.round(w)}:{})});
        }
        if(!soPartes && !M.opcoesLavandaria(art,m).find(x=>x.id==="tanque")?.ref) avisos.push("Tanque só desenhado: não entra no custeio (escolha a referência na secção Lavandaria para o incluir).");
      }
      for (const o of art.estrutura) {
        const t = T[o.tipo], v = variante(o, o.como || o.tipo), cod = v && v.cod;
        if(o.tipo==="portas" && !o.como && o.aro) {
          const ar=o.aro, folhas=layout.parts.filter(p=>p.inst===o.id && p.aro);
          if(!folhas.length || !(ar.preco>0) || !ar.nome?.trim()) throw Error(art.name+" · indique descrição e preço de compra por porta.");
          for(const p of folhas) {
            if(Math.min(p.h,p.w)<=(ar.perfil==="V07"?40:103.6)) throw Error("Porta demasiado pequena para o perfil.");
            const descricao=[ar.nome,ar.perfil,ar.cor,ar.vidro,Math.round(p.h)+" × "+Math.round(p.w)+" mm"].join(" · ");
            for(const x of p.hw||[]) {
              if(!(x.q>0)) continue;
              if(!x.ref) throw Error("Falta a referência de "+x.grupo+" da porta de aro.");
              solta(lista,x.ref,{...extra0,qt:x.q});
            }
            solta(lista,"PORTA_ARO",{...extra0,qt:1,porta_comprada:{descricao,preco:+ar.preco}});
          }
          continue;
        }
        const orlaPrevista=layout.parts.some(p=>p.inst===o.id && p.cut) && !["gavetas_ext","gaveta_int"].includes(o.tipo)
          ? String(v?.orla||o.orla||"") : "";
        const extraO = {...extra0,orlaPrevista, trocas: trocasDe(o, art, layout.parts)}, extra = extraO;
        soltasDe(o, lista, extra0, Math.max(1, layout.parts.filter(p => p.inst === o.id && p.cut && p.role !== "drawerbox" && !(p.dv && p.dv.i)).length), v || null);

        const pedacos = cod ? layout.parts.filter(p => p.inst === o.id && p.cut && p.dv) : [];
        if (pedacos.length) { // «Dividir» (o.div): uma linha por medida, com a quantidade de pedaços iguais
          const grupos = {};
          pedacos.forEach(p => { const k = Math.round(p.cut.L) + "x" + Math.round(p.cut.W); (grupos[k] = grupos[k] || {c: Math.round(p.cut.L), l: Math.round(p.cut.W), q: 0}).q++; });
          Object.values(grupos).forEach(g => junta(lista, cod, {...extra, qt: g.q, comp: g.c, larg: g.l}));
        } else if (o.como || o.cego || (o.tipo==="teto" && o.recuoTampo!=null)) { // «tipo de peça» trocado: vai a peça desse tipo, com as medidas do sítio onde está
          const grupos = {};
          layout.parts.filter(p => p.inst === o.id && p.cut).forEach(p => { const k = Math.round(p.cut.L) + "x" + Math.round(p.cut.W); (grupos[k] = grupos[k] || {c: Math.round(p.cut.L), l: Math.round(p.cut.W), q: 0}).q++; });
          Object.values(grupos).forEach(g => junta(lista, cod, {...extra, qt: g.q, comp: g.c, larg: g.l}));
        } else if (o.tipo === "portas") {
          const portas = layout.parts.filter(p => p.role === "door" && p.inst === o.id && p.cut), grupos = {};
          portas.forEach(p => { const k = Math.round(p.cut.L) + "x" + Math.round(p.cut.W) + (p.poly ? "s" : ""); (grupos[k] = grupos[k] || {c: Math.round(p.cut.L), l: Math.round(p.cut.W), q: 0}).q++; });
          Object.values(grupos).forEach(g => junta(lista, cod || "PORTA_SIMPLES+DOBRADICA+PUXADOR", {...extra, qt: g.q, comp: g.c, larg: g.l}));
        } else if (o.tipo === "gavetas_ext") {
          const fr = layout.parts.filter(p => p.role === "front" && p.inst === o.id && p.cut);
          // frentes com folgas diferentes (por gaveta): uma linha por cada medida
          const gr = {};
          for (const p of fr) {
            const k = Math.round(p.h)+"x"+Math.round(p.w)+"-"+p.caixa+"-"+(p.profCorr||"")+JSON.stringify(p.hw.map(x=>[x.grupo,x.ref,x.q]));
            (gr[k] ||= []).push(p);
          }
          for(const grupo of Object.values(gr)) {
            const f=grupo[0], local=M.gavetaLocal(o,f.gav);
            const codLocal=variante(local,"gavetas_ext")?.cod;
            let trocas=trocasDe(local,art,grupo);
            trocas=comCorredica(trocas,f);
            if(f.caixa==="C") { gavetaCorrer(lista,extra0,o,art,layout.parts,grupo,trocas); continue; }
            const u=junta(lista,codLocal || cod || "GAVETA_CAIXA_MADEIRA+PUXADOR",
              // a profundidade da caixa (lados e fundo, pelas fórmulas da Biblioteca) é a da corrediça aplicada
              {...extra,trocas,qt:grupo.length,comp:Math.round(f.h),larg:Math.round(f.w),...(f.profCorr?{esp:f.profCorr}:{})});
            registaGavetas(u,grupo,art.id);
          }
          if (fr.length && autoOps) { opera(extra0.zona, RG.gaveteiro, 1); opera(extra0.zona, RG.gaveta, fr.length); }
        } else if (o.tipo === "painel" && o.pratCorrer) {
          // Gaveta de correr: frente de gaveta + fundo de gaveta [2222] + corrediça (prioridade 1) + montagem de uma gaveta.
          const fr = layout.parts.find(x => x.key === o.id && x.cut), fd = layout.parts.find(x => x.key === o.id + ":fd" && x.cut);
          const falta = ["FRENTE_GAVETA", "FUNDO_GAVETA_2222", "CORREDICA"].filter(c => !id(c));
          if (falta.length) avisos.push("Gaveta de correr: falta na Biblioteca de peças " + falta.join(", ") + ".");
          if (fr) junta(lista, "FRENTE_GAVETA", {...extra0, qt: 1, comp: Math.round(fr.cut.L), larg: Math.round(fr.cut.W)});
          if (fd) junta(lista, "FUNDO_GAVETA_2222", {...extra0, qt: 1, comp: Math.round(fd.cut.L), larg: Math.round(fd.cut.W)});
          junta(lista, "CORREDICA", {...extra0, qt: 1});
          if (autoOps) opera(extra0.zona, RG.gaveta, 1);
        } else if (o.tipo === "painel") {
          const p = layout.parts.find(x => x.inst === o.id && x.cut);
          if (p) junta(lista, cod, {...extra, qt: 1, comp: Math.round(p.cut.L), larg: Math.round(p.cut.W)});
        } else if (o.tipo === "pes") {
          const fundo = art.estrutura.find(x => x.tipo === "fundo"), vf = fundo && variante(fundo, "fundo");
          if (!(vf && /\+PES/.test(vf.cod))) { const q = layout.parts.filter(p=>p.inst===o.id).flatMap(p=>p.hw||[]).find(x=>x.grupo==="pe"); if(q) junta(lista,"PES",{...extra,qt:Math.round(q.q)}); }
        } else if (o.tipo === "rodape_pvc") {
          const p = layout.parts.find(x => x.inst === o.id && x.w);
          const tr = {...(extra.trocas || {})}; if (!tr.FERRAGEM_RODAPE_PVC_ALUM && art.vs && art.vs.rodape_pvc) tr.FERRAGEM_RODAPE_PVC_ALUM = art.vs.rodape_pvc;
          if(p) {
            const codPerfil=IDS["RODAPE_PVC/ALUM+GRAMPAS"]!=null?"RODAPE_PVC/ALUM+GRAMPAS":"RODAPE_PVC/ALUM";
            const comp=Math.round(p.comprimento??p.w);
            const ref=p.hw?.find(x=>x.grupo==="rodape_pvc")?.ref;
            if(ref && o.ferr?.rodape_pvc?.ref) tr.FERRAGEM_RODAPE_PVC_ALUM=ref;
            const u=junta(lista,codPerfil,{...extra,qt:1,comp,trocas:Object.keys(tr).length?tr:undefined});
            if(u) perfisPrevistos.push({u,comp,nome:p.name});
          }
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
        } else if (o.tipo === "portas_correr" && M.REGRAS.correrNoCusteio === false) fora(t.n); // ensaio desligado no instalador
        else if (o.tipo === "portas_correr") {
          // Sistema de correr: portas + 2 calhas em cima e 2 em baixo (a barra que serve o comprimento) + um jogo de
          // carros por porta + amortecedores (FLOW 2: 1 conjunto por calha de cima). As referências são as linhas SISTEMA_CORRER_* do
          // ValueSet. Puxador, esticadores e calha U são «ferragens pela regra» da peça: vêm do desenho (hwc), já com o que se mudou no painel.
          const portasC = layout.parts.filter(p => p.inst === o.id && p.role === "door" && p.cut);
          if (!portasC.length) { avisos.push(t.n + ": sem portas desenhadas, reveja as medidas"); continue; }
          const sc = M.SISTEMAS_CORRER[o.p.sis] || M.SISTEMAS_CORRER.F2, nP = portasC.length, sob = o.p.sob != null ? +o.p.sob || 0 : 20;
          const altP = Math.round(portasC[0].cut.L), largP = Math.round(portasC[0].cut.W), vao = Math.round(nP * portasC[0].cut.W - sob * (nP - 1));
          const falta = c => { if (id(c)) return false; avisos.push(t.n + ": a peça " + c + " não existe na Biblioteca de peças, falta orçamentar à mão"); return true; };
          if (!falta(cod || "PORTA_SIMPLES")) junta(lista, cod || "PORTA_SIMPLES", {...extra, qt: nP, comp: altP, larg: largP});
          // a barra mais curta que serve o comprimento, dentro da família da prioridade 1 (ex.: FLOW 2,35 m ou 3,90 m)
          const metros = r => { const c = +((M.MP[r] || {}).comp) || 0; if (c >= 500) return Math.round(c); const x = /\((\d+(?:[.,]\d+)?)\s*m\)/i.exec((M.MP[r] || {}).d || ""); return x ? Math.round(parseFloat(x[1].replace(",", ".")) * 1000) : 0; };
          const familia = r => ((M.MP[r] || {}).d || "").replace(/\(\d+(?:[.,]\d+)?\s*m\)/i, "").replace(/\s+/g, " ").trim();
          const barra = (chave, precisa) => {
            const ops = (M.REGRAS.prioridades?.[chave] || []).map(x => x.ref).filter(r => M.MP[r]), base = ops[0] || M.REGRAS.vsm[chave];
            if (!base || !metros(base)) return {ref: base, vezes: 1};
            const iguais = ops.filter(r => familia(r) === familia(base) && metros(r)).sort((a, b) => metros(a) - metros(b));
            const nb = r => Math.ceil(precisa / metros(r));
            const serve = iguais.find(r => metros(r) >= precisa) || iguais.slice().sort((a, b) => nb(a) - nb(b) || metros(a) - metros(b))[0] || base;
            return {ref: serve, vezes: Math.max(1, Math.ceil(precisa / metros(serve))), curta: metros(serve) < precisa, m: metros(serve)};
          };
          const linha = (c, chave, qt, precisa, forcada) => { // forcada = referência escolhida à mão no painel: não se troca pela barra da regra
            if (falta(c)) return;
            const mf = forcada ? metros(forcada) : 0;
            const b = forcada ? {ref: forcada, vezes: mf && precisa ? Math.max(1, Math.ceil(precisa / mf)) : 1, curta: !!mf && !!precisa && mf < precisa, m: mf}
              : precisa ? barra(chave, precisa) : {ref: M.REGRAS.vsm[chave], vezes: 1};
            if (!b.ref) { avisos.push(t.n + ": sem linha no ValueSet para " + chave + ", falta escolher a referência"); return; }
            if (b.curta) avisos.push(t.n + ": nenhuma barra de " + chave + " chega para os " + precisa + " mm; vão " + b.vezes + " barras de " + b.m + " mm por calha, com emenda");
            const ml = /^ML/i.test((M.MP[b.ref] || {}).un || "");
            junta(lista, c, {...extra0, qt: qt * (ml ? 1 : b.vezes), ...(ml && precisa ? {comp: precisa} : {}), trocas: {[chave]: b.ref}});
          };
          linha("CALHA_SUP_SISTEMA_CORRER", "SISTEMA_CORRER_CALHA_SUP", sc.calhas, vao);
          linha("CALHA_INF_SISTEMA_CORRER", "SISTEMA_CORRER_CALHA_INF", sc.calhas, vao);
          // rodízios: um conjunto / jogo (FLOW 2 sup/inf, «CONJ ESQ/DIR») chega para a porta; o rodízio avulso vai a 2 por porta
          const dsc = r => (M.MP[r] || {}).d || "", porPorta = r => /CONJ|JOGO|KIT|SUP\s*\/\s*INF/i.test(dsc(r)) ? 1 : 2;
          const rS = M.REGRAS.vsm.SISTEMA_CORRER_RODIZIO_SUP, rI = M.REGRAS.vsm.SISTEMA_CORRER_RODIZIO_INF;
          linha("RODAS_PORTA_CORRER_SUP", "SISTEMA_CORRER_RODIZIO_SUP", nP * porPorta(rS));
          // o jogo de carros da porta já traz os de cima e os de baixo: não se conta duas vezes
          if (rI && rI !== rS) linha("RODAS_PORTA_CORRER_INF", "SISTEMA_CORRER_RODIZIO_INF", nP * porPorta(rI));
          // amortecedor: FLOW 2 = 1 conjunto por calha de cima; os outros = 1 conjunto esq/dir por porta. Se o rodízio de cima já
          // é o conjunto com amortecedor (SLOWMOVE), não se repete.
          const rA = M.REGRAS.vsm.SISTEMA_CORRER_AMORTECEDOR;
          if (rS !== rA && !/AMORTECEDOR/i.test(dsc(rS))) linha("AMORTECEDOR_PORTA_CORRER_SUP", "SISTEMA_CORRER_AMORTECEDOR", /FLOW/i.test(dsc(rA)) ? sc.calhas : nP);
          const hwc = g => layout.parts.filter(p => p.inst === o.id).flatMap(p => p.hw || []).find(x => x.grupo === g && x.q > 0), mao = g => ((o.ferr || {})[g] || {}).ref;
          const hC = hwc("calha_puxador"), hE = hwc("puxador"), hEs = hwc("esticador");
          if (hC) linha("PUXADOR_PORTA_CORRER", "SISTEMA_CORRER_PUXADOR", hC.q, altP, mao("calha_puxador"));
          if (hE && !falta("PUXADOR")) junta(lista, "PUXADOR", {...extra0, qt: hE.q, ...(hE.ref ? {trocas: {FERRAGEM_PUXADOR: hE.ref}} : {})});
          // calha U de reforço (ao metro): a largura da porta, em cima e / ou em baixo
          for (const g of ["calha_u_sup", "calha_u_inf"]) { const h = hwc(g); if (h) linha("CALHA_PORTA_CORRER_U", "SISTEMA_CORRER_CALHA_U", nP, Math.round(h.q * 1000 / nP), h.ref); }
          const peso = altP * largP * (+portasC[0].d || 19) * 7.5e-7;
          if (peso > sc.pesoMax) avisos.push(t.n + ": cada porta pesa cerca de " + Math.round(peso) + " kg, acima dos " + sc.pesoMax + " kg do sistema " + sc.n);
          if (sc.largMax && largP > sc.largMax) avisos.push(t.n + ": cada porta tem " + largP + " mm de largura, acima dos " + sc.largMax + " mm do sistema " + sc.n + "; ponha mais portas");
          if (sc.largMin && largP < sc.largMin) avisos.push(t.n + ": cada porta tem " + largP + " mm de largura, abaixo dos " + sc.largMin + " mm do sistema " + sc.n);
          if (o.p.pux === "C" && (+portasC[0].d || 19) > 17) avisos.push(t.n + ": a calha puxador Wave / Style pede portas de 16 mm; estas têm " + (+portasC[0].d || 19) + " mm");
          // aro: os remates verticais [2222] e os enchimentos das calhas [2200] são peças de corte, cada uma com a medida desenhada
          for (const [k, c] of [[":gvE", "REMATE_VERTICAL_2222"], [":gvD", "REMATE_VERTICAL_2222"], [":enB", "ENCHIMENTO_GUARNICAO_2200"], [":enC", "ENCHIMENTO_GUARNICAO_2200"]]) {
            for (const pa of layout.parts.filter(p => p.cut && (p.key === o.id + k || String(p.key).startsWith(o.id + k + ":dv")))) // enchimento partido: uma linha por pedaco
            if (!falta(c)) junta(lista, c, {...extra0, qt: 1, comp: Math.round(pa.cut.L), larg: Math.round(pa.cut.W)});
          }
          // montagem: corte dos perfis de alumínio + montagem do sistema na porta (tempo por porta, na regra do catálogo)
          if (autoOps) opera(extra0.zona, RG.porta_correr, nP);
          // esticadores: ferragem solta, com a referência e a quantidade do desenho (regra do catálogo ou escolha no painel)
          if (hEs) {
            const ce = +((M.MP[hEs.ref] || {}).comp) || 0;
            if (hEs.ref && M.MP[hEs.ref]) solta(lista, hEs.ref, {...extra0, qt: hEs.q});
            else avisos.push(t.n + ": faltam " + hEs.q + " esticadores de porta; " + (hEs.ref ? "o " + hEs.ref + " não existe nas Matérias-Primas" : "sem referência") + ", junte à mão");
            if (ce && ce + 100 > altP) avisos.push(t.n + ": o esticador tem " + ce + " mm e pede portas de " + (ce + 100) + " mm ou mais; estas têm " + altP + " mm");
          }
        }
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
            let ca = aba && aba.cut && (t.aba_cod || {})[o.p.aba];
            // base ainda sem a peça «Enchimento Guarnição[2200]» (migração 127 por aplicar): a aba vai como [2000], como até à 12.18c
            if (ca === "ENCHIMENTO_GUARNICAO_2200" && IDS[ca] == null && IDS.ENCHIMENTO_GUARNICAO_2000 != null) {
              ca = "ENCHIMENTO_GUARNICAO_2000";
              const av = "«Enchimento Guarnição[2200]» ainda não existe na Biblioteca de peças do Martelo: a aba da guarnição vai para o custeio como [2000]";
              if (!avisos.includes(av)) avisos.push(av);
            }
            if (ca) junta(lista, ca, {...extra0, trocas: trocasDe({id: o.id}, art, [aba]), qt: 1, comp: Math.round(aba.cut.L), larg: Math.round(aba.cut.W)});
          } else fora(t.n);
        }
        else if (["remate_v", "lateral_acab", "rodape", "rodateto"].includes(o.tipo) && cod) {
          // remates, laterais de acabamento, rodapé e rodateto vão com a medida desenhada (largura do remate, altura do
          // rodapé…): as fórmulas da biblioteca têm medidas fixas (remate 100, rodapé 75) ou nenhuma (painel de acabamento)
          const ps = layout.parts.filter(x => x.inst === o.id && x.cut); // sutado: um rodateto por troço da rampa
          for (const p of ps.length ? ps : [null]) junta(lista, cod, {...extra, qt: 1, comp: p ? Math.round(p.cut.L) : undefined, larg: p ? Math.round(p.cut.W) : undefined});
        }
        else if (cod && layout.parts.some(x => x.inst === o.id && x.cut && x.rc)) {
          const grupos = {};
          layout.parts.filter(p => p.inst === o.id && p.cut).forEach(p => { const k = Math.round(p.cut.L) + "x" + Math.round(p.cut.W); (grupos[k] = grupos[k] || {c: Math.round(p.cut.L), l: Math.round(p.cut.W), q: 0}).q++; });
          Object.values(grupos).forEach(g => junta(lista, cod, {...extra, qt: g.q, comp: g.c, larg: g.l}));
        }
        else if (cod) { const p = acab(cod) && layout.parts.find(x => x.inst === o.id && x.cut); junta(lista, cod, {...extra, qt: 1, ...(p ? {comp: Math.round(p.cut.L), larg: Math.round(p.cut.W)} : {})}); }
        else fora(t ? t.n : o.tipo);
      }
    }
    estruturaDe(m, L, estrutura, {});
    for (const a of m.avulsas || []) { // «Ferragens soltas do artigo»
      if (a.vidroJF && m.tampoJF) {
        // Vidro do tampo (ao m²): vai uma linha por vidro com as medidas da abertura livre, para o custeio calcular a área.
        const dois = m.tampoJF === "duplo";
        const comp = Math.round(Math.max(0, m.w - (dois ? 400 : 200)) / (dois ? 2 : 1)), larg = Math.round(Math.max(0, m.d - 200));
        if (comp > 0 && larg > 0) solta(estrutura, a.ref, {qt: 1, comp, larg});
      }
      else solta(estrutura, a.ref, {qt: +a.q || 0});
    }
    opsDe(m);
    { // ferragens diversas (colas, parafusos, cavilhas, tampas): tantos cêntimos por cada peça cortada do artigo
      const DV = M.CAT.diversas || {}, cent = m.div != null ? +m.div : +DV.cent || 0, np = S.pecasDoArtigo ? S.pecasDoArtigo(m) : 0;
      if (DV.ref && cent > 0 && np && M.MP[DV.ref]) solta(estrutura, DV.ref, {qt: Math.round(np * cent) / 100}); // uma só vez por artigo mãe (os blocos lá dentro só contam as peças)
    }

    // árvore de zonas
    // Recuos da zona (node.rec): o custeio refaz as medidas das zonas pela árvore, por isso vão como o que são —
    // divisões VIRTUAIS com a faixa vazia desse lado (em largura, altura e profundidade), à volta da zona.
    function no(node, layout) {
      let z = noSem(node, layout); const rec = node.rec; if (!rec) return z;
      // positivos (a zona cresce para fora): não há divisão que aumente, por isso vão em «crescer» e o tradutor aumenta a caixa da zona
      { const c = {}; for (const k of ["x0", "x1", "y0", "y1", "z0", "z1"]) if (+rec[k] > 0) c[k] = +rec[k]; if (Object.keys(c).length) z.crescer = c; }
      const v = k => Math.max(0, -(+rec[k] || 0));
      const faixa = (sentido, antes, depois, tag) => {
        if (!antes && !depois) return;
        z = {id: node.id + "_r" + tag, sentido, divisor: "VIRTUAL", divisao: [antes && r1(antes) + "mm", "1", depois && r1(depois) + "mm"].filter(Boolean).join(":"),
          filhos: [antes && {id: node.id + "_r" + tag + "0"}, z, depois && {id: node.id + "_r" + tag + "1"}].filter(Boolean)};
      };
      faixa("V", v("x0"), v("x1"), "x"); faixa("H", v("y0"), v("y1"), "y"); faixa("P", v("z1"), v("z0"), "z"); // em profundidade conta-se da frente
      return z;
    }
    function noSem(node, layout) {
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
        const sx = (node.sx || {})[i] || {}, tp = TIPO_DIV[divisor], v = variante({orla: sx.orla, vm: sx.vm,p:sx.p}, tp);
        const rc = layout.parts.find(p => p.rc && p.cut && p.sel && p.sel.type === "sep" && p.sel.node === node.id && p.sel.index === i);
        const pid = v && id(v.cod); if (pid) divisores[node.id + ":" + i] = {peca_id: pid, trocas: trocasDe({id: node.id + ":" + i, mat:sx.mat, ferr: sx.ferr, un: sx.un}, m, layout.parts),
          ...(rc ? {comp: Math.round(rc.cut.L), larg: Math.round(rc.cut.W)} : {})};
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
        if (v) junta(pecas, v.cod, {zona: zonaBloco, qt: 1, comp: Math.round(p.cut.L), larg: Math.round(p.cut.W), trocas: trocasDe({id: p.sel.node + ":" + p.sel.index, mat:sx.mat, ferr: sx.ferr, un: sx.un}, sub, sl.L.parts)});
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
        if (L.sutado?.fora.includes(it.id)) continue; // roupeiro sutado: peça toda fora do contorno (não se desenha; há aviso)
        soltasDe(it, pecas, {zona: z}, 1, variante(it, it.tipo) || null);
        if (it.tipo === "gaveta_int") ng++;
        if (it.tipo === "prateleira" || it.tipo === "sapateira") {
          if(it.tipo==="sapateira") {
            const frente=it.batente||{}, regua=partes.find(p=>p.batente && p.sel?.item===it.id);
            if(regua) junta(pecas,frente.vm||"FRENTE_GAVETA",{zona:z,qt:1,comp:Math.round(regua.cut.L),larg:regua.cut.W,
              trocas:trocasDe({...frente,id:regua.inst},m,partes)});
            else avisos.push("Sapateira sem régua. Confirme as medidas da zona.");
          }
          const v = variante(it, "prateleira"), tr = trocasDe(it, m, partes);
          if (it.tipo==="sapateira" || it.parcial || acab(v.cod) || partes.some(x => x.rc && x.cut && x.sel && x.sel.item === it.id)) { const p = partes.find(x => x.sel && x.sel.item === it.id && x.cut && !x.batente); junta(pecas, v.cod, {zona: z, qt: 1, orlaPrevista:p?.cut.o, comp: p ? Math.round(p.cut.L) : "LM", larg: p ? Math.round(p.cut.W) : "PM", trocas: tr}); }
          else if (tr) junta(pecas, v.cod, {zona: z, qt: 1, trocas: tr}); // ferragem escolhida (ou da regra): vai sozinha, com a troca
          else conta[v.cod] = (conta[v.cod] || 0) + 1;
        }
        else if(it.tipo==="varao_extraivel"){
          if(it.p.ref && M.MP[it.p.ref]) solta(pecas,it.p.ref,{zona:z,qt:1});
          else avisos.push("Varão extraível sem referência válida. Reveja as Matérias-Primas.");
        }
        else if (it.tipo === "varao") junta(pecas, "VARAO+SUPORTES", {zona: z, qt: 1, comp: (rc => rc ? Math.round(rc.w) : "LM")(partes.find(x => x.rc && x.kind === "varao" && x.sel && x.sel.item === it.id)), trocas: trocasDe(it, m, partes)});
        else if (it.tipo === "gaveta_int" && it.p.caixa === "C") {
          const frente = partes.find(p=>p.inst===it.id && p.tipo==="gaveta_int" && p.cut);
          if(frente) gavetaCorrer(pecas,{zona:z},it,m,partes,[frente],comCorredica(trocasDe(it, m, partes),frente));
          else avisos.push("Gaveta de correr sem frente válida.");
        }
        else if (it.tipo === "gaveta_int") { const v = variante(it, "gaveta_int"), frente = partes.find(p=>p.inst===it.id && p.tipo==="gaveta_int" && p.cut); const u=junta(pecas, (v && v.cod) || "GAVETA_CAIXA_MADEIRA", {zona: z, qt: 1, comp: Math.round(frente ? frente.h : +it.p.alt || 180), larg: frente ? Math.round(frente.w) : "LM", ...(frente && frente.profCorr ? {esp: frente.profCorr} : {}), trocas: comCorredica(trocasDe(it, m, partes),frente)});
          if(frente) registaGavetas(u,[frente],frente.mod);
          else avisos.push("Gaveta interior sem frente válida.");
        }
        else if (it.tipo === "led" && sisLed) continue; // a calha vai no sistema LED (item separado ou incluído), nunca duas vezes
        else if (it.tipo === "led") { junta(pecas, "CALHA_LED", {zona: z, qt: it.p.orient === "V" && it.p.lado === "A" ? 2 : 1, comp: it.p.orient === "V" ? "HM" : "LM"}); avisos.push("Fita LED: só entrou a calha; transformador, cabos e sensor juntam-se no custeio (módulo «SISTEMA ILUMINACAO LED»)"); }
        else if (it.tipo === "calceiro") junta(pecas, "ACESSORIOS_PORTA_CALCAS", {zona: z, qt: 1});
        else fora(t ? t.n : it.tipo);
      }
      for (const [cod, q] of Object.entries(conta)) junta(pecas, cod, {zona: z, qt: q});
      if (ng && autoOps) { opera(z, RG.gaveteiro, 1); opera(z, RG.gaveta, ng); } // gavetas interiores de uma zona = um gaveteiro
    }
    const {vs, herdar, base_vs} = materiaisDe(m);
    const r = L.rect, temInterior = r.w >= 1 && r.h >= 1 && r.d >= 1; // ex.: um gaveteiro não tem interior livre
    const arvore = temInterior ? no(m.root, L) : undefined;
    // «LED por baixo» de prateleiras sem sistema LED possível: como na fita de zona, só a calha fica no móvel, com aviso
    if (!sisLed) for (const p of partes.filter(p => p.ledSob && p.w > 0)) {
      junta(estrutura, "CALHA_LED", {qt: 1, comp: Math.round(p.w) + 20});
      avisos.push("Fita LED: só entrou a calha; transformador, cabos e sensor juntam-se no custeio (módulo «SISTEMA ILUMINACAO LED»)");
    }
    { const sut = partes.reduce((n, p) => n + (p.sut || 0), 0) / 1000;
      if (sut > 0) opera(undefined, {d: "CORTE SUTADO CNC 5 EIXOS · " + sut.toFixed(2).replace(".", ",") + " m", maq: "CNC_5_EIXOS", min: Math.round(sut * M.MIN_CORTE_SUTADO * 100) / 100}, 1); }
    const ledOp = sisLed?.op, luz = sisLed?.plano;
    if (sisLed?.padrao) avisos.push("LED · sistema por defeito em item LED separado (calha, sensor, transformador e cabos). A calha não entra no custeio do móvel. Confirme em «Configurar sistema LED»");
    if (luz && !ledOp.separado) { estrutura.push(...luz.estrutura); operacoes.push(...luz.operacoes); }
    if (luz) {
      if (medirLed(m,partes,ledOp).watts>FICHAS_LED[ledOp.tipo]?.limite)
        avisos.push("S41 · verifique a carga por circuito com a ficha de 60 W");
      const d = M.MP[ledOp.trafo].d, w = d.match(/(\d+)\s*W\b/i);
      if (!/24\s*V/i.test(d) || !w || potenciaLed(d)*(ledOp.nTrafo || 1) < medirLed(m,partes,ledOp).necessario)
        avisos.push("LED · confirme tensão e potência do transformador escolhido");
      if (ledOp.tipo !== "sem" && !M.MP[ledOp.sensor].d.toUpperCase().includes(ledOp.tipo))
        avisos.push("LED · confirme o modelo do sensor");
    }
    const linhas = [m.name.toUpperCase(), ...new Set(avisos)].join("\n- ");
    return {
      config: {
        item_base, codigo: String(m.name).slice(0, 20), nome: m.name, qt: m.qty || 1, H: Math.round(m.h), L: Math.round(m.w), P: Math.round(m.d),
        descricao: descricaoDe(m),
        interior: temInterior ? {x: r1(r.x), y: r1(r.y), z: r1(r.z), largura: r1(r.w), altura: r1(r.h), profundidade: r1(r.d)} : undefined,
        espessura_divisor: M.esp(M.vsGet(S.P, m, "corpo")),
        led_separado: luz && ledOp.separado ? luz : undefined,
        vs, herdar, base_vs, arvore, estrutura, divisores, pecas, zonas_extra: extras, modulos, operacoes,
        desenho: JSON.parse(JSON.stringify({...comTexturas(m),pendente3d:undefined,luz:ledOp,vsChaves:m.vsChaves || {}})), // o desenho completo, para o reabrir mais tarde tal como estava
      },
      ferragensPrevistas:partes.flatMap(p=>p.hw||[]).map(h=>({
        grupo:h.tipo_mp==="SUPORTE PRATELEIRA"?"suporte":h.uniao==="pes"?"pe":h.grupo,
        q:h.q
      })),
      gavetas, orlasPrevistas, perfisPrevistos, avisos: [...new Set(avisos)], resumo: linhas,
    };
  }

  // regras do ValueSet do Martelo no motor do desenho: a linha de cada peca, as prioridades e o ValueSet de cada item
  function ligaRegras(d) {
    M.REGRAS.pes=d.regras_pes||{};
    M.REGRAS.montagem=d.regras_montagem||{};
    // Portas de correr no custeio: ensaio. O Martelo instalado desliga-o (ensaios.portas_correr = false) e as portas
    // voltam a ficar «fora da biblioteca», sem os campos do sistema no menu.
    M.REGRAS.correrNoCusteio = !(d.ensaios && d.ensaios.portas_correr === false);
    if (M.REGRAS.correrNoCusteio === false) { const pc = M.T.portas_correr; if (pc && pc.params) for (const k of ["sis", "sob", "pux", "aro", "est", "cu"]) delete pc.params[k]; if (pc) pc.ajuda = "Portas de correr dentro do móvel (só desenho: orçamentar à mão)"; }
    M.REGRAS.prioridades=d.vs_prioridades;
    M.REGRAS.opsItem=Object.fromEntries((d.itens||[]).map(i=>[i.id,i.vs_ops]));
    const itens = {}; (d.itens || []).forEach(it => { if (it.vs && Object.keys(it.vs).length) itens[it.id] = it.vs; });
    Object.assign(M.REGRAS, {chaves: d.chaves || {}, mapa: VSMAP, grupos: CHV, ops: d.vs_ops || {}, vsGrupos:d.vs_grupos || {}, variante, vsm: d.vs || {}, itens});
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
    // Montar primeiro para solicitar também os materiais locais de todos os submódulos.
    if(S.ui.isolate!==m.id || S.sel) {
      S.ui.isolate=m.id; S.sel=null; S.ui.doorMode="closed"; S.render();
    }
    if(pendentesIVIS.size) return {aguardar:true};
    const imagens={fechado: fotoDe(m, false, W || 1700, H || 1500), aberto: fotoDe(m, true, W || 1700, H || 1500)};
    // Uma vista pode revelar materiais que a outra não chegou a pedir.
    return pendentesIVIS.size ? {aguardar:true} : imagens;
  }
  async function transferir(acao,L) {
    try {
      if (L) {
        const modelo={n:L.n,cat:L.cat,m:S.copiaParaLib(L.m,L.n)};
        if (await pede(acao,{modelo})) diz("Cópia guardada para importação.");
        return;
      }
      const lista=await pede(acao);
      if (!lista?.length) return;
      const novos=[];
      for (const x of lista) {
        if (!x?.m?.root || !Array.isArray(x.m.estrutura) || typeof x.n!=="string" ||
            typeof x.cat!=="string" || x.cat in Object.prototype ||
            /<\/?[a-z!]/i.test(JSON.stringify(x)) ||
            /"(__proto__|constructor|prototype)"\s*:/.test(JSON.stringify(x))) throw Error("Modelo inválido.");
        if (S.lib.some(o=>o.n===x.n && o.cat===x.cat)) continue;
        const m=M.reid(S.copiaParaLib(x.m,x.n));
        M.migrate({modules:[m],versao:5}); M.layout(S.P,m);
        novos.push({m,n:x.n,cat:x.cat,id:M.uid("L"),code:"MOD-"+M.uid("C"),date:new Date().toLocaleDateString("pt-PT")});
      }
      if (!novos.length) return diz("Os modelos já existem nesta biblioteca.");
      if (!await confirma("Importar na minha biblioteca: "+novos.map(x=>x.n).join(", ")+"?", "Importar cópia")) return;
      S.lib.push(...novos); S.renderLeft();
      if (await guardaJa()) diz("Importados "+novos.length+" modelo(s).");
    } catch(e) { diz("Importação ou exportação: "+e.message); }
  }
  // Dados efetivos da simulação, sem gravar no artigo nem repetir a montagem.
  function abrirFicha(top,tipo,editarGaveta) {
    const led=tipo==="led", fl=S.layouts.filter(l=>l.top===top), partes=fl.flatMap(l=>l.L.parts);
    const titulo=led?"Ficha LED":"Ficha de gavetas";
    const dlg=h("dialog",{"aria-label":titulo,style:"width:min(740px,94vw);max-height:88vh;overflow:auto;border:0;border-radius:12px;padding:20px;overflow-wrap:anywhere"});
    const botao=(txt,fn)=>h("button",{class:"btn small",onclick:()=>{dlg.close();fn?.();}},txt);
    const medida=n=>Number(n.toFixed(2)).toLocaleString("pt-PT");
    const ref=r=>r?(r+" · "+(M.MP[r]?.d||"referência em falta")):"Sem referência";
    const aviso=t=>h("p",{class:"note",style:"color:#962a1a"},t);
    const linha=(a,b)=>h("div",{style:"display:grid;grid-template-columns:32% 1fr;gap:8px;padding:7px 0;border-bottom:1px solid #ecdfd5"},h("b",{},a),h("span",{},b));
    dlg.append(h("div",{class:"row",style:"justify-content:space-between"},h("h3",{},titulo+" · "+top.name),botao("Fechar")),
      h("p",{},"Por unidade de artigo · desenho atual"));
    if(led){
      const componentes=[];
      let sistema, erro;
      try {sistema=sistemaLed(top,partes,componentes);}
      catch(e){erro=e.message;}
      const op=sistema?.op||ledPadrao(top,partes), v=medirLed(top,partes,op);
      const ficha=FICHAS_LED[op.tipo];
      dlg.append(linha("Custeio",sistema?.plano?(op.separado?"Item LED separado":"Incluído no móvel")+(sistema.padrao?" · automático":""):erro?"Rever configuração":"Só calha no móvel"),
        linha("Calhas",v.comprimentos.join(" + ")+" mm · "+medida(v.metros)+" m"),
        linha("Comando",(ficha?.nome||op.tipo)+" · "+v.sensores+" sensor(es)"),
        linha("Consumo",op.wm+" W/m"+(v.sensores?" · "+(op.ws??"—")+" W por sensor":"")),
        linha("Potência",medida(v.watts)+" W · "+medida(v.necessario)+" W com reserva de 20%"),
        linha("Fio até ao topo",medida(v.fios)+" m com reserva de 20%"));
      if(erro || !sistema?.plano) dlg.append(aviso(erro||sistema?.erro||"Sistema automático incompleto. Confirme as referências e a configuração de custeio."));
      else {
        const trafo=M.MP[op.trafo], total=potenciaLed(trafo.d)*(op.nTrafo||1);
        dlg.append(linha("Transformadores",medida(total)+" W disponíveis"),h("h4",{},"Componentes da simulação"));
        for(const x of componentes) dlg.append(linha(x.nome+" · "+(x.comp?x.comp+" mm":x.qt+" un."),ref(x.ref)));
        if(total<v.necessario || !/24\s*V/i.test(trafo.d)) dlg.append(aviso("Confirme a tensão e a potência do transformador."));
        if(v.sensores && !M.MP[op.sensor]?.d?.toUpperCase().includes(op.tipo)) dlg.append(aviso("Confirme o modelo do sensor."));
      }
      if(ficha?.porPorta && (v.grupos.length!==v.sensores || v.grupos.some(g=>!g.apoio))) dlg.append(aviso("Confirme a posição do S41 nas portas e nos tetos."));
      if(v.watts>ficha?.limite) dlg.append(aviso("S41 · confirme a distribuição por circuito."));
      dlg.append(h("p",{},botao("Editar sistema LED",()=>opcoesLed(top))));
    } else {
      const corte=p=>[p.cut.L,p.cut.W,p.cut.T].map(medida).join(" × ")+" mm · "+(p.mat||"sem material")+" · orlas "+String(p.cut.o||"0000").padStart(4,"0");
      for(const {m,L} of fl){
        const frentes=L.parts.filter(f=>f.slide && (f.tipo==="gaveta_int" || f.tipo==="gavetas_ext") && f.cut);
        if(!frentes.length && !L.problemasGavetas.length) continue;
        dlg.append(h("h4",{},m.name+" · "+frentes.length+" gaveta(s)"));
        for(const msg of new Set([...L.problemasGavetas,...L.notasGavetas])) dlg.append(aviso(msg));
        const grupos=new Map();
        for(const f of frentes){
          const k=f.tipo==="gaveta_int"?f.leaf:f.inst;
          if(!grupos.has(k)) grupos.set(k,[]);
          grupos.get(k).push(f);
        }
        let zona=0;
        for(const grupo of grupos.values()){
          zona++;
          grupo.sort((a,b)=>a.tipo==="gavetas_ext"?a.gav-b.gav:a.y-b.y);
          grupo.forEach((f,i)=>{
            const interior=f.tipo==="gaveta_int", info=f.sistemaGaveta;
            const titulo=(interior?"Interior":"Exterior")+(grupos.size>1?" · grupo "+zona:"")+" · Gaveta "+(interior?i+1:f.gav+1);
            const painel=h("details",{open:i===0,style:"margin:10px 0;padding:12px;background:#faf6f0;border-radius:8px"},
              h("summary",{style:"cursor:pointer;font-weight:600"},titulo+" · "+(info?.nome||"Rever caixa")+" · "+medida(f.h)+" mm"));
            painel.append(linha("Frente",corte(f)));
            const acima=grupo[i+1];
            if(acima){
              const folga=acima.y-(f.y+f.h);
              painel.append(linha("Folga até à seguinte",medida(folga)+" mm"+(folga<-.01?" · sobreposição":"")));
            }
            const caixa=L.parts.filter(p=>p.role==="drawerbox" && p.slide===f.slide);
            const cortes=new Map();
            for(const p of caixa.filter(p=>p.cut)){
              const chave=p.name+" · "+corte(p);
              cortes.set(chave,(cortes.get(chave)||0)+1);
            }
            for(const [texto,q] of cortes) painel.append(linha(q+" × peça",texto));
            if(info){
              painel.append(linha("Profundidade útil",medida(info.livre)+" mm"));
              if(info.profundidade) painel.append(linha("Caixa desenhada",medida(info.profundidade)+" mm de profundidade"));
              if(info.guia) painel.append(linha("Comprimento da corrediça",medida(info.guia)+" mm"));
              if(f.profCorr && info.guia && Math.abs(f.profCorr-info.guia)>.01)
                painel.append(aviso("Referência apenas para custeio. A profundidade da caixa segue o vão."));
            }
            const ferragens=[...f.hw,...caixa.flatMap(p=>p.hw||[])];
            for(const x of ferragens) painel.append(linha(x.n+" × "+x.q,ref(x.ref)+(x.estimativa?" · só custeio":x.ajustada?" · ajustada ao vão":"")));
            if(!ferragens.some(x=>x.grupo==="puxador")) painel.append(linha("Puxador","Sem puxador"));
            if(!ferragens.some(x=>x.grupo==="corredica")) painel.append(aviso("Sem corrediça na simulação. Confirme a escolha da ferragem."));
            painel.append(h("p",{},botao("Editar gaveta "+(interior?i+1:f.gav+1),()=>editarGaveta(f))));
            dlg.append(painel);
          });
        }
      }
    }
    dlg.addEventListener("keydown",e=>e.stopPropagation());
    dlg.onclose=()=>dlg.remove();
    document.body.append(dlg); dlg.showModal();
  }

  async function conferirSelecionado(m){
    try{
      const antes=JSON.stringify(configDe(m).config);
      const r=await pede("cfg_simular",{config:JSON.parse(antes)});
      if(!S.P.modules.includes(m) || JSON.stringify(configDe(m).config)!==antes)
        return diz("O artigo mudou. Volte a conferir as peças.");
      abrirConferencia(m,r);
    }catch(e){diz("Não foi possível conferir as peças. "+e.message);}
  }
  window.MARTELO_CFG = {conferirSelecionado,abrirConferencia,abrirFicha, compararLinhas, conferirGavetas, transferir, proximoNome, gruposLed, sugestaoLed, candidatosIA, medirLed, planoLed, opcoesLed, editor, textura, custos: () => correr(false), configDe, descricaoAuto, descricaoMista, ligaRegras, fotos, faltas: ids => S.faltas(ids ? S.P.modules.filter(m => ids.includes(m.martelo?.item_id)) : null).map(x => x.text), pronto: false, ids: mapa => { IDS = mapa; }, vs: mapa => { ORC_VS = mapa || {}; }, mods: lista => { MODS = lista || []; }, maquinas: lista => { if (lista) MAQ = lista; return MAQ; }};
  if (!(window.qt && window.QWebChannel)) return; // fora do Martelo (HTML aberto à mão): só fica a tradução, para testes

  // ---------- ecrã ----------
  // Uma faixa por baixo do cabeçalho: os itens do orçamento em separadores (um artigo = um item),
  // e os botões do Martelo. «Todos» mostra os artigos lado a lado; um separador mostra só esse.
  document.head.append(h("style", {html: `
#mt-row{display:flex;overflow-x:auto;gap:8px;align-items:center;padding:6px 12px;background:#2b241f;color:#fff;font-size:13px}
#mt-row button{border:0;border-radius:8px;padding:7px 11px;font:inherit;cursor:pointer;background:#f3ebe0;color:#2b241f;white-space:nowrap}
#mt-row button.p{background:#b0402f;color:#fff}#mt-row button:disabled{opacity:.5;cursor:default}
#mt-tabs{display:flex;gap:5px;overflow-x:auto;flex:1;min-width:145px;padding:1px}
#mt-tabs button{background:#4a3f37;color:#f3ebe0;text-align:left;line-height:1.15;padding:5px 11px}
#mt-tabs button small{display:block;font-size:11px;opacity:.8}
#mt-tabs button.on{background:#fffdf9;color:#2b241f;box-shadow:inset 0 -3px 0 #b0402f}
#mt-tabs button.sd{background:#3a322c;font-style:italic}
#mt-tabs button.mais{background:none;border:1px dashed #8a7c70;color:#f3ebe0}
#mt-est{opacity:.85;max-width:300px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mt-t{width:100%;border-collapse:collapse;margin:8px 0}.mt-t td,.mt-t th{padding:7px 8px;border-bottom:1px solid #e6ddd0;text-align:left;vertical-align:top}
.mt-t .n{text-align:right;white-space:nowrap}.mt-av{color:#9a5b00;font-size:12.5px}.mt-ok{color:#2e7d4f}.mt-er{color:#b0402f}`}));
  let bloqueio = "", ITENS = [], ativo = "todos"; // "todos", o id de um artigo do desenho, ou "item:<id>" (item do Martelo sem desenho 3D)
  const estado = h("span", {id: "mt-est"}, "a ligar ao Martelo…");
  const tabs = h("div", {id: "mt-tabs"});
  const bPreco = h("button", {title: "Pede ao custeio do Martelo o preço, sem gravar nada", onclick: () => correr(false)}, "Preço do Martelo");
  const bCriar = h("button", {class: "p", title: "Cria no orçamento os artigos que ainda não foram criados (itens normais, com as linhas de custeio)", onclick: () => correr(true)}, "Criar no Martelo");
  // Versão já enviada: fica só de consulta, mas o utilizador pode desbloqueá-la para uma correção (até fechar a janela)
  const bDesb = h("button", {style: "display:none", title: "Esta versão já foi enviada e está só de consulta. Desbloqueia-a para corrigir artigos e atualizar o custeio sem criar uma versão nova. Volta a ficar bloqueada ao fechar o configurador.", onclick: async () => {
    if (!await confirma("Esta versão já foi enviada. Desbloquear para corrigir? Criar ou atualizar artigos passa a alterar o custeio e o preço desta versão (o que foi enviado fica no arquivo de envios). Volta a ficar bloqueada ao fechar o configurador.", "Desbloquear")) return;
    try { await pede("cfg_desbloquear"); } catch (e) { return diz(e.message); }
    bloqueio = ""; if (tag) { tag.textContent = tag.textContent.replace("🔒 Só consulta", "🔓 Desbloqueada para corrigir"); tag.title = "Versão já enviada, desbloqueada até fechar o configurador."; }
    bCriar.disabled = bTodos.disabled = false; tabsTxt = ""; desenhaTabs(); precoAtivo();
    diz("Versão desbloqueada para corrigir. Volta a ficar bloqueada ao fechar o configurador.");
  }}, "🔓 Desbloquear para corrigir");
  const bVoltar = h("button", {title: "Desenho do cliente, leitura com IA, materiais do orçamento e medidas dos roupeiros", onclick: async () => { if (await guardaJa()) location.href = "../passos/passos.html"; }}, "‹ Pedido e materiais");
  const bTodos = h("button", {title: "Atualiza apenas desenhos alterados sem proteção e cria os novos. Preserva os restantes custeios.", style: "display:none", onclick: () => correr(true, true)}, "Atualizar todos");
  const gravar3d=h("button",{id:"mt-gravar3d",title:"Guarda o projeto completo neste computador, sem criar itens nem alterar o custeio.",onclick:async()=>{
    gravar3d.disabled=true;
    const edicao=edicaoLocal;
    try {
      if(await guardaJa()) {
        if(edicao!==edicaoLocal) { diz("Rascunho guardado. Há alterações posteriores."); return; }
        gravar3d.textContent="Gravar dados e 3D · ✓ Gravado às "+new Date().toLocaleTimeString("pt-PT");
        diz("Rascunho local de "+CODIGO+" guardado neste computador. Custeio inalterado.");
      } else gravar3d.textContent="Por gravar · Tentar de novo";
    } catch(e) { gravar3d.textContent="Por gravar · Tentar de novo"; diz(e.message); }
    finally { gravar3d.disabled=false; }
  }},"Gravar dados e 3D");
  const row = h("div", {id: "mt-row"}, bVoltar, tabs, estado, gravar3d, h("button",{class:"so-interno",title:"Compare linhas e preços ou duplique a versão gravada. A cópia não inclui alterações só em rascunho.",onclick:compararVersao},"Comparar / versão"), h("button",{class:"so-interno",title:"Simula todos os artigos e assinala diferenças de custeio, referências e quantidades sem alterar o orçamento.",onclick:()=>correr(false,true)},"Verificar orçamento 3D"), bPreco, bCriar, bTodos);
  document.querySelector("header").after(row);
  const tag = document.querySelector("header .tag"); if (tag) tag.textContent = "● Ligado ao Martelo · 3D 12.19j";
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
    const fim = g => { const f = M.foot(g); return f.x + f.w; }, ult = S.P.modules.reduce((a, g) => !a || fim(g) > fim(a) ? g : a, null);
    if (ult) { m.x = fim(ult); m.z = M.foot(ult).z; m.elev = ult.elev || 0; }
    S.P.modules.push(m); return m;
  }
  // prefixo «LAV»: artigos de lavandaria (LAV_01, LAV_02…); sem prefixo, os roupeiros de sempre (RP_01…)
  function proximoNome(prefixo="RP") {
    const nomes = [...S.P.modules.map(m=>m.name), ...ITENS.flatMap(i=>[i.codigo,i.nome])];
    const re = prefixo==="RP" ? /^R(?:P_)?(\d+)$/i : new RegExp("^"+prefixo+"_(\\d+)$","i");
    return prefixo+"_"+String(1+Math.max(0,...nomes.map(n=>Number(re.exec(n)?.[1]||0)))).padStart(2,"0");
  }

  async function transferirArtigo(copiar) {
    try {
      if (copiar) {
        const original=alvo();
        if (!original) return diz("Selecione o artigo a copiar.");
        const artigo=M.reid(M.clone(original));
        M.eachMod({modules:[artigo]}, mod=>{
          for(const o of [...mod.estrutura,...M.guardadas(mod).map(r=>r.peca)]) {
            if(o.aro) o.aro.preco=0;
            delete o.aroAnterior;
          }
          for(const k of ["libId","iaRevista","texturas3d","vsGrupos","vsLocal","vsChaves","vs","pendente3d","proposta3d","duvidas3d","descricao","preco"]) delete mod[k];
          mod.vs={}; mod.note="";
        });
        await pede("cfg_transferir",{artigo});
        return diz(original.name+" copiado. Use «Colar artigo» no orçamento de destino.");
      }
      const c=M.reid(await pede("cfg_transferir"));
      const name=proximoNome();
      if(!await confirma("Colar "+c.name+" como "+name+" com o ValueSet do destino? As referências explícitas nas peças mantêm-se. Reveja o preço antes de gravar.")) return;
      const novo=novoArtigo(name,c.h,c.w,c.d,1);
      Object.assign(novo,c,{x:novo.x,z:0,name,qty:1,pendente3d:true});
      escolhe(novo.id);
      if(await guardaJa()) precoAtivo(novo);
    } catch(e) { diz(String(e)); }
  }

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
      tabs.append(h("button", {class: ativo === m.id ? "on" : "", title: (bloqueio ? bloqueio+" " : "") + `${m.name}: ${m.h} × ${m.w} × ${m.d} (A × L × P)` + (criado ? ` · item ${m.martelo.item_id} do orçamento` : " · ainda não está no orçamento"), onclick: () => escolhe(m.id)},
        m.name, h("small", {}, soDesenho(m) ? "só desenho · fora do custeio" : (bloqueio ? "🔒 "+(criado?"Bloqueado":"Rascunho") : criado ? (ITENS.find(i=>i.id===criado)?.protegido ? "🔒 Protegido" : "no Martelo") : "novo") + (preco ? " · " + eur(preco) : ""))));
    });
    sd.forEach(it => tabs.append(h("button", {class: "sd" + (ativo === "item:" + it.id ? " on" : ""), title: bloqueio || "Item que já está no orçamento, feito sem o configurador 3D", onclick: () => escolhe("item:" + it.id)},
      it.nome, h("small", {}, (bloqueio?"🔒 ":"") + (it.opcao ? "opção LED · " : "sem desenho 3D · ") + eur(it.preco)))));
    tabs.append(h("button", {class: "mais", title: "Juntar um artigo novo: só o volume, para lhe pôr as medidas, as divisões e os módulos", onclick: () => { const m = novoArtigo(proximoNome(), 2500, 1000, 600, 1); guardaJa(); escolhe(m.id); }}, "+ Artigo"));
    tabs.append(h("button",{title:"Copiar o desenho selecionado para este utilizador e posto. Substitui a cópia anterior e exclui o custeio e o ValueSet local.",onclick:()=>transferirArtigo(true)},"Copiar artigo"),
      h("button",{title:"Criar um rascunho independente a partir da última cópia. Usa os materiais do destino e mantém as referências explícitas das peças.",onclick:()=>transferirArtigo(false)},"Colar artigo"));
    const m = alvo();
    bTodos.style.display = m && !artigoDe(ativo) ? "" : "none"; // em «Todos» com um artigo escolhido: fica também o botão para todos
    bCriar.textContent = m ? (m.martelo && m.martelo.item_id ? `Atualizar ${m.name} no Martelo` : `Criar ${m.name} no Martelo`) : "Criar / atualizar todos";
    bCriar.title = m && m.martelo && m.martelo.item_id ? "Refaz as linhas de custeio SÓ deste item a partir do desenho (o item continua o mesmo; os outros artigos não mudam)" : m ? "Cria SÓ este artigo no orçamento, como item normal" : "Cria artigos novos e atualiza desenhos alterados sem proteção. Mantém os restantes custeios.";
    if(m && ITENS.find(i=>i.id===m.martelo?.item_id)?.protegido) {
      bCriar.textContent="Rever custeio protegido";
      bCriar.title="Compara o gravado com a simulação e mantém as linhas manuais.";
    }
    if(!bDesb.isConnected && bCriar.parentNode) bCriar.before(bDesb);
    bDesb.style.display=bloqueio?"":"none";
    if(bloqueio) {
      bCriar.disabled=bTodos.disabled=true;
      bCriar.textContent="🔒 Versão bloqueada";
      bCriar.title=bTodos.title=bloqueio;
      bTodos.style.display="none";
    }
    bCriar.classList.toggle("so-interno", bCriar.textContent==="Rever custeio protegido"); // abre a comparação de custos
    bPreco.textContent = m ? `Preço de ${m.name}` : "Preço de todos";
  }
  function refDescrita(l) {
    const nome=String(l.mat||"").trim()||M.MP[l.ref]?.d;
    return [l.ref,nome && nome!==l.ref ? nome : ""].filter(Boolean).join(" · ");
  }
  function quadroComparacao(antes,depois) {
    const tabela=h("table",{class:"mt-t",style:"width:100%"},h("tr",{},
      ...["Linha de custeio","Qt. anterior","Líquido anterior","Custo anterior","Qt. nova","Líquido novo","Custo novo","Diferença"].map(t=>h("th",{},t))));
    const valores=l=>l?[l.total_unidades??l.qt??"—",
      material(l) && ausente(l.preco)?"Preço em falta":liquido(l.preco),
      ausente(l.custo)?"Por calcular":eur(l.custo)]:["—","—","—"];
    const pares=paresCusteio(antes,depois);
    const incompleta=l=>l && (ausente(l.custo) || (material(l) && (!l.ref || ausente(l.preco))));
    for(const [a,b,ambiguo,inferido] of pares) {
      const diferenca=ambiguo || incompleta(a) || incompleta(b) ? "—" : eur((b?.custo??0)-(a?.custo??0));
      const l=a||b;
      const estado=ambiguo?"Correspondência ambígua · só para conferência":
        !a?(antes.excluidas_3d?.includes(b.k)?"Retirada à mão":"Só no 3D"):
        !b?"Só no custeio":inferido?"Correspondência provável · só para conferência":"";
      const descricao=[...new Set([rotuloLinha(a),rotuloLinha(b)].filter(Boolean))].join(" → ");
      const nome=[estado,origemLegivel(l,a?antes.linhas:depois.linhas),l.prioridade?"P"+l.prioridade:"",descricao].filter(Boolean).join(" · ")+(a?.mao?.length?" · manual ("+a.mao.join(", ")+")":"");
      const destaque=ambiguo || assinaturaLinha(a)!==assinaturaLinha(b) || motivoSemCusto(a) || motivoSemCusto(b);
      tabela.append(h("tr",{style:destaque?"background:#fff1d9":""},
        ...[nome,...valores(a),...valores(b),diferenca].map(v=>h("td",{},String(v)))));
    }
    const gravado=antes.item.preco, proposto=depois.preco;
    const falta=ausente(gravado) || ausente(proposto);
    return h("div",{},h("p",{},h("b",{},"Preço unitário gravado "+(ausente(gravado)?"em falta":eur(gravado))+
      "   →   proposto "+(ausente(proposto)?"em falta":eur(proposto))+"   ·   diferença "+(falta?"—":eur(proposto-gravado)))),
      tabela, ...compararLinhas(antes,depois,pares).map(t=>h("p",{class:"muted"},t)));
  }
  async function compararVersao() {
    if(bPreco.disabled) return;
    const m=alvo(), id=m?.martelo?.item_id, it=ITENS.find(x=>x.id===id);
    const painel=h("div"), aviso=h("p",{role:"status"}), botoes=h("div",{class:"row wrap"});
    const d=h("dialog",{style:"width:min(1060px,94vw);max-height:88vh;overflow:auto;border:0;border-radius:14px;padding:22px"},
      h("h3",{},CODIGO+" · "+(m?.name||"Orçamento")),botoes,aviso,painel);
    let ocupado=false;
    const tarefa=async fn=>{
      if(ocupado)return;
      ocupado=true;aviso.textContent="A calcular…";
      try{await fn();}catch(e){aviso.textContent=e.message;}finally{ocupado=false;}
    };
    d.oncancel=e=>{if(ocupado)e.preventDefault();};
    d.onclose=()=>d.remove();
    document.body.append(d);d.showModal();
    const botao=(texto,fn)=>h("button",{class:"btn small",onclick:()=>tarefa(fn)},texto);
    botoes.append(botao("Manter custeio e fechar",()=>d.close()));
    const duplicar=botao("Criar nova versão",async()=>{
      aviso.textContent="";
      if(!await confirma("Duplicar a versão gravada "+CODIGO+" com todos os itens e custeios? Alterações por gravar ficam neste rascunho. A janela continuará na versão original.","Duplicar versão"))return;
      const nova=await pede("cfg_duplicar_versao",{});
      duplicar.disabled=true;
      painel.replaceChildren();
      aviso.textContent="Versão "+nova.codigo+" criada. Abra-a na lista de orçamentos. Esta janela continua em "+CODIGO+".";
    });
    botoes.append(duplicar);
    botoes.append(botao("Arquivo de envios",async()=>{
      const registos=await pede("cfg_arquivo",{});
      painel.replaceChildren();
      aviso.textContent=registos.length?"Escolha uma data para comparar o custeio enviado com o gravado. A recuperação cria uma cópia completa.":"Sem retrato para esta versão. Os envios antigos não são reconstruídos a partir dos PDFs.";
      if(!registos.length)return;
      const lista=h("select",{title:"Data do registo e identificador do arquivo"});
      for(const r of registos) lista.append(h("option",{value:String(r.id)},r.data+" · #"+r.id+(r.autor?" · utilizador "+r.autor:"")));
      const detalhes=h("div");
      lista.onchange=()=>detalhes.replaceChildren();
      painel.append(lista,botao("Comparar com o gravado",async()=>{
        const id=Number(lista.value);
        const linhas=await pede("cfg_arquivo",{id});
        if(Number(lista.value)!==id){aviso.textContent="Volte a comparar a data escolhida.";return;}
        aviso.textContent=linhas.length+" registos diferentes · arquivo #"+id+" · textos limitados a 70 caracteres por campo.";
        const tabela=h("table",{style:"table-layout:fixed;width:100%;overflow-wrap:anywhere"});
        for(const [i,linha] of [["Artigo","Registo","No envio","Agora"],...linhas].entries())
          tabela.append(h("tr",{},...linha.map(v=>h(i?"td":"th",{},v))));
        const repor=botao("Recuperar numa nova versão",async()=>{
          aviso.textContent="";
          if(!await confirma("Criar uma versão com todos os artigos do arquivo #"+id+"? A versão atual fica intacta.","Criar cópia"))return;
          const nova=await pede("cfg_arquivo",{id,recuperar:true});
          repor.disabled=true;
          aviso.textContent="Cópia "+nova.codigo+" criada. Abra-a na lista de orçamentos.";
        });
        detalhes.replaceChildren(repor,tabela);
      }),detalhes);
    }));

    if(!id || !it) {
      aviso.textContent="Selecione um artigo associado a um item do orçamento para comparar o custeio.";
      return;
    }
    const versao=assinatura(m);
    async function comparar(parcial) {
      painel.replaceChildren();
      const c=configDe(m), dados={item_id:id,revisao:m.martelo.revisao,config:c.config};
      const antes=await pede("item",{id,comparar_3d:true});
      const r=await pede(parcial?"cfg_prever_seletiva":"cfg_simular",dados);
      aviso.textContent=parcial?"Atualização seletiva · "+r.n+" linhas diretamente alteradas. As fórmulas dependentes são recalculadas.":
        "Simulação completa · os valores destacados podem incluir alterações manuais. Nada gravado.";
      if(parcial && r.plano?.alteracoes?.length)
        painel.append(listaAvisos("Alterações diretas antes de recalcular", r.plano.alteracoes));
      painel.append(quadroComparacao(antes,r));
      if(!parcial && it.item_led && r.led)
        painel.append(h("h4",{},"Opção LED"),quadroComparacao(await pede("item",{id:it.item_led,comparar_3d:true}),r.led));
      if(it.item_led && !r.led) painel.append(h("p",{},"Opção LED separada · fora desta comparação."));
      const alertas=parcial?[...c.avisos,...(r.avisos||[])]:conferir(m,c,r);
      if(alertas.length) painel.append(listaAvisos("A rever",alertas));
      if(parcial && !bloqueio) painel.prepend(botao("Aplicar atualização seletiva",async()=>{
        aviso.textContent="";
        if(!await confirma("Manter as restantes linhas e aplicar as medidas e quantidades propostas a "+m.name+" por "+eur(r.preco)+" / un.?","Aplicar alterações"))return;
        if(versao!==assinatura(m)) throw Error("O desenho mudou. Volte a comparar.");
        const novo=await pede("cfg_aplicar_seletiva",{...dados,confirmar:r.plano});
        Object.assign(it,{preco:novo.preco,revisao:novo.revisao,desenho:c.config.desenho,qt:m.qty,protegido:"Atualização seletiva"});
        Object.assign(m.martelo,{preco:novo.preco,revisao:novo.revisao});
        delete m.pendente3d;delete m.martelo_preco;
        bases.set(m.id,assinatura(m)); S.limpaHistorico(); S.render();tabsTxt="";desenhaTabs();
        painel.replaceChildren();aviso.textContent="Custeio atualizado · "+eur(novo.preco)+" / un. As restantes linhas foram mantidas.";
        await guardaJa();precoAtivo(m);
      }));
    }
    async function escolherPrecos(componentes=false) {
      painel.replaceChildren();
      const dados={componentes,item_id:id,revisao:m.martelo.revisao,config:configDe(m).config};
      const op=await pede("cfg_prever_precos",dados);
      aviso.textContent=componentes ? (op.linhas.length ?
        "Escolha as diferenças a aplicar. Custos por linha antes de margens. As restantes linhas mantêm-se." :
        "Sem diferenças compatíveis em linhas existentes. Reveja adições, remoções ou mudanças de composição numa cópia.") : op.linhas.length?
        "Só muda o preço líquido das linhas aceites. Mantém o desenho gravado, quantidades, desperdício, orlas, operações, ValueSet e LED separado.":
        "Não há preços diferentes com correspondência segura. Linhas novas, excluídas, sem preço válido ou com referências diferentes ficam de fora.";
      if(op.protegidas?.length) painel.append(h("details",{open:true},
        h("summary",{},"Linhas mantidas por proteção manual · "+op.protegidas.length),
        ...op.protegidas.map(texto=>h("div",{},texto))));
      if(op.divergencias?.length) painel.append(h("details",{open:true},
        h("summary",{},"Placas mantidas por terem descrições diferentes na mesma referência · "+op.divergencias.length),
        h("p",{},"Confirme o acabamento no ValueSet. Estas linhas ficam fora da atualização seletiva."),
        ...op.divergencias.map(texto=>h("div",{},texto))));
      if(!op.linhas.length) return;
      const diferenca=v=>(v>0?"+":"")+liquido(v);
      painel.append(h("p",{class:"muted"},"Impacto no custo por artigo antes de margens. As orlas incluem material e orlagem. Confirme o preço de venda na pré-visualização."));
      const tabela=h("table",{class:"mt-t",style:"width:100%"},h("tr",{},
        ...["Decisão","Linha e medidas","Quantidade",componentes?"Custo gravado":"Líquido gravado",componentes?"Custo proposto":"Líquido proposto","Impacto no custo"].map(x=>h("th",{},x))));
      const controlos=new Map(), resumo=h("p",{role:"status"}), confirmar=h("div");
      const aceites=()=>[...controlos].filter(([,el])=>el.value==="sim").map(([k])=>k);
      function atualizar() {
        confirmar.replaceChildren();
        const n=aceites().length;
        const escolhas=new Set(aceites());
        const impacto=op.linhas.reduce((s,l)=>s+(escolhas.has(l.chave)?Number(l.impacto||0):0),0);
        resumo.textContent=n+" a atualizar · "+(op.linhas.length-n)+" a manter · impacto escolhido "+diferenca(impacto)+" · preço gravado "+eur(+op.antes)+" / un.";
        prever.disabled=!n;
      }
      const prever=botao(componentes?"Pré-visualizar alterações":"Pré-visualizar preços aceites",async()=>{
        confirmar.replaceChildren();
        const pedido={...dados,aceites:aceites()};
        const plano=await pede("cfg_prever_precos",pedido);
        if(JSON.stringify(op.protegidas)!==JSON.stringify(plano.protegidas)||JSON.stringify(op.divergencias)!==JSON.stringify(plano.divergencias)||JSON.stringify(op.linhas)!==JSON.stringify(plano.linhas)||op.antes!==plano.antes||assinatura(m)!==versao)
          throw Error("Os preços ou o desenho mudaram. Reabra a comparação.");
        if(JSON.stringify(aceites())!==JSON.stringify(pedido.aceites)) return atualizar();
        aviso.textContent="Pré-visualização sem gravação. Os preços aceites ficam protegidos como edições locais.";
        const texto=eur(+plano.antes)+" → "+eur(+plano.depois)+" / un. · diferença "+eur(plano.depois-plano.antes);
        confirmar.append(h("b",{},texto+" "),botao(componentes?"Gravar alterações aceites":"Gravar só os preços aceites",async()=>{
          if(!await confirma("Gravar "+pedido.aceites.length+" alterações em "+m.name+"? "+texto,componentes?"Confirmar alterações":"Gravar preços")) {
            aviso.textContent="Custeio mantido.";return;
          }
          if(assinatura(m)!==versao || JSON.stringify(aceites())!==JSON.stringify(pedido.aceites))
            throw Error("A seleção ou o desenho mudou. Volte a comparar.");
          const novo=await pede("cfg_aplicar_precos",{...pedido,confirmar:plano});
          Object.assign(it,{preco:novo.preco,revisao:novo.revisao,protegido:"Preços locais"});
          Object.assign(m.martelo,{preco:novo.preco,revisao:novo.revisao});
          delete m.martelo_preco;
          S.limpaHistorico(); S.render();tabsTxt="";desenhaTabs();
          painel.replaceChildren();
          aviso.textContent="Alterações gravadas · "+eur(novo.preco)+" / un. O desenho e as outras linhas foram mantidos.";
          await guardaJa();
        }));
      });
      for(const l of op.linhas) {
        const el=h("select",{"aria-label":"Preço de "+l.nome,onchange:atualizar},
          h("option",{value:"nao"},"Manter"),h("option",{value:"sim"},"Aceitar"));
        controlos.set(l.chave,el);
        const nome=[l.nome,l.medidas.join(" × "),l.chave,l.manual?"Edição local":""].filter(Boolean).join(" · ");
        const qt=l.qt_nova!=null && +l.qt_nova!==+l.qt ? l.qt+" → "+l.qt_nova : l.qt;
        tabela.append(h("tr",{},...[el,nome,qt+" "+(l.unidade||""),liquido(l.anterior),liquido(l.novo),l.impacto==null?"—":diferenca(+l.impacto)].map(x=>h("td",{},x))));
      }
      painel.append(resumo,tabela,prever,confirmar);
      atualizar();
    }
    if(it.desenho && !it.sem_origens_3d && !bloqueio) botoes.append(botao("Escolher preços por linha",()=>escolherPrecos()),
      botao("Operações, ferragens e orlas",()=>escolherPrecos(true)));
    botoes.append(botao("Simulação completa",()=>comparar(false)));
    if(it.desenho && !it.sem_origens_3d && !bloqueio) botoes.append(botao("Pré-visualizar atualização seletiva",()=>comparar(true)));
    // Pedido expresso: deita fora as linhas do custeio deste item (as manuais também) e volta a criá-las pelo desenho.
    if(it.protegido && !bloqueio) botoes.append(botao("Refazer custeio pelo desenho",async()=>{
      aviso.textContent="";
      const c=configDe(m), sim=await pede("cfg_simular",{config:c.config});
      if(!sim.composicao || (sim.led && !sim.led.composicao)) throw Error("Reinicie o Martelo para ativar a conferência do custeio.");
      if(!await confirma([m.name+" · refazer o custeio pelo desenho",
          "Todas as linhas de custeio deste item são eliminadas, incluindo as alteradas à mão, e criadas de novo a partir do desenho.",
          "Preço unitário "+eur(+it.preco||0)+" → "+eur(sim.preco),"Não se pode desfazer."],"Eliminar e refazer")) return;
      Object.assign(c.config,{_previsto:{movel:sim.preco,led:sim.led?.preco},_composicao:{movel:sim.composicao,led:sim.led?.composicao}});
      const r=await pede("cfg_atualizar",{item_id:id,revisao:m.martelo.revisao||"inicial",config:c.config,substituir:true});
      if(r.alterado) throw Error(r.alterado);
      Object.assign(m.martelo,{revisao:r.revisao,preco:r.preco}); delete m.pendente3d; delete m.martelo_preco;
      Object.assign(it,{desenho:c.config.desenho,protegido:"",preco:r.preco,qt:c.config.qt,revisao:r.revisao,item_led:r.led?.item_id});
      bases.set(m.id,assinatura(m)); S.limpaHistorico(); S.render(); tabsTxt=""; desenhaTabs();
      d.close();
    }));
    await tarefa(()=>comparar(false));
  }
  async function compararGravado(id,r) {
    const anterior=await pede("item",{id,comparar_3d:true});
    return compararLinhas(anterior,r);
  }
  const liquido=v=>ausente(v)?"—":Number(v).toLocaleString("pt-PT",{minimumFractionDigits:2,maximumFractionDigits:4})+" €";
  const rotuloLinha=l=>l?[l.cod||l.nome||l.tipo,refDescrita(l),l.c&&l.l?l.c+" × "+l.l:"",l.un].filter(Boolean).join(" · "):"";
  const detalheOperacoes=l=>JSON.stringify((l.detalhe_ops?.length?l.detalhe_ops:l.ops_ativas||[]).map(x=>JSON.stringify(x)).sort());
  const assinaturaLinha=l=>l?JSON.stringify([l.ref,l.c,l.l,l.e,l.mat,l.nome,l.preco,l.custo,l.total_unidades??l.qt,l.minutos,l.cnc_min,l.maquina,l.orlas,detalheOperacoes(l)]):"";
  // Custo zero não é tudo igual: dizer o que falta (referência, preço) e o que é um zero registado.
  const ausente=v=>v==null || (typeof v==="string" && !v.trim());
  const material=l=>["PECA","FERRAGEM","ACESSORIO"].includes(l.tipo) && !/^OPERACAO/.test(l.cod||"");
  function motivoPreco(l) {
    if(!material(l)) return "";
    if(!l.ref) return "referência em falta";
    if(ausente(l.preco)) return "preço em falta (não há preço líquido nesta linha)";
    if(Number(l.preco)===0) return "preço líquido registado a "+eur(0)+" · confirmar se é mesmo sem custo";
    if(!Number.isFinite(Number(l.preco)) || Number(l.preco)<0) return "preço líquido inválido";
    return "";
  }
  function motivoSemCusto(l) {
    if(!l) return "";
    const preco=motivoPreco(l);
    if(l.custo>0) return preco ? preco+" · custo calculado "+eur(l.custo) : "";
    if(/^OPERACAO/.test(l.tipo||""))
      return !(l.minutos>0)&&!(l.cnc_min>0) ? "sem custo · operação sem minutos" : "sem custo · confirmar o custo/hora da máquina "+(l.maquina||"(sem máquina)");
    if(preco) return (ausente(l.custo)?"custo por calcular":"sem custo")+" · "+preco;
    if(ausente(l.custo)) return "custo por calcular";
    if(l.custo<0) return "custo negativo · rever o cálculo";
    const q=l.total_unidades??l.qt;
    if(!ausente(q) && Number(q)===0) return "sem custo · quantidade zero";
    return "sem custo · custo zero apesar de ter preço e quantidade · rever o cálculo";
  }
  // A peça de origem em linguagem de quem orçamenta: nome da composta, medidas e qual das repetidas.
  function origemLegivel(l,linhas) {
    const pai=l?.pai && (linhas||[]).find(x=>x.k===l.pai);
    if(!pai) return l?.composta||"";
    const nome=x=>x.cod||x.nome;
    const iguais=linhas.filter(x=>x.tipo===pai.tipo && nome(x)===nome(pai));
    return ["Peça "+(pai.nome||pai.cod),pai.c&&pai.l?pai.c+" × "+pai.l+" mm":"",
      iguais.length>1?"n.º "+(iguais.indexOf(pai)+1)+" de "+iguais.length:""].filter(Boolean).join(" · ");
  }
  function paresCusteio(anterior,depois) {
    // Uma chave da base identifica a linha gravada, não a posição no desenho.
    const detalhe=l=>!["PECA_COMPOSTA","DIVISAO_INDEPENDENTE","SEPARADOR"].includes(l.tipo);
    const aa=anterior.linhas.filter(detalhe), bb=depois.linhas.filter(detalhe);
    const unicas=(ls,campo)=>{
      const mapa=new Map();
      for(const l of ls) if(l[campo]) mapa.set(l[campo],mapa.has(l[campo])?null:l);
      return mapa;
    };
    const gravadas=unicas(aa,"origem_3d"), simuladas=unicas(bb,"k");
    const retiradas=new Set(anterior.excluidas_3d||[]);
    const pares=[], usadas=new Set(), antigas=[];
    const identidade=l=>[l.tipo,l.composta,l.prioridade,l.cod||l.vs||l.nome,l.un];
    for(const a of aa) {
      if(!a.origem_3d) {
        if(anterior.excluidas_3d) pares.push([a,null]);
        else antigas.push(a);
        continue;
      }
      const b=simuladas.get(a.origem_3d);
      const repetida=gravadas.get(a.origem_3d)===null || b===null;
      if(!repetida && b && !retiradas.has(b.k) && JSON.stringify(identidade(a))===JSON.stringify(identidade(b))) {
        usadas.add(b);
        pares.push([a,b]);
      } else pares.push([a,null,repetida]);
    }
    // Sem origem estável, só comparar dentro da mesma composição e medidas.
    const grupos=new Map();
    for(const [lado,ls] of [antigas,bb].entries()) {
      const pais=unicas(lado?depois.linhas:anterior.linhas,"k");
      for(const l of ls) {
        if(lado && usadas.has(l)) continue;
        if(lado && (retiradas.has(l.k) || gravadas.has(l.k))) {
          pares.push([null,l,gravadas.get(l.k)===null || simuladas.get(l.k)===null]);
          continue;
        }
        const pai=pais.get(l.pai);
        const chave=JSON.stringify([...identidade(l),l.c,l.l,l.e,pai?.cod,pai?.c,pai?.l,pai?.e]);
        if(!grupos.has(chave)) grupos.set(chave,[[],[]]);
        grupos.get(chave)[lado].push(l);
      }
    }
    for(const [as,bs] of grupos.values()) {
      // Cancelar repetições idênticas antes de procurar diferenças, sem depender da ordem.
      const sobram=[];
      for(const a of as) {
        const sig=assinaturaLinha(a), i=bs.findIndex(b=>assinaturaLinha(b)===sig);
        if(i>=0) pares.push([a,bs.splice(i,1)[0],false,true]);
        else sobram.push(a);
      }
      const livres=[];
      for(const a of sobram) {
        const i=bs.findIndex(b=>b.ref===a.ref);
        if(i>=0 && sobram.filter(x=>x.ref===a.ref).length===1 && bs.filter(x=>x.ref===a.ref).length===1)
          pares.push([a,bs.splice(i,1)[0],false,true]);
        else livres.push(a);
      }
      if(livres.length===1 && bs.length===1 && (livres[0].cod || livres[0].vs)) {
        pares.push([livres[0],bs[0],false,true]);
        continue;
      }
      const ambiguo=!!(livres.length && bs.length);
      for(const a of livres) pares.push([a,null,ambiguo]);
      for(const b of bs) pares.push([null,b,ambiguo]);
    }
    return pares;
  }
  function conferirUnioes(linhas,origem) {
    const faltas=new Map();
    for(const l of linhas) {
      if(l.vs!=="FERRAGEM_UNIOES" && l.cod!=="SISTEMAS_UNIAO") continue;
      if(l.ref && l.preco>0) continue;
      const tipo=l.prioridade===2?"P2 · Parafusos":l.prioridade===1?"P1 · Cavilhas":"Uniões · prioridade por confirmar";
      const chave=tipo+(l.ref?" · "+refDescrita(l)+" · "+motivoPreco(l):" sem referência");
      const total=faltas.get(chave)||{q:0,n:0};
      total.q+=Number(l.total_unidades??l.qt??0);total.n++;
      faltas.set(chave,total);
    }
    return [...faltas].map(([k,t])=>origem+" · "+k+" · "+t.q+" un. em "+t.n+(t.n===1?" linha":" linhas")+" · reveja Ferragens → Uniões no ValueSet.");
  }
  function compararLinhas(anterior,r,pares=paresCusteio(anterior,r)) {
    const avisos=conferirUnioes(anterior.linhas,"Gravado");
    if(anterior.sem_origens_3d) avisos.unshift("Desenho sem ligações seguras às linhas. Comparação por composição, prioridade e medidas, só para conferência.");
    if(ausente(anterior.item.preco) || ausente(r.preco))
      avisos.push("Preço unitário em falta · "+(ausente(anterior.item.preco)?"no Martelo":"na simulação"));
    else if(Math.abs(anterior.item.preco-r.preco)>=0.005)
      avisos.push("Preço no Martelo "+eur(anterior.item.preco)+" → simulado "+eur(r.preco));
    const retiradas=new Set(anterior.excluidas_3d||[]);
    for(const [a,b,ambiguo,inferido] of pares) {
      const dif=[];
      if(!a||!b) {
        const l=a||b;
        dif.push((a?"só no custeio gravado":"só na simulação 3D")+" · "+(l.total_unidades??l.qt??"—")+" "+(l.un||"")+" · "+(motivoSemCusto(l)||eur(l.custo)));
        if(ambiguo && material(l) && !ausente(l.preco)) dif.push("preço líquido "+liquido(l.preco));
        if(!a && retiradas.has(b.k)) dif.push("retirada à mão do custeio depois de gravado o desenho · a conferência não a repõe");
        if(a && a.mao?.length) dif.push("alterada à mão no custeio ("+a.mao.join(", ")+")");
        if(a && !a.origem_3d && anterior.excluidas_3d) dif.push("sem origem no desenho gravado · pode ter sido acrescentada à mão");
      }
      else {
        if((a.ref??null)!==(b.ref??null))
          dif.push((inferido?"possível mudança de referência":"mudança de referência")+" "+(refDescrita(a)||"sem referência")+" → "+(refDescrita(b)||"sem referência"));
        for(const [nome,x,y,fmt] of [
          ["comprimento",a.c,b.c,String],["largura",a.l,b.l,String],["espessura",a.e,b.e,String],
          ["quantidade",a.total_unidades??a.qt,b.total_unidades??b.qt,String],
          ["preço líquido",a.preco,b.preco,liquido],["custo",a.custo,b.custo,eur],
          ["min manuais",a.minutos,b.minutos,String],["min CNC",a.cnc_min,b.cnc_min,String],
          ["máquina",a.maquina,b.maquina,String],["material",a.mat,b.mat,String]]) {
          if((x??null)!==(y??null)) dif.push(nome+" "+(x==null?"—":fmt(x))+" → "+(y==null?"—":fmt(y)));
        }
        if(JSON.stringify(a.orlas)!==JSON.stringify(b.orlas)) {
          const resumo=l=>l.orlas?[l.orlas.codigo,...l.orlas.bandas.map(t=>[t.ref,t.ml+" m",ausente(t.custo)?"por calcular":eur(t.custo)].join(" "))].join(" · "):"—";
          dif.push("orlas "+resumo(a)+" → "+resumo(b));
        }
        if(detalheOperacoes(a)!==detalheOperacoes(b)) dif.push("operações ou parâmetros alterados · "+
          ((a.ops_ativas||[]).join(", ")||"—")+" → "+((b.ops_ativas||[]).join(", ")||"—"));
        const gravado=motivoSemCusto(a), simulado=motivoSemCusto(b);
        if(gravado && gravado===simulado) dif.push("gravado e simulado · "+gravado);
        else {
          if(gravado) dif.push("gravado · "+gravado);
          if(simulado) dif.push("simulado · "+simulado);
        }
        if(dif.length && a.mao?.length) dif.push("alterada à mão no custeio ("+a.mao.join(", ")+") · conferir antes de aceitar qualquer alteração");
      }
      if(dif.length) {
        const l=a||b;
        const contexto=[ambiguo?"Correspondência ambígua · só para conferência":inferido?"Correspondência provável · só para conferência":"",origemLegivel(l,a?anterior.linhas:r.linhas),l.prioridade?"P"+l.prioridade:"",rotuloLinha(l)].filter(Boolean);
        if(!l.ref && ["PECA","FERRAGEM","ACESSORIO"].includes(l.tipo)) dif.push("sem referência");
        avisos.push(contexto.join(" · ")+(a&&b?" · gravado → simulado · ":" · ")+dif.join(", "));
      }
    }
    return avisos;
  }
  // A chave u liga a instância enviada à biblioteca às linhas que ela gerou.
  // Os grupos são transitórios. Nunca ficam no desenho nem no ValueSet.
  function conferirFerragens(c,linhas) {
    if(!c.ferragensPrevistas) return [];
    const grupos=[
      ["dobradica","Dobradiças","FERRAGEM_DOBRADICA",["DOBRADICA","DOBRADICAS"],null],
      ["suporte","Suportes de prateleira","FERRAGEM_SUPORTE_PRATELEIRA",["SUP_PRAT","SUPORTE_PRATELEIRA"],null],
      ["pe","Pés","FERRAGEM_PE_NIVELADOR",["PES","PE_NIVELADOR"],"PES"]
    ];
    // pes soltos enviados pelo desenho (uniao junta a mao numa peca sem «+PES»): contam para os pes previstos
    const soltas=new Set([...(c.config.estrutura||[]),...(c.config.pecas||[])].filter(a=>a.ref && a.u && !a.peca_id).map(a=>a.u));
    const avisos=[];
    for(const [grupo,nome,chave,codigos,tipoMp] of grupos) {
      const previsto=c.ferragensPrevistas.filter(h=>h.grupo===grupo).reduce((n,h)=>n+h.q,0);
      const associadas=linhas.filter(l=>l.tipo!=="PECA_COMPOSTA" && (l.vs===chave || codigos.includes(l.cod) || (tipoMp && soltas.has(l.u) && M.MP[l.ref]?.tipo===tipoMp)));
      if(associadas.some(l=>l.qt==null || !Number.isFinite(+l.qt))) {
        avisos.push(nome+" · quantidade por confirmar no custeio.");
        continue;
      }
      const real=associadas.reduce((n,l)=>n+Number(l.qt),0);
      if(Math.abs(previsto-real)>.0001)
        avisos.push(nome+" por módulo · desenho "+previsto+" / custeio "+real+". Confirme a regra e as quantidades manuais.");
    }
    return avisos;
  }
  function conferirGavetas(c, linhas) {
    const avisos=conferirFerragens(c,linhas), porOrigem=new Map();
    const codigoOrla=x=>String(x??"0000").replace(/[\[\]]/g,"");
    function diferencaOrla(previsto,real) {
      return ["C1","C2","L1","L2"].flatMap((nome,i)=>previsto[i]===real[i]?[]:
        [nome+" "+(previsto[i]??"?")+" → "+(real[i]??"?")]).join(", ");
    }
    for(const l of linhas) {
      if(l.orlas) {
        const nome=rotuloLinha(l)+" · "+l.orlas.codigo;
        if(l.composta && l.orla_variante!=null) {
          const real=codigoOrla(l.orlas.codigo), prevista=codigoOrla(l.orla_variante);
          if(prevista!==real) avisos.push([l.u,l.composta,nome,"biblioteca → custeio",diferencaOrla(prevista,real)].join(" · "));
        }
        if(l.orlas.invalido) avisos.push(nome+" · código de orlas inválido");
        for(const t of l.orlas.bandas) {
          const prefixo=nome+" · orla "+t.esp+" mm · "+(t.ref||"sem referência");
          if(l.orlas.excluida) avisos.push(prefixo+" · excluída do custeio");
          else {
            if(t.previsto==null || t.ml==null || Math.abs(t.previsto-t.ml)>.00051)
              avisos.push(prefixo+" · previsto "+(t.previsto??"—")+" m / custeio "+(t.ml??"—")+" m");
            if(t.previsto>0 && (!t.ref || !(t.custo>0))) avisos.push(prefixo+" · verificar referência e custo");
          }
        }
      }
      if(!porOrigem.has(l.u)) porOrigem.set(l.u,[]);
      porOrigem.get(l.u).push(l);
    }
    for(const perfil of c.perfisPrevistos||[]) {
      const ml=(porOrigem.get(perfil.u)||[]).filter(l=>/^ML/i.test(l.un||"") && l.tipo!=="PECA_COMPOSTA");
      if(ml.length!==1 || !(ml[0].c>0) || ml[0].qt==null)
        avisos.push(perfil.nome+" · confirme no custeio o perfil de "+perfil.comp+" mm.");
      else {
        const real=ml[0].c*ml[0].qt;
        if(Math.abs(real-perfil.comp)>.5)
          avisos.push(perfil.nome+" · desenho "+perfil.comp+" mm / custeio "+real+" mm.");
      }
    }
    for(const alvo of c.orlasPrevistas||[]) {
      const placas=(porOrigem.get(alvo.u)||[]).filter(l=>l.tipo==="PECA");
      if(!placas.length) avisos.push(alvo.cod+" · placa ausente para conferir as orlas");
      else if(placas.length>1) {
        for(const l of placas) if(!l.orla_variante)
          avisos.push(alvo.u+" · "+alvo.cod+" · "+rotuloLinha(l)+" · variante de orla por confirmar");
      }
      else if(placas.length===1 && String(placas[0].orlas?.codigo||"0000").replace(/[\[\]]/g,"")!==alvo.orla)
        avisos.push(rotuloLinha(placas[0])+" · orlas do desenho "+alvo.orla+" / custeio "+(placas[0].orlas?.codigo||"0000"));
    }
    function papel(l) {
      const k=String(l.cod||"").toUpperCase(), vs=String(l.vs||"").toUpperCase();
      if(l.tipo==="PECA") {
        if(/INTERM/.test(k)) return "Frente intermédia";
        if(/^FRENTE_GAVETA/.test(k) || vs==="MATERIAL_FRENTES_GAVETA") return "Frente";
        if(/^LADO_GAVETA/.test(k) || vs==="MATERIAL_LADOS_GAVETA") return "Lateral";
        if(/^TRASEIRA_GAVETA/.test(k) || vs==="MATERIAL_TRASEIRA_GAVETA") return "Traseira";
        if(/^FUNDO_GAVETA/.test(k) || vs==="MATERIAL_FUNDO_GAVETA") return "Fundo";
      }
      if(/CORREDICA/.test(k+" "+vs)) return "Corrediça";
      if(/PUXADOR/.test(k+" "+vs) && l.tipo!=="PECA_COMPOSTA") return "Puxador";
      return "";
    }
    const quantidade=l=>Number(l.total_unidades??l.qt);
    for(const g of c.gavetas||[]) {
      const alerta=msg=>avisos.push(g.nome+" · "+msg);
      if(!g.u) { alerta("sem peça correspondente na biblioteca"); continue; }
      const reais=porOrigem.get(g.u)||[], saldo=new Map();
      function soma(nome,ref,q,sign) {
        const chave=nome+" · "+(ref||"sem referência");
        const s=saldo.get(chave)||[0,0]; s[sign]+=q; saldo.set(chave,s);
      }
      const bandas=new Map();
      function registar(nome,ref,codigo,q,lado) {
        const chave=nome+" · "+ref;
        if(!bandas.has(chave)) bandas.set(chave,[new Map(),new Map()]);
        const mapa=bandas.get(chave)[lado], k=codigoOrla(codigo);
        mapa.set(k,(mapa.get(k)||0)+q);
      }
      for(const f of g.frentes) {
        soma("Frente",f.mat,1,0);
        registar("Frente",f.mat,f.cut?.o,1,0);
        for(const hw of f.hw||[]) {
          const nome=({corredica:"Corrediça",puxador:"Puxador"})[hw.grupo];
          if(nome && hw.q>0) soma(nome,hw.ref,+hw.q,0);
        }
      }
      for(const p of g.caixas) {
        const nome=/Lateral/.test(p.name)?"Lateral":/Costas/.test(p.name)?"Traseira":/Frente/.test(p.name)?"Frente intermédia":"Fundo";
        soma(nome,p.mat,1,0);
        registar(nome,p.mat,p.cut?.o,1,0);
      }
      for(const l of reais) {
        const nome=papel(l);
        if(!nome) continue;
        soma(nome,l.ref,quantidade(l),1);
        if(l.tipo==="PECA" && l.orlas) registar(nome,l.ref,l.orlas.codigo,quantidade(l),1);
        if(!(l.custo>0)) alerta(nome+" · "+(refDescrita(l)||l.cod)+" · "+motivoSemCusto(l));
      }
      for(const [chave,[prev,real]] of bandas) {
        const total=map=>[...map.values()].reduce((a,b)=>a+b,0);
        if(!prev.size || !real.size || total(prev)!==total(real)) continue;
        const texto=map=>[...map].map(([k,n])=>n+" × ["+k+"]").join(", ");
        if([...prev].some(([k,q])=>real.get(k)!==q)) {
          const lados=prev.size===1&&real.size===1?diferencaOrla([...prev.keys()][0],[...real.keys()][0]):"";
          alerta(chave+" · orlas do desenho "+texto(prev)+" / custeio "+texto(real)+(lados?" · "+lados:""));
        }
      }
      for(const [chave,[prev,real]] of saldo) {
        if(!Number.isFinite(real) || Math.abs(prev-real)>0.001)
          alerta(chave+" · desenho "+prev+" / custeio "+(Number.isFinite(real)?real:"indeterminado"));
      }
    }
    // Uma referência pode repetir-se com quantidades diferentes. Conferir cada origem.
    for(const a of [...(c.config.estrutura||[]),...(c.config.pecas||[])]) {
      if(!a.ref || !a.u || a.peca_id || a.comp!=null) continue;
      const ls=(porOrigem.get(a.u)||[]).filter(l=>l.ref===a.ref);
      const total=ls.reduce((s,l)=>s+quantidade(l),0);
      if(!ls.length || !Number.isFinite(total) || Math.abs(total-a.qt)>0.00051 || ls.some(l=>!(l.custo>0)))
        avisos.push([a.ref,M.MP[a.ref]?.d,a.u].filter(Boolean).join(" · ")+" · previsto "+a.qt+" / custeio "+total+" · verificar quantidade e preço");
    }
    for(const op of c.config.operacoes||[]) {
      const ls=(porOrigem.get(op.u)||[]).filter(l=>l.tipo==="OPERACAO_MANUAL");
      const aviso=msg=>avisos.push(op.descricao+" · "+op.u+" · "+msg);
      if(ls.length!==1) { aviso(ls.length?"operação repetida":"operação em falta"); continue; }
      const l=ls[0], previsto=op.qt*op.minutos;
      if(quantidade(l)!==+op.qt || !(l.minutos>0) || Math.abs(l.minutos-previsto)>0.001)
        aviso("previsto "+op.qt+" × "+op.minutos+" min / custeio "+quantidade(l)+" un. · "+(l.minutos??"—")+" min");
      if(l.maquina!==String(op.maquina||"").trim().toUpperCase()) aviso("máquina prevista "+op.maquina+" / custeio "+(l.maquina||"—"));
      if(!(l.custo>0)) aviso("operação "+motivoSemCusto(l));
    }
    return avisos;
  }
  function conferir(m,c,r) {
    const avisos=[...problemas(c,r),...conferirGavetas(c,r.linhas)];
    const motivo=ITENS.find(i=>i.id===m.martelo?.item_id)?.protegido;
    if(motivo) avisos.unshift("Custeio protegido · "+motivo+". A simulação não altera o preço gravado.");
    if(c.config.led_separado) {
      if(!r.led) avisos.push("LED separado sem resultado de custeio");
      else avisos.push(...conferirGavetas({config:c.config.led_separado},r.led.linhas).map(x=>"LED · "+x));
    }
    const linhas=[...r.linhas,...(r.led?.linhas||[])];
    const partes=S.layouts.filter(l=>l.top===m || l.m===m).flatMap(l=>l.L.parts);
    const esperado=new Map();
    function exigir(ref,nome,q) {
      if(!ref || !M.MP[ref]) {avisos.push(nome+" · referência inválida ou em falta");return;}
      if(!esperado.has(ref)) esperado.set(ref,{nome,q:0});
      esperado.get(ref).q+=q;
    }
    const ledSistema=m.luz || sistemaLed(m,partes);
    for(const p of partes) {
      if(p.cut) exigir(p.mat,p.name||p.tipo,1);
      if(p.tipo==="led" && ledSistema) continue;
      for(const hw of p.hw||[]) if(hw.q>0) exigir(hw.ref,hw.n||hw.grupo,hw.q);
    }
    for(const [ref,{nome,q}] of esperado) {
      const ls=linhas.filter(l=>l.ref===ref && ["PECA","FERRAGEM","ACESSORIO"].includes(l.tipo));
      if(!ls.length) avisos.push(nome+" · "+ref+" ausente do custeio");
      else if(ls.every(l=>l.tipo==="PECA" || /^(UND|UN|PC|PÇ|UD)$/i.test(l.un))) {
        const real=ls.reduce((n,l)=>n+Number(l.total_unidades??l.qt),0);
        if(!Number.isFinite(real) || Math.abs(real-q)>0.001)
          avisos.push(nome+" · "+refDescrita(ls[0])+" · desenho "+r1(q)+" / custeio "+(Number.isFinite(real)?r1(real):"indeterminado")+" · conferir peças e extras manuais");
      }
    }
    if(!linhas.length) avisos.push("Sem linhas de custeio");
    if(m.martelo && Math.abs(m.martelo.preco-r.preco)>=0.005)
      avisos.push("Preço gravado "+eur(m.martelo.preco)+" → simulado "+eur(r.preco));
    const led=ITENS.find(i=>i.id===ITENS.find(x=>x.id===m.martelo?.item_id)?.item_led);
    if(led && !r.led) avisos.push("Opção LED gravada sem simulação correspondente");
    if(led && r.led && Math.abs(led.preco-r.led.preco)>=0.005) avisos.push("LED "+eur(led.preco)+" → "+eur(r.led.preco));
    if(!m.martelo) avisos.push("Artigo ainda sem item gravado");
    return [...new Set(avisos)];
  }
  async function proporItem(m) {
    if(m.martelo) return true;
    const livres=semDesenho().filter(i=>i.editavel&&!i.opcao);
    if(!livres.length) return true;
    const pontuar=i=>(String(i.nome).toUpperCase()===m.name.toUpperCase()?4:0)+
      Number(i.H===m.h)+Number(i.L===m.w)+Number(i.P===m.d);
    livres.sort((a,b)=>pontuar(b)-pontuar(a));
    const it=await new Promise(resolve=>{
      const dlg=h("dialog",{style:"padding:22px;border:0;border-radius:12px;max-width:650px"});
      const sel=h("select",{style:"width:100%;margin-bottom:14px"},
        ...livres.map(i=>h("option",{value:i.id},i.nome+" · "+i.item+" · "+[i.H,i.L,i.P].join(" × ")+" mm"+(i.tem_custeio?" · já tem custeio":""))));
      const fim=v=>{dlg.close();dlg.remove();resolve(v);};
      dlg.oncancel=e=>{e.preventDefault();fim(false);};
      dlg.append(h("b",{},"Já existe um item para "+m.name+"?"),
        h("p",{},"Associar mantém o código, tipo e item. Usa as medidas e quantidade do desenho. As escolhas explícitas do desenho têm prioridade."),
        sel,h("div",{class:"row"},
        h("button",{class:"btn primary",onclick:()=>fim(livres.find(i=>i.id===+sel.value))},"Associar ao item"),
        h("button",{class:"btn",onclick:()=>fim(null)},"Criar novo"),
        h("button",{class:"btn",onclick:()=>fim(false)},"Cancelar")));
      document.body.append(dlg);dlg.showModal();
    });
    if(!it) return it!==false;
    m.martelo={item_id:it.id,preco:it.preco,revisao:it.revisao};
    m.name=it.nome;m.vsChaves={...it.vs,...m.vsChaves};
    S.render();return true;
  }
  function vincular(it) {
    if(it.opcao) return null;
    const existente=S.P.modules.find(x=>x.martelo?.item_id===it.id);
    if(existente) return existente;
    if(!it.editavel) return null;
    // item sem desenho: abre só o volume com as medidas do item (sem laterais, teto, fundo e costas); constrói-se a partir daí
    return novoArtigo(it.nome,it.H||2500,it.L||1000,it.P||600,it.qt||1,{
      vsChaves:{...it.vs},
      martelo:{item_id:it.id,preco:it.preco,revisao:it.revisao},
      medidasPorConfirmar:!(it.H&&it.L&&it.P)
    });
  }
  const assinatura=m=>JSON.stringify(m,(k,v)=>["martelo","martelo_preco","pendente3d","texturas3d"].includes(k)?undefined:v);
  const bases=new Map();
  function pendentes() {
    return S.P.modules.filter(m=>!soDesenho(m) && (m.pendente3d || bases.get(m.id)!==assinatura(m)));
  }
  window.estadoFecho3D=()=>bPreco.disabled || document.querySelector("dialog[open]") ? -1 : pendentes().length;
  window.detalhesFecho3D=()=>window.estadoFecho3D()===-1 ? -1 : JSON.stringify({
    bloqueio, artigos:pendentes().map(m=>{
      const it=ITENS.find(i=>i.id===m.martelo?.item_id);
      const nome=[...new Set([it?.codigo,m.name].filter(Boolean))].join(" · ") || "Artigo sem nome";
      return {nome,protegido:!!it?.protegido};
    })
  });
  window.finalizar3D=async gravar=>{
    if(gravar && !await correr(true,true,pendentes())) return;
    if(await guardaJa()) B.fechar();
  };

  function mostraSemDesenho(it) {
    if (it.opcao) return diz("Opção LED · edite no artigo de origem através do botão LED.");
    if(it.editavel) {
      const m=vincular(it);
      escolhe(m.id); guardaJa(); return;
    }
    const corpo = document.querySelector("#modal-body"); corpo.innerHTML = "";
    document.querySelector("#modal-title").textContent = `${it.nome} · item do orçamento sem desenho 3D`;
    corpo.append(h("p", {}, `Este item já está no orçamento (${it.H || "?"} × ${it.L || "?"} × ${it.P || "?"} mm, ${eur(it.preco)}), mas foi feito sem o configurador 3D: não tem desenho para abrir aqui.`),
      h("p", {class: "muted"}, "Pode desenhá-lo de novo no 3D. Fica como um artigo NOVO, com as mesmas medidas; o item antigo continua no orçamento até o remover no Martelo."),
      h("div", {class: "row"}, h("button", {class: "btn primary", onclick: () => { document.querySelector("#modal").close(); const m = novoArtigo(it.nome, it.H || 2500, it.L || 1000, it.P || 600, it.qt || 1, {refaz: it.id}); guardaJa(); escolhe(m.id); }}, "Desenhar de novo no 3D"),
        h("button", {class: "btn ghost", onclick: () => document.querySelector("#modal").close()}, "Fechar")));
    document.querySelector("#modal").showModal();
  }

  // pergunta sim / não numa janela própria (o navegador interno não tem confirm())
  function listaAvisos(titulo,avisos) {
    return h("div",{},h("h3",{style:"overflow-wrap:anywhere"},titulo),
      h("ul",{style:"max-height:52vh;overflow:auto;padding:0 12px 0 20px;line-height:1.55"},
        ...avisos.map(a=>h("li",{style:"margin:5px 0;overflow-wrap:anywhere"},a))));
  }
  function reverAvisos(m,avisos) {
    const d=h("dialog",{style:"width:min(640px,90vw);border:0;border-radius:14px;padding:20px"},
      listaAvisos(m.name+" · simulação",avisos),
      h("button",{class:"btn primary",onclick:()=>d.close()},"Fechar"));
    d.onclose=()=>d.remove();
    document.body.append(d);d.showModal();
  }
  function confirma(texto, sim, nao) {
    return new Promise(ok => {
      const d = h("dialog", {style: "max-width:520px;border:0;border-radius:14px;padding:18px;box-shadow:0 20px 60px #0004"});
      const fecha = v => { d.close(); d.remove(); ok(v); };
      d.append(Array.isArray(texto) ? listaAvisos(texto[0],texto.slice(1)) : h("p", {}, texto), h("div", {class: "row", style: "justify-content:flex-end;gap:8px"},
        h("button", {class: "btn small ghost", onclick: () => fecha(false)}, nao || "Cancelar"), h("button", {class: "btn small primary", onclick: () => fecha(true)}, sim || "Sim")));
      d.oncancel = e => { e.preventDefault(); fecha(false); };
      document.body.append(d); d.showModal();
    });
  }

  function problemas(c,r) {
    return [...new Set([...c.avisos,...(r.avisos || []),...conferirUnioes(r.linhas,"Simulado"),
      ...(r.led ? problemas({avisos:[]},r.led).map(x=>"LED · "+x) : []),
      ...r.linhas.filter(l=>l.vs!=="FERRAGEM_UNIOES" && l.cod!=="SISTEMAS_UNIAO" && ["PECA","FERRAGEM","ACESSORIO"].includes(l.tipo) && !/^OPERACAO/.test(l.cod || "") &&
        (!l.ref || !(l.preco > 0))).map(l=>(l.cod || l.nome) + (!l.ref ? " sem referência" : " · "+motivoPreco(l))),
      ...(!(r.preco > 0) ? ["Preço por confirmar"] : [])])];
  }
  function registaLed(linha, r, qt, criar) {
    linha.led=r.led;
    if (!criar || !r.led) return;
    const it=ITENS.find(x=>x.id===r.led.item_id);
    const detalhe={id:r.led.item_id,nome:"LED "+linha.m.name,qt,preco:r.led.preco,opcao:true};
    if (it) Object.assign(it,detalhe); else ITENS.push(detalhe);
  }
  async function correr(criar, todos, selecao) {
    if(criar && bloqueio) {diz(bloqueio);return false;}
    const um = todos ? null : alvo();
    if (criar && um && ITENS.find(i=>i.id===um.martelo?.item_id)?.protegido) {
      await compararVersao();
      return false;
    }
    if (um && soDesenho(um) && !selecao) return diz(um.name + " é só desenho: não vai para o custeio.");
    const mods = (selecao || (um ? [um] : S.P.modules)).filter(x => !soDesenho(x));
    if (!window.MARTELO_CFG.pronto || bPreco.disabled) return;
    if (!mods.length && (criar || !todos || !semDesenho().length)) return diz("Ainda não há artigos: use «+ Artigo» ou a aba Biblioteca");
    // «Falta alguma coisa?»: lembretes do desenho antes de gravar; não bloqueiam
    if (criar) {
      const fa = S.faltas(mods).map(x => x.text);
      if (fa.length && !await confirma(["Falta alguma coisa?", ...fa], "Continuar mesmo assim", "Voltar")) { diz("Nada gravado: reveja o desenho."); return false; }
    }
    bPreco.disabled = bCriar.disabled = bTodos.disabled = bVoltar.disabled = true;
    const linhas = [];
    for (const m of mods) {
      const linha = {m, avisos: []};
      try {
        if(criar && !await proporItem(m)) {
          linha.ignorada=true;linha.nota="Não gravado";linhas.push(linha);continue;
        }
        const origem=ITENS.find(i=>i.id===m.martelo?.item_id);
        if(criar && origem?.protegido) {
          linha.ignorada=true;
          linha.nota="Custeio protegido · mantido "+eur(origem.preco)+". Para o substituir: separador do artigo › «Rever custeio protegido» › «Refazer custeio pelo desenho».";
          linhas.push(linha); continue;
        }
        const c = configDe(m); linha.avisos = c.avisos;
        // Desenho igual ao gravado: so se mantem se o custeio de hoje der o preco gravado. As regras, o ValueSet ou os
        // precos podem ter mudado sem o desenho mudar; nesse caso segue para a gravacao normal, que mostra a diferenca e pede confirmacao.
        let simFeita=null;
        if(criar && !um && origem?.desenho && !m.pendente3d && bases.get(m.id)===assinatura(m)) {
          simFeita = await pede("cfg_simular", {config:c.config});
          const ledGravado = ITENS.find(x=>x.id===origem.item_led);
          const igual = Math.abs((+origem.preco||0)-simFeita.preco)<0.005 && (!simFeita.led || !ledGravado || Math.abs(ledGravado.preco-simFeita.led.preco)<0.005);
          if(igual) {
            linha.ignorada=true;
            linha.nota="Sem alterações no desenho · mantido "+eur(origem.preco);
            linhas.push(linha); continue;
          }
        }
        const versaoDesenho=assinatura(m);
        if (criar && m.martelo?.item_id && ITENS.find(x=>x.id===m.martelo.item_id)?.revisao !== m.martelo.revisao)
          throw Error("Rascunho de outra revisão. Reabra o desenho gravado ou duplique para um artigo novo.");
        if (criar) {
          const sim = simFeita || await pede("cfg_simular", {config:c.config});
          c.config._previsto = {movel:sim.preco,led:sim.led?.preco};
          if(!sim.composicao || (sim.led && !sim.led.composicao))
            throw Error("Reinicie o Martelo para ativar a conferência do custeio.");
          c.config._composicao = {movel:sim.composicao,led:sim.led?.composicao};
          const avisos = conferir(m,c,sim).filter(a=>!a.startsWith("Preço gravado") && !a.startsWith("Artigo ainda sem"));
          if (!c.config.estrutura?.length && !c.config.modulos?.length && !c.config.pecas?.length &&
              !c.config.operacoes?.length && !Object.keys(c.config.divisores || {}).length)
            throw Error("Artigo sem componentes orçamentáveis. Complete o desenho antes de gravar.");
          const anteriorLed = ITENS.find(x=>x.id===ITENS.find(i=>i.id===m.martelo?.item_id)?.item_led);
          if (sim.led && anteriorLed && Math.abs(anteriorLed.preco-sim.led.preco)>=0.005)
            avisos.unshift("LED por unidade "+eur(anteriorLed.preco)+" → "+eur(sim.led.preco));
          if (m.martelo && Math.abs(m.martelo.preco - sim.preco) >= 0.005)
            avisos.unshift("Preço unitário " + eur(m.martelo.preco) + " → " + eur(sim.preco));
          if (avisos.length && !await confirma([m.name+" · rever antes de gravar",...new Set(avisos)],
              "Confirmar gravação")) {
            linha.ignorada = true; linha.nota="Não gravado"; linha.avisos=avisos; linhas.push(linha); continue;
          }
        }
        if(criar && versaoDesenho!==assinatura(m)) throw Error("Desenho alterado durante a simulação. Volte a verificar.");
        if (criar && m.martelo && m.martelo.item_id) {
          diz(`A atualizar ${m.name}…`);
          const r = await pede("cfg_atualizar", {item_id: m.martelo.item_id, revisao: m.martelo.revisao || "inicial", config: c.config});
          if (r.alterado) {
            if(origem) origem.protegido="Custeio a preservar";
            linha.ignorada=true;
            linha.nota=r.alterado+" Para o substituir: separador do artigo › «Rever custeio protegido» › «Refazer custeio pelo desenho».";
            tabsTxt="";
            linhas.push(linha); continue;
          }
          registaLed(linha, r, c.config.qt, criar);
          linha.preco = r.preco; linha.n = r.linhas.length; linha.avisos = linha.avisos.concat(r.avisos || []);
          linha.semMat = [...new Set(r.linhas.filter(l => (l.tipo === "PECA" || l.tipo === "FERRAGEM") && !l.ref && !/^OPERACAO/.test(l.cod || "")).map(l => l.cod))];
          m.martelo.revisao = r.revisao; m.martelo.preco = r.preco; const it = ITENS.find(x => x.id === m.martelo.item_id); if (it) Object.assign(it,{desenho:c.config.desenho,protegido:"",preco:r.preco,qt:c.config.qt,revisao:r.revisao,item_led:r.led?.item_id});
          linha.nota = "atualizado (item " + m.martelo.item_id + ")"; assentaDescricao(m);
        } else {
          diz(`${criar ? "A criar" : "A calcular"} ${m.name}…`);
          const r = await pede(criar ? "cfg_criar" : "cfg_simular", {config: c.config});
          if(!criar && versaoDesenho!==assinatura(m)) throw Error("Desenho alterado. Repita a verificação.");
          registaLed(linha, r, c.config.qt, criar);
          linha.preco = r.preco; linha.custo = r.custo; linha.n = r.linhas.length; linha.avisos = linha.avisos.concat(r.avisos || []);
          linha.semMat = [...new Set(r.linhas.filter(l => (l.tipo === "PECA" || l.tipo === "FERRAGEM") && !l.ref && !/^OPERACAO/.test(l.cod || "")).map(l => l.cod))];
          if (criar) { assentaDescricao(m); m.martelo = {item_id: r.item_id, preco: r.preco, revisao:r.revisao}; ITENS.push({id: r.item_id, desenho:c.config.desenho, revisao:r.revisao, item_led:r.led?.item_id, nome: m.name, H: m.h, L: m.w, P: m.d, qt: m.qty, preco: r.preco}); linha.nota = "criado (item " + r.item_id + ")" + (r.desenho_guardado === false ? " · desenho não guardado (falta a migração)" : ""); }
          else {
            m.martelo_preco = r.preco; linha.detalhe = r.linhas; linha.avisos = conferir(m,c,r);
            if(todos && m.martelo?.item_id) {
              linha.avisos.push(...await compararGravado(m.martelo.item_id,r));
              const led=ITENS.find(i=>i.id===m.martelo.item_id)?.item_led;
              if(led && r.led) linha.avisos.push(...(await compararGravado(led,r.led)).map(a=>"LED · "+a));
              linha.avisos=[...new Set(linha.avisos)];
            }
          }
        }
      } catch (e) { linha.erro = e.message; }
      linhas.push(linha);
    }
    bPreco.disabled = bVoltar.disabled = false; bCriar.disabled = bTodos.disabled = !!bloqueio; // (o «Criar» ficava apagado depois de pedir o preço)
    if (criar && linhas.some(l=>!l.erro && !l.ignorada)) S.limpaHistorico();
    tabsTxt = ""; desenhaTabs(); precoAtivo(); if (S.renderLeft) S.renderLeft();
    if(!criar && todos) for(const it of semDesenho().filter(x=>!x.opcao)) {
      linhas.push({m:{name:it.nome,h:it.H||"—",w:it.L||"—",d:it.P||"—",qty:it.qt},ignorada:true,
        avisos:["Sem desenho 3D · não conferido · gravado "+eur(it.preco)]});
    }
    const ok=linhas.every(l=>!l.erro&&!l.ignorada);
    if(criar) for(const l of linhas) if(!l.erro&&!l.ignorada) {
      bases.set(l.m.id,assinatura(l.m));delete l.m.pendente3d;
    }
    if(criar && !selecao) await guardaJa();
    if(!selecao || !ok) mostrar(linhas, criar);
    return ok;
  }
  function mostrar(linhas, criou) {
    const opcionais = linhas.reduce((s,l)=>s+(l.led?.preco || 0)*(l.m.qty || 1),0);
    const parcial = linhas.some(l=>l.erro || l.ignorada);
    const total = linhas.reduce((s, l) => s + (l.preco || 0) * (l.m.qty || 1), 0);
    const semGravacao=criou && linhas.every(l=>l.ignorada && !l.erro);
    diz(semGravacao ? "Nenhum item atualizado. Custeio mantido." : `${parcial ? "Resultado parcial" : criou ? "Gravado" : "Preço do Martelo"}: ${eur(total)}`);
    const corpo = document.querySelector("#modal-body"); corpo.innerHTML = "";
    document.querySelector("#modal-title").textContent = (semGravacao ? "Custeio mantido" : parcial ? "Resultado parcial" : criou ? "Gravado no Martelo" : "Preço do Martelo") + " · " + CODIGO;
    const t = h("table", {class: "mt-t"}, h("tr", {}, h("th", {}, "Artigo"), h("th", {}, "A × L × P"), h("th", {class: "so-interno"}, "Linhas"), h("th", {class: "n"}, "Preço unit."), h("th", {}, "Notas")));
    linhas.forEach(l => t.append(h("tr", {},
      h("td", {}, h("b", {}, l.m.name), l.m.qty > 1 ? ` × ${l.m.qty}` : ""), h("td", {}, `${l.m.h} × ${l.m.w} × ${l.m.d}`), h("td", {class: "so-interno"}, l.n || ""),
      h("td", {class: "n"}, l.erro || l.ignorada ? "—" : eur(l.preco)),
      h("td", {}, l.led ? h("div",{},"+ LED separado "+eur(l.led.preco)+"/un") : null, l.erro ? h("div", {class: "mt-er"}, "Não deu: " + l.erro) : null, l.nota ? h("div", {class: "mt-ok"}, l.nota) : null,
        (l.semMat || []).length ? h("div", {class: "mt-av"}, "Sem material no ValueSet: " + l.semMat.join(", ")) : null,
        ...l.avisos.map(a => h("div", {class: "mt-av"}, a))))));
    corpo.append(h("p", {class: "muted"}, semGravacao ? "Nenhum item atualizado. Os preços gravados foram mantidos." : parcial ? "Verifique os artigos não concluídos antes de usar este subtotal." : criou ? "Ficaram como itens normais no orçamento. Pode continuar no custeio do Martelo." : "É o preço do custeio verdadeiro, com os materiais do orçamento. Nada foi gravado."),
      t, ...(opcionais ? [h("p",{},"Opções LED em separado: " + eur(opcionais) + " · Com LED: " + eur(total+opcionais))] : []), h("p", {}, h("b", {}, semGravacao ? "" : (parcial ? "Subtotal dos concluídos: " : "Total dos desenhos: ") + eur(total))));
    for (const l of linhas) if (l.detalhe) {
      const det=h("details",{class:"so-interno"},h("summary",{},l.m.name+" · linhas do custeio do Martelo"));
      const tab=h("table",{class:"mt-t"},h("tr",{},...["Linha","Referência e descrição","Qt.","Un.","Custo"].map(v=>h("th",{},v))));
      for (const x of l.detalhe) tab.append(h("tr",{}, ...[x.nome || x.cod,refDescrita(x),x.qt ?? "",x.un || "",eur(x.custo)].map(v=>h("td",{},String(v)))));
      det.append(tab); corpo.append(det);
      if (l.led) {
        const luz=h("details",{class:"so-interno"},h("summary",{},"Opção LED · "+l.m.name));
        for (const x of l.led.linhas) luz.append(h("p",{},[x.nome,refDescrita(x),x.qt,x.un,eur(x.custo)].join(" ")));
        corpo.append(luz);
      }
    }
    S.ui.modalFn=null;
    document.querySelector("#modal").showModal();
  }

  // ---------- rascunho (fica neste computador, por orçamento) ----------
  let libTxt = "", edicaoLocal=0;
  function guardaJa() {
    clearTimeout(gT); if (!B) return;
    if (!window.MARTELO_CFG.pronto) return;
    for(const m of pendentes()) m.pendente3d=true;
    const dados = {projeto: {...S.P,modules:S.P.modules.map(comTexturas)}}, lt = JSON.stringify(S.lib || []);
    if (lt !== libTxt) { dados.biblioteca = S.lib || []; } // os modelos gravados ficam num ficheiro deste computador
    return pede("cfg_guardar", dados).then(()=>{ if (dados.biblioteca) libTxt=lt; return true; }).catch(e => { gravar3d.textContent="Por gravar · Tentar de novo"; diz("Rascunho por guardar: " + e.message); return false; });
  }
  window.guardaJa = guardaJa;
  window.SIM_ON_SAVE = () => { ++edicaoLocal; gravar3d.textContent="Gravar dados e 3D"; ++pN; elDet.querySelector("#mt-rever")?.remove(); elPreco.classList.add("velho"); clearTimeout(gT); gT = setTimeout(guardaJa, 900); desenhaTabs(); clearTimeout(pT); pT = setTimeout(precoAtivo, 1500); };

  // ---------- barra de baixo: o preço do Martelo, sempre atualizado ----------
  document.head.append(h("style", {html: `.price .tot,.price #price-parts{display:none!important}
#mt-det{display:flex;gap:18px;flex:1;min-width:0;overflow:hidden;white-space:nowrap}#mt-det div{line-height:1.25}#mt-det small{display:block;opacity:.7;font-size:11px}#mt-det b{font-size:14px}
#mt-preco{margin-left:auto;text-align:right;line-height:1.2}#mt-preco small{display:block;opacity:.75}#mt-preco b{font-size:24px}#mt-preco.velho b{opacity:.45}`}));
  const elPreco = h("div", {id: "mt-preco"}, h("small", {}, "Preço do Martelo"), h("b", {}, "—"));
  const elDet = h("div", {id: "mt-det"});
  document.querySelector(".price #cost-btn").before(elDet, elPreco);
  // detalhe do preço do item: custo, margem e de onde vem o custo (tudo do custeio do Martelo)
  function compararCortes(itens,linhas){
    if(linhas.some(l=>!(l.c>0 && l.l>0))) return "Conferir medidas";
    const saldo=new Map();
    function contar(c,l,q){
      const k=[Math.round(c),Math.round(l)].sort((a,b)=>a-b).join("×");
      saldo.set(k,(saldo.get(k)||0)+q);
    }
    for(const {p} of itens) contar(p.cut.L,p.cut.W,1);
    for(const l of linhas) contar(l.c,l.l,-Number(l.total_unidades??l.qt));
    return [...saldo.values()].some(n=>n!==0)?"Medidas diferentes":"Medidas iguais";
  }
  function abrirConferencia(m,r){
    const grupos=new Map(), partes=S.layouts.filter(l=>l.top===m || l.m===m).flatMap(l=>l.L.parts);
    const led=m.luz || sistemaLed(m,partes);
    function grupo(ref,peca){
      const k=JSON.stringify([ref||"",peca]);
      if(!grupos.has(k)) grupos.set(k,{ref,peca,itens:[],linhas:[]});
      return grupos.get(k);
    }
    for(const p of partes){
      if(p.cut) grupo(p.mat,true).itens.push({p,n:p.name,q:1});
      if(p.tipo==="led" && led) continue;
      for(const f of p.hw||[]) if(f.q>0) grupo(f.ref,false).itens.push({p,n:f.n||f.grupo,q:+f.q,perfil:f.grupo==="rodape_pvc"});
    }
    for(const l of [...r.linhas,...(r.led?.linhas||[])])
      if(["PECA","FERRAGEM","ACESSORIO"].includes(l.tipo)) grupo(l.ref,l.tipo==="PECA").linhas.push(l);
    const dlg=h("dialog",{"aria-label":"Conferir peças",style:"width:min(900px,95vw);max-height:86vh;overflow:auto;padding:20px;border:0;border-radius:12px"});
    const tabela=h("table",{style:"width:100%;text-align:left;border-spacing:10px 8px"},
      h("thead",{},h("tr",{},...["Referência / peças","3D","Simulação","Conferência"].map(n=>h("th",{},n)))));
    const corpo=h("tbody",{});tabela.append(corpo);
    const fmt=v=>v.toLocaleString("pt-PT",{maximumFractionDigits:3});
    for(const {ref,peca,itens,linhas} of grupos.values()){
      const perfil=itens.length>0 && itens.every(x=>x.perfil && x.p.comprimento>0);
      const q=itens.reduce((s,x)=>s+(perfil?x.p.comprimento/1000:x.q),0);
      const un=perfil?linhas.every(l=>/^ML/i.test(l.un) && l.c>0 && l.qt!=null):
        peca || linhas.every(l=>/^(UND|UN|PC|PÇ|UD)$/i.test(l.un));
      const real=linhas.reduce((s,l)=>s+(perfil?l.c*l.qt/1000:Number(l.total_unidades??l.qt)),0);
      const estado=!ref?"Sem referência":!itens.length?"Só na simulação":!linhas.length?"Só no desenho":
        !un || !Number.isFinite(real)?"Conferir unidade":Math.abs(real-q)>(perfil ? .0005 : .001)?(perfil?"Comprimento diferente":"Quantidade diferente"):
        peca?compararCortes(itens,linhas):perfil?"Comprimento igual":"Quantidade igual";
      const valor=v=>fmt(v)+(perfil?" m":"");
      const lista=h("details",{},h("summary",{},(ref||"Sem referência")+" · "+(peca?"Placa":"Ferragem / acessório")+" · "+(M.MP[ref]?.d||itens[0]?.n||"")));
      for(const {p,n,q} of itens){
        const texto=(n||p.name||"Peça")+" × "+fmt(q)+(p.cut?" · "+fmt(+p.cut.L)+" × "+fmt(+p.cut.W)+" mm":"");
        lista.append(p.sel?h("button",{class:"btn small",onclick:()=>{dlg.close();S.sel=p.sel;S.render();}},texto):h("div",{},texto));
      }
      for(const l of linhas) lista.append(h("div",{},"Simulação · "+(l.total_unidades??l.qt??"—")+" "+(peca?"pç":l.un||"")+
        (l.c>0?" · "+fmt(+l.c)+(l.l>0?" × "+fmt(+l.l):"")+" mm":"")));
      corpo.append(h("tr",{},h("td",{},lista),h("td",{},itens.length?valor(q):"—"),
        h("td",{},linhas.length && un && Number.isFinite(real)?valor(real):"—"),h("td",{style:["Quantidade igual","Medidas iguais","Comprimento igual"].includes(estado)?"":"color:#962a1a"},estado)));
    }
    dlg.append(h("button",{class:"btn small",onclick:()=>dlg.close()},"Fechar"),h("h3",{},m.name+" · Conferir peças"),
      h("p",{},"Quantidades por referência e unidade de artigo. Abra uma linha para selecionar a peça no desenho. Inclui LED simulado. As linhas manuais gravadas ficam fora desta vista."),tabela);
    dlg.onclose=()=>dlg.remove();document.body.append(dlg);dlg.showModal();
  }
  function poeDetalhe(m, r) {
    elDet.innerHTML = ""; if (!r) return;
    elDet.append(h("button",{class:"btn small so-interno",style:"flex-shrink:0",title:"Compara as peças e ferragens do desenho com a simulação do custeio",onclick:()=>abrirConferencia(m,r)},"Conferir peças"));
    const soma = tipos => r.linhas.filter(l => tipos.includes(l.tipo)).reduce((s, l) => s + (l.custo || 0), 0);
    const pecas = soma(["PECA"]), ferr = soma(["FERRAGEM", "ACESSORIO"]), outros = Math.max(0, (r.custo || 0) - pecas - ferr), marg = (r.preco || 0) - (r.custo || 0);
    const q = m.qty || 1, cel = (rot, val, tit, cls = "so-interno") => h("div", {title: tit || "", class: cls}, h("small", {}, rot), h("b", {}, val));
    elDet.append(...[cel("Peças", eur(pecas), "Custo das linhas de peça no custeio (placa, orlas e o que a peça leva)"), cel("Ferragens", eur(ferr), "Custo das linhas de ferragem e acessórios"),
      outros > 0.005 ? cel("Outros", eur(outros), "Operações, mão de obra e outras linhas") : null,
      cel("Custo", eur(r.custo), "Custo produzido do item"), cel(`Margens (${r.custo ? Math.round(marg / r.custo * 100) : 0} %)`, eur(marg), "Preço menos custo: margens e custos administrativos do orçamento"),
      cel("Linhas", String(r.linhas.length), "Linhas de custeio que o item vai ter"),
      q > 1 ? cel(`Total × ${q}`, eur((r.preco || 0) * q), "Preço unitário vezes a quantidade", "") : null].filter(Boolean));
  }
  { const lb = document.querySelector(".price .lbl b"); if (lb) lb.textContent = "Preço do custeio do Martelo"; }
  let pT = null, pN = 0;
  function poePreco(rotulo, valor, velho) { elPreco.firstChild.textContent = rotulo; elPreco.lastChild.textContent = valor == null ? "—" : eur(valor); elPreco.classList.toggle("velho", !!velho); }
  async function precoAtivo(alvo) {
    if (!B) return;
    const escolhido = S.sel && S.P.modules.find(x => x.id === S.sel.mod || (S.Model.findMod(S.P, S.sel.mod) || {top: {}}).top.id === x.id);
    const m = S.P.modules.find(x=>x===alvo) || artigoDe(ativo) || escolhido || (S.P.modules.length === 1 ? S.P.modules[0] : null), n = ++pN;
    if (!m) { // «Todos» sem nenhum artigo escolhido: a soma do que já se sabe
      const tot = ITENS.reduce((s,it)=>s+(it.preco || 0)*(it.qt || 1),0);
      const falta = pendentes().length;
      elDet.innerHTML = ""; elDet.append(h("div", {}, h("small", {}, "Itens"), h("b", {}, String(S.P.modules.length + semDesenho().length))));
      if (falta) elDet.append(h("div", {id: "mt-falta", title: "Artigos novos ou alterados desde a última gravação: o total gravado ainda não os conta. Use «Preço de todos» para ver o total de hoje ou «Criar / atualizar todos» para gravar."},
        h("small", {}, "Total desatualizado"), h("b", {style: "color:#ffd28a"}, falta === 1 ? "há 1 artigo por atualizar" : `há ${falta} artigos por atualizar`)));
      return poePreco("Total gravado · inclui opções LED" + (falta ? " · por atualizar" : ""), tot, !!falta);
    }
    elDet.replaceChildren();
    if (soDesenho(m)) return poePreco(`${m.name} · só desenho, fora do custeio`, null, false);
    poePreco(`${m.name} · a calcular…`, m.martelo_preco || (m.martelo && m.martelo.preco), true);
    try {
      const c = configDe(m);
      const r = await pede("cfg_simular", {config: c.config});
      const pendentes = conferir(m,c,r);
      if (n !== pN) return; // entretanto houve outra alteração
      m.martelo_preco = r.preco; poeDetalhe(m, r); if (S.renderLeft) S.renderLeft();
      if (r.led) {
        const ledId=ITENS.find(i=>i.id===m.martelo?.item_id)?.item_led;
        const anterior=ITENS.find(i=>i.id===ledId)?.preco;
        const diferenca=anterior!=null && Math.abs(anterior-r.led.preco)>=0.005;
        elDet.append(h("div",{},h("small",{},diferenca ? "LED gravado "+eur(anterior) : "LED separado / un"),h("b",{},eur(r.led.preco))));
      }
      if(pendentes.length) elDet.prepend(h("button",{class:"btn small so-interno",id:"mt-rever",title:"Abre as diferenças entre o desenho e o custeio para rever",
        style:"background:#fff0d6;color:#7e3600;flex-shrink:0",
        onclick:()=>reverAvisos(m,pendentes)},"⚠ Rever ("+pendentes.length+")"));
      const gravado = m.martelo && m.martelo.item_id ? m.martelo.preco : null;
      poePreco(`${m.name} · ${pendentes.length ? "⚠ " + pendentes.length + " por rever · " : ""}Simulação` + (gravado != null && Math.abs(gravado - r.preco) > 0.005 ? ` (no orçamento: ${eur(gravado)} — por atualizar)` : ""), r.preco, false);
      tabsTxt = ""; desenhaTabs();
    } catch (e) { if (n === pN) { poePreco(`${m.name} · sem preço: ${e.message}`, null, true); elDet.innerHTML = ""; } }
  }
  let selAntes = null;
  setInterval(() => { // nomes e medidas mudam no painel: os separadores acompanham; e o preço segue o artigo escolhido no 3D
    desenhaTabs();
    const top = S.sel ? ((S.Model.findMod(S.P, S.sel.mod) || {top: {}}).top.id || null) : null;
    if (top !== selAntes) { selAntes = top; if (!artigoDe(ativo)) precoAtivo(); }
  }, 700);

  // O desenho guarda as escolhas da última gravação. O Martelo pode entretanto
  // ter alterado só uma linha do item, mesmo quando vsChaves já existia vazio.
  function atualizarMateriaisItem(m,it) {
    if(m.martelo.revisao!==it.revisao || (!it.desenho && m.pendente3d)) return;
    const salvo=it.desenho || {};
    const chaves=new Set([...Object.keys(it.vs||{}),...Object.keys(m.vsChaves||{})]);
    // Nos modelos antigos uma escolha geral pode abranger várias linhas.
    for(const [k,ref] of Object.entries(m.vs||{})) {
      if(ref) for(const ch of VSMAP[k]||[]) if(it.vs_ops?.[ch]?.length) chaves.add(ch);
    }
    for(const ch of chaves) {
      if(!ch.startsWith("MATERIAL_")) continue;
      const simples=Object.keys(VSMAP).find(k=>VSMAP[k].includes(ch));
      if(m.pendente3d && (m.vsChaves?.[ch]!==salvo.vsChaves?.[ch] ||
          m.vs?.[simples]!==salvo.vs?.[simples] ||
          JSON.stringify(m.vsLocal?.[ch])!==JSON.stringify(salvo.vsLocal?.[ch]) ||
          JSON.stringify(m.vsGrupos?.[ch])!==JSON.stringify(salvo.vsGrupos?.[ch]))) continue;
      // Quando o item volta ao padrão, a diferença desaparece de it.vs.
      // Só limpar a escolha antiga se a linha ativa confirmar o regresso.
      const ref=it.vs?.[ch] || it.vs_ops?.[ch]?.[0]?.ref;
      if(!ref || !M.MP[ref]) continue;
      const anterior=m.vsChaves?.[ch];
      if(!anterior && simples && m.vs?.[simples]===ref && !it.vs_nomes?.[ch]) continue;
      if(ref===anterior && !(it.protegido && it.vs_nomes?.[ch])) continue;
      if(ref===ORC_VS[ch] && !it.vs?.[ch] && !m.vs?.[simples]) {
        if(m.vsChaves) delete m.vsChaves[ch];
      } else (m.vsChaves ||= {})[ch]=ref;
      if(m.vsLocal) delete m.vsLocal[ch];
      if(m.vsGrupos) delete m.vsGrupos[ch];
    }
  }

  async function iniciar() {
    try {
      const d = await pede("cfg_inicio");
      S.variantesDaVersao(d.versao);
      IDS = d.pecas || {}; CODIGO = d.codigo || ""; bloqueio = d.bloqueio || "";
      if(bloqueio && tag) {tag.textContent+=" · 🔒 Só consulta";tag.title=bloqueio;}
      ITENS = d.itens || []; ORC_VS = d.vs || {}; MODS = d.modulos || []; MAQ = d.maquinas || [];
      for (const it of ITENS) if (ITENS.some(x=>x.item_led===it.id)) it.opcao=true;
      S.view.mats.clear();
      window.MARTELO_CFG.legado=!!d.tem_legado;
      S.lib = Array.isArray(d.biblioteca) ? d.biblioteca : [];
      libTxt = JSON.stringify(Array.isArray(d.biblioteca) ? d.biblioteca : []); // os modelos de fábrica acabados de juntar gravam-se na próxima vez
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
        const m = M.clone(it.desenho); M.migrate({modules: [m]});
        if (P.modules.some(x=>x.id===m.id)) M.reid(m);
        m.martelo = {item_id: it.id, preco: it.preco, revisao: it.revisao};
        const fs = P.modules.map(M.foot); m.x = fs.length ? Math.max(...fs.map(g => g.x + g.w)) + 300 : 0; m.z = 0; m.rot = 0; m.elev = m.elev || 0;
        P.modules.push(m);
      }
      P.modules.forEach(m => { if (m.martelo) { const it = ITENS.find(x => x.id === m.martelo.item_id); if (it) m.martelo.preco = it.preco; } });
      for (let m of P.modules) {
        delete m.martelo_preco;
        const it = ITENS.find(x => x.id === m.martelo?.item_id);
        if (!it) continue;
        if (m.martelo.revisao !== it.revisao && it.desenho) {
          const recuperar = await confirma(m.name + ": a revisão do rascunho difere ou é desconhecida. Abrir o desenho gravado? Cancelar mantém o rascunho para consulta ou duplicação.", "Abrir gravado");
          if (recuperar) {
            const novo = M.migrate({modules:[M.clone(it.desenho)]}).modules[0];
            P.modules[P.modules.indexOf(m)] = Object.assign(novo, {x:m.x,z:m.z,martelo:{item_id:it.id,preco:it.preco,revisao:it.revisao}});
            m=novo;
          } else m.martelo.revisao ||= "desconhecida";
        }
        m.martelo.revisao ||= "inicial";
        if (!m.vsChaves && !it.desenho?.vsChaves) {
          m.vsChaves = Object.fromEntries(Object.entries(it.vs || {}).filter(([ch]) =>
            !Object.keys(m.vs || {}).some(k => VSMAP[k]?.includes(ch))));
        }
        atualizarMateriaisItem(m,it);
        // Uma edição feita no Martelo após gravar o desenho pode manter a mesma Ref LE.
        // Não restaurar a descrição antiga sobre essa edição nem perder um rascunho novo.
        if(it.protegido && it.desenho && !m.pendente3d && m.martelo.revisao===it.revisao) {
          for(const [ch,local] of Object.entries(it.vs_nomes||{})) {
            if(ch.startsWith("MATERIAL_") || !local.ref || !M.MP[local.ref]) continue;
            if(m.vsChaves?.[ch]!==it.desenho.vsChaves?.[ch] ||
               JSON.stringify(m.vsLocal?.[ch])!==JSON.stringify(it.desenho.vsLocal?.[ch])) continue;
            (m.vsChaves ||= {})[ch]=local.ref;
            if(m.vsLocal?.[ch]) delete m.vsLocal[ch];
            if(m.vsGrupos?.[ch]) delete m.vsGrupos[ch];
          }
        }
      }
      ligaRegras({...d,itens:ITENS.map(({id,vs_ops})=>({id,vs_ops}))});
      // roupeiros escritos no «Pedido» que ainda não têm artigo: entram como caixa com as medidas do desenho do cliente
      let primeiro = null;
      for (const a of d.pedido || []) if (!P.modules.some(m => m.pedido === a.u)) {
        const m = novoArtigo(a.n, a.H, a.L, a.P, a.qt, {pedido:a.u});
        if (a.proposta3d) {
          m.proposta3d = a.proposta3d;
          m.duvidas3d = a.duvidas || [];
          const opcao = await modelosIA(a);
          if (opcao) {
            const copia = M.reid(M.clone(opcao.m));
            Object.assign(m, copia, {libId:opcao.id, pedido:a.u, name:a.n, x:m.x, z:0, rot:0,
              w:Math.round(a.L), h:Math.round(a.H), d:Math.round(a.P), qty:a.qt || 1,
              proposta3d:a.proposta3d, duvidas3d:a.duvidas || []});
          }
        }
        primeiro ||= m;
      }
      const dlg = document.querySelector("#helpdlg"); if (dlg && dlg.open) dlg.close();
      diz(`${CODIGO} · ${Object.keys(IDS).length} peças da Biblioteca`);
      if ((d.recuperado || []).length) {
        // o ficheiro deste computador faltava ou estava ilegível: abriu-se a última cópia válida
        const o = d.recuperado.map(x => x === "biblioteca" ? "a biblioteca de modelos" : "o rascunho deste orçamento").join(" e ");
        window.MARTELO_CFG.recuperado = d.recuperado;
        confirma("Não foi possível ler " + o + " neste computador. Foi aberta a última cópia válida: confira o desenho antes de continuar. O custeio e os itens gravados no orçamento não foram alterados.", "Entendi");
      }
      const params=new URLSearchParams(location.search);
      const pedido=ITENS.find(i=>i.id===Number(params.get("item")));
      const destino=pedido && vincular(pedido);
      escolhe(destino?.id || "todos");
      // A primeira apresentação normaliza as medidas das zonas.
      for(const m of P.modules) if(m.martelo && !m.martelo.revisao.startsWith("pedido-")) bases.set(m.id,assinatura(m));
      if(params.get("vs")==="1" && (!pedido || destino)) editor(destino||null);
      window.MARTELO_CFG.pronto = true; if (primeiro || destino) guardaJa(); // (o exportador dos «Desenhos 3D» espera por isto)
    } catch (e) { diz("Sem ligação ao Martelo: " + e.message); }
  }
  new QWebChannel(qt.webChannelTransport, c => { B = c.objects.martelo; B.resposta.connect(resposta); iniciar(); });
})();
