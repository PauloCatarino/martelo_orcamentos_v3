"""Ensaio autónomo com Qt, sem ligação ao Martelo nem a ficheiros de trabalho."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--enable-unsafe-swiftshader --use-angle=swiftshader"
from PySide6.QtCore import QTimer, QUrl
from PySide6.QtWidgets import QApplication
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile


class Pagina(QWebEnginePage):
    def javaScriptConsoleMessage(self, level, msg, line, source):
        print(line, msg[:300])


app = QApplication([])
perfil = QWebEngineProfile()
page = Pagina(perfil)
pasta = Path(__file__).resolve().parents[1] / "app/ui/assets/configurador"
html = (pasta / "index.html").read_text(encoding="utf-8")
html = html.replace('<script src="qrc:///qtwebchannel/qwebchannel.js"></script>', """
<script>
window.onerror=(msg,url,line,col,error)=>console.log(msg+" "+line+" "+error?.stack); window.qt={}; function QWebChannel(_,cb){
  let responder;
  cb({objects:{martelo:{resposta:{connect(f){responder=f}},dizer(s){console.log(s)},
    pedir(id,acao,dados){
      if(acao==="cfg_atualizar" || acao==="cfg_criar") window.gravouItem=true;
      if(acao==="cfg_guardar" && window.falhaGravar){setTimeout(()=>responder(id,JSON.stringify({erro:"disco cheio (ensaio)"})),0);return;}
      if(acao==="cfg_guardar") window.local3d=JSON.parse(dados);
      if(acao==="cfg_valueset") window.gravadoVS=JSON.parse(dados);
      if(acao==="cfg_transferir" && JSON.parse(dados).artigo)window.transferencia=JSON.parse(dados).artigo;
      if(acao==="cfg_aplicar_precos") window.gravouPrecos=JSON.parse(dados);
      const linhasPreco=["A","B"].map(chave=>({chave,nome:"Placa "+chave,qt:"2",unidade:"M2",medidas:["400","500"],anterior:"4",novo:"5",impacto:chave==="A"?"2.50":"-1"}));
      const ok=acao==="cfg_prever_precos"?{linhas:linhasPreco,protegidas:["FER1 · quantidade manual"],antes:"405.07",depois:"406.25"}:
        acao==="cfg_aplicar_precos"?{preco:406.25,revisao:"r2"}:acao==="cfg_transferir"?window.transferencia:acao==="item"?{item:{preco:405.07},linhas:[]}:acao==="cfg_escolher_vs"?{codigo:"Exemplo",grupos:{MATERIAL_PORTAS:[{p:1,ref:"PLC1",nome:"Branco"},{p:2,ref:"PLC2",nome:"Nogueira H1307"}],FERRAGEM_DOBRADICA:[{p:1,ref:"FER0038"}]},refs:{MATERIAL_PORTAS:"PLC1",FERRAGEM_DOBRADICA:"FER0038"}}:
        acao==="cfg_impacto_valueset"?{token:"previsao",totais:[10,12,15,18],
          alteracoes:[{chave:"MATERIAL_PORTAS",antes:"P1 PLC2",depois:"P1 PLC1 / P2 PLC2"}],
          linhas:[{id:13,artigo:13,nome:"Artigo teste",qt:2,valores:[10,12,15,18]},{id:14,nome:"Manual",qt:1,motivo:"Custeio protegido"}]}:
        acao==="cfg_valueset"?{vs:{MATERIAL_PORTAS:"PLC1",MATERIAL_LATERAIS:"PLC1"},vs_ops:{}}:
        acao==="cfg_textura"?window.amostraReal:acao==="cfg_inicio"?{codigo:"Teste",versao:1,vs:{MATERIAL_LATERAIS:"PLC1",MATERIAL_PORTAS:"PLC2"},
      maquinas:[{codigo:"CNC",nome:"CNC",custo_hora:60},{codigo:"CNC_5_EIXOS",nome:"CNC 5 eixos",custo_hora:60}],pecas:{},
      itens:[{id:13,nome:"RP_01",H:2477,L:1000,P:440,qt:2,editavel:true,vs:{MATERIAL_PORTAS:"PLC1"},
        revisao:"pedido-1",preco:405.07,protegido:"Custeio alterado"},{id:14,nome:"RP_02",editavel:true,preco:0}],biblioteca:[]}:{preco:100,custo:50,linhas:[]};
      if(acao==="cfg_inicio") {
        const desenho=Model.artigo({estrutura:Model.caixa({portas:1}),vsChaves:{}});
        desenho.estrutura[1].mat="PLC1";
        ok.itens.push({id:91,nome:"Teste de materiais",revisao:"r1",editavel:true,
          protegido:"ValueSet alterado",desenho,vs:{MATERIAL_LATERAIS:"PLC2",MATERIAL_PORTAS:"PLC1"}});
        const igual=Model.artigo({estrutura:Model.caixa({portas:1}),vsChaves:{MATERIAL_LATERAIS:"PLC2"}});
        ok.itens.push({id:92,nome:"Teste de herança",revisao:"r1",editavel:true,desenho:igual,
          vs:{},vs_ops:{MATERIAL_LATERAIS:[{p:1,ref:"PLC1"}]}});
        ok.chaves={};
        for(const [tipo,ch] of Object.entries({lateral:"MATERIAL_LATERAIS",portas:"MATERIAL_PORTAS",teto:"MATERIAL_TETOS"}))
          for(const v of Model.T[tipo].vm) ok.chaves[v.cod]=ch;
      }
      setTimeout(()=>responder(id,JSON.stringify({ok})),0);
    }}}});
}
</script>""")
# Apenas no ensaio, permitir passar do pedido sem desenho ao artigo já associado.
script_teste = (pasta / "martelo.js").read_text(encoding="utf-8").replace(
    "ITENS = d.itens || [];", "ITENS = d.itens || []; window.itensTeste=ITENS;window.quadroTeste=quadroComparacao;window.sincronizarTeste=atualizarMateriaisItem;"
    "window.bloqueioTeste=valor=>{bloqueio=valor;tabsTxt='';bCriar.disabled=bTodos.disabled=false;desenhaTabs();};"
    "window.baseTeste=(m,por)=>por===false?bases.delete(m.id):bases.set(m.id,assinatura(m));")
html = html.replace('<script src="martelo.js"></script>', "<script>" + script_teste + "</script>")
html = html.replace('<script src="model.js">', """<script>
Object.assign(window.MATERIAS_PRIMAS,{
 FER0017:{d:"Teste 3",un:"UND",preco:5}, PLC1:{d:"Branco",esp:19,fam:"PLACAS",un:"M2",preco:10},PLC2:{d:"Carvalho",esp:19,fam:"PLACAS",un:"M2",preco:20},
 CAL:{d:"Versaline",un:"ML"}, TRA:{d:"Transformador 24V 60W",un:"UN"},
 SEN:{d:"S41 PIR",un:"UN"}, CAB:{d:"Cabo",un:"UN"},
 FER0038:{d:"SENSOR S41",un:"UND"},FER0122:{d:"TOUCH S15",un:"UND"},FER0121:{d:"TOUCH S3",un:"UND"},
 FER0144:{d:"CALHA VERSALINE",un:"ML"},FER0033:{d:"CABO REDE",un:"UND"},FER0142:{d:"CABO LED",un:"UND"}});
