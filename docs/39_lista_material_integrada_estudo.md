# 39 — Lista de Material Integrada (estudo e plano por fases)

> Estudo de 28-11-2026. Ainda **não há código nem tabelas novas**: este documento é para o Paulo ler,
> responder às perguntas da secção 11 e validar antes da Fase 0.
> Pedido completo, palavra a palavra: `LE_CLAUDE\01_MARTELO\TEMAS\03_Lista_Material_Relatorios_PDF\01_Lista_Material_Integrada\PEDIDO_LISTA_MATERIAL_INTEGRADA_20261128.md`.
> Obra de teste: **1885_02_26_JF_VIVA** (só leitura, na `imos_LE`).

---

## 1. A ideia numa frase

Hoje cada obra tem um **livro de Excel** (feito a partir do modelo `Lista_Material_IMOS_MARTELO_COLAR.xltm`,
com ~30 módulos de macros) onde se juntam peças, orlas, lacagens, listagem por artigo e ferragens.
A proposta é passar esse trabalho para uma **área nova da Produção do Martelo**, com os dados
**guardados na base do Martelo**, lidos **diretamente da base do iMos** (sem CSV nem Excel pelo meio),
em tabelas que se trabalham como no Excel, e com exportação para **Excel, PDF e Cut-Rite**.
O Excel atual continua em uso até esta área estar testada e validada.

---

## 2. O que existe hoje (levantamento)

### 2.1 O Excel de referência: «Lista Material da base iMos (ensaio)»

**Decisão do Paulo (28-11-2026): a referência do Excel é o que sai de Produção › Funções ›
«Lista Material da base iMos (ensaio)…»**, e não o CSV do `.cfg` nem o modelo de sempre. Essa função
(`_lista_material_base_imos` em `producao_page.py` + `lista_corte_imos_base_service.py`):

1. lê a obra na base do iMos (só SELECT) e escreve `<obra>_Lista_Corte_Base.csv` e o relatório
   `<obra>_Comparacao_com_CSV_iMos.txt` na subpasta **`Ensaio_Lista_Base_iMos`** da obra;
2. cria `Lista_Material_<obra>_BASE.xlsm` a partir do **modelo COLAR**, importa com a macro
   **`Import_Base_Imos_1`** (cópia pelo NOME das colunas) e faz os passos 1 a 4 (AUTOMATION, listas de
   ferragens copiadas da pasta da obra para a subpasta, 5_Custo; a Análise nunca abre no ensaio);
3. a Lista Material normal da obra não é tocada.

