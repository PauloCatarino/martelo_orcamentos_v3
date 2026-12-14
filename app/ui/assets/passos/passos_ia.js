/* Leitura do desenho por IA. O que chega é uma proposta: escolhem-se aqui os
   módulos e os materiais do Martelo mais parecidos e o utilizador confirma. */
'use strict';
const duvidas = a => (a.duv || []).length ? `<div class="q b"><p><b>A confirmar no desenho:</b> ${a.duv.map(esc).join(' · ')}</p><button id="dv" title="Esconder estas dúvidas">Já confirmei</button></div>` : '';

/* para que materiais serve cada coisa escrita no desenho; o primeiro é o exemplo */
const ONDE = {
  interior: ['Interior', ['MATERIAL_LATERAIS', 'MATERIAL_TETOS', 'MATERIAL_FUNDOS', 'MATERIAL_PRATELEIRAS_AMOVIVEIS', 'MATERIAL_LADOS_GAVETA', 'MATERIAL_TRASEIRA_GAVETA', 'MATERIAL_FRENTES_GAVETA', 'MATERIAL_FUNDO_GAVETA', 'MATERIAL_COSTAS', 'MATERIAL_RODAPES']],
  frentes: ['Frentes e remates', ['MATERIAL_PORTAS', 'MATERIAL_LATERAL_ACABAMENTO', 'MATERIAL_REMATES_VERTICAIS', 'MATERIAL_RODATETOS']],
  puxador: ['Puxador', ['FERRAGEM_PUXADOR']], 'dobradiça': ['Dobradiça', ['FERRAGEM_DOBRADICA']], 'corrediça': ['Corrediça', ['FERRAGEM_CORREDICA']]
};
/* maneiras de dizer do cliente, por outras palavras do Martelo */
const GIRIA = [['corrediça', /\bDTC\b/i, 'silver'], ['dobradiça', /\bDTC\b/i, 'blum reta'], ['frentes', /lacad/i, 'B3002']];
const traduz = t => { const g = GIRIA.find(g => g[0] === t.onde && g[1].test(t.texto)); return g ? g[2] : t.texto; };
const simples = t => String(t || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toUpperCase();
const palavras = t => simples(t).split(/[^A-Z0-9]+/).filter(p => p.length > 2 && !/^(COM|PARA|LISO|QUALQUER|NAO|EM|MESMA|MESMO|COR|TIPO)$/.test(p));

/* só conta como parecido o que tem, pelo menos, uma palavra em comum com o pedido */
function parecido(texto, lista) {
  const ps = palavras(texto); let m = null, mp = 0;
  lista.forEach(o => { const n = simples(`${o.nome} ${o.ref}`), p = ps.filter(w => n.includes(w.slice(0, 6))).length; if (p > mp) { m = o; mp = p; } });
  return m;
}
/* primeiro as opções do ValueSet; só depois as Matérias-Primas, na espessura mais próxima */
async function achaMaterial(k, texto) {
  const ops = (D.vs[k] || {ops: []}).ops, o = parecido(texto, ops), esp = (escolha(null, k).esp || (ops[0] || {}).esp) || 19;
  if (o) return o;
  for (const p of palavras(texto)) {
    const mp = await pede('materias', {termo: p, placas: /^MAT/.test(k)}).catch(() => []);
    const m = parecido(texto, mp.sort((x, y) => Math.abs((x.esp || esp) - esp) - Math.abs((y.esp || esp) - esp)));
    if (m) return {...m, op: null};
  }
  return null;
}
async function materialLido(t) {
  const ks = ONDE[t.onde][1].filter(k => D.vs[k]), texto = traduz(t), o = ks.length ? await achaMaterial(ks[0], texto) : null;
  return {...t, texto2: texto, ks, o, ja: o && o.ref === escolha(null, ks[0]).ref};
}

/* módulo da biblioteca com as mesmas portas e o interior mais parecido */
function moduloLido(d) {
  const v = d.varoes + d.varoes_extraiveis, ms = D.modulos.filter(m => m.roupeiro && m.corpos && !m.remates && !m.led && !/CORRER|CANTO/i.test(m.grupo + m.codigo + m.nome) && (m.portas || m.prateleiras || m.gavetas));
  const dist = m => Math.abs(m.portas - d.portas) * 20 + Math.abs(m.gavetas - d.gavetas) * 3 + Math.abs(m.prateleiras - d.prateleiras) + Math.abs(m.varoes - v) * 2 + ((m.corpos > 1) !== d.nicho) * 15;
  return ms.sort((x, y) => dist(x) - dist(y))[0];
}
function artigoLido(r, pags) {
  const a = novoArtigo(null), pag = pags[r.pagina - 1];
  // Só características estruturadas. O desenho original fica no ecrã do pedido.
  a.proposta3d = {divisoes:r.divisoes, led:!!r.led, correr:!!r.de_correr};
  Object.assign(a, {n: r.nome || a.n, qt: Math.max(1, r.quantidade || 1), H: r.altura || a.H, L: r.largura, P: r.profundidade || a.P, duv: [...r.duvidas], s: [r.lado_esquerdo, r.lado_direito].map(l => l === 'vista' ? 'v' : 'p')});
  if (pag) a.des = {f: pag.f, p: pag.pagina};
  if (!r.altura) a.duv.push('A altura não está no desenho'); if (!r.profundidade) a.duv.push('A profundidade não está no desenho');
  [r.lado_esquerdo, r.lado_direito].forEach((l, i) => { if (/não/.test(l)) a.duv.push(`Não se vê o lado ${i ? 'direito' : 'esquerdo'}`); });
  if (r.de_correr) a.duv.push('Parece ser de portas de correr, que ainda não se montam aqui');
  a.led = r.led && !!D.led;
  const ms = r.divisoes.map(d => [d, moduloLido(d)]).filter(x => x[1]);
  if (ms.length) {
    const soma = ms.reduce((s, [d]) => s + (d.largura || 0), 0), usa = soma && soma < (r.largura || 0);
    a.m = ms.map(([d, m]) => ({u: uid(), id: m.id, fx: usa && d.largura || null, hm: null, pm: null}));
    ms.forEach(([d, m], i) => { if (m.portas !== d.portas) a.duv.push(`Módulo ${i + 1}: o desenho tem ${d.portas} portas e a biblioteca não tem igual`); if (d.varoes_extraiveis) a.duv.push(`Módulo ${i + 1}: varão extraível, trocar o varão em «Interior»`); });
  } else if (r.largura) a.m = sugere(r.largura);
  if (r.largura && (r.largura < LIM.L[0] || r.largura > LIM.L[1] || larguras(a).some(w => !(w.w >= 150)))) { a.duv.push(`Largura lida: ${r.largura} mm, confirmar`); a.m = sugere(a.L = Math.max(LIM.L[0], Math.min(LIM.L[1], r.largura))); }
  return a;
}

let aLer = false;
async function lerDesenho() {
  if (aLer) return aviso('Ainda estou a ler o desenho. Pode continuar a trabalhar: a proposta aparece sozinha.');
  const d = $('#dl'), fecha = () => d.close(), topo = t => `<div class="r" style="justify-content:space-between"><h2 style="margin:0">${t}</h2><button id="dx" title="Fechar">Fechar</button></div>`;
  const mostra = h => { d.innerHTML = h; $('#dx').onclick = fecha; };
  let e;
  try { e = await pede('ia_estado'); } catch (x) { return aviso(x.message); }
  if (!d.open) d.showModal();
  const modo = ['local', 'claude'].includes(S.ia) ? S.ia : e.local || !e.chave ? 'local' : 'claude';
  const opcao = (v, t, x) => `<label style="display:block;padding:4px 0" title="Ler desta maneira"><input type="radio" name="im" value="${v}" ${modo === v ? 'checked' : ''}> <b>${t}</b><small style="display:block;margin-left:24px">${x}</small></label>`;
  const cima = `${topo('Ler o desenho com IA')}${opcao('local', 'Neste computador (Ollama)', 'Não precisa de chave e o desenho não sai do PC. Lê medidas e materiais, em 1 a 3 minutos por página. O interior escolhe-se à mão.')}${opcao('claude', 'Claude (chave API)', 'As páginas escolhidas saem para a Anthropic, sem preços nem dados do orçamento. Paga-se pelo uso.')}`;
  const liga = () => $$('[name=im]').forEach(r => r.onchange = () => { S.ia = r.value; guarda(); lerDesenho(); });
  if (modo === 'local' ? !e.local : !e.componente || !e.chave) {
    mostra(cima + (modo === 'local' ? '<p class="ap">Este computador não tem o Ollama a correr com um modelo que leia imagens.</p>' : `
 ${e.componente ? '' : '<p class="ap">O componente de leitura ainda não está instalado neste computador.</p>'}
 ${e.chave ? '' : '<p>Falta a chave. Cria-se em console.anthropic.com e fica guardada só neste computador, no Gestor de Credenciais do Windows.</p><div class="r"><input type="password" id="ch" autocomplete="off" placeholder="sk-ant-…" title="Cole aqui a sua chave" style="flex:1"><button class="p" id="cg" title="Guardar a chave neste computador">Guardar chave</button></div>'}`));
    liga();
    if ($('#cg')) $('#cg').onclick = async () => { const chave = $('#ch').value; $('#ch').value = ''; try { await pede('ia_chave', {chave}); lerDesenho(); } catch (x) { aviso(x.message); } };
    return;
  }
  const todas = []; DES.forEach((f, i) => { for (let p = 0; p < f.paginas; p++) todas.push({...pagDes(f, p), f: i, nome: f.nome}); });
  mostra(`${cima}<h3>Páginas</h3><div style="max-height:34vh;overflow:auto">${todas.map((p, i) => `<label style="display:block;padding:3px 0"><input type="checkbox" data-pg="${i}" ${p.f === S.pag.f && (p.pagina === S.pag.p || modo === 'claude' && DES[p.f].paginas <= 4) ? 'checked' : ''}> ${esc(p.nome)}, página ${p.pagina + 1}</label>`).join('')}</div><p class="mu" id="ie">${modo === 'local' ? `Modelo: ${esc(e.local)}` : ''}</p><button class="p" id="il" title="Ler as páginas escolhidas">Ler páginas</button>`);
  liga();
  $('#il').onclick = async ev => {
    const pags = $$('[data-pg]').filter(c => c.checked).map(c => todas[c.dataset.pg]);
    if (!pags.length) return aviso('Escolha, pelo menos, uma página.');
    ev.target.disabled = true; ev.target.textContent = 'A ler…'; $$('[name=im]').forEach(r => r.disabled = true); diz('A ler o desenho…'); $('#ie').textContent = 'Pode fechar esta caixa e continuar a trabalhar. A proposta aparece quando estiver pronta.'; aLer = true;
    const t0 = Date.now(), conta = setInterval(() => { const s = Math.round((Date.now() - t0) / 1000); ev.target.textContent = `A ler… ${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; }, 1000);
    try { const r = await pede('ia_ler', {modo, paginas: pags.map(({caminho, pagina, rodar}) => ({caminho, pagina, rodar}))}); clearInterval(conta); while (d.open && !$('#il')) await new Promise(k => setTimeout(k, 800)); if (!d.open) d.showModal(); await proposta(r, pags, mostra, topo, fecha); }
    catch (x) { clearInterval(conta); aviso(x.message); ev.target.disabled = false; ev.target.textContent = 'Ler páginas'; $$('[name=im]').forEach(r => r.disabled = false); }
    aLer = false; diz(''); B.acordar();
  };
}

async function proposta(r, pags, mostra, topo, fecha) {
  const semVS = !Object.keys(D.vs).length, mats = []; if (!semVS) for (const t of r.materiais) mats.push(await materialLido(t));
  const jaHa = x => S.a.some(a => simples(a.n).trim() === simples(x.nome).trim());
  const mm = v => v || '<span class="ap">?</span>', div = x => x.divisoes.map(d => [d.portas && `${d.portas} p.`, d.gavetas && `${d.gavetas} gav.`, d.prateleiras && `${d.prateleiras} prat.`, d.varoes + d.varoes_extraiveis && `${d.varoes + d.varoes_extraiveis} varão`, d.nicho && 'nicho'].filter(Boolean).join(', ')).join(' | ');
  mostra(`${topo('O que a IA leu')}<p>Escolha o que quer aproveitar. Tudo se pode corrigir nos passos.</p>
 <table><tr><th></th><th>Artigo</th><th>H × L × P</th><th>Divisões</th></tr>${r.roupeiros.map((x, i) => `<tr><td><input type="checkbox" data-ar="${i}" ${jaHa(x) ? '' : 'checked'} title="Juntar este artigo"></td><td>${esc(x.nome)}${x.quantidade > 1 ? ` (${x.quantidade})` : ''}${jaHa(x) ? '<small class="ap">já existe no orçamento</small>' : ''}</td><td>${mm(x.altura)} × ${mm(x.largura)} × ${mm(x.profundidade)}</td><td>${x.divisoes.length ? esc(div(x)) : 'módulos sugeridos pela largura'}${x.duvidas.length ? `<small class="ap">${x.duvidas.map(esc).join(' · ')}</small>` : ''}</td></tr>`).join('')}</table>
 ${mats.length ? `<h3>Materiais do orçamento</h3><table>${mats.map((m, i) => `<tr><td>${m.o && !m.ja ? `<input type="checkbox" data-mt="${i}" checked title="Usar em todo o orçamento">` : ''}</td><td>${ONDE[m.onde][0]}<small>«${esc(m.texto)}»</small></td><td>${m.o ? `${esc(m.o.nome)}<small>${m.ja ? 'já é o do orçamento' : esc(m.o.ref || '')}</small>` : '<span class="ap">não encontrei igual, escolha em «Materiais do orçamento»</span>'}</td></tr>`).join('')}</table>` : ''}
 ${semVS && r.materiais.length ? `<h3>Materiais do orçamento</h3><p>No desenho está: ${r.materiais.map(t => `${ONDE[t.onde][0].toLowerCase()} «${esc(t.texto)}»`).join(', ')}.</p><div class="q"><p><b>Este orçamento ainda não tem materiais (ValueSet).</b> Escolha o modelo por onde começar; depois procuro nele os que estão no desenho.</p>${D.modelos.length ? `<div class="r"><select id="pm" title="Modelos de ValueSet do Martelo" style="flex:1;min-width:0">${D.modelos.map(m => `<option value="${m.id}">${esc(m.nome)}${m.preferido ? ' (o mais usado com este cliente)' : ''}</option>`).join('')}</select><button id="pv" title="Grava logo no ValueSet do orçamento">Usar este modelo</button></div>` : ''}</div>` : ''}
 ${r.notas.length ? `<h3>Também está escrito</h3><p>${r.notas.map(esc).join('<br>')}</p>` : ''}<div class="r" style="margin-top:14px"><button class="p" id="us" title="Juntar ao orçamento por passos o que está escolhido">Usar o que escolhi</button></div>`);
  if ($('#pv')) $('#pv').onclick = async e => { e.target.disabled = true; try { await usaModelo(+$('#pm').value); await proposta(r, pags, mostra, topo, fecha); } catch (x) { aviso(x.message); e.target.disabled = false; } diz(''); };
  $('#us').onclick = async e => {
    e.target.disabled = true;
    const ms = $$('[data-mt]').filter(c => c.checked).map(c => mats[c.dataset.mt]), quais = $$('[data-ar]').filter(c => c.checked).map(c => +c.dataset.ar);
    for (const m of ms) for (const k of m.ks) { const o = await achaMaterial(k, m.texto2); if (o && o.ref !== escolha(null, k).ref) S.vs[k] = {op: o.op || null, ref: o.ref, nome: o.nome, preco: o.preco, un: o.un}; }
    const n = quais.map(i => { const a = artigoLido(r.roupeiros[i], pags); S.a.push(a); return a; });
    if (r.notas.length) n.forEach(a => a.duv.push(...r.notas));
    fecha(); aviso(`${n.length} artigo${n.length === 1 ? '' : 's'} a partir do desenho. Confirme as medidas.`); tela(); guarda(); calcula();
  };
}