</script><script src="model.js">""")
ensaio = """
(()=>{try {
 const s=window.SIM, c=window.MARTELO_CFG;
 if(!c?.pronto)return "Falha no arranque " + [typeof s,typeof c,document.body.innerText.slice(-350),document.querySelector("#mt-est")?.textContent];
 const faltasReais=s.faltas; s.faltas=()=>[]; // a pergunta «Falta alguma coisa?» (12.16b) tem o seu bloco no fim; aqui não interrompe os outros
 const vinculado=s.P.modules.find(m=>m.martelo?.item_id===13);
 {
   const a=s.P.modules.find(m=>m.martelo?.item_id===91), b=s.P.modules.find(m=>m.martelo?.item_id===92);
   const material=(m,o)=>Model.layout(s.P,m).parts.find(p=>p.inst===o.id && p.cut)?.mat;
   const proposta=c.configDe(a).config;
   if(material(a,a.estrutura[0])!=="PLC2" || material(a,a.estrutura[1])!=="PLC1" ||
      material(a,a.estrutura.find(o=>o.tipo==="portas"))!=="PLC1" ||
      material(a,a.estrutura[2])!=="PLC1" || Model.vsGet(s.P,a,"corpo")!=="PLC2")
     throw Error("materiais do item, do teto e da peça manual "+JSON.stringify(Model.layout(s.P,a).parts.map(p=>[p.inst,p.mat])));
   if(proposta.vs.MATERIAL_LATERAIS?.ref!=="PLC2" || proposta.vs.MATERIAL_PORTAS?.ref!=="PLC1" ||
      proposta.herdar.includes("MATERIAL_LATERAIS") || proposta.base_vs.MATERIAL_LATERAIS!=="PLC1")
     throw Error("simulação não respeita o item");
   if(material(b,b.estrutura[0])!=="PLC1" || material(b,b.estrutura.find(o=>o.tipo==="portas"))!=="PLC2" ||
      !c.configDe(b).config.herdar.includes("MATERIAL_LATERAIS"))
     throw Error("regresso ao padrão ou mistura entre artigos");
   if(window.itensTeste.find(x=>x.id===91).desenho.vsChaves.MATERIAL_LATERAIS) throw Error("desenho original alterado");
   c.editor(a);
   const escolha=nome=>document.querySelector('dialog[open] select[aria-label="MATERIAL '+nome+'"]');
   if(escolha("LATERAIS").value!=="PLC2" || escolha("PORTAS").value!=="PLC1")
     throw Error("seletores do artigo não seguem o desenho");
   escolha("LATERAIS").closest("dialog").close();
   const rascunho=Model.clone(a);
   rascunho.pendente3d=true;
   rascunho.vsChaves={MATERIAL_LATERAIS:"PLC1"};
   window.sincronizarTeste(rascunho,window.itensTeste.find(x=>x.id===91));
   if(rascunho.vsChaves.MATERIAL_LATERAIS!=="PLC1" || rascunho.vsChaves.MATERIAL_PORTAS!=="PLC1")
     throw Error("escolha pendente apagada ou porta desatualizada");
   const sub=Model.artigo({estrutura:Model.caixa({portas:1})});
   const composto=Model.artigo({root:Model.cols(2),vsChaves:{...a.vsChaves}});
   composto.root.kids[0].sub=sub;
   const internas=Model.layout(s.P,composto).subs[0].L.parts;
   if(!internas.some(p=>p.inst===sub.estrutura[0].id && p.mat==="PLC2") ||
      !internas.some(p=>p.inst===sub.estrutura[2].id && p.mat==="PLC1"))
     throw Error("materiais em módulo de zona");
   s.P.modules=[vinculado];
   window.itensTeste.splice(-2);
   Model.REGRAS.chaves={};
   s.render();
 }

 if(!vinculado || vinculado.h!==2477 || vinculado.d!==440 || vinculado.qty!==2 ||
   vinculado.vsChaves.MATERIAL_PORTAS!=="PLC1" || vinculado.martelo.item_id!==13 ||
   s.sel?.mod!==vinculado.id || c.configDe(vinculado).config.item_base!==13)
    throw Error("pedido sem desenho");
 // 12.18c · «Desenhar» num item sem desenho abre só o volume, sem a caixa (laterais, teto, fundo, costas)
 if(vinculado.estrutura.length || vinculado.root.kids || vinculado.root.items.length || s.layouts.find(l=>l.m===vinculado).L.parts.some(p=>p.cut))
    throw Error("item sem desenho abriu com peças "+JSON.stringify(vinculado.estrutura.map(o=>o.tipo)));
 const m=Model.artigo({estrutura:Model.caixa({portas:1}),h:2600,w:1100});
 m.root.items.push(Model.item("led",1900,{orient:"H"}));
 m.estrutura[0].mat="=@MATERIAL_PORTAS";
 s.P.modules=[m];s.sel={type:"module",mod:m.id};s.render();
 const verificar=(ok,msg)=>{if(!ok)throw Error(msg)};
 verificar(s.warns.some(w=>w.text.includes("duas portas")), "aviso porta");
 const testeAro=m.estrutura.find(x=>x.tipo==="portas");
 for(const perfil of ["V07","V01-52"]) {
   s.sel={type:"peca",mod:m.id,inst:testeAro.id};
   testeAro.aro={perfil,cor:"Preto",vidro:"Incolor",preco:141.54,nome:"Giuditta"};
   s.render();
   verificar(document.body.textContent.includes("Compra por porta"),"menu de porta de alumínio");
   const folha=s.layouts[0].L.parts.find(p=>p.aro);
   verificar(folha&&!folha.cut&&!folha.hw.length&&Math.abs(folha.d-(perfil==="V07"?20:21.2))<.01,"perfil "+perfil);
   const compradas=c.configDe(m).config.estrutura.filter(p=>p.porta_comprada);
   verificar(compradas.length===1 && compradas[0].porta_comprada.preco===141.54,"compra "+perfil);
 }
 verificar(!s.copiaParaLib(m,"Teste").estrutura.find(x=>x.aro).aro.preco,"cotação local na biblioteca");
 testeAro.aro.extras="ambos";
 testeAro.ferr={dobradica:{ref:"FER0015"},puxador:{ref:"FER0105"}};
 s.render();
 const extrasAro=c.configDe(m).config.estrutura;
 verificar(extrasAro.some(p=>p.ref==="FER0015"&&p.qt>0)&&extrasAro.some(p=>p.ref==="FER0105"&&p.qt===1),"extras aro");
 testeAro.ferr={};
 delete testeAro.aro;s.sel={type:"module",mod:m.id};
 m.vsLocal={MATERIAL_PORTAS:{ref_le:"PLC2",descricao_no_orcamento:"Nogueira H1307/ST19"}};
 s.render();
 verificar(s.layouts[0].L.parts.find(p=>p.inst===m.estrutura[0].id).nomeLocal==="Nogueira H1307/ST19","nome local");
 delete m.vsLocal;s.render();
 verificar(s.layouts[0].L.parts.some(p=>p.inst===m.estrutura[0].id&&p.mat==="PLC2"),"material");
 document.querySelectorAll("dialog[open]").forEach(d=>d.close());
 document.querySelector("#t-vs").click();
 verificar(document.querySelector("dialog[open] select"),"ValueSet");
 document.querySelector("dialog[open]").close();
 verificar(!Array.from(document.querySelectorAll("#mt-row button")).some(b=>b.textContent==="LED"),"botão global");
 const outro=Model.artigo({name:"Sem luz",x:1300,estrutura:Model.caixa({portas:2})});
 s.P.modules.push(outro);s.sel={type:"module",mod:outro.id};s.render();
 verificar(!Array.from(document.querySelectorAll("button")).some(b=>b.textContent==="Configurar sistema LED"),"ocultar no artigo sem luz");
 s.sel={type:"item",mod:m.id,leaf:m.root.id,item:m.root.items[0].id};s.render();
 const led=Array.from(document.querySelectorAll("button")).find(b=>b.textContent==="Configurar sistema LED");
 led.click(); verificar(document.querySelector("dialog[open] select"),"LED");
 const dialogo=document.querySelector('dialog[open] select[aria-label="Comando"]').closest("dialog");
 verificar(dialogo.querySelector("b").textContent==="Iluminação · "+m.name,"artigo selecionado");
 const campo=k=>Array.from(dialogo.querySelectorAll("select,input")).find(e=>e.getAttribute("aria-label")===k);
 verificar(campo("Referência sensor").value==="FER0038" && campo("Rasgo de fio (min/m)").value==="2","referências");
 verificar(campo("Consumo estimado por sensor (W)").value==="3" && campo("Transformador").value==="TRA","consumo e sugestão");
 campo("Comando").value="S3";campo("Comando").dispatchEvent(new Event("input"));
 verificar(campo("Referência sensor").value==="FER0121","S3");
 campo("Comando").value="S15";campo("Comando").dispatchEvent(new Event("input"));
 verificar(campo("Referência sensor").value==="FER0122","S15");
 campo("Máquina para os rasgos").value="CNC";campo("Máquina para os rasgos").dispatchEvent(new Event("input"));
 dialogo.querySelector("button.primary").click();
 verificar(m.luz?.sensor==="FER0122" && !outro.luz,"apenas artigo ativo");
 verificar(c.configDe(m).config.led_separado.estrutura.some(p=>p.ref==="FER0122"),"S15 no custeio");
 m.luz={separado:true,tipo:"S41",wm:12,ws:0.5,trafo:"TRA",sensor:"SEN",calha:"CAL",rede:"CAB",cabo:"CAB",cavidade:3,maq:"CNC",minCalha:2,minFio:1};
 s.render();
 const grupos=c.gruposLed(s.layouts[0].L.parts);
 verificar(grupos.length===1 && grupos[0].apoio && Math.abs(grupos[0].x-grupos[0].porta.x-grupos[0].porta.w+50)<0.001,"S41 lateral");
 verificar(s.view.gm.get(m.id).children.filter(x=>x.name==="S41").length===2,"S41 3D");
 const g41=grupos[0], t41=g41.apoio, topo41=g41.porta.y+g41.porta.h;
 const teste41=[{...t41,tipo:"rodateto",h:70,y:topo41-70},g41.porta,...s.layouts[0].L.parts.filter(p=>p.tipo==="led")];
 verificar(!c.gruposLed(teste41)[0].apoio,"S41 sem teto não passa para o remate");
 const teto41={...t41,y:topo41-t41.h-3};
 teste41.push({...t41,y:topo41-t41.h-30},teto41,{...t41,x:g41.x+1});
 verificar(c.gruposLed(teste41)[0].apoio===teto41,"S41 no teto mais próximo dentro do vão");
 const arm41=Model.artigo({estrutura:Model.caixa({portas:1,rodateto:70}),w:600,h:2200,d:600});
 arm41.estrutura.find(o=>o.tipo==="portas").p.cobre_c="S";
 const parts41=Model.layout(s.P,arm41).parts;
 const rem41=parts41.find(p=>p.tipo==="rodateto");
 const apoio41=c.gruposLed([...parts41,{tipo:"led",x:100,y:300,w:10,h:900}])[0]?.apoio;
 verificar(apoio41?.tipo==="teto" && Math.abs(apoio41.y+apoio41.h-rem41.y)<0.001,"S41 com porta a cobrir o rodateto de 70 mm");
 const sensor41=s.view.gm.get(m.id).children.find(x=>x.name==="S41");
 verificar(t41.tipo==="teto" && Math.abs(sensor41.position.y/s.view.S-t41.y-t41.h/2)<0.001 &&
   Math.abs(sensor41.position.z/s.view.S-t41.z-t41.d)<1 && sensor41.rotation.x===Math.PI/2,"S41 embutido a meio da espessura e virado para a frente");
 verificar(c.sugestaoLed([["a",{d:"36W"}],["b",{d:"60W"}]],121).n===3,"vários transformadores");
 m.luz.nTrafo=2;
 const r=c.configDe(m).config.led_separado;
 verificar(r.estrutura.find(x=>x.ref==="TRA").qt===2 && r.estrutura.find(x=>x.ref==="CAB").qt===2,"quantidades");
 verificar(r.estrutura.length===5&&r.operacoes.length===3,"composição LED");
 const medidas=c.medirLed(m,[{tipo:"led",kind:"led",w:1000,h:8,y:1900}],m.luz);
 verificar(medidas.fios===0.84 && medidas.watts===12.5 && medidas.necessario===15,"rasgos");
 m.root.items[0].p.orient="V";m.root.items[0].p.lado="A";s.render();
 verificar(c.configDe(m).config.led_separado.estrutura.filter(x=>x.ref==="CAL").length===2,"par vertical");
 // LED vertical nas duas laterais: um cabo distribuidor Y por par; numa só lateral não leva.
 Model.MP.FER0031={d:"CABO DISTRIBUIDOR Y PROLINE",un:"UND"};
 verificar(c.medirLed(m,s.layouts[0].L.parts,m.luz).pares===1,"par de calhas verticais");
 verificar(c.configDe(m).config.led_separado.estrutura.filter(x=>x.ref==="FER0031"&&x.qt===1).length===1,"cabo Y por defeito num desenho antigo");
 const abrirResumo=nome=>{
   const botao=[...document.querySelectorAll("#inspector button")].find(b=>b.textContent===nome);
   verificar(botao,"acesso a "+nome);botao.click();
   const dlg=document.querySelector('dialog[open][aria-label="'+nome+'"]');
   verificar(dlg,"abertura de "+nome);return dlg;
 };
 const opAntes=JSON.stringify(m.luz), led55=abrirResumo("Ficha LED");
 verificar(["Item LED separado","FER0031","S41","transformador · 2 un.","reserva de 20%"].every(x=>led55.textContent.includes(x)),"resumo LED do plano");
 led55.close();verificar(JSON.stringify(m.luz)===opAntes,"consultar LED sem alterar escolhas");
 m.luz.separado=false;m.luz.sensor="INEXISTENTE";
 const erro55=abrirResumo("Ficha LED");verificar(erro55.textContent.includes("escolha sensor"),"referência inválida no resumo");erro55.close();
 m.luz.sensor="SEN";
 const incluido55=abrirResumo("Ficha LED");verificar(incluido55.textContent.includes("Incluído no móvel"),"LED incluído");incluido55.close();
 m.luz.separado=true;
 m.luz.caboY="";
 verificar(!c.configDe(m).config.led_separado.estrutura.some(x=>x.ref==="FER0031"),"sem cabo Y por escolha");
 delete m.luz.caboY; m.root.items[0].p.lado="E"; s.render();
 verificar(!c.configDe(m).config.led_separado.estrutura.some(x=>x.ref==="FER0031"),"uma só lateral não leva cabo Y");
 m.root.items[0].p.lado="A"; s.render();
 // O LED fica num só sítio. Sem «Configurar sistema LED», vale o sistema por defeito em item separado:
 // a calha nunca entra ao mesmo tempo no custeio do móvel e no item LED.
 {
   c.ids({CALHA_LED:701});
   const guardada=m.luz; delete m.luz; s.render();
   const auto=c.configDe(m);
   verificar(auto.config.led_separado?.estrutura.filter(x=>x.ref==="FER0144").length===2 &&
     auto.config.led_separado.estrutura.some(x=>x.ref==="FER0031"&&x.qt===1) &&
     !JSON.stringify([auto.config.pecas,auto.config.estrutura]).includes("701") && !auto.config.estrutura.some(x=>x.ref==="FER0144") &&
     auto.avisos.some(a=>a.includes("item LED separado")) && auto.config.desenho.luz?.separado===true,
     "LED por defeito em item separado "+JSON.stringify(auto.avisos));
   // sem referência de calha válida o sistema por defeito não se monta: a calha fica no móvel, como antes, com aviso
   const calha=Model.MP.FER0144; delete Model.MP.FER0144;
   const antigo=c.configDe(m);
   verificar(!antigo.config.led_separado && JSON.stringify(antigo.config.pecas).includes("701") &&
     antigo.avisos.some(a=>a.includes("só entrou a calha")),"sem sistema possível "+JSON.stringify(antigo.avisos));
   Model.MP.FER0144=calha;
   m.luz=guardada; s.render();
   verificar(!JSON.stringify(c.configDe(m).config.pecas).includes("701"),"com sistema definido a calha não entra no móvel");
   c.ids({});
 }
 delete Model.MP.FER0031;
 // «LED por baixo» da prateleira (3D 12.15g): amovível, fixa, meia prateleira, com varão, reabertura e custeio.
 {
   const anterior=s.P.modules, fitas=a=>s.layouts.filter(l=>l.top===a).flatMap(l=>l.L.parts).filter(p=>p.ledSob);
   const mostrar=a=>{s.P.modules=[a];s.sel={type:"module",mod:a.id};s.render();};
   const calhas=a=>(c.configDe(a).config.led_separado?.estrutura||[]).filter(x=>x.ref==="FER0144");
   verificar(["prateleira","prateleira_fixa"].every(k=>Model.T[k].params.led?.def==="N" && Model.T[k].params.led.n==="LED por baixo"),"parâmetro no catálogo");
   const a=Model.artigo({estrutura:Model.caixa({portas:1}),h:2400,w:1000});
   const amov=Model.item("prateleira",1500); a.root.items.push(amov); mostrar(a);
   verificar(amov.p.led==="N" && !fitas(a).length && !c.configDe(a).config.led_separado,"prateleira nova sem LED");
   delete amov.p.led; mostrar(a);
   verificar(!fitas(a).length && !c.configDe(a).config.led_separado,"desenho antigo sem o campo abre sem LED");
   s.sel={type:"item",mod:a.id,leaf:a.root.id,item:amov.id}; s.render();
   const botoes=nome=>[...document.querySelectorAll("#inspector .fld")].find(f=>f.textContent.startsWith(nome));
   verificar(botoes("LED por baixo")?.querySelector("button.on")?.textContent==="Não" && botoes("Varão por baixo"),"opção no painel ao lado do varão");
   [...botoes("LED por baixo").querySelectorAll("button")].find(b=>b.textContent==="Sim").click();
   verificar(amov.p.led==="S" && [...document.querySelectorAll("#inspector button")].some(b=>b.textContent==="Configurar sistema LED"),"ligar no painel");
   const L1=s.layouts.find(l=>l.top===a).L, prat=L1.parts.find(p=>p.inst===amov.id && p.cut), [fita]=fitas(a);
   verificar(fitas(a).length===1 && fita.tipo==="led" && fita.kind==="led" && fita.inst===amov.id && Math.abs(fita.y+fita.h-prat.y)<0.01 &&
     Math.abs(fita.w-(L1.leaves[0].w-20))<0.01 && fita.x>prat.x && fita.x+fita.w<prat.x+prat.w &&
     Math.abs(prat.z+prat.d-66-fita.z)<0.01,"fita na face de baixo, a acompanhar a largura "+JSON.stringify(fita));
   verificar(s.view.pickables.some(o=>o.userData?.part?.ledSob),"fita desenhada no 3D");
   const cfgA=c.configDe(a), plano=cfgA.config.led_separado;
   verificar(calhas(a).length===1 && calhas(a)[0].comp===Math.round(fita.w) && plano.operacoes.some(o=>o.descricao.startsWith("Rasgo LED")) &&
     plano.estrutura.some(x=>x.ref==="FER0142"&&x.qt===1) && cfgA.avisos.some(x=>x.includes("item LED separado")) &&
     !cfgA.config.estrutura.some(x=>x.ref==="FER0144"),"custeio pelo sistema LED do artigo "+JSON.stringify(cfgA.avisos));
   // com varão: as duas coisas por baixo da mesma prateleira, e a calha continua a contar uma só vez
   amov.p.varao="S"; mostrar(a);
   const juntos=s.layouts.find(l=>l.top===a).L.parts.filter(p=>p.inst===amov.id).map(p=>p.tipo).sort().join();
   verificar(juntos==="led,led,prateleira,varao" && calhas(a).length===1,"LED + varão "+juntos);
   // gravar e reabrir: a opção vai no desenho
   const reaberto=Model.reid(Model.clone(c.configDe(a).config.desenho)); mostrar(reaberto);
   verificar(reaberto.root.items[0].p.led==="S" && fitas(reaberto).length===1 && calhas(reaberto).length===1,"reabrir mantém o LED");
   // 12.15h · profundidade pela regra do divisor (só aparece com «Sim») e rasgos da calha e do fio
   mostrar(a); s.sel={type:"item",mod:a.id,leaf:a.root.id,item:amov.id}; s.render();
   verificar(botoes("LED: profundidade") && amov.p.led_pos==="50mm:1","campo da profundidade com «Sim»");
   const prof=v=>{amov.p.led_pos=v;mostrar(a);const pr=s.layouts.find(l=>l.top===a).L.parts.find(p=>p.inst===amov.id && p.cut);return fitas(a)[0].z-pr.z;};
   const pz=s.layouts.find(l=>l.top===a).L.parts.find(p=>p.inst===amov.id && p.cut);
   verificar(Math.abs(prof("1:0"))<0.01 && Math.abs(prof("0:1")-(pz.d-16))<0.01 && Math.abs(prof("1:1")-(pz.d-16)/2)<0.01,"LED à frente, a meio e atrás");
   amov.p.led_pos="50mm:1"; mostrar(a);
   const ops=c.configDe(a).config.led_separado.operacoes.map(o=>o.descricao), fio=c.medirLed(a,s.layouts.find(l=>l.top===a).L.parts,c.configDe(a).config.desenho.luz).fios;
   verificar(ops.some(o=>o.startsWith("Rasgo LED")) && ops.some(o=>o.startsWith("Passagem de fio")) && Math.abs(fio-(a.h+(a.elev||0)-fitas(a)[0].y)*1.2/1000)<0.001,"rasgo da calha e do fio até ao topo "+JSON.stringify(ops));
   amov.p.led="N"; mostrar(a); s.sel={type:"item",mod:a.id,leaf:a.root.id,item:amov.id}; s.render();
   verificar(!botoes("LED: profundidade"),"campo da profundidade escondido com «Não»");
   amov.p.led="S";
   // 12.15h · arestas da fita: só o comprimento, com o semáforo das peças (sem mexer na prateleira)
   s.sel={type:"item",mod:a.id,leaf:a.root.id,item:amov.id,key:amov.id+":led"}; s.render();
   const larg0=fitas(a)[0].w, adjPrat=JSON.stringify(amov.adj||{});
   const pegas=s.view.handles.filter(x=>x.userData.handle==="edge");
   verificar(pegas.length===2 && pegas.every(x=>x.userData.axis==="x" && x.userData.part.ledSob) && document.querySelectorAll("#inspector .edges .fld").length===2,"pegas só no comprimento da fita");
   verificar(s.estadoAresta("x",0)?.estado==="dentro" && Math.abs(s.estadoAresta("x",0).g-10)<0.01,"semáforo verde com 10 mm de folga "+JSON.stringify(s.estadoAresta("x",0)));
   let r=s.poeAresta("x",0,8,true); s.render();
   verificar(r.v===10 && r.st.estado==="ancorado" && Math.abs(fitas(a)[0].w-larg0-10)<0.01 && amov.ledAdj.x0===10 && JSON.stringify(amov.adj||{})===adjPrat,"íman encosta a fita à lateral "+JSON.stringify(r));
   verificar(calhas(a)[0].comp===Math.round(larg0+10),"o custeio segue o comprimento arrastado");
   r=s.poeAresta("x",1,25,false); s.render();
   verificar(r.st.estado==="fora","semáforo vermelho a passar da lateral "+JSON.stringify(r));
   s.poeAresta("x",1,-100,false); s.render();
   verificar(s.estadoAresta("x",1).estado==="dentro" && Math.abs(fitas(a)[0].w-(larg0+10-100))<0.01,"encurtar a fita");
   const reab2=Model.reid(Model.clone(c.configDe(a).config.desenho)); mostrar(reab2);
   verificar(reab2.root.items[0].ledAdj?.x0===10 && Math.abs(fitas(reab2)[0].w-(larg0-90))<0.01,"reabrir mantém o comprimento arrastado");
   delete amov.ledAdj; mostrar(a);
   // prateleira fixa e prateleira amovível que dividem a zona
   for(const pt of [undefined,"prateleira"]) {
     const b=Model.artigo({estrutura:Model.caixa({portas:1}),h:2400,w:1000});
     b.root={id:Model.uid("v"),dir:"h",pt,sizes:[1000,null],ratio:[1,1],adj:{},kids:[Model.leaf(),Model.leaf()],sx:{0:{p:{led:"S",varao:"S"}}}};
     mostrar(b);
     const div=s.layouts.find(l=>l.top===b).L.parts.find(p=>p.role==="fixshelf" && p.cut), [f]=fitas(b);
     verificar(div?.tipo===(pt||"prateleira_fixa") && fitas(b).length===1 && Math.abs(f.y+f.h-div.y)<0.01 && f.sel.type==="sep" &&
       calhas(b).length===1 && calhas(b)[0].comp===Math.round(f.w),"LED na prateleira "+(pt?"amovível":"fixa")+" que divide a zona");
     b.root.sx[0].p.led="N"; mostrar(b);
     verificar(!fitas(b).length && !c.configDe(b).config.led_separado,"desligar tira a calha");
   }
   // meia prateleira (canto cego): a calha acompanha a meia largura
   const canto=Object.values(Model.TEMPLATES).map(t=>{try{return t.make();}catch(e){return null;}}).find(x=>x?.canto && x.root.items?.some(i=>i.parcial));
   verificar(canto,"modelo de canto com meia prateleira");
   const meia=canto.root.items.find(i=>i.parcial), inteira=canto.root.items.find(i=>i.tipo==="prateleira" && !i.parcial);
   canto.estrutura.find(o=>o.tipo==="portas").ferr={}; // (o ValueSet fictício do ensaio não tem a dobradiça de canto)
   meia.p.led="S"; inteira.p.led="S"; mostrar(canto);
   const Lc=s.layouts.find(l=>l.top===canto).L, pm=Lc.parts.find(p=>p.inst===meia.id && p.cut), fm=fitas(canto).find(p=>p.inst===meia.id), fi=fitas(canto).find(p=>p.inst===inteira.id);
   verificar(fm && fi && Math.abs(fm.w-(Lc.leaves[0].w/2-20))<0.01 && fm.x>=pm.x && fm.x+fm.w<=pm.x+pm.w && Math.abs(fi.w-(Lc.leaves[0].w-20))<0.01 &&
     calhas(canto).map(x=>x.comp).sort().join()===[Math.round(fm.w),Math.round(fi.w)].sort().join(),"meia prateleira e inteira "+JSON.stringify([fm,pm]));
   // sem sistema LED possível: como na fita de zona, só a calha fica no móvel, uma vez, com aviso
   c.ids({CALHA_LED:701});
   const ref=Model.MP.FER0144; delete Model.MP.FER0144; mostrar(a);
   const sem=c.configDe(a);
   verificar(!sem.config.led_separado && JSON.stringify(sem.config.estrutura).split("701").length===2 && sem.avisos.some(x=>x.includes("só entrou a calha")),"sem sistema possível "+JSON.stringify(sem.avisos));
   Model.MP.FER0144=ref; c.ids({});
   s.P.modules=anterior; s.sel={type:"module",mod:m.id}; s.render();
 }
 // 12.15i · «Altura A» de um módulo dentro de uma zona: encurtar cria uma zona virtual vazia por cima; a altura toda junta-as
 {
   const anterior=s.P.modules;
   const fora=Model.artigo({root:Model.cols(2),h:2600,w:1800,d:600,estrutura:[]});
   const sub=fora.root.kids[0].sub=Model.artigo({estrutura:Model.caixa({portas:2})}), vizinho=fora.root.kids[1].sub=Model.artigo({estrutura:Model.caixa({portas:2})});
   s.P.modules=[fora]; s.sel={type:"module",mod:sub.id}; s.render();
   const H0=sub.h, hV=vizinho.h;
   const campoA=()=>[...document.querySelectorAll("#inspector .fld")].find(f=>f.textContent.startsWith("Altura A"))?.querySelector("input");
   const escreve=v=>{const i=campoA();i.value=v;i.dispatchEvent(new Event("change"));s.render();};
   verificar(campoA() && !campoA().disabled,"altura A editável");
   escreve(H0-200);
   const g=fora.root.kids[0];
   verificar(sub.h===H0-200 && g.dir==="h" && g.virt && g.kids[0].sub===sub && !g.kids[1].sub && !g.kids[1].items.length && vizinho.h===hV,"encurtar cria zona virtual por cima "+JSON.stringify([sub.h,g.sizes]));
   const zona=c.configDe(fora).config.zonas_extra?.find(z=>z.id==="b"+sub.id);
   verificar(zona?.comp===H0-200,"custeio com a altura nova "+JSON.stringify(zona));
   escreve(H0-300); verificar(sub.h===H0-300 && fora.root.kids[0]===g,"mudar a altura outra vez muda a mesma divisão");
   // 12.15j · escolher onde fica o módulo encurtado
   const encostado=()=>[...document.querySelectorAll("#inspector .fld")].find(f=>f.textContent.startsWith("Encostado"));
   const baseSub=()=>Math.min(...s.layouts.filter(l=>l.m===sub).flatMap(l=>l.L.parts).filter(p=>p.cut).map(p=>p.y));
   const y0=baseSub();
   verificar(encostado()?.querySelector("button.on")?.textContent==="Em baixo","encostado em baixo por defeito");
   [...encostado().querySelectorAll("button")].find(b=>b.textContent==="Em cima").click(); s.render();
   verificar(g.kids[1].sub===sub && !g.kids[0].sub && sub.h===H0-300 && Math.abs(baseSub()-y0-300)<0.5 && encostado().querySelector("button.on").textContent==="Em cima","módulo encostado em cima "+[baseSub(),y0]);
   escreve(H0-250); verificar(sub.h===H0-250 && g.kids[1].sub===sub,"mudar a altura com o módulo em cima");
   [...encostado().querySelectorAll("button")].find(b=>b.textContent==="Em baixo").click(); s.render();
   verificar(g.kids[0].sub===sub && sub.h===H0-250 && Math.abs(baseSub()-y0)<0.5,"voltar a encostar em baixo");
   [...encostado().querySelectorAll("button")].find(b=>b.textContent==="Em cima").click(); s.render();
   escreve(H0); verificar(fora.root.kids[0].sub===sub && sub.h===H0,"voltar à altura toda junta as zonas");
   escreve(H0+100); verificar(fora.root.kids[0].sub===sub && sub.h===H0,"não passa da altura do artigo");
   // 12.15k · mover o módulo dentro da zona sem mudar medidas
   const campoM=r=>[...document.querySelectorAll("#inspector .fld")].find(f=>f.textContent.startsWith(r))?.querySelector("input");
   const move=(r,v)=>{const i=campoM(r);i.value=v;i.dispatchEvent(new Event("change"));s.render();};
   const pos0=[sub.x,sub.zin,sub.w,sub.h,sub.d], semDesenho=()=>JSON.stringify({...c.configDe(fora).config,desenho:null}), pecas0=semDesenho(), xViz=vizinho.x;
   const zPecas=()=>Math.min(...s.layouts.filter(l=>l.m===sub).flatMap(l=>l.L.parts).filter(p=>p.cut).map(p=>p.z));
   const zP0=zPecas(), yPecas=()=>Math.min(...s.layouts.filter(l=>l.m===sub).flatMap(l=>l.L.parts).filter(p=>p.cut).map(p=>p.y)), yP0=yPecas(), elev0=sub.elev;
   verificar(campoM("Frente (+)") && campoM("Direita (+)") && campoM("Cima (+)")?.title.length>20,"campos de mover o módulo");
   move("Frente (+)",-120); move("Direita (+)",35); move("Cima (+)",80);
   verificar(sub.mvy===80 && sub.elev===elev0+80 && Math.abs(yPecas()-yP0-80)<0.5 && /80 mm para cima/.test(document.querySelector("#inspector").textContent),"módulo movido para cima "+[sub.elev,elev0,yPecas(),yP0]);
   verificar(sub.mvz===-120 && sub.mvx===35 && sub.zin===pos0[1]-120 && sub.x===pos0[0]+35 && Math.abs(zPecas()-zP0+120)<0.5,"módulo movido "+[sub.x,sub.zin,zPecas(),zP0]);
   verificar(sub.w===pos0[2] && sub.h===pos0[3] && sub.d===pos0[4] && vizinho.x===xViz,"mover não muda medidas nem o vizinho");
   verificar(semDesenho()===pecas0 && c.configDe(fora).config.desenho.root.kids[0].sub.mvz===-120,"mover não muda o custeio e fica no desenho");
   [...document.querySelectorAll("#inspector button")].find(b=>b.textContent==="Repor a posição").click(); s.render();
   verificar(!("mvx" in sub) && !("mvz" in sub) && !("mvy" in sub) && sub.x===pos0[0] && sub.zin===pos0[1] && sub.elev===elev0,"repor a posição");
   s.P.modules=anterior; s.sel={type:"module",mod:m.id}; s.render();
 }
 // 12.15l · recorte de pilar: os pés do fundo continuam no 3D e a peça da frente do «L» cobre a espessura da de lado
 {
   const anterior=s.P.modules;
   const pesNo3D=a=>{const f=s.view.pickables.find(o=>o.userData?.part?.tipo==="fundo" && o.userData.part.mod===a.id);
     return f.children.filter(x=>x.geometry?.type==="CylinderGeometry" && Math.abs(x.geometry.parameters.radiusTop-0.02)<1e-6).map(x=>Math.round(x.position.x/s.view.S+f.userData.part.x+f.userData.part.w/2-a.x));};
   for(const lado of ["E","D"]) {
     const a=Model.artigo({w:1000,h:2400,d:600,estrutura:Model.caixa({portas:0})});
     a.estrutura.find(o=>o.tipo==="fundo").un=[{id:"upe",k:"pes",ref:"PE1",q:4}];
     Model.MP.PE1={d:"Pé (ensaio)",tipo:"PES",comp:100,preco:0};
     s.P.modules=[a]; s.sel={type:"module",mod:a.id}; s.render();
     const antes=pesNo3D(a);
     verificar(antes.length===4,"pés da união do fundo no 3D "+antes);
     a.estrutura.push(Model.inst("recorte_pilar",{lado,lx:250,pz:250})); s.render();
     const L=s.layouts.find(l=>l.m===a).L, pa=L.parts.find(p=>p.name==="Recorte pilar (lateral)"), pb=L.parts.find(p=>p.name==="Recorte pilar (frente)"), depois=pesNo3D(a);
     verificar(depois.length===4 && depois.filter(x=>lado==="E"?x<299:x>701).length===1,"pés continuam com pilar "+lado+", o de trás fora dele "+depois);
     verificar(Math.abs(Math.min(pb.x,pa.x)-pb.x)<0.01 && Math.abs(Math.max(pb.x+pb.w,pa.x+pa.w)-(pb.x+pb.w))<0.01 && pb.cut.W===250 && Math.abs(pa.z+pa.d-pb.z)<0.01,"frente do L cobre a espessura da peça de lado "+lado+" "+[pa.x,pa.w,pb.x,pb.w]);
     delete Model.MP.PE1;
   }
   // 12.15n · pés juntos à mão num fundo cuja variante não traz pés: vão para o custeio como ferragem solta
   {
     Model.MP.PE1={d:"Pé (ensaio)",tipo:"PES",comp:100,preco:1,un:"UN"};
     const a=Model.artigo({w:1000,h:2400,d:600,estrutura:Model.caixa({portas:0})}), fundo=a.estrutura.find(o=>o.tipo==="fundo");
     fundo.un=[{id:"upe",k:"pes",ref:"PE1"}];
     const soltos=()=>{s.P.modules=[a]; s.sel={type:"module",mod:a.id}; s.render(); return c.configDe(a).config.estrutura.filter(x=>x.ref==="PE1");};
     fundo.vm="FUNDO_ACABAMENTO_2222";
     const semPes=soltos();
     verificar(semPes.length===1 && semPes[0].qt===4,"pés soltos no custeio com fundo de acabamento "+JSON.stringify(semPes));
     fundo.vm="FUNDO[2000]+PES";
     verificar(soltos().length===0,"com a variante +PES os pés vão na peça, sem repetir");
     verificar(!s.warns.some(w=>/recorte de pilar/.test(w.text)),"sem aviso do recorte");
     // 12.15o · as outras uniões do catálogo juntas à mão também vão como ferragem solta; o S41 é do sistema LED
     Model.MP.FX1={d:"Fechadura (ensaio)",tipo:"FECHADURAS",preco:1,un:"UN"};
     const b=Model.artigo({w:1000,h:2400,d:600,estrutura:Model.caixa({portas:2})});
     b.estrutura.find(o=>o.tipo==="portas").un=[{id:"ufe",k:"fechadura",ref:"FX1"},{id:"upu",k:"puxador",ref:"FX1"},{id:"us4",k:"sensor_s41",ref:"FX1"}];
     b.estrutura.find(o=>o.tipo==="lateral").un=[{id:"uni",k:"nivelador_oculto",ref:"FX1"}];
     s.P.modules=[b]; s.sel={type:"module",mod:b.id}; s.render();
     const fx=c.configDe(b).config.estrutura.filter(x=>x.ref==="FX1").map(x=>x.qt).sort().join();
     verificar(fx==="1,2","fechadura (2 portas) e nivelador oculto soltos; puxador da variante e S41 sem repetir "+fx);
     delete Model.MP.FX1;
     delete Model.MP.PE1;
   }
   // 12.15m · recorte de viga: a frente cobre a espessura da peça de baixo
   {
     const a=Model.artigo({w:1000,h:2400,d:600,estrutura:Model.caixa({portas:0})});
     a.estrutura.push(Model.inst("recorte_viga",{ay:300,pz:300}));
     s.P.modules=[a]; s.sel={type:"module",mod:a.id}; s.render();
     const L=s.layouts.find(l=>l.m===a).L, pa=L.parts.find(p=>p.name==="Recorte viga (fundo)"), pb=L.parts.find(p=>p.name==="Recorte viga (frente)"), teto=L.parts.find(p=>p.tipo==="teto");
     verificar(Math.abs(pb.y-pa.y)<0.01 && Math.abs(pb.y+pb.h-teto.y)<0.01 && Math.abs(pa.z+pa.d-pb.z)<0.01 && pb.cut.W===pa.y+pa.h-pb.y+teto.y-(pa.y+pa.h),"frente da viga cobre a peça de baixo "+[pa.y,pa.h,pb.y,pb.h,teto.y]);
   }
   s.P.modules=anterior; s.sel={type:"module",mod:m.id}; s.render();
 }
 m.luz.separado=false;
 verificar(c.configDe(m).config.estrutura.some(x=>x.ref==="TRA"),"incluído");
 s.lib=[{n:"Duas",cat:"Roupeiros",m:Model.artigo({estrutura:Model.caixa({portas:2})})},
        {n:"Uma",cat:"Roupeiros",m:Model.artigo({estrutura:Model.caixa({portas:1})})}];
 verificar(c.candidatosIA({H:2600,L:1100,P:600,proposta3d:{divisoes:[{portas:1}],correr:false,led:false}})[0].l.n==="Uma","modelo IA");
 m.vsChaves={MATERIAL_PORTAS:"PLC1"};s.render();
 verificar(s.layouts[0].L.parts.some(p=>p.inst===m.estrutura[0].id&&p.mat==="PLC1"),"seguir alteração de porta");
 const par=[{role:"door",mod:"sup",inst:"a",x:0,y:1500,w:475,h:980,door:{hinge:"L"}},
  {role:"door",mod:"sup",inst:"a",x:475,y:1500,w:475,h:980,door:{hinge:"R"}},
  {role:"door",mod:"inf",inst:"b",x:0,y:0,w:475,h:900,door:{hinge:"R"}},
  {tipo:"led",kind:"led",w:895,h:8,x:15,y:1900},{cut:{},x:0,y:2461,w:950,h:19}];
 verificar(c.gruposLed(par).length===1 && c.gruposLed(par)[0].x===475,"só portas iluminadas");
 par[3].y=200; verificar(c.gruposLed(par)[0].x===50,"dobradiça direita");
 verificar(c.medirLed(m,par,{tipo:"S3",ws:1}).sensores===1,"touch S3");
 {
   const lav=Model.TEMPLATES.lavandaria.make();
   const refs=["BAR","SUP","SAN","RES6","RES8","RES9","RES10"];
   refs.forEach(ref=>Model.MP[ref]={un:ref==="BAR"?"ML":"UND",preco:5,d:ref});
   lav.vsGrupos={FERRAGEM_PERFIL_LL:[{p:1,ref:"BAR"}],FERRAGEM_TERMINAIS_PERFIL_LL:[{p:1,ref:"SUP"}],
     FERRAGEM_FUNDO_ALUMINIO:[600,800,900,1000].map((w,i)=>({p:i+1,ref:refs[i+3],nome:"RESGUARDO MOD "+w+" (16)"}))};
   c.ids({LATERAL_2111:601,LATERAL_2222:602,"FUNDO_2200+PES":603,"PORTA_SIMPLES+DOBRADICA+PUXADOR":604});
   s.P.modules=[lav];s.sel={type:"module",mod:lav.id};s.render();
   let falha="";
   // Tanque sem referência: fica só no desenho, não entra no custeio e não trava (resposta do Paulo, 14-12-2026).
   const semTanque=c.configDe(lav);
   verificar(!semTanque.config.estrutura.some(x=>x.ref==="SAN") && semTanque.avisos.some(a=>a.includes("Tanque só desenhado")) &&
     semTanque.config.estrutura.some(x=>x.ref==="BAR" && x.qt===2) && semTanque.config.estrutura.some(x=>x.ref==="SUP" && x.qt===4),
     "tanque só no desenho "+JSON.stringify(semTanque.avisos));
   lav.lavandaria.tanque="SAN";
   for(const [i,w] of [600,800,900,1000].entries()){
     lav.w=w;s.render();
     const l=s.layouts[0].L, linhas=c.configDe(lav).config.estrutura;
     verificar(l.parts.find(x=>x.name?.includes("Costa baixa"))?.h===250,"altura costa");
     verificar(linhas.filter(x=>x.peca_id===601).length===2 && linhas.some(x=>x.peca_id===602 && x.larg===250) &&
       linhas.some(x=>x.peca_id===603) && linhas.some(x=>x.ref===refs[i+3] && x.qt===1) &&
       linhas.some(x=>x.ref==="BAR" && x.qt===2 && x.comp===l.tanque.w) && linhas.some(x=>x.ref==="SUP" && x.qt===4)
       && linhas.some(x=>x.ref==="SAN" && x.qt===1),"lavandaria "+JSON.stringify(linhas));
   }
   lav.w=700;s.render();falha="";
   try{c.configDe(lav)}catch(e){falha=e.message}
   verificar(falha.includes("Resguardo"),"largura sem resguardo");
   // Escolha manual do resguardo e depois mudança de largura: a escolha mantém-se e há aviso.
   // Os pés vêm só do fundo composto (FUNDO_2200+PES): nunca uma peça PES a mais.
   c.ids({LATERAL_2111:601,LATERAL_2222:602,"FUNDO_2200+PES":603,"PORTA_SIMPLES+DOBRADICA+PUXADOR":604,PES:605});
   lav.w=600;lav.lavandaria.resguardo="RES6";s.render();
   let cfgL=c.configDe(lav);
   verificar(!cfgL.avisos.some(a=>a.includes("escolhido à mão")) && !cfgL.config.estrutura.some(x=>x.peca_id===605) &&
     cfgL.config.estrutura.filter(x=>x.peca_id===603).length===1,"resguardo manual certo e pés só no fundo "+JSON.stringify(cfgL.avisos));
   lav.w=800;s.render();cfgL=c.configDe(lav);
   verificar(cfgL.config.estrutura.some(x=>x.ref==="RES6"&&x.qt===1) && !cfgL.config.estrutura.some(x=>x.ref==="RES8") &&
     cfgL.avisos.some(a=>a.includes("escolhido à mão")&&a.includes("800")) && !cfgL.config.estrutura.some(x=>x.peca_id===605),
     "largura mudada após escolha manual "+JSON.stringify(cfgL.avisos));
   lav.lavandaria.resguardo="";s.render();
   verificar(c.configDe(lav).config.estrutura.some(x=>x.ref==="RES8"),"voltar ao resguardo automático");
   refs.forEach(ref=>delete Model.MP[ref]);
 }
 {
   // Lavandaria · coluna alta de canto cego: dois caixotes (1900 + resto), porta a toda a altura, painel de canto fixo.
   verificar(!Array.from(document.querySelectorAll(".lib-card,.card")).some(x=>x.textContent.includes("1 porta + tanque")),"tanque fora da biblioteca");
   const antes={mods:s.P.modules,pri:Model.REGRAS.prioridades};
   Model.REGRAS.prioridades={...antes.pri,FERRAGEM_PE_NIVELADOR:[{p:1,ref:"FER0015"},{p:2,ref:"FER0017"}],FERRAGEM_DOBRADICA:[{p:1,ref:"FER0015"},{p:3,ref:"FER0017"}]};
   c.ids({LATERAL_2011:801,LATERAL_2000:802,TETO_2000:803,FUNDO_2000:804,COSTA_ONS_0000:805,"PRAT_AMOV[2111]+SUP_PRAT":806,
     PES:807,"PORTA_SIMPLES+DOBRADICA+PUXADOR":808,REMATE_VERTICAL_2222:809});
   for(const lado of ["E","D"]) {
     const col=Model.TEMPLATES["lavColuna"+lado].make();
     s.P.modules=[col];s.sel={type:"module",mod:col.id};s.render();
     verificar(!s.warns.some(w=>w.level==="erro"||w.tipo==="erro"),"coluna sem erros "+JSON.stringify(s.warns.map(w=>w.text)));
     const partes=s.layouts.flatMap(l=>l.L.parts), de=(t,f=()=>true)=>partes.filter(p=>p.tipo===t&&p.cut&&f(p));
     const cegas=de("lateral",p=>p.name==="Lateral do canto cego"), lats=de("lateral",p=>p.name!=="Lateral do canto cego");
     verificar(lats.filter(p=>Math.round(p.cut.L)===1900).length===2 && lats.filter(p=>Math.round(p.cut.L)===500).length===2,"laterais 1900 + resto");
     verificar(cegas.length===2 && cegas.every(p=>Math.round(p.cut.W)===530),"lateral de canto 530 em cima e em baixo");
     verificar(de("teto").length===2 && de("fundo").length===2 && de("costas").length===2,"dois caixotes");
     const painel=de("remate_v")[0], porta=partes.find(p=>p.role==="door");
     verificar(de("remate_v").length===1 && Math.round(painel.w)===640 && Math.round(painel.h)===2400,"painel de canto 640 a toda a altura");
     verificar(Math.round(porta.w)===517 && porta.h>2300 && (lado==="E"?porta.x>painel.x:porta.x<painel.x),"porta do lado aberto");
     verificar(de("prateleira").length===4 && partes.filter(p=>p.kind==="varao").length===0,"4 prateleiras e sem varão");
     col.w=1300;s.render();
     const p2=s.layouts.flatMap(l=>l.L.parts);
     verificar(Math.round(p2.find(p=>p.tipo==="remate_v").w)===640 && Math.round(p2.find(p=>p.role==="door").w)===657,"a largura do móvel muda a porta, não o painel");
     col.w=1160;s.render();
     const cfg=c.configDe(col).config, todas=[...cfg.estrutura,...cfg.pecas], n=id=>todas.filter(x=>x.peca_id===id).reduce((q,x)=>q+x.qt,0);
     verificar(n(801)===4 && n(802)===2 && n(803)===2 && n(804)===2 && n(805)===2 && n(806)===4 && n(807)===6 && n(808)===1 && n(809)===1,
       "peças da coluna "+JSON.stringify(todas.map(x=>[x.peca_id,x.qt])));
     verificar(todas.find(x=>x.peca_id===807).trocas?.FERRAGEM_PE_NIVELADOR==="FER0017" && todas.find(x=>x.peca_id===808).trocas?.FERRAGEM_DOBRADICA==="FER0017","pés P2 e dobradiça de canto P3");
     verificar(cfg.operacoes.some(o=>o.maquina==="MANUAL" && o.minutos===35 && o.qt===1),"montagem do módulo de cima 35 min");
     verificar(cfg.descricao.startsWith("COLUNA DE CANTO 1 PORTA ABRIR") && cfg.descricao.includes("painel de canto 640 mm"),"descrição "+cfg.descricao);
   }
   s.P.modules=antes.mods;Model.REGRAS.prioridades=antes.pri;c.ids({});
 }
 {
   // Tampo com dois vidros (caso RP_05 do 261244_01): cada vidro, ao m², segue com as medidas da abertura livre.
   Model.MP.VID={d:"VIDRO INCOLOR",tipo:"VIDRO",un:"M2",preco:50};
   const ilha=Model.artigo({name:"Ilha",w:1640,h:1000,d:650,estrutura:Model.caixa({rod:0}),tampoJF:"duplo",
     avulsas:[{ref:"VID",q:1,vidroJF:"E"},{ref:"VID",q:1,vidroJF:"D"},{ref:"FER0017",q:3}]});
   const antesIlha=s.P.modules; s.P.modules=[ilha];s.sel={type:"module",mod:ilha.id};s.render();
   const linhasIlha=c.configDe(ilha).config.estrutura, vid=linhasIlha.filter(x=>x.ref==="VID");
   verificar(vid.length===2 && vid.every(x=>x.qt===1 && x.comp===620 && x.larg===450),"vidros do tampo com medidas "+JSON.stringify(vid));
   verificar(linhasIlha.some(x=>x.ref==="FER0017" && x.qt===3 && x.comp===undefined),"as outras ferragens soltas mantêm a quantidade");
   s.P.modules=antesIlha; delete Model.MP.VID;
 }
 {
   // Lavandaria · 5 módulos novos (3D 12.14j) e a máquina de lavar só para o desenho.
   const antes={mods:s.P.modules,pri:Model.REGRAS.prioridades};
   Model.REGRAS.prioridades={...antes.pri,FERRAGEM_PE_NIVELADOR:[{p:1,ref:"FER0015"},{p:2,ref:"FER0017"}]};
   c.ids({LATERAL_2111:701,TETO_2100:702,FUNDO_2200:703,"COSTA_INS_0000+RASGO":704,"COSTA_INS_0000+RASGO+PENDURAIS":705,
     "PRAT_AMOV[2111]+SUP_PRAT":706,PES:707,"PORTA_SIMPLES+DOBRADICA+PUXADOR":708,TRAVESSA_2200:709,FUNDO_ACABAMENTO_2222:710,
     DIVISORIA_2000:711,LATERAL_ACABAMENTO_2222:712,TAMPO_ACABAMENTO_2222:713,"GAVETA_CAIXA_MADEIRA+PUXADOR":714,
     FRENTE_GAVETA:715,FUNDO_GAVETA_2222:716,CORREDICA:717,PUXADOR:718});
   // Regra do Paulo: os modelos criados por IA entram na biblioteca do utilizador (notas, grupo, alterar, tirar).
   verificar(["lavColunaE","lavColunaD","lavInf1","lavMaq","lavSup1","lavSup2","lavDesp","lavObjMaq"].every(k=>s.lib.filter(l=>l.fab===k && l.cat==="Lavandarias" && l.m && l.code).length===1),"modelos de lavandaria na biblioteca editável "+JSON.stringify(s.lib.map(l=>l.fab)));
   { const copia=s.lib; s.lib=copia; verificar(s.lib.filter(l=>l.fab).length===10,"semear não duplica"); }
   for(const k of ["lavInf1","lavMaq","lavSup1","lavSup2","lavDesp","lavObjMaq"])
     verificar(Model.TEMPLATES[k]?.cat==="Lavandarias","modelo de lavandaria: "+k);
   const monta=k=>{
     const m=Model.TEMPLATES[k].make(); s.P.modules=[m];s.sel={type:"module",mod:m.id};s.render();
     verificar(!s.warns.some(w=>w.level==="erro"||w.tipo==="erro"),k+" sem erros "+JSON.stringify(s.warns.map(w=>w.text)));
     const cfg=c.configDe(m).config, todas=[...cfg.estrutura,...cfg.pecas];
     return {m,cfg,todas,n:id=>todas.filter(x=>x.peca_id===id).reduce((q,x)=>q+x.qt,0),partes:s.layouts.flatMap(l=>l.L.parts)};
   };
   const op=(cfg,min,qt=1)=>cfg.operacoes.some(o=>o.maquina==="MANUAL" && o.minutos===min && o.qt===qt);
   {
     const {m,cfg,todas,n}=monta("lavInf1");
     verificar(m.w===600 && m.h===880 && m.d===600,"inferior 600 × 880 × 600");
     verificar(n(701)===2 && n(702)===1 && n(703)===1 && n(704)===1 && n(706)===1 && n(707)===4 && n(708)===1,"peças do inferior "+JSON.stringify(todas.map(x=>[x.peca_id,x.qt])));
     verificar(todas.find(x=>x.peca_id===707).trocas?.FERRAGEM_PE_NIVELADOR==="FER0017","pés pela prioridade 2");
     verificar(op(cfg,30) && cfg.descricao.startsWith("MÓDULO INFERIOR DE LAVANDARIA 1 PORTA"),"montagem 30 min e descrição "+cfg.descricao);
   }
   for(const np of [1,2]) {
     const {m,cfg,todas,n,partes}=monta("lavSup"+np);
     verificar(m.h===900 && m.d===350 && m.w===(np>1?1000:600) && m.elev>0,"superior de parede "+np);
     verificar(n(701)===2 && n(702)===1 && n(703)===1 && n(704)===1 && n(705)===0 && n(706)===np && n(708)===np && n(709)===2 && n(710)===1 && n(707)===0,
       "peças do superior "+np+" "+JSON.stringify(todas.map(x=>[x.peca_id,x.qt])));
     verificar(np===1 || partes.filter(p=>p.tipo==="divisoria" && p.cut).length===1,"superior de 2 portas com divisória");
     const trav=todas.filter(x=>x.peca_id===709), acab=todas.find(x=>x.peca_id===710);
     verificar(trav.every(x=>x.comp===862 && x.larg===100) && acab.comp===m.w && acab.larg===350,"travessas e fundo de acabamento com medidas");
     m.h=1000;m.w=700;s.render();
     const t2=c.configDe(m).config.estrutura;
     verificar(t2.filter(x=>x.peca_id===709).every(x=>x.comp===962) && t2.find(x=>x.peca_id===710).comp===700,"travessas e fundo seguem as medidas do módulo");
     verificar(op(cfg,30) && !todas.some(x=>/REMATE/.test(String(x.peca_id))),"montagem 30 min e sem remates");
   }
   {
     const {m,cfg,todas,n}=monta("lavDesp");
     const divs=Object.values(cfg.divisores||{}).filter(x=>x.peca_id===706).length;
     verificar(cfg.arvore.divisao==="1:1:1:1:1:1" && divs===5,"despenseiro com 5 prateleiras pelo divisor "+JSON.stringify(cfg.arvore).slice(0,200));
     verificar(m.w===600 && m.h===2500 && n(707)===4 && n(708)===1 && n(704)===1 && op(cfg,40),"despenseiro "+JSON.stringify(todas.map(x=>[x.peca_id,x.qt])));
   }
   {
     const {m,cfg,todas,n,partes}=monta("lavMaq");
     verificar(m.w===650 && m.h===1410 && m.d===600,"coluna da máquina 650 × 1410 × 600");
     verificar(n(707)===4 && n(701)===2 && n(702)===1 && n(703)===1 && n(704)===1 && n(714)===1,"caixote de baixo "+JSON.stringify(todas.map(x=>[x.peca_id,x.qt])));
     verificar(n(715)===1 && n(716)===1 && n(717)===1 && n(718)===1,"gaveta de correr: frente + fundo + corrediça + puxador");
     const gavetao=partes.find(p=>p.name==="Frente gaveta 1"), fr=partes.find(p=>p.name==="Frente gaveta 2");
     verificar(fr.caixa==="C" && fr.hw.some(x=>x.grupo==="corredica") && partes.filter(p=>p.name==="Corrediça" && p.y>fr.y-1).length===2
       && partes.filter(p=>p.name==="Fundo gaveta de correr").length===1 && !partes.some(p=>p.name==="Lateral gaveta" && p.y>fr.y-1),"gaveta de correr com corrediça desenhada e só fundo");
     { // o tipo é por gaveta e edita-se: passa a gaveta normal e volta a de correr
       let cxb=null; Model.walk(m.root,nd=>{ if(nd.sub && !nd.sub.lavandaria) cxb=nd.sub; });
       const gx=cxb.estrutura.find(o=>o.tipo==="gavetas_ext");
       verificar(gx.caixas[1]==="C" && gx.alturas[1]===70,"tipo e altura por gaveta");
       gx.alturas[0]=200; gx.alturas[1]=170; gx.caixas[1]="N"; s.render();
       verificar(s.layouts.flatMap(l=>l.L.parts).filter(p=>p.name==="Lateral gaveta").length===4,"passa a gaveta normal");
       gx.alturas[0]=300; gx.alturas[1]=70; gx.caixas[1]="C"; s.render();
       gx.ferr.puxador={off:true}; s.render();
       const semPux=c.configDe(m).config.pecas;
       verificar(!semPux.some(x=>x.peca_id===718) && semPux.some(x=>x.peca_id===715),"sem puxador, como numa gaveta normal "+JSON.stringify(semPux.map(x=>x.peca_id)));
       delete gx.ferr.puxador; s.render();
     }
     verificar(Math.round(gavetao.h)===297 && Math.round(fr.h)===67 && fr.y>gavetao.y+gavetao.h-.01,"gavetão de 300 e frente de 70 por cima");
     verificar(n(712)===2 && n(713)===1 && n(710)===1 && !partes.some(p=>p.tipo==="costas" && p.y>400),"caixote da máquina em acabamento 2222");
     verificar(cfg.operacoes.length===2 && cfg.operacoes.some(o=>o.descricao==="MONTAGEM GAVETEIRO" && o.minutos===30 && o.qt===1) && cfg.operacoes.some(o=>o.descricao==="MONTAGEM GAVETA" && o.minutos===15 && o.qt===2),"montagem: gaveteiro 30 min e 2 gavetas de 15 min "+JSON.stringify(cfg.operacoes));
     verificar(c.configDe(m).avisos.some(a=>a.includes("fundo de alumínio")),"fundo de alumínio sem referência só avisa");
     Model.MP.ALU={d:"RESGUARDO ALUMINIO 650",un:"UND",preco:9};
     let cx=null; Model.walk(m.root,nd=>{ if(nd.sub?.lavandaria) cx=nd.sub; });
     cx.lavandaria.resguardo="ALU";s.render();
     const c2=c.configDe(m);
     verificar(c2.config.pecas.some(x=>x.ref==="ALU" && x.qt===1) && !c2.avisos.some(a=>a.includes("fundo de alumínio")),"fundo de alumínio escolhido entra no custeio");
     verificar(!c2.config.pecas.some(x=>/maquina|máquina/i.test(JSON.stringify(x))) && s.layouts.some(l=>l.L.maquina),"máquina desenhada e fora do custeio");
     delete Model.MP.ALU;
   }
   {
     // Gaveta de correr no interior de um roupeiro (botão «+ Gaveta de correr»).
     const rp=Model.TEMPLATES.roupeiro.make(); s.P.modules=[rp];s.sel={type:"module",mod:rp.id};s.render();
     let lf=null; Model.walk(rp.root,nd=>{ if(nd.items && !lf) lf=nd; });
     s.addItem("gaveta_int",lf.id,300,{caixa:"C",alt:70}); s.render();
     const ps=s.layouts.flatMap(l=>l.L.parts), linhas=c.configDe(rp).config.pecas;
     verificar(ps.some(p=>p.name==="Fundo gaveta de correr") && ps.filter(p=>p.name==="Corrediça").length===2 && !ps.some(p=>p.name==="Lateral gaveta"),"gaveta de correr interior desenhada");
     verificar(linhas.filter(x=>x.peca_id===715).length===1 && linhas.filter(x=>x.peca_id===716).length===1 && linhas.filter(x=>x.peca_id===717).length===1,"gaveta de correr interior no custeio "+JSON.stringify(linhas.map(x=>x.peca_id)));
   }
   {
     // Profundidade da caixa = corrediça aplicada: 500 por defeito, a maior que couber, e a mais próxima das matérias-primas.
     const MPs=window.MATERIAS_PRIMAS;
     Object.assign(MPs,{ZC500:{d:"CORRED. ENSAIO (500MM) SOFT",tipo:"CORREDICAS",un:"UND",preco:1},ZC400:{d:"CORRED. ENSAIO (400MM) SOFT",tipo:"CORREDICAS",un:"UND",preco:1}});
     const mede=(prof,auto=false)=>{ const m=Model.TEMPLATES.lavMaq.make(); m.d=prof; let cxb=null; Model.walk(m.root,nd=>{ if(nd.sub && !nd.sub.lavandaria) cxb=nd.sub; });
       if(auto) cxb.vs={...cxb.vs,corredica:"ZC400"};
       else cxb.estrutura.find(o=>o.tipo==="gavetas_ext").ferr.corredica={ref:"ZC500"};
       s.P.modules=[m];s.sel={type:"module",mod:m.id};s.render();
       const L=s.layouts.find(l=>l.m===cxb).L, ps=L.parts;
       return {m,L,lat:ps.find(p=>p.name==="Lateral gaveta"),fd:ps.find(p=>p.name==="Fundo gaveta de correr"),fr:ps.filter(p=>p.role==="front")}; };
     let r=mede(600);
     verificar(r.lat.cut.L===500 && r.fd.cut.W===500 && r.fd.cx==="fundo_gaveta" && r.fr.every(f=>f.hw.find(x=>x.grupo==="corredica").ref==="ZC500") && !r.L.notasGavetas.length,"caixa de 500 com a corrediça de 500 "+r.lat.cut.L+" "+r.fd.cut.W+" "+r.fd.cx);
     r=mede(520);
     verificar(r.lat.cut.L===450 && r.fd.cut.W===450 && r.fr.every(f=>f.profCorr===450 && f.sistemaGaveta.profundidade===450 && f.hw.some(x=>x.estimativa && x.ref==="ZC500")) && r.L.notasGavetas.some(t=>t.includes("Só para custeio")),"caixa 450 com referência superior de 500");
     const linhas=c.configDe(r.m).config.pecas;
     verificar([714,717].every(id=>linhas.find(x=>x.peca_id===id).trocas.FERRAGEM_CORREDICA==="ZC500") && linhas.find(x=>x.peca_id===716).larg===450 && linhas.find(x=>x.peca_id===714).esp===450,"medida real e referência estimada no custeio");
     r=mede(470); // cabe a de 400, que existe
     verificar(r.lat.cut.L===400 && r.fr.every(f=>f.hw.find(x=>x.grupo==="corredica").ref==="ZC400") && r.L.notasGavetas.every(t=>!/não existe/.test(t)),"corrediça de 400 "+r.lat.cut.L+JSON.stringify(r.L.notasGavetas));
     r=mede(390);
     verificar(r.fr.every(f=>f.profCorr<400 && f.hw.some(x=>x.estimativa && x.ref==="ZC400")),"menor referência superior");
     MPs.ZC500.d="CORRED. ENSAIO (400MM) SOFT";
     r=mede(600);
     verificar(r.fr.every(f=>f.profCorr===400),"medida manual que cabe tem prioridade");
     const vsmAnterior=Model.REGRAS.vsm;
     Model.REGRAS.vsm={...vsmAnterior,FERRAGEM_CORREDICA:"ZC400"};
     delete MPs.ZC500;
     r=mede(600,true);
     Model.REGRAS.vsm=vsmAnterior;
     verificar(r.fr.every(f=>f.profCorr===500 && f.hw.some(h=>h.estimativa && h.ref==="ZC400")),"sem superior usa inferior apenas no custeio "+JSON.stringify(r.fr.map(f=>[f.profCorr,f.hw.map(x=>x.ref)])));
     delete MPs.ZC400;
   }
   {
     // Lavandaria em L: dois artigos a direito (um por parede), com os módulos dentro de zonas.
     const MPs=window.MATERIAS_PRIMAS, postas=["PLC0029","PLC0056","FER0059","FER0065","FER0064","ZBAR","ZSUP","ZRES"].filter(r=>!MPs[r]);
     for(const r of postas) MPs[r]=/^PLC/.test(r)?{...MPs.PLC2,d:"ENSAIO "+r}:{un:r==="ZBAR"||r==="FER0065"?"ML":"UND",preco:5,d:"ENSAIO "+r};
     const pri=Model.REGRAS.prioridades;
     Model.REGRAS.prioridades={...pri,FERRAGEM_DOBRADICA:[{p:1,ref:"FER0015"},{p:3,ref:"FER0017"}]};
     c.ids({...Object.fromEntries(["LATERAL_2111","TETO_2100","FUNDO_2200","COSTA_INS_0000+RASGO","PRAT_AMOV[2111]+SUP_PRAT","PES","PORTA_SIMPLES+DOBRADICA+PUXADOR","FUNDO_ACABAMENTO_2222","LATERAL_ACABAMENTO_2222","TAMPO_ACABAMENTO_2222"].map((k,i)=>[k,[701,702,703,704,706,707,708,710,712,713][i]])),
       REMATE_VERTICAL_2222:720,"RODAPE_PVC/ALUM+GRAMPAS":721,"VARAO+SUPORTES":722,"FUNDO_2200+PES":723,LATERAL_2222:724,LATERAL_2011:725,LATERAL_2000:726,COSTA_ONS_0000:727});
     const linhasDe=k=>{ const m=Model.TEMPLATES[k].make();
       m.vsGrupos={FERRAGEM_PERFIL_LL:[{p:1,ref:"ZBAR"}],FERRAGEM_TERMINAIS_PERFIL_LL:[{p:1,ref:"ZSUP"}],FERRAGEM_FUNDO_ALUMINIO:[{p:1,ref:"ZRES",nome:"RESGUARDO MOD 600 (16)"}]};
       s.P.modules=[m];s.sel={type:"module",mod:m.id};s.render();
       const cfg=c.configDe(m).config, todas=[...cfg.estrutura,...cfg.pecas], n=id=>todas.filter(x=>(x.peca_id||x.ref)===id).reduce((q,x)=>q+(+x.qt||0),0);
       return {m,cfg,todas,n,subs:s.layouts.filter(l=>l.m!==m)}; };
     const e=linhasDe("lavLEsq"), canto=e.subs.find(l=>/canto/.test(l.m.name));
     verificar(e.m.w===4070 && e.m.h===2500 && e.m.d===630 && Math.round(canto.m.w)===1090,"lado esquerdo 4070 × 630 com canto de 1090 "+Math.round(canto?.m.w));
     verificar(e.n(720)===2 && e.n(708)===4 && e.n(721)===3 && e.n(722)===1 && Math.abs(e.n("FER0065")-.49)<.001 && e.n(704)===2 && e.n(714)===0,"lado esquerdo: 2 remates, 4 portas, 3 rodapés + 0,49 m, 1 varão, sem gavetas "+JSON.stringify([e.n(720),e.n(708),e.n(721),e.n(722),e.n("FER0065"),e.n(704)]));
     verificar(e.todas.find(x=>x.peca_id===720 && x.larg===550) && e.todas.find(x=>x.peca_id===708 && x.larg===537) && e.todas.find(x=>x.peca_id===722).comp==="LM","canto: painel 550 e porta 537");
     verificar(e.todas.filter(x=>x.peca_id===707).every(x=>x.trocas?.FERRAGEM_PE_NIVELADOR==="FER0059") && e.cfg.vs.MATERIAL_LATERAIS?.ref==="PLC0029" && e.cfg.vs.MATERIAL_PORTAS?.ref==="PLC0056","pés boné e ValueSet do artigo "+JSON.stringify(e.cfg.vs).slice(0,200));
     const d=linhasDe("lavLDir");
     verificar(d.m.w===1960 && d.m.d===600 && d.n(708)===2 && d.n(721)===1 && Math.abs(d.n("FER0065")-.6)<.001 && d.n("FER0064")===2 && d.n(712)===2 && d.n(713)===1 && d.n(710)===1 && d.n(706)===15,"lado direito: 2 portas, rodapé + dobra + 2 cantos, módulo aberto "+JSON.stringify([d.n(708),d.n(721),d.n("FER0065"),d.n("FER0064"),d.n(712),d.n(706)]));
     verificar(d.todas.filter(x=>x.trocas?.["*MATERIAL"]==="PLC0056").length===10,"módulo aberto todo em MDF B3002 "+d.todas.filter(x=>x.trocas?.["*MATERIAL"]==="PLC0056").length);
     verificar(["lavLEsq","lavLDir"].every(k=>s.lib.some(l=>l.fab===k && l.cat==="Lavandarias")),"lavandaria em L na biblioteca editável");
     { // mover sem arrastar: campos, passos e encosto em L no painel do artigo
       const esq=Model.TEMPLATES.lavLEsq.make(), dir=Model.TEMPLATES.lavLDir.make(); dir.rot=90; dir.x=5000;
       s.P.modules=[esq,dir]; s.sel={type:"module",mod:dir.id}; s.render();
       const botao=t=>[...document.querySelectorAll("#inspector button, aside button, button")].find(b=>b.textContent.trim()===t);
       verificar(botao("Em L à direita") && botao("+100") && document.body.textContent.includes("Mover no chão"),"painel «Mover no chão»");
       botao("Em L à direita").click();
       const f=Model.foot(s.P.modules[1]), g=Model.foot(s.P.modules[0]);
       verificar(Math.round(f.x+f.w)===Math.round(g.x+g.w) && Math.round(f.z)===Math.round(g.z+g.d),"encosto em L à direita "+JSON.stringify([f,g]));
       const x0=s.P.modules[1].x; botao("+100").click();
       verificar(s.P.modules[1].x===x0+100,"passo de 100 mm");
     }
     for(const r of postas) delete MPs[r]; Model.REGRAS.prioridades=pri;
   }
   {
     // Portas de correr FLOW 2: portas dentro do móvel, calhas pelo comprimento, carros por porta e amortecedores por roupeiro.
     const MPs=window.MATERIAS_PRIMAS, R=Model.REGRAS, pri=R.prioridades, vsm=R.vsm;
     Object.assign(MPs,{ZK235:{d:"CALHA ENSAIO FLOW (2.35m)",un:"UND",preco:1},ZK390:{d:"CALHA ENSAIO FLOW (3.90m)",un:"UND",preco:1},ZKX:{d:"CALHA OUTRA (3,9m)",un:"UND",preco:1},
       ZROD:{d:"RODIZIOS SUP/INF ENSAIO",un:"UND",preco:1},ZAM:{d:"AMORTECEDOR ENSAIO",un:"UND",preco:1},ZPX:{d:"CALHA PUX ENSAIO (2,7m)",un:"UND",preco:1}});
     R.prioridades={...pri,SISTEMA_CORRER_CALHA_SUP:[{p:1,ref:"ZK235"},{p:2,ref:"ZK390"},{p:3,ref:"ZKX"}],SISTEMA_CORRER_CALHA_INF:[{p:1,ref:"ZK235"},{p:2,ref:"ZK390"}],SISTEMA_CORRER_PUXADOR:[{p:1,ref:"ZPX"}]};
     R.vsm={...vsm,SISTEMA_CORRER_CALHA_SUP:"ZK235",SISTEMA_CORRER_CALHA_INF:"ZK235",SISTEMA_CORRER_RODIZIO_SUP:"ZROD",SISTEMA_CORRER_RODIZIO_INF:"ZROD",SISTEMA_CORRER_AMORTECEDOR:"ZAM",SISTEMA_CORRER_PUXADOR:"ZPX"};
     c.ids({LATERAL_2111:601,TETO_2100:602,FUNDO_2200:603,COSTA_ONS_0000:604,PORTA_SIMPLES:730,CALHA_SUP_SISTEMA_CORRER:731,CALHA_INF_SISTEMA_CORRER:732,RODAS_PORTA_CORRER_SUP:733,RODAS_PORTA_CORRER_INF:734,AMORTECEDOR_PORTA_CORRER_SUP:735,PUXADOR_PORTA_CORRER:736,PUXADOR:737,"VARAO+SUPORTES":738,"PRAT_AMOV[2111]+SUP_PRAT":739,"RODAPE_AGL[2000]":740,RODAPE:741,REMATE_VERTICAL_2222:742,ENCHIMENTO_GUARNICAO_2200:743,GUARNICAO_PRODUZIDA_2222:744,CALHA_PORTA_CORRER_U:745});
     const corre=(w,n,pux,aro,mais)=>{ const m=Model.TEMPLATES.roupeiro_correr.make(); m.w=w; const pc=m.estrutura.find(o=>o.tipo==="portas_correr"); pc.p.n=n; if(pux) pc.p.pux=pux; Object.assign(pc.p,mais||{});
       if(aro) { pc.p.aro="S"; m.h=2456; m.estrutura.find(o=>o.tipo==="rodape").p.alt=118; Model.addInst(m,"rodateto",{alt:50}); }
       s.P.modules=[m];s.sel={type:"module",mod:m.id};s.render();
       const L=s.layouts[0].L, portas=L.parts.filter(p=>p.role==="door"&&p.cut), r=c.configDe(m), todas=[...r.config.estrutura,...r.config.pecas];
       return {m,L,portas,todas,config:r.config,avisos:r.avisos||[],l:id=>todas.find(x=>x.peca_id===id)}; };
     let r=corre(1800,2);
     const esp=19, li=1800-2*esp;
     verificar(r.portas.length===2 && Math.round(r.portas[0].cut.W)===Math.round((li+20)/2) && Math.abs(r.portas[1].x-r.portas[0].x-(r.portas[0].cut.W-20))<1,"2 portas com 20 mm de sobreposição "+JSON.stringify(r.portas.map(p=>[Math.round(p.cut.L),Math.round(p.cut.W),Math.round(p.x)])));
     verificar(r.l(730)?.qt===2 && r.l(730).larg===Math.round((li+20)/2) && r.l(731)?.qt===2 && r.l(731)?.trocas.SISTEMA_CORRER_CALHA_SUP==="ZK235" && r.l(732)?.qt===2 && r.l(733)?.qt===2 && !r.l(734) && r.l(735)?.qt===2 && !r.l(736) && !r.l(737),"FLOW 2 no custeio "+JSON.stringify(r.todas.filter(x=>x.peca_id>=730&&x.peca_id<=737))+JSON.stringify(r.avisos));
     { const [pf,pt]=r.portas, e=pf.d; // 1.a porta a frente (7,75 da frente), 9 entre filas, 13 ate ao interior
       verificar(Math.abs(pf.z+e-(r.m.d-7.75))<0.01 && Math.abs(pf.z-(pt.z+e)-9)<0.01 && Math.abs(pt.z-(r.m.d-(7.75+2*e+9+13))-13)<0.01,"profundidades FLOW 2 "+JSON.stringify([pf.z,pt.z,e,r.m.d]));
       { const nome=n=>r.L.parts.filter(p=>p.name===n), cs=nome("Calha superior"), ci=nome("Calha inferior"), am=nome("Amortecedor");
         verificar(cs.length===2 && ci.length===2 && am.length===4 && !cs.concat(ci,am).some(p=>p.cut) && cs.every(p=>p.y>=pf.y+pf.h) && ci.every(p=>p.y+p.h<=pf.y) && pf.door.pux==="N" && pf.door.n===2,"calhas e amortecedores desenhados "+JSON.stringify([cs.length,ci.length,am.length])); }
       verificar(r.avisos.some(a=>/faltam 4 esticadores/.test(a)) && !r.avisos.some(a=>/de largura|Wave/.test(a)),"lembrete dos esticadores "+JSON.stringify(r.avisos));
       const op=(r.config.operacoes||[]).filter(o=>o.descricao==="MONTAGEM PORTA CORRER");
       verificar(op.length===1 && op[0].minutos===30 && op[0].qt===2 && op[0].maquina==="MANUAL","montagem: 30 min por porta de correr "+JSON.stringify(r.config.operacoes));
       const tinha=MPs.FER0211; MPs.FER0211={d:"ESTICADOR ENSAIO 2290",un:"UND",preco:1,comp:2290}; const r2=corre(1800,2), r3=corre(1800,2,null,null,{est:"N"}), r4=corre(1800,2,"C",null,{est:"S"}), r5=corre(1200,2);
       if(tinha) MPs.FER0211=tinha; else delete MPs.FER0211;
       verificar(r2.todas.some(x=>x.ref==="FER0211" && x.qt===4 && !x.peca_id) && !r2.avisos.some(a=>/esticadores/.test(a)) && r2.portas[0].door.est===2 && r2.portas[0].door.estL===2290,"esticadores no custeio e no 3D: 2 por porta acima de 600 mm "+JSON.stringify(r2.todas.filter(x=>x.ref==="FER0211"))+JSON.stringify(r2.avisos));
       verificar(!r3.todas.some(x=>x.ref==="FER0211") && !r3.avisos.some(a=>/esticadores/.test(a)) && r3.portas[0].door.est===0,"«Sem esticadores»: nem linha nem aviso");
       verificar(r4.todas.some(x=>x.ref==="FER0211" && x.qt===4),"«Com esticadores» com a calha puxador: entram na mesma");
       verificar(r5.todas.some(x=>x.ref==="FER0211" && x.qt===2) && r5.portas[0].door.est===1,"porta até 600 mm: 1 esticador ao centro "+JSON.stringify(r5.todas.filter(x=>x.ref==="FER0211"))); }
     r=corre(2700,3,"C");
     verificar(r.avisos.some(a=>/Wave \/ Style pede portas de 16/.test(a)) && !r.avisos.some(a=>/esticadores/.test(a)),"calha puxador com porta de 19 avisa "+JSON.stringify(r.avisos));
     verificar(corre(2600,2).avisos.some(a=>/acima dos 1100 mm/.test(a)) && corre(1500,4).avisos.some(a=>/abaixo dos 400 mm/.test(a)),"limites de largura da porta");
     verificar(r.portas.length===3 && r.l(730).qt===3 && r.l(731).trocas.SISTEMA_CORRER_CALHA_SUP==="ZK390" && r.l(732).trocas.SISTEMA_CORRER_CALHA_INF==="ZK390" && r.l(733).qt===3 && r.l(735).qt===3 && r.l(736).qt===6 && r.l(736).trocas.SISTEMA_CORRER_PUXADOR==="ZPX","3 portas: calha de 3,90 m, amortecedores 3, 2 calhas puxador por porta "+JSON.stringify(r.todas.filter(x=>x.peca_id>=730&&x.peca_id<=737)));
     r=corre(3600,4,"E");
     verificar(r.portas.length===4 && r.l(730).qt===4 && r.l(737).qt===4 && !r.l(736) && Math.round(r.portas[0].cut.W)===Math.round((3600-2*esp+60)/4),"4 portas com puxador de embutir "+JSON.stringify(r.portas.map(p=>Math.round(p.cut.W))));
     { // Aro (medidas do RP_CORRER_02 do imos): LI = L - 40, HI = H - 118 - 50; guarnições verticais e enchimentos das calhas no custeio.
       r=corre(1970,2,null,true);
       const pk=k=>r.L.parts.find(p=>String(p.key).endsWith(k)&&p.cut), gv=[pk(":gvE"),pk(":gvD")], eb=pk(":enB"), ec=pk(":enC"), lat=r.L.parts.find(p=>p.tipo==="lateral"&&p.cut), rod=r.L.parts.find(p=>p.tipo==="rodape"&&p.cut);
       verificar(r.portas.length===2 && Math.round(r.portas[0].cut.W)===975 && Math.round(r.portas[0].cut.L)===2276 && Math.abs(r.portas[0].x-20)<0.01 && Math.abs(r.portas[0].y-124)<0.01,"aro: portas entre as guarnições, do rodapé ao rodateto "+JSON.stringify(r.portas.map(p=>[Math.round(p.cut.L),Math.round(p.cut.W),p.x,p.y])));
       verificar(gv.every(p=>p && Math.round(p.cut.L)===2456 && Math.round(p.cut.W)===160) && gv[0].x===0 && Math.abs(gv[1].x+gv[1].w-1970)<0.01 && eb && Math.round(eb.cut.L)===1930 && Math.abs(eb.y+eb.h-118)<0.01 && ec && Math.round(ec.cut.L)===1930 && Math.round(ec.cut.W)===160 && Math.abs(ec.y-2406)<0.01,"aro: guarnições verticais e enchimentos "+JSON.stringify([gv,eb,ec].flat().map(p=>p&&[p.x,p.y,p.z,p.w,p.h,p.d])));
       verificar(lat && Math.abs(lat.x-20)<0.01 && rod && Math.round(rod.cut.L)===1930 && Math.abs(rod.z+rod.d-r.m.d)<0.01,"aro: caixote entre as guarnições e rodapé à frente "+JSON.stringify([lat&&lat.x,rod&&[rod.cut.L,rod.z,rod.d]]));
       verificar(r.todas.filter(x=>x.peca_id===742).length===2 && r.todas.filter(x=>x.peca_id===743).length===2 && r.l(742).comp===2456 && r.l(742).larg===160 && r.l(731).qt===2,"aro no custeio "+JSON.stringify(r.todas.filter(x=>x.peca_id>=742)));
       { // 12.19j: enchimento maior do que a placa parte-se sozinho (1:1) e cada pedaco vai ao custeio
         const mpE=Model.MP[eb.mat]; verificar(mpE,"enchimento com materia-prima "+eb.mat);
         const gu={comp:mpE.comp,larg:mpE.larg}; Object.assign(mpE,{comp:1500,larg:1200});
         const r2=corre(1970,2,null,true), ps=r2.L.parts.filter(p=>/:en[BC]:dv\d$/.test(String(p.key)));
         verificar(ps.length===4 && ps.every(p=>Math.round(p.cut.L)===965) && !r2.L.parts.some(p=>/:en[BC]$/.test(String(p.key))) && r2.todas.filter(x=>x.peca_id===743).length===4 && r2.todas.filter(x=>x.peca_id===743).every(x=>x.comp===965),"enchimentos partidos em 2 "+JSON.stringify(ps.map(p=>[p.key,p.x,p.cut.L])));
         Object.assign(mpE,gu); }
       r=corre(1800,2); verificar(!r.L.parts.some(p=>/:gv|:en[BC]/.test(String(p.key))) && !r.l(742),"sem aro: nada muda"); }
     R.vsm={...R.vsm,SISTEMA_CORRER_RODIZIO_INF:"ZKX"}; r=corre(1800,2);
     verificar(r.l(734) && r.l(734).qt===4 && r.l(733).qt===2,"rodízio de baixo avulso: 2 por porta, à parte do conjunto de cima "+JSON.stringify([r.l(733),r.l(734)]));
     MPs.ZCA={d:"AMORTECEDOR ENSAIO (CONJ ESQ/DIR)",un:"UND",preco:1}; R.vsm={...R.vsm,SISTEMA_CORRER_RODIZIO_SUP:"ZCA"}; r=corre(1800,2);
     verificar(r.l(733).qt===2 && !r.l(735),"rodízio de cima que já é o conjunto com amortecedor: 1 por porta e sem linha de amortecedor "+JSON.stringify([r.l(733),r.l(735)]));
     R.vsm={...R.vsm,SISTEMA_CORRER_RODIZIO_SUP:"ZROD",SISTEMA_CORRER_RODIZIO_INF:"ZROD"};
     { // amortecedor FLOW 2: 1 conjunto por calha de cima (2), seja qual for o n.º de portas
       const d0=MPs.ZAM.d; MPs.ZAM.d="AMORTECEDOR FLOW 2 ENSAIO (CONJ ESQ/DIR)"; r=corre(2700,3); MPs.ZAM.d=d0;
       verificar(r.l(735).qt===2,"amortecedor FLOW 2: 1 conjunto por calha de cima "+JSON.stringify(r.l(735))); }
     { // puxador de embutir: o 1.º «PUXADOR…» da linha SISTEMA_CORRER_PUXADOR; redondo (TAP) ou retangular no 3D; a calha continua a ser a calha
       MPs.ZTAP={d:"PUXADOR EMBUTIR ENSAIO TAP Ø60 MM",un:"UND",preco:1,comp:60}; MPs.ZCUB={d:"PUXADOR EMBUTIR ENSAIO CUBIC 160 MM",un:"UND",preco:1,comp:160};
       const p0=R.prioridades; R.prioridades={...p0,SISTEMA_CORRER_PUXADOR:[{p:1,ref:"ZPX"},{p:9,ref:"ZTAP"}]};
       r=corre(1800,2,"E"); const hw=r.L.parts.flatMap(p=>p.hw||[]).filter(x=>["puxador","calha_puxador"].includes(x.grupo));
       verificar(r.l(737).qt===2 && r.l(737).trocas.FERRAGEM_PUXADOR==="ZTAP" && !r.l(736) && r.portas[0].door.puxR===true && r.portas[0].door.puxD===60 && hw.length===1,"puxador de embutir TAP: redondo no 3D e no custeio "+JSON.stringify([r.l(737),r.portas[0].door,hw]));
       { const m=Model.TEMPLATES.roupeiro_correr.make(), pc=m.estrutura.find(o=>o.tipo==="portas_correr"); pc.p.pux="E"; pc.ferr={puxador:{ref:"ZCUB"}}; s.P.modules=[m]; s.sel={type:"peca",mod:m.id,inst:pc.id}; s.render();
         const cf=c.configDe(m), td=[...cf.config.estrutura,...cf.config.pecas], px=td.find(x=>x.peca_id===737), porta=s.layouts[0].L.parts.find(p=>p.role==="door"&&p.cut);
         verificar(px && px.trocas.FERRAGEM_PUXADOR==="ZCUB" && porta.door.puxR===false && [...document.querySelectorAll(".frow .fn b")].some(b=>/Puxador de embutir/.test(b.textContent)) && ![...document.querySelectorAll(".frow .fn b")].some(b=>/Calha puxador/.test(b.textContent)),"puxador escolhido no painel (CUBIC): retangular, e o painel mostra só as ferragens que entram "+JSON.stringify([px,porta.door])); }
       r=corre(1800,2,"C"); verificar(r.l(736).qt===4 && r.l(736).trocas.SISTEMA_CORRER_PUXADOR==="ZPX" && !r.l(737),"calha puxador: não apanha o puxador de embutir da mesma linha "+JSON.stringify(r.l(736)));
       R.prioridades=p0; delete MPs.ZTAP; delete MPs.ZCUB; }
     { // calha U de reforço: pela regra entra em baixo com o rodízio FER0056 e em cima com o FER0055; ao metro, a largura da porta
       const t56=MPs.FER0056, t55=MPs.FER0055; MPs.FER0056={d:"RODIZIOS INF. RODA MACHO FINA",un:"UND",preco:1}; MPs.FER0055={d:"AMORTECEDOR SLOWMOVE (CONJ ESQ/DIR)",un:"UND",preco:1}; MPs.ZCU={d:"CALHA U ENSAIO (2,35m)",un:"ML",preco:1,comp:2350};
       const v0=R.vsm; R.vsm={...v0,SISTEMA_CORRER_CALHA_U:"ZCU"}; r=corre(1800,2);
       verificar(!r.l(745) && !r.portas[0].door.cuS && !r.portas[0].door.cuI,"rodízios FLOW 2: sem calha U");
       { // 12.19k: calha puxador Wave / Style pede sempre a calha U em cima e em baixo (regra do Paulo, 31-12-2026)
         r=corre(1800,2,"C"); const cw=r.todas.filter(x=>x.peca_id===745);
         verificar(cw.reduce((t,x)=>t+x.qt,0)===4 && cw.every(x=>x.comp===Math.round((li+20)/2) && x.trocas.SISTEMA_CORRER_CALHA_U==="ZCU") && r.portas[0].door.cuS && r.portas[0].door.cuI,"calha puxador Wave / Style: calha U em cima e em baixo no custeio "+JSON.stringify(cw));
         r=corre(1800,2,"C",null,{cu:"N"}); verificar(!r.l(745) && !r.portas[0].door.cuS,"Wave / Style com calha U «Sem»: vale a escolha do painel");
         r=corre(1800,2,"E"); verificar(!r.l(745),"puxador de embutir com rodízios FLOW 2: sem calha U"); }
       R.vsm={...R.vsm,SISTEMA_CORRER_RODIZIO_INF:"FER0056"}; r=corre(1800,2); const cu=r.todas.filter(x=>x.peca_id===745);
       verificar(cu.length===1 && cu[0].qt===2 && cu[0].comp===Math.round((li+20)/2) && cu[0].trocas.SISTEMA_CORRER_CALHA_U==="ZCU" && r.portas[0].door.cuI && !r.portas[0].door.cuS,"calha U em baixo com o rodízio FER0056 "+JSON.stringify(cu));
       R.vsm={...R.vsm,SISTEMA_CORRER_RODIZIO_SUP:"FER0055"}; r=corre(1800,2);
       verificar(r.todas.filter(x=>x.peca_id===745).reduce((t,x)=>t+x.qt,0)===4 && r.portas[0].door.cuS && r.portas[0].door.cuI,"calha U em cima e em baixo com FER0055 + FER0056 "+JSON.stringify(r.todas.filter(x=>x.peca_id===745)));
       r=corre(1800,2,null,null,{cu:"N"}); verificar(!r.l(745) && !r.portas[0].door.cuI,"«Sem» calha U: não entra");
       R.vsm={...v0,SISTEMA_CORRER_CALHA_U:"ZCU"}; r=corre(1800,2,null,null,{cu:"C"}); verificar(r.l(745) && r.l(745).qt===2 && r.portas[0].door.cuS && !r.portas[0].door.cuI,"calha U «Em cima» escolhida à mão");
       R.vsm=v0; delete MPs.ZCU; if(t56) MPs.FER0056=t56; else delete MPs.FER0056; if(t55) MPs.FER0055=t55; else delete MPs.FER0055; }
     { // aro com guarnição «L»: escolhido no painel, o rodapé e o rodateto da frente passam a «Guarnição Produzida [2222]» de 70
       const m=Model.TEMPLATES.roupeiro_correr.make(); s.P.modules=[m]; const pc=m.estrutura.find(o=>o.tipo==="portas_correr"); s.sel={type:"peca",mod:m.id,inst:pc.id}; s.render();
       const bt=[...document.querySelectorAll("button")].find(b=>/guarnição «L»/.test(b.textContent)); bt&&bt.click();
       const rp=m.estrutura.find(o=>o.tipo==="rodape"), rt=m.estrutura.find(o=>o.tipo==="rodateto"), cf=c.configDe(m), td=[...cf.config.estrutura,...cf.config.pecas], g=td.filter(x=>x.peca_id===744);
       verificar(!!bt && pc.p.aro==="G" && rp.vm==="GUARNICAO_PRODUZIDA_2222" && +rp.p.alt===70 && rt && rt.vm==="GUARNICAO_PRODUZIDA_2222" && +rt.p.alt===70 && g.length===2 && td.filter(x=>x.peca_id===742).length===2 && td.filter(x=>x.peca_id===743).length===2,"aro com guarnição L "+JSON.stringify([pc.p.aro,rp.vm,rp.p.alt,rt&&rt.vm,g])); }
     { // material por defeito das portas de correr: a linha «Material Portas Correr» do ValueSet, quando existe
       const v1=R.vsm; MPs.ZP16={d:"MDF ENSAIO 16MM",tipo:"PLACAS",un:"M2",preco:1,esp:16};
       r=corre(1800,2); const m0=r.portas[0].mat; verificar(m0!=="ZP16" && !(r.l(730).trocas||{})["*MATERIAL"],"sem a linha: a porta de correr fica no material das frentes "+m0);
       R.vsm={...v1,MATERIAL_PORTAS_CORRER:"ZP16"}; r=corre(1800,2,"C");
       verificar(r.portas.every(p=>p.mat==="ZP16" && p.cut.T===16) && r.l(730).trocas["*MATERIAL"]==="ZP16" && !r.avisos.some(a=>/16 mm/.test(a)),"porta de correr no «Material Portas Correr» (16 mm), também no custeio "+JSON.stringify(r.l(730).trocas));
       R.vsm=v1; delete MPs.ZP16; }
     // Ensaio desligado (Martelo instalado): as portas de correr não vão para o custeio, só o aviso.
     { // 12.19h: calha maior do que todas as barras -> a barra mais curta com menos emendas; calhas seguem o artigo; bloco de gavetas sem recuo
       r=corre(4460,5); verificar(r.l(731).trocas.SISTEMA_CORRER_CALHA_SUP==="ZK235" && r.l(731).qt===4 && r.l(732).qt===4 && r.avisos.some(a=>/2 barras de 2350 mm/.test(a)),"4460: 4 + 4 calhas de 2,35 m "+JSON.stringify([r.l(731),r.avisos]));
       r.m.x=1000; r.m.elev=50; s.render(); const rl=s.layouts[0].L.parts.filter(p=>p.kind==="rail" && /^Calha/.test(p.name)), pt=s.layouts[0].L.parts.find(p=>p.role==="door");
       verificar(rl.length===4 && rl.every(p=>p.x>=1000 && p.x<pt.x+1 && p.y>=50),"calhas no sitio com o artigo deslocado "+JSON.stringify(rl.map(p=>[p.x,p.y])));
       const mc=Model.TEMPLATES.roupeiro_correr.make(), bl=Model.artigo({name:"bloco",w:800,h:610,d:500,estrutura:[Model.inst("gavetas_ext",{n:3})]});
       bl.root={id:"vzz1",dir:"d",sizes:[75,null],ratio:[1,1],virt:true,kids:[{id:"vzz2",items:[]},{id:"vzz3",items:[]}]}; mc.root.sub=bl;
       Model.regraCorrer({modules:[mc]}); const z1=bl.root.sizes[0]; bl.root.sizes[0]=75; Model.regraCorrer({modules:[mc]});
       verificar(z1===30 && bl.root.sizes[0]===75 && bl.recCorrer,"bloco de gavetas num roupeiro de correr: recuo da frente a 30, uma so vez "+z1); 
       { // 12.19j: Altura / Largura / Profundidade aceitam uma conta; guarda-se a conta, vale o resultado
         const antes=s.P.modules, selA=s.sel, mf=Model.artigo({name:"conta",w:1200,h:2400,d:600,estrutura:Model.caixa({portas:2})});
         const campo=n=>[...document.querySelectorAll("#inspector label")].find(l=>l.firstChild.textContent===n);
         const poe=(n,v)=>{const i=campo(n).querySelector("input");i.value=v;i.dispatchEvent(new Event("change"));};
         s.P.modules=[mf];s.sel={type:"module",mod:mf.id};s.render();
         poe("Largura L","4460-650");
         verificar(mf.w===3810 && mf.fx.w==="4460-650" && campo("Largura L").querySelector("input").value==="3810" && campo("Largura L").textContent.includes("4460-650"),"largura por conta "+mf.w+" "+JSON.stringify(mf.fx));
         poe("Largura L","abc+");
         verificar(mf.w===3810 && mf.fx.w==="4460-650","conta invalida nao mexe na largura");
         poe("Largura L","2000");
         verificar(mf.w===2000 && !mf.fx.w && !campo("Largura L").textContent.includes("ƒ"),"numero simples tira a conta");
         poe("Altura A","2550-70*2");mf.h=2000;s.render();
         verificar(!mf.fx.h && campo("Altura A").querySelector("input").value==="2000","medida mudada por fora: a conta deixa de valer");
         s.P.modules=antes;s.sel=selA;s.render(); }
     }
     R.correrNoCusteio=false; r=corre(1800,2);
     verificar(!r.l(730) && !r.l(731) && !r.l(733) && !r.l(735) && r.avisos.some(a=>/fora da biblioteca/.test(a)),"ensaio desligado: portas de correr fora da biblioteca "+JSON.stringify(r.avisos));
     delete R.correrNoCusteio;
     c.ids({...Object.fromEntries(["LATERAL_2111","TETO_2100","FUNDO_2200","COSTA_INS_0000+RASGO","PRAT_AMOV[2111]+SUP_PRAT","PES","PORTA_SIMPLES+DOBRADICA+PUXADOR","FUNDO_ACABAMENTO_2222","LATERAL_ACABAMENTO_2222","TAMPO_ACABAMENTO_2222"].map((k,i)=>[k,[701,702,703,704,706,707,708,710,712,713][i]])),
       REMATE_VERTICAL_2222:720,"RODAPE_PVC/ALUM+GRAMPAS":721,"VARAO+SUPORTES":722,"FUNDO_2200+PES":723,LATERAL_2222:724,LATERAL_2011:725,LATERAL_2000:726,COSTA_ONS_0000:727});
     R.prioridades=pri; R.vsm=vsm; for(const k of ["ZK235","ZK390","ZKX","ZROD","ZAM","ZPX"]) delete MPs[k];
   }
   {
     const obj=Model.TEMPLATES.lavObjMaq.make(); s.P.modules=[obj];s.sel={type:"module",mod:obj.id};s.render();
     verificar(s.layouts.some(l=>l.L.maquina && l.L.maquina.w===600) && !s.layouts.flatMap(l=>l.L.parts).some(p=>p.cut),"objeto máquina: desenho sem peças");
     let recusou=false; try{c.configDe(obj);}catch(e){recusou=/só desenho/.test(e.message);}
     verificar(recusou,"objeto máquina não vai para o custeio");
   }
   {
     // Tipo de vidro do tampo: escolhe-se entre os vidros ao m² das Matérias-Primas.
     Model.MP.VA={d:"VIDRO A",tipo:"VIDRO",un:"M2",preco:20};Model.MP.VB={d:"VIDRO B",tipo:"VIDRO",un:"M2",preco:30};Model.MP.VC={d:"ARESTA VIDRO",tipo:"VIDRO",un:"ML",preco:3};
     const ilha=Model.artigo({name:"Ilha",w:1640,h:1000,d:650,estrutura:Model.caixa({rod:0}),tampoJF:"duplo",avulsas:[{ref:"VA",q:1,vidroJF:"E"},{ref:"VA",q:1,vidroJF:"D"}]});
     s.P.modules=[ilha];s.sel={type:"module",mod:ilha.id};s.render();
     const sv=document.querySelector('select[aria-label="Tipo de vidro do tampo"]');
     verificar(sv && Array.from(sv.options).some(o=>o.value==="VB") && !Array.from(sv.options).some(o=>o.value==="VC"),"lista de vidros ao m²");
     sv.value="VB";sv.onchange();
     verificar(ilha.avulsas.every(a=>a.ref==="VB") && c.configDe(ilha).config.estrutura.filter(x=>x.ref==="VB").length===2,"o vidro escolhido segue para o custeio");
     delete Model.MP.VA;delete Model.MP.VB;delete Model.MP.VC;
   }
   s.P.modules=antes.mods;Model.REGRAS.prioridades=antes.pri;c.ids({});
 }
 Model.REGRAS.ops.FERRAGEM_DOBRADICA=[{p:3,ref:"FER0017"},{p:1,ref:"FER0015"}];
 c.ids({"COSTA_ONS_0000":507,"LATERAL_2011":501,"REMATE_VERTICAL_2222":502,"PES":503,"PORTA_SIMPLES+DOBRADICA+PUXADOR":504,
   "PRAT_AMOV[2111]+SUP_PRAT":505,"VARAO+SUPORTES":506});
 for(const lado of ["E","D"]) {
   const canto=Model.TEMPLATES["canto"+lado].make();
   canto.vsChaves={MATERIAL_LATERAIS:"PLC1"};
   s.P.modules=[canto];s.sel={type:"module",mod:canto.id};s.render();
   const ps=s.layouts[0].L.parts,porta=ps.find(p=>p.role==="door"),rem=ps.find(p=>p.tipo==="remate_v"),
     cego=ps.find(p=>p.name==="Lateral do canto cego");
   verificar(cego?.mat==="PLC1" && rem?.w===150 && porta.w>400 && porta.w<420 && porta.h>2500,"medidas canto "+lado+" "+[cego?.mat,rem?.w,porta?.w,porta?.h]);
   verificar((lado==="E"?cego.x<porta.x:cego.x>porta.x) && porta.door.hinge===(lado==="E"?"L":"R"),"espelho");
   verificar(ps.filter(p=>p.kind==="pe").length===6,"seis pés");
   const cfg=c.configDe(canto).config;
   verificar(cfg.estrutura.some(p=>p.peca_id===501 && p.larg===Math.round(cego.w)) &&
     cfg.estrutura.some(p=>p.peca_id===502 && p.larg===150) &&
     cfg.estrutura.some(p=>p.peca_id===504 && p.trocas?.FERRAGEM_DOBRADICA==="FER0017") && cfg.estrutura.some(p=>p.peca_id===507) && cfg.estrutura.filter(p=>p.peca_id===501).length===3,"canto custeio "+JSON.stringify(cfg.estrutura));
   verificar(cfg.pecas.filter(p=>p.peca_id===505 && p.comp<500).length===3 && cfg.pecas.some(p=>p.peca_id===506),"meias prateleiras "+JSON.stringify(cfg.pecas));
 }
 {
   const rp=Model.artigo({w:1800,h:2500,d:600,root:Model.cols(2)});
   const direita=rp.root.kids[1].sub=Model.artigo({root:Model.cols(2)});
   const nicho=direita.root.kids[0].sub=Model.artigo({estrutura:Model.caixa({portas:0})});
   const ch="MATERIAL_PAINEL_ACABAMENTO", decor="AGL_MLM_SONAE_CARVALHO_M6342_19MM";
   for(const p of nicho.estrutura) p.mat="=@"+ch;
   rp.martelo={item_id:808};rp.vsChaves={[ch]:"PLC1"};
   Model.REGRAS.opsItem[808]={[ch]:[{ref:"PLC1",p:1,nome:decor}]};
   s.P.modules=[rp];s.sel=null;s.render();
   const salvo=JSON.parse(JSON.stringify(c.configDe(rp).config.desenho));
   verificar(Object.values(salvo.texturas3d||{}).includes(decor) && !salvo.vsLocal,"descrição perdida no desenho");
   delete Model.REGRAS.opsItem[808];
   const nomes=()=>Model.layout(s.P,salvo).subs.flatMap(l=>l.L.parts).filter(p=>p.mod===nicho.id && p.cut).map(p=>p.nomeLocal);
   verificar(nomes().length>=5 && nomes().every(n=>n===decor),"reabrir nicho sem dados da edição local");
   Model.REGRAS.opsItem[808]={[ch]:[{ref:"PLC1",p:1,nome:"H1307/ST19"}]};
   verificar(nomes().every(n=>n==="H1307/ST19"),"atualização da descrição do item");
   delete Model.REGRAS.opsItem[808];
   salvo.vsChaves[ch]="PLC2";
   verificar(!nomes().includes(decor),"textura antiga noutra referência");
 }
 {
   const portasJ=Model.artigo({w:1800,h:2400,d:600,root:Model.cols(3)});
   portasJ.root.virt=true;
   const gruposJ=portasJ.root.kids.map((n,i)=>{
     n.sub=Model.artigo({estrutura:Model.caixa({portas:2})});
     const portas=n.sub.estrutura.find(o=>o.tipo==="portas");
     portas.ferr.puxador={ref:i===2?"FER0105":"FER0103"};
     return portas;
   });
   s.P.modules=[portasJ];
   s.sel={type:"peca",mod:portasJ.root.kids[0].sub.id,inst:gruposJ[0].id};s.render();
   const mudarJ=v=>{
     const campo=[...document.querySelectorAll("label.fld")].find(l=>l.textContent.startsWith("Altura a partir do chão")).querySelector("input");
     campo.value=v;campo.dispatchEvent(new Event("change"));
     verificar(document.querySelector("#askdlg").open,"pergunta J");
   };
   mudarJ(750);
   document.querySelector("#askdlg button.ghost").click();
   verificar(gruposJ[0].p.pj_a===750 && !gruposJ[1].p.pj_a,"apenas primeira porta");
   mudarJ(800);
   document.querySelector("#askdlg button.primary").click();
   verificar(gruposJ[1].p.pj_a===800 && !gruposJ[2].p.pj_a,"propagação só a J");
   const rv=Model.REGRAS.ops;
   rv.FERRAGEM_VARAO=[{p:2,ref:"FER0017"},{p:1,ref:"FER0038"}];
   rv.FERRAGEM_SUPORTE_LATERAL_VARAO=[{p:1,ref:"FER0122"},{p:2,ref:"FER0121"}];
   const aberto=Model.artigo({estrutura:Model.caixa({gav:2}),root:Model.leaf([Model.item("varao",1500)])});
   for(const [ref,barra,sup] of [["PLC1","FER0038","FER0122"],["PLC2","FER0017","FER0121"]]) {
     aberto.vsChaves={MATERIAL_LATERAIS:ref};
     const ferr=Model.layout(s.P,aberto).parts.find(p=>p.kind==="varao").hw;
     verificar(ferr.some(f=>f.ref===barra)&&ferr.some(f=>f.ref===sup),"prioridade de varão "+ref);
   }
   const roupeiro=Model.artigo({estrutura:Model.caixa({portas:2,rodateto:70}),root:Model.leaf([Model.item("varao",1500)])});
   const door=roupeiro.estrutura.find(x=>x.tipo==="portas");
   verificar(door.p.cobre_b==="S" && door.p.cobre_c==="S","cobertura predefinida");
   const remate=Model.addInst(roupeiro,"remate_v",{lado:"E"}).inst;
   verificar(remate.vm==="REMATE_VERTICAL_2222" && remate.p.lr===100 && remate.p.rodar==="S","remate de parede");
   for(const ref of ["PLC1","PLC2"]) {
     const artigo=Model.reid(Model.clone(roupeiro));
     artigo.vsChaves={MATERIAL_LATERAIS:ref};
     s.P.modules=[artigo];s.sel={type:"module",mod:artigo.id};s.render();
     document.querySelector('input[aria-label="Portas de abrir"]').click();
     const aviso=document.querySelector("#askdlg");
     verificar(aviso.open===(ref==="PLC2"),"aviso de varão ao tirar portas "+ref);
     if(aviso.open) {verificar(aviso.textContent.includes("Silk preto"),"notificação Silk");aviso.close();}
   }
   delete rv.FERRAGEM_VARAO;delete rv.FERRAGEM_SUPORTE_LATERAL_VARAO;
 }
 {
   const pr=Model.item("prateleira",400),art=Model.artigo({estrutura:Model.caixa({pes:75,portas:2}),root:Model.leaf([pr])});
   const porta=art.estrutura.find(x=>x.tipo==="portas"),base=art.estrutura.find(x=>x.tipo==="fundo");
   base.vm="FUNDO[2000]+PES";
   pr.vm="PRAT_AMOV[2111]+SUP_PRAT";
   const antes=Model.REGRAS.montagem;
   Model.REGRAS.montagem={
     [Model.REGRAS.variante(porta,"portas").cod]:{dobradica:{expr:"7 if COMP > 2400 else 3"}},
     [base.vm]:{pe:{expr:"8 if LARG > 300 else 4"}},
     [pr.vm]:{suporte:{expr:"2.5 if MEDIDA_TOPO > 400 else 2",dim:"LARG",porTopo:true,topos:2}}
   };
   s.P.modules=[art];s.sel={type:"module",mod:art.id};s.render();
   const partesTeste=()=>s.layouts[0].L.parts;
   const total=g=>partesTeste().flatMap(p=>p.hw).reduce((n,h)=>n+(h.grupo===g?h.q:0),0);
   verificar(total("dobradica")===14 && total("suporte")===6 && partesTeste().filter(p=>p.kind==="pe").length===8,"regras dos Itens");
   verificar(!s.warns.some(w=>w.text.includes("empeno")),"sem aviso de empeno");
   s.sel={type:"peca",mod:art.id,inst:porta.id};s.render();
   verificar(document.body.textContent.includes("Itens · 7 if COMP"),"fórmula da biblioteca no painel");
   porta.ferr.dobradica={q:4};art.d=350;s.render();
   verificar(document.body.textContent.includes("Quantidade manual"),"indicação manual");

   verificar(total("dobradica")===8 && total("suporte")===4,"quantidade manual e profundidade");
   const previsto={config:{},ferragensPrevistas:[{grupo:"suporte",q:6}]};
   verificar(c.conferirGavetas(previsto,[{vs:"FERRAGEM_SUPORTE_PRATELEIRA",qt:6}]).length===0,"confere suportes");
   verificar(c.conferirGavetas(previsto,[{cod:"SUP_PRAT",qt:4}]).some(x=>x.includes("desenho 6 / custeio 4")),"aviso suportes");
   verificar(c.conferirGavetas(previsto,[{cod:"SUP_PRAT",qt:null}]).some(x=>x.includes("por confirmar")),"quantidade em falta");
   Model.REGRAS.montagem[pr.vm].suporte.expr="1 / 0";
   s.render();
   verificar(s.warns.some(w=>w.text.includes("Quantidade provisória")),"regra inválida visível");
   for(const tipo of ["gaveta_int","gavetas_ext"]) {
     const gv=Model.artigo({estrutura:Model.caixa(tipo==="gavetas_ext"?{gav:2}:{}),root:Model.leaf([])});
     if(tipo==="gaveta_int") gv.root.items.push(Model.item(tipo,300));
     const obj=gv.estrutura.find(x=>x.tipo===tipo)||gv.root.items[0];
     const cod=Model.REGRAS.variante(obj,tipo).cod;
     for(const lateral of ["0000","2011"]) {
       Model.REGRAS.montagem={[cod]:{lateral}};
       s.P.modules=[gv];s.sel={type:"module",mod:gv.id};s.render();
       const lados=partesTeste().filter(p=>p.role==="drawerbox" && /Lateral/.test(p.name));
       verificar(lados.length===(tipo==="gaveta_int"?2:4) && lados.every(p=>p.cut.o===lateral),"orla "+tipo+" "+lateral);
     }
   }
   Model.REGRAS.montagem=antes;
 }
 const emU=Model.artigo({w:3080,h:2560,d:1610,root:Model.cols(4)});
 emU.root.virt=true;emU.root.sizes=[600,null,null,600];
 emU.root.kids.forEach((f,i)=>f.sub=Model.artigo({estrutura:Model.caixa({pes:75}),pd:i===1||i===2?600:null,retorno:i===0?90:i===3?-90:0}));
 s.P.modules=[emU];s.sel=null;s.render();
 verificar(s.layouts.length===5 && s.layouts[1].m.w===1610 && s.layouts[2].m.w===940,"retornos U");
 for(const [i,x] of [[1,300],[4,2780]]) {
   const m=s.layouts[i].m;
   const ponto=new THREE.Vector3(m.x+805,0,300).multiplyScalar(s.view.S).applyMatrix4(s.view.mw.get(m.id)).multiplyScalar(1/s.view.S);
   verificar(Math.abs(ponto.x-x)<0.01 && Math.abs(ponto.z-805)<0.01,"centro retorno "+i+" "+ponto.toArray());
 }
 c.ids({"GAVETA_CAIXA_MADEIRA":801,"GAVETA_CAIXA_MADEIRA+PUXADOR":802});
 for(const tipo of ["prateleira","prateleira_fixa"]) {
   const pr=Model.artigo({estrutura:Model.caixa({pes:75}),w:940,h:2100});
   const div=Model.divide(pr,pr.root.id,"h","1:1",false);
   div.pt=tipo;
   div.sx={0:{mat:"PLC2",p:{varao:"S"}}};
   const fundo=pr.estrutura.find(x=>x.tipo==="fundo");
   fundo.vm="FUNDO[2000]+PES";
   Model.REGRAS.pes[fundo.vm]="4 if COMP <= 850 else 6";
   s.P.modules=[pr];s.sel={type:"sep",mod:pr.id,node:div.id,index:0};s.render();
   const prats=s.layouts[0].L.parts;
   verificar(document.querySelector('select[aria-label="Material da peça"]') && prats.some(x=>x.role==="fixshelf" && x.mat==="PLC2"),tipo+" mat_default");
   verificar(prats.filter(p=>p.tipo==="pes").length===6,"regra fundo");
   delete Model.REGRAS.pes[fundo.vm];
 }
 const sap=Model.artigo({estrutura:Model.caixa({}),w:800,h:1250,d:400});
 const incl=Model.item("sapateira",200);
 sap.root.items.push(incl);
 s.P.modules=[sap];s.sel={type:"item",mod:sap.id,leaf:sap.root.id,item:incl.id};s.render();
 const frenteSap=()=>s.layouts[0].L.parts.find(p=>p.batente);
 verificar(frenteSap()?.cut.W===70 && document.querySelector('select[aria-label="Material da régua"]'),"régua de 70");
 incl.batente={alt:85,mat:"PLC2"};
 s.render();
 c.ids({"FRENTE_GAVETA":911,"GAVETA_CAIXA_MADEIRA":801,"GAVETA_CAIXA_MADEIRA+PUXADOR":802});
 verificar(frenteSap().mat==="PLC2" && c.configDe(sap).config.pecas.some(x=>x.peca_id===911 && x.larg===85 && x.trocas["*MATERIAL"]==="PLC2"),"régua independente");
 const fundoPe=Model.artigo({estrutura:Model.caixa({pes:0}),w:920,h:2400,d:600});
 const basePe=fundoPe.estrutura.find(x=>x.tipo==="fundo");
 basePe.vm="FUNDO[2000]+PES";basePe.un=[{id:"unPe",k:"pes"}];
 Model.REGRAS.pes[basePe.vm]="4 if COMP < 650 and LARG < 800 else 6 if COMP >= 650 and LARG < 800 else 8";
 for(const [w,d,q] of [[920,600,6],[540,600,4],[930,950,8]]){
   fundoPe.w=w;fundoPe.d=d;
   verificar(Model.layout(s.P,fundoPe).parts.some(p=>p.hw?.some(x=>x.un==="unPe" && x.q===q)),"pés por fundo "+q);
 }
 delete Model.REGRAS.pes[basePe.vm];
 const rp8=Model.artigo({estrutura:Model.caixa({gav:1,rod:0}),h:375,w:500,d:600});
 const gav8=rp8.estrutura.find(o=>o.tipo==="gavetas_ext");
 gav8.p.alt=0;
 s.P.modules=[rp8];s.sel={type:"module",mod:rp8.id};s.render();
 const caixa8=()=>s.layouts[0].L.parts.filter(p=>p.role==="drawerbox" && p.cut).map(p=>[p.y,p.h]);
 const semAjuste=caixa8();
 gav8.gadj={0:{y0:65}};s.render();
 verificar(semAjuste.length>=4 && JSON.stringify(semAjuste)===JSON.stringify(caixa8()) &&
   caixa8().every(([y,h])=>y>=s.layouts[0].L.S.BASE+19 && y+h<=375),"proteção fundo RP08");
 const arm=Model.artigo({estrutura:Model.caixa({gav:3,rod:0}),h:900,w:700});
 const gx=arm.estrutura.find(o=>o.tipo==="gavetas_ext");
 s.P.modules=[arm]; s.sel={type:"peca",mod:arm.id,inst:gx.id,key:gx.id+":f0"}; s.render();
 const desenho=()=>s.layouts[0].L;
 const encaixa=()=>{
   const ps=desenho().parts, caixas=ps.filter(p=>p.role==="drawerbox" && p.cut);
   verificar(caixas.length>=4 && caixas.every(p=>{
     const f=ps.find(q=>q.slide===p.slide && (q.role==="front"||q.tipo==="gaveta_int"));
     return f && p.x>=f.x-.01 && p.y>=f.y-.01 && p.x+p.w<=f.x+f.w+.01 && p.y+p.h<=f.y+f.h+.01;
   }),"caixas dentro das frentes");
 };
 const ocupar=()=>[...document.querySelectorAll("button")].find(b=>b.textContent==="Ocupar zona por igual").click();
 verificar(!desenho().parts.some(p=>p.key===gx.id+":tr") && desenho().rect.h>250,"sem travessa");
 ocupar(); verificar(desenho().rect.h===0 && gx.p.alt===0,"preencher exterior");
 gx.alturas={0:160}; gx.gadj={0:{x0:-60,y1:-49}};s.render();encaixa();
 verificar(desenho().parts.find(p=>p.gav===0).h===108,"altura individual");
 const conf=c.configDe(arm),cfgG=conf.config;
 const ambas=[{tipo:"PECA",cod:"LADO_GAVETA",ref:"PLC1",preco:5,qt:2,custo:10,cnc_min:3},
              {tipo:"PECA",cod:"FUNDO_GAVETA",ref:"PLC1",preco:5,qt:1,custo:5}];
 const uniao={tipo:"FERRAGEM",cod:"SISTEMAS_UNIAO",ref:"FER",preco:1,custo:2,qt:2,prioridade:2};
 const teto={...uniao,composta:"TETO",k:"a:2"},fundo={...uniao,composta:"FUNDO",k:"b:2",qt:4};
 const trocadas=c.compararLinhas({item:{preco:1},linhas:[teto,fundo]},{preco:1,linhas:[{...fundo,qt:2},{...teto,qt:4}]});
 verificar(trocadas.length===2 && trocadas.every(t=>t.includes("P2") && t.includes("quantidade")),"uniões compensadas");
 const duplas=c.compararLinhas({item:{preco:1},linhas:[{...teto,k:"db:1",origem_3d:"a:2"},{...teto,k:"db:2",origem_3d:"b:2",qt:4}]},
   {preco:1,linhas:[{...teto,k:"b:2"},{...teto,k:"a:2",qt:4}]});
 verificar(duplas.length===2 && duplas.every(t=>t.includes("quantidade")),"duas compostas iguais com origens diferentes");
 const exclusivas=c.compararLinhas({item:{preco:1},linhas:[teto]},{preco:1,linhas:[fundo]});
 verificar(exclusivas.some(t=>t.includes("só no custeio")) && exclusivas.some(t=>t.includes("só na simulação")),"origens");
 {
   // Conferência legível: peça de origem, motivos de custo zero, exclusões manuais e linhas ambíguas.
   const paiA={k:"c1:1:TETO",tipo:"PECA_COMPOSTA",cod:"TETO_2111+UNIOES",nome:"Teto",c:964,l:580,custo:0};
   const paiB={...paiA,k:"c2:1:TETO"};
   const cav={tipo:"FERRAGEM",cod:"SISTEMAS_UNIAO",vs:"FERRAGEM_UNIOES",ref:"FER1",prioridade:1,qt:4,preco:1,custo:4,composta:"TETO_2111+UNIOES"};
   const comp=(antes,depois,extra={})=>c.compararLinhas({item:{preco:1},linhas:antes,...extra},{preco:1,linhas:depois});
   const legivel=comp([paiA,{...cav,k:"c1:2:U",pai:paiA.k,origem_3d:"c1:2:U"},paiB,{...cav,k:"c2:2:U",pai:paiB.k,origem_3d:"c2:2:U"}],
     [paiA,{...cav,k:"c1:2:U",pai:paiA.k},paiB,{...cav,k:"c2:2:U",pai:paiB.k,qt:6,custo:6}]);
   verificar(legivel.length===1 && legivel[0].includes("Peça Teto · 964 × 580 mm · n.º 2 de 2") && legivel[0].includes("P1") && !legivel[0].includes("c2:"),"origem legível "+legivel);
   const prioridades=comp([paiA,{...cav,k:"c1:2:U",pai:paiA.k}],[paiA,{...cav,k:"c1:2:U",pai:paiA.k},{...cav,prioridade:2,ref:"FER2",k:"c1:3:U",pai:paiA.k}]);
   verificar(prioridades.length===1 && prioridades[0].includes("só na simulação 3D") && prioridades[0].includes("P2"),"P2 separado de P1 "+prioridades);
   const motivo=l=>comp([],[{tipo:"FERRAGEM",cod:"PES",k:"x",qt:4,...l}])[0];
   verificar(motivo({ref:"FER9",preco:null,custo:0}).includes("preço em falta"),"preço em falta");
   verificar(motivo({ref:"FER9",preco:0,custo:0}).includes("registado a 0,00 €"),"preço zero registado");
   verificar(motivo({custo:0}).includes("referência em falta"),"referência em falta");
   verificar(motivo({ref:"FER9",preco:2,qt:0,custo:0}).includes("quantidade zero"),"quantidade zero");
   verificar(motivo({ref:"FER9",preco:2,custo:8}).includes("8,00") && !motivo({ref:"FER9",preco:2,custo:8}).includes("sem custo"),"custo normal");
   const semPreco={tipo:"FERRAGEM",cod:"PES",k:"x",ref:"FER9",qt:4,preco:null,custo:0};
   verificar(comp([semPreco],[semPreco]).some(t=>t.includes("preço em falta")),"linha sem preço igual nos dois lados");
   const excl=comp([paiA],[paiA,{...cav,k:"c1:2:U",pai:paiA.k}],{excluidas_3d:["c1:2:U"]});
   verificar(excl.length===1 && excl[0].includes("retirada à mão"),"exclusão manual "+excl);
   const manual=comp([{...cav,k:"m:1:X",mao:["quantidade"]}],[],{excluidas_3d:[]});
   verificar(manual[0].includes("alterada à mão no custeio (quantidade)") && manual[0].includes("sem origem no desenho"),"linha manual "+manual);
   const antigas=[{...cav,k:"a"},{...cav,k:"b"}];
   verificar(!comp(antigas,[{...cav,k:"z1"},{...cav,k:"z2"}]).length,"composição antiga igual");
   const amb=comp(antigas,[{...cav,k:"z1",qt:5,custo:5},{...cav,k:"z2",qt:6,custo:6}]);
   verificar(amb.length===4 && amb.every(t=>t.startsWith("Correspondência ambígua · só para conferência")),"ambíguas "+amb);
   const troca=comp([{...cav,k:"a"}],[{...cav,k:"a",ref:"FER7"}]);
   verificar(troca.length===1 && troca[0].includes("possível mudança de referência") &&
     troca[0].includes("FER1") && troca[0].includes("FER7"),"troca provável "+troca);
   const origem={...cav,k:"db:5",origem_3d:"c1:2:U",mao:["material"]};
   const nova={...cav,k:"c1:2:U",ref:"FER7"};
   const direta=comp([origem],[nova]);
   verificar(direta.length===1 && direta[0].includes("mudança de referência") && direta[0].includes("alterada à mão") &&
     !direta[0].includes("provável") && !direta[0].includes("db:"),"troca confirmada "+direta);
   const cruzadas=comp([origem,{...origem,origem_3d:"c2:2:U",ref:"FER7"}],[nova,{...cav,k:"c2:2:U"}]);
   verificar(cruzadas.length===2 && cruzadas.every(t=>t.includes("mudança de referência")),"trocas compensadas "+cruzadas);
   const deslocada=comp([origem],[{...cav,k:"c3:2:U"}]);
   verificar(deslocada.length===2 && deslocada.some(t=>t.includes("só no custeio")),"origens diferentes "+deslocada);
   const manualIgual=comp([{...cav,k:"m:1"}],[nova],{excluidas_3d:[nova.k]});
   verificar(manualIgual.length===2 && manualIgual.some(t=>t.includes("retirada à mão")) &&
     manualIgual.some(t=>t.includes("sem origem")),"exclusão escondida "+manualIgual);
   const antiga=comp(antigas,antigas,{sem_origens_3d:true});
   verificar(antiga.length===1 && antiga[0].includes("só para conferência"),"aviso de desenho antigo");
   const positivos=comp([{...semPreco,custo:2}],[{...semPreco,preco:0,custo:2}]);
   verificar(positivos.some(t=>t.includes("gravado · preço em falta") && t.includes("simulado · preço líquido registado")),"preço ausente com custo "+positivos);
   const tabela=window.quadroTeste({item:{preco:null},linhas:[{...semPreco,custo:null,origem_3d:"x"}]},
     {preco:1,linhas:[{...semPreco,preco:2,custo:0}]});
   verificar(tabela.textContent.includes("Preço unitário gravado em falta") &&
     tabela.textContent.includes("diferença —"),"preço em falta no cabeçalho");
   const celulas=tabela.querySelectorAll("td");
   verificar(celulas.length===8 && celulas[2].textContent==="Preço em falta" && celulas[3].textContent==="Por calcular" &&
      celulas[7].textContent==="—" && tabela.textContent.includes("custo zero"),"tabela sem falsos zeros "+tabela.textContent);
   const incertas=window.quadroTeste({item:{preco:1},linhas:antigas},
     {preco:1,linhas:[{...nova,qt:7},{...nova,qt:8}]});
   verificar([...incertas.querySelectorAll("tr")].slice(1).every(t=>t.lastChild.textContent==="—" &&
     t.textContent.includes("ambígua")),"diferença inventada entre linhas ambíguas");
   const placa={tipo:"PECA",cod:"LATERAL_2111",k:"p",ref:"PLC1",qt:1,preco:10,custo:10,orlas:{codigo:"2111",bandas:[{ref:"ORL1",ml:3.2,custo:1}]},ops_ativas:["CORTE"]};
   const orl=comp([placa],[{...placa,orlas:{codigo:"2011",bandas:[{ref:"ORL1",ml:2.6,custo:.8}]},ops_ativas:["CORTE","FURACAO"]}]);
   verificar(orl.length===1 && orl[0].includes("orlas 2111") && orl[0].includes("2011") && orl[0].includes("FURACAO"),"orlas e operações "+orl);
 }
 const antesG={item:{preco:100},linhas:ambas};
 verificar(!c.compararLinhas(antesG,{preco:100,linhas:ambas.slice().reverse()}).length,"ordem das linhas");
 const repetidas=[{...ambas[0],preco:5},{...ambas[0],preco:7}];
 const difPreco=c.compararLinhas({item:{preco:20},linhas:repetidas},
   {preco:20,linhas:repetidas.map(x=>({...x,preco:6}))});
 verificar(difPreco.length===4 && difPreco.every(t=>t.includes("ambígua") && t.includes("líquido")),"diferenças compensadas");
 verificar(c.conferirGavetas({config:{},orlasPrevistas:[{cod:"LAT",u:"f1",orla:"2011"}]},
    [{u:"f1",tipo:"PECA",orlas:{codigo:"2000",bandas:[]}}]).some(x=>x.includes("2011")),"orlas diferentes");
 const orlada={...ambas[0],orlas:{codigo:"2000",bandas:[{esp:"1,0",previsto:2,ml:0,custo:0}]}};
 verificar(c.conferirGavetas({config:{}},[orlada]).length===2,"orla sem metros e custo");
 verificar(c.compararLinhas({item:{preco:10},linhas:[{...orlada,detalhe_ops:[{tempo:1}]}]},
  {preco:10,linhas:[{...orlada,detalhe_ops:[{tempo:2}]}]}).some(x=>x.includes("parâmetros")),"parâmetros de operação");
 const difG=c.compararLinhas(antesG,{preco:100,linhas:[{...ambas[0],qt:3,custo:15,cnc_min:0}]});
 verificar(difG.some(x=>x.includes("PLC1 · Branco")),"descrição da placa");
 const local={tipo:"FERRAGEM",cod:"DOBRADICA",mat:"Designação local",ref:"FER0017",qt:1,custo:2};
 verificar(c.compararLinhas({item:{preco:5},linhas:[]},{preco:5,linhas:[local]}).some(x=>x.includes("FER0017 · Designação local")),"descrição da ferragem local");
 verificar(difG.length===2 && difG.some(x=>x.includes("min CNC")),"troca de função com preço e quantidade iguais");
 verificar(conf.gavetas.length===2 && conf.gavetas[1].caixas.length===8 && !cfgG.gavetas,"grupos por medida");
 const linhasG=cfgG.operacoes.map(o=>({u:o.u,tipo:"OPERACAO_MANUAL",qt:o.qt,maquina:o.maquina,minutos:o.qt*o.minutos,custo:10}));
 for(const g of conf.gavetas) {
   const f=g.frentes[0],q=g.frentes.length;
   const placa=(cod,ref,qt=q)=>linhasG.push({u:g.u,tipo:"PECA",cod,ref,qt,custo:1});
   placa("FRENTE_GAVETA",f.mat);
   placa("LADO_GAVETA",g.caixas.find(x=>x.name.includes("Lateral")).mat,2*q);
   placa("TRASEIRA_GAVETA 2000",g.caixas.find(x=>x.name.includes("Costas")).mat);
   placa("FUNDO_GAVETA_0000",g.caixas.find(x=>x.name.includes("Fundo")).mat);
   for(const x of f.hw) linhasG.push({u:g.u,tipo:"FERRAGEM",cod:x.grupo.toUpperCase(),ref:x.ref,qt:q*x.q,custo:1});
 }
 const paineisVidro=["E","D"].map(u=>({u,ref:"FER0078",qt:.279,custo:5}));
 const validarVidros=ls=>c.conferirGavetas({config:{estrutura:paineisVidro}},ls);
 verificar(!validarVidros(paineisVidro).length,"dois vidros independentes");
 verificar(validarVidros([{...paineisVidro[0],qt:.558,custo:10}]).length===2,"área certa em apenas uma abertura");
 verificar(validarVidros([paineisVidro[0],{...paineisVidro[1],custo:0}]).length===1,"vidro sem preço");
 const auditar=ls=>c.conferirGavetas(conf,ls);
 const orlasDuplas=linhasG.flatMap(l=>l.cod==="LADO_GAVETA" && l.u===conf.gavetas[1].u?
    [{...l,qt:l.qt-1,orlas:{codigo:conf.gavetas[1].caixas.find(p=>p.name.includes("Lateral")).cut.o,bandas:[]}},
     {...l,qt:1,orlas:{codigo:"2121",bandas:[]}}]:[l]);
 const erroOrla=auditar(orlasDuplas);
 verificar(erroOrla.length===1 && erroOrla[0].includes("Grupo 2") && erroOrla[0].includes("2121"),"orla em lateral repetida "+erroOrla);
 const composta={tipo:"PECA",u:"c8",cod:"PORTA",composta:"CONJUNTO",orla_variante:"2011",orlas:{codigo:"2001",bandas:[]}};
 verificar(c.conferirGavetas({config:{}},[composta]).some(x=>x.includes("L1 1 → 0")),"aresta da peça composta");
 verificar(!auditar(linhasG).length,"auditoria sem diferenças "+auditar(linhasG));
 for(const cod of ["LADO_GAVETA","FUNDO_GAVETA_0000","FRENTE_GAVETA","TRASEIRA_GAVETA 2000","CORREDICA","PUXADOR"]) {
   const faltam=auditar(linhasG.filter(l=>l.cod!==cod || l.u!==conf.gavetas[1].u));
   verificar(faltam.length===1 && faltam[0].includes("Grupo 2"),"omissão de "+cod+" "+faltam);
 }
 verificar(auditar(linhasG.map(l=>l.cod==="LADO_GAVETA"?{...l,qt:l.qt+1}:l)).length===2,"laterais duplicadas");
 verificar(auditar(linhasG.slice(1)).some(a=>a.includes("operação em falta")),"montagem ausente");
 verificar(auditar(linhasG.map(l=>l.minutos?{...l,minutos:1}:l)).length===2,"minutos divergentes");
 verificar(auditar(linhasG.map(l=>({...l,custo:0}))).some(a=>a.includes("sem custo")),"custo zero");
 verificar(cfgG.estrutura.some(p=>p.peca_id===802 && p.qt===1 && p.comp===108) &&
   cfgG.estrutura.some(p=>p.peca_id===802 && p.qt===2),"frentes exteriores agrupadas por medida");
 s.P.modules=[cfgG.desenho];s.render();encaixa();
 verificar(desenho().parts.find(p=>p.gav===0).h===108,"reabrir desenho com ajustes");
 s.P.modules=[arm];
 arm.h=1050;s.render();verificar(desenho().rect.h===0,"repartir após redimensionar");
 gx.alturas={0:1120};s.render();verificar(desenho().problemasGavetas.length>0,"excesso");
 arm.estrutura=Model.caixa({rod:0});
 const g1=Model.item("gaveta_int",0),g2=Model.item("gaveta_int",190);
 arm.root.items=[g1,g2];s.sel={type:"item",mod:arm.id,item:g1.id,leaf:arm.root.id};s.render();
 ocupar();verificar(Math.abs(g2.y+g2.p.alt-desenho().rect.h)<.01 && g2.y-g1.p.alt===4,"folga interior");
 g1.adj={x0:-80,y1:-85};s.render();encaixa();
 const fi=desenho().parts.find(p=>p.tipo==="gaveta_int");
 verificar(c.configDe(arm).config.pecas.some(p=>p.peca_id===801 && p.comp===Math.round(fi.h) && p.larg===Math.round(fi.w)),"custeio frente interior "+JSON.stringify(c.configDe(arm).config.pecas));
 c.ids({});
 const prat=Model.item("prateleira",900);arm.root.items.push(prat);g1.p.alt=100;s.render();ocupar();
 verificar(g1.p.alt===100 && arm.root.items.includes(prat),"preserva prateleira");
 const estreito=Model.artigo({estrutura:Model.caixa({portas:2}),w:360});
 s.P.modules=[estreito]; s.sel=null; s.render();
 verificar(!s.warns.some(w=>w.text.includes("reduzir o número")), "sem limite mínimo de largura");
 {
   const clique=t=>{const el=[...document.querySelectorAll("button")].find(b=>b.textContent===t); verificar(el,"botão "+t);el.click();};
   const alterar=(el,v)=>{verificar(el,"campo "+v);el.value=v;el.dispatchEvent(new Event("change"));};
   const divisao=v=>alterar(document.querySelector('[aria-label="Distribuição das frentes"]'),v);
   const mov=Model.artigo({w:700,estrutura:Model.caixa({portas:1}),root:Model.leaf([Model.item("prateleira",700)])});
   s.P.modules=[mov];s.sel=null;s.render();
   const folha=()=>s.layouts[0].L.parts.find(p=>p.role==="door");
   mov.w+=610-folha().w;s.render();
   verificar(!s.warns.some(w=>w.text.includes("por folha")),"610 sem aviso");
   mov.w+=.1;s.render();
   verificar(s.warns.filter(w=>w.text.includes("por folha")).length===1,"610,1 com um aviso");
   mov.w=1100;s.render();
   verificar(!s.warns.some(w=>w.text.includes("fletir")),"sem aviso de vão");
   for(const opcao of ["Cancelar","Manter duas portas","Uma porta","600"]) {
     const pai=Model.artigo({w:opcao==="600"?600:599,h:2400,d:600});
     const roupeiro=Model.artigo({estrutura:Model.caixa({portas:2}),root:Model.leaf(["prateleira","varao","prateleira","varao"].map((t,i)=>Model.item(t,300+400*i)))});
     s.P.modules=[pai];s.sel=null;s.render();
     roupeiro.limitesModelo={wMin:600};
     s.insertInZone(roupeiro,s.layouts[0].L.leaves[0]);
     const dlg=document.querySelector("#askdlg");
     if(opcao!=="600") {
       verificar(dlg.open && !pai.root.sub,"aguarda confirmação");
       [...dlg.querySelectorAll("button")].find(b=>b.textContent===opcao).click();
     } else verificar(!dlg.open,"600 sem pergunta");
     verificar(!s.warns.some(w=>w.text.includes("abaixo do mínimo")) && !document.querySelector("#inspector").textContent.includes("Limites do modelo"),"limites antigos inativos");
     if(opcao==="Uma porta") verificar(roupeiro.estrutura.find(t=>t.tipo==="portas").p.n===2,"modelo original inalterado");
     if(opcao==="Cancelar") verificar(!pai.root.sub,"cancelar sem inserir");
     else verificar(pai.root.sub.root.items.length===4 && s.layouts[1].L.parts.filter(p=>p.role==="door").length===(opcao==="Uma porta"?1:2),"adaptação "+opcao);
   }
   {
     s.sel=null;s.render();
     verificar(!document.querySelector("#inspector").textContent.includes("Compor em fila"),"sem menu de composição");
     const rapido=nome=>document.querySelector('#inspector select[aria-label="Opções rápidas · '+nome+'"]');
     const larguraRapida=v=>alterar([...document.querySelectorAll("#inspector label")].find(l=>l.firstChild.textContent==="Largura L").querySelector("input"),v);
     const responderPortas=nome=>[...document.querySelectorAll("#askdlg[open] button")].find(b=>b.textContent===nome).click();
     for(const auto of [false,true]){
       const est=Model.item("prateleira",1100);
       const armario=Model.artigo({w:550,h:2500,d:600,estrutura:Model.caixa({portas:1}),root:Model.leaf([est])});
       if(auto) Model.adaptarModelo(s.P,armario,true);
       s.P.modules=[armario];s.sel={type:"module",mod:armario.id};s.render();
       verificar(!document.querySelector("#inspector").textContent.includes("false"),"painel sem valor booleano");
       const portasRapidas=()=>s.layouts[0].L.parts.filter(p=>p.role==="door");
       larguraRapida(1000);
       verificar(portasRapidas().length===1 && document.querySelector("#askdlg").open,"pergunta antes de dividir");
       responderPortas("Manter 1 porta");
       verificar(portasRapidas().length===1 && s.warns.some(w=>w.text.includes("610 mm por folha")),"manter uma e aviso");
       larguraRapida(550);larguraRapida(1000);
       responderPortas("Mudar para 2 portas");
       verificar(portasRapidas().length===2 && armario.root.items.includes(est),"duas portas sem refazer interior");
       alterar(rapido("Portas de abrir"),1);
       [...document.querySelectorAll("#inspector button")].find(b=>b.textContent==="À direita").click();
       verificar(portasRapidas()[0].door.hinge==="R","dobradiças à direita");
       alterar(rapido("Gavetas exteriores"),2);
       const gavRap=armario.estrutura.find(o=>o.tipo==="gavetas_ext");
       verificar(s.layouts[0].L.parts.filter(p=>p.role==="front").length===2 && gavRap,"duas gavetas no painel");
       gavRap.acess=[{id:"ficticio",gav:2}];
       alterar(rapido("Gavetas exteriores"),3);
       verificar(gavRap.acess[0].gav===3,"acessório mantém a gaveta inferior");
       alterar(rapido("Gavetas exteriores"),0);responderPortas("Cancelar");
       verificar(armario.estrutura.includes(gavRap),"cancelar mantém gavetas");
       alterar(rapido("Gavetas exteriores"),0);responderPortas("Retirar");
       verificar(!armario.estrutura.includes(gavRap) && armario.root.items.includes(est),"retira apenas as gavetas exteriores");
     }
   }
   {
     const estante=Model.item("prateleira",420);
     const arm=Model.artigo({w:900,h:2200,d:600,estrutura:Model.caixa({portas:2,gav:2,rod:0}),root:Model.leaf([estante])});
     const porta=arm.estrutura.find(o=>o.tipo==="portas"),gx=arm.estrutura.find(o=>o.tipo==="gavetas_ext");
     porta.p.fc=13;porta.p.fl=2;gx.gadj={0:{y0:-4}};gx.opcoesGaveta={0:{pux:"nao"}};
     const ordem=arm.estrutura.map(o=>o.id).join();
     s.P.modules=[arm];s.sel={type:"module",mod:arm.id};s.render();
     c.ids({"PORTA_SIMPLES+DOBRADICA+PUXADOR":931,"GAVETA_CAIXA_MADEIRA":932,"GAVETA_CAIXA_MADEIRA+PUXADOR":933});
     const mostrarFrente=n=>alterar(document.querySelector('#inspector [aria-label="Frente do módulo"]'),n);
     const escolherFrente=t=>[...document.querySelectorAll("#inspector button")].find(b=>b.textContent===t).click();
     const aplicarFrente=n=>{
       const ensaio=Model.preverFrente(s.P,arm,n);
       verificar(!ensaio.erro,"prévia "+n+" · "+ensaio.erro);
       mostrarFrente(n);escolherFrente("Aplicar frente");
     };
     const quantFrente=()=>c.configDe(arm).config.estrutura.filter(l=>[931,932,933].includes(l.peca_id)).reduce((n,l)=>n+Number(l.qt),0);
     verificar(!document.querySelector("#inspector").textContent.includes("false"),"duas portas sem texto false");
     const inicial=c.configDe(arm).config.interior;
     verificar(quantFrente()===4,"duas portas e duas gavetas no custeio");
     const antesFrente=JSON.stringify(arm);
     mostrarFrente(0);escolherFrente("Cancelar");
     verificar(JSON.stringify(arm)===antesFrente,"prévia não altera o artigo");
     aplicarFrente(0);
     verificar(![...document.querySelectorAll("#inspector button")].some(b=>b.textContent==="Ficha de gavetas"),"frentes inativas fora da ficha");
     const aberto=c.configDe(arm).config;
     verificar(quantFrente()===0 && aberto.interior.profundidade>inicial.profundidade && aberto.interior.altura>inicial.altura,"aberto sem custo das frentes e com mais espaço");
     verificar(arm.root.items[0]===estante && estante.y===420 && !s.layouts[0].L.parts.some(p=>p.inst===gx.id||p.inst===porta.id),"preserva interior e retira ferragens");
     const copia=Model.reid(Model.clone(aberto.desenho));
     Model.trocarFrente(copia,3);
     verificar(copia.estrutura.some(o=>o.tipo==="portas" && o.p.fc===13 && o.id!==porta.id),"reabrir cópia independente");
     aplicarFrente(1);
     verificar(quantFrente()===2 && arm.estrutura.includes(porta) && !arm.estrutura.includes(gx),"só portas");
     aplicarFrente(2);
     verificar(quantFrente()===2 && !arm.estrutura.includes(porta) && arm.estrutura.includes(gx),"só gavetas");
     aplicarFrente(3);
     verificar(quantFrente()===4 && gx.gadj[0].y0===-4 && porta.p.fc===13 && arm.estrutura.map(o=>o.id).join()===ordem &&
       JSON.stringify(c.configDe(arm).config.interior)===JSON.stringify(inicial),"recupera ajustes, ordem, medidas e quantidades");
     const divido=Model.artigo({w:1000,h:2100,d:600,estrutura:Model.caixa({portas:2,rod:0}),root:Model.cols(2)});
     const subFrente=Model.artigo({estrutura:Model.caixa({rod:0}),root:Model.leaf([Model.item("prateleira",650)])});
     divido.root.kids[0].sub=subFrente;
     divido.root.sizes[0]=400;
     const divisoria=()=>Model.layout(s.P,divido).parts.find(o=>o.role==="divider");
     const antesDiv=divisoria(), idsDiv=divido.root.kids.map(k=>k.id).join();
     Model.trocarFrente(divido,0);
     verificar(divisoria().d>antesDiv.d,"divisória aproveita a profundidade sem portas");
     divido.d+=50;
     Model.trocarFrente(divido,1);
     verificar(Math.abs(divisoria().d-antesDiv.d-50)<0.01 && divido.root.kids.map(k=>k.id).join()===idsDiv &&
       divido.root.kids[0].sub===subFrente && subFrente.w===400 && subFrente.root.items[0].y===650,"divisória e bloco ajustados à nova profundidade, vão fixo conservado");
     const pequena=Model.artigo({w:600,h:400,d:500,estrutura:Model.caixa({rod:0}),root:Model.leaf([Model.item("prateleira",120)])});
     verificar(Model.preverFrente({...s.P,modules:[pequena]},pequena,3).erro && Model.modoFrente(pequena)===0,"bloqueia frente sem espaço");
     c.ids({});
   }
   {
     c.ids({LATERAL_2111:881,TETO_2100:882,FUNDO_2200:883,"FUNDO_2200+PES":884,"COSTA_INS_0000+RASGO":885});
     for(const pes of [true,false]){
       const m=Model.artigo({estrutura:Model.caixa({rod:0})});
       const [esq,dir,teto,fundo,costa]=m.estrutura;
       fundo.vm=pes?"FUNDO[2000]+PES":"FUNDO_2000";
       if(pes) fundo.un=[{id:"teste",k:"pes"}];
       costa.p.tipo="inset";costa.vm="COSTA_INS_0000+RASGO";
       s.P.modules=[m];s.sel={type:"peca",mod:m.id,inst:costa.id};s.render();
       const botaoF=nome=>[...document.querySelectorAll("#inspector button")].find(x=>x.textContent.startsWith(nome));
       verificar(botaoF("Conferir peças") && !teto.vm,"atalho no inspetor e desenho anterior preservado");
       botaoF("Aplicar orlas").click();
       verificar(esq.vm==="LATERAL_2111" && dir.vm===esq.vm && teto.vm==="TETO_2100" && fundo.vm===(pes?"FUNDO_2200+PES":"FUNDO_2200"),"orlas inset com e sem pés");
       verificar(c.configDe(m).config.estrutura.some(x=>x.peca_id===(pes?884:883)),"variante do fundo no custeio");
       const l=s.layouts[0].L, lf=l.leaves[0],tras=l.parts.find(p=>p.inst===costa.id);
       s.ui.pick="auto";s.sel={type:"module",mod:m.id};
       const pk={leaf:lf,leaves:[lf],percurso:[{leaf:lf},{part:tras},{part:tras}]};
       s.clickAt(pk);verificar(s.sel.type==="leaf","entrar no volume");
       verificar(!botaoF("+ Cesto extraível") && botaoF("+ Varão extraível"),"atalho do varão na zona");
       s.clickAt(pk);verificar(s.sel.inst===costa.id,"selecionar costas através do volume");
       s.clickAt(pk);verificar(s.sel.type==="module","voltar ao artigo");
       Model.MP.VTESTE={d:"VARAO EXTRAIVEL",un:"UND",comp:350};
       s.addItem("varao_extraivel",lf.id,null,{ref:"VTESTE"});
       verificar(s.layouts[0].L.parts.some(p=>p.tipo==="varao_extraivel" && p.d===350) &&
         c.configDe(m).config.pecas.filter(x=>x.ref==="VTESTE" && x.qt===1).length===1,"varão no sentido da profundidade com uma unidade no custeio");
       delete Model.MP.VTESTE;
       const novo=Model.artigo({estrutura:[Model.inst("costas",{tipo:"inset"})]});
       s.P.modules=[novo];s.sel=null;s.render();
       s.addStruct(novo,"teto");
       verificar(novo.estrutura.find(x=>x.tipo==="teto")?.vm==="TETO_2100","teto novo recebe orla traseira");
       s.P.modules=[m,novo];s.ui.left="proj";s.render();
       verificar([...document.querySelectorAll("button")].filter(x=>x.textContent==="Editar vários módulos").length>=1,"edição de grupo com peça selecionada");
     }
     c.ids({});
   }
   {
     const montar=(x,z=0,rot=0,w=800)=>Model.artigo({name:"Bloco "+x+" "+z,w,d:600,h:850,x,z,rot,estrutura:[
       Model.inst("rodape_pvc",{pos:"F",alt:100}),Model.inst("rodateto",{pos:"F",alt:60})]});
     const a=montar(0),b=montar(800),t=montar(1600);
     const planta=(...modules)=>Model.encostosPlanta(Model.flat({...s.P,modules}));
     const conjunto=(...modules)=>planta(...modules).grupos[0].cortes;
     const medidas=(tipo,...modules)=>conjunto(...modules).filter(c=>c.tipo===tipo).map(c=>c.comp).sort((a,b)=>a-b).join();
     verificar(medidas("rodape_pvc",b,a)==="1600" && medidas("rodateto",t,a,b)==="2400","junta rodapés e remates da fila");
     verificar(medidas("superficie",t,a,b)==="2400","tampo da fila");
     b.x=801;verificar(!planta(a,b).grupos.length,"folga de 1 mm");
     b.x=799;verificar(!planta(a,b).grupos.length,"não une volumes sobrepostos");
     b.x=800;b.z=600;verificar(!planta(a,b).grupos.length,"só vértice");
     b.z=0;b.elev=850;verificar(!planta(a,b).grupos.length,"outro piso");
     b.elev=0;b.d=500;verificar(medidas("superficie",a,b)==="800,800" && medidas("rodape_pvc",a,b)==="800,800","frentes desalinhadas");
     b.d=600;b.estrutura[0].p.alt=80;
     verificar(medidas("rodape_pvc",a,b)==="800,800","alturas diferentes");
     b.estrutura[0].p.alt=100;b.estrutura[1].mat="PLC2";a.estrutura[1].mat="PLC1";
     verificar(medidas("rodateto",a,b)==="800,800","materiais diferentes");
     const l=montar(0,600,90),d=montar(1000,600,270);
     verificar(planta(a,b,l,d).juntas.length===3 && medidas("superficie",a,b,l,d)==="800,800,1600","U em três retângulos sem sobrepor");
     verificar(medidas("rodape_pvc",a,b,l)==="800,1000","L desconta frente coberta");
     verificar(medidas("rodape_pvc",a,b,l,d)==="400,800,800","U desconta ambos os cantos");
     verificar(medidas("rodape_pvc",l,montar(0,1400,90))==="1600","fila rodada");
     const especial=montar(0,600,90);
     especial.estrutura.push({id:"recorte_teste",tipo:"recorte_teste"});
     const flEspecial=Model.flat({...s.P,modules:[a,b]}).concat({m:especial,top:especial,L:{parts:[]}});
     const proposta=Model.encostosPlanta(flEspecial).grupos[0];
     verificar(proposta.avisos.some(x=>x.includes("forma especial")) && proposta.cortes.some(x=>x.tipo==="rodape_pvc" && x.comp===1600)
       && proposta.cortes.some(x=>x.tipo==="rodateto" && x.comp===800),"recorte conserva os perfis vizinhos");
     const placa=[montar(0),montar(800)];
     for(const m of placa) m.estrutura=[Model.inst("rodape",{alt:100,frente_pes:"S"})];
     verificar(medidas("rodape",...placa)==="1600","rodapé comum em placa");
     const par=[montar(0),montar(800)];
     for(const [i,m] of par.entries()){
       Model.addInst(m,"rodape_pvc",{pos:i?"E":"D"});
       const teto=Model.inst("teto");teto.vm="TAMPO_ACABAMENTO_2222";m.estrutura.push(teto);
     }
     verificar(medidas("rodape_pvc",...par)==="1600" && medidas("tampo",...par)==="1600","ignora perfis internos e calcula tampo de acabamento");
     const laterais=[montar(0),montar(800)];
     laterais.forEach((m,i)=>m.estrutura=[Model.inst("remate_v",{lado:i?"E":"D",lr:70,rodar:"N"})]);
     verificar(medidas("remate_v",...laterais)==="140","remates verticais juntos");
     laterais.forEach(m=>m.estrutura[0].p.rodar="S");
     verificar(medidas("remate_v",...laterais)==="70,70","remates rodados separados");
     const perfis=Model.flat({...s.P,modules:[a,b]});
     for(const l of perfis) for(const p of l.L.parts) if(p.tipo==="rodape_pvc"){p.x+=19;p.w-=38;}
     const alt=Model.encostosPlanta(perfis).grupos[0].alternativas;
     verificar(alt.some(p=>p.tipo==="rodape_pvc" && p.comp===1562 && p.extra===38),"alternativa contínua conserva os dois recuos exteriores");
     const somaU=planta(a,b,l,d).grupos[0].totais.find(t=>t.tipo==="rodape_pvc");
     verificar(somaU.qt===3 && Math.abs(somaU.valor-2)<1e-6,"total PVC líquido em U por referência");
     c.ids({"RODAPE_PVC/ALUM+GRAMPAS":801,RODATETO_2200:802});
     s.P.modules=[a,b];s.sel=null;s.ui.isolate=null;s.render();
     const custos=()=>JSON.stringify([a,b].map(m=>c.configDe(m).config.estrutura));
     const original=custos();
     document.querySelector('[data-view="plan"]').click();
     const painel=()=>document.querySelector("#inspector [data-encostos]");
     verificar(painel()?.textContent.includes("1600 × 100") && s.view.dims.children.some(x=>x.name==="Encosto"),"planta com junta e medida comum");
     verificar(custos()===original,"consulta não altera custeio dos artigos");
     b.x+=50;s.render();verificar(!painel() && !s.view.dims.children.some(x=>x.name==="Encosto"),"afastar desfaz proposta");
     verificar(s.view.labels.some(l=>l.text.includes("Livre 50")) && !document.querySelector("#t-zonas").classList.contains("on"),"intervalo em planta e zonas ocultas");
     document.querySelector('[data-view="orbit"]').click();
     const abrirLote=()=>[...document.querySelectorAll("#inspector button")].find(b=>b.textContent==="Editar vários módulos").click();
     abrirLote();
     const lote=document.querySelector('dialog[open][aria-label="Editar módulos"]');
     lote.querySelectorAll('input[type="checkbox"]').forEach(x=>x.click());
     const altura=lote.querySelector('input[type="number"]');altura.value=910;altura.dispatchEvent(new Event("input",{bubbles:true}));
     verificar(lote.textContent.includes("910") && a.h===850,"prévia sem alteração");
     lote.querySelector("button.primary").click();
     verificar(a.h===910 && b.h===910 && b.d===600,"alteração conjunta só da altura");
     const parte=s.layouts[0].L.parts.find(p=>p.cut && p.mat);
     c.abrirConferencia(a,{linhas:[{tipo:"PECA",ref:parte.mat,qt:9},{tipo:"FERRAGEM",ref:"TESTE_EXTRA",qt:1,un:"UN"}]});
     const tab=document.querySelector('dialog[open][aria-label="Conferir peças"]');
     verificar(tab.textContent.includes("Quantidade diferente") && tab.textContent.includes("Só na simulação"),"conferência com extras");
     tab.querySelector("details button").click();
     verificar(s.sel?.mod===a.id,"seleção da peça");
     const perfil=s.layouts[0].L.parts.find(p=>p.tipo==="rodape_pvc");
     const refPerfil=perfil.hw.find(x=>x.grupo==="rodape_pvc").ref;
     c.abrirConferencia(a,{linhas:[{tipo:"PECA",ref:parte.mat,qt:1,c:100,l:9999},{tipo:"FERRAGEM",ref:refPerfil,qt:1,un:"ML",c:800}]});
     const medidasTab=document.querySelector('dialog[open][aria-label="Conferir peças"]');
     verificar(medidasTab.textContent.includes("Medidas diferentes") && medidasTab.textContent.includes("Comprimento igual"),"diferença de corte e perfil em metros "+medidasTab.textContent);
     medidasTab.close();
     const anterior=s.ui.left, nLib=s.lib.length;
     s.ui.left="lib";s.ui.libQ="";s.render();
     const variante=[...document.querySelectorAll(".libcard button")].find(x=>x.textContent==="Criar variante");
     variante.click();document.querySelector("#askdlg input").value="Variante de teste";
     document.querySelector("#askdlg button.primary").click();
     verificar(s.lib.length===nLib+1 && s.lib.at(-1).n==="Variante de teste" && s.P.modules.length===2,"variante independente");
     a.libId=s.lib.at(-1).id;s.ui.libUsados=true;s.render();
     verificar(document.querySelector(".libcard")?.textContent.includes("No projeto × 1"),"filtro por utilização");
     s.ui.libUsados=false;s.ui.libQ="";s.ui.left=anterior;s.sel=null;
     c.ids({});
   }
   {
     const artigo=Model.artigo({w:1000,h:2200,d:600});
     const mostrar=()=>{s.P.modules=[artigo];s.sel={type:"module",mod:artigo.id};s.render();};
     mostrar();
     const tocar=label=>{
       const el=document.querySelector('#inspector [aria-label="'+label+'"]');
       verificar(el,"comando "+label);
       el.dispatchEvent(new MouseEvent("click",{bubbles:true}));
     };
     tocar("Face Topo · vazia");
     const escolherPeca=t=>[...document.querySelectorAll("#askdlg button")].find(b=>b.textContent===t).click();
     escolherPeca(Model.T.teto.n);
     verificar(artigo.estrutura.some(o=>o.tipo==="teto"),"cubo coloca teto");
     mostrar();tocar("Face Esq. · vazia");escolherPeca("Costas");
     verificar(artigo.estrutura.some(o=>o.tipo==="lateral" && o.p.lado==="E" && o.como==="costas"),"tipo por face");
     artigo.estrutura=[];mostrar();
     c.ids({"RODAPE_PVC/ALUM+GRAMPAS":801,RODATETO_2200:802,RODAPE_2200:803});
     for(const tipo of ["rodape_pvc","rodateto"]) {
       for(const nome of Object.values(Model.T.rodape.params.pos.op)) tocar(Model.T[tipo].n+" · "+nome);
       verificar(artigo.estrutura.filter(o=>o.tipo===tipo).length===4,"quatro faces "+tipo);
       verificar(!!Model.addInst(artigo,tipo,{pos:"E"}).erro,"sem face duplicada");
     }
     const pecas=tipo=>s.layouts[0].L.parts.filter(p=>p.tipo===tipo);
     const pvc=pecas("rodape_pvc");
     verificar(pvc.filter(p=>p.comprimento===576 && p.d===576 && p.w===12).length===2,"laterais PVC entre frente e traseira");
     verificar(pvc.filter(p=>p.w===1000).length===2 && new Set(pvc.map(p=>p.inst)).size===4,"perfis independentes");
     verificar(Math.abs(pvc.flatMap(p=>p.hw).filter(h=>h.grupo==="rodape_pvc").reduce((n,h)=>n+h.q,0)-3.152)<.00001,"metros do perfil");
     const sim=()=>c.configDe(artigo).config.estrutura;
     verificar(sim().filter(x=>x.peca_id===801).map(x=>x.comp).sort((a,b)=>a-b).join()==="576,576,1000,1000","comprimentos PVC no custeio");
     const perfis=c.configDe(artigo).perfisPrevistos;
     const linhasPerfil=perfis.map(p=>({u:p.u,un:"ML",c:p.comp,qt:1,tipo:"FERRAGEM"}));
     const conferirPerfil=()=>c.conferirGavetas({config:{},perfisPrevistos:perfis},linhasPerfil);
     verificar(perfis.length===4 && !conferirPerfil().length,"perfis conferidos por face");
     linhasPerfil.find(p=>p.c===576).c=1000;
     verificar(conferirPerfil().length===1 && conferirPerfil()[0].includes("576 mm"),"diferença numa lateral");
     const teto=pecas("rodateto");
     verificar(teto.length===4 && teto.filter(p=>p.d>100).every(p=>p.cut.L===600-2*p.cut.T),"encontro rodateto");
     verificar(sim().filter(x=>x.peca_id===802).length===4,"rodateto no custeio");
     artigo.estrutura=Model.caixa({rod:75});
     for(const pos of ["T","E","D"]) Model.addInst(artigo,"rodape",{pos});
     mostrar();
     verificar(pecas("rodape").length===4 && sim().filter(x=>x.peca_id===803).length===4,"rodapé placa nas quatro faces");
     const pai=Model.artigo({w:1500,h:2000,d:600});
     s.P.modules=[pai];s.sel=null;s.render();
     const molde=Model.TEMPLATES.roupeiro.make();
     s.insertInZone(molde,s.layouts[0].L.leaves[0]);
     const mod=pai.root.sub,portas=mod.estrutura.find(o=>o.tipo==="portas");
     const pr=mod.root.items.find(i=>i.tipo==="prateleira"),v=mod.root.items.find(i=>i.tipo==="varao");
     verificar(portas.p.n===3 && pr.y<1950 && Math.abs(pr.y-v.y-70)<.01,"portas e altura do varão");
     const y=pr.y;
     pai.w=1000;pai.h=2450;s.render();
     verificar(portas.p.n===2 && pr.y>y && molde.root.items[0].y===1950,"reversível sem alterar modelo");
     pr.y=1234;portas.p.n=1;pai.w=1800;pai.h=2600;s.render();
     verificar(portas.p.n===1 && pr.y===1234,"mantém edições manuais");
     const est=Model.TEMPLATES.bloco_prat.make();
     Model.adaptarModelo(s.P,est,true);est.h=1800;
     const contaPr=()=>Model.layout(s.P,est).parts.filter(p=>p.tipo==="prateleira").length;
     verificar(contaPr()===5,"acrescenta prateleiras pelo intervalo do modelo");
     est.h=1200;verificar(contaPr()===3,"retira apenas os suplementos automáticos");
     est.h=1800;contaPr();est.root.items[4].mat="PLC2";est.h=1200;
     verificar(contaPr()>=4 && est.root.items.some(i=>i.mat==="PLC2"),"protege prateleira editada");
   }
   const gav=Model.artigo({estrutura:Model.caixa({gav:3,rod:0}),h:900,w:700,d:600});
   const ext=gav.estrutura.find(x=>x.tipo==="gavetas_ext");
   s.P.modules=[gav];s.sel={type:"peca",mod:gav.id,inst:ext.id};s.render();
   const ordemPainel=[...document.querySelectorAll("#inspector summary")].map(x=>x.textContent).filter(t=>t.startsWith("Gaveta ")).map(t=>t.split(" ")[1]);
   verificar(ordemPainel.join()==="3,2,1","lista igual à posição física das frentes");
   ext.acess=[{id:"teste",ref:"FER0005",gav:1,q:1}];s.render();
   const posAcess=()=>document.querySelector('[aria-label="Em que gaveta"]');
   verificar(posAcess().value==="3","acessório antigo mantém-se em cima");
   alterar(posAcess(),"1");
   verificar(ext.acess[0].gav===3 && s.layouts[0].L.parts.some(p=>p.kind==="acess" && p.slide.endsWith(":gx0")),"acessório 1 na gaveta de baixo");
   {
     const passo=i=>document.querySelectorAll("#inspector .stepper button")[i].click();
     const inferior=()=>s.layouts[0].L.parts.some(p=>p.kind==="acess" && p.slide.endsWith(":gx0"));
     passo(0);
     verificar(ext.p.n===2 && inferior() && c.configDe(gav).config.estrutura.filter(x=>x.ref==="FER0005" && x.qt===1).length===1,"acessório inferior mantém desenho e custeio");
     passo(1);
     verificar(ext.p.n===3 && inferior() && posAcess().value==="1","acessório mantém posição ao aumentar");
     alterar(posAcess(),"3");passo(0);
     verificar(ext.p.n===3 && ext.acess[0].gav===1,"protege a gaveta com acessório ao retirar");
   }
   ext.acess=[];s.render();
   clique("Adaptar ao vão");
   const ff=()=>s.layouts[0].L.parts.filter(p=>p.role==="front").sort((a,b)=>a.y-b.y);
   const perto=(a,b)=>Math.abs(a-b)<.001;
   divisao("6mm:1:28mm:1:28mm:1:28mm");
   verificar(perto(ff()[0].y,28) && perto(ff()[2].y+ff()[2].h,894) && perto(ff()[1].y-ff()[0].y-ff()[0].h,28),"folgas explícitas");
   divisao("1:1:2");
   verificar(perto(ff()[0].h,2*ff()[1].h),"gavetão inferior");
   divisao("150mm:1:1");gav.h=1080;s.render();
   verificar(perto(ff()[2].h,150) && perto(ff()[1].h,ff()[0].h),"altura fixa ao redimensionar");
   divisao("1500mm:1:1");verificar(ext.distribGav.expr==="150mm:1:1","preserva divisão válida");
   divisao("3*1");
   Object.assign(ext.distribGav,{esq:2,dir:5,dentro:true});
   ext.caixas={0:"M"}; ext.opcoesGaveta={0:{pux:"nao"},1:{pux:"sim"},2:{pux:"nao"}};
   c.ids({"GAVETA_LATERAIS_METALICAS":803,"GAVETA_CAIXA_MADEIRA":801,"GAVETA_CAIXA_MADEIRA+PUXADOR":802});
   s.render();
   verificar(perto(ff()[0].w,s.layouts[0].L.rect.w-7) && ff()[0].x>2,"frentes por dentro");
   const grupos=c.configDe(gav).config.estrutura.filter(x=>[801,802,803].includes(x.peca_id));
   verificar(grupos.length===3 && new Set(grupos.map(x=>x.peca_id)).size===3,"variantes por gaveta "+JSON.stringify(grupos));
   verificar(ff()[1].hw.some(h=>h.grupo==="puxador") && !ff()[2].hw.some(h=>h.grupo==="puxador"),"puxador local");
   const selector=document.querySelector('[aria-label="Corrediça da gaveta 2"]');
   const refGuia="FER0005";
   if(!Array.from(selector.options).some(opt=>opt.value===refGuia)) selector.add(new Option("Teste",refGuia));
   alterar(selector,refGuia);
   verificar(c.configDe(gav).config.estrutura.some(p=>p.peca_id===802 && p.trocas?.FERRAGEM_CORREDICA===refGuia),"corrediça local para custeio");
   const grav55=JSON.stringify(gav), resumo55=abrirResumo("Ficha de gavetas"), fichas55=resumo55.querySelectorAll("details");
   verificar(fichas55.length===3 && fichas55[0].textContent.includes("Gaveta 1 · Lateral metálica") &&
     fichas55[1].textContent.includes(refGuia) && fichas55[1].textContent.includes("orlas"),"gavetas e referências efetivas");
   verificar(fichas55[0].textContent.includes("Folga até à seguinte") && fichas55[1].textContent.includes("Caixa desenhada"),"folga e profundidade na ficha");
   fichas55[1].querySelector("button").click();
   verificar(s.sel.key.endsWith(":f1") && JSON.stringify(gav)===grav55,"editar segunda gaveta sem alterar o artigo");
   const novo=JSON.parse(JSON.stringify(gav));
   verificar(Model.layout(s.P,novo).parts.filter(p=>p.role==="front").every(f=>perto(f.h,ff()[0].h)),"reabrir distribuição");
   clique("Voltar às medidas manuais");verificar(!ext.distribGav && ext.p.alt===190,"repor manual");
   gav.estrutura=Model.caixa({rod:0});
   const int=Model.item("gaveta_int",15);
   gav.root.items=[int];s.sel={type:"item",mod:gav.id,leaf:gav.root.id,item:int.id};s.render();
   clique("Adaptar ao vão");clique("Acrescentar gaveta e repartir");clique("Acrescentar gaveta e repartir");
   divisao("1:1:2");
   const fi=()=>s.layouts[0].L.parts.filter(p=>p.tipo==="gaveta_int").sort((a,b)=>a.y-b.y);
   verificar(fi().length===3 && perto(fi()[0].h,2*fi()[1].h),"três gavetas interiores");
   const h0=fi()[0].h;gav.h+=200;s.render();
   verificar(perto(fi()[0].h,h0+100) && int.y===15,"altura interior adaptativa sem perder posição manual");
   verificar(c.configDe(gav).config.pecas.filter(p=>p.peca_id===801).length===3,"três caixas interiores no custeio");
   const seletorPux=[...document.querySelectorAll("label.fld")].find(l=>l.textContent.includes("Puxador desta gaveta")).querySelector("select");
   alterar(seletorPux,"sim");
   verificar(fi().filter(f=>f.hw.some(x=>x.grupo==="puxador")).length===1 && c.configDe(gav).config.pecas.filter(p=>p.peca_id===802).length===1,"puxador interior individual");
   s.sel={type:"module",mod:gav.id};s.render();
   const quantidadeInterior=()=>document.querySelector('[aria-label="Opções rápidas · Gavetas interiores"]');
   alterar(quantidadeInterior(),4);
   const escolherQuantidade=t=>[...document.querySelectorAll("#askdlg[open] button")].find(b=>b.textContent===t).click();
   escolherQuantidade("Cancelar");
   verificar(fi().length===3 && perto(fi()[0].h,2*fi()[1].h),"cancelar mantém distribuição");
   alterar(quantidadeInterior(),4);escolherQuantidade("Aplicar");
   const caixasRapidas=c.configDe(gav).config.pecas;
   verificar(fi().length===4 && perto(fi()[0].h,fi()[3].h),"quatro frentes interiores iguais");
   verificar(caixasRapidas.filter(p=>p.peca_id===801).length===3 && caixasRapidas.filter(p=>p.peca_id===802).length===1,"quatro caixas, uma com puxador local no custeio");
   const internas55=abrirResumo("Ficha de gavetas");
   verificar(internas55.querySelectorAll("details").length===4 && internas55.textContent.includes("Interior · Gaveta 4"),"ficha interior por zona");
   internas55.close();
   alterar(quantidadeInterior(),2);escolherQuantidade("Aplicar");
   verificar(fi().length===2 && gav.root.items.includes(int),"preserva a gaveta inferior");
   c.ids({});
 }
 s.ui.left="lib"; s.renderLeft();
 (async()=>{
   const espera=()=>new Promise(resolve=>setTimeout(resolve,70));
   const guardar3d=document.querySelector("#mt-gravar3d");
   window.local3d=null;
   const criacaoAnterior=window.gravouItem;
   guardar3d.click();await espera();
   verificar(window.local3d?.projeto.modules[0].id===s.P.modules[0].id && guardar3d.textContent.includes("Gravado") &&
      window.gravouItem===criacaoAnterior,"gravar só desenho");
   const botao=nome=>Array.from(document.querySelectorAll("dialog[open] button")).find(b=>b.textContent.startsWith(nome));
   m.vsChaves={};s.P.modules=[m,outro];s.sel={type:"module",mod:m.id};s.render();
   m.vsLocal={MATERIAL_PORTAS:{ref_le:"PLC2",descricao_no_orcamento:"SONAE_M6342",preco_liquido:"14.50",unidade:"M2",coresp_orla_0_4:"ORL4"}};
   m.vsChaves={MATERIAL_PORTAS:"PLC2"};
   c.editor(m);
   const teclaVS=(nome,key)=>document.querySelector('dialog[open] select[aria-label="'+nome+'"]').dispatchEvent(new KeyboardEvent("keydown",{key,ctrlKey:true,bubbles:true}));
   teclaVS("MATERIAL PORTAS","c");teclaVS("MATERIAL LATERAIS","v");
   verificar(document.querySelector('dialog[open] select[aria-label="MATERIAL LATERAIS"]').closest("dialog").textContent.includes("14,50") && !m.vsLocal.MATERIAL_LATERAIS,"prévia local");
   botao("Aplicar ao artigo").click();await espera();
   verificar(m.vsLocal.MATERIAL_LATERAIS.coresp_orla_0_4==="ORL4" && m.vsLocal.MATERIAL_LATERAIS.chave==="MATERIAL_LATERAIS","colar placa");
   m.vsChaves={};m.vsLocal={};
   c.editor(m);botao("Materiais").click();botao("Importar modelo").click();await espera();
   verificar(!m.vsChaves?.MATERIAL_PORTAS && !window.gravadoVS,"importação alterou o artigo");
   botao("Simular diferença").click();await espera();
   verificar(!m.vsChaves.MATERIAL_PORTAS && !window.gravadoVS,"prévia alterou o artigo");
   botao("Aplicar ao artigo").click();await espera();
   verificar(m.vsChaves.MATERIAL_PORTAS==="PLC1" && !m.vsChaves.FERRAGEM_DOBRADICA &&
      !outro.vsChaves?.MATERIAL_PORTAS && !window.gravadoVS,"destino artigo");
   verificar(s.layouts[0].L.parts.some(p=>p.inst===m.estrutura[0].id&&p.mat==="PLC1"),"seguir portas");
   c.editor(null);botao("Materiais").click();botao("Importar modelo").click();await espera();
   verificar(!window.gravadoVS,"orçamento gravado sem aplicar");
   botao("Rever impacto no orçamento").click();await espera();
   const esperarBotao=async nome=>{
     for(let i=0;i<20 && !botao(nome);i++) await espera();
     verificar(botao(nome),"botão em falta "+nome+" · "+[...document.querySelectorAll("dialog[open]")].map(d=>d.textContent.slice(0,200)));
     return botao(nome);
   };
   const quadroVS=(await esperarBotao("Voltar sem gravar")).closest("dialog");
   verificar(!window.gravadoVS && ["P2 PLC2","1 de 2 itens simulados","Custeio protegido","Dif. custo","Total simulado"].every(t=>quadroVS.textContent.includes(t)),"prévia do orçamento");
   botao("Voltar sem gravar").click();await espera();
   verificar(!window.gravadoVS,"cancelar gravou o orçamento");
   botao("Rever impacto no orçamento").click();await espera();
   (await esperarBotao("Confirmar e gravar ValueSet")).click();
   for(let i=0;i<20 && !window.gravadoVS;i++) await espera();
   await espera();
   verificar(window.gravadoVS?.token==="previsao","confirmação da prévia");
   verificar(Object.keys(window.gravadoVS.escolhas).length===1 && window.gravadoVS.escolhas.MATERIAL_PORTAS.ref==="PLC1" &&
      window.gravadoVS.escolhas.MATERIAL_PORTAS.grupo[1].p===2 && window.gravadoVS.base.MATERIAL_PORTAS==="PLC2","destino orçamento "+JSON.stringify(window.gravadoVS));
   document.querySelector("#helpdlg")?.close();
   for(let i=0;i<45 && !document.querySelector("#mt-rever");i++) await espera();
   const rever=document.querySelector("#mt-rever");
   verificar(rever,"botão de avisos"); rever.click();
   const revisao=document.querySelector("dialog[open]");
   verificar(revisao?.textContent.includes("Sem linhas de custeio"),"lista de avisos");
   revisao.querySelector("button").click();
   const fecho=JSON.parse(window.detalhesFecho3D());
   verificar(fecho.artigos.length===window.estadoFecho3D() && fecho.artigos.every(a=>a.nome),"identificação ao fechar");
   verificar(window.estadoFecho3D()>0,"aviso ao fechar "+window.estadoFecho3D()+" "+Array.from(document.querySelectorAll("dialog[open]")).map(x=>x.id));
   Array.from(document.querySelectorAll("button")).find(b=>b.textContent==="Verificar orçamento 3D").click();
   for(let i=0;i<40 && !document.querySelector("#modal-body").textContent.includes("Sem linhas de custeio");i++) await espera();
   verificar(document.querySelector("#modal-body").textContent.includes("Sem linhas de custeio"),"conferência");
   document.querySelector("#helpdlg")?.close();
   s.P.modules=[vinculado]; s.sel=null; s.render();
   await espera();
   const lote=[...document.querySelectorAll("button")].find(b=>b.textContent==="Atualizar todos");
   lote.click(); await espera();
   verificar(!window.gravouItem && document.querySelector("#modal-body").textContent.includes("Custeio protegido"),"lote protegido");
   verificar(document.querySelector("#modal-body").textContent.includes("Nenhum item atualizado"),"resumo protegido");
   document.querySelector("#helpdlg")?.close();
   // 12.15p · «Atualizar todos»: desenho igual só se mantém se o custeio de hoje der o preço gravado
   {
     const it=window.itensTeste.find(i=>i.id===13), antes={...it}, pend=vinculado.pendente3d, lig={...vinculado.martelo};
     const corpo=()=>document.querySelector("#modal-body").textContent;
     it.protegido=""; it.desenho=it.desenho||{}; vinculado.martelo.revisao=it.revisao; delete vinculado.pendente3d; window.baseTeste(vinculado);
     it.preco=100; document.querySelector("#modal-body").textContent=""; lote.disabled=false; lote.click(); for(let i=0;i<40 && !corpo();i++) await espera();
     verificar(!window.gravouItem && corpo().includes("Sem alterações no desenho"),"desenho igual e preço igual: mantido "+corpo().slice(0,200));
     document.querySelector("#helpdlg")?.close();
     it.preco=90; document.querySelector("#modal-body").textContent=""; lote.disabled=false; lote.click(); for(let i=0;i<200 && !corpo() && !document.querySelector("dialog[open]:not(:has(#modal-body))");i++) await espera();
     await espera();
     const texto=[...document.querySelectorAll("dialog[open]")].map(d=>d.textContent).join(" ")+corpo();
     verificar(!corpo().includes("Sem alterações no desenho") && /Reinicie o Martelo|Preço unitário|rever antes de gravar/.test(texto),"desenho igual e preço diferente: segue para a gravação "+texto.slice(0,300));
     document.querySelectorAll("dialog[open]").forEach(d=>d.close());
     for(const k of Object.keys(it)) if(!(k in antes)) delete it[k];
     Object.assign(it,antes); Object.assign(vinculado.martelo,lig); if(pend) vinculado.pendente3d=pend; window.baseTeste(vinculado,false);
   }
   Model.REGRAS.ops.FERRAGEM_DOBRADICA=[{p:3,ref:"FER0017"}];
   s.sel={type:"module",mod:vinculado.id};s.ui.left="lib";s.ui.libQ="canto cego";s.render();
   const cartao=document.querySelector('[aria-label="Canto cego direito"]');
   verificar(cartao,"cartão da biblioteca");
   [...cartao.querySelectorAll("button")].find(b=>b.textContent==="Aplicar ao artigo").click();
   botao("Aplicar ao desenho").click();
   const aplicado=s.P.modules[0];
   verificar(aplicado.martelo.item_id===13 && aplicado.h===2477 && aplicado.canto.lado==="D" &&
     aplicado.vsChaves.MATERIAL_PORTAS==="PLC1" && !window.gravouItem,"canto no pedido existente");
   const tab=nome=>[...document.querySelectorAll("button")].find(b=>b.textContent===nome);
   tab("Rever custeio protegido").click();await espera();
   verificar(!window.gravouItem,"rever custeio protegido não grava");
   verificar(botao("Criar nova versão"),"comparação "+[...document.querySelectorAll("dialog[open]")].map(d=>d.textContent.slice(0,90)));
   const quadro=botao("Criar nova versão").closest("dialog");
   for(let i=0;i<10 && !quadro.textContent.includes("Preço unitário gravado");i++) await espera();
   verificar(quadro.textContent.includes("Preço unitário gravado") && !quadro.textContent.includes("Pré-visualizar atualização seletiva"),quadro.textContent);
   quadro.close();
   window.itensTeste.find(x=>x.id===13).desenho={name:"Teste"};
   window.bloqueioTeste("Versão enviada");
   verificar(tab("🔒 Versão bloqueada").disabled && lote.disabled && tab("🔓 Desbloquear para corrigir").style.display!=="none","gravação bloqueada");
   tab("Comparar / versão").click();await espera();await espera();
   const consulta=botao("Criar nova versão").closest("dialog");
   verificar(consulta.textContent.includes("Simulação completa") &&
     !/Escolher preços por linha|Operações, ferragens e orlas|atualização seletiva/.test(consulta.textContent),
     "menu de consulta "+consulta.textContent);
   consulta.close();
   window.bloqueioTeste("");
   tab("Comparar / versão").click();await espera();await espera();
   botao("Operações, ferragens e orlas").click();await espera();
   verificar(botao("Pré-visualizar alterações").disabled,"componentes desmarcados");
   botao("Escolher preços por linha").click();await espera();
   const opcoesPreco=[...document.querySelectorAll('dialog[open] select[aria-label^="Preço de"]')];
   verificar(opcoesPreco.length===2 && botao("Pré-visualizar preços aceites").disabled,"manter por defeito");
   opcoesPreco[0].value="sim";opcoesPreco[0].dispatchEvent(new Event("change"));
   const textoImpacto=opcoesPreco[0].closest("dialog").textContent;
   verificar(textoImpacto.includes("impacto escolhido +2,50") && textoImpacto.includes("FER1 · quantidade manual"),"impacto e proteção "+textoImpacto.slice(-800));
   botao("Pré-visualizar preços aceites").click();await espera();
   verificar(!window.gravouPrecos,"prévia gravou");botao("Gravar só os preços aceites").click();await espera();
   botao("Gravar preços").click();await espera();await espera();
   verificar(window.gravouPrecos?.aceites.join()==="A" && aplicado.martelo.revisao==="r2","gravação seletiva");
   botao("Criar nova versão").closest("dialog").close();
   tab("Copiar artigo").click();await espera();
   verificar(window.transferencia && !window.transferencia.martelo && !window.transferencia.vsChaves,"cópia limpa");
   const inicial=s.P.modules.length;
   tab("Colar artigo").click();await espera();botao("Sim").click();await espera();
   const copia=s.P.modules.at(-1);
   verificar(s.P.modules.length===inicial+1 && copia.name==="RP_03" && copia.id!==aplicado.id &&
    !copia.martelo && copia.pendente3d && copia.canto.lado==="D" && !window.gravouItem,"colagem independente "+copia.name);
   const uniao={cod:"SISTEMAS_UNIAO",vs:"FERRAGEM_UNIOES",tipo:"FERRAGEM",prioridade:2,qt:8};
   const falta={item:{preco:99},linhas:[uniao,uniao]};
   const difUnioes=c.compararLinhas(falta,{preco:99,linhas:[uniao,uniao]});
   verificar(difUnioes.some(t=>t.includes("16") && t.includes("P2") && t.includes("Gravado")),"parafusos em falta no custeio gravado");
   const prova=document.createElement("canvas");
   prova.width=16;prova.height=16;
   const pincel=prova.getContext("2d");
   pincel.fillStyle="#995522";pincel.fillRect(0,0,16,16);
   const anteriorIVIS=window.amostraReal;
   window.amostraReal=prova.toDataURL();
   const amostra=s.view.material("PLC1","","SONAE_M6342_19MM");
   const fotoId=77777;
   const expositor=Model.artigo({estrutura:Model.caixa({portas:2}),w:900,h:2200,d:400});
   expositor.martelo={item_id:fotoId};s.P.modules=[expositor];
   verificar(c.fotos(fotoId,360,320).aguardar,"captura antecipada");
   let imagens;
   for(let i=0;i<20;i++){await espera();imagens=c.fotos(fotoId,360,320);if(!imagens.aguardar)break;}
   verificar(amostra.map.image.width===16 && imagens.aberto.startsWith("data:image/png") && imagens.fechado.startsWith("data:image/png"),"textura antes das duas capturas");
   window.amostraReal=anteriorIVIS;
   // Falha de escrita: o botão nunca diz «Gravado» e volta ao normal quando a gravação passa.
   window.falhaGravar=true;guardar3d.click();await espera();
   verificar(guardar3d.textContent.startsWith("Por gravar") && !guardar3d.textContent.includes("Gravado"),"sucesso indevido "+guardar3d.textContent);
   await window.guardaJa();
   verificar(guardar3d.textContent.startsWith("Por gravar"),"gravação automática falhada sem sinal no botão");
   window.falhaGravar=false;guardar3d.click();await espera();
   verificar(guardar3d.textContent.includes("Gravado"),"gravar depois da falha "+guardar3d.textContent);
   // 12.16a · modo cliente, botões no canto do 3D, anular / refazer à vista, 2.º artigo encostado e aviso em «Todos»
   {
     document.querySelectorAll("dialog[open]").forEach(d=>d.close());
     const q=x=>document.querySelector(x), visivel=e=>!!e && getComputedStyle(e).display!=="none";
     const tecla=k=>window.dispatchEvent(new KeyboardEvent("keydown",{key:k,bubbles:true}));
     const separador=nome=>[...document.querySelectorAll("#mt-tabs button")].find(b=>b.firstChild.textContent===nome);
     verificar(q("#t-cliente")?.title.length>10,"botão do modo cliente com explicação");
     verificar(q("header .tag").textContent.includes("3D 12.19k"),"marca de revisão "+q("header .tag").textContent);
     // 2.º artigo encostado ao último, com o mesmo afastamento da parede e a mesma elevação
     const primeiro=s.P.modules[0]; primeiro.x=400; primeiro.z=120; primeiro.elev=250;
     const mais=()=>[...document.querySelectorAll("#mt-tabs button")].find(b=>b.textContent==="+ Artigo").click();
     mais(); await espera();
     const segundo=s.P.modules[1];
     verificar(s.P.modules.length===2 && segundo.x===400+primeiro.w && segundo.z===120 && segundo.elev===250,"2.º artigo encostado "+JSON.stringify([segundo.x,segundo.z,segundo.elev,primeiro.w]));
     mais(); await espera();
     verificar(s.P.modules[2].x===segundo.x+segundo.w && s.P.modules[2].elev===250,"3.º artigo encostado ao 2.º "+s.P.modules[2].x);
     // modo cliente: a barra de baixo fica só com o preço
     separador(segundo.name).click();
     for(let i=0;i<40 && !q("#mt-det").innerText.includes("Custo");i++) await espera();
     segundo.qty=2; separador(segundo.name).click();
     for(let i=0;i<40 && !q("#mt-det").innerText.includes("Total × 2");i++) await espera();
     const barra=()=>q("#mt-det").innerText;
     verificar(/Custo/.test(barra()) && /Margens/.test(barra()) && /Total × 2/.test(barra()) && visivel(q("#cost-btn")),"barra normal com custo e margens "+barra());
     verificar(!document.body.classList.contains("modo-cliente") && !q("#t-cliente").classList.contains("on"),"modo cliente desligado por omissão");
     q("#t-cliente").click();
     verificar(document.body.classList.contains("modo-cliente") && q("#t-cliente").classList.contains("on") && localStorage.getItem("cfg3d_cliente")==="1","modo cliente ligado");
     verificar(!/Custo|Margens|Peças|Ferragens|Linhas|Conferir/.test(barra()) && /Total × 2/.test(barra()),"barra do modo cliente "+barra());
     verificar(q("#mt-preco b").textContent.includes("100,00") && visivel(q("#mt-preco")),"preço à vista no modo cliente "+q("#mt-preco").textContent);
     verificar(!visivel(q("#cost-btn")) && [...document.querySelectorAll("#mt-row > button")].filter(b=>/Comparar|Verificar/.test(b.textContent)).every(b=>!visivel(b)),"conferências de custeio escondidas");
     verificar(![...document.querySelectorAll("#inspector button")].some(b=>b.textContent==="Conferir peças" && visivel(b)),"«Conferir peças» escondido no painel");
     const linhaMP=()=>{s.searchMP("",()=>{},true,"teste");const d=q("#mpdlg"),t=d.innerText;d.close();return t;};
     verificar(linhaMP().includes("FER0017") && !linhaMP().includes("€"),"pesquisa de matérias-primas sem preço de compra "+linhaMP().slice(0,200));
     // «Todos»: o total é o gravado e há artigos por atualizar
     separador("Todos").click(); await espera();
     verificar(visivel(q("#mt-falta")) && /há [0-9]+ artigos por atualizar/.test(q("#mt-falta").textContent) && q("#mt-preco").textContent.includes("Total gravado"),"aviso em Todos "+q("#mt-det").textContent+q("#mt-preco").textContent);
     tecla("F9");
     verificar(!document.body.classList.contains("modo-cliente") && !localStorage.getItem("cfg3d_cliente") && visivel(q("#cost-btn")),"F9 desliga o modo cliente");
     verificar(linhaMP().includes("€"),"pesquisa de matérias-primas volta a mostrar o preço");
     // anular / refazer: na faixa de cima e no teclado (os botões do canto do 3D saíram na 12.16b)
     const largura=s.P.modules[0].w;
     s.change(()=>{s.P.modules[0].w=largura+10;});
     verificar(!q("#t-undo").disabled && q("#t-redo").disabled,"anular disponível depois de uma alteração");
     q("#t-undo").click();
     verificar(s.P.modules[0].w===largura && !q("#t-redo").disabled,"anular na faixa "+s.P.modules[0].w);
     q("#t-redo").click();
     verificar(s.P.modules[0].w===largura+10,"refazer na faixa");
     document.activeElement?.blur();
     window.dispatchEvent(new KeyboardEvent("keydown",{key:"z",ctrlKey:true,bubbles:true}));
     verificar(s.P.modules[0].w===largura,"Ctrl+Z");
     window.dispatchEvent(new KeyboardEvent("keydown",{key:"y",ctrlKey:true,bubbles:true}));
     verificar(s.P.modules[0].w===largura+10,"Ctrl+Y");
   }
   // 12.16b · sem botões no canto do 3D, ecrã de entrada, interiores prontos por coluna e «Falta alguma coisa?»
   {
     document.querySelectorAll("dialog[open]").forEach(d=>d.close());
     const q=x=>document.querySelector(x), visivel=e=>!!e && getComputedStyle(e).display!=="none";
     s.faltas=faltasReais;
     const mk=k=>Model.TEMPLATES[k].make(), cartaoInt=n=>q('#inspector .intcard[aria-label="'+n+'"]');
     // 0 · os botões do canto saíram; no modo cliente a faixa de cima continua a abrir e a fechar as portas
     verificar(!q(".canto") && !q("#c-portas") && !q("#c-cotas") && !q("#c-undo") && !q("#c-redo"),"botões do canto retirados");
     q("#t-cliente").click();
     verificar(visivel(q('[data-doors="closed"]')) && visivel(q("#t-cotas")) && visivel(q("#t-undo")),"faixa de cima à vista no modo cliente");
     q('[data-doors="closed"]').click(); verificar(s.ui.doorMode==="closed","fechar portas no modo cliente");
     q('[data-doors="open"]').click(); verificar(s.ui.doorMode==="open","abrir portas no modo cliente");
     q("#t-cliente").click();
     // 1 · ecrã de entrada: só com o projeto vazio; modelos do utilizador primeiro; um clique cria o artigo
     const antesLib=s.lib;
     verificar(!q("#inicio"),"ecrã de entrada com artigos no projeto");
     s.lib=[{id:"Lteste",code:"MOD-900",n:"RP_2_PORTAS_TESTE",cat:"Roupeiros",m:s.copiaParaLib(mk("roupeiro"),"RP_2_PORTAS_TESTE")}];
     s.P.modules=[]; s.sel=null; s.render();
     const cartoes=()=>[...document.querySelectorAll("#inicio .libcard")];
     verificar(q("#inicio h2")?.textContent==="Começar por um modelo" && cartoes().length>=7 && cartoes().length<=10,"cartões do ecrã de entrada "+cartoes().length);
     verificar(cartoes()[0].querySelector("b").textContent==="RP_2_PORTAS_TESTE" && cartoes()[0].querySelector("small").textContent==="A × L × P: 2600 × 1000 × 600 mm" && cartoes()[0].querySelector("svg"),"modelo do utilizador primeiro, com medidas e miniatura "+cartoes()[0].textContent);
     verificar(cartoes().at(-1).querySelector("b").textContent==="Móvel vazio" && cartoes().every(c=>c.title.length>10),"cartão «Móvel vazio» e explicações");
     cartoes()[0].click();
     verificar(s.P.modules.length===1 && s.P.modules[0].libId==="Lteste" && s.P.modules[0].estrutura.some(o=>o.tipo==="portas") && !q("#inicio"),"um clique cria o artigo do modelo e o painel sai");
     q("#t-undo").click();
     verificar(!s.P.modules.length && q("#inicio"),"anular volta ao ecrã de entrada");
     cartoes().at(-1).click();
     verificar(s.P.modules.length===1 && !s.P.modules[0].estrutura.length && !q("#inicio"),"móvel vazio");
     // 2 · interiores prontos: 5 cartões; uma coluna, anular, todas as colunas; bloco de gavetas da biblioteca; portas e estrutura ficam
     let r3=mk("roupeiro_3v"); s.P.modules=[r3]; s.sel={type:"module",mod:r3.id}; s.render();
     const estrutura=JSON.stringify(r3.estrutura), itens=()=>s.P.modules[0].root.kids.map(k=>k.kids?"bloco":k.items.map(i=>i.tipo).join("+"));
     const NOMES=["Só prateleiras","Maleiro + varão + 2 prateleiras","2 varões + 2 prateleiras","Maleiro + varão + bloco 3 gavetas","Prateleiras + bloco 3 gavetas"];
     const cartoesInt=()=>[...document.querySelectorAll("#inspector .intcard")];
     verificar(cartoesInt().map(b=>b.getAttribute("aria-label")).join("|")===NOMES.join("|") && cartoesInt().every(b=>b.title.length>10 && b.querySelector("svg")),"os 5 cartões dos interiores, por ordem "+cartoesInt().map(b=>b.textContent));
     const antes3=itens().join("|");
     cartaoInt(NOMES[2]).click();
     verificar(itens().join("|")===antes3 && q("#toast").textContent.includes("3 colunas"),"com 3 colunas e nenhuma escolhida, pede para escolher");
     s.sel={type:"leaf",mod:r3.id,leaf:r3.root.kids[1].id}; s.render();
     // sem o modelo do gaveteiro na biblioteca, os cartões com bloco ficam apagados e não mexem no desenho
     verificar(cartaoInt(NOMES[3]).classList.contains("off") && cartaoInt(NOMES[4]).classList.contains("off") && !cartaoInt(NOMES[0]).classList.contains("off"),"cartões com bloco apagados sem o modelo");
     cartaoInt(NOMES[3]).click();
     verificar(itens().join("|")===antes3 && q("#toast").textContent.includes("BLOCO_3_GVT_INT"),"sem o modelo, avisa e não mexe "+q("#toast").textContent);
     cartaoInt(NOMES[2]).click();
     verificar(itens()[1]==="prateleira+varao+prateleira+varao" && itens()[0]==="prateleira+varao" && JSON.stringify(s.P.modules[0].estrutura)===estrutura,"interior só na coluna escolhida "+itens());
     q("#t-undo").click();
     verificar(itens().join("|")===antes3,"anular o interior "+itens());
     q("#t-redo").click();
     verificar(itens()[1]==="prateleira+varao+prateleira+varao","refazer o interior");
     r3=s.P.modules[0]; s.sel={type:"leaf",mod:r3.id,leaf:r3.root.kids[0].id}; s.render(); cartaoInt(NOMES[1]).click();
     { const a=s.P.modules[0].root.kids[0].items, alto=s.leafById(s.P.modules[0].root.kids[0].id).h;
       verificar(a.map(i=>i.tipo+"@"+i.y).join()===["prateleira@"+(alto-380),"varao@"+(alto-450),"prateleira@600","prateleira@300"].join(),"maleiro, varão e 2 prateleiras em baixo "+a.map(i=>i.tipo+"@"+i.y)); }
     // o gaveteiro vem da biblioteca do utilizador (pelo nome): volume com recuo da frente e, lá dentro, o caixote com 3 gavetas
     const caixote=Model.artigo({name:"Zona com peças",w:800,h:610,d:525,estrutura:[Model.inst("lateral",{lado:"E"}),Model.inst("lateral",{lado:"D"}),Model.inst("teto"),Model.inst("fundo"),Model.inst("gavetas_ext",{n:3,alt:190})]});
     const gaveteiro=Model.artigo({name:"BLOCO_3_GVT_INT",w:800,h:610,d:600,root:{id:Model.uid("v"),dir:"d",virt:true,sizes:[75,null],ratio:[1,1],adj:{},kids:[Model.leaf([]),Object.assign(Model.leaf([]),{sub:caixote})]}});
     s.lib=[...s.lib.filter(x=>!x.fab),{id:"Lgvt",code:"MOD-901",n:"BLOCO_3_GVT_INT",cat:"Blocos para zonas",m:s.copiaParaLib(gaveteiro,"BLOCO_3_GVT_INT")}];
     r3=s.P.modules[0]; s.sel={type:"module",mod:r3.id}; s.render();
     verificar(!cartaoInt(NOMES[3]).classList.contains("off") && cartaoInt(NOMES[3]).title.includes("BLOCO_3_GVT_INT"),"cartões com bloco ativos com o modelo na biblioteca");
     const antesBloco=JSON.stringify(s.P.modules[0].root), passos=()=>q("#t-undo").disabled;
     [...document.querySelectorAll("#inspector label.inc")].find(l=>l.textContent.includes("Aplicar a todas as colunas")).querySelector("input").click();
     cartaoInt(NOMES[3]).click();
     const colunas=()=>s.P.modules[0].root.kids;
     verificar(colunas().every(k=>k.dir==="h" && k.virt && k.pronto && k.sizes[0]===610 && k.sizes[1]===null && k.kids[0].sub?.libId==="Lgvt" && JSON.stringify(k.kids[0].sub).includes("gavetas_ext") &&
       k.kids[0].sub.root.sizes[0]===75 && k.kids[1].items.map(i=>i.tipo).join("+")==="prateleira+varao") && JSON.stringify(s.P.modules[0].estrutura)===estrutura,"bloco de gavetas em todas as colunas "+JSON.stringify(colunas()).slice(0,400));
     { const lf=s.leafById(colunas()[1].kids[1].id), sub=s.layouts.find(l=>l.m===colunas()[1].kids[0].sub);
       verificar(lf && Math.abs(lf.h-(2487-610))<1 && sub && Math.abs(sub.m.h-610)<1 && Math.abs(sub.m.w-lf.w)<1 && colunas()[1].kids[1].items[0].y===Math.round(lf.h-380),"alturas: bloco 610 e o resto por cima "+JSON.stringify([lf?.h,sub?.m.h,sub?.m.w,lf?.w]));
       verificar(s.colunasDe(s.P.modules[0]).length===3 && !s.faltas().some(x=>x.text.includes("coluna vazia")),"coluna com bloco conta como uma e não é vazia "+s.faltas().map(x=>x.text)); }
     q("#t-undo").click();
     verificar(JSON.stringify(s.P.modules[0].root)===antesBloco,"um só passo de anular para as 3 colunas");
     q("#t-redo").click(); s.ui.intTodas=false;
     // voltar a escolher um interior com o bloco escolhido: troca a coluna inteira, sem deixar o bloco antigo
     const idColuna=colunas()[2].id;
     s.sel={type:"module",mod:colunas()[2].kids[0].sub.id}; s.render(); cartaoInt(NOMES[4]).click();
     verificar(colunas()[2].id===idColuna && colunas()[2].kids.length===2 && colunas()[2].kids[0].sub.libId==="Lgvt" && colunas()[2].kids[1].items.length>=2 && colunas()[2].kids[1].items.every(i=>i.tipo==="prateleira") && colunas()[1].kids[1].items.length===2,"prateleiras + bloco só nessa coluna "+JSON.stringify(colunas()[2]).slice(0,300));
     s.sel={type:"leaf",mod:s.P.modules[0].id,leaf:colunas()[2].kids[1].id}; s.render(); cartaoInt(NOMES[0]).click();
     verificar(colunas()[2].id===idColuna && !colunas()[2].kids && !colunas()[2].pronto && colunas()[2].items.every(i=>i.tipo==="prateleira") && JSON.stringify(s.P.modules[0].estrutura)===estrutura,"só prateleiras tira o bloco "+JSON.stringify(colunas()[2]).slice(0,300));
     { // coluna já dividida por uma prateleira: sai o interior todo, a zona e os ajustes dela ficam; gavetas exteriores não são coluna
       const m=mk("roupeiro"); s.P.modules=[m]; s.render();
       s.ui.shelfSplit=true; s.addItem("prateleira",m.root.id,1200);
       const a=s.P.modules[0], id=a.root.id; a.root.adj={x0:5};
       verificar(a.root.kids && s.colunasDe(a).length===1,"coluna com prateleira a dividir");
       s.sel={type:"leaf",mod:a.id,leaf:a.root.kids[1].id}; s.render(); cartaoInt(NOMES[2]).click();
       const b=s.P.modules[0].root;
       verificar(!b.kids && b.id===id && b.adj.x0===5 && b.items.map(i=>i.tipo).join("+")==="prateleira+varao+prateleira+varao","interior substituído, zona mantida "+JSON.stringify(b));
       const z=mk("zonas"); s.P.modules=[z]; s.sel={type:"module",mod:z.id}; s.render();
       s.ui.intTodas=true; s.aplicarInterior("prat"); s.ui.intTodas=false;
       const subs=s.P.modules[0].root.kids.map(k=>k.sub);
       verificar(subs[0].root.items.length===0 && subs[0].estrutura[0].tipo==="gavetas_ext" && subs[1].root.items.every(i=>i.tipo==="prateleira") && subs[1].estrutura[0].tipo==="portas","blocos em zonas "+JSON.stringify(subs.map(x=>x.root.items.length)));
     }
     // 3 · «Falta alguma coisa?»: lembretes sem falsos alarmes
     const faltas=()=>{s.render();return s.faltas().map(x=>x.text.replace(/^[^:]+: /,""));};
     const rp=mk("roupeiro"), porta=rp.estrutura.find(o=>o.tipo==="portas"); rp.name="RP_FALTAS";
     s.P.modules=[rp]; s.sel={type:"module",mod:rp.id};
     verificar(!faltas().length && !q("#warn .lemb"),"roupeiro completo sem lembretes "+faltas());
     porta.ferr.puxador={off:true};
     verificar(faltas().join()==="2 portas sem puxador" && q("#warn .lemb")?.textContent==="Falta alguma coisa? (1)" && q("#warn .lemb").title.length>10,"porta sem puxador "+faltas());
     q("#warn .lemb").click();
     verificar(q("#warn").classList.contains("openf") && visivel(q("#warn .wlist.fl")) && q("#warn .wlist.fl").textContent.includes("sem puxador"),"lista dos lembretes");
     porta.ferr.puxador={ref:"FER0103"}; verificar(!faltas().length,"puxador «J» fresado conta "+faltas());
     porta.ferr.puxador={ref:"FER0105"}; verificar(!faltas().length,"tic-tac conta "+faltas());
     const rodape=rp.estrutura.find(o=>o.tipo==="rodape"); rp.estrutura=rp.estrutura.filter(o=>o!==rodape);
     verificar(faltas().join()==="roupeiro de abrir sem rodapé","sem rodapé "+faltas());
     rp.estrutura.push(Model.inst("pes",{alt:100}));
     verificar(faltas().join()==="sem rodapé (tem pés à vista) — só para lembrar","pés à vista "+faltas());
     rp.estrutura=rp.estrutura.filter(o=>o.tipo!=="pes").concat([rodape]); rp.root.items=[];
     verificar(faltas().length===1 && faltas()[0].startsWith("coluna vazia"),"coluna vazia "+faltas());
     rp.estrutura=rp.estrutura.filter(o=>o.tipo!=="portas");
     verificar(faltas().join()==="caixote sem frentes nem interior","sem frentes nem interior "+faltas());
     rp.root.items=[Model.item("prateleira",900)];
     verificar(!faltas().length,"roupeiro sem portas é legítimo "+faltas());
     s.P.modules=[mk("estante"),mk("roupeiro_gav"),mk("inferior_gav"),mk("superior"),mk("lavandaria")];
     verificar(!faltas().length,"modelos de fábrica completos sem lembretes "+faltas());
     // antes de «Criar no Martelo»: lista com «Voltar» (nada grava) e «Continuar mesmo assim»
     const semPux=mk("roupeiro"); semPux.name="RP_SEM_PUX"; semPux.estrutura.find(o=>o.tipo==="portas").ferr.puxador={off:true};
     s.P.modules=[semPux]; s.sel={type:"module",mod:semPux.id}; s.render(); await espera();
     verificar(c.faltas().join()==="RP_SEM_PUX: 2 portas sem puxador" && !c.faltas([987654]).length,"lembretes para o PDF dos desenhos "+c.faltas());
     const criar=q("#mt-row button.p"), dialogo=()=>[...document.querySelectorAll("dialog[open]")].find(d=>d.textContent.includes("Falta alguma coisa?"));
     window.gravouItem=false; criar.disabled=false; criar.click();
     for(let i=0;i<30 && !dialogo();i++) await espera();
     verificar(dialogo()?.textContent.includes("2 portas sem puxador") && ["Voltar","Continuar mesmo assim"].every(t=>[...dialogo().querySelectorAll("button")].some(b=>b.textContent===t)),"pergunta antes de criar "+criar.textContent+" · "+q("#mt-est")?.textContent);
     [...dialogo().querySelectorAll("button")].find(b=>b.textContent==="Voltar").click(); await espera();
     verificar(!dialogo() && !window.gravouItem && q("#mt-est").textContent.includes("Nada gravado") && !criar.disabled,"«Voltar» não grava "+q("#mt-est").textContent);
     criar.click();
     for(let i=0;i<30 && !dialogo();i++) await espera();
     [...dialogo().querySelectorAll("button")].find(b=>b.textContent==="Continuar mesmo assim").click();
     await espera();
     verificar(!dialogo() && (criar.disabled || q("dialog[open]") || window.gravouItem),"«Continuar mesmo assim» segue para a gravação "+q("#mt-est").textContent);
     document.querySelectorAll("dialog[open]").forEach(d=>d.close());
     s.lib=antesLib;
   }
   // 12.17a / 12.17b · roupeiro sutado: contorno 2400 → 900 visto de frente num roupeiro de 3 portas (bisel, rodateto em rampa,
   // caixas do volume com a forma real) e, no fim, o mesmo roupeiro sutado de lado (a descer para trás)
   {
     document.querySelectorAll("dialog[open]").forEach(d=>d.close());
     const q=x=>document.querySelector(x), perto=(a,b,t=1)=>Math.abs(a-b)<=t;
     const novo=Model.TEMPLATES.roupeiro_3v.make(); Object.assign(novo,{name:"RP_SUTADO",h:2400,x:0});
     const idsAntes=new Proxy({}, {get:(_,k)=>k}); c.ids(idsAntes); // todas as peças «existem»: o id é o próprio código
     s.P.modules=[novo]; s.sel={type:"module",mod:novo.id}; s.limpaHistorico(); s.render(); await espera();
     const M0=()=>s.P.modules[0], pecas=()=>s.layouts.filter(l=>l.top===M0()).flatMap(l=>l.L.parts);
     const retrato=()=>JSON.stringify(pecas().map(p=>[p.key,p.x,p.y,p.z,p.w,p.h,p.d,p.cut,p.poly,p.ang,p.sut,p.rc]));
     const semDesenho=()=>{ const cfg=c.configDe(M0()).config; return JSON.stringify({...cfg,desenho:null}); };
     const pecas0=retrato(), cfg0=semDesenho(), avisos0=s.warns.length;
     verificar(!pecas().some(p=>p.rc || p.poly || p.ang!=null || p.sut) && !JSON.parse(cfg0).operacoes.some(o=>/SUTADO/.test(o.descricao)),"artigo sem contorno com peças recortadas");
     // invariante: um contorno com as alturas todas iguais à do artigo é o retângulo de sempre
     M0().contorno={vista:"frente",pts:[[0,2400],[700,2400],[1500,2400]]}; s.render();
     verificar(Model.perfil(M0())===null && Model.alturaEm(M0(),700)===2400 && retrato()===pecas0 && semDesenho()===cfg0,"contorno retangular mudou o artigo");
     delete M0().contorno; s.render();
     // editor: botão no painel do artigo, ponto novo com um clique na linha, medida escrita, tirar ponto, OK
     const botao=()=>[...document.querySelectorAll("#inspector button")].find(b=>b.textContent.startsWith("Forma do volume"));
     verificar(botao()?.title.includes("escadas"),"botão «Forma do volume (sutado)…» com explicação");
     botao().click();
     const lista=()=>[...document.querySelectorAll("#fv-lista input:not(.fv-ang)")], angs=()=>[...document.querySelectorAll("#fv-lista input.fv-ang")];
     const vistas=()=>[...document.querySelectorAll("#fv-vista button")];
     verificar(q("#modal").open && q("#modal-title").textContent.includes("Forma do volume") && vistas().length===4 && vistas()[0].classList.contains("on") && !vistas()[2].disabled && vistas()[3].disabled && vistas()[3].title.includes("próxima fase")
       && vistas().every(b=>b.title.length>10) && angs().length===2 && angs()[0].disabled && angs().every(i=>i.title.length>10) && lista().length===4 && lista()[0].disabled && lista()[2].disabled && lista().every(i=>i.title.length>10)
       && [...document.querySelectorAll("#modal-body button")].every(b=>b.title.length>5),"janela da forma do volume "+lista().length);
     // (a página do ensaio não tem janela: os píxeis calculam-se pela escala do desenho, como faz o editor)
     const em=(x,y)=>{ const r=q("#fv-tela svg").getBoundingClientRect(), k=640/r.width, sc=Math.min(548/1500,268/2400); return {bubbles:true,clientX:r.left+(46+x*sc)/k,clientY:r.top+(314-y*sc)/k}; };
     q('#fv-tela [data-seg="0"]').dispatchEvent(new PointerEvent("pointerdown",{...em(750,2400),pointerId:1}));
     q("#fv-tela").dispatchEvent(new PointerEvent("pointerup",{bubbles:true,pointerId:1}));
     verificar(lista().length===6 && perto(+lista()[2].value,750) && +lista()[3].value===2400 && !lista()[2].disabled,"clique na linha cria um ponto a meio "+lista().map(i=>i.value)+" · "+q("#fv-msg").textContent);
     // arrastar o ponto novo: desce e anda para a esquerda, ao milímetro
     q('#fv-tela [data-pt="1"]').dispatchEvent(new PointerEvent("pointerdown",{...em(750,2400),pointerId:2}));
     q("#fv-tela").dispatchEvent(new PointerEvent("pointermove",{...em(700,2000),pointerId:2}));
     q("#fv-tela").dispatchEvent(new PointerEvent("pointerup",{bubbles:true,pointerId:2}));
     verificar(perto(+lista()[2].value,700) && perto(+lista()[3].value,2000) && Number.isInteger(+lista()[2].value) && Number.isInteger(+lista()[3].value),"arrastar o ponto "+lista().map(i=>i.value));
     [...document.querySelectorAll("#fv-lista button")][1].click();
     verificar(lista().length===4,"tirar o ponto");
     // escrever a inclinação do troço acerta a altura do ponto: −45° em 1500 mm = desce 1500
     angs()[1].value="-45"; angs()[1].dispatchEvent(new Event("change"));
     verificar(+lista()[3].value===900 && perto(+angs()[1].value,-45,0.01),"inclinação escrita "+lista().map(i=>i.value));
     lista()[3].value="1000"; lista()[3].dispatchEvent(new Event("change"));
     lista()[3].value="900"; lista()[3].dispatchEvent(new Event("change"));
     verificar(q("#fv-msg").textContent==="Sutado: altura de 2400 a 900 mm." && q("#fv-tela svg text").textContent.includes("°"),"cotas do contorno "+q("#fv-msg").textContent);
     [...document.querySelectorAll("#modal-body button")].find(b=>b.textContent==="OK").click(); await espera();
     verificar(!q("#modal").open && JSON.stringify(M0().contorno)==='{"vista":"frente","pts":[[0,2400],[1500,900]]}' && M0().h===2400,"contorno gravado "+JSON.stringify(M0().contorno));
     // peças recortadas
     const m=M0(), L=s.layouts.find(l=>l.m===m).L, ps=pecas(), topo=p=>p.y+p.h-m.elev;
     const latE=ps.find(p=>p.tipo==="lateral" && p.x<100), latD=ps.find(p=>p.tipo==="lateral" && p.x>1000);
     // bisel: o topo das laterais é cortado pelo ângulo da rampa (polígono na espessura), também na do lado alto
     const baixo=p=>Math.min(...p.poly.filter(v=>v[1]>p.y+1).map(v=>v[1]))-m.elev;
     verificar(perto(topo(latE),2400) && latD.rc && perto(topo(latD),Model.alturaEm(m,latD.x)) && perto(latD.cut.L,latE.cut.L-(topo(latE)-topo(latD))) && perto(latD.sut,latD.d)
       && [latE,latD].every(p=>p.rc && p.poly?.length===4 && p.polyEixo==="x" && perto(p.sut,p.d) && perto(topo(p)-baixo(p),p.w)) && perto(baixo(latD),900),
       "laterais em bisel "+[topo(latE),topo(latD),latD.cut.L,latD.sut,JSON.stringify(latD.poly)]);
     const divs=ps.filter(p=>p.role==="divider").sort((a,b)=>a.x-b.x);
     verificar(divs.length===2 && divs.every(p=>p.rc && perto(p.sut,p.d) && p.poly?.length===4 && perto(topo(p)-baixo(p),p.w)) && topo(divs[0])>topo(divs[1])+400 && topo(divs[1])>topo(latD),"divisórias "+divs.map(topo));
     const portas=ps.filter(p=>p.role==="door").sort((a,b)=>a.x-b.x);
     verificar(portas.length===3 && portas.every(p=>p.poly?.length===4 && p.rc && p.sut>p.w) && portas[0].h>portas[1].h && portas[1].h>portas[2].h
       && perto(portas[2].cut.L,portas[2].h) && perto(Math.max(...portas[2].poly.map(v=>v[1])),portas[2].y+portas[2].h),"portas com polígono "+portas.map(p=>[p.h,p.sut,p.poly?.length]));
     const costas=ps.find(p=>p.tipo==="costas");
     verificar(costas.poly?.length===4 && costas.sut>1500,"costas com o canto cortado "+JSON.stringify(costas.poly));
     const tetos=ps.filter(p=>p.tipo==="teto" && p.role!=="fixshelf"), rampa=Math.hypot(L.rect.w,Model.alturaEm(m,L.rect.x)-Model.alturaEm(m,L.rect.x+L.rect.w));
     // teto em paralelogramo: pontas a prumo contra as laterais, a mesma inclinação em cima e em baixo
     const tt=tetos[0], esp=tt.cut.T;
     verificar(tetos.length===1 && perto(tt.w,L.rect.w) && perto(tt.cut.L,rampa+esp,1) && tt.ang<-0.7 && perto(tt.sut,2*tt.cut.W) && tt.name.includes("rampa") && tt.poly?.length===4
       && perto(tt.poly[0][0],tt.poly[3][0],0.01) && perto(tt.poly[1][0],tt.poly[2][0],0.01) && perto(tt.poly[3][1]-tt.poly[0][1],esp/Math.cos(tt.ang),0.1) && perto(tt.poly[3][1]-tt.poly[2][1],L.rect.w,1),
       "teto em rampa "+[tetos.length,tt?.w,rampa,tt?.ang,tt?.sut,JSON.stringify(tt?.poly)]);
     // prateleira que encosta à rampa: a ponta fica cortada em ângulo (bisel), mais comprida em baixo do que em cima
     const bis=ps.find(p=>p.tipo==="prateleira" && p.role==="item" && p.poly);
     verificar(bis && bis.rc && perto(bis.sut,bis.d) && perto(Math.max(...bis.poly.map(v=>v[0]))-bis.x,bis.w,0.01) && bis.poly.some(v=>v[1]>bis.y+bis.h-0.1 && v[0]<bis.x+bis.w-10),"prateleira em bisel "+JSON.stringify(bis?.poly));
     verificar(ps.filter(p=>p.tipo==="fundo")[0].rc!==true && L.leaves.length===3 && L.sutado.corte>0,"fundo e zonas ficam como estavam");
     // 3D: porta em polígono esticado e teto rodado
     const malhas=[]; s.view.scene.traverse(o=>{ if(o.isMesh && o.userData?.part) malhas.push(o); });
     verificar(malhas.some(o=>o.userData.part.role==="door" && o.geometry.type==="ExtrudeGeometry") && [tetos[0],latD,divs[0],bis].every(x=>malhas.some(o=>o.userData.part===x && o.geometry.type==="ExtrudeGeometry" && o.rotation.z===0)),"3D sem polígono nas portas, no teto, nas laterais ou na prateleira");
     // caixas do volume e das zonas com a forma real (seleção, tracejado): cortadas pelo contorno; artigo direito = caixa de sempre
     { const cx=Model.caixaSutada(m,{x:m.x,y:m.elev,z:0,w:m.w,h:m.h,d:m.d},L.sutado.k), lf=L.leaves[2], cz=Model.caixaSutada(m,{x:lf.x,y:lf.y,z:lf.z,w:lf.w,h:lf.h,d:lf.d},L.sutado.k);
       verificar(cx?.poly.length===4 && cx.polyEixo==="x" && perto(Math.min(...cx.poly.slice(2).map(v=>v[1])),m.elev+900) && cz?.poly.length===4 && cz.h<lf.h-300
         && Model.caixaSutada({...m,contorno:null},{x:m.x,y:m.elev,z:0,w:m.w,h:m.h,d:m.d},0)===null,"caixa do volume com a forma real "+JSON.stringify([cx?.poly,cz?.poly]));
       let riscos=0; s.view.scene.traverse(o=>{ if(o.isLineSegments && (o.material.isLineDashedMaterial || o.material.depthTest===false) && new Set([...o.geometry.attributes.position.array].filter((_,i)=>i%3===1).map(v=>Math.round(v*1000))).size>=3) riscos++; }); // caixa direita = 2 alturas; cortada = 3 ou mais
       s.sel={type:"leaf",mod:m.id,leaf:lf.id}; s.render();
       verificar(riscos>=2,"seleção e tracejado do volume sem a forma real "+riscos);
       s.sel={type:"module",mod:m.id}; s.render(); }
     // avisos na pastilha: o que não cabe por baixo da rampa e as dobradiças do lado curto
     const textos=s.warns.map(w=>w.text);
     verificar(s.warns.length>avisos0 && textos.some(t=>t.includes("fora do contorno")) && L.sutado.fora.length>=3 && !ps.some(p=>L.sutado.fora.includes(p.item)) && textos.some(t=>t.includes("dobradiças do lado mais baixo")),"avisos do sutado "+textos.join(" | "));
     m.root.kids[2].items.push(Model.item("gaveta_int",700)); s.render();
     verificar(s.warns.some(w=>w.level==="erro" && w.text.includes("Gaveta não cabe por baixo da rampa")),"aviso da gaveta "+s.warns.map(w=>w.text).join(" | "));
     m.root.kids[2].items.pop(); s.render();
     // custeio: medidas do retângulo que envolve a peça + corte sutado a 3 min por metro
     const cfg=c.configDe(M0()).config, est=cfg.estrutura, P2=pecas(), metros=P2.reduce((n,p)=>n+(p.sut||0),0)/1000;
     const laterais=est.filter(e=>/^LATERAL/.test(e.peca_id)), portasC=est.filter(e=>/^PORTA/.test(e.peca_id)), tetoC=est.find(e=>/^TETO/.test(e.peca_id)), costaC=est.find(e=>/^COSTA/.test(e.peca_id));
     const latD2=P2.find(p=>p.tipo==="lateral" && p.x>1000);
     verificar(laterais.length===2 && laterais.every(e=>e.comp>0 && e.larg>0) && laterais.some(e=>e.comp===Math.round(latD2.cut.L) && e.larg===Math.round(latD2.cut.W)),"laterais no custeio "+JSON.stringify(laterais));
     verificar(portasC.length===3 && portasC.every(e=>e.qt===1) && new Set(portasC.map(e=>e.comp)).size===3,"portas sutadas no custeio "+JSON.stringify(portasC));
     verificar(perto(tetoC.comp,tetos[0].cut.L,1) && costaC.comp>0 && Object.values(cfg.divisores).every(d=>d.comp>0 && d.larg>0),"teto, costas e divisórias no custeio "+JSON.stringify([tetoC,costaC,cfg.divisores]));
     // peças do interior: a prateleira encurtada vai com a medida desenhada; as que ficaram de fora não entram
     const curta=P2.find(p=>p.tipo==="prateleira" && p.rc && p.role==="item"), nPrat=cfg.pecas.filter(e=>/^PRAT/.test(e.peca_id)).reduce((n,e)=>n+(+e.qt||1),0);
     verificar(curta && cfg.pecas.some(e=>e.comp===Math.round(curta.cut.L) && /^PRAT/.test(e.peca_id)) && nPrat===P2.filter(p=>p.tipo==="prateleira" && p.role==="item").length,"prateleiras no custeio "+nPrat+" "+JSON.stringify(cfg.pecas));
     const corte=cfg.operacoes.filter(o=>/^CORTE SUTADO CNC 5 EIXOS/.test(o.descricao));
     verificar(corte.length===1 && corte[0].maquina==="CNC_5_EIXOS" && corte[0].qt===1 && perto(corte[0].minutos,metros*3,0.01) && metros>5 && Model.MIN_CORTE_SUTADO===3
       && corte[0].descricao.includes(metros.toFixed(2).replace(".",",")+" m"),"operação do corte sutado "+JSON.stringify(corte)+" "+metros);
     verificar(cfg.descricao.includes("Roupeiro sutado: altura de 2400 a 900 mm") && cfg.desenho.contorno.vista==="frente","descrição e desenho gravado "+cfg.descricao);
     // rodateto: acompanha a rampa (paralelo ao teto, pontas em ângulo), ao alto ou deitado; já não há aviso de «não acompanha»
     { const rod=Model.inst("rodateto",{alt:70}); m.estrutura.push(rod); s.render();
       const rt=()=>pecas().filter(p=>p.tipo==="rodateto"), tetoR=()=>pecas().find(p=>p.tipo==="teto" && p.role!=="fixshelf");
       const decl=p=>(p.poly[2][1]-p.poly[3][1])/(p.poly[2][0]-p.poly[3][0]);
       let r=rt()[0];
       verificar(rt().length===1 && r.rc && r.poly?.length===4 && r.name.includes("rampa") && perto(decl(r),-1,0.001) && perto(decl(tetoR()),-1,0.001) && perto(r.poly[3][1],m.elev+2400,0.5)
         && perto(r.poly[3][1]-r.poly[0][1],70/Math.cos(r.ang),0.1) && perto(r.cut.W,70) && perto(r.cut.L,Math.hypot(r.w,r.w)+70,1) && perto(r.sut,2*70/Math.cos(r.ang),0.5)
         && perto(tetoR().poly[3][1],m.elev+Model.alturaEm(m,tetoR().x-m.x)-70,0.5) && !s.warns.some(w=>/rodateto/i.test(w.text)),"rodateto ao alto em rampa "+JSON.stringify([r?.poly,r?.cut,r?.sut,s.warns.filter(w=>/rodateto/i.test(w.text)).map(w=>w.text)]));
       const cfgR=c.configDe(M0()).config, rodC=cfgR.estrutura.filter(e=>/^RODATETO/.test(e.peca_id)), opR=cfgR.operacoes.find(o=>/^CORTE SUTADO/.test(o.descricao));
       verificar(rodC.length===1 && rodC[0].comp===Math.round(r.cut.L) && rodC[0].larg===70 && r.sut>0 && perto(opR.minutos,pecas().reduce((n,p)=>n+(p.sut||0),0)/1000*3,0.02),"rodateto no custeio "+JSON.stringify([rodC,opR,metros,r.sut]));
       rod.p.deitado="S"; s.render(); r=rt()[0];
       verificar(rt().length===1 && r.poly?.length===4 && perto(decl(r),-1,0.001) && perto(r.sut,2*r.d) && r.d>60 && perto(r.cut.L,Math.hypot(r.w,r.w)+r.cut.T,1),"rodateto deitado em rampa "+JSON.stringify([r?.poly,r?.cut,r?.sut,r?.d]));
       m.estrutura.splice(m.estrutura.indexOf(rod),1); s.render();
       // a guarnição de cima vive encostada ao teto: também acompanha a rampa (a frente e a aba); as outras não mudam de sítio
       const gc=Model.inst("guarnicao",{pos:"C"}); m.estrutura.push(gc); s.render();
       const gs=pecas().filter(p=>p.inst===gc.id && p.cut);
       verificar(gs.length>=1 && gs.every(p=>p.poly?.length===4 && perto(decl(p),-1,0.001) && p.rc && p.sut>0) && perto(Math.max(...gs.map(p=>p.poly[3][1])),m.elev+Model.alturaEm(m,gs[0].x-m.x),0.5)
         && c.configDe(M0()).config.estrutura.some(e=>/GUARNICAO/.test(e.peca_id) && e.comp===Math.round(gs.find(p=>p.key===gc.id).cut.L)),"guarnição de cima em rampa "+JSON.stringify(gs.map(p=>[p.tipo,p.poly,p.cut,p.sut])));
       m.estrutura.splice(m.estrutura.indexOf(gc),1); s.render(); }
     // porta direita e porta sutada com a mesma caixa não se juntam numa linha
     { const a=portas[0], k=p=>Math.round(p.cut.L)+"x"+Math.round(p.cut.W)+(p.poly?"s":""); verificar(k(a)!==k({...a,poly:null}),"agrupamento das portas"); }
     // anular repõe o retângulo tal como estava; refazer volta ao sutado (fica no ecrã para a captura)
     s.undo(); await espera();
     verificar(!M0().contorno && retrato()===pecas0 && semDesenho()===cfg0,"anular não repôs o artigo");
     s.redoIt(); await espera();
     verificar(M0().contorno?.pts.length===2 && pecas().some(p=>p.poly),"refazer");
     window.fotoSutado && await window.fotoSutado("frente");
     // ----- vista de LADO: sótão com o teto a descer para trás (2400 à frente, 1200 nas costas) -----
     s.sel={type:"module",mod:M0().id}; s.render(); botao().click();
     verificar(vistas()[0].classList.contains("on") && q("#fv-msg").textContent.startsWith("Sutado: altura de 2400 a 900"),"editor reabre na vista gravada");
     // um só sutamento por artigo: mudar de vista com uma forma desenhada pede um segundo clique e substitui-a
     vistas()[1].click();
     verificar(vistas()[0].classList.contains("on") && q("#fv-msg").textContent.includes("Clique outra vez em «Lado»"),"mudar de vista sem confirmar "+q("#fv-msg").textContent);
     vistas()[1].click();
     verificar(vistas()[1].classList.contains("on") && lista().length===4 && +lista()[1].value===2400 && +lista()[2].value===600 && +lista()[3].value===2400 && q("#fv-msg").textContent.startsWith("Retângulo")
       && [...document.querySelectorAll("#fv-lista span")].some(x=>x.textContent==="Frente") && q("#fv-lista").textContent.includes("Costas") && q("#fv-lista").textContent.includes("Distância à frente"),"vista de lado no editor "+lista().map(i=>i.value));
     lista()[3].value="1200"; lista()[3].dispatchEvent(new Event("change"));
     verificar(q("#fv-msg").textContent==="Sutado para trás: altura de 2400 a 1200 mm.","mensagem da vista de lado "+q("#fv-msg").textContent);
     [...document.querySelectorAll("#modal-body button")].find(b=>b.textContent==="OK").click(); await espera();
     verificar(JSON.stringify(M0().contorno)==='{"vista":"lado","pts":[[0,2400],[600,1200]]}' && M0().h===2400,"contorno de lado gravado "+JSON.stringify(M0().contorno));
     {
       const m=M0(), L=s.layouts.find(l=>l.m===m).L, ps=pecas(), topo=p=>p.y+p.h-m.elev, declive=-1200/600;
       const lats=ps.filter(p=>p.tipo==="lateral"), divs=ps.filter(p=>p.role==="divider"), costas=ps.find(p=>p.tipo==="costas"), portas=ps.filter(p=>p.role==="door"), teto=ps.filter(p=>p.tipo==="teto" && p.role!=="fixshelf");
       // laterais e divisórias: polígono de lado, com a aresta inclinada como corte sutado
       verificar(lats.length===2 && [...lats,...divs].every(p=>p.rc && p.polyEixo==="z" && p.poly?.length===4 && p.sut>p.d && topo(p)>2300) && divs.length===2
         && perto(Math.min(...lats[0].poly.slice(2).map(v=>v[1]))-m.elev,1200,1),"laterais sutadas de lado "+JSON.stringify(lats.map(p=>[p.poly,p.sut,p.polyEixo])));
       // costas mais baixas; portas retangulares com a altura da frente; portas sem erro
       verificar(costas.rc && topo(costas)<1300 && topo(costas)>1100 && costas.cut.W+costas.cut.L<2400+1500 ,"costas mais baixas "+[topo(costas),JSON.stringify(costas.cut)]);
       verificar(portas.length===3 && portas.every(p=>!p.poly && !p.rc && p.h>2300),"portas retangulares na vista de lado "+portas.map(p=>[p.h,p.rc]));
       // teto inclinado para trás, em paralelogramo esticado na largura
       verificar(teto.length===1 && teto[0].polyEixo==="z" && teto[0].poly?.length===4 && perto(teto[0].w,L.rect.w) && perto((teto[0].poly[2][1]-teto[0].poly[3][1])/(teto[0].poly[2][0]-teto[0].poly[3][0]),-declive,0.01)
         && perto(teto[0].sut,2*teto[0].w) && perto(teto[0].cut.W,Math.hypot(teto[0].d,teto[0].d*2)+teto[0].cut.T*2,1.5),"teto a descer para trás "+JSON.stringify([teto[0]?.poly,teto[0]?.cut,teto[0]?.sut,teto[0]?.w]));
       // prateleiras lá em cima encurtam na profundidade (ponta de trás em bisel); as de baixo ficam inteiras
       const prat=ps.filter(p=>p.tipo==="prateleira" && p.role==="item"), curtas=prat.filter(p=>p.rc);
       verificar(curtas.length>0 && curtas.every(p=>p.polyEixo==="z" && p.d<prat.find(x=>!x.rc).d-1 && perto(p.z+p.d,prat.find(x=>!x.rc).z+prat.find(x=>!x.rc).d,0.5) && perto(p.sut,p.w)) && prat.some(p=>!p.rc),"prateleiras encurtadas na profundidade "+JSON.stringify(prat.map(p=>[p.y,p.d,p.rc])));
       const malhas=[]; s.view.scene.traverse(o=>{ if(o.isMesh && o.userData?.part) malhas.push(o); });
       const caixa3d=o=>{ o.geometry.computeBoundingBox(); const b=o.geometry.boundingBox; return [b.max.x-b.min.x,b.max.y-b.min.y,b.max.z-b.min.z].map(v=>v/s.view.S); };
       const ml=malhas.find(o=>o.userData.part===lats[0]), bb=ml && caixa3d(ml);
       verificar(ml && ml.geometry.type==="ExtrudeGeometry" && perto(bb[0],lats[0].w,0.5) && perto(bb[1],lats[0].h,0.5) && perto(bb[2],lats[0].d,0.5),"lateral de lado no 3D "+JSON.stringify(bb));
       const cx=Model.caixaSutada(m,{x:m.x,y:m.elev,z:0,w:m.w,h:m.h,d:m.d},L.sutado.k);
       verificar(cx?.polyEixo==="z" && perto(Math.min(...cx.poly.slice(2).map(v=>v[1])),m.elev+1200),"caixa do volume de lado "+JSON.stringify(cx?.poly));
       const textos=s.warns.map(w=>w.text);
       verificar(!textos.some(t=>/correr|dobradiças do lado/.test(t)),"avisos a mais na vista de lado "+textos.join(" | "));
       // portas de correr: de lado não dão erro (a frente é um retângulo); de frente continuam a dar
       const cor=Model.TEMPLATES.roupeiro_3v.make(); cor.estrutura=cor.estrutura.filter(o=>o.tipo!=="portas"); cor.estrutura.push(Model.inst("portas_correr",{}));
       Object.assign(cor,{h:2400,x:3000,contorno:{vista:"lado",pts:[[0,2400],[600,1200]]}});
       const erroCorrer=()=>Model.layout(s.P,cor).sutado.avisos.some(a=>a.level==="erro" && a.text.includes("Portas de correr"));
       const temCorrer=Model.layout(s.P,cor).parts.some(p=>p.door && p.door.sliding);
       verificar(temCorrer && !erroCorrer(),"portas de correr na vista de lado "+temCorrer);
       cor.contorno={vista:"frente",pts:[[0,2400],[1500,900]]};
       verificar(erroCorrer(),"portas de correr num sutado de frente têm de dar erro");
       // custeio e descrição
       const cfg=c.configDe(m).config, metros=ps.reduce((n,p)=>n+(p.sut||0),0)/1000, op=cfg.operacoes.filter(o=>/^CORTE SUTADO CNC 5 EIXOS/.test(o.descricao));
       const latC=cfg.estrutura.filter(e=>/^LATERAL/.test(e.peca_id)), costaC=cfg.estrutura.find(e=>/^COSTA/.test(e.peca_id)), portasC=cfg.estrutura.filter(e=>/^PORTA/.test(e.peca_id));
       verificar(op.length===1 && perto(op[0].minutos,metros*3,0.01) && latC.every(e=>e.comp===Math.round(lats[0].cut.L) && e.larg===Math.round(lats[0].cut.W)) && [costaC.comp,costaC.larg].includes(Math.round(topo(costas)-(costas.y-m.elev)))
         && portasC.reduce((n,e)=>n+e.qt,0)===3 && cfg.descricao.includes("Roupeiro sutado para trás: altura de 2400 a 1200 mm") && cfg.desenho.contorno.vista==="lado","custeio da vista de lado "+JSON.stringify([op,latC,costaC,portasC,cfg.descricao]));
     }
     window.fotoSutado && await window.fotoSutado("lado");
     s.undo(); await espera();
     verificar(M0().contorno?.vista==="frente","anular a vista de lado volta ao sutado de frente");
     // 12.17c · módulo DENTRO de uma zona de um volume sutado: o teto, o rodateto e a guarnição de cima do módulo
     // acompanham a rampa (antes ficavam direitos e cortados); um bloco numa zona de baixo, onde a rampa não chega, fica direito
     {
       const top=Model.TEMPLATES.vazio.make(); Object.assign(top,{name:"SUT_ZONA",h:2400,w:1000,d:600,x:0,contorno:{vista:"frente",pts:[[0,2000],[1000,2400]]}});
       const cx=(h,extra=[])=>Model.artigo({name:"MOD_ZONA",w:1000,h,d:600,estrutura:Model.caixa({portas:2}).concat(extra)});
       top.root={id:"vg_sut",dir:"h",virt:true,sizes:[800,null],ratio:[1,1],adj:{},kids:[{...top.root,sub:cx(800)},{id:"lf_sut",items:[],sub:cx(1600,[Model.inst("rodateto"),Model.inst("guarnicao",{pos:"C"})])}]};
       s.P.modules=[top]; s.sel=null; s.render(); await espera();
       const L=s.layouts.find(l=>l.m===top).L, ps=s.layouts.flatMap(l=>l.L.parts), decl=Math.atan2(400,1000);
       const tetos=ps.filter(p=>p.tipo==="teto" && p.role!=="fixshelf"), rampa=ps.filter(p=>p.ang!=null && Math.abs(p.ang-decl)<0.01).map(p=>p.tipo);
       verificar(tetos.length===2 && tetos.filter(p=>!p.segue && !p.poly && p.h<20).length===1 && tetos.filter(p=>p.segue && p.poly && p.sut>0).length===1,"teto do módulo na zona "+JSON.stringify(tetos.map(p=>[p.y,p.h,p.segue,p.ang])));
       verificar(["teto","rodateto","guarnicao"].every(t=>rampa.includes(t)),"peças do topo do módulo a acompanhar a rampa "+rampa);
       const tr=tetos.find(p=>p.segue), dentro=ps.filter(p=>p.mod===tr.mod && p.cut && !p.segue && p.tipo!=="lateral" && !p.door);
       verificar(dentro.every(p=>!p.poly || Math.max(...p.poly.map(v=>v[1]))<=Math.max(...tr.poly.map(v=>v[1]))+0.5) && !L.sutado.avisos.some(a=>a.text.includes("não cabe por baixo")),"interior do módulo por baixo do teto inclinado "+L.sutado.avisos.map(a=>a.text).join(" | "));
       const cfg=c.configDe(top).config, op=cfg.operacoes.filter(o=>/^CORTE SUTADO CNC 5 EIXOS/.test(o.descricao));
       verificar(op.length===1 && perto(op[0].minutos,L.sutado.corte/1000*3,0.01),"corte sutado do módulo na zona "+JSON.stringify(op));
     }
     // (depois do 1.º minuto a página sem janela só acorda os temporizadores de minuto a minuto: aqui cede-se a vez
     // sem temporizador, senão cada espera custava 60 s)
     const cede=()=>new Promise(r=>{const ch=new MessageChannel();ch.port1.onmessage=()=>r();ch.port2.postMessage(0);});
     // 12.18a · módulo DENTRO de módulo: a costa (onset ou inset) e a lateral de uma «Zona com peças» param no teto
     // inclinado do módulo de fora (antes subiam até ao limite do volume, por cima do teto e do rodateto)
     for(const tipo of ["onset","inset"]) {
       const t2=Model.TEMPLATES.vazio.make(); Object.assign(t2,{name:"SUT_2N",h:2400,w:1000,d:600,x:0,contorno:{vista:"frente",pts:[[0,1800],[600,2400],[1000,2400]]}});
       const rp=Model.artigo({name:"RP_2N",w:1000,h:2400,d:600,estrutura:Model.caixa({portas:1}).concat([Model.inst("rodateto")])});
       const zp=Model.artigo({name:"Zona com peças",estrutura:[Model.inst("costas",{tipo}),Model.inst("lateral",{lado:"E"})]});
       rp.root={id:"vv2n",dir:"v",virt:true,sizes:[null,null],ratio:[1,1],adj:{},kids:[{id:"k2n",items:[],sub:zp},{id:"k2m",items:[]}]};
       t2.root.sub=rp; s.P.modules=[t2]; s.sel=null; s.render(); await cede();
       const ps=s.layouts.flatMap(l=>l.L.parts), tetos=ps.filter(p=>p.mod===rp.id && p.tipo==="teto");
       const K=2400-Math.max(...tetos.map(p=>p.y+p.h))+19; // do contorno à face de baixo do teto do módulo de fora, na vertical
       const cimo=(p,rasgo)=>p && p.poly && p.poly.filter(v=>v[1]>1000).every(v=>{const f=v[1]-(Model.alturaEm(t2,v[0])-K);return f>-0.6 && f<rasgo+0.6;});
       const costa=ps.find(p=>p.mod===zp.id && p.tipo==="costas"), lat=ps.find(p=>p.mod===zp.id && p.tipo==="lateral");
       verificar(tetos.length===2 && K>80 && cimo(costa,tipo==="inset"?16:0) && cimo(lat,0),"costa "+tipo+" de 2.º nível pára no teto inclinado "+JSON.stringify([K,costa?.poly,lat?.poly]));
     }
     // 12.18a · sutado visto de CIMA: a parede de trás em ângulo (canto chanfrado). A frente fica direita; as costas
     // acompanham a parede (uma por troço); teto, fundo e prateleiras ficam com o polígono em planta; laterais e
     // divisórias ficam menos fundas; portas iguais às do artigo direito
     {
       document.querySelectorAll("dialog[open]").forEach(d=>d.close());
       const q=x=>document.querySelector(x), perto=(a,b,t=1)=>Math.abs(a-b)<=t;
       const novo=Model.TEMPLATES.roupeiro_3v.make(); Object.assign(novo,{name:"RP_CIMA",h:2400,w:1500,d:600,x:0});
       c.ids(new Proxy({}, {get:(_,k)=>k}));
       s.P.modules=[novo]; s.sel={type:"module",mod:novo.id}; s.limpaHistorico(); s.render(); await cede();
       const M0=()=>s.P.modules[0], pecas=()=>s.layouts.filter(l=>l.top===M0()).flatMap(l=>l.L.parts);
       const retrato=()=>JSON.stringify(pecas().map(p=>[p.key,p.x,p.y,p.z,p.w,p.h,p.d,p.cut,p.poly,p.ang,p.sut,p.rc]));
       const semDesenho=()=>{ const cfg=c.configDe(M0()).config; return JSON.stringify({...cfg,desenho:null}); };
       const pecas0=retrato(), cfg0=semDesenho(), portas0=JSON.stringify(pecas().filter(p=>p.role==="door").map(p=>[p.x,p.y,p.z,p.w,p.h,p.d,p.cut]));
       // invariante: com as profundidades todas iguais à do artigo é o retângulo de sempre
       M0().contorno={vista:"cima",pts:[[0,600],[700,600],[1500,600]]}; s.render();
       verificar(Model.perfil(M0())===null && retrato()===pecas0 && semDesenho()===cfg0,"contorno de cima retangular mudou o artigo");
       delete M0().contorno; s.render();
       // editor: «Cima» ativo, «Cima · frente» para a próxima fase; a medida de cada ponto é a profundidade
       const botao=()=>[...document.querySelectorAll("#inspector button")].find(b=>b.textContent.startsWith("Forma do volume"));
       const lista=()=>[...document.querySelectorAll("#fv-lista input:not(.fv-ang)")], angs=()=>[...document.querySelectorAll("#fv-lista input.fv-ang")];
       const vistas=()=>[...document.querySelectorAll("#fv-vista button")];
       botao().click(); vistas()[2].click();
       verificar(vistas()[2].classList.contains("on") && !vistas()[2].disabled && vistas()[2].title.includes("Parede de trás") && lista().map(i=>+i.value).join()==="0,600,1500,600"
         && q("#fv-lista").textContent.includes("Profundidade (mm)") && q("#fv-lista").textContent.includes("Ângulo (°)") && q("#fv-tela").textContent.includes("frente do móvel") && lista().every(i=>i.title.length>10),"vista de cima no editor "+lista().map(i=>i.value));
       const em=(x,y)=>{ const r=q("#fv-tela svg").getBoundingClientRect(), k=640/r.width, sc=Math.min(548/1500,268/600); return {bubbles:true,clientX:r.left+(46+x*sc)/k,clientY:r.top+(314-y*sc)/k}; };
       q('#fv-tela [data-seg="0"]').dispatchEvent(new PointerEvent("pointerdown",{...em(900,600),pointerId:1}));
       q("#fv-tela").dispatchEvent(new PointerEvent("pointerup",{bubbles:true,pointerId:1}));
       verificar(lista().length===6 && perto(+lista()[2].value,900,2) && +lista()[3].value===600,"clique na linha de trás cria um ponto "+lista().map(i=>i.value));
       lista()[2].value="900"; lista()[2].dispatchEvent(new Event("change"));
       lista()[5].value="300"; lista()[5].dispatchEvent(new Event("change"));
       verificar(q("#fv-msg").textContent==="Parede de trás em ângulo: profundidade de 600 a 300 mm." && perto(+angs()[2].value,-26.6,0.05),"mensagem da vista de cima "+q("#fv-msg").textContent+" "+angs().map(i=>i.value));
       [...document.querySelectorAll("#modal-body button")].find(b=>b.textContent==="OK").click(); await cede();
       verificar(JSON.stringify(M0().contorno)==='{"vista":"cima","pts":[[0,600],[900,600],[1500,300]]}' && M0().d===600 && M0().h===2400,"contorno de cima gravado "+JSON.stringify(M0().contorno));
       verificar(botao().parentElement.textContent.includes("Parede de trás em ângulo: profundidade de 600 a 300 mm"),"resumo no painel "+botao().parentElement.textContent);
       {
         const m=M0(), L=s.layouts.find(l=>l.m===m).L, ps=pecas(), parede=x=>x<=900?0:(x-900)*0.5; // z da parede em cada x
         const lats=ps.filter(p=>p.tipo==="lateral"), latE=lats.find(p=>p.x<100), latD=lats.find(p=>p.x>1000), divs=ps.filter(p=>p.role==="divider");
         const costas=ps.filter(p=>p.tipo==="costas"), portas=ps.filter(p=>p.role==="door"), tampos=ps.filter(p=>(p.tipo==="teto" || p.tipo==="fundo") && p.role!=="fixshelf");
         // laterais: a esquerda fica como era; a direita menos funda, com o topo de trás em bisel a toda a altura
         verificar(lats.length===2 && !latE.rc && !latE.poly && latD.rc && latD.polyEixo==="y" && latD.poly.length===4 && perto(latD.z,parede(latD.x)) && perto(latD.z+latD.d,latE.z+latE.d,0.5)
           && perto(latD.sut,latD.h) && perto(latD.cut.W,latD.d,0.5) && perto(latD.cut.L,latE.cut.L,0.5),"laterais vistas de cima "+JSON.stringify(lats.map(p=>[p.z,p.d,p.poly,p.sut,p.cut])));
         // teto e fundo: polígono em planta; a aresta em ângulo é o corte sutado; medida = retângulo que os envolve
         verificar(tampos.length===2 && tampos.every(p=>p.rc && p.polyEixo==="y" && p.poly.length===5 && perto(p.sut,Math.hypot(p.x+p.w-900,(p.x+p.w-900)*0.5),1.5) && perto(p.cut.L,p.w,0.5) && perto(p.cut.W,p.d,0.5)),"teto e fundo em planta "+JSON.stringify(tampos.map(p=>[p.poly,p.sut,p.cut])));
         // costas: uma por troço da parede; a do troço em ângulo é um paralelogramo paralelo à parede, com as pontas em bisel
         const cAng=costas.find(p=>p.poly), cDir=costas.find(p=>!p.poly);
         verificar(costas.length===2 && costas.every(p=>p.segue && p.rc) && cAng.polyEixo==="y" && cAng.name.includes("em ângulo") && perto(cAng.h,cDir.h,0.5) && perto(cDir.x+cDir.w,900,0.5) && perto(cAng.x,900,0.5)
           && perto((cAng.poly[2][1]-cAng.poly[3][1])/(cAng.poly[2][0]-cAng.poly[3][0]),0.5,0.01) && perto(cAng.poly[3][1],cDir.z,0.5) && perto(cAng.sut,2*cAng.h) && perto(cAng.cut.L,Math.hypot(cAng.w,cAng.w*0.5)+cAng.cut.T*0.5,1.5) && perto(cAng.cut.W,cDir.cut.W,0.5),
           "costas a acompanhar a parede "+JSON.stringify(costas.map(p=>[p.name,p.x,p.z,p.w,p.d,p.poly,p.sut,p.cut])));
         // portas: iguais às do artigo direito; divisória e prateleiras do lado da parede em ângulo ficam menos fundas
         verificar(JSON.stringify(portas.map(p=>[p.x,p.y,p.z,p.w,p.h,p.d,p.cut]))===portas0 && portas.every(p=>!p.rc && !p.poly),"portas mudaram na vista de cima");
         const dv=divs.find(p=>p.x>900), prat=ps.filter(p=>p.tipo==="prateleira" && p.role==="item"), pr=prat.filter(p=>p.x>950);
         verificar(dv && dv.rc && dv.polyEixo==="y" && perto(dv.z,parede(dv.x)+L.sutado.k) && perto(dv.sut,dv.h) && divs.some(p=>p.x<900 && !p.rc)
           && pr.length>0 && pr.every(p=>p.rc && p.polyEixo==="y" && perto(p.z,parede(p.x)+L.sutado.k) && perto(p.sut,Math.hypot(p.w,p.w*0.5),1.5)) && prat.some(p=>!p.rc),"divisória e prateleiras menos fundas "+JSON.stringify([dv&&[dv.z,dv.poly,dv.sut],pr.map(p=>[p.z,p.sut])]));
         // 3D: malhas esticadas na altura, com a caixa certa; caixa vermelha do volume com a forma real
         const malhas=[]; s.view.scene.traverse(o=>{ if(o.isMesh && o.userData?.part) malhas.push(o); });
         const caixa3d=o=>{ o.geometry.computeBoundingBox(); const b=o.geometry.boundingBox; return [b.max.x-b.min.x,b.max.y-b.min.y,b.max.z-b.min.z].map(v=>v/s.view.S); };
         for(const p of [cAng,tampos[0],latD]) { const o=malhas.find(x=>x.userData.part===p), bb=o && caixa3d(o);
           verificar(o && o.geometry.type==="ExtrudeGeometry" && perto(bb[0],p.w,0.5) && perto(bb[1],p.h,0.5) && perto(bb[2],p.d,0.5) && perto(o.position.z/s.view.S,p.z+p.d/2,0.5),"malha em planta de "+p.name+" "+JSON.stringify(bb)); }
         const cx=Model.caixaSutada(m,{x:m.x,y:m.elev,z:0,w:m.w,h:m.h,d:m.d},0);
         verificar(cx?.polyEixo==="y" && cx.poly.length===5 && perto(Math.max(...cx.poly.map(v=>v[1])),600) && cx.poly.some(v=>perto(v[0],1500) && perto(v[1],300)) && perto(cx.h,m.h),"caixa do volume vista de cima "+JSON.stringify(cx?.poly));
         verificar(L.sutado.avisos.length===0,"avisos a mais na vista de cima "+L.sutado.avisos.map(a=>a.text).join(" | "));
         // custeio e descrição: medida desenhada (retângulo que envolve) + uma operação com toda a aresta em ângulo
         const cfg=c.configDe(m).config, metros=ps.reduce((n,p)=>n+(p.sut||0),0)/1000, op=cfg.operacoes.filter(o=>/^CORTE SUTADO CNC 5 EIXOS/.test(o.descricao));
         const latC=cfg.estrutura.filter(e=>/^LATERAL/.test(e.peca_id)), costaC=cfg.estrutura.filter(e=>/^COSTA/.test(e.peca_id)), portasC=cfg.estrutura.filter(e=>/^PORTA/.test(e.peca_id));
         verificar(op.length===1 && metros>5 && perto(op[0].minutos,metros*3,0.01) && latC.some(e=>e.larg===Math.round(latD.d) || e.comp===Math.round(latD.d)) && costaC.length===2
           && costaC.some(e=>[e.comp,e.larg].includes(Math.round(cAng.cut.L))) && portasC.reduce((n,e)=>n+e.qt,0)===3
           && cfg.descricao.includes("Roupeiro com a parede de trás em ângulo: profundidade de 600 a 300 mm") && cfg.desenho.contorno.vista==="cima","custeio da vista de cima "+JSON.stringify([op,latC,costaC,portasC,cfg.descricao]));
         // gaveta onde a parede em ângulo passa: não se recorta, dá erro; portas de correr não dão erro (a frente é direita)
         m.root.kids[2].items.push(Model.item("gaveta_int",700)); s.render();
         verificar(s.warns.some(w=>w.level==="erro" && w.text.includes("Gaveta não cabe à frente da parede em ângulo")),"aviso da gaveta na vista de cima "+s.warns.map(w=>w.text).join(" | "));
         m.root.kids[2].items.pop(); s.render();
         const cor=Model.TEMPLATES.roupeiro_3v.make(); cor.estrutura=cor.estrutura.filter(o=>o.tipo!=="portas"); cor.estrutura.push(Model.inst("portas_correr",{}));
         Object.assign(cor,{h:2400,w:1500,d:600,x:3000,contorno:{vista:"cima",pts:[[0,600],[900,600],[1500,300]]}});
         const LC=Model.layout(s.P,cor);
         verificar(LC.parts.some(p=>p.door && p.door.sliding) && !LC.sutado.avisos.some(a=>a.text.includes("Portas de correr")),"portas de correr na vista de cima");
         // costa onset: fica por trás das laterais e do teto, encostada à parede em ângulo
         const on=Model.TEMPLATES.roupeiro_3v.make(); Object.assign(on,{h:2400,w:1500,d:600,x:6000,contorno:{vista:"cima",pts:[[0,600],[900,600],[1500,300]]}});
         on.estrutura.find(o=>o.tipo==="costas").p.tipo="onset";
         const LO=Model.layout(s.P,on), co=LO.parts.filter(p=>p.tipo==="costas"), coA=co.find(p=>p.poly), ltO=LO.parts.find(p=>p.tipo==="lateral" && p.x>6000+1000);
         verificar(co.length===2 && perto(Math.min(...coA.poly.map(v=>v[1])),0,0.5) && perto(ltO.z,(ltO.x-6900)*0.5+coA.cut.T,1),"costa onset na parede em ângulo "+JSON.stringify([coA?.poly,ltO?.z]));
       }
       s.undo(); await cede();
       verificar(!M0().contorno && retrato()===pecas0 && semDesenho()===cfg0,"anular a vista de cima não repôs o artigo");
       // módulo dentro de uma zona de um volume com a parede em ângulo: a costa do módulo também acompanha a parede
       {
         const top=Model.TEMPLATES.vazio.make(); Object.assign(top,{name:"CIMA_ZONA",h:2400,w:1000,d:600,x:0,contorno:{vista:"cima",pts:[[0,600],[1000,350]]}});
         top.root.sub=Model.artigo({name:"MOD_CIMA",w:1000,h:2400,d:600,estrutura:Model.caixa({portas:2})});
         s.P.modules=[top]; s.sel=null; s.render(); await cede();
         const ps=s.layouts.flatMap(l=>l.L.parts), cs=ps.filter(p=>p.tipo==="costas"), tt=ps.find(p=>p.tipo==="teto");
         verificar(cs.length===1 && cs[0].segue && cs[0].poly && cs[0].polyEixo==="y" && perto((cs[0].poly[2][1]-cs[0].poly[3][1])/(cs[0].poly[2][0]-cs[0].poly[3][0]),0.25,0.01) && tt.poly?.length===4 && tt.sut>900
           && !s.layouts[0].L.sutado.avisos.some(a=>a.level==="erro"),"módulo numa zona com a parede em ângulo "+JSON.stringify([cs.map(p=>p.poly),tt?.poly,s.layouts[0].L.sutado.avisos]));
       }
     }
     // 12.18b · divisor de zona em ÂNGULO (divisão horizontal, como no imos): o divisor fica inclinado na largura e as
     // peças da zona de baixo são cortadas por ele; a zona de cima continua direita (com aviso); 0 = tudo como antes
     {
       document.querySelectorAll("dialog[open]").forEach(d=>d.close());
       const perto=(a,b,t=1)=>Math.abs(a-b)<=t;
       const novo=Model.TEMPLATES.vazio.make(); Object.assign(novo,{name:"DIV_ANG",h:2400,w:1000,d:600,x:0}); novo.estrutura=Model.caixa({portas:0});
       novo.root={id:"g_ang",dir:"h",pt:"teto",sizes:[1800,null],ratio:[1,1],adj:{},kids:[{id:"ga",dir:"v",sizes:[null,null],ratio:[1,1],adj:{},kids:[{id:"ga1",items:[Model.item("prateleira",800)]},{id:"ga2",items:[]}]},{id:"gb",items:[Model.item("prateleira",200)]}]};
       c.ids(new Proxy({}, {get:(_,k)=>k}));
       s.P.modules=[novo]; s.sel={type:"grupo",mod:novo.id,node:"g_ang"}; s.limpaHistorico(); s.render(); await cede();
       const M0=()=>s.P.modules[0], pecas=()=>s.layouts.filter(l=>l.top===M0()).flatMap(l=>l.L.parts);
       const retrato=()=>JSON.stringify(pecas().map(p=>[p.key,p.x,p.y,p.z,p.w,p.h,p.d,p.cut,p.poly,p.sut,p.rc]));
       const semDesenho=()=>JSON.stringify({...c.configDe(M0()).config,desenho:null});
       const divisor=()=>pecas().find(p=>p.sel?.type==="sep" && p.sel.node==="g_ang" && p.cut);
       const pecas0=retrato(), cfg0=semDesenho(), d0=divisor(), topo0=d0.y+d0.h;
       verificar(s.layouts[0].L.sutado===null && !pecas().some(p=>p.poly || p.rc || p.sut),"divisão direita com peças cortadas");
       const campo=()=>[...document.querySelectorAll("#inspector .fld")].find(f=>f.textContent.startsWith("Ângulo do divisor"))?.querySelector("input");
       verificar(campo()?.title.includes("desce para a direita") && +campo().value===0,"campo do ângulo do divisor");
       campo().value="20"; campo().dispatchEvent(new Event("change")); s.render(); await cede();
       {
         const L=s.layouts[0].L, ps=pecas(), dv=divisor(), parede=ps.find(p=>p.role==="divider" && p.sel.node==="ga"), tan=Math.tan(20*Math.PI/180);
         // o divisor: paralelogramo que desce para a direita a partir de onde estava; pontas em ângulo = corte sutado
         verificar(M0().root.ang===20 && dv?.segue && dv.rc && dv.poly?.length===4 && perto((dv.poly[1][1]-dv.poly[0][1])/(dv.poly[1][0]-dv.poly[0][0]),-tan,0.01) && perto(Math.max(...dv.poly.map(v=>v[1])),topo0,0.5)
           && perto(dv.sut,2*dv.d) && perto(dv.cut.L,Math.hypot(dv.w,dv.w*tan)+dv.cut.T*tan,1.5),"divisor em ângulo "+JSON.stringify([dv?.poly,dv?.sut,dv?.cut,topo0]));
         // zona de baixo: a divisória fica cortada por baixo do divisor; zona de cima: a prateleira não muda e há aviso
         const limite=topo0-(parede.x-dv.x)*tan-dv.cut.T; // a face mais alta da divisória, por baixo do divisor
         verificar(parede.rc && parede.poly && perto(parede.sut,parede.d) && perto(parede.y+parede.h,limite),"divisória cortada pelo divisor em ângulo "+JSON.stringify([parede.poly,parede.sut,limite]));
         const cima=ps.find(p=>p.tipo==="prateleira" && p.role==="item" && p.y>topo0);
         verificar(cima && !cima.rc && !cima.poly && s.warns.some(w=>w.text.includes("zona por cima do divisor em ângulo")),"zona de cima direita, com aviso "+s.warns.map(w=>w.text).join(" | "));
         // custeio: o divisor vai com a medida desenhada; uma operação com toda a aresta em ângulo
         const cfg=c.configDe(M0()).config, metros=ps.reduce((n,p)=>n+(p.sut||0),0)/1000, op=cfg.operacoes.filter(o=>/^CORTE SUTADO CNC 5 EIXOS/.test(o.descricao));
         verificar(op.length===1 && metros>1 && perto(op[0].minutos,metros*3,0.01) && perto(L.sutado.corte/1000,metros,0.001) && JSON.stringify(cfg).includes('"comp":'+Math.round(dv.cut.L)),"custeio do divisor em ângulo "+JSON.stringify([op,metros,Math.round(dv.cut.L),cfg.divisores]));
         // negativo: desce para a esquerda; ângulo a mais para a zona: fica direito, com erro
         const neg=JSON.parse(JSON.stringify(M0())); neg.root.ang=-20;
         const dn=Model.layout(s.P,neg).parts.find(p=>p.sel?.type==="sep" && p.sel.node==="g_ang" && p.cut);
         verificar(perto((dn.poly[1][1]-dn.poly[0][1])/(dn.poly[1][0]-dn.poly[0][0]),tan,0.01) && perto(Math.max(...dn.poly.map(v=>v[1])),topo0,0.5),"ângulo negativo desce para a esquerda "+JSON.stringify(dn.poly));
         neg.root.ang=45; neg.root.sizes=[300,null];
         const LD=Model.layout(s.P,neg);
         verificar(LD.errs.some(e=>e.includes("Divisor em ângulo")) && !LD.parts.some(p=>p.poly),"ângulo a mais para a zona de baixo "+LD.errs.join(" | "));
       }
       // 0 = volta a ser a divisão direita de sempre (peças e custeio iguais)
       campo().value="0"; campo().dispatchEvent(new Event("change")); s.render(); await cede();
       verificar(!("ang" in M0().root) && retrato()===pecas0 && semDesenho()===cfg0,"ângulo 0 não repôs a divisão direita");
     }
     // 12.18c · RECUOS DA ZONA (os «recuos de zona» do imos): a zona encolhe do lado indicado, o lado oposto fica; é
     // igual a uma divisão virtual com uma faixa vazia, sem criar zonas; vizinhos iguais; repor e anular voltam atrás
     {
       document.querySelectorAll("dialog[open]").forEach(d=>d.close());
       const perto=(a,b,t=0.6)=>Math.abs(a-b)<=t;
       const novo=Model.TEMPLATES.vazio.make(); Object.assign(novo,{name:"RECUOS",h:2400,w:1000,d:600,x:0}); novo.estrutura=Model.caixa({portas:0});
       novo.root={id:"gr",dir:"v",sizes:[null,null],ratio:[1,1],adj:{},kids:[{id:"za",items:[Model.item("prateleira",800),Model.item("varao",1500)]},{id:"zb",items:[Model.item("prateleira",600)]}]};
       c.ids(new Proxy({}, {get:(_,k)=>k}));
       s.P.modules=[novo]; s.sel={type:"leaf",mod:novo.id,leaf:"za"}; s.limpaHistorico(); s.render(); await cede();
       const M0=()=>s.P.modules[0], pecas=()=>s.layouts.filter(l=>l.top===M0()).flatMap(l=>l.L.parts);
       const retrato=()=>JSON.stringify(pecas().map(p=>[p.key,p.x,p.y,p.z,p.w,p.h,p.d,p.cut]));
       const semIds=ps=>JSON.stringify(ps.map(p=>[p.name,p.x,p.y,p.z,p.w,p.h,p.d,p.cut]).sort());
       const semDesenho=()=>JSON.stringify({...c.configDe(M0()).config,desenho:null});
       const fora=()=>JSON.stringify(pecas().filter(p=>p.sel?.leaf!=="za").map(p=>[p.key,p.x,p.y,p.z,p.w,p.h,p.d,p.cut]));
       const zona=()=>{ const l=s.leafById("za"); return [l.x,l.y,l.z,l.w,l.h,l.d]; };
       const cp=n=>[...document.querySelectorAll("#inspector .fld")].find(f=>f.querySelector("span")?.textContent===n)?.querySelector("input");
       const poe=async(n,v)=>{ const i=cp(n); i.value=String(v); i.dispatchEvent(new Event("change")); s.render(); await cede(); };
       const pecas0=retrato(), cfg0=semDesenho(), fora0=fora(), z0=zona();
       verificar(["Esquerda","Direita","Cima","Baixo","Frente","Trás"].every(n=>cp(n)?.title.includes("fica 50 mm mais pequena") && +cp(n).value===0)
         && [...document.querySelectorAll("#inspector h4")].some(x=>x.textContent==="Recuos da zona") && !("rec" in M0().root.kids[0]),"painel dos recuos da zona");
       // direita −50: 50 mm mais estreita, o lado esquerdo não mexe; igual à divisão virtual «1:50mm» com a faixa vazia
       await poe("Direita",-50);
       {
         const z=zona(), igual=JSON.parse(JSON.stringify(M0())); delete igual.root.kids[0].rec; Model.divide(igual,"za","v","1:50mm",true);
         verificar(M0().root.kids[0].rec?.x1===-50 && perto(z[0],z0[0]) && perto(z[3],z0[3]-50) && fora()===fora0 && retrato()!==pecas0 && semDesenho()!==cfg0,"recuo à direita "+JSON.stringify([z0,z]));
         // custeio: a zona vai dentro de uma divisão virtual «1:50mm» (o tradutor refaz as medidas pela árvore)
         const arv=c.configDe(M0()).config.arvore.filhos[0];
         verificar(arv.sentido==="V" && arv.divisao==="1:50mm" && arv.divisor==="VIRTUAL" && arv.filhos.length===2 && arv.filhos[0].id==="za","recuo no custeio "+JSON.stringify(arv));
         verificar(semIds(pecas())===semIds(Model.layout(s.P,igual).parts),"recuo à direita diferente da divisão virtual 1:50mm");
       }
       // 12.18d · positivo = cresce para fora desse lado (aqui com o recuo de −50 à direita): no custeio a faixa virtual
       // fica e a zona leva «crescer»; 0 tira-o
       await poe("Esquerda",30);
       {
         const z=zona(), arv=c.configDe(M0()).config.arvore.filhos[0];
         verificar(M0().root.kids[0].rec.x0===30 && perto(z[0],z0[0]-30) && perto(z[3],z0[3]-50+30) && fora()===fora0
           && arv.divisao==="1:50mm" && JSON.stringify(arv.filhos[0])===JSON.stringify({id:"za",crescer:{x0:30}}),"recuo positivo à esquerda "+JSON.stringify([z0,z,arv]));
       }
       await poe("Esquerda",0);
       verificar(!("x0" in M0().root.kids[0].rec) && perto(zona()[0],z0[0]),"recuo a 0 não tirou o aumento");
       // cima −50: o cimo desce 50 e o fundo fica; baixo, frente e trás
       await poe("Cima",-50);
       verificar(perto(zona()[1],z0[1]) && perto(zona()[4],z0[4]-50),"recuo em cima "+JSON.stringify(zona()));
       await poe("Baixo",-40); await poe("Trás",-30); await poe("Frente",-20);
       {
         const z=zona();
         verificar(perto(z[1],z0[1]+40) && perto(z[4],z0[4]-90) && perto(z[2],z0[2]+30) && perto(z[5],z0[5]-50) && fora()===fora0,"recuos em baixo, atrás e à frente "+JSON.stringify([z0,z]));
         const arv=c.configDe(M0()).config.arvore.filhos[0], dentro=arv.filhos[1].filhos[1]; // profundidade > altura > largura > zona
         verificar(arv.sentido==="P" && arv.divisao==="20mm:1:30mm" && arv.filhos[1].sentido==="H" && arv.filhos[1].divisao==="40mm:1:50mm" && dentro.divisao==="1:50mm" && dentro.filhos[0].id==="za","recuos no custeio "+JSON.stringify(arv));
         // dividir a zona: os recuos passam para o grupo; juntar devolve-os à zona
         const d=JSON.parse(JSON.stringify(M0())), g=Model.divide(d,"za","h","1:1",false);
         verificar(g.rec?.y0===-40 && !g.kids.some(k=>k.rec) && Model.joinGroup(d,g.id).rec?.x1===-50,"recuos ao dividir e ao juntar a zona");
       }
       // anular desfaz um recuo; «Repor recuos» tira todos e o artigo volta ao retrato inicial
       s.undo(); await cede();
       verificar(!("z1" in M0().root.kids[0].rec) && M0().root.kids[0].rec.z0===-30,"anular o último recuo");
       s.sel={type:"leaf",mod:M0().id,leaf:"za"}; s.render(); await cede();
       [...document.querySelectorAll("#inspector button")].find(b=>b.textContent==="Repor recuos").click(); await cede();
       verificar(!("rec" in M0().root.kids[0]) && retrato()===pecas0 && semDesenho()===cfg0,"repor recuos não repôs o artigo");
       // 12.18d · RECUOS PARA FORA: +50 = a zona cresce 50 mm desse lado; o lado oposto, a zona vizinha e as peças à
       // volta ficam; as peças de dentro acompanham; no custeio a zona leva «crescer» (o tradutor aumenta a caixa)
       {
         const prat=()=>pecas().find(p=>p.sel?.leaf==="za" && p.tipo==="prateleira"), p0=prat(), w0=p0.w, d0=p0.d, zx0=p0.z;
         verificar(cp("Direita").title.includes("cresce 50 mm para fora") && !cp("Direita").max,"tooltip dos recuos para fora "+cp("Direita").title);
         await poe("Direita",50);
         verificar(M0().root.kids[0].rec?.x1===50 && perto(zona()[0],z0[0]) && perto(zona()[3],z0[3]+50) && perto(prat().w,w0+50) && perto(prat().x,p0.x) && fora()===fora0,"recuo +50 à direita "+JSON.stringify([z0,zona(),w0,prat().w]));
         verificar(JSON.stringify(c.configDe(M0()).config.arvore.filhos[0])===JSON.stringify({id:"za",crescer:{x1:50}}),"recuo +50 no custeio "+JSON.stringify(c.configDe(M0()).config.arvore));
         await poe("Cima",50);
         verificar(perto(zona()[1],z0[1]) && perto(zona()[4],z0[4]+50),"recuo +50 em cima "+JSON.stringify(zona()));
         await poe("Baixo",40); await poe("Trás",30); await poe("Frente",20);
         {
           const z=zona();
           verificar(perto(z[1],z0[1]-40) && perto(z[4],z0[4]+90) && perto(z[2],z0[2]-30) && perto(z[5],z0[5]+50) && perto(prat().d,d0+50) && perto(prat().z,zx0-30) && fora()===fora0,"recuos para fora em baixo, atrás e à frente "+JSON.stringify([z0,z,d0,prat().d]));
           verificar(JSON.stringify(c.configDe(M0()).config.arvore.filhos[0])===JSON.stringify({id:"za",crescer:{x1:50,y0:40,y1:50,z0:30,z1:20}}),"recuos para fora no custeio "+JSON.stringify(c.configDe(M0()).config.arvore.filhos[0]));
         }
         // o limite é o de «Mover o módulo»: ±3000
         await poe("Esquerda",9999);
         verificar(M0().root.kids[0].rec.x0===3000,"limite dos recuos "+JSON.stringify(M0().root.kids[0].rec));
         [...document.querySelectorAll("#inspector button")].find(b=>b.textContent==="Repor recuos").click(); await cede();
         verificar(!("rec" in M0().root.kids[0]) && retrato()===pecas0 && semDesenho()===cfg0,"repor os recuos para fora não repôs o artigo");
       }
       // módulo dentro da zona: encolhe com ela (as medidas dele são as da zona), sem sair do sítio do lado oposto
       {
         const sub=M0().root.kids[1].sub=Model.artigo({name:"MOD_REC",estrutura:Model.caixa({portas:1})}); M0().root.kids[1].items=[];
         s.sel={type:"module",mod:sub.id}; s.render(); await cede();
         const S0=()=>M0().root.kids[1].sub, m0=[S0().x,S0().elev,S0().w,S0().h], za0=JSON.stringify(pecas().filter(p=>p.sel?.leaf==="za").map(p=>[p.x,p.y,p.z,p.w,p.h,p.d]));
         await poe("Direita",-50); await poe("Cima",-60);
         const lat=pecas().filter(p=>p.tipo==="lateral" && p.mod===S0().id);
         verificar(M0().root.kids[1].rec?.x1===-50 && perto(S0().x,m0[0]) && perto(S0().w,m0[2]-50) && perto(S0().elev,m0[1]) && perto(S0().h,m0[3]-60)
           && lat.length===2 && lat.every(p=>perto(p.h,S0().h,80) && p.h<m0[3]-59)
           && JSON.stringify(pecas().filter(p=>p.sel?.leaf==="za").map(p=>[p.x,p.y,p.z,p.w,p.h,p.d]))===za0,"módulo na zona com recuos "+JSON.stringify([m0,S0().x,S0().elev,S0().w,S0().h,lat.map(p=>p.h)]));
         // 12.18d · para fora: o módulo cresce com a zona (largura e altura), sem sair do sítio do lado oposto
         await poe("Direita",50); await poe("Cima",60);
         const lat2=pecas().filter(p=>p.tipo==="lateral" && p.mod===S0().id);
         verificar(perto(S0().x,m0[0]) && perto(S0().w,m0[2]+50) && perto(S0().elev,m0[1]) && perto(S0().h,m0[3]+60) && lat2.every(p=>p.h>m0[3]-20)
           && JSON.stringify(pecas().filter(p=>p.sel?.leaf==="za").map(p=>[p.x,p.y,p.z,p.w,p.h,p.d]))===za0,"módulo na zona com recuos para fora "+JSON.stringify([m0,S0().x,S0().elev,S0().w,S0().h,lat2.map(p=>p.h)]));
       }
     }
     // 12.18d · MOVER A GUARNIÇÃO (o.mv): só posição — a frente e a aba andam juntas; cortes e custeio iguais. Nas 4
     // posições, num módulo dentro de uma zona e num artigo sutado (a de cima continua a acompanhar a rampa)
     {
       const perto=(a,b,t=0.6)=>Math.abs(a-b)<=t;
       const gs=["E","D","C","B"].map(pos=>Model.inst("guarnicao",{pos})), gm=Model.inst("guarnicao",{pos:"C"});
       const novo=Model.TEMPLATES.vazio.make(); Object.assign(novo,{name:"GUARN",h:2400,w:1000,d:600,x:0}); novo.estrutura=[...Model.caixa({portas:0}),...gs];
       novo.root={id:"gg",dir:"v",sizes:[null,null],ratio:[1,1],adj:{},kids:[{id:"zg1",items:[]},{id:"zg2",items:[],sub:Model.artigo({name:"MOD_GUARN",estrutura:[...Model.caixa({portas:0}),gm]})}]};
       c.ids(new Proxy({}, {get:(_,k)=>k}));
       s.P.modules=[novo]; s.sel=null; s.limpaHistorico(); s.render(); await cede();
       const M0=()=>s.P.modules[0], pecas=()=>s.layouts.filter(l=>l.top===M0()).flatMap(l=>l.L.parts);
       const de=g=>pecas().filter(p=>p.inst===g.id).map(p=>[p.key,p.x,p.y,p.z,p.w,p.h,p.d,JSON.stringify(p.cut)]);
       const resto=g=>JSON.stringify(pecas().filter(p=>p.inst!==g.id).map(p=>[p.key,p.x,p.y,p.z,p.w,p.h,p.d,p.cut]));
       const semDesenho=()=>JSON.stringify({...c.configDe(M0()).config,desenho:null});
       const cp=n=>[...document.querySelectorAll("#inspector .fld")].find(f=>f.querySelector("span")?.textContent===n)?.querySelector("input");
       const poe=async(n,v)=>{ const i=cp(n); i.value=String(v); i.dispatchEvent(new Event("change")); s.render(); await cede(); };
       const NX="Esquerda (−) / Direita (+)", NY="Baixo (−) / Cima (+)";
       // movida = as mesmas peças (frente + aba), deslocadas dx / dy, com as mesmas medidas e o mesmo corte
       const movida=(a,b,dx,dy)=>a.length===2 && b.length===2 && b.every((q,i)=>q[0]===a[i][0] && perto(q[1],a[i][1]+dx,0.01) && perto(q[2],a[i][2]+dy,0.01) && q[3]===a[i][3] && [4,5,6,7].every(k=>q[k]===a[i][k]));
       const cfg0=semDesenho();
       verificar(/GUARNICAO_PRODUZIDA/.test(cfg0) && /ENCHIMENTO_GUARNICAO/.test(cfg0),"guarnições no custeio "+cfg0.slice(0,300));
       for(const g of gs) {
         const a=de(g), r0=resto(g);
         s.sel={type:"peca",mod:M0().id,inst:g.id}; s.render(); await cede();
         verificar([...document.querySelectorAll("#inspector h4")].some(x=>x.textContent==="Mover a guarnição") && [NX,NY].every(n=>+cp(n)?.value===0 && cp(n).title.includes("Só muda a posição")),"painel «Mover a guarnição» "+g.p.pos);
         await poe(NX,30); await poe(NY,-20);
         verificar(g.mv?.x===30 && g.mv?.y===-20 && movida(a,de(g),30,-20) && resto(g)===r0,"mover a guarnição "+g.p.pos+" "+JSON.stringify([a,de(g),g.mv]));
       }
       verificar(semDesenho()===cfg0,"mover a guarnição mudou o custeio");
       // 0 tira o movimento; o limite é ±3000
       await poe(NX,9999); verificar(gs[3].mv.x===3000,"limite de mover a guarnição "+JSON.stringify(gs[3].mv));
       await poe(NX,0); await poe(NY,0);
       verificar(!("mv" in gs[3]),"0 não tirou o movimento da guarnição");
       // módulo dentro de uma zona: a guarnição de cima do módulo
       {
         const a=de(gm), r0=resto(gm); gm.mv={x:-15,y:25}; s.render(); await cede();
         verificar(movida(a,de(gm),-15,25) && resto(gm)===r0 && semDesenho()===cfg0,"mover a guarnição de um módulo numa zona "+JSON.stringify([a,de(gm)]));
       }
       // artigo sutado: a guarnição de cima desce 40 e continua a acompanhar a rampa, com o mesmo corte
       {
         const sut=Model.TEMPLATES.vazio.make(), gc=Model.inst("guarnicao",{pos:"C"});
         Object.assign(sut,{name:"GUARN_SUT",h:2400,w:1000,d:600,x:0,contorno:{vista:"frente",pts:[[0,2000],[1000,2400]]}}); sut.estrutura=[...Model.caixa({portas:0}),gc]; sut.root={id:"zs",items:[]};
         s.P.modules=[sut]; s.render(); await cede();
         const rampa=()=>pecas().filter(p=>p.inst===gc.id && p.cut).map(p=>({k:p.key,poly:p.poly,cut:JSON.stringify(p.cut),sut:p.sut}));
         const a=rampa(), cfgS=semDesenho(); gc.mv={y:-40}; s.render(); await cede();
         const b=rampa();
         verificar(a.length===2 && b.length===2 && b.every((q,i)=>q.k===a[i].k && q.cut===a[i].cut && perto(q.sut,a[i].sut,0.01) && q.poly?.length===4 && q.poly.every((v,j)=>perto(v[0],a[i].poly[j][0],0.01) && perto(v[1],a[i].poly[j][1]-40,0.01)))
           && semDesenho()===cfgS,"mover a guarnição de cima num sutado "+JSON.stringify([a,b]));
       }
     }
     // 12.18d · ABA DA GUARNIÇÃO: nasce como «Enchimento [2200]» (orla nos 2 comprimentos); a que já tinha a aba gravada
     // ([2000]) não muda; numa base ainda sem a peça nova a aba vai para o custeio como [2000], com aviso
     {
       const g=Model.inst("guarnicao",{pos:"E"}), velha=Model.inst("guarnicao",{pos:"D",aba:"S"});
       const novo=Model.TEMPLATES.vazio.make(); Object.assign(novo,{name:"GUARN_ABA",h:2400,w:1000,d:600,x:0}); novo.estrutura=[...Model.caixa({portas:0}),g,velha]; novo.root={id:"zab",items:[]};
       const todas=new Proxy({}, {get:(_,k)=>k});
       c.ids(todas); s.P.modules=[novo]; s.sel={type:"peca",mod:novo.id,inst:g.id}; s.limpaHistorico(); s.render(); await cede();
       const M0=()=>s.P.modules[0], pecas=()=>s.layouts.filter(l=>l.top===M0()).flatMap(l=>l.L.parts);
       const abas=r=>r.config.estrutura.filter(e=>/^ENCHIMENTO_GUARNICAO/.test(e.peca_id)).map(e=>e.peca_id).sort().join();
       const falta=r=>r.avisos.filter(a=>a.includes("[2200]» ainda não existe na Biblioteca"));
       const ops=[...document.querySelectorAll("#inspector .seg button")].filter(b=>/^Enchimento \[|^Sem aba$/.test(b.textContent));
       verificar(g.p.aba==="D" && velha.p.aba==="S" && ops.map(b=>b.textContent).join("|")==="Enchimento [2200]|Enchimento [2000]|Enchimento [0000]|Sem aba" && ops[0].classList.contains("on"),"seletor da aba "+ops.map(b=>b.textContent+(b.classList.contains("on")?"*":"")).join("|"));
       verificar(pecas().find(p=>p.key===g.id+":aba")?.cut.o==="2200" && pecas().find(p=>p.key===velha.id+":aba")?.cut.o==="2000","orla das abas "+JSON.stringify(pecas().filter(p=>/:aba$/.test(p.key)).map(p=>p.cut)));
       { const r=c.configDe(M0()); verificar(abas(r)==="ENCHIMENTO_GUARNICAO_2000,ENCHIMENTO_GUARNICAO_2200" && !falta(r).length,"aba [2200] no custeio "+abas(r)+" "+r.avisos.join(" | ")); }
       // base antiga (sem a peça nova): as duas abas vão como [2000], com um só aviso; nada fica por orçamentar
       c.ids(new Proxy({}, {get:(_,k)=>k==="ENCHIMENTO_GUARNICAO_2200" ? undefined : k}));
       { const r=c.configDe(M0()); verificar(abas(r)==="ENCHIMENTO_GUARNICAO_2000,ENCHIMENTO_GUARNICAO_2000" && falta(r).length===1 && !r.avisos.some(a=>a.includes("não existe na Biblioteca de peças do Martelo") && !a.includes("ainda")),"aba numa base sem a [2200] "+abas(r)+" "+r.avisos.join(" | ")); }
       c.ids(todas);
       // desenho antigo: a aba ficou gravada na peça ([2000]) e continua assim depois de aberto
       { const p={versao:4,modules:[JSON.parse(JSON.stringify(M0()))]}; Model.migrate(p);
         const v=p.modules[0].estrutura.find(o=>o.id===velha.id); verificar(v.p.aba==="S" && !("mv" in v),"desenho antigo: aba "+JSON.stringify(v.p)); }
       // as outras escolhas continuam a funcionar
       g.p.aba="C"; s.render(); verificar(abas(c.configDe(M0()))==="ENCHIMENTO_GUARNICAO_0000,ENCHIMENTO_GUARNICAO_2000","aba [0000]");
       g.p.aba="N"; s.render(); verificar(abas(c.configDe(M0()))==="ENCHIMENTO_GUARNICAO_2000" && !pecas().some(p=>p.key===g.id+":aba"),"sem aba");
     }
     // 12.18c · o ÂNGULO do divisor também está em «Dividir esta zona» (só no sentido Horizontal) e no painel da zona
     {
       const novo=Model.TEMPLATES.vazio.make(); Object.assign(novo,{name:"DIV_ANG2",h:2400,w:1000,d:600,x:0}); novo.estrutura=Model.caixa({portas:0});
       novo.root={id:"zu",items:[]};
       s.P.modules=[novo]; s.sel={type:"leaf",mod:novo.id,leaf:"zu"}; s.limpaHistorico(); s.ui.div={dir:"v",expr:"1:1",tipo:"fixa",ang:0}; s.render(); await cede();
       const M0=()=>s.P.modules[0];
       const cp=n=>[...document.querySelectorAll("#inspector .fld")].find(f=>f.querySelector("span")?.textContent===n)?.querySelector("input");
       const bt=n=>[...document.querySelectorAll("#inspector button")].find(b=>b.textContent===n);
       verificar(!cp("Ângulo (°)") && !cp("Ângulo do divisor do grupo (°)"),"campo do ângulo no sentido vertical");
       bt("═ Horizontal").click(); await cede();
       verificar(cp("Ângulo (°)")?.title.includes("desce para a direita") && +cp("Ângulo (°)").value===0,"campo «Ângulo (°)» em «Dividir esta zona»");
       cp("Ângulo (°)").value="15"; cp("Ângulo (°)").dispatchEvent(new Event("input"));
       bt("Dividir").click(); await cede();
       const dv=s.layouts[0].L.parts.find(p=>p.sel?.type==="sep" && p.cut);
       verificar(M0().root.dir==="h" && M0().root.ang===15 && dv?.poly?.length===4 && s.ui.div.ang===0,"«Dividir» com ângulo "+JSON.stringify([M0().root.ang,dv?.poly]));
       // a zona de um grupo horizontal mostra o ângulo do grupo; 0 volta ao divisor direito
       const g=cp("Ângulo do divisor do grupo (°)");
       verificar(s.sel?.type==="leaf" && +g?.value===15 && g.title.includes("zona de baixo"),"ângulo do grupo no painel da zona");
       g.value="0"; g.dispatchEvent(new Event("change")); s.render(); await cede();
       verificar(!("ang" in M0().root) && !s.layouts[0].L.parts.some(p=>p.poly),"ângulo 0 no painel da zona");
     }
     // 12.18e · PEÇA MAIOR DO QUE A PLACA: aviso (só com as medidas da placa conhecidas) e «Dividir» (o.div) no painel
     // da peça: N pedaços encostados, uma linha de custeio por medida; repor = retrato inicial
     {
       const perto=(a,b,t=0.01)=>Math.abs(a-b)<=t;
       const novo=Model.TEMPLATES.vazio.make(); Object.assign(novo,{name:"PLACA",h:2440,w:3064,d:600,x:0}); novo.estrutura=[...Model.caixa({portas:0}),Model.inst("lateral_acab",{lado:"E"})];
       novo.root={id:"gpl",dir:"v",sizes:[null,null],ratio:[1,1],adj:{},kids:[{id:"zpl1",items:[]},{id:"zpl2",items:[],sub:Model.artigo({name:"MOD_PLACA",estrutura:Model.caixa({portas:0})})}]};
       c.ids(new Proxy({}, {get:(_,k)=>k}));
       s.P.modules=[novo]; s.sel=null; s.limpaHistorico(); s.render(); await cede();
       const M0=()=>s.P.modules[0], pecas=()=>s.layouts.filter(l=>l.top===M0()).flatMap(l=>l.L.parts);
       const costa=M0().estrutura.find(o=>o.tipo==="costas"), de=o=>pecas().filter(p=>p.inst===o.id && p.cut);
       const retrato=()=>JSON.stringify([pecas().map(p=>[p.key,p.name,p.x,p.y,p.z,p.w,p.h,p.d,p.cut,p.hw]),{...c.configDe(M0()).config,desenho:null}]);
       const avisos=o=>s.warns.filter(a=>a.text.includes("não cabe na placa") && a.sel?.inst===o.id);
       const cp=n=>[...document.querySelectorAll("#inspector .fld")].find(f=>f.querySelector("span")?.textContent===n)?.querySelector("input");
       const bt=n=>[...document.querySelectorAll("#inspector button")].find(b=>b.textContent===n);
       const poe=async v=>{ const i=cp("Divisão linear"); i.value=v; i.dispatchEvent(new Event("change")); s.render(); await cede(); };
       const ret0=retrato(), c0=de(costa)[0], ref=c0.mat, guardada=Model.MP[ref];
       verificar(de(costa).length===1 && c0.cut.L>3000 && c0.cut.W>2300,"costa do ensaio "+JSON.stringify(c0.cut));
       // material sem medidas de placa: não avisa; com placa 2800 × 2070: avisa, com a peça, as medidas e como resolver
       Model.MP[ref]={...guardada,comp:null,larg:null}; s.render(); await cede();
       verificar(!avisos(costa).length,"aviso de placa sem medidas da placa");
       Model.MP[ref]={...guardada,comp:2800,larg:2070}; s.render(); await cede();
       const av=avisos(costa);
       verificar(av.length===1 && av[0].level==="aviso" && av[0].text.includes(Math.round(c0.cut.L)+" × "+Math.round(c0.cut.W)+" mm") && av[0].text.includes("(2800 × 2070 mm)") && av[0].text.includes("painel da peça › Dividir"),"aviso de placa "+JSON.stringify(s.warns.map(a=>a.text)));
       // clicar no aviso seleciona a peça e o painel mostra «Dividir»
       [...document.querySelectorAll("#warn .witem")].find(e=>e.textContent.includes("Costas") && e.textContent.includes("não cabe na placa")).click(); await cede();
       verificar(s.sel?.inst===costa.id && [...document.querySelectorAll("#inspector h4")].some(x=>x.textContent==="Dividir") && cp("Divisão linear")?.title.includes("1:1:1:1") && bt("‖ Vertical")?.classList.contains("on") && bt("═ Horizontal")?.title,"painel «Dividir» "+JSON.stringify(s.sel));
       // vertical 1:1:1:1 = 4 pedaços lado a lado; a soma das larguras é a da peça inteira; custeio: 1 linha com qt 4
       await poe("1:1:1:1");
       { const ps=de(costa), ls=c.configDe(M0()).config.estrutura.filter(e=>/^COSTA/.test(e.peca_id));
         verificar(costa.div?.dir==="v" && costa.div.expr==="1:1:1:1" && ps.length===4 && perto(ps.reduce((n,p)=>n+p.w,0),c0.w) && perto(ps.reduce((n,p)=>n+p.cut.L,0),c0.cut.L)
           && ps.every((p,i)=>perto(p.cut.W,c0.cut.W) && p.h===c0.h && p.cut.o===c0.cut.o && p.dv.i===i && perto(p.x,c0.x+i*c0.w/4) && p.name==="Costas "+(i+1)+"/4"),"dividir vertical 1:1:1:1 "+JSON.stringify(ps.map(p=>[p.name,p.x,p.w,p.cut])));
         verificar(ls.length===1 && ls[0].qt===4 && ls[0].comp===Math.round(c0.cut.L/4) && ls[0].larg===Math.round(c0.cut.W),"custeio da costa dividida "+JSON.stringify(ls));
         verificar(!avisos(costa).length,"aviso de placa depois de dividir "+JSON.stringify(s.warns.map(a=>a.text)));
         verificar([...document.querySelectorAll("#inspector p.muted")].some(x=>x.textContent.startsWith("4 pedaços: ")),"lista dos pedaços no painel"); }
       // medida fixa + resto: duas medidas = duas linhas no custeio
       await poe("1000mm:1");
       { const ps=de(costa), ls=c.configDe(M0()).config.estrutura.filter(e=>/^COSTA/.test(e.peca_id));
         verificar(ps.length===2 && perto(ps[0].cut.L,1000) && perto(ps[1].cut.L,c0.cut.L-1000) && ls.length===2 && ls.every(l=>l.qt===1) && avisos(costa).length===0,"dividir 1000mm:1 "+JSON.stringify([ps.map(p=>p.cut),ls])); }
       // horizontal: pedaços uns por cima dos outros; cada um ainda tem o comprimento todo, por isso o aviso continua
       bt("═ Horizontal").click(); await cede(); await poe("1:1");
       { const ps=de(costa);
         verificar(costa.div.dir==="h" && ps.length===2 && ps.every(p=>perto(p.cut.L,c0.cut.L) && perto(p.cut.W,c0.cut.W/2) && p.w===c0.w) && perto(ps[1].y,ps[0].y+c0.h/2) && avisos(costa).length===2,"dividir horizontal "+JSON.stringify([ps.map(p=>[p.y,p.h,p.cut]),s.warns.map(a=>a.text)])); }
       // expressão que não se lê: fica como estava; «1» ou vazio = peça inteira = retrato inicial
       await poe("abc"); verificar(costa.div.expr==="1:1","divisão ilegível mudou a peça "+JSON.stringify(costa.div));
       await poe("1"); verificar(!("div" in costa),"«1» não tirou a divisão");
       if(guardada) Model.MP[ref]=guardada; else delete Model.MP[ref];
       s.render(); await cede();
       verificar(retrato()===ret0,"repor a divisão não deu o retrato inicial");
       // as outras peças: teto e fundo (v = largura, h = profundidade), lateral (v = profundidade, h = altura), lateral de
       // acabamento e a lateral de um módulo dentro de uma zona — N pedaços, área igual, linha de custeio com a quantidade
       const sub=M0().root.kids[1].sub, area=ps=>ps.reduce((n,p)=>n+p.cut.L*p.cut.W,0);
       for(const [o,dir,eixo] of [[M0().estrutura.find(x=>x.tipo==="teto"),"v","w"],[M0().estrutura.find(x=>x.tipo==="fundo"),"h","d"],[M0().estrutura.find(x=>x.tipo==="lateral"),"v","d"],
           [M0().estrutura.find(x=>x.tipo==="lateral"),"h","h"],[M0().estrutura.find(x=>x.tipo==="lateral_acab"),"h","h"],[sub.estrutura.find(x=>x.tipo==="lateral"),"h","h"],[sub.estrutura.find(x=>x.tipo==="costas"),"v","w"],[M0().estrutura.find(x=>x.tipo==="rodape"),"v","w"]]) {
         const a=de(o), e0=JSON.stringify(c.configDe(M0()).config).length; o.div={dir,expr:"1:1:1"}; s.render(); await cede();
         const b=de(o), cfg=JSON.stringify(c.configDe(M0()).config);
         verificar(a.length===1 && b.length===3 && perto(area(b),area(a),1) && perto(b.reduce((n,p)=>n+p[eixo],0),a[0][eixo]) && b.every(p=>perto(p[eixo],a[0][eixo]/3)) && /"qt":3/.test(cfg) && cfg.length!==e0,"dividir "+o.tipo+" "+dir+" "+JSON.stringify([a.map(p=>[p.w,p.h,p.d,p.cut]),b.map(p=>[p.w,p.h,p.d,p.cut])]));
         delete o.div; s.render(); await cede();
       }
       verificar(retrato()===ret0,"retrato depois de dividir e repor as outras peças");
     }
     // 12.18e · DESCRIÇÃO AUTOMÁTICA: artigo sem portas nem gavetas exteriores, com o nome a ser só um código = «CLOSET
     // SEM PORTAS»; um nome que diz o que é fica; com portas não muda
     {
       const faz=(name,o={},extra=[])=>{ const a=Model.TEMPLATES.vazio.make(); Object.assign(a,{name,h:2400,w:1000,d:600,x:0}); a.estrutura=[...Model.caixa(o),...extra]; a.root={id:"zd"+name,items:[]}; return a; };
       const titulo=async a=>{ s.P.modules=[a]; s.sel=null; s.render(); await cede(); return c.configDe(s.P.modules[0]).config.descricao.split(String.fromCharCode(10))[0]; };
       c.ids(new Proxy({}, {get:(_,k)=>k}));
       verificar(await titulo(faz("RP_07",{portas:0}))==="CLOSET SEM PORTAS" && await titulo(faz("Artigo novo",{portas:0}))==="CLOSET SEM PORTAS","título do artigo sem portas");
       verificar(await titulo(faz("Estante",{portas:0}))==="ESTANTE","título de um artigo sem portas com nome próprio");
       verificar(await titulo(faz("RP_08",{portas:2}))==="ROUPEIRO 2 PORTAS ABRIR","título do artigo com portas");
       verificar(await titulo(faz("RP_09",{portas:0,gav:2}))==="RP_09","título do artigo só com gavetas exteriores");
       { const a=faz("RP_10",{portas:0}); a.tit="Estante à medida"; verificar(await titulo(a)==="ESTANTE À MEDIDA","título escrito no artigo"); }
       // LAVANDARIA: o artigo com um módulo de lavandaria lá dentro (ou com o código LAV_nn) tem o título «LAVANDARIA»;
       // o título próprio do módulo fica; um módulo de lavandaria inserido como artigo recebe o código LAV_01, LAV_02…
       {
         const semPes=()=>{ const l=Model.TEMPLATES.lavInf1.make(); l.estrutura=l.estrutura.filter(o=>o.tipo!=="pes"); return l; }; // (os pés pedem uma prioridade que este ensaio não tem)
         const a=faz("RP_11",{portas:0}); a.root={id:"zlav",items:[],sub:semPes()};
         verificar(await titulo(a)==="LAVANDARIA","título do artigo com módulo de lavandaria");
         verificar(await titulo(faz("LAV_07",{portas:1}))==="LAVANDARIA","título do artigo LAV_nn");
         verificar(await titulo(semPes())==="MÓDULO INFERIOR DE LAVANDARIA 1 PORTA","título próprio do módulo de lavandaria");
         s.P.modules=[]; s.render();
         s.insertModule(Model.TEMPLATES.lavInf1.make(),null); s.insertModule(Model.TEMPLATES.lavSup1.make(),null); s.insertModule(Model.TEMPLATES.roupeiro.make(),null); s.insertModule(Model.TEMPLATES.lavObjMaq.make(),null); await cede();
         const nomes=s.P.modules.map(m=>m.name);
         verificar(nomes[0]==="LAV_01" && nomes[1]==="LAV_02" && /^RP_\d+$/.test(nomes[2]) && nomes[3]==="Máquina de lavar" && window.MARTELO_CFG.proximoNome("LAV")==="LAV_03" && /^RP_\d+$/.test(window.MARTELO_CFG.proximoNome()),"códigos LAV_nn "+JSON.stringify(nomes));
       }
       // estante com 4 módulos em zonas, cada um com rodapé e rodateto: as linhas iguais aparecem uma só vez
       {
         const NL=String.fromCharCode(10), mod=i=>Model.artigo({name:"M"+i,estrutura:Model.caixa({rod:100,rodateto:100})});
         const est=Model.TEMPLATES.vazio.make(); Object.assign(est,{name:"Estante",h:2400,w:3200,d:400,x:0}); est.estrutura=[];
         est.root={id:"ge",dir:"v",sizes:[null,null,null,null],ratio:[1,1,1,1],adj:{},kids:[1,2,3,4].map(i=>({id:"ze"+i,items:[],sub:mod(i)}))};
         s.P.modules=[est]; s.sel=null; s.render(); await cede();
         const E0=()=>s.P.modules[0], linhas=()=>c.configDe(E0()).config.descricao.split(NL).map(l=>l.trim()), conta=t=>linhas().filter(l=>l===t).length;
         const auto=linhas();
         verificar(conta("- Rodapé H100 · Frente")===1 && conta("- Rodateto H100 · Frente")===1 && new Set(auto).size===auto.length,"linhas repetidas na descrição "+JSON.stringify(auto));
         // descrição mexida à mão quando as linhas ainda saíam repetidas: as automáticas repetidas saem, as escritas à mão ficam
         const velha=[auto[0],...auto.slice(1).flatMap(l=>/^- Rod/.test(l)?[l,l,l,l]:[l])].join(NL);
         E0().descAuto=velha; E0().desc=velha+NL+"- Nota à mão"+NL+"- Nota à mão";
         verificar(conta("- Rodapé H100 · Frente")===1 && conta("- Rodateto H100 · Frente")===1 && conta("- Nota à mão")===2,"descrição à mão com linhas repetidas "+JSON.stringify(linhas()));
       }
     }
     c.ids({});
   }
   window.testeVS="OK";
 })().catch(e=>window.testeVS=e.stack);
 if (window.amostraReal) {
   Model.MP.PLC0043={d:"H3395 ST12",textura:true,esp:19,fam:"PLACAS",un:"M2"};
   const mat=s.view.material("PLC0043");
   c.textura("PLC0043").then(tex=>window.resultadoReal=tex && mat.map===tex && tex.image.width===1024 ? "OK" : "Falha na textura real");
   return "Aguardar";
 }
 return "Aguardar";
 }catch(e){return e.stack}})()
"""
def resultado(valor):
    if valor == "Aguardar":
        QTimer.singleShot(200, lambda: page.runJavaScript("window.testeVS && window.testeVS!=='OK' ? window.testeVS : window.testeVS && (!window.amostraReal || window.resultadoReal) ? (window.resultadoReal || 'OK') : 'Aguardar'", resultado))
        return
    print(valor)
    app.exit(0 if valor == "OK" else 1)


with TemporaryDirectory() as tmp:
    ficheiro = Path(tmp) / "teste.html"
    ficheiro.write_text(html.replace("<head>", f'<head><base href="{pasta.as_uri()}/">'), encoding="utf-8")
    def executar(ok):
        if os.environ.get("TESTE_H3395") == "1":
            import sys
            import json
            sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
            from app.ui.dialogs.orcamento_passos_dialog import PedidosPassos
            amostra = PedidosPassos._cfg_textura(None, {"ref":"PLC0043"})
            assert amostra
            page.runJavaScript("window.amostraReal=" + json.dumps(amostra) + ";void 0")
        QTimer.singleShot(900, lambda: page.runJavaScript(ensaio, resultado))

    page.loadFinished.connect(executar)
    url = QUrl.fromLocalFile(str(ficheiro))
    url.setQuery("item=13")
    passos = pasta.parent / "passos"
    entrada = (passos / "passos.html").read_text(encoding="utf-8")
    entrada = entrada.replace('<script src="qrc:///qtwebchannel/qwebchannel.js"></script>', """
    <script>
    window.qt={};function QWebChannel(_,cb){
      let resp;
      const orcamento={codigo:"ORC",cliente:"Teste"};
      const artigos3d=[{id:13,nome:"RP_01",item:"Piso 1",tipo:"Roupeiro",editavel:true,H:2477,L:1000,P:440,qt:2,item_led:14},
                       {id:14,nome:"LED-RP_01",qt:2}];
      cb({objects:{martelo:{resposta:{connect(f){resp=f}},dizer(){},
        pedir(id,a){setTimeout(()=>resp(id,JSON.stringify({ok:a==="inicio"?{orcamento,artigos3d,itens:[],modulos:[],vs:{}}:[]})),0)}
      }}});
    }</script>""")
    pagina_pedido = Pagina(perfil)
    def validar_pedido(ok):
        if not ok:
            app.exit(3)
            return
        QTimer.singleShot(400,lambda:pagina_pedido.runJavaScript("""
        (()=>{
          if(!document.querySelector('[data-abrir="13"]') || document.querySelector('[data-abrir="14"]')
            || !document.querySelector('[data-vs="13"]') || !document.querySelector('#go'))return false;
          document.querySelector('#na').click();
          document.querySelector('[data-k="x"]').click();
          return !document.querySelector('[data-k="x"]');
        })()""",lambda v:page.load(url) if v else app.exit(4)))
    pagina_pedido.loadFinished.connect(validar_pedido)
    pagina_pedido.setHtml(entrada,QUrl.fromLocalFile(str(passos/"passos.html")))
    QTimer.singleShot(900000, lambda: app.exit(2))  # 15 min: com a maquina ocupada o ensaio passa dos 5
    codigo = app.exec()
    del pagina_pedido
    del page
    del perfil
    raise SystemExit(codigo)