O que esta lista já tem a mais do que a do CSV (rondas 1–5 de 19-11 e #MONTAR# de 21-11): linha da
**frente em U** sem material, coluna **Artigo composta** (`ArtigoNome[_SubArtigo]_Descricao`), alerta
`CAM NAO ATRIBUIDO OU NAO CORRETO` nas Notas para formas sem CAM (com o contorno do XML PXM), nota
`#MONTAR#` nos subartigos, e as colunas Notas_1/Cliente_Final/CNC/ABD/BHT fora.
**A lista integrada parte exatamente daqui: as mesmas regras, já em Python.**

Exemplo real: `1885_01_01_JF_VIVA\Ensaio_Lista_Base_iMos\Lista_Material_1885_01_26_JF_VIVA_BASE.xlsm`
(25-11-2026). Separadores, por esta ordem:

| Separador | O que faz hoje | Quem o enche |
|---|---|---|
| `LISTAGEM_CUT_RITE` (tabela `Tabela_Cut_Rite`; 885 linhas na 1885_01) | Lista de peças que vai ao Cut-Rite: Descrição, Material, Comp, Larg, Qt, Veio, Orla (código `111:111:000:000`), Cliente, Ref_Cliente, Processo, Artigo, Notas, Esp, Gráfico Orlas, Orla ESQ/DIR/CIMA/BAIXO, ID, CNC_1, CNC_2, **Colar**, +comp, +Larg, Esp.Mat, Esp.Final, Tipo_Lacagem, SourceID, Estado_Assistente | AUTOMATION a partir da LISTA_ORDENADA + trabalho à mão |
| `<nome da obra>` (separador da importação, 23 colunas) | O CSV da base tal e qual: as 17 do `.cfg` (Descricao … Notas, com RP) + Artigo, Artigo/SubArtigo, Descricao (do artigo), ArtigoNome, ISPEC, Posicao | `Import_Base_Imos_1` |
| `LISTA_ORDENADA` | A importação ordenada, colunas copiadas pelo nome | `Import_Base_Imos_1` |
| `ResumoOrlas` | ML de orla por material/orla, largura × espessura da fita, stock/enc, avisos (com colagens) | botão «Cálculo Orlas» (`modResumoOrlas`, 1 569 linhas) |
| `LISTAGEM_por_Artigo` | Peças por artigo, cores por artigo, esconder peças de gaveteiro, **quebras de página** (modo Inteligente ou Principais), PDF A3 | `modListagemPorArtigo` (1 453 linhas) |
| `Lacagem` | Folha para o fornecedor de lacagem/verniz: cabeçalho (tipo, acabamento, cor/RAL, datas, enc. fornecedor) + peças com Tipo_Lacagem | fórmulas + escolha à mão |
| `1_FERRAGENS` | Imagem, Ref PHC, Ref Fornecedor, Descrição, Qt, UN, Artigos, ENC., Obs., **Receb**, **Envia** | lista `.rdl` do iMos (`2_List_Ferragens`) |
| `2_PURCH` | Objetos comprados (eletrodomésticos, portas de alumínio, lava-louças) | lista `.rdl`; muitas vezes apagado à mão |
| `3_SPP` | Ferragens de comprimento variável (varão, calhas LED, perfis): Ref PHC, Descrição, Qt, **Comp.**, Artigos | lista `.rdl` |
| `5_ETIQUETA_PALETE` | Etiqueta da palete | lista `.rdl` |
| `5_Custo_Obra_Ferragens` | Custo das ferragens com preço iMos | lista `.rdl` (V1, feita por nós) |
| `DEFENICOES` | Dados da obra (Responsável, Ref Cliente, Obra, Nome Enc IMOS IX, Nº cliente PHC, Cliente, Simplex, Localização, Descrição, Materiais, Qtd, Plano de corte, Datas, Enc PHC) | Martelo ao criar o livro |
| `MP`, `MP_Placas`, `RELATORIO` | Preços antigos das placas, m², relatório de custos e horas com caixas (transporte, suplementos, horas por máquina) | macros antigas (parte já substituída pela Análise do V3) |
| `ASSISTENTE`, `RAW_IMOS`, `SUGESTOES`, `VALIDACAO`, `LOG`, `Custo_V3_*` | Apoio do Martelo (assistente antigo, log, custo parcial) | Martelo |

Na 1885_01 de ensaio não há `2_PURCH` (a obra não teve objetos comprados na lista), e o `ResumoOrlas` e a
`LISTAGEM_por_Artigo` estão vazios porque os botões ainda não tinham sido carregados.

### 2.2 O que a Produção do V3 já faz (e que se aproveita)

| Peça | Onde | Serve para |
|---|---|---|
| Lista de peças lida da **base do iMos** (ensaio, lista única) | `app/services/lista_corte_imos_base_service.py` | **É o coração da importação.** Já reproduz o `.cfg` (quantidades × BOMFACTOR, orlas 1-4, CNC_1/2, Veio, Notas), frente em U, Artigo composto, aviso de forma sem CAM, contorno do XML PXM, #MONTAR# |
| Listas de ferragens geradas no Martelo | `app/services/imos_listas_service.py` | Corre os `.rdl` do iMos; mostra que a informação vem da `IDBPURCH`/`IDBSPP` |
| Grelha tipo Excel da LISTAGEM_CUT_RITE | `app/ui/dialogs/grelha_listagem_dialog.py`, `lista_material_grelha_service.py` | Filtros por coluna, copiar/colar antes/depois, Ctrl+Z/Y, cores de estado. **Base da grelha nova.** |
| Tabelas copiáveis | `app/ui/helpers/tabela_copiavel.py` | Ctrl+C por célula, visor tipo «barra de fórmulas» |
| Análise da Lista Material (Funções › «Analisar/Completar…») | `analise_lista_material_dialog.py` + serviços | Materiais Woodstore, Procedimentos da listagem, Custo parcial, Tempos por setor (Streamlit) |
| Custo das ferragens V3 → PHC → iMos | `custo_ferragens_service.py` | Ordem de preço e armadilhas das unidades do PHC (%, PAR, KG) |
| Coluna Colar | `app/domain/codigo_colar.py` | Regras das colagens já em Python |
| Lacagem / PDFs | `lista_material_acabamentos_service.py`, `lista_material_pdf_service.py` | Listagem de acabamentos, inventário de PDFs |
| Envio Cut-Rite | `cutrite_service.py` (`build_cutrite_import_workbook`) | Já monta o ficheiro de importação a partir de **valores**: pode ser alimentado pela base |
| Matérias-Primas | `def_materias_primas` (+ histórico, fornecedores, imagem, link, ref PHC, preço em parcelas) | **Já tem quase todas as colunas pedidas para o catálogo de ferragens extra** |
| Tempos Streamlit | `tempos_lista_material_service.py`, `streamlit_sql_service.py` | Só SELECT |

### 2.3 O que o iMos dá para a obra 1885_02_26_JF_VIVA (lido a 28-11, só SELECT na `imos_LE`)

Gravada no iMos a 27-11-2026 17:14 (`PROADMIN.ID 7903`, Enc. 2511034, cliente JF_VIVA, COMM 1885).

| Tema | Tabela iMos | Na 1885_02 |
|---|---|---|
| Peças | `IDBGPL` | **531 peças**, 11 materiais (276 em `AGL_MLM_LINHO_CANCUN_19MM`, 132 m²); 55 sem material (mães de multipeça); 1 vidro; 1 `Tampo PostForming_30mm` (cortado à parte) |
| Medidas | `IDBGPL` | `CLENG/CWIDTH/CTHK` (corte), `FLENG…` (acabada), `RLENG…` (bruta), `AREA`, `PRICE`, `MATCPU` (€/m² do iMos) |
| Orlas | `IDBPRF` | 8 orlas: PVC_0.4_LINHO 374 ml, PVC_1.0_LINHO 339 ml, **PVC_1.0_LACAR 199 ml**, PVC_0.4_BRANCO 53 ml, PVC_1.0_H1714 36 ml… |
| Lacagens | — | **Não há superfícies no iMos** (todas `No_Surface`). A lacagem vê-se pela orla `PVC_1.0_LACAR` e pelas Notas; o `Tipo_Lacagem` continua a ser escolha à mão |
| Notas | `IDBGPL.INFO1` | 55 peças com nota (Rasgo 11 mm…, CNC-Rasgar corrediça invisível, CASAR VEIO) |
| Artigos | `IDBINFO` / `IDBGRPS` | 1 104 artigos e grupos (nome, Descrição `CPID`, medidas, peso, BOMFACTOR) |
| Ferragens | `IDBPURCH` (CONTYPE 15) | **3 751 linhas, 49 uniões, 30 jogos**; 3 723 com Ref PHC; **888 fora da lista** (`BOM_FLAG=0`, cavilhas: custam mas não se listam); algumas refs sujas (`PHC ?`) |
| Objetos comprados | `IDBPURCH` (CONTYPE 11) | 3 (porta de alumínio com vidro, «Objeto Comprado PURCH»…) com medidas |
| Ferragens de comprimento (SPP) | `IDBSPP` | 84 cortes, 12 referências: calha LED 45 ml (28 cortes, 495 a 2 366 mm), grelha acrílica 12 ml, varões, guias Flow… (algumas sem Ref PHC ou com `phc`) |
| CAM | `IDBCAMPROGRAM` | **0 programas** ainda (obra não finalizada para produção) → CNC_1/CNC_2 vazios por agora |
| Preço iMos | `COST_1`, `COST_2` (€/m nos SPP) | provisório, como já decidido (1.º V3, 2.º PHC, 3.º iMos) |

**A lista da base (o mesmo código do ensaio) para a 1885_02**, montada a 28-11 num ficheiro de ensaio
fora da pasta da obra (nada foi escrito no servidor): **274 linhas, 475 peças**, 9 materiais, 37
descrições, 16 artigos principais (ex.: `RP_K_39_T3_DUPLEX` 35 linhas); 0 frentes em U; 0 peças com forma
sem CAM; 6 notas diferentes. As 531 linhas da `IDBGPL` passam a 274 porque saem as peças sem material
e se juntam as linhas iguais, como no ensaio. **É este o número que a Fase 1 tem de reproduzir.**
**Ensaio corrido na 1885_02 a 28-11-2026** (com autorização do Paulo; obra de teste). Usei as mesmas
funções do botão, por passos, e o Paulo respondeu às janelas das macros. Ficaram na pasta da obra:
`2_List_Ferragens.xlsx` (208 linhas), `4_Etiqueta_Palete.xlsx` e `5_Custo_Obra_Ferragens.xlsx` (61 linhas).
Na subpasta `Ensaio_Lista_Base_iMos` ficaram o CSV, o relatório e o **`Lista_Material_1885_02_26_JF_VIVA_BASE.xlsm`**.
É esta a referência das próximas fases:

| No Excel de ensaio | 1885_02 |
|---|---|
| Importação (`1885_02_26_JF_VIVA`) | 274 linhas |
| LISTAGEM_CUT_RITE (depois do AUTOMATION) | **270 linhas, 475 peças** (4 linhas juntas em «Agrupar Duplicados (Gaveteiro)») |
| Notas | 37 com `#MONTAR#`, 7 «Rasgo 11mm…», 3 «Rasgo 'Tupia'…»; CNC_1, Colar e Tipo_Lacagem vazios (ainda sem CAM nem escolhas) |
| 1_FERRAGENS | 41 linhas, com imagens |
| 2_PURCH | 3 (porta aro alumínio + vidro, «Objeto Comprado PURCH» 600×612×872, tanque Sanidusa 400) |
| 3_SPP | 26 linhas (calha LED por comprimento…) |
| 5_ETIQUETA_PALETE, 5_Custo_Obra_Ferragens | preenchidos |
| ResumoOrlas, LISTAGEM_por_Artigo, Lacagem | vazios (dependem de botões) |

As janelas que pararam o ensaio, e que no Martelo passam a ser fases (secção 4.0), foram: «Corretor de
Rasgos Gavetas» (Verificar), «Agrupar Duplicados (Gaveteiro)» (Preparar peças) e «Importar listas IMOS»
(Ferragens). Aviso visto ao gerar a lista de ferragens: um objeto sem imagem (`BITMAPS\.png`), que deve
ser o «Objeto Comprado PURCH» sem nome.

**Conclusão:** a base do iMos dá tudo o que hoje entra no Excel (peças, orlas, ferragens, SPP, comprados,
artigos, etiqueta). O que **não** dá, e é trabalho da empresa: Tipo_Lacagem, Colar, correções manuais,
ferragens que não estão desenhadas (transformadores, sensores, cabos…), quebras de página, Receb/Envia.

---

## 3. O que aprendi lá fora (pesquisa web)

- **Programas de marcenaria** (Mozaik, Cabinet Vision, Thermwood, GKWare): o padrão é sempre o mesmo —
  lista de corte com **colunas escolhidas pelo utilizador, ordenação e filtros**, lista de ferragens
  **ligada ao armário/artigo** («buy list» com o nome do armário), relatório próprio das orlas, e
  exportação para Excel. A lista por armário com **linha em branco entre armários** e peças somadas só
  dentro de cada armário é a mesma ideia da nossa Listagem por Artigo. Nenhum deles faz bem a baixa de
  stock: isso fica sempre no ERP (no nosso caso, o PHC).
- **Grelhas tipo Excel em PySide6/Qt**: o caminho certo é `QTableView` + modelo próprio
  (`QAbstractTableModel`) + `QSortFilterProxyModel`; o filtro «à Excel» faz-se com um botão no
  cabeçalho que abre uma lista dos valores únicos da coluna com caixas a marcar. Existe uma biblioteca
  pronta (**QExtraWidgets**, filtro tipo Excel no cabeçalho), mas não faz fórmulas nem «preencher para
  baixo». Recomendo **fazer o nosso componente** (já temos meio caminho na grelha da LISTAGEM_CUT_RITE)
  e olhar para o QExtraWidgets só como ideia.
- **Fórmulas nas células** (`20+20`, `(400-20)/3`, `6*3`): avaliar com uma calculadora **segura**
  (árvore de operações do Python só com números, `+ - * / ( )`), nunca com `eval`. Já temos o
  princípio em `app/domain/numeros.py` (preço em parcelas «0,25 + 0,15»). A célula guarda a fórmula
  **e** o resultado; mostra o resultado e, ao editar, a fórmula (como o Excel).

Fontes: QExtraWidgets (pypi.org/project/qextrawidgets), PrettyQt FilterHeader, exemplo Qt
«Custom Sort/Filter Model», fórum Qt «custom QHeaderView Excel AutoFilter-like», simpleeval/asteval
(pypi), Mozaik Manufacturing (mozaiksoftware.com), fórum Thermwood «BOM for hardware», GKWare Cabinet Maker.

---

## 4. Como fica no ecrã (proposta)

**Produção › botão novo «Lista Material (Martelo)»** (ao lado do «Lista Material_IMOS», que fica igual
durante a transição). Abre uma janela grande, uma por obra/versão:

```
┌──────────────────────────────────────────────────────────────────────────────────────────┐
│ 1885_02_26_JF_VIVA · MÓVEIS J.F. VIVA · Ref. 2511034 · Enc PHC 1885 · ROUPEIROS PORTAS ABRIR│
│ Resp. Paulo · Plano 1885_02_01 · Entrega 10-12 · iMos gravado 27-11 17:14 ✔ atualizada      │
│ 531 peças · 11 materiais · 1 012 ml orla · 49 ferragens · 12 SPP · 3 comprados  [▼ mais]    │
├──────────────────────────────────────────────────────────────────────────────────────────┤
│ [Importar do iMos] [Enviar CUT-RITE] [Exportar ▾] [Opções] [Histórico]    🔎 pesquisar…      │
├─ Peças ─┬─ Orlas ─┬─ Placas ─┬─ Lacagens ─┬─ Por artigo ─┬─ Ferragens ─┬─ Avisos (3) ─┤
│  grelha tipo Excel …                                                                        │
├──────────────────────────────────────────────────────────────────────────────────────────┤
│ Supervisor: 3 peças com forma sem CAM · seleção: 12 células · Soma 4 812 · Média 401      │
└──────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Cabeçalho da obra** (igual em todos os separadores e nos PDFs/Excel): os campos do `DEFENICOES`
  e mais — estado da obra, versão/modelo, **data da última gravação no iMos com aviso «lista
  desatualizada»** quando o desenho foi gravado depois da importação, quem importou e quando, totais
  (peças, m², ml de orla, ferragens) e estado do envio para o Cut-Rite. Uma linha compacta + «mais».
- **Barra de estado (supervisor)** com a **soma/contagem/média da seleção**, como no Excel.
- Cores: as mesmas da grelha de hoje (azul = editado à mão, verde = linha nova, cinzento riscado =
  a remover, amarelo = proposta do Martelo, vermelho = confirmar).

### 4.0 Linha do tempo das fases (ideia do Paulo, 28-11-2026)

As listagens fazem-se **por fases**. Por cima dos separadores fica uma **linha do tempo** que mostra o
percurso da lista: o que já foi feito, o que está a ser feito e o que falta. Pode-se **saltar fases**
quando for preciso.

```
 ✔ Importar ─ ✔ Verificar ─ ● Preparar peças ─ ○ Colagens ─ ⤼ Lacagens ─ ○ Orlas ─ ○ Ferragens ─ ○ Por artigo ─ ○ Cut-Rite ─ ○ Exportar ─ ○ Fechar
   27-11 Paulo   3 avisos     em curso          por fazer    saltada:      ...
                                                             «sem lacagem»
```

| Fase | O que se faz | Vem da macro / do botão |
|---|---|---|
| 1 Importar do iMos | ler peças, orlas, ferragens e artigos da base | `Import_Base_Imos_1`, passo 1 |
| 2 Verificar | avisos: rasgos nas notas, Qt 0, formas sem CAM, materiais fora do Woodstore | `frmCorrigirRasgo`, `Tratar_Linhas_Qt_Zero`, aviso ISPEC |
| 3 Preparar peças | ordenar, agrupar gaveteiros, #MONTAR# | AUTOMATION, `frmAgruparGaveteiro`, passo 2 |
| 4 Colagens | coluna Colar | `frmColar` |
| 5 Lacagens | Tipo_Lacagem e cabeçalho do fornecedor | separador Lacagem |
| 6 Orlas | resumo de ml de orla | «Cálculo Orlas» |
| 7 Ferragens | gerar e importar do iMos + extras do catálogo | «Gerar listas iMOS», passo 3 |
| 8 Por artigo | listagem e quebras de página | `GERAR_Listagem_por_Artigo_V2`, quebras |
| 9 Enviar Cut-Rite | verificação + envio | CUT-RITE › Enviar |
| 10 Exportar | PDFs e Excel | Exportar PDF |
| 11 Custo (futuro) | placas, orlas, ferragens, tempos | passo 4 / Análise |
| 12 Fechar a lista | a lista fica só para ler | — |

- **Estado de cada fase:** ✔ feita (quem e quando) · ● em curso · ○ por fazer · ⤼ saltada (com o motivo,
  ex.: «obra sem lacagem») · ⚠ **desatualizada** (o desenho foi gravado no iMos depois, ou uma fase
  anterior foi refeita).
- **Saltar:** qualquer fase se pode saltar. Quando uma fase precisa de outra (o Cut-Rite precisa das peças
  preparadas), o Martelo avisa mas deixa seguir.
- **Clicar numa fase** abre o separador ou o assistente dessa fase; a fase «em curso» fica em destaque.
- **Por utilizador / por tipo de obra:** cada utilizador pode esconder fases que nunca usa, e uma obra
  lowcost pode ter um percurso mais curto (opção).
- **Na base:** tabela `lm_fase` (lista, fase, estado, por, em, nota), que serve também de histórico.
- Exemplo real (28-11, ensaio da 1885_02): a macro parou no «Corretor de Rasgos Gavetas» à espera de uma
  decisão; no Martelo isto passa a ser a fase **2 Verificar**, com os casos à vista e a decisão guardada.

### 4.1 A grelha tipo Excel (um componente só, usado em todos os separadores)

| Pedido do Paulo | Como se faz |
|---|---|
| Botão direito: copiar linha, inserir linha, inserir vazia, inserir copiada, eliminar | menu de contexto + atalhos (Ctrl+C/V, Ctrl++, Ctrl+−) |
| Filtros por coluna | botão ▾ no cabeçalho com valores únicos a marcar + «contém…»; ícone de funil nas colunas filtradas; «Limpar filtros» |
| Pesquisar e substituir | Ctrl+F / Ctrl+H, numa coluna ou em todas, só nas linhas filtradas; mostra quantas vai mudar antes de aplicar |
| Cor de preenchimento (e de texto) | paleta no botão direito; fica guardada na base |
| Preencher cima/baixo/esquerda/direita | Ctrl+D / Ctrl+R e menu «Preencher ▸» |
| Soma da seleção | barra de estado: Soma, Contagem, Média |
| Fórmulas `20+20`, `(400-20)/3`, `6*3` | calculadora segura; guarda a fórmula e o valor |
| Editar texto, copiar, colar | colar blocos vindos do Excel (tabulações); colar linhas inteiras |
| (extra) Desfazer/Refazer | Ctrl+Z / Ctrl+Y (já existe na grelha atual) |
| (extra) Congelar 1.ª coluna e cabeçalho, ordenar, esconder/mostrar colunas, larguras | guardado por utilizador |
| (extra) Colunas calculadas bloqueadas | sombreado + porquê (regra da UI), ex.: Orla `111:…`, Esp.Mat |

---

## 5. Separadores

| Separador | Conteúdo | Origem | Saídas |
|---|---|---|---|
| **Peças** (= LISTAGEM_CUT_RITE) | As 27 colunas de hoje, mesma ordem | importação da base do iMos (serviço da lista única) + edição | Cut-Rite, Excel |
| **Orlas** (= ResumoOrlas) | ML por material/orla, largura × espessura da fita, stock/enc, Marca/Ref, Obs., avisos de colagem | **calculado sozinho** das Peças; linhas manuais permitidas | PDF A4, Excel |
| **Placas** (= MP_Placas) | m² por material e espessura, % desperdício, ml de corte | calculado | Excel; mais tarde custo |
| **Lacagens** (= Lacagem) | cabeçalho (tipo, acabamento, cor/RAL, fornecedor, datas, enc. fornecedor) + peças com Tipo_Lacagem; aviso de «LACAR» nas Notas ou orla LACAR sem tipo | Peças + escolha à mão | PDF para o fornecedor (cópia cliente/fornecedor) |
| **Por artigo** (= LISTAGEM_por_Artigo) | peças agrupadas por artigo, cor por artigo, esconder peças de gaveteiro; **quebras de página**: automáticas (Inteligente / Só principais) **e** manuais — o utilizador marca «começa página nova aqui» ou junta artigos na mesma página arrastando; pré-visualização das páginas | Peças | PDF A3 |
| **Ferragens** (substitui 1_FERRAGENS + 2_PURCH + 3_SPP) | ver secção 6 | iMos + catálogo extra + à mão | PDF armazém, Excel, custo |
| **Avisos** | tudo o que hoje aparece em MsgBox/notas: forma sem CAM, material fora do Woodstore, Ref PHC suspeita, peças Qt 0, lacagem sem tipo, colagens | calculado | — |

---

## 6. Ferragens: uma forma nova de mostrar

Hoje são três separadores com quase as mesmas colunas e o utilizador anda de um para o outro.
Proposta: **um separador só, uma tabela só, com grupos que se abrem e fecham**:

```
 Ver por: (•) Tipo  ( ) Artigo  ( ) Fornecedor  ( ) Jogo de uniões     ☐ mostrar «fora da lista» (cavilhas)
 ▼ Ferragens (40)                                    Qt    Un   Artigos   Receb  Envia   €
   [img] FF00060  BLUM Dobradiça reta 75B1550       116   UN   22        ☐      ☐
   ...
 ▼ Perfis e calhas — corte à medida (12)            ml   cortes
   [img] —        Calha LED embutir VERSALINE      45,09  28 (495…2 366)   ⚠ sem Ref PHC
 ▼ Objetos comprados (3)
   [img] —        Porta aro alumínio Plus4 + vidro  1   2 426×672×21
 ▼ Extra (não desenhado no iMos) (2)                ← vindas do catálogo, linha verde
   [img] FF0xxxx  Transformador LED 60 W             2   UN   [+ Acrescentar do catálogo]
```

- **Painel à direita** com a linha escolhida: imagem grande, o **jogo de uniões** (o que vem dentro:
  dobradiça + calço + batente + parafusos), em que **artigos** entra e quantas por artigo, preço e origem.
- Cada linha sabe a **origem** (iMos ferragem / iMos SPP / iMos comprado / catálogo / à mão) e o **estado**
  (sem Ref PHC, Ref suspeita como `PHC ?`, preço provisório iMos). Retirar uma linha do iMos não a apaga:
  fica riscada e volta com «Repor» (como no custo de hoje).
- Nos SPP a quantidade principal é **ml**, com a lista dos cortes (comprimentos) ao lado.
- **Saídas:** PDF do armazém com as três listas como hoje (para não mudar o hábito na fábrica), PDF
  numa lista só, ou por artigo; Excel; etiqueta da palete.
- **Sugestões automáticas (ideia):** regras do tipo «calha LED → lembrar transformador, sensor, cabo»;
  aparecem como sugestão nos Avisos, nunca entram sozinhas.

### 6.1 Catálogo de ferragens extra («o equivalente às Matérias-Primas»)

**Recomendação: usar a tabela das Matérias-Primas que já existe** (`def_materias_primas`), e não criar
outra. Ela já tem Ref PHC, Ref Fornecedor, Descrição, Cor, Comp/Larg/Esp, Unidade, Imagem, Preço tabela,
Desconto, Margem, Preço líquido, Link (endereço web), Observações, Fornecedor, Fabricante, histórico de
preços e preço em parcelas. Duas tabelas com as mesmas ferragens iam divergir nos preços.
O menu «Ferragens extra» seria uma **vista das Matérias-Primas** filtrada às ferragens/acessórios.

| Coluna pedida | Já existe? | Nota |
|---|---|---|
| Ref PHC, Descrição, Cor, Comp, Larg, Esp, Un, Notas, Imagem, Preço tabela, Preço líquido, Desconto, Margem, Endereço web | **sim** | |
| Material | **não** | categoria de material (lista fechada): madeira, ferro, alumínio, inox, plástico (Paulo, 28-11) |
| Qt | **não** | «quantidade sugerida por inserção» (ex.: 1 transformador por calha) |

**Sugestões de colunas novas:** Categoria (Iluminação, Eletricidade, Puxadores, Cozinha, Roupeiro…);
**Unidade de compra e quantidade por embalagem** (o PHC vende à centena, ao par, ao kit — é a armadilha
que já apanhámos); «Vai com» (acessórios que costumam acompanhar); Prazo de entrega; Em stock (sim/não,
já existe); Usada em N obras / última obra (calculado); Ativo.

**Regras de criação (propostas):**
1. Ref PHC obrigatória, **confirmada no PHC por SELECT** (mostra a descrição do PHC ao lado); quem não
   tem Ref PHC tem de escolher explicitamente «Sem Ref PHC (temporária)» e a linha fica marcada.
2. Não deixar duplicar: a mesma Ref PHC, ou a mesma Ref Fornecedor + Fornecedor, já existentes → abre a
   existente.
3. Descrição, Unidade e Categoria obrigatórias; unidade escolhida de uma lista (UN, PAR, ML, M2, KIT, CX).
4. Preço com data e origem nas Observações (como na skill das Matérias-Primas).
5. Imagem recomendada (aviso, não bloqueia).
6. Ninguém apaga: desativa. Quem criou e quando fica registado (já existe).

---

## 7. Opções por utilizador e mapa das macros

As opções ficam numa janela **«Opções»** com duas colunas: **«Só para mim»** e **«Para todos (admin)»**.
Cada opção diz de que macro do Excel vem.

| Macro do Excel (hoje) | Passa a ser | Tipo |
|---|---|---|
| `Import_Base_Imos_1` (a do ensaio; a `Import_CSV_Imos_1` do `.cfg` deixa de ser precisa) | botão «Importar do iMos» (lê a base, sem CSV), com as mesmas regras do `lista_corte_imos_base_service` | automático |
| `Tratar_Linhas_Qt_Zero` | Linhas com Qt 0: perguntar / importar / ignorar | opção |
| `CorrigirColunaRP`, `VerificarECorrigir_Rasgo_Em_Notas`, `frmCorrigirRasgo` | assistente «Rasgos nas notas» nos Avisos | opção (ligado/desligado) |
| `Converter_Veio_ListaOrdenada`, `Incrementa/Limpa_Valores_ID`, `CUTRITE_Eliminar_Linhas_Vazias`, `Atualizar_Colunas_Cliente_EncPHC_RefCliente` | feitos sozinhos, sempre | automático |
| `Marcar_Montar_Subartigos` (#MONTAR#) | Marcar #MONTAR# nos subartigos | opção (todos) |
| `OrdenarPorDescricao_DimMaiorDecrescente` | Ordem das peças: descrição + maior medida / artigo / material | opção (só para mim) |
| `ResumirDuplicados_GaveteiroLateral`, `frmAgruparGaveteiro` | Agrupar peças iguais: perguntar / sempre / nunca + lista de descrições | opção (só para mim) |
| `EnsureCF_Espessuras`, `ReaplicarVisual_CutRite` (zebra) | Aspeto: zebra, realçar espessuras, tamanho de letra | opção (só para mim) |
| `AbrirMenuColar`, `frmColar`, `frmColarOrlas` | coluna Colar com o mesmo assistente (regras já em `codigo_colar.py`) | função |
| `GERAR_ResumoOrlas` | separador Orlas recalcula sozinho; opções: fita por espessura, margem/desperdício por orla | opção (todos) |
| `Resumo_Materias_Primas_Placas` | separador Placas; % desperdício | opção (todos) |
| `GERAR_Listagem_por_Artigo_V2`, `PaintArtigoColors` | separador Por artigo (cores por artigo) | automático |
| `OcultaLinhasPecas_Gaveteiro_V2`, `frmOcultarGaveteiro` | Esconder peças de gaveteiro na listagem por artigo (lista de descrições) | opção (só para mim) |
| `Inserir_Quebra_Pagina`, `frmQuebraPagina` (Inteligente / Principais) | quebras automáticas + manuais | opção + função |
| `Exportar_PDF_Relatorios_IMOS`, `frmExportarPDF_IMOS`, `Exportar_PDF_Listagem_Artigo` | «Exportar ▾»: caixas a marcar (Ferragens, Purch, SPP, Etiqueta, Orlas, Por artigo, Lacagem) **memorizadas por utilizador** | opção (só para mim) |
| `ImportarListasFerragensIMOS_14`, `Import_List_Ferr_Etiq_11` | ferragens lidas da base, sem listas Excel intermédias | automático |
| `Copia_Listagem_Software_Cut_Rite` | «Enviar CUT-RITE» a partir da base (23/24 colunas) | função |
| `RELATORIO`, `Horas_Producao_Relatorio` (transporte, suplementos, horas), `Import_Precos_SQL_IMOS`, `Import_Resumo_Global_Precos` | separador Custo (fase futura), reaproveitando a Análise de hoje | fase 7 |
| `NOVA_PASTA_BIESSE_IMPORT_TXT`, `Import_File_TXT_Program_Biesse` | **não passa** (o Paulo, 28-11: já não faz sentido) | fora |

Outras opções por utilizador: colunas visíveis e ordem, larguras, filtros guardados como «vistas»,
separador que abre primeiro.

---

## 8. Modelo de dados proposto (base do Martelo, tabelas novas `lm_*`)

| Tabela | Uma linha por… | Campos principais |
|---|---|---|
| `lm_lista` | lista de material de uma obra/versão | producao_id, nome_enc_imos, estado (rascunho/enviada/fechada), **gravação iMos lida**, importada_em/por, bloqueio «em edição por» |
| `lm_importacao` | cada leitura do iMos | lista_id, data, utilizador, gravação iMos, contagens, diferenças encontradas |
| `lm_peca` | linha do separador Peças | lista_id, **id da peça no iMos** (chave para reimportar), as 27 colunas, ordem, origem (iMos/à mão/copiada), apagada (sem apagar de vez) |
| `lm_celula` | só as células com algo especial | linha, coluna, fórmula, cor de fundo, cor do texto, «editado à mão» (valor iMos guardado ao lado) |
| `lm_orla_manual` | correção ou linha à mão no separador Orlas | material, orla, ml, obs. |
| `lm_lacagem` | cabeçalho da lacagem da obra | tipo, acabamento, cor/RAL, fornecedor, datas, enc. fornecedor |
| `lm_artigo` | artigo da obra | nome, descrição, cor, **quebra de página antes**, ordem, escondido |
| `lm_ferragem` | linha do separador Ferragens | origem, CONID, jogo, Ref PHC, Ref Fornecedor, descrição, qt, un, ml, cortes, artigos, receb, envia, materia_prima_id, preço (cópia congelada), incluir no custo |
| `lm_fase` | fase da linha do tempo de cada lista | fase, estado (feita/em curso/por fazer/saltada/desatualizada), por, em, nota |
| `lm_alteracao` | cada alteração | quem, quando, separador, linha, coluna, antes, depois (substitui o separador LOG) |
| preferências | por utilizador | o mecanismo de preferências por utilizador que já existe no V3 |

### 8.1 Reimportar do iMos sem perder o trabalho (prioridade do Paulo, 28-11-2026)

**O problema de hoje:** o utilizador já mexeu muito na lista (notas, colagens, lacagens, correções, linhas
copiadas), descobre um erro no desenho, corrige no iMos e, ao importar outra vez, **a lista recomeça do zero**.
Acontece muitas vezes.

**A chave estável: o Nº da peça do iMos (`IDBGPL.NCNO`, o mesmo número do `barcode` das etiquetas).**
Testado a 28-11 só com SELECT:

| Teste | Resultado |
|---|---|
| `INFO5` | **não serve**: é igual em peças iguais (343 valores diferentes para 531 peças na 1885_02) |
| `NCNO` entre a 1885_01 e a 1885_02 | contador **de cada obra** (começa em 10001); não liga obras diferentes, como se espera |
| `NCNO` e `ID` entre duas gravações da **mesma** obra: 16 obras com um XML do CAM (`PXM_*_CADOUTPUT.xml`, que guarda `id` e `barcode` de cada peça) mais antigo do que a última gravação, até 5 meses depois | **3 129 peças: as 3 129 mantiveram o mesmo NCNO e o mesmo ID**; 47 mudaram de medida (ex.: Travessa 1 339 → 1 399 mm na 0046) e **mantiveram o número**; na 0059 entraram 46 peças novas e as 94 antigas ficaram com os seus números |

Conclusão: o NCNO identifica a peça ao longo das gravações, mesmo quando a medida muda. Uma peça apagada e
desenhada de novo (ou um artigo substituído) ganha um número novo: aparece como «saiu uma, entrou outra».
(Nota: a ideia antiga de que «os IDs mudam sempre que se grava» não se confirmou nestas 16 obras.)

**Como funciona a fusão (proposta):**
1. Cada linha da lista guarda os **NCNO das peças que a compõem** (uma linha junta várias peças iguais:
   Qt 4 = 4 números) e o **valor que o iMos deu** em cada coluna na última importação.
   Na 1885_02: 266 das 270 linhas ligadas a 457 peças; as 4 linhas juntas pelo «Agrupar Duplicados
   (Gaveteiro)» ligam-se pela **assinatura** (artigo + descrição + material + medidas), a 2.ª chave.
2. Ao reimportar, para cada coluna de cada linha compara três valores: **antes** (iMos da última vez),
   **meu** (o que está na lista) e **novo** (iMos agora):
   - eu não mexi e o iMos mudou → **atualiza sozinho** (azul claro «veio do iMos»);
   - eu mexi e o iMos não mudou → **fica o meu**;
   - os dois mexeram e ficou diferente → **conflito**: aparece no quadro para escolher «o meu» ou «o do iMos».
3. Linhas: **peça nova no iMos** → linha nova (verde); **peça que saiu do iMos** → se ninguém lhe mexeu sai
   (fica riscada, recuperável); se foi editada → conflito; **linhas acrescentadas à mão** ficam sempre; linhas
   que eu apaguei e o iMos não mudou continuam apagadas.
4. Quando o iMos junta ou separa peças de forma diferente (ex.: a Qt passa de 4 para 2+2 porque duas
   mudaram de medida), as edições da linha antiga passam para as linhas novas que tenham os mesmos NCNO,
   com aviso.
5. No fim, um **quadro de diferenças** com contagens (atualizadas, mantidas, novas, saídas, conflitos);
   nada se grava sem carregar em «Aplicar». As fases a seguir à importação ficam «desatualizadas» na linha
   do tempo.

**O que é preciso no código (F1/F2):** acrescentar o `NCNO` à leitura (`ler_obra`) e à `LinhaCorte` (lista
dos números de cada linha), guardar o valor do iMos de cada célula em `lm_peca`/`lm_celula`, e o motor de
fusão como função pura em `app/domain` com testes (cenários: só iMos, só eu, os dois, peça nova, peça
saída, linha juntada/separada). Demonstração no protótipo: botão «⟳ Importar do iMos» › «Simular uma
alteração no iMos».

Regras de sempre: migração Alembic para cada tabela, primeiro na `martelo_v3_dev`; na base real as
tabelas novas precisam da conta root (Paulo) por causa dos grants. iMos e PHC: só SELECT.

---

## 9. Exportações e ligações

- **Cut-Rite:** a partir da base, com o `cutrite_service` atual (já monta o ficheiro a partir de valores).
  Verificação antes do envio igual à de hoje (material fora do Woodstore, Colar).
- **Excel:** cada separador ou o livro inteiro; durante a transição, opção **«Gerar o Excel no formato
  atual»** para quem ainda trabalha no Excel e para comparar lado a lado.
- **PDF:** Por artigo (A3, com as quebras definidas), Ferragens (armazém), Orlas, Lacagem (fornecedor),
  Etiqueta da palete; cabeçalho da obra e rodapé com data/página em todos.
- **Custos (fase 7):** placas (m² × preço V3; consumo real do plano Cut-Rite), orlas (ml × preço), ferragens
  com Ref PHC (V3 → PHC → iMos). Reaproveita a Análise da Lista Material e o custo de ferragens.
- **Tempos Streamlit (fase 7):** os «Tempos por setor» que já existem passam a ser um separador.
- **Baixa de stock no PHC (futuro):** a lista fica preparada com uma tabela de **consumos por Ref PHC**
  (placas, orlas, ferragens) e estado «enviado ao PHC». O Martelo **não escreve no PHC**: a forma de lá
  chegar (ficheiro que o PHC importa, ou alguém lança) fica por decidir — pergunta 10.

### 9.1 Colagens: menu novo (pedido do Paulo, 28-11-2026)

Hoje há o `frmColar` no Excel (lista de peças e um desenho só para escolher as arestas). O menu novo é um
separador **Colagens** com três colunas (no protótipo):

- **Conjuntos a colar:** cada um com nome, o código da coluna Colar calculado na hora (ex.: `131+131_O4L_CNC`),
  nº de peças, espessura final e nº de conjuntos iguais; as peças do conjunto de baixo para cima,
  acrescentadas pelo **ID** da lista (o mesmo ID duas vezes = duas peças iguais).
- **Desenho interativo à escala:** **vista de cima** com cada peça numa cor e transparente (vê-se o que fica
  por cima de quê quando as medidas são diferentes), o **corte com +comp/+Larg** a tracejado, as **orlas que
  já vêm do iMos** (antes de colar, a tracejado colorido) e as **orlas depois de colar** (laranja, no contorno
  final, com C1/C2/L1/L2); **vista de lado** com as espessuras empilhadas (ampliadas) e a espessura total.
  Clicar numa peça no desenho escolhe-a.
- **Propriedades:** Comp, Larg, Esp e **desvio X/Y** da peça (aceitam fórmulas, botão «Centrar»); +comp e +Larg
  do conjunto (20 por defeito), nº de conjuntos, CNC antes/depois, orlas depois de colar (C1, C2, L1, L2, raio).
  Mostra o **material colado** com o alerta de propósito (`AGL_MLM_LINHO_CANCUN_38.MM`) e os avisos (famílias
  diferentes, O4L com medidas diferentes, peça que já traz orla e leva orla depois → manter ou só depois).
- **«⇩ PDF das colagens»:** uma **folha A4 por conjunto** para a fábrica: cabeçalho da obra, código grande,
  os dois desenhos, tabela das peças (medidas, corte com excedente, orlas antes de colar) e a **sequência**
  (CNC antes → colar → esquadrejar → orlar → CNC depois). «Gravar na coluna Colar» escreve o código nas peças.

Regras: as mesmas de `app/domain/codigo_colar.py` (`[CNC_]conjunto[_orlas][_CNC]`, `14+14`, `21x2`, `O4L`
quando são 2 comprimentos + 2 larguras, `OR`) e do guia PROCESSO_ESPECIAL. **Nota:** o Streamlit já tem uma
tabela `ColagensPlacas` (275 linhas: placas base MDF + HPL frente/trás, medidas, desperdício) para os planos
de colagem de HPL; a ver com o colega do Streamlit se o menu novo deve escrever/ler algo em comum (o Martelo
só lê o Streamlit).

### 9.2 Orlas: as referências PHC já existem no Streamlit (lido a 28-11-2026, só SELECT)

A base do Streamlit (`Lanca_Encanto2026`) tem um **módulo de Stock de Orlas** completo:

| Tabela | O que tem | Linhas |
|---|---|---|
| `Orlas_CompatibilidadesPlacaOrla` | **placa (família CTT) + código da orla → Ref PHC da orla**, aprovado pelo operador (ativo, quem, quando, motivo) | 927 (857 ativas, 367 placas) |
| `Orlas_MapeamentosCTT` | material + código da orla → Ref PHC por sugestão automática ou sem mapeamento | — |
| `Orlas_EscolhaReferenciaObra` | a **escolha feita numa obra** (bd_key) para material + orla → Ref PHC | 286 |
| `Orlas_Rolos` | cada rolo: Ref PHC, designação, metros iniciais/atuais, largura × espessura, estado, máquina | 2 390 |
| `Orlas_AssociacoesUso`, `Orlas_ConsumoPendente`, `Orlas_Movimentos`, `Orlas_Reservas`… | rolo em uso por obra e máquina, consumos e reservas | — |

A chave é **exatamente** o que a lista de peças tem: **Material + código da orla** (ex.:
`AGL_MLM_LINHO_CANCUN_19MM` + `PVC_1.0_LINHO` → **FO00037**). Na 1885_02: **17 pares material + orla, 7 com
Ref PHC** (Linho 16/19, Cinza L166, B3002 com Branco/Lacar), **10 sem ligação** (todos os de **Nogueira H1714**,
B3002 com Linho, B3822, Tampo PostForming) e **1 com duas referências** (B3002 + PVC_1.0_BRANCO → FO00014 ou
FO01126) que alguém tem de escolher. O separador Orlas do protótipo já mostra Ref PHC, designação do rolo,
origem da ligação, ML e stock em metros.

Proposta: ordem de procura da Ref PHC da orla = **escolha da obra** (Streamlit) → **compatibilidade aprovada**
→ **mapeamento CTT (sugestão)** → sem ligação (aviso). Isto dá o custo das orlas (Ref PHC → preço) e prepara o
consumo para o PHC. O Martelo **só lê**; criar/aprovar ligações continua no Streamlit (Stock de Orlas ›
Compatibilidade). A confirmar com o colega do Streamlit: se os metros atuais são fiáveis e se a escolha por obra
usa o mesmo `bd_key` (`2026_1885_02_01`).

---

## 10. Plano por fases

**F0, 1.ª parte FEITA (28-11-2026):** protótipo em `docs/mockups/mockup_lista_material_integrada.html` (abrir no
browser; não grava nada). Dados reais da 1885_02: as 270 linhas da LISTAGEM_CUT_RITE do Excel de ensaio, as
ferragens da `imos_LE` (61 linhas, com imagens e artigos onde entram) e 20 ferragens reais das Matérias-Primas
para o catálogo extra. Mostra: cabeçalho da obra, aviso de edição («Ver como o Pedro»), linha do tempo das 12
fases (marcar, saltar com motivo, repor), grelha tipo Excel (seleção, soma/média, fórmulas, botão direito com
copiar/inserir/eliminar/preencher/cor, filtros por coluna, pesquisar e substituir, Ctrl+Z), Orlas e Placas
calculadas, Lacagens, Por artigo com quebras manuais ou automáticas, Ferragens por tipo/artigo/fornecedor/jogo
com painel de detalhe, catálogo extra, Avisos, Opções (gaveteiros por utilizador), Exportar e Histórico.
Validar com o Paulo antes da 2.ª parte (janela de ensaio no Martelo).

**F0, 2.ª ronda do protótipo (28-11 tarde), depois de o Paulo o ver («está espetacular»):** demonstração da
reimportação sem perder o trabalho (§8.1), separador **Colagens** novo com desenho à escala e PDF (§9.1) e
separador **Orlas** com a Ref PHC e o stock do Streamlit (§9.2).

**F0, 2.ª parte FEITA (28-11-2026, à noite) — janela de ensaio DENTRO do Martelo**, com as correções do Paulo
depois de ver a 2.ª ronda. Produção › Funções › **«Lista Material Integrada (ensaio)…»**. Nesta fase grava num
ficheiro `LMI_<obra>.json` na subpasta **`Lista_Material_Integrada`** da obra (sem tabelas novas na base do
Martelo, sem mexer na Lista Material Excel). Código: `app/services/lista_material_integrada_service.py`,
`app/ui/dialogs/lista_material_integrada_dialog.py`, `app/ui/widgets/colagem_desenho.py`; testes em
`tests/test_lista_material_integrada_service.py`.

- **Reimportar sem perder o trabalho:** cada linha guarda os NCNO das peças (coluna nova **NCNO**; a leitura da
  base passou a ler `IDBGPL.NCNO`). Ao abrir, e no botão «Atualizar do iMos», faz a fusão a 3 do §8.1: o que só o
  iMos mudou entra sozinho (verde-água), o que só a lista mudou fica (amarelo), conflitos numa janela com «o meu /
  o do iMos», linhas novas a verde, linhas que saíram ficam riscadas. Antes de cada atualização a versão anterior
  vai para `_ARQUIVO`. Linhas apagadas ficam riscadas (nada se perde; «Mostrar apagadas»).
- **Só um a editar de cada vez:** trinco `LMI_<obra>.trinco`; quem abre a seguir vê o aviso e abre só para ver.
- **Colagens (correções do Paulo):** peças iguais colam por cima, alinhadas. Com medidas diferentes há uma **peça
  base** (a maior; pode mudar-se) e as outras **encostam a um comprimento (C1/C2) ou a uma largura (L1/L2)** da
  base, ou ao centro, com um **desvio** em mm; a posição sugerida é o lado com a mesma medida. O utilizador muda
  o encosto, o desvio (ou arrasta a peça no desenho) e pode rodar 90°; a posição fica gravada na lista.
  **PDF A4 ao alto com VÁRIOS conjuntos por folha** (3 em média): para cada conjunto, a tabela das peças como na
  lista (ID, descrição, material, medidas, Qt., CNC_1, CNC_2, artigo, notas; B = base), a frase para o operador
  («ID 13 (1570 x 73) encostada ao comprimento C1 da base ID 49, a 300 mm do topo L1»), o desenho à escala de cima
  e a vista de lado com as espessuras. Avisos: peça que sai fora da base, quantidades que não dão conjuntos
  inteiros, código Colar desencontrado.
- **Orlas — aviso de cor:** em ~90 % dos casos a orla é da cor do material; muitas vezes vem do iMos errada e
  ninguém a muda. O aviso compara as palavras e códigos de cor dos nomes (LINHO, CINZA, H1714, B3002…; os brancos
  B3002/B3768/B3822/W980… contam como BRANCO) e **aprende os códigos pela própria lista** (o
  `..._CINZA_CLARO_L166` ensina que L166 = CINZA). Não avisa: orlas para lacar, perfis de CNC, pares aprovados no
  Streamlit (`Orlas_CompatibilidadesPlacaOrla`), nem os que o utilizador marcar como «Esta combinação está
  certa». Na 1885_02 deu **7 combinações, 54 lados de peça** (Nogueira H1714 com PVC branco e linho; MDF branco B3002 e B3822 com PVC linho).
- **CAM (nota «CAM NAO ATRIBUIDO OU NAO CORRETO» do Excel, agora com desenho):** as peças com forma (coluna
  ISPEC 1–3) sem programa numa CNC, só na máquina Dummy, ou com arestas sem perfil de recorte / sem «Orla depois
  de CNC» aparecem nos **Avisos** e com as Notas a vermelho. Ao clicar numa, mostra a **imagem que o iMos grava
  da peça** (`<Imorder>\<obra>\PXM\<máquina>\PxmReport\...\<NCNO>_*.png`, só existe para peças com CAM) e o
  **contorno** lido do XML do iMos com as arestas a corrigir a vermelho (pelo NCNO, mesmo que o XML seja de uma
  gravação anterior). Testado na 1424_01_26_ROQUE_FILHOS (5 peças; a 1885_02 não tem peças com forma).

Ficou para as fases seguintes: Excel/Cut-Rite a partir desta lista (F6), separadores Orlas/Placas/Lacagens/Por
artigo/Ferragens (F3/F4), linha do tempo das fases, filtros por coluna e Ctrl+Z (F2), tabelas `lm_*` (F1).

**3.ª ronda (29-11-2026) — correções do Paulo depois de testar na 1885_02, dentro do Martelo.**

- **Colunas pela ordem da LISTAGEM_CUT_RITE do Excel**, com o ID em 1.º: ID, Descrição, Material, Comp, Larg,
  Qt, Veio, Orla, Cliente, Ref_Cliente, Processo, Artigo, Notas, Esp, Grafico Orlas, Orla ESQ/DIR/CIMA/BAIXO,
  CNC_1, CNC_2, Colar, +Comp, +Larg, Esp.Mat, Esp.Final, Tipo_Lacagem e, no fim, RP, ISPEC, NCNO. As que no
  Excel são fórmulas (Cliente, Ref_Cliente, Processo, Grafico Orlas, Esp.Mat, Esp.Final) ficam calculadas e
  sombreadas. **Veio em S/N** com as exceções da macro `Converter_Veio_ListaOrdenada` (Traseira, Enchimento,
  Rodape Interior; carvalho serrado M6054). As listas já gravadas passam ao formato novo sozinhas (versão 2 do
  ficheiro), sem a próxima leitura do iMos parecer mudar o veio de todas as linhas (confirmado na 1885_02:
  0 alterações).
- **Ordem das peças:** a lista da folha DEFENICOES passou para o Martelo («Ordem das peças…»: acrescentar,
  remover, subir/descer, arrastar, «Da obra…», «Repor a do Excel»). Fica nas definições do sistema (a mesma para
  todos), chave `lista_material_integrada_ordem_pecas`. Ordena como a macro: as descrições pela ordem da lista
  e, dentro de cada uma, a maior medida primeiro; as que não estão na lista vão para o fim. Maiúsculas, acentos
  e «_» não contam (a lista do Excel tinha «Painel_Canto», «Painel_canto» e «Painel Canto»). A 1.ª importação
  já vem ordenada e com os IDs por essa ordem; «Ordenar peças» renumera os IDs só se ainda não houver códigos
  Colar (que apontam para os IDs); as peças novas de uma atualização do iMos entram no sítio delas.
- **Comandos tipo Excel:** selecionar células (arrastar, Shift/Ctrl+clique) e Ctrl+C para o Excel; Ctrl+V
  (um valor vai para todas as células escolhidas; um bloco cola a partir da célula escolhida); Ctrl+X;
  Delete; Ctrl+D / Ctrl+R e «Preencher» para cima/baixo/esquerda/direita; Ctrl+Z / Ctrl+Y (50 passos);
  Ctrl+H pesquisar e substituir; filtro por coluna ao clicar no título (valores a marcar, como o Excel);
  «Filtrar por este valor»; cor de preenchimento (fica gravada); inserir linha vazia acima/abaixo ou cópia;
  copiar linhas inteiras com títulos; soma e média da seleção na linha de estado.
- **Orlas — cor pelos catálogos:** `app/domain/cores_materiais.py` (famílias de cor: BRANCO, CINZA, PRETO, BEGE,
  CASTANHO… e as madeiras CARVALHO, NOGUEIRA, WENGE…, em português, espanhol e inglês) e
  `app/domain/cores_decores_catalogo.py`, gerado por `scripts/gerar_cores_decores.py` a partir dos catálogos que
  estão no Martelo (EGGER, Innovus/Sonae, FINSA: 618 decores, 489 com cor; ex.: H1714 = Nogal Lincoln →
  NOGUEIRA, B3002 = Special White → BRANCO, L166 = Light Grey → CINZA). **A cor manda:** um par aprovado no
  Streamlit que é de outra cor avisa na mesma (B3002 branco + PVC carvalho). As sugestões («Orlas da mesma cor»)
  só mostram as orlas do Streamlit e da obra que são da cor do material; `PVC_1.0_COR` conta como «da cor».
- **Separadores novos:** Orlas (ML por material + orla, 10 % de margem, Ref PHC do Streamlit, aviso de cor;
  ainda sem a fita por espessura do ResumoOrlas), Placas (m² por material, 20 % de desperdício), Lacagens
  (peças com orla LACAR ou lacagem nas Notas, escolha do Tipo_Lacagem) e Por artigo (árvore por artigo).
  1885_02: 17 pares de orla (1 055 ML com margem), 9 materiais, 44 peças para lacar, 24 artigos.

Ficam para as próximas rondas: Ferragens (ler da base do iMos: F4), Excel/Cut-Rite a partir desta lista (F6),
PDF por artigo com quebras e PDF da lacagem, fita por espessura nas orlas, linha do tempo das fases, opções por
utilizador, tabelas `lm_*` (F1).

**4.ª ronda (29-11-2026, à noite) — correções do Paulo depois de testar a 3.ª ronda.**

- **Ordem das peças:** 1.º descrição (pela lista), 2.º material, 3.º maior Comp. As descrições fora da lista
  vão para o fim, por ordem alfabética. A lista da ordem passou para as **preferências de cada utilizador**
  (`user_prefs`, chave `lista_material_integrada`): os utilizadores normais não podem escrever nas
  `system_settings`; uma lista comum gravada pelo admin em `lista_material_integrada_ordem_pecas` serve de
  ponto de partida.
- **Peças:** «Orla» e «Grafico Orlas» escondidas por defeito (continuam na lista e no Excel, pela mesma ordem
  para o Cut-Rite); «RP» aparece como **Posicao**; **Tipo_Lacagem** escolhe-se numa lista; a célula do
  **Material fica laranja** quando a espessura no nome do material ≠ Esp do iMos (era o Esp.Mat/Esp.Final do
  Excel). **O Esc já não fecha a lista** (fecha-se no X, com «Quer gravar?»).
- **Revisor** (separador e botão «● Revisor» na barra, verde/laranja/vermelho): verifica a lista a cada
  alteração com 11 regras — medidas em falta, material em falta, espessura ≠ material (informação se tiver
  código Colar), orla de outra cor, CAM em falta, Notas com «__» por preencher, colagens com problemas, LACAR
  sem Tipo_Lacagem, peças que saíram do iMos, Veio S em material sem veio no iMos, peça maior que a placa do
  Woodstore. Duplo clique leva à célula. As regras ligam-se/desligam-se nas Preferências. 1885_02: 1 erro
  (Tampo sem CAM), 60 avisos (13 espessuras, 2 notas «Rasgo__mm», orlas de outra cor), 44 informações.
- **Placas:** imagem do material (biblioteca do iMos `I:\Library\IVIS`, pelo `MAT.RENDER_PRZ`; mesmo decor com
  outro acabamento quando não há o nome exato), tracejado do iMos (`MATCAT.HATCH` → `I:\Library\pats\*.PAT`),
  m², **dimensões da placa e nº de placas estimado** pelo Woodstore (`woodstore_service`, só SELECT; código
  igual ou o mais parecido) e o disponível. O nome da lista é o `MAT.TEXT` do iMos (o `MAT.NAME` é outro).
- **Lacagens:** coluna Notas. **Por artigo:** as colunas da LISTAGEM_por_Artigo do Excel (ID, Artigo, Descricao,
  Material, QT., COMP, LARG, Cliente, Enc_PHC, Ref_Cliente, Notas, ORLA ESQ/DIR/CIMA/BAIXO, CNC 1, CNC 2) com
  uma cor por artigo.
- **Exportar…:** escolher (memorizado por utilizador) PDF peças (A3), PDF por artigo (A3 horizontal, cores por
  artigo), PDF colagens, orlas, placas, lacagens e o **Excel** (`lista_material_integrada_export.py`): a
  LISTAGEM_CUT_RITE pela ordem exata das colunas do Excel atual (ID na coluna S, cabeçalho na linha 2) e as
  folhas LISTAGEM_por_Artigo, ResumoOrlas, MP_Placas, Lacagem. Um ficheiro que já existe vai para `_ARQUIVO`.
- **Preferências…** (só para si): margem das orlas, desperdício das placas, ordem das peças, colunas à vista,
  regras do Revisor; vão crescendo com regras novas.
- **Linha do tempo das fases** por cima da lista (12 fases do protótipo; feita / em curso / saltada com
  motivo / por fazer), gravada na lista (`fases`) e no Histórico.
- **Menu do botão direito** com ícones e as cores de preenchimento lado a lado.

Falta: Ferragens (ler do iMos, F4); Cut-Rite direto (F6); quebras de página escolhidas no PDF por artigo;
cabeçalho do fornecedor e PDF da lacagem; fita por espessura nas orlas; tabelas `lm_*` (F1).

**5.ª ronda (29/30-11-2026, de noite, sem o Paulo) — feedback da 4.ª ronda e as fases seguintes.**

- **Placas:** sem a coluna Tracejado; colunas Material | Código Woodstore | **Validação** (✔ igual / ⚠
  parecido / ✖ não existe no Woodstore) | Comprimento | Largura | Esp | … | Nº placas | Disponível (negativo a
  vermelho). Imagem: a escolhida na lista (`_IMAGENS`), a das Matérias-Primas, ou a do iMos; **passar o rato
  mostra-a em grande**; botão direito «Escolher imagem…» e «Ver no site do fabricante» (EGGER: página do decor
  pelo código; Innovus/Finsa: pesquisa). Os sites não têm um endereço direto para a imagem: o Martelo não
  descarrega nada sozinho. Regra nova do Revisor «Material fora do Woodstore». Testado com a base real: na
  1885_02, 8 materiais iguais no Woodstore e o «Tampo PostForming_30mm» não existe (erro).
- **Orlas** pelas regras do ResumoOrlas do Excel: ML × Qt + 8 % (preferência), arredondado ao metro, fita pela
  espessura da peça (≤12 → 15, ≤16 → 19, ≤19 → 22, ≤22 → 25, ≤25 → 28, ≤30 → 33…), só PVC/FOL/ABS/LASER,
  material com a espessura final quando a peça é mais grossa. **Encomenda de orlas**: uma linha por orla +
  largura de fita (somando os materiais), Ref PHC (a escolher quando o Streamlit tem várias), Stock/enc. e Obs.
  editáveis. PDF e Excel (folhas ResumoOrlas e Encomenda_Orlas).
- **Por artigo:** preferência e caixa «Ocultar peças do gaveteiro» (lista de descrições editável);
  **«Pré-visualizar e quebras…»**: as páginas do PDF A3 à direita e os artigos à esquerda (marcado = página
  nova), «Automáticas» = muda o artigo principal. As quebras ficam na lista e vão para o PDF e para o Excel.
- **Lacagens:** cabeçalho do fornecedor como a folha Lacagem do Excel (fornecedor, tipo, acabamento, cor/RAL,
  enc. fornecedor, datas, observações) e **PDF para o fornecedor** (cópia fornecedor + cópia cliente; só as
  peças com Tipo_Lacagem).
- **Ferragens** (separador novo, lido da base do iMos, só SELECT: `IDBPURCH` e `IDBSPP`): grupos Ferragens,
  Perfis e calhas (ml + cortes), Objetos comprados, Extra; quantidade, artigos (pelo `ASSOCPART` → peça),
  jogos de uniões, imagem (iMos `BITMAPS` ou Matérias-Primas) com o painel à direita; Receb/Envia e Obs.
  marcam-se na lista; «fora da lista» (cavilhas) escondidas; Ref PHC em falta ou suspeita a vermelho;
  «Acrescentar extra…» (descrição pela Ref PHC das Matérias-Primas). PDF do armazém com as listas de hoje e
  Excel 1_FERRAGENS / 2_PURCH / 3_SPP / 4_EXTRA. 1885_02: 43 ferragens, 9 perfis, 3 comprados.
- **Enviar Cut-Rite** a partir da lista: grava `Lista_Material_<obra>_INTEGRADA.xlsx` (LISTAGEM_CUT_RITE na
  ordem do Cut-Rite, com a Colar a seguir à CNC_2) e usa o envio de sempre da Produção
  (`prepare_cutrite_import(source_workbook_path=…)`); o Revisor avisa antes se houver erros. **Não testado com
  o CUT-RITE a correr** (só a leitura do Excel pelo envio, nos testes).
- **Colagens:** passos para o operador (CNC antes → colar com a espessura final → sobremedida → orla depois de
  colar → CNC depois), lados com orla depois de colar a laranja, corte com +Comp/+Larg a tracejado, vista de
  lado com todas as camadas, aviso quando faltam peças para um conjunto inteiro; **«Colar as linhas
  escolhidas…»** no botão direito das Peças (como o frmColar: quantidades, orlas depois, CNC antes/depois e a
  orla, que fica nas Notas «Orla depois de colar: …»).
- Matérias-Primas: as placas têm a orla correspondente por código de custo («ORLA PVC 0.4 BRANCO/CINZA/LINHO»),
  não pela cor, e não têm imagem: não entram nas sugestões de cor.

- 30-11 (pedido do Paulo, de manhã): no Por artigo só o **ID e o Artigo** levam a cor do artigo (ecrã, PDF e
  Excel); **larguras das colunas** arrastáveis em todas as tabelas e **memorizadas por utilizador** (preferência
  `larguras`; «Repor as larguras das colunas» nas Preferências › Colunas à vista).

Falta: catálogo de ferragens extra como vista das Matérias-Primas (hoje só pela Ref PHC); orlas depois de colar
no resumo de orlas (contar uma vez por conjunto); preços/custo (F7); tabelas `lm_*` (F1).

**7.ª ronda (30-11-2026) — pedidos do Paulo depois de testar a 5.ª/6.ª.**

- **IDs:** sempre 1, 2, 3… pela ordem das linhas ativas; inserir, apagar, recuperar, ordenar e as
  linhas novas do iMos voltam a numerar. Os códigos Colar, as posições das colagens, as cores e as
  contas seguem as suas peças (`renumerar_ids`). **Depois de «Enviar Cut-Rite» a ordem fica presa**
  (`cutrite_enviado`, 🔒 no cabeçalho): linhas novas vão para o fim com o ID seguinte, as apagadas
  não renumeram, «Ordenar» não corre; botão direito › «Desbloquear a ordem dos IDs…» só para um
  plano de corte novo. Linha inserida (cópia, ou descrição escrita numa linha nova) fora do sítio
  da lista da ordem das peças: pergunta «Reorganizar pela ordem» ou «Manter aqui».
- **Contas nas medidas:** a célula guarda a conta (`formulas`) e mostra um *f* no canto; a conta
  aparece ao passar o rato e ao editar. Listas, Excel e Cut-Rite levam só o valor; o Cut-Rite leva
  pontos em vez de vírgulas. **Artigo:** no máximo 30 caracteres (editor, Revisor «Artigo
  comprido», e ao enviar para o Cut-Rite pergunta se corta). Pesquisa com o X para limpar.
- **Colagens:** a janela «Colar» (botão direito nas Peças, ou «Editar a colagem…» no separador)
  abre com os valores de uma colagem já feita; +Comp/+Larg 20 por defeito; nº de conjuntos → a Qt
  de cada linha passa a conjuntos × peças, com a conta no *f* e a explicação; «Limpar as orlas das
  peças» (orlas preenchidas = orladas antes de colar); «Desfazer a colagem». A espessura de uma
  peça colada é a do material (19), não a do desenho: 188+188 = 38 mm e o Revisor avisa quando é
  diferente da Esp do iMos (30.2). **Orla depois de colar** entra no resumo de orlas uma vez por
  conjunto, na espessura colada (38 → fita 43) e à medida final; as orlas antes de colar usam a
  espessura do material (19 → 22). Na 1885_02: 188+188_O4L, 2 conjuntos, 9,14 ML de PVC_1.0_LINHO 43.
- **Colunas:** botão direito no título de qualquer tabela → mostrar/ocultar colunas (memorizado por
  utilizador e por tabela); o separador «Colunas à vista» das Preferências saiu (fica «Repor as
  larguras e mostrar todas as colunas»). **Por artigo:** a lista das peças a ocultar edita-se
  nas Preferências (acrescentar, da obra, editar, remover, repor).
- **Pré-visualizar e quebras:** já não dá «WinError 32» (um PDF novo de cada vez, lido para a
  memória) e o artigo escolhido fica legível. **Todos os PDFs** levam «pag: 1/3» no canto de baixo
  e o cabeçalho sem a palavra «Cliente».
- **Orlas:** encomenda editável como o Excel (qualquer célula; mudado = amarelo com o calculado na
  dica; inserir linha vazia ou cópia; remover/recuperar; repor), coluna **Notas**, **descrição da
  orla do PHC** ao lado da Ref (e nas opções da lista), preço €/ml (interno, PHC ou
  Matérias-Primas). A Ref PHC escolhida para cada orla + fita fica lembrada nas preferências.
- **Ferragens** (como o protótipo): imagem de cada ferragem — vem do `CONNDESC.PHOTO` da união,
  como a lista .rdl (46 de 49 ferragens e 11 de 12 perfis na 1885_02; o `PICTURE_1` da obra vem
  vazio); colunas Ref PHC, Descrição, **Cor** (do iMos), Qt, UN, Fornecedor, Ref Fornecedor,
  **Artigo** (só o mais representado, «+N»; duplo clique abre todos os artigos com a quantidade e
  o PDF), Cortes, **Notas**, **Preço un. / Total / Origem** (lista → Matérias-Primas → PHC →
  iMos provisório; só no ecrã: não sai no PDF nem no Excel). «Ver por» Tipo / Artigo / Fornecedor
  / Jogo de uniões. Tudo editável (duplo clique; amarelo; Repor), linhas removidas riscadas,
  botão direito como nas Peças; **+ Acrescentar**: linha livre (com imagem), do catálogo
  (Matérias-Primas e PHC, só SELECT) e **as minhas listas** de ferragens (por utilizador:
  «enviar 2 réguas extra», «tampas autocolantes»…). Receb/Envia só no PDF (em branco). PDF
  «Ferragens por artigo» no Exportar. Placas com preço €/m² (interno, Matérias-Primas).
- **Sites:** a pesquisa da EGGER não aceita o termo no endereço: abre-se
  `egger.com/pt/search/?country=PT` e o código fica copiado para colar; a Finsa abre já com a
  pesquisa (`finsa.com/pt/search?q=…`).

Falta: a Ref PHC da orla de uma colagem (fita 43) vem do par material + orla do Streamlit, sem olhar
à largura — confirmar na encomenda. As listas antigas não ficam presas: o 🔒 só entra no próximo
envio para o Cut-Rite.

**8.ª ronda (30-11-2026) — pedidos do Paulo depois de testar a 7.ª.**

- **Orlas:** coluna **Origem** na encomenda e no resumo; a orla posta **depois de colar** fica numa
  linha à parte («Colagem (190+190_O4L)», a laranja), porque a espessura final mudou (38 → fita
  43) e encomenda-se à parte (chave `orla|fita|colagem`). «ML a encomendar» e «Larg x Esp» a
  negrito, maiores e ao centro. A Ref lembrada é a da orla + fita.
- **Tipo_Lacagem:** as opções da validação do Excel (A-1 Face + Topos, B-2 Face + Topos,
  C-1 Face + Topos + 50mm Contraface, D-1 Face, E- Outro); cada utilizador muda a lista em
  Preferências › Lacagem.
- **Peças, botão direito:** «Copiar a(s) linha(s) inteira(s)» (sem títulos) e «Inserir a(s)
  linha(s) copiada(s) abaixo» (IDs renumerados; depois do Cut-Rite vão para o fim). Saiu o
  «copiar com títulos».
- **Rodapé:** Seleção · Soma · Média · Mín · Máx · Contagem em «etiquetas», em todas as tabelas
  (como a barra do Excel).
- **Linha do tempo:** Orlas e Ferragens já abrem o seu separador (a página era a divisória).
- **Pré-visualizar por artigo:** janela maximizada, páginas do tamanho da janela (ou 50–150 %),
  as **colunas à vista no separador** (o PDF sai igual), e o separador **Linhas**: a linha azul
  marca onde começa cada página (tracejada = automática, cheia = escolhida); arrasta-se como no
  Excel ou duplo clique põe/tira (`quebras_linhas`). O registo das páginas vem do reportlab
  (`registo` em `_pdf_documento`).
- **Ferragens:** coluna **Imagem** à parte da Ref PHC; preços com €; linhas de grelha;
  **perfis (SPP) com os cortes por artigo** por baixo de cada perfil (Comp x Larg x Esp do iMos;
  o artigo dos perfis vem do artigo de topo IDBGRPS.HIGHARTID, porque não estão presos a uma
  peça); Artigo e Cortes/medidas editáveis (`artigo`, `cortes_texto`); **Tab** passa à célula
  seguinte (esquerda→direita, cima→baixo); copiar linhas / inserir copiadas / eliminar as
  acrescentadas; **Ctrl+V na Imagem cola uma imagem copiada da Internet** (fica em `_IMAGENS`);
  duplo clique na Imagem escolhe o ficheiro (abre a pasta do utilizador). Imagens: também
  «<ref fornecedor inteira>.png» (porta de aro de alumínio); o PDF procura pela linha (os
  puxadores Cubic/Arpa não tinham Ref PHC e ficavam sem imagem). Comprados com as refs da união
  (CONNDESC) e Dimensões C x L x E; rodapé «H_XXX» → altura real; cor dos perfis = RENDERP.
- **Catálogo:** Enter só procura (não acrescenta).
- **As minhas listas:** janela grande, colunas que se arrastam e se escondem (botão direito no
  título, memorizado), miniatura da imagem, menu do botão direito, Ctrl+V cola imagem. Imagens
  em `pasta_imagens_lista_ferragens\<utilizador>\<lista>\` (Definições do Martelo, migração 122;
  sem a linha usa a pasta do servidor `Minhas_Imagens_Lista_Ferragens`); pode escolher imagens de
  outros utilizadores.
- **PDF do armazém por folhas:** FERRAGENS | PERFIS & CALHAS (SPP) | OBJETOS COMPRADOS | EXTRAS,
  cada folha com as suas colunas (perfis: um corte por linha com Comp, Larg x Esp e Artigo;
  comprados: Dimensões). O Excel também.
- **Etiqueta de palete** (separador novo, era a 5_ETIQUETA_PALETE): título, destaque, Nº Processo,
  Ref_Cliente, volumes, peso, 3 linhas, imagem da obra (`I:\Factory\Imorder\<obra>\<obra>.PNG`,
  ou escolhida/colada), cópias; PDF A4 no Exportar.
- **Ferramentas:** **Corretor de rasgos de gaveta** (frmCorrigirRasgo: Rasgo = Esp do fundo da
  mesma Posição + folga; Aplicar / Ignorar / esta Posição / restantes; regra «rasgo» no Revisor)
  e **Agrupar duplicados (gaveteiro)** (frmAgruparGaveteiro: descrição + material + Comp + Larg
  + CNC_1; as outras ficam riscadas, `agrupada_em`). Depois de «Atualizar do iMos» abrem sozinhos
  (desliga-se nas Preferências › Rasgos / Gaveteiro).
- **Produção:** o botão «Atualizar dados V2» saiu; no lugar dele «Lista Material Integrada» com
  ícone próprio (o serviço e a janela do V2 ficaram no código, sem uso).

Falta: o rodapé (SPP) não tem artigo na 1885_02 (o grupo dele não tem peças); confirmar.

**9.ª ronda (30-11-2026) — pedidos do Paulo depois de testar a 8.ª.**

- **Perfis (SPP): uma linha da `IDBSPP` = um perfil**, como conta a lista .rdl
  (`COUNT(IDBSPP.CONID)`). O `CNT` deixou de multiplicar: a calha inferior FLOW (GUIA_INF) vem
  com CNT 2 em cada uma das duas linhas e dava 6 calhas de 1929 em vez de 4. Só a 1885_02 tinha
  um CNT > 1 nos SPP; nas ferragens (IDBPURCH) nenhum, por isso lá ficou como estava.
- **PDF do armazém, folha dos perfis:** em cada perfil os cortes do comprimento maior para o
  menor, e a imagem em todas as linhas (cada corte vai para um artigo diferente).
- **Ordem das ferragens pelos jogos de uniões** (`ordenar_ferragens_por_conjunto`, sem IA): as
  ferragens que partilham um jogo ficam juntas, e dois jogos ligados pela mesma ferragem fazem um
  conjunto (a dobradiça entra no jogo normal e no do tic-tac → dobradiça, calço, batente, base e
  expulsador seguidos). Primeiro a peça cujo nome mais se parece com o do jogo (a dobradiça, a
  corrediça), depois as outras. Uma ferragem em mais de 3 jogos é «comum» (o copo de várias
  dobradiças): não junta conjuntos, fica no jogo onde entra mais vezes (`jogos_qt`, novo na
  leitura). Parafusos, cavilhas, buchas… num bloco «Parafusos e fixação» no fim. Os conjuntos
  ficam pelo nome da peça principal e têm fundo alternado no ecrã e no PDF (dica: o jogo).
- **Avisos › desenho da peça:** os números das arestas ficam FORA da peça (não em cima da
  linha), maiores; ponto vermelho no início do contorno (lado 1 = referência); representação da
  mesa da CNC: eixos XX/YY e os pinos de encosto (2 em XX por baixo, 1 em YY à esquerda); se o
  lado maior está em YY, avisa para rodar a peça no iMos.
- **Margens mínimas em todos os PDF da lista:** 5 mm (8 mm em baixo, onde está o «pag: 1/3»),
  títulos mais compactos; etiqueta de palete com 8 mm e imagem maior; colagens 5 mm.

Falta: confirmar no Excel/obra outras obras com CNT > 1 nos perfis; os PDF de outros menus
(orçamentos, relatórios) mantêm as margens que tinham.

**Quantidade dos artigos nas ferragens e nos perfis (30-11-2026).** O Paulo pôs na 1885_02 uma
MOB_BASE (Quantity in BOM 4) com três artigos dentro: COZ_04_LL (1), LAV_02 (2) e
MOD_INF_TANQUE_1PORTA (3). A quantidade é a `IDBINFO.BOMFACTOR` de cada artigo; o artigo de cima
vem da `IDBGRPS` (`ARTID`, senão `ASSID`). As **peças já contavam** isto (`CNT` × as quantidades
de todos os artigos acima, regra do `.cfg`): COZ_04_LL ×4, LAV_02 ×8, MOD_INF_TANQUE ×12. As
**ferragens e os perfis não**: a `IDBPURCH`/`IDBSPP` trazem uma linha por ferragem de UM artigo.
Agora `fatores_de_quantidade(dados)` dá a cada elemento o produto das quantidades acima e
`agrupar_ferragens(..., fator_de=)` multiplica (perfis: os cortes repetem-se; artigo com
quantidade 0 não entra). Na 1885_02: Tulha 1 → 8, Tanque 1 → 12, pés AXILO 111 → 195, dobradiças
121 → 160. O artigo da ferragem continua a ser o da peça a que está presa (o do próprio elemento
dava nomes que as peças não têm, ex.: «RP_K_37_T3_DUPLEX_VARAO_RP_STD»). Nota: na base o
RP_K_41_T3_DUPLEX ainda tem quantidade 1 (a qt 2 do CAD não estava gravada); com 2 as calhas FLOW
passam a 8.

**Pesquisa e filtro pelas cores (30-11-2026).** A pesquisa da barra («Pesquisar…») só filtrava as
Peças; agora procura no separador que está à frente: Ferragens (esconde as linhas sem o texto,
também procura nos cortes por baixo dos perfis, e os grupos vazios) e as tabelas dos outros
separadores; o texto do campo diz onde procura. Nas Peças, a legenda das cores passou a botões:
«editada na lista», «atualizada do iMos», «linha nova», «saiu do iMos / apagada» (liga «Mostrar
apagadas») e «texto vermelho = aviso» mostram só as linhas com essa cor; várias ligadas = uma OU
outra; junta-se à pesquisa e aos filtros das colunas; «Limpar filtros» desliga tudo. «Calculada»
não filtra (todas as linhas a têm).

**10.ª ronda (01-12-2026) — pedidos do Paulo depois de o Pedro testar.**

- **Histórico de quem altera:** a 1.ª linha passa a «Lista criada (1.ª importação…)». Ao gravar,
  `registar_alteracoes` compara com a lista como estava gravada (ao abrir / última gravação) e
  escreve «Alterações gravadas: N célula(s) nas Peças, linhas novas/eliminadas, ferragens, orlas…»
  com o nome de quem gravou (nada mudou = nada escrito; o que o Martelo escreve sozinho ao abrir,
  como a leitura das ferragens do iMos, não conta). No topo do separador: quem criou, a última
  gravação e todos os que mexeram (`autores`).
- **Atualizar do iMos** pede confirmação (havia quem carregasse a pensar que refrescava o ecrã).
- **Eliminar linhas a sério** (`eliminar_linhas`): saem da lista e os IDs voltam a 1..n (depois do
  Cut-Rite não renumera e o ID seguinte nunca repete um que já foi para lá, `proximo_id`). As que
  vieram do iMos ficam no registo `eliminadas` (chave/NCNO/assinatura) e **não voltam** na
  próxima leitura (`foi_eliminada`; contadas em `ResultadoFusao.ignoradas`); as que saíram do
  iMos e as feitas à mão não ficam no registo. O Agrupar duplicados do gaveteiro também elimina.
  Ficheiro versão 3: as linhas riscadas das listas antigas passam ao registo ao abrir. Saíram a
  caixa «Mostrar apagadas» e «Recuperar linha(s)» das Peças (Ctrl+Z continua a desfazer).
- **«Ordem das peças…»** só nas Preferências › Geral. **PDF das orlas** só com a encomenda.
- **Ferragens, botão direito:** «Copiar linha(s) inteira(s)», «Inserir linha vazia acima/abaixo»,
  «Inserir a(s) linha(s) copiada(s) abaixo». A linha acrescentada guarda `junto_de` (a chave da
  linha) e `lado`; `encostar_extras` mostra-a encostada a essa linha e no grupo dela (ecrã, PDF e
  Excel); sem linha de referência fica no grupo Extra. As copiadas encadeiam (cada uma abaixo da
  anterior) para manterem a ordem. `e_extra` (chave `extra:`) passou a dizer o que é acrescentado.
- **As minhas listas de ferragens:** colunas Cor, Comp, Larg, Esp, Material, Fornecedor, Ref
  Fornecedor, Preço, Endereço web, Origem (`CAMPOS_MINHA_LISTA`). «Procurar no PHC…» usa o
  catálogo (Matérias-Primas + ST do PHC, agora com forref, fornecedor e u_altura/u_largura/
  u_espess, os mesmos campos das Matérias-Primas); a Ref que vem do PHC/MP fica fixa
  (`ref_fixa`), a descrição muda. «Das listas dos colegas…» lê as `user_prefs` de todos (só
  leitura, `listas_ferragens_dos_colegas`) e copia as linhas marcadas. Para a obra só passam as
  colunas que a lista de ferragens tem (`extra_da_minha_lista`: medidas = Comp x Larg x Esp).

**11.ª ronda (01-12-2026) — separador «Custo da obra» (Fase 7).** Estudo, pesquisa, mockup e
15 perguntas em `LE_CLAUDE\01_MARTELO\TEMAS\03_Lista_Material_Relatorios_PDF\01_Lista_Material_Integrada\`
(`CUSTEIO_OBRA_estudo_v1_20261201.md`, `CUSTEIO_OBRA_mockup_v1_20261201.html`). O Paulo gostou do
mockup e respondeu; o separador replica-o. Motor puro em `lista_material_custo_service.py`
(testes em `tests/test_lista_material_custo_service.py`), ecrã em
`app/ui/widgets/lista_material_custo.py`, PDF/Excel em `lista_material_custo_export.py`.

- **Placas = consumo do Cut-Rite** (resposta 2): o `.ptn` de cada plano da versão
  (`<enc>_<versão>_*_<ano>_<cliente>.ptn`, pasta `pasta_dados_cut_rite`) — MAT1 campo 11 = os m² do
  «Resumo painéis» (placas usadas, com os restos que saem da obra). A divisão placas inteiras (`FM…`) /
  restos (`X…`, do Woodstore) vem do `.brd` (BRD1, pela ordem do ficheiro) e do PTN1 (nº da placa no
  `.brd` + quantas). Visto na 1958_01: 10 mm 9,61 m² (4 restos X00148161), 19 mm 16,56 m²
  (FM01536 ×3 + FM00043 ×1 + 2 restos), B3002 11,55, Valchromat 2,60 = 40,32, igual ao ecrã do
  Cut-Rite. Os restos contam (resposta 3). Sem plano: m² das peças + desperdício (Preferências,
  20 %). Preço €/m² pela regra da Análise (`resolve_price`: associação guardada, Ref/nome iMos, EGGER).
- **Orlas** (resposta 4): Ref PHC → Matérias-Primas/PHC; sem preço → **família** das
  Matérias-Primas (`ORL0001` ABS 2,0 37 €/m², `ORL0002/3` PVC 0,4/1,0 lisas 6,50/11,50, `ORL0004/5`
  madeiras 17/20) × largura da fita; 1.º a orla indicada para a placa (`coresp_orla_0_4/1_0`), depois
  pela espessura e pela cor. Fica a ocre com o aviso; o utilizador muda se quiser.
- **Ferragens** (resposta 5): o preço do separador Ferragens (`preco_ferragem`: lista → MP → PHC →
  iMos); o do iMos entra, a ocre «a confirmar». Tipo → categoria: ferragem/extra → Ferragens, SPP →
  Perfis e calhas, comprado → Comprados.
- **Lacagens** (resposta 6): m² por Tipo_Lacagem × `LACAGEM BRANCO|RAL MATE (1 FACE|2 FACES)` das
  Matérias-Primas (B-2 Face = 2 faces; cor com «RAL» e sem «branco» = RAL). A ocre, com aviso.
- **Produção** (resposta 7): «Consultar tempos Streamlit» (só SELECT, o mesmo `fetch` da Análise),
  gravado na lista (`custo.tempos`). Por setor: horas registadas por máquina; sem registo → as
  estimadas do Streamlit (a ocre); sem nada → 0 h para escrever. €/h = máquina V3 (nome no Streamlit,
  depois o setor). **Por fazer:** sugestão a partir de obras passadas (minutos por operação de
  `bd_operacoes_*_quantidade` vs histórico) — falta ver o que essas quantidades medem.
- **Preparação** (resposta 8): Desenho = tempo medido pelo Martelo no iMos (o Caderno de Encargos
  ao lado); Lista Material = tempo medido no Excel **e agora também na janela da Lista Material
  Integrada** (`tempo_programas._LISTA_INTEGRADA`); Plano de corte = `bd_corte_minutos`. €/h da
  máquina `DESENHO` «Desenho e plano de corte» (35 €/h, a dos orçamentos).
- **Margens** (resposta 9): as da Análise (0/10/15/15/10/10/12/12/10 % + coeficiente 10 %),
  mudam-se só na obra (`custo.margens`, `custo.coeficiente`). Todos veem (resposta 11).
- **Orçamento** (resposta 10): `OrcamentoVersao.preco_total` da versão ligada à Produção (senão
  `Producao.preco_total`); margem real = (preço − custo)/preço. Se o mesmo orçamento estiver noutra
  obra (1885_01 e 1885_02 → 261023), avisa que o preço é de todas juntas.
- **Edição só nesta obra:** duplo clique em Descrição/Qt/Preço (aceita contas), «Incluir», botão
  direito › Repor o calculado; linhas extra em texto livre (resposta 12). Gravado em `custo.edicoes`
  e `custo.extras`; o Histórico regista «custo da obra».
- **Fixar preços / Atualizar preços…:** fotografia em `custo.precos_fixados`; o atualizar mostra o
  fixado e o de hoje, e aplica os marcados. Sem fixar, os preços são sempre os de hoje.
- **Saídas** (resposta 13): PDF **A3 deitado** (indicadores, resumo e mini painel lado a lado, depois
  todas as linhas) e Excel (folha Linhas com Custo = Incluir × Qt × Preço; Resumo com SUMIF, margens
  e coeficiente editáveis). Na pasta da lista; o anterior vai para `_ARQUIVO`.
- **Gravação** (resposta 14, deixada a mim): no JSON da lista (`lista["custo"]`), como o resto. As
  tabelas `lm_custo_*` entram quando a lista inteira passar para a base (Fase 1 do plano), para não
  ter metade da lista na base e metade no ficheiro.
- **Acertos depois do 1.º teste do Paulo (01-12):** coluna «Descrição PHC» (só leitura) no custo;
  preços com «€» no custo, nas Ferragens e nas minhas listas (`lmi.texto_euros`: 3 casas abaixo de
  1 €). Corrigido: escrever «9,5 €» no preço de uma ferragem deixava-a sem preço, e as contas
  arredondavam o preço a 1 casa — os preços passam por `lmi.ler_numero` (aceita «€», não arredonda).
  O Paulo deixa o separador como está até o testar em obras com dados completos (a 1885_02 ainda
  tem dados por preencher).
- 1885_02 com a base real (01-12, só leitura): custo 8.352,77 €, sugerido 9.845,08 €, 21 linhas sem
  preço (4 placas sem MP, ferragens sem preço) e 26 a confirmar (orlas por família, lacagens, iMos).

Cada fase fecha com **teste na obra 1885_02_26_JF_VIVA**, guião passo a passo no doc 17 e **validação
do Paulo** antes da seguinte. O Excel atual continua a ser o caminho oficial até à Fase 6 estar validada.

| Fase | O quê | Como se testa |
|---|---|---|
| **F0 — Protótipo** | Janela de ensaio com os dados reais da 1885_02 **só em memória** (sem tabelas novas): cabeçalho, separadores, grelha, ferragens agrupadas. Antes disso, um desenho em HTML para escolher o aspeto. | O Paulo mexe e diz o que muda |
| **F1 — Dados na base + importação** | Tabelas `lm_*`, «Importar do iMos» (peças, orlas, ferragens, SPP, comprados, artigos), ecrã **só de leitura** | Comparar linha a linha com o **Excel do ensaio da base iMos** da mesma obra (`Lista_Material_<obra>_BASE.xlsm`): 270 linhas / 475 peças na LISTAGEM_CUT_RITE da 1885_02 (teste automático) |
| **F2 — Grelha tipo Excel** | Edição, botão direito, filtros, pesquisar/substituir, cores, preencher, soma, fórmulas, colar, desfazer, histórico; reimportar sem perder o trabalho | Guião com as operações do dia a dia |
| **F3 — Separadores calculados** | Orlas, Placas, Lacagens, Por artigo com quebras + PDFs | Comparar com ResumoOrlas/Lacagem/Listagem do Excel |
| **F4 — Ferragens** | Separador novo, catálogo de ferragens extra (vista das Matérias-Primas + regras), PDF do armazém | Juntar 2 extras à 1885_02 (ex.: transformador LED) |
| **F5 — Opções por utilizador** | Janela Opções com o mapa das macros (secção 7) | Dois utilizadores com opções diferentes |
| **F6 — Exportações e transição** | Cut-Rite a partir da base, Excel, PDFs; 2–3 obras em paralelo (Excel e Martelo lado a lado) | Plano Cut-Rite igual nas duas vias |
| **F7 — Custos e tempos** | Custo de placas/orlas/ferragens com Ref PHC; tempos Streamlit | Contra o orçamento da obra |
| **F8 — Stock PHC (futuro)** | Consumos por Ref PHC prontos a lançar | Depois de decidir o método com o PHC |

---

**12.ª ronda (04-12-2026) — pedidos do Paulo na obra real 1947_01_26_JF_VIVA.**

- **PDF por artigo a encher o A3:** `pdf_por_artigo` desenha cada página à medida (deixou a tabela do reportlab). A
  altura das linhas é a folha a dividir pelas linhas da página, entre 12 e 30 pt. Letras do Excel: 12, Artigo 18,
  QT./COMP/LARG 16 (QT. a negrito); numa página cheia descem o mínimo. Colunas à medida do texto; notas compridas
  em 2 linhas; nada fica cortado. As quebras escolhidas mandam; um pedaço que não cabe reparte-se por páginas
  parecidas, de preferência onde começa um artigo, sem gastar mais páginas.
- **Ferragens:** a conta da Qt (e do preço) fica em `contas`, e as cores das células em `cores_celulas`, dentro de
  `ferragens_marcas` (ou da linha acrescentada). Escolhem-se células, e não linhas inteiras. As cores das células
  não se viam (o estilo da grelha tapava-as, até o amarelo das editadas): a célula pinta agora o seu fundo.
- **Linha escolhida:** véu transparente por cima da linha das células escolhidas, nas Peças e nas Ferragens.

- **Depois do 1.º teste:** coluna «Qt: conta e iMos» nas Ferragens; Ctrl+V da textura nas Placas (`imagens_material`,
  pasta `_IMAGENS`); `TabelaRealcada`/`ArvoreRealcada` em todos os separadores, que passam a escolher células.
- **Desenho da peça ao lado das Peças:** `painel_desenho_peca.py`. Os desenhos da obra (PNG do PxmReport e contornos
  do XML) leem-se uma vez, em segundo plano, e outra vez depois de «Atualizar do iMos». Ver ou ocultar e a largura são
  preferências de cada um (`desenho_visivel`, `desenho_largura`).
- **Peças recortadas por um cut-out:** o iMos põe nas arestas o perfil `PRF_CORTE_sem_CAM`, que já dá o CAM e a orla
  depois da CNC. Passou a ser um perfil de recorte (`PERFIS_RECORTE`): a aresta não dá aviso de CAM.

- **Depois do teste de 05-12:**
  - Sai a coluna «Qt: conta e iMos» das Ferragens (fica a dica da célula e o painel da direita).
  - **CAM das máquinas:** `avisos_maquinas_cam` (base do iMos) avisa quando uma das máquinas obrigatórias
    (`MAQUINAS_CAM_OBRIGATORIAS`: E-510, ABD, CNC encosta trás, V310, H600) não tem programas, ou quando os `.mpr`
    são mais antigos do que a última gravação do desenho. Fica em `lista["avisos_maquinas"]`, numa caixa ao ler o
    iMos e no Revisor (regra `maquinas`).
  - **Fases ao enviar para o Cut-Rite:** `FasesCutriteDialog` com `fases_para_marcar_no_cutrite`; o Custo e «Fechar
    a lista» ficam para a obra arquivada.
  - **Espessuras:** diferença até 1 mm, ou até 3 mm num material revestido (folheado, HPL, sanduíche), é info.
  - **Obra arquivada:** a Produção passa o `estado` no cabeçalho. Ao abrir uma lista de obra «Arquivado» por fechar,
    `SeparadorCustoObra.rever_obra_arquivada` relê os preços, pede os tempos ao Streamlit e conta os preços mudados e
    as linhas sem preço; a fase Custo passa a «em curso». O aviso diário `VerificadorListasArquivadas` (dias úteis,
    9h00) lista as obras da pessoa nessa situação (`lista_material_arquivadas_service`). Nada é gravado sozinho.
  - **Ferramentas depois de ler o iMos:** na 1.ª importação o Corretor de rasgos e o Agrupar duplicados oferecem-se
    logo. O que se escolheu fica em `lista["ferramentas"]` (`registar_ferramenta`: rasgos ignorados, descrições
    agrupadas); nas atualizações, `reaplicar_ferramentas` repete-as sem perguntar. Uma ferramenta nova entra em
    `FERRAMENTAS` e em `reaplicar_ferramentas`.
  - **Teste na 1885 (05-12):** a lista abre em janela própria (sem pai; `ProducaoPage._listas_integradas`, uma por
    obra; fecham com o Martelo). Filtro: `tema.ESTILO_LISTAS` e clique no nome. Woodstore:
    `EscolherPlacaWoodstoreDialog` (Peças e Placas) com `placas_do_woodstore` (por código, sugestões de
    `material_candidates` primeiro), `termo_woodstore` (código da cor ou o nome sem tipo/espessura) e
    `trocar_material`. Placas › €/m²: `precos_das_placas` (a conta do Custo da obra). «Atualizar do iMos» e o
    Material escrito à mão voltam a ler os materiais (`_carregar_materiais`).

### 13.ª ronda (10-12-2026, por testar)

- **Ferragens: setas ▲ ▼** ao lado de «mostrar removidas» (e no botão direito). Movem as linhas escolhidas uma
  posição, dentro do grupo, em «Ver por: Tipo». A ordem fica em `lista["ferragens_ordem"]` (por tipo, lista de
  chaves) e aplica-se por cima da ordem automática (`aplicar_ordem_ferragens`); uma ferragem nova do iMos entra
  junto da vizinha que tinha na ordem automática. Vale para o ecrã, o PDF do armazém e o Excel. Entra no Ctrl+Z.
- **As minhas listas: pastas e subpastas.** O nome gravado de cada lista passa a ser o caminho, com «/» a separar
  (`ROUPEIROS/Portas de correr`); as listas antigas ficam na raiz sem mudar nada. Cada pasta pode ter linhas e
  subpastas. Botões Nova… / Subpasta… / Renomear… / Remover e, no botão direito, Mover para outra pasta….
- **PDF por artigo:** Descrição sempre em maiúsculas (só no PDF); ID a negrito e a 16, todas as outras colunas a 12 sem negrito (Artigo, QT., COMP e LARG
  deixaram de ser maiores), títulos a 12 negrito; linha sim, linha não a cinzento claro (`#EFEFEF`) nas colunas sem a cor
  do artigo (ID e Artigo mantêm a cor do artigo).
- **PDF do armazém:** A4 ao alto, sem a coluna UN (a unidade só aparece junto da Qt quando não é «UN»), larguras
  refeitas (200 mm úteis) e menos margem dentro das células.

### 14.ª ronda (15-12-2026, testada pelo Paulo e no GitHub)

Pedidos do Paulo depois dos testes dos colegas. Guião no doc 17.

- **Cut-Rite pela lista aberta.** A janela guarda a obra ao abrir (`ProducaoPage._contexto_cutrite_da_lista`:
  processo, pasta, Nome Enc e Nome Plano) e o `_enviar_cutrite(fonte_excel, contexto)` usa esses dados em vez da obra
  escolhida na Produção. Não deixa lançar dois envios ao mesmo tempo.
- **Preparação de Produção.** Cada validação de PDF tem `padroes_lmi` (`LMI_*_POR_ARTIGO.pdf`, `LMI_*_FERRAGENS.pdf`,
  `LMI_*_ETIQUETA_PALETE.pdf`, `LMI_*_ORLAS.pdf`). Valem os PDF da lista integrada e os do Excel antigo; havendo os
  dois, o mais recente. Um PDF da lista integrada não se compara com as datas dos Excel de origem.
- **Ícone** da janela (`icon_le.ico`) e janela com título e menu de sistema, para aparecer bem na barra de tarefas.
- **As minhas listas:** barra por cima da tabela com Subir / Descer (`_mover_varias`, uma ou várias linhas, em
  bloco) e «Lista geral…». Importar (dos colegas ou da lista geral) pergunta a pasta de destino
  (`escolher_lista_destino`; nome novo cria a pasta, «/» faz subpasta).
- **Lista dos colegas:** todas as colunas com largura livre (antes a 1.ª esticava sozinha).
- **Lista geral de ferragens** (`ListaGeralDialog`): uma só, de todos, no ficheiro
  `<pasta das imagens das listas>\_LISTA_GERAL\LISTA_GERAL_FERRAGENS.json` (as imagens ao lado, por lista). Trinco
  igual ao das listas das obras: um a editar, os outros abrem só para ver e importar. Cada gravação guarda a versão
  anterior do dia em `_ARQUIVO`. Sem tabela nova na base de dados (não precisa de migração nem de permissões).
  Botões: «Importar para a minha lista…», «Pôr as marcadas na obra», «Gravar a lista geral».
- **Cortes de perfis agrupados.** Na marca da ferragem: `cortes_comp` (`id do corte → comprimento à mão`) e
  `cortes_grupos` (`[{"membros": [ids], "comp": total à mão}]`). O id do corte é `artigo|comp|larg|esp` (valores do
  iMos). `cortes_da_ferragem` devolve os cortes soltos e os grupos (total = soma de comp × qt; Qt 1; `conta` com as
  parcelas). Um grupo desfaz-se sozinho se ficar com menos de dois cortes do iMos. Os metros do perfil acompanham
  os comprimentos mudados. Ecrã, PDF do armazém e folha `3_SPP` do Excel usam a mesma função.
- **PDF:** títulos das tabelas em maiúsculas e negrito e letra um ponto acima (Ferragens, Por artigo, Orlas).
  Orlas com ordem fixa (`COLUNAS_PDF_ORLAS`), sem Origem, «ML» em vez de «ML a encomendar». Ferragens: Qt sem
  unidade, «Enc» em vez de «Receb», Enc/Envia estreitas, linhas alternadas.
- **Orlas no ecrã:** os títulos das colunas arrastam-se; a ordem fica nas preferências (`ordem_colunas_tabelas`).

**Retoques do mesmo dia, depois do 1.º teste do Paulo (obra 1658_03):**

- **PDF Orlas:** sai também sem a «Descrição da orla (PHC)» e com as linhas mais altas (`FOLGA_LINHAS_PDF_ORLAS`;
  a secção do `_pdf_documento` aceita `folga_linhas`).
- **PDF Ferragens:** altura mínima de 10 mm por linha (`ALTURA_MINIMA_LINHA_FERRAGENS_MM`): a célula da imagem leva
  um espaço em branco quando a ferragem não tem imagem.
- **Botão «Agrupar cortes»** com o texto a preto.
- **Coluna Imagem das ferragens:** nunca abaixo de `LARGURA_MINIMA_IMAGEM` (70 px); uma largura memorizada mais
  pequena é esquecida. As larguras automáticas de `_encher_ferragens` deixaram de poder ser memorizadas.
- **Ícone na barra de tarefas:** `icones.forcar_icone_windows` dá o ícone diretamente ao Windows (janela e «classe»
  das janelas do Martelo) ao abrir e 1,5 s depois. Nos ensaios fora do Martelo o ícone aparecia sempre; no Martelo
  do Paulo aparecia o genérico e a causa não ficou provada. **Confirmado por ele a 15-12: já aparece.**
- **Altura mínima também com imagem baixa:** `_ImagemComAlturaMinima` põe a imagem numa caixa de 10 mm.
- **Separador Orlas:** botão «PDF das orlas» (`btn_pdf_orlas`), igual ao «PDF do armazém» das Ferragens.

### 15.ª ronda (19-12-2026, testada pelo Paulo e no GitHub)

Pedidos do Paulo de 19-12-2026 (obras 2069_01 e 1910_01). Guião no doc 17.

- **PDF do armazém: «Env»** em vez de «Envia», com a mesma largura do «Enc» (`VISTOS_PDF`, `LARGURAS_VISTOS` = 8 + 8
  mm; os 2,5 mm que sobraram foram para as Notas). O Excel (`1_FERRAGENS`…) mantém os títulos antigos.
- **PDF do armazém: coluna «Cortes / medidas»** nas folhas FERRAGENS e EXTRAS, só quando alguma linha dessa folha a tem
  preenchida (`medidas_ferragem`: o texto escrito à mão ou as medidas). Sem nada escrito, o PDF sai como antes.
- **Custo da obra / Placas: preço das placas sem associação.** Ordem em `precos_das_placas`: 1.º Matérias-Primas pela
  associação guardada / nome iMos / grupo EGGER (como antes); 2.º Matérias-Primas com a **descrição igual** ao nome do
  material (sem «_» nem espaços a mais: a PLC0047 tem dois espaços antes de «30MM» e por isso a 1910_01 ficava sem
  preço); 3.º pelo **código da placa no Woodstore** (`Identnummer`, `FM…`): Matérias-Primas com essa Ref PHC e, por
  fim, o **PHC** (`ST.epcusto`, senão `epvultimo`; só em `MT2`/m², só SELECT). Placa do Woodstore só «parecida» →
  origem `PHC (placa parecida)`, a confirmar. A descrição do PHC entra em `_phc` para a coluna «Descrição PHC».
- **Artigos com «Quantity in BOM» = 0** (era a pergunta da macro `modImportCSVImos_1`): ao ler o iMos, se houver peças
  com Qt 0, pergunta se entram (por defeito **não**). A resposta fica em `lista["bom_zero"]` = `{artigos, importar}` e
  só se volta a perguntar se a lista de artigos com BOM 0 mudar. Quem só vê a lista não é perguntado (ficam de fora).
  As ferragens desses artigos já não entravam (qt 0 em `agrupar_ferragens`); a pergunta diz quantas são.

### 16.ª ronda (19-12-2026, testada pelo Paulo e no GitHub): Ferragens › «Trocar por equivalente…»

Ideia do Paulo: do iMos vem, por exemplo, o canto de rodapé H120 numa cor e a obra leva outra; em vez de refazer
no iMos, escolhe-se na lista o artigo igual noutra cor. Guião no doc 17.

- **Botão direito numa ferragem › «Trocar por equivalente…»** (`EquivalentesDialog`, filha do
  `CatalogoFerragensDialog`). Procura nas Matérias-Primas e no PHC (só SELECT, artigos ativos).
- **Pesquisa por pedaços separados por «%»** (`termos_de_pesquisa`): têm de existir todos, por qualquer ordem, na
  descrição ou na Ref. No PHC compara-se sem acentos (`COLLATE Latin1_General_CI_AI`: RODAPE = RODAPÉ). Vale também
  para «Inserir do catálogo» e «Procurar no PHC…» das minhas listas. Um pedaço com espaços é uma frase.
- **Abre preenchida** com a descrição da linha sem a cor (`texto_para_equivalentes`: «Canto Rodape_Aluminio_H120» →
  `canto%rodape%h120`). Se com todos os pedaços não houver nada, tenta com os 3, 2 e 1 primeiros e diz com quais
  procurou (ex.: a descrição do iMos tem «Solft» e o PHC «SOFT»).
- **Ordem: do mais parecido para o menos** (`semelhanca_ferragens`): palavras comuns sem contar a cor, medidas a
  pesar o dobro, palavras a mais a descontar («SEM ALUMINIO» conta como uma palavra só e desconta a dobrar), mesmo
  fornecedor e mesma ref do fornecedor a ajudar. Colunas: Parecido, Origem, Ref PHC, Descrição, Cor (a que a
  descrição diz), UN, Fornecedor, Preço. A Ref que a linha já tem aparece a cinzento («atual»).
- **A troca** (`trocar_ferragem`; decisão do Paulo): a linha antiga fica **riscada** (`removida` + `trocada_por`;
  vê-se em «mostrar removidas») e a nova entra **no lugar dela**, como linha acrescentada (verde), com a mesma
  quantidade (pode mudar-se na janela), artigo, artigos onde entra, jogos, cortes e notas. Guarda em `trocada_de`
  o que estava, quem trocou e quando (dica na Descrição, painel do lado e Histórico: «ferragem trocada: A → B»).
  O preço segue a Ref nova (Matérias-Primas → PHC); o provisório do iMos não passa.
- **A imagem da linha antiga continua** na nova (pedido do Paulo depois do 1.º teste: mesmo com a cor errada, é
  melhor uma imagem do que só texto): passam `imagem`, `imagem_lista` e a «<ref do fornecedor>.png» da antiga. Se
  as Matérias-Primas tiverem imagem do artigo novo, é essa que se vê.
- **Para a nova ficar no sítio**, `ferragens_da_lista` passou a manter as linhas riscadas que têm outra encostada
  até ao fim da ordenação (antes, uma linha inserida abaixo de outra ia para o grupo Extra quando essa era removida).
- **Avisos**: unidade diferente (ex.: PHC em PAR, linha em UN) e artigo sem preço, na janela; depois de «Atualizar
  do iMos», a linha trocada avisa se a original mudou de quantidade ou deixou de vir do iMos (não acompanha sozinha).
- **Desfazer**: Ctrl+Z, ou botão direito na linha nova › «Desfazer a troca». Eliminar a linha nova também desfaz a
  troca (senão a ferragem deixava de ir para o armazém).
- **Equivalências para todos** (decisão do Paulo): cada troca fica em `_LISTA_GERAL\EQUIVALENCIAS_FERRAGENS.json`,
  na pasta das imagens das listas (ao lado da lista geral; sem tabela nova). Da vez seguinte, a qualquer colega, os
  artigos já escolhidos para essa ferragem aparecem no cimo, com ★ (também por intermédio: A↔B e B↔C).
- **Visto no PHC a 19-12 (só SELECT):** `forref` vazio e família única «FERRAGENS» em todos os artigos vistos, por
  isso só a descrição serve para encontrar equivalentes. O `FF04035` da 1885_02 vem do iMos como «Canto
  Rodape_Aluminio_H120» mas no PHC é «CANTO RODAPE 90º BRANCO H120» (o de alumínio H120 é o `FF00625`); nas
  Matérias-Primas há um `FF004035` com um zero a mais. Rever as descrições do PHC fica para mais tarde (o Paulo).

## 11. Perguntas ao Paulo

**1.ª ronda — RESPONDIDA pelo Paulo a 28-11-2026:**

| # | Pergunta | Resposta |
|---|---|---|
| 1 | Catálogo de ferragens extra | **Nas Matérias-Primas que já existem** (a Produção mostra só as ferragens/acessórios); um preço só para orçamentos e produção |
| 2 | Reimportar do iMos depois de editar | **Manter as edições à mão e mostrar os conflitos** para decidir |
| 3 | Ferragens | **Um só separador com grupos**; o **PDF do armazém continua em 3 listas** como hoje |
| 4 | Quem faz as listas / opções que variam | **Paulo, Pedro e outros colegas do desenho**; a opção que muda de pessoa para pessoa é **agrupar gaveteiros** (as outras ficam iguais para todos, por defeito) |
| 5 | Transição | **Sim: o Martelo gera também o Excel no formato atual** enquanto se testa em paralelo |

Consequências no plano: o catálogo extra é uma vista das `def_materias_primas` (colunas novas por migração,
não tabela nova); a reimportação com fusão entra na **F2**; a F6 inclui «Gerar o Excel no formato atual»;
na F5 a única opção por utilizador obrigatória é o agrupamento dos gaveteiros (as outras podem ficar para
todos, e passam a pessoais se alguém pedir).

**Pergunta nova (28-11, depois de ele fixar a referência):**
6. ~~Correr o ensaio na 1885_02~~ — **respondida (28-11): sim, feito**; o Excel de ensaio da 1885_02 é a referência.

**2.ª ronda — respostas do Paulo a 28-11-2026:**

| # | Pergunta | Resposta | No plano |
|---|---|---|---|
| 7 | Macros Biesse e RELATORIO | **As macros BIESSE já não fazem sentido.** Há outras macros do Excel que já não são válidas, mas não se sabe quais | Biesse fica fora. Cada macro do mapa (secção 7) é confirmada com o Paulo na fase em que entra; o que ninguém usar não passa para o Martelo |
| 8 | Campos da Lacagem | (fica para a F3) | — |
| 9 | Duas pessoas na mesma lista | **Podem ser 2 ou mais a usar a mesma lista**, mas o utilizador tem de ser **avisado** para não estarem dois a editar ao mesmo tempo nem haver problemas de registo na base | Bloqueio de edição: o 1.º a editar fica com a lista; os outros abrem para **ler**, veem «Em edição por Pedro desde 10:42» e podem pedir para editar. Ao gravar, o Martelo confirma que ninguém gravou entretanto (versão da linha). O bloqueio cai sozinho se a pessoa fechar o Martelo ou ficar parada muito tempo. Entra na F2 |
| 10 | «Material» de uma ferragem | Alguns tipos de ferragem têm uma **categoria de material**: madeira, ferro, alumínio, inox, plástico | Coluna «Material» (lista fechada, opcional) no catálogo |
| 11 | Consumo no PHC | **Ainda não entra.** Está pensado um **separador com os dados preparados** para depois integrar no PHC (a estudar) | F8: separador «Para o PHC» com os consumos por Ref PHC; o método de integração estuda-se à parte. O Martelo continua só a ler o PHC |
| 12 | Receb/Envia | Não percebeu a pergunta | Explicação abaixo |

**Receb / Envia:** são as duas últimas colunas do separador `1_FERRAGENS` de hoje. Vêm vazias da lista do
iMos e continuavam vazias nas obras 1610 e 1885_02. Parecem servir para alguém marcar à mão, no papel
impresso, a ferragem **recebida** no armazém e a **enviada** para a obra ou montagem. Proposta: o PDF do
armazém continua a ter as duas colunas em branco para marcar à caneta, e no Martelo não se faz nada por
agora (pode vir a ser um visto com nome e data, se o armazém pedir).
