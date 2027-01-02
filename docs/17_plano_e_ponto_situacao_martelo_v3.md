# Martelo V3 — plano e ponto de situação

Última atualização: 11 de julho de 2026

Este documento é a memória permanente da evolução funcional e técnica do
Martelo V3. Deve ser consultado no início de cada nova fase e atualizado no fim
de cada alteração validada pelo utilizador.

## Regras de trabalho

- Desenvolver por fases pequenas e verificáveis.
- No fim de cada alteração, fornecer instruções de teste local.
- Só considerar uma fase validada depois do retorno do utilizador.
- Executar testes focados e a bateria completa antes do commit.
- Criar um commit por marco funcional coerente.
- Não propagar alterações do catálogo para peças já inseridas no orçamento.
- Uma peça do orçamento fica congelada até atualização explícita através de
  **Atualizar peça da biblioteca**.
- As correções automáticas da auditoria exigem descrição, supervisão e
  confirmação do utilizador.

## Decisões funcionais confirmadas

1. Peças inseridas no orçamento ficam congeladas até atualização explícita.
2. Alterações do catálogo não se propagam automaticamente.
3. Regra inicial de uniões por topo: mínimo 2 e intervalos de 128 mm.
4. Aos 100 mm, o resultado é 2.
5. O custo direto CNC é configurado na operação, com máquina associada.
6. O setup é separado e não é multiplicado pelo número de furos/uniões.
7. ValueSet usa ações explícitas por operação: ADICIONAR ou SUBSTITUIR.
8. Módulos guardam referências e desvios, não filhos derivados.
9. Peças compostas são substituídas na interface pelo conceito único de
   peça/conjunto.
10. Conjuntos virtuais continuam identificados internamente.
11. Regras técnicas, incluindo quantidades por topo, são editáveis nas
    Configurações e usadas como valores predefinidos.

## Fases concluídas e validadas

### Proteção de entradas e fórmulas de custeio

- Validação dos campos de dimensões e fórmulas.
- Suporte controlado das variáveis `H`, `HM`, `P` e `PM` combinadas com números.
- Rejeição de letras, expressões e valores que possam comprometer o cálculo.
- Mensagens de validação apresentadas ao utilizador.

### Peças, associados e regras de quantidade

- Associados ligados à biblioteca de peças.
- Quantidade fixa ou calculada por regra.
- Zona de aplicação, dimensão de referência e número de topos.
- Aplicação **Quantidade por topo**.
- Regra `UNIAO_TOPOS_128`, equivalente a
  `MAX(2, CEIL(MEDIDA_TOPO / 128))`.
- Teste validado: medida do topo 600 mm, 5 uniões por topo e 10 para dois
  topos.

### Operações das peças e ValueSets

- Operações de peças associadas entram no custeio.
- Operações específicas de variantes ValueSet suportam ADICIONAR e SUBSTITUIR.
- A utilidade e os efeitos de ADICIONAR/SUBSTITUIR devem voltar a ser explicados
  numa fase futura com casos práticos completos.
- Botão **Atualizar peça da biblioteca** validado localmente.

### Auditoria do Catálogo

- Auditoria apenas de leitura para peças, associados, operações, máquinas,
  regras, ValueSets e módulos.
- Navegação direta para a configuração que origina a ocorrência.
- Correções supervisionadas apenas quando são seguras e explícitas.
- Estado das ações colocado abaixo dos botões e antes dos totais.
- Deteção, entre outros casos, de operações inativas, operações duplicadas,
  códigos de orla incompatíveis, referências desatualizadas, regras sem uso e
  substituições ValueSet.

### Prioridade ValueSet nos associados

- Cada associado pode escolher a prioridade ValueSet pretendida.
- A resolução é exata para prioridades superiores a 1, sem fallback silencioso.
- Se a prioridade não estiver configurada, `Mat. default` fica vazio e é criada
  uma observação de produção.
- Cenários positivos e negativos validados pelo utilizador.

Commit principal: `9896d60 Resolver associados pela prioridade ValueSet`.

### Piloto de uniões nos topos

Configuração piloto validada na peça `PRATELEIRA FIXA 2000`:

- associado `SISTEMAS_UNIAO`, prioridade 1: cavilha `FER0145`, 8 × 35;
- associado `SISTEMAS_UNIAO`, prioridade 2: parafuso `FER0146`, 3,5 × 50;
- ambos usam `UNIAO_TOPOS_128`, dois topos e quantidade por topo;
- para largura 600 mm, cada ferragem recebe quantidade 10;
- cavilha usa a operação/máquina `CNC_ABD`;
- parafuso usa a operação/máquina `CNC_VERTICAL`;
- tempo variável é multiplicado pelas uniões e o setup é aplicado uma vez.

Foi acrescentado ao Resumo de Consumos o quadro
**Operações efetivas por máquina**, apresentando operação, máquina, quantidade,
setup, tempo CNC, outros tempos e custo de produção. O utilizador confirmou que
o resultado aparece organizado e separado.

A Auditoria passou a detetar:

- prioridades repetidas nos associados;
- prioridades repetidas na chave ValueSet de união;
- prioridade de união inválida;
- união sem CNC ativo;
- CNC de união sem tempo unitário positivo.

O teste negativo com duas prioridades iguais a 1 foi validado: a Auditoria
identificou corretamente a ocorrência. Com a configuração correta não aparecem
ocorrências `UNIAO_*`.

Validação automática deste marco: `1904 passed`.

Commit: `f567817 Auditar e detalhar piloto de unioes`.

## Estado atual

- Branch de desenvolvimento: `codex/pecas-associados`.
- O piloto completo de prateleira fixa, cavilha, parafuso, operações CNC,
  relatórios e auditoria está validado.
- A base funcional está preparada para generalizar as uniões a outras peças.
- Não existem alterações de esquema pendentes nesta fase.

### Generalização controlada — proteção contra CNC duplicado

Implementação concluída e a aguardar validação local do utilizador:

- inventário confirmado das famílias estruturais atuais do catálogo;
- no Martelo, a peça horizontal inferior chama-se `Fundo`; não existe uma
  família autónoma `Base`;
- nomes e aplicações diferentes podem derivar da mesma origem estrutural
  horizontal ou vertical, alterando materiais, orlas, uniões e operações;
- a `DIVISORIA_2000` foi configurada pelo utilizador com cavilha de prioridade 1,
  `UNIAO_TOPOS_128`, dois topos e quantidade por topo, sem parafuso;
- o CNC direto da divisória foi desativado pelo utilizador, ficando a maquinação
  da união na origem associada;
- a Auditoria distingue agora CNC diferentes na peça e no associado, que geram
  aviso para confirmação, da mesma operação CNC repetida nas duas origens, que
  gera o erro `CNC_DUPLICADO_PECA_ASSOCIADO`;
- a proteção não remove operações automaticamente, porque duas maquinações
  distintas podem ser fisicamente necessárias.

Testes automáticos:

- testes focados: `231 passed`;
- bateria completa: `1905 passed`;
- tabela de `UNIAO_TOPOS_128` cobre explicitamente 100, 128, 600 e 601 mm;
- auditoria da base atual: 0 ocorrências `CNC_DUPLICADO_PECA_ASSOCIADO` e 0
  ocorrências `UNIAO_*` na configuração atual da divisória.

Validação local pedida:

1. executar a Auditoria do Catálogo com a divisória corretamente configurada;
2. confirmar que não aparece `CNC_DUPLICADO_PECA_ASSOCIADO`;
3. ativar temporariamente na divisória a mesma CNC usada pela cavilha;
4. confirmar que a Auditoria apresenta o novo erro de duplicação;
5. voltar a desativar a CNC direta e confirmar que o erro desaparece.

Validação do utilizador: concluída. O utilizador confirmou na Auditoria do
Catálogo que `CNC_DUPLICADO_PECA_ASSOCIADO` deixou de aparecer com a origem CNC
corretamente configurada.

Commit: `909bd79 Proteger contra CNC duplicado nas unioes`.

Próximo passo recomendado: rever e normalizar as peças estruturais de
`def_pecas` antes de criar um módulo de teste tipo caixote. Esse módulo deverá
incluir, de forma progressiva, teto, fundo, prateleira fixa, prateleira amovível,
laterais ou divisória, costa e porta, herdando materiais e regras do ValueSet do
item onde for inserido.

### Normalização da origem estrutural das peças

Implementação concluída e a aguardar validação local do utilizador:

- analisada a organização de peças do Martelo V2/iMos fornecida pelo
  utilizador;
- confirmado que a origem estrutural deve sobreviver a nomes e aplicações
  diferentes: por exemplo, um teto, tampo de acabamento ou tampo de secretária
  podem partir de uma origem horizontal comum e depois divergir em material,
  orlas, uniões e operações;
- o campo técnico existente `funcao` passou a ser apresentado nos formulários
  como **Origem estrutural**, sem alteração de esquema;
- foram criadas opções controladas para teto, fundo, prateleira fixa,
  prateleira amovível, lateral, divisória, costa, portas, gaveta, remate,
  ferragem, acessório e serviço;
- o campo continua editável, permitindo origens novas sem bloquear casos que
  ainda não existam na lista;
- o grupo passou igualmente a apresentar as famílias mais comuns, mantendo a
  possibilidade de texto livre;
- valores antigos ou personalizados continuam preservados ao editar;
- nenhuma das 63 peças atuais foi alterada automaticamente.

Testes automáticos:

- testes focados: `48 passed`;
- bateria completa: `1909 passed`.

Validação local pedida:

1. abrir uma peça existente em modo de edição;
2. confirmar o campo **Origem estrutural** e a lista de famílias;
3. escolher uma origem e confirmar que o grupo continua independente;
4. testar uma origem escrita manualmente e confirmar que é preservada;
5. cancelar sem guardar numa peça produtiva;
6. criar ou usar uma peça de teste, guardar e reabrir para confirmar a origem.

Validação do utilizador: concluída. O utilizador confirmou o novo campo e
preencheu origem estrutural/orientação em várias peças `def_pecas`.

Commit: `12a5e09 Normalizar origem estrutural das pecas`.

Próximo passo recomendado: depois desta validação, preencher
progressivamente origem e orientação nas peças que entrarão no primeiro
módulo caixote, sem fazer uma migração automática do catálogo completo.

### Piloto de módulo paramétrico — caixote simples

Configuração criada na base de testes e a aguardar validação local do
utilizador:

- confirmado como fluxo principal: preparar linhas e fórmulas no custeio,
  selecionar as linhas, usar **Guardar como Módulo** e gerir nome, categoria,
  âmbito e imagem na Biblioteca de Módulos;
- não foi criado um mecanismo alternativo de módulos;
- criado o módulo global `PILOTO_CAIXOTE_SIMPLES`, separado do módulo antigo
  `1_MOD_2_PORTAS`;
- o piloto guarda apenas referências `def_pecas`, fórmulas, quantidades, chaves
  ValueSet e códigos de orla; não guarda materiais, preços nem dimensões reais;
- linhas: divisão paramétrica, duas laterais, teto, fundo, prateleira fixa,
  prateleira amovível, costa e porta;
- fórmulas iniciais: laterais `HM × PM`; horizontais entre laterais
  `LM-38 × PM`; prateleira amovível `LM-40 × PM-20`; costa `HM × LM`;
  porta `HM-4 × LM-4`;
- espessuras piloto: 19 mm nas peças principais e 10 mm na costa;
- as fórmulas são hipóteses iniciais editáveis e precisam de validação
  dimensional/industrial pelo utilizador;
- a imagem fica por associar na Biblioteca de Módulos.

Validação técnica:

- para `H=2000`, `L=600`, `P=500`, as fórmulas resolvem para laterais
  `2000 × 500`, horizontais `562 × 500`, prateleira amovível `560 × 480`,
  costa `2000 × 600` e porta `1996 × 596`;
- Auditoria do Catálogo: nenhuma ocorrência associada ao novo módulo;
- testes focados de módulos/auditoria: `36 passed`;
- bateria completa: `1909 passed`.

Validação local pedida:

1. abrir um item de teste com dimensões conhecidas;
2. importar `PILOTO_CAIXOTE_SIMPLES`;
3. executar **Atualizar** no custeio;
4. confirmar quantidades, dimensões, materiais ValueSet, orlas e associados;
5. confirmar especialmente se teto/fundo/prateleira ficam entre laterais e se
   as folgas de prateleira amovível e porta são adequadas;
6. verificar que cavilhas/CNC não aparecem duplicados;
7. associar uma imagem apenas depois de validar a estrutura.

Validação do utilizador: concluída com correções. O utilizador confirmou que o
piloto inicial não continha as peças compostas/associados pretendidos, recriou
um novo módulo pelo fluxo normal do custeio e validou gravar/importar com os
dados corrigidos.

Commit de registo: `Registar piloto de modulo caixote simples`.

Próximo passo recomendado: ajustar as fórmulas e as peças do piloto com base
no teste local; depois recriar/substituir o módulo pelo fluxo normal a partir do
custeio, consolidando-o como primeiro módulo produtivo.

### Prioridade ValueSet preservada nos módulos

Implementação concluída e a aguardar validação local do utilizador:

- acrescentada `prioridade_valueset` às linhas guardadas dos módulos;
- ao guardar/substituir um módulo a partir do custeio, a prioridade é obtida da
  opção `Mat. default` selecionada na chave ValueSet do item;
- nos filhos associados é preservado o snapshot
  `associado_valueset_prioridade`;
- o módulo continua sem guardar matéria-prima, referência ou preço concretos;
- ao importar, a prioridade é resolvida exatamente contra o ValueSet do item
  de destino;
- se a prioridade não existir, não existe fallback para outra opção:
  `Mat. default` e material ficam vazios e é criada uma observação/aviso;
- linhas de módulos antigos mantêm prioridade vazia e o comportamento anterior;
  ganham prioridade explícita quando o módulo é substituído a partir de um
  custeio atualizado;
- a Biblioteca de Módulos e o preview de importação mostram a nova coluna
  **Prioridade**;
- migração aplicada: `20260717_56`.

Testes automáticos:

- prioridade 2 é gravada a partir da opção selecionada;
- prioridade 2 é resolvida na importação mesmo existindo prioridade 1;
- prioridade inexistente deixa material vazio e produz aviso, sem fallback;
- testes focados: `44 passed`;
- bateria completa: `1912 passed`.

Validação local pedida:

1. num item de teste, escolher opções com prioridades diferentes para materiais
   e ferragens, por exemplo pés Axilo/prioridade 1 e Boné/prioridade 2;
2. selecionar as linhas e substituir/gravar um módulo;
3. abrir **Biblioteca de Módulos → Ver linhas** e confirmar as prioridades;
4. importar o módulo num item cujo ValueSet contenha essas prioridades;
5. confirmar que `Mat. default` resolve as opções da prioridade guardada;
6. remover temporariamente uma prioridade do ValueSet do item de destino e
   importar novamente;
7. confirmar material vazio e aviso de produção, sem seleção silenciosa de
   outra prioridade.

Validação do utilizador: falhou no primeiro teste. O utilizador confirmou que,
apesar de escolher materiais/ferragens diferentes, os módulos eram sempre
gravados e importados com prioridade 1. Foi identificado que o custeio não
guardava a prioridade aplicada e que o snapshot original do associado tinha
precedência sobre a escolha atual em `Mat. default`.

Commit: `Preservar prioridade ValueSet nos modulos`.

Próximo passo recomendado: depois desta validação, modelar fórmulas dimensionais
predefinidas nas `def_pecas` e a herança explícita de dimensões do cabeçalho de
peça/conjunto para os seus filhos.

### Correção da prioridade explícita no custeio

Implementação concluída e a aguardar nova validação local:

- acrescentada `valueset_prioridade` às linhas do custeio;
- criada a coluna visível **Prioridade** junto de Chave ValueSet/Mat. default;
- a lista `Mat. default` mostra também a prioridade de cada opção;
- selecionar uma opção ValueSet grava material e prioridade na mesma operação;
- materiais escolhidos diretamente fora do ValueSet ficam com prioridade vazia;
- ao guardar um módulo, a precedência é agora:
  1. prioridade explícita da linha do custeio;
  2. prioridade correspondente ao `Mat. default` atual;
  3. prioridade histórica do associado, apenas como compatibilidade;
- uma escolha manual de prioridade 2 já não é substituída pelo snapshot de
  prioridade 1 com que o associado foi originalmente criado;
- migração aplicada: `20260718_57`.

Testes automáticos:

- escolha no dropdown grava `valueset_prioridade=2`;
- linha antiga com associado/prioridade 1 e `Mat. default` de prioridade 2
  grava o módulo com prioridade 2;
- testes focados: `298 passed`;
- bateria completa: `1912 passed`.

Validação local pedida:

1. reiniciar a aplicação e confirmar a coluna **Prioridade** no custeio;
2. escolher uma opção de prioridade 2 em `Mat. default`;
3. confirmar que a coluna muda imediatamente para 2 depois da atualização;
4. substituir o módulo a partir dessas linhas;
5. confirmar prioridade 2 em **Biblioteca de Módulos → Ver linhas**;
6. importar noutro item e confirmar prioridade/material 2;
7. testar uma prioridade inexistente e confirmar material vazio mais aviso.

Validação do utilizador: concluída. O utilizador confirmou que a prioridade
passou a ser gravada no custeio, preservada no módulo e aplicada corretamente
na importação.

Commit: `b0d3cbc Corrigir prioridade explicita no custeio`.

### Simplificação visual do material predefinido

Implementação concluída e a aguardar validação local:

- o dropdown `Mat. default` deixou de repetir código interno da opção,
  prioridade e referência LE;
- o texto visível passa a usar apenas `chave · descrição útil · preço líquido`;
- exemplo: `MATERIAL_COSTAS · AGL MLM LINHO CANCUN 12G 10MM · preço líquido
  12,35 €`;
- quando não existe descrição, é usado o código/nome da opção como fallback;
- a coluna **Prioridade** continua existente e persistida, mas passa a estar
  oculta por predefinição para novos estados de visualização;
- **Chave ValueSet**, código e descrição técnica continuam igualmente
  disponíveis no menu de colunas;
- ocultar colunas altera apenas a apresentação, nunca os dados ou a lógica dos
  módulos.

Testes automáticos:

- testes focados de interface/colunas: `64 passed`;
- bateria completa: `1913 passed`.

Validação local pedida:

1. reiniciar a aplicação e abrir o custeio;
2. confirmar o novo texto conciso em `Mat. default`;
3. confirmar a presença do preço líquido;
4. clicar com o botão direito no cabeçalho e usar **Repor padrão** se a coluna
   Prioridade continuar visível devido a uma preferência anteriormente guardada;
5. confirmar que Prioridade pode voltar a ser mostrada pelo mesmo menu;
6. alterar `Mat. default` e confirmar que prioridade/módulo continuam corretos.

Validação do utilizador: concluída. O utilizador confirmou que a apresentação
ficou mais clara e compacta, mantendo materiais e prioridades corretos.

Commit: `f552730 Simplificar material predefinido no custeio`.

### Abreviatura final do preço no material predefinido

- substituído o texto `preço líquido` por `Pliq` no dropdown `Mat. default`;
- formato final: `chave · descrição útil · Pliq valor`;
- alteração exclusivamente visual, sem impacto nos dados, prioridades ou
  cálculos.

Validação do utilizador: concluída (11 de julho de 2026).

Próximo passo: iniciar numa nova tarefa a fase de fórmulas dimensionais
predefinidas nas `def_pecas` e dimensões no cabeçalho de peça/conjunto, com
regras explícitas para preencher automaticamente os filhos de portas, gavetas
e outros conjuntos.

### Fórmulas dimensionais predefinidas — Fase A: modelo e configuração

Implementação concluída e a aguardar validação local do utilizador:

- acrescentadas às `def_pecas` as fórmulas opcionais `formula_comp`,
  `formula_larg` e `formula_esp`, destinadas às dimensões predefinidas do
  cabeçalho de peça/conjunto;
- acrescentadas às associações `DefPecaComponente` as transformações opcionais
  `formula_comp`, `formula_larg` e `formula_esp` de pai para filho;
- mantidas separadas as variáveis globais `H/L/P`, as variáveis da divisão
  ativa `HM/LM/PM` e as novas variáveis explícitas do pai imediato
  `PAI_COMP/PAI_LARG/PAI_ESP`;
- fórmulas de cabeçalho aceitam apenas `H/L/P` e `HM/LM/PM`; transformações de
  associados aceitam também `PAI_COMP/PAI_LARG/PAI_ESP`;
- validação usa a mesma gramática segura de medidas: números, variáveis
  permitidas, `+`, `-`, `*`, `/` e parênteses, sem `eval`;
- o separador **Regras** da definição de peça deixou de ser um placeholder e
  permite guardar as três fórmulas do cabeçalho, consultar as transformações
  dos associados e abrir a edição do associado por duplo clique;
- a duplicação/**Gravar como** preserva as fórmulas da peça e as transformações
  dos associados;
- editar os dados gerais de uma peça preserva as fórmulas geridas no separador
  **Regras**;
- migração criada: `20260719_58`;
- nenhum registo do catálogo foi preenchido automaticamente;
- nesta Fase A as fórmulas são apenas configuradas e persistidas: ainda não são
  aplicadas às linhas do custeio, aos módulos ou à atualização da biblioteca.

Testes automáticos:

- testes focados de modelos, repositórios, serviços, validação e interface:
  `90 passed`;
- bateria completa: `1921 passed`.

Validação local pedida:

1. reiniciar a aplicação para aplicar a migração `20260719_58`;
2. abrir uma peça/conjunto de teste e entrar no separador **Regras**;
3. guardar no cabeçalho, por exemplo, Comp `HM`, Larg `LM/2` e Esp vazio;
4. sair e voltar a abrir a definição, confirmando que as fórmulas persistem;
5. no mesmo separador, fazer duplo clique num associado e guardar, por exemplo,
   Comp `PAI_COMP-4`, Larg `PAI_LARG-4` e Esp `19`;
6. confirmar que as transformações aparecem na tabela do separador **Regras**;
7. tentar guardar `PAI_COMP` numa fórmula do cabeçalho e confirmar a rejeição;
8. tentar guardar uma variável desconhecida num associado e confirmar a
   rejeição;
9. editar apenas os **Dados Gerais** da peça e confirmar que as fórmulas não são
   apagadas;
10. confirmar que nenhuma linha de custeio existente ou nova mudou ainda as
    dimensões automaticamente nesta fase.

Validação do utilizador: concluída. No primeiro arranque, `def_pecas` ficou vazio
porque a base ainda estava em `20260718_57`; confirmou-se que reiniciar a
aplicação não executa migrações automaticamente. Depois de aplicar manualmente
`alembic upgrade head`, a base passou para `20260719_58`, as 63 peças voltaram a
ser apresentadas e o utilizador guardou fórmulas dimensionais no piloto de
porta.

Commit: `Configurar formulas dimensionais nas definicoes`.

Próximo passo recomendado: depois da validação local desta configuração,
implementar a Fase B, aplicando as fórmulas aos cabeçalhos e as transformações
`PAI_*` aos filhos no custeio, incluindo conjuntos aninhados e preservação das
edições locais.

### Fórmulas dimensionais predefinidas — Fase B: aplicação no custeio

Implementação concluída e a aguardar validação local do utilizador:

- novas peças simples recebem `formula_comp`, `formula_larg` e `formula_esp` da
  respetiva `DefPeca` como fórmulas editáveis da linha de custeio;
- novos cabeçalhos de peça/conjunto recebem as fórmulas dimensionais
  configuradas na `DefPeca` quando existirem;
- cada filho recebe, com precedência, as fórmulas configuradas na associação
  `DefPecaComponente`, preservando-as como texto editável na linha;
- filhos podem continuar a usar diretamente `H/L/P` ou `HM/LM/PM`, como no
  piloto `PORTA_SIMPLES+DOBRADICA`, onde o filho `PORTA_SIMPLES` foi configurado
  com Comp `HM` e Larg `LM`;
- `PAI_COMP`, `PAI_LARG` e `PAI_ESP` resolvem sempre as dimensões reais do pai
  imediato, permitindo transformações explícitas e conjuntos aninhados;
- o recálculo segue a ordem estrutural, calculando primeiro o pai e depois os
  filhos, sem reutilizar dimensões de um irmão ou de outro conjunto;
- a validação anterior ao custeio passou também a validar cabeçalhos compostos
  dimensionados e fórmulas `PAI_*`;
- se a fórmula de espessura da peça estiver vazia, mantém-se o comportamento
  anterior de obter Esp a partir do material ValueSet; uma fórmula explícita de
  Esp tem precedência;
- as fórmulas ficam congeladas nas linhas criadas: alterações posteriores no
  catálogo não se propagam automaticamente;
- **Atualizar peça da biblioteca** preserva as dimensões/fórmulas editadas da
  raiz e reconstrói os filhos com as transformações atuais do catálogo, mantendo
  a confirmação já existente para perda de edições locais;
- cabeçalhos importados de módulos mantêm nesta fase o comportamento anterior,
  sem dimensões automáticas; a persistência/importação dessas fórmulas fica
  reservada para a Fase C;
- nenhuma peça do catálogo nem linha de orçamento existente foi alterada
  automaticamente.

Testes automáticos:

- testes focados de custeio, interface e medidas: `279 passed`;
- bateria completa: `1925 passed`;
- cenários novos cobrem inserção do piloto com `HM/LM`, cabeçalho
  `HM × LM/2`, transformação `PAI_COMP-4 × PAI_LARG-4`, espessura explícita,
  conjuntos aninhados e reconstrução através de **Atualizar peça da biblioteca**.

Validação local pedida:

1. criar ou abrir um item de teste com uma divisão independente e dimensões
   conhecidas, por exemplo HM `2000` e LM `600`;
2. inserir novamente da biblioteca `PORTA_SIMPLES+DOBRADICA` — não reutilizar
   uma linha inserida antes desta fase;
3. confirmar que o cabeçalho do conjunto aparece e que o filho
   `PORTA_SIMPLES` recebe automaticamente Comp `HM` e Larg `LM`;
4. executar **Atualizar** no custeio e confirmar Comp real `2000` e Larg real
   `600` no filho;
5. confirmar que a dobradiça continua associada e que a sua quantidade/regra
   não foi alterada por esta fase;
6. editar manualmente no filho Comp para `HM-4`, executar **Atualizar** e
   confirmar Comp real `1996`;
7. alterar no catálogo a transformação do filho apenas numa peça de teste para
   `PAI_COMP-4`/`PAI_LARG-4`, inserir um novo conjunto cujo cabeçalho tenha
   dimensões e confirmar a derivação a partir do pai;
8. confirmar que a primeira linha já inserida não muda com a alteração do
   catálogo;
9. usar **Atualizar peça da biblioteca** nessa primeira linha apenas se quiser
   testar a reconstrução explícita dos filhos e confirmar previamente qualquer
   aviso de perda de edições locais;
10. confirmar que módulos existentes continuam a importar como antes.

Validação do utilizador: concluída. O utilizador confirmou que o piloto de
porta aplicou corretamente as fórmulas dimensionais no custeio.

Commit: `Aplicar formulas dimensionais no custeio`.

Próximo passo recomendado: depois da validação local do piloto de porta,
implementar a Fase C para guardar/importar fórmulas de cabeçalhos nos módulos;
só depois generalizar as transformações a gavetas e ao restante catálogo.

### Proteção de peças paramétricas sem divisão independente

Implementação concluída e a aguardar validação local do utilizador:

- identificado o cenário de uma tabela de custeio vazia onde foi inserida uma
  peça previamente configurada com `HM/LM` sem existir uma divisão independente;
- a expressão não tinha contexto local e era corretamente rejeitada, mas o
  tratamento do erro chamava `carregar()` dentro do sinal `cellChanged`;
- a recarga voltava a emitir o mesmo sinal para a expressão inválida, criando
  um ciclo recursivo de `ValueError` que impedia voltar a abrir o item;
- a recuperação de uma edição inválida passa agora a restaurar apenas a linha
  afetada sob a proteção de sinais da tabela, sem executar uma recarga completa
  dentro de `cellChanged`;
- antes de criar qualquer linha, a inserção da biblioteca percorre a peça, os
  seus associados e conjuntos aninhados à procura de `HM`, `LM` ou `PM`;
- se essas variáveis forem usadas e ainda não existir uma divisão independente
  no custeio, toda a inserção é recusada atomicamente e nenhuma linha parcial é
  gravada;
- a interface apresenta o aviso: começar por inserir uma **Divisão
  independente** e adicionar a peça logo abaixo;
- peças que usam apenas dimensões globais `H/L/P` continuam permitidas sem
  divisão independente;
- peças `HM/LM/PM` continuam permitidas quando já existe uma divisão;
- inspeção somente de leitura encontrou uma única ocorrência preexistente:
  item `10`, linha `668`, peça `COSTA_SEM_CNC_0000`, com `HM × LM × 10` antes de
  qualquer divisão;
- essa linha não foi apagada nem alterada automaticamente; deve ser removida
  pelo utilizador depois de reabrir o item, inserindo em seguida primeiro a
  divisão independente e só depois a peça.

Testes automáticos:

- testes focados de serviço e interface: `267 passed`;
- bateria completa: `1930 passed`;
- cenários cobrem bloqueio atómico sem divisão, permissão com divisão,
  permissão de `H/L`, aviso visível e ausência de `carregar()` recursivo no
  tratamento de erro da célula.

Validação local pedida:

1. reiniciar a aplicação e abrir o item afetado;
2. confirmar que o item abre sem ciclo de erros;
3. eliminar a linha `COSTA_SEM_CNC_0000` inválida;
4. com a tabela vazia, tentar inserir novamente a mesma Costa e confirmar que
   aparece o aviso de divisão independente e que nenhuma linha é criada;
5. inserir uma **Divisão independente** e preencher as dimensões necessárias;
6. inserir a Costa logo abaixo e confirmar que `HM/LM` são aceites;
7. executar **Atualizar** e confirmar as dimensões reais;
8. confirmar que uma peça configurada apenas com `H/L` pode ser inserida sem
   divisão independente.

Validação do utilizador: concluída (11 de julho de 2026). O utilizador
confirmou a correção do item afetado e o aviso de divisão independente.

Commit: `Proteger pecas parametricas sem divisao`.

Próximo passo recomendado: validar esta recuperação antes de retomar a Fase C
dos módulos.

## Próxima fase em curso

### Fórmulas dimensionais predefinidas — Fase C: módulos (plano detalhado)

Decisão do utilizador (11 de julho de 2026): a Fase C é a próxima etapa; a
generalização das uniões estruturais fica para depois.

Objetivo: guardar e importar as fórmulas dimensionais dos cabeçalhos de
peça/conjunto nos módulos, para que um módulo importado resolva as dimensões
dos cabeçalhos e as transformações `PAI_*` dos filhos sem intervenção manual.

Estado atual constatado no código:

- ao gravar um módulo, `_linha_modulo_de_custeio` descarta deliberadamente
  `comp/larg/esp` dos cabeçalhos compostos (`def_modulo_service.py`);
- na importação, `_criar_cabecalho_composta_modulo` força `comp/larg/esp` a
  vazio (comentário explícito a adiar para a Fase C);
- os filhos já guardam e reaplicam as fórmulas como texto, incluindo `PAI_*`,
  mas sem dimensões no cabeçalho as `PAI_*` não têm valores para resolver;
- a proteção de peças `HM/LM/PM` sem divisão independente existe apenas em
  `adicionar_pecas_da_biblioteca`, não em `inserir_modulo_no_item`;
- as colunas `comp/larg/esp` de `def_modulo_linhas` já são texto livre, pelo
  que não é necessária nenhuma migração de esquema.

Passos previstos:

1. **C1 — Gravar**: o cabeçalho composto passa a persistir as suas fórmulas
   `comp/larg/esp` (texto editável da linha de custeio) ao guardar/substituir
   um módulo. Divisões e filhos mantêm o comportamento atual.
2. **C2 — Importar**: se a linha de cabeçalho do módulo tiver fórmulas,
   aplicá-las ao cabeçalho criado (com e sem `def_peca` resolvida); módulos
   antigos, com os três campos vazios, mantêm exatamente o comportamento
   anterior (sem dimensões automáticas), o mesmo padrão de compatibilidade
   usado na prioridade ValueSet.
3. **C3 — Recalcular e proteger**: garantir que **Atualizar** resolve primeiro
   o cabeçalho importado e depois as `PAI_*` dos filhos; alargar a proteção de
   divisão independente à importação de módulos, com recusa atómica quando o
   módulo usa `HM/LM/PM` e não inclui nem encontra uma divisão no item.
4. **C4 — Interface**: confirmar que **Biblioteca de Módulos → Ver linhas** e o
   preview de importação apresentam as fórmulas do cabeçalho.
5. **C5 — Testes e registo**: testes focados (gravar preserva fórmulas do
   cabeçalho; importar aplica-as; módulo antigo mantém comportamento; `PAI_*`
   resolve após importação e Atualizar; proteção de divisão na importação),
   bateria completa e atualização deste documento.

Critérios de conclusão:

- um módulo com conjunto dimensionado (por exemplo, cabeçalho `HM × LM/2` e
  filho `PAI_COMP-4 × PAI_LARG-4`) importa e resolve dimensões reais corretas
  só com **Atualizar**;
- módulos gravados antes da Fase C importam sem alteração de resultados;
- nenhuma linha existente de orçamento é alterada automaticamente;
- testes automáticos completos e validação local do utilizador.

### Fase C — C1 (gravar) e C2 (importar): implementados

Implementação concluída e a aguardar validação local do utilizador:

- ao guardar/substituir um módulo a partir do custeio, o cabeçalho de
  peça/conjunto passa a persistir as suas fórmulas `comp/larg/esp` como texto,
  tal como já acontecia com os filhos (`def_modulo_service`);
- ao importar, um cabeçalho guardado COM fórmulas aplica-as exatamente como
  foram gravadas (retrato fiel: campos vazios ficam vazios), tanto com a
  `def_peca` resolvida como no cabeçalho de recurso quando a peça já não
  existe;
- módulos antigos, gravados com os três campos vazios, mantêm exatamente o
  comportamento anterior (cabeçalho sem dimensões), mesmo que a `def_peca`
  tenha entretanto ganho fórmulas — o mesmo padrão de compatibilidade da
  prioridade ValueSet;
- confirmado que **Biblioteca de Módulos → Ver linhas** e o preview de
  importação já apresentam as colunas Comp/Larg/Esp genericamente, pelo que as
  fórmulas do cabeçalho aparecem sem alterações de interface (C4);
- sem alterações de esquema: as colunas do módulo já eram texto livre.

Testes automáticos:

- gravar preserva as fórmulas do cabeçalho e as transformações `PAI_*` dos
  filhos; importar aplica as fórmulas do cabeçalho (com e sem `def_peca`);
  módulo antigo mantém o cabeçalho sem dimensões; após
  `recalcular_medidas_do_item`, o cabeçalho `H × L/2` resolve 2000 × 500 e o
  filho `PAI_COMP-4 × PAI_LARG-4` resolve 1996 × 496;
- testes focados de módulos: `34 passed`;
- bateria completa: `1934 passed`.

Validação local pedida:

1. reiniciar a aplicação (não é necessária migração);
2. num item de teste com dimensões conhecidas, inserir uma divisão e um
   conjunto dimensionado (por exemplo o piloto de porta com cabeçalho
   `HM`/`LM`) e executar **Atualizar**;
3. selecionar as linhas e **Guardar como Módulo** (ou substituir um módulo de
   teste);
4. abrir **Biblioteca de Módulos → Ver linhas** e confirmar que o cabeçalho
   mostra as fórmulas Comp/Larg/Esp;
5. importar o módulo noutro item com divisão e dimensões diferentes, executar
   **Atualizar** e confirmar que o cabeçalho e os filhos resolvem as dimensões
   reais sem edição manual;
6. importar um módulo ANTIGO (gravado antes desta fase) e confirmar que o
   cabeçalho continua sem dimensões e o resultado não mudou.

Validação do utilizador: concluída (11 de julho de 2026). O utilizador testou
os pontos do guião e confirmou o comportamento correto.

Commit: `Guardar e importar formulas de cabecalho nos modulos`.

### Fase C — C3: proteção HM/LM/PM na importação de módulos

Implementação concluída e a aguardar validação local do utilizador:

- a proteção de divisão independente já existia na inserção de peças da
  biblioteca (fase anterior); a importação de módulos não a tinha;
- `inserir_modulo_no_item` valida agora, ANTES de criar qualquer linha, se o
  módulo precisa do contexto `HM/LM/PM`: a recusa é atómica e nenhuma linha
  parcial é gravada;
- o contexto é aceite quando o ITEM já tem uma divisão independente ativa, ou
  quando o MÓDULO inclui a sua própria divisão acima das linhas que usam
  `HM/LM/PM` (a ordem das linhas do módulo é respeitada);
- a verificação usa as fórmulas EFETIVAS de cada linha: o texto guardado no
  módulo com fallback, campo a campo, para a fórmula da `def_peca` que a
  importação aplicaria;
- num cabeçalho composto sem filhos guardados (módulo antigo que re-expande do
  catálogo), os associados são verificados recursivamente, como na biblioteca;
- a página do custeio passou a mostrar a CAUSA do erro de importação num
  aviso (antes apresentava apenas "Não foi possível importar o módulo").

Testes automáticos:

- recusa atómica sem divisão (zero linhas criadas); permissão com divisão no
  item; permissão com divisão própria do módulo acima das linhas `HM`;
  recusa pela fórmula efetiva da `def_peca` (texto do módulo vazio); recusa
  pelo associado `LM/PM` na re-expansão de módulo antigo e importação normal
  do mesmo módulo depois de existir divisão;
- testes focados de módulos/página: `93 passed`;
- bateria completa: `1939 passed`.

Validação local pedida:

1. num item de teste com o custeio VAZIO, importar um módulo que use
   `HM/LM/PM` e não comece por uma divisão independente;
2. confirmar o aviso com a causa e que nenhuma linha foi criada;
3. inserir uma divisão independente e repetir a importação, confirmando que
   passa;
4. importar um módulo que inclua a sua própria divisão num item vazio e
   confirmar que passa sem aviso;
5. confirmar que módulos só com `H/L/P` continuam a importar sem divisão.

Validação do utilizador: concluída (11 de julho de 2026). O utilizador testou
a fase, incluindo o piloto de porta e o módulo com uniões, e confirmou o
comportamento correto. **FASE C CONCLUÍDA** (C4 verificado sem alterações;
C5 coberto pelos testes e por este registo).

Commit: `Proteger importacao de modulos sem divisao independente`.

### Encaminhar para o ValueSet quando o item ainda não tem dados

Problema detetado pelo utilizador (11 de julho de 2026): num orçamento novo,
ao inserir peças num item cuja tabela ValueSet ainda está vazia, as linhas
ficam sem materiais atribuídos. O fluxo correto é preencher primeiro o
separador ValueSet e só depois inserir peças.

Implementação concluída e a aguardar validação local do utilizador:

- ao abrir o custeio de um item SEM linhas de ValueSet, a página abre
  diretamente no separador **ValueSet**, com a instrução na barra de estado;
- **Adicionar Seleções** (biblioteca de peças) e **Importar Módulo** verificam
  primeiro, na base de dados, se o ValueSet do item tem opções ativas; se
  estiver vazio, mostram um aviso com a explicação, mudam para o separador
  ValueSet e não criam nenhuma linha;
- a verificação é feita à base de dados no momento da ação (não à cache da
  página), para reconhecer um ValueSet acabado de preencher sem recarregar;
- inserções que não precisam de materiais (Divisão independente, separadores,
  operações manuais) não são afetadas.

Testes automáticos:

- teste de página cobre o guarda nas duas ações, a mudança de separador e a
  abertura direta no ValueSet em item vazio;
- testes focados da página: `55 passed`;
- bateria completa: `1940 passed`.

Validação local pedida:

1. criar um orçamento/item NOVO e abrir o custeio: deve abrir já no separador
   ValueSet com a instrução;
2. sem preencher nada, voltar ao Custeio e tentar **Adicionar Seleções** e
   **Importar Módulo**: aviso + regresso ao separador ValueSet, sem linhas
   criadas;
3. preencher o ValueSet (por exemplo **Importar Modelo**) e, sem sair do item,
   inserir peças: deve funcionar e atribuir materiais;
4. confirmar que itens já preenchidos abrem no separador Custeio como antes.

Validação do utilizador: concluída (11 de julho de 2026).

Commit: `Encaminhar para o ValueSet quando o item nao tem dados`.

Próximo passo recomendado: generalização das uniões estruturais (fase
seguinte proposta abaixo). Nesta data o `main` foi atualizado com todo o
trabalho da Fase C.

## Fase em curso

### Generalização das uniões estruturais — passo 1 concluído

O inventário das peças estruturais (leitura só-leitura da base de dados,
61 peças ativas, cruzado com o catálogo V2) está em
`docs/18_inventario_unioes_estruturais.md`: uniões já configuradas
(prateleira fixa, divisória, teto, fundos), tabela de decisão por família
para o utilizador (passo 2), relações topo/lateral, inconsistências
encontradas (placeholder gravado em `funcao`, duas formas de ligar
SISTEMAS_UNIAO, orientação da travessa, gaveta+puxador sem fórmulas `PAI_*`)
e cobertura vs V2. Aguarda as decisões do utilizador família a família.

### Generalização das uniões estruturais — plano original

Objetivo: aplicar a lógica validada do piloto a laterais, bases, tampos,
divisórias e outras peças horizontais, mantendo uma única lógica de cálculo.

Passos previstos:

1. Inventariar as peças estruturais atuais e identificar relações topo/lateral.
2. Definir quando uma peça recebe cavilha, parafuso ou ambos, evitando assumir
   que todas as peças horizontais usam automaticamente as mesmas ferragens.
3. Reutilizar regras configuráveis por topo e prioridades ValueSet.
4. Garantir que cada união pertence a uma única origem para evitar duplicação
   entre peça principal e associado.
5. Mostrar alertas no custeio quando uma união obrigatória fica sem ferragem,
   prioridade, operação ou máquina.
6. Acrescentar auditorias de duplicação e configuração incompleta específicas
   das novas peças estruturais.
7. Testar primeiro um módulo simples e só depois generalizar ao catálogo.

## Critérios para concluir a próxima fase

- Quantidades corretas por topo para várias dimensões.
- Cavilhas e parafusos resolvidos pelas prioridades corretas.
- Nenhuma duplicação de ferragens ou CNC.
- Setup aplicado uma vez por operação configurada.
- Materiais, operações e máquinas separados no custeio e nos relatórios.
- Alertas claros para configurações incompletas.
- Auditoria sem novas ocorrências estruturais depois da configuração correta.
- Testes automáticos completos e validação local do utilizador.

## Registo obrigatório nas próximas fases

Ao terminar cada fase, atualizar neste ficheiro:

- alterações implementadas;
- decisões tomadas;
- testes automáticos e resultado;
- testes locais pedidos ao utilizador;
- validação recebida;
- commit criado;
- próximo passo recomendado.
# Alteração CNC — rasgos por comprimento geométrico (2026-07-12)

- Criada tarifa autónoma de rasgo CNC em €/ML STD e SÉRIE, sem reutilizar o €/ML de corte.
- O comprimento faturado é o comprimento geométrico: `n × COMP + n × LARG`; a ida e volta da fresa não duplica os ML.
- O CNC por escalão de área continua válido e pode coexistir com o rasgo na mesma peça.
- A máquina `CNC_ABD` não permite rasgos; as restantes CNC de fresagem iniciam com 0,40 €/ML.
- A definição da peça mostra a construção do rasgo e o simulador permite introduzir COMP, LARG, QT e tarifa.
- Exemplos de teste: `COSTA_INS_0000+RASGO` com `2 × COMP + 2 × LARG`; `LED` com `1 × COMP`.
- Correção posterior: a geometria do rasgo passa também pelos três níveis de operações ValueSet (modelo, orçamento e item) e pelos snapshots congelados das linhas. Snapshots antigos sem os novos campos são hidratados de forma compatível. Os avisos CNC são substituídos em vez de acumulados a cada atualização.

## Próxima fase proposta — Configuração guiada de operações e associados (2026-07-12)

Pedido do utilizador: os diálogos "Editar Operação da Peça", "Editar Associado"
e as operações das variantes ValueSet têm demasiadas opções e não é claro que
campos contam para o custo em cada combinação; pediu ajuda profunda, simulação
do resultado, interatividade e sugestões automáticas por semelhança.

Factos do modelo de cálculo (confirmados no código, base da solução):

- operações de PAINEL (corte/orlagem/CNC de peça com material) custeiam por
  tarifas automáticas: perímetro × €/ML, € por lado orlado (apenas os lados
  com dígito 1/2 no código de orlas) e escalão de área; nestas, a "Regra
  cálculo" é informativa — EXCEÇÃO: `RASGO_CNC`, que ativa o cálculo
  geométrico `n×COMP + n×LARG` × €/ML de rasgo;
- operações POR TEMPO (ferragens, manual/montagem/embalamento) custeiam por
  `(setup + quantidade_calculada × tempo_por_unidade) / 60 × €/h`, e a
  quantidade calculada depende da "Unidade tempo": PECA/UN/FURO/ML →
  quantidade_base × QT; M2 → área × QT; HORA → base em horas; LOTE → base;
- ou seja: por combinação (tipo de operação × regra × unidade) só um
  subconjunto pequeno de campos afeta o custo — os restantes são ruído visual.

Plano proposto (fases pequenas, por ordem de valor):

1. **G1 — Campos dinâmicos + fórmula visível**: nos diálogos de operação,
   mostrar apenas os campos que contam para a combinação escolhida (desativar
   os restantes com explicação) e apresentar SEMPRE a fórmula ativa com um
   mini-exemplo numérico em linguagem simples.
2. **G2 — Simulador completo**: alargar o "Simular cálculo…" para decompor o
   resultado em € com a tarifa REAL da máquina e QT de exemplo, igual à
   tooltip do custeio; disponibilizá-lo também no "Editar Associado".
3. **G3 — Receitas ("Configurar como…")**: pré-definições que preenchem os
   campos certos: ferragem com furação CNC (N furos), cavidade/pocket CNC por
   tempo, união por topos, suporte com regra por medida, operação manual por
   peça, rasgo por comprimento.
4. **G4 — Sugestão por semelhança**: ao criar operação/associado, procurar
   configurações existentes na mesma categoria/chave ValueSet e propor
   "Copiar configuração de X" (determinístico; a camada IA generativa fica
   para a visão futura do assistente).

Validação do utilizador: aprovado começar pelo G1 (12 de julho de 2026).

## G1 implementado — campos dinâmicos + fórmula visível (2026-07-12)

Alterações implementadas:

- Novo módulo puro `app/domain/operacao_guia.py`: dado (tipo de operação ×
  regra × unidade tempo × natureza da peça), devolve o modo de custeio, a
  fórmula ativa em linguagem simples com mini-exemplo numérico e os campos
  que NÃO contam (com o motivo). Reutiliza `classificar_operacao` e os
  helpers reais de custo (`calcular_tempo_operacao`,
  `calcular_custo_por_minutos`, `calcular_comprimento_rasgo_ml`), pelo que o
  guia nunca diverge do motor de custeio. Modos: TARIFA (corte/orlagem/CNC
  em peça de painel), RASGO (CNC_RASGO ou regra Rasgo CNC), TEMPO
  (montagem/manual/embalamento/setup e QUALQUER operação numa ferragem) e
  SEM_CUSTEIO (tipo/código não reconhecido — a operação é ignorada).
- `DefPecaOperacaoDialog` ("Editar Operação da Peça", também usado pelas
  operações de variante ValueSet): painel de fórmula SEMPRE visível por
  baixo do formulário, atualizado ao vivo ao mudar operação, regra, unidade,
  quantidades, tempos ou construção do rasgo; campos que não contam ficam
  desativados com o motivo acrescentado ao tooltip (rasgo → quantidade e
  tempos; unidade M2 → quantidade base; unidade HORA → tempo por unidade);
  tooltips em todos os campos. A ação DESATIVAR das variantes mantém o
  comportamento anterior e mostra a sua própria explicação. O simulador
  "Simular cálculo…" e a construção do rasgo do Codex não foram tocados.
- Contexto painel vs ferragem: a página de detalhe da peça passa a
  `natureza` da def_peça ao diálogo; os três diálogos de linha ValueSet
  (modelo, orçamento e item) derivam o contexto da chave via novo helper
  `natureza_peca_da_chave` (tipo configurado na BD com fallback ao prefixo,
  as mesmas famílias FERRAGEM/SISTEMA_CORRER/ILUMINACAO/ACESSORIO do
  custeio). Sem contexto conhecido, o guia mostra as duas fórmulas
  (tarifa em painel + tempo em ferragem).
- "Editar Associado": tooltips completados em todos os campos de
  configuração (tipo, descrição, quantidade, regra base, zona de aplicação,
  dimensão de referência; os restantes já existiam). O simulador neste
  diálogo fica para o G2.

Decisões tomadas:

- Nas operações por TARIFA, os campos de tempo NÃO são desativados: não
  alteram o custo mas alimentam os tempos de produção informativos — o guia
  e os tooltips explicam isso em vez de bloquear.
- A regra de cálculo continua sempre editável (é informativa, exceto Rasgo
  CNC) com tooltip a explicar.
- Exemplos numéricos usam QT 10, área 0,5 m² e COMP 600/LARG 400 como
  valores de demonstração, calculados pelos próprios helpers do motor.

Correção apanhada em smoke test offscreen: ao trocar da operação
`CNC_RASGO` para outra, a regra ficava presa em "Rasgo CNC" (o diálogo
tinha-a forçado) e os tempos continuavam desativados. O diálogo agora
desfaz apenas a regra que ELE forçou (volta a "Fixa"); uma regra Rasgo CNC
gravada deliberadamente noutra operação não é tocada ao abrir.

Testes automáticos: 1971 a passar (26 novos — `tests/test_operacao_guia.py`
com o comportamento do guia por modo, `tests/
test_def_peca_operacao_dialog_guia.py` com o diálogo real offscreen
(inclui a regressão da regra presa), mais inspeções nos diálogos e no
helper da chave).

Testes locais pedidos ao utilizador:

1. Catálogo Técnico → peça de painel → operações → "Editar Operação da
   Peça": com uma operação de CORTE/ORLAGEM/CNC deve aparecer o painel com a
   fórmula da tarifa e a nota de que os tempos são só informativos;
2. na mesma peça, escolher a operação `CNC_RASGO`: quantidade e tempos ficam
   desativados (motivo no tooltip) e o painel mostra `ML = n×COMP + n×LARG`
   com exemplo em euros quando a máquina tem €/ML de rasgo;
3. operação MANUAL/MONTAGEM com unidade "Por furo": preencher quantidade
   base 5, setup 2 e tempo 0,04 → o exemplo deve dizer "4 min … 3,00 €"
   (com custo/hora 45); mudar a unidade para "Por m2" desativa a quantidade
   base; "Por hora" desativa o tempo por unidade;
4. ValueSets → chave de ferragem (ex.: dobradiça) → operações da linha →
   nova operação CNC: o painel deve indicar custo por TEMPO (contexto
   ferragem), não por escalão de área;
5. variante com ação "Desativar": os campos ficam todos desativados com a
   explicação própria (comportamento anterior mantido).

Validação recebida: 2026-07-12 — o utilizador testou ANTES do merge (a app
corria a pasta principal, então no branch codex/pecas-associados) e por isso
não viu as alterações; aprovou avançar. A pasta principal foi mudada para o
`main` e o G1 foi merged (fast-forward) para o utilizador testar na app.
Pedido novo do utilizador: no fim de cada alteração, entregar um guião de
testes DETALHADO com o caminho exato dos menus (registado na memória do
assistente e aplicado a partir do G2).

Commit: `Guia de configuracao G1 nos dialogos de operacoes` (+ fix
`Repor regra ao sair do rasgo e testar o guia no dialogo real`).

Próximo passo recomendado: G2 — simulador completo com tarifa real da
máquina, também no "Editar Associado".

## G2 implementado — simulador com tarifas reais + Editar Associado (2026-07-12)

Alterações implementadas:

- `DefOperacaoResumo` passa a embutir as tarifas REAIS (STD) da máquina da
  operação: custo/hora (STD e SÉRIE), €/ML de corte, € lado curto/longo +
  limite mm, setup por peça — as mesmas colunas que o custeio usa.
- Simulador por tempo ("Simular cálculo…"): o campo Custo/hora vem agora
  pré-preenchido com o custo/hora real da máquina (antes vinha vazio na
  maioria dos casos, porque só lia o custo/hora da própria operação).
- NOVO simulador de tarifa de painel (`SimuladorTarifaPainelDialog`): para
  operações de CORTE / ORLAGEM / CNC numa peça de painel, o botão
  "Simular cálculo…" abre agora a decomposição em € com a tarifa real:
  corte = perímetro × QT × €/ML + QT × setup; orlagem = lado a lado
  (C1/C2/L1/L2, curto/longo conforme o limite) × QT + setup; CNC = área →
  escalão de área da máquina (lidos da BD) → € por peça × QT. Em ferragens
  continua a abrir o simulador por tempo; no CNC_RASGO o do rasgo.
- NOVO "Simular quantidade…" no "Editar Associado"
  (`SimuladorQuantidadeAssociadoDialog`): com COMP/LARG/ESP/QT de exemplo da
  peça principal, mostra a MEDIDA_TOPO derivada da dimensão de referência,
  o resultado da expressão da regra de quantidade (ou a quantidade fixa),
  a multiplicação por topos no modo "Quantidade por topo" e o qt_und final —
  exatamente a regra do custeio (`avaliar_regra_quantidade` + POR_TOPO).

Decisões tomadas:

- Tarifas do simulador são as STD (o custeio escolhe STD/SÉRIE pelo tipo do
  item; o simulador documenta a base STD — SÉRIE fica para evolução).
- Valores de exemplo pré-preenchidos: peça 600×400 mm (painel), peça
  principal 2000×600×19 mm (associado), QT 1 — todos editáveis em direto.

Testes automáticos: 1981 a passar (10 novos) — testes offscreen dos dois
simuladores (corte 2,70 €, orlagem por lados, CNC por escalão,
regra CEIL(MEDIDA_TOPO/300) × topos, quantidade fixa, erros amigáveis) e
inspeção do read model com as tarifas.

Guião de teste local (caminhos exatos):

1. **Reiniciar a app** (pasta principal, agora no branch `main`).
2. **Simulador de corte com tarifa real** — Catálogo Técnico → separador
   Peças → abrir a peça `COSTA_ONS_0022` → separador Operações → selecionar
   a linha 1 `CORTE_PAINEL` → botão "Editar Operação" → botão
   "Simular cálculo…". DEVE abrir "Simular custo por tarifa da máquina" com
   COMP 600 / LARG 400 / QT 1 e mostrar: perímetro 2 ML e o custo com o €/ML
   real da máquina CORTE (linha cinzenta por baixo da operação mostra as
   tarifas). Mudar COMP para 1000 → o custo recalcula em direto.
3. **Simulador de orlagem** — mesma peça → linha 2 `ORLAGEM_PECA` → Editar
   Operação → Simular cálculo…. Alterar o código de orlas (ex.: `1100`) e
   ver o detalhe lado a lado (C1, C2) e o total; `0000` deve dar 0,00 €.
4. **Simulador CNC por escalão** — mesma peça → linha 3 `CNC_MECANIZACAO` →
   Editar Operação → Simular cálculo…. Com 600×400 deve indicar a área
   0,24 m², o escalão correspondente da máquina CNC_VERTICAL e o preço por
   peça; aumentar COMP/LARG muda de escalão. (Se a máquina não tiver
   escalões ativos, aparece o aviso "escalões de área em falta" — configurar
   em Operações/Máquinas.)
5. **Custo/hora real no simulador por tempo** — mesma peça → linha 4
   `EMBALAMENTO` (ou 5 `OPERACAO_MANUAL`) → Editar Operação → Simular
   cálculo…. O campo "Custo/hora (€/h)" deve vir PRÉ-PREENCHIDO com o
   custo/hora da máquina MANUAL (antes vinha vazio).
6. **Painel-guia G1 (agora visível)** — no mesmo diálogo "Editar Operação da
   Peça" deve aparecer uma CAIXA CINZENTA por baixo do formulário com a
   fórmula ativa; muda em direto ao trocar a Operação / Unidade tempo.
7. **Simular quantidade no Associado** — Catálogo Técnico → Peças → abrir
   uma peça composta com associados (ex.: uma lateral/prateleira com
   cavilhas) → separador Associados → Editar Associado → novo botão
   "Simular quantidade…". Com uma regra de quantidade selecionada deve
   mostrar: MEDIDA_TOPO derivada, resultado da expressão, multiplicação por
   topos (se "Quantidade por topo") e o qt_und final; sem regra mostra a
   quantidade fixa. Mudar LARG de 600 para 900 recalcula em direto.

Validação recebida: 2026-07-12 — o utilizador confirmou melhorias mas
esperava mais: "tenho opções a mais que não dão resultado nenhum" (muitas
regras/unidades selecionáveis sem efeito). Pediu para avançar já para o G3
e avaliar o conjunto no fim.

Commit: `Simuladores com tarifas reais da maquina e quantidade do associado`.

Próximo passo recomendado: G3 — receitas "Configurar como…".

## G3 implementado — receitas "Configurar como…" (2026-07-12)

Resposta direta ao feedback "opções a mais": em vez de escolher entre 11
regras e 9 unidades, o utilizador escolhe UMA receita e os campos certos
ficam preenchidos de uma vez (tudo continua editável e o painel-guia mostra
logo a fórmula resultante).

Alterações implementadas:

- Novo domínio puro `app/domain/operacao_receitas.py` com as receitas dos
  dois diálogos (chave, nome, descrição, valores, campo a rever primeiro).
- "Editar Operação da Peça": novo campo **"Configurar como…"** no topo com
  5 receitas — *Ferragem com furação CNC (por furo)* (unidade FURO, 4 furos,
  0,04 min/furo, setup 0,5), *Cavidade/bolsa (pocket) CNC por tempo* (Fixa,
  base 1, Por peça), *Operação manual/montagem por peça*, *Tempo fixo por
  lote/encomenda* (unidade LOTE, não multiplica pela QT) e *Rasgo CNC por
  comprimento* (esta muda também a Operação para CNC_RASGO e põe
  1 × COMP; avisa se a operação CNC_RASGO não existir). Depois de aplicar,
  o cursor fica no campo que o utilizador deve rever (ex.: n.º de furos).
- Dropdown "Regra cálculo": todas as regras exceto "Rasgo CNC" passam a
  mostrar o sufixo **"(informativa)"** — as opções que não fazem nada agora
  dizem-no explicitamente.
- "Editar Associado": novo campo **"Configurar como…"** com 4 receitas —
  *União nos dois topos* (zona DOIS_TOPOS, por topo × 2, MEDIDA_TOPO),
  *União num topo*, *Suporte/ferragem com regra por medida* (total, COMP,
  foco na escolha da regra) e *Acessório fixo por peça* (quantidade 1, sem
  regra — limpa a regra configurável se estava escolhida).

Testes automáticos: 1991 a passar (10 novos) — receitas bem formadas no
domínio + aplicação real das receitas nos dois diálogos offscreen (furação,
rasgo com/sem CNC_RASGO disponível, marcação "(informativa)", união dois
topos, acessório fixo limpa a regra).

Guião de teste local (caminhos exatos):

1. **Reiniciar a app** (pasta principal, branch `main`).
2. **Receita de furação** — Catálogo Técnico → Peças → abrir uma def_peça
   de ferragem (ex.: a genérica DOBRADICA) → separador Operações → Editar
   Operação (ou Nova Operação com uma operação CNC) → no topo do diálogo,
   campo "Configurar como…" → escolher **"Ferragem com furação CNC (por
   furo)"**. DEVE preencher: Regra "Por furação (informativa)", Quantidade
   base 4 (cursor fica aqui), Tempo setup 0,5, Tempo por unidade 0,04,
   Unidade "Por furo (× QT)"; a caixa-guia mostra logo o tempo/custo de
   exemplo. Ajustar o 4 para o n.º real de furos.
3. **Receita de rasgo** — na peça `COSTA_INS_0000+RASGO` → Operações →
   Editar Operação → "Configurar como…" → **"Rasgo CNC por comprimento"**.
   DEVE mudar a Operação para CNC_RASGO, pôr 1 comprimento × 0 larguras e
   regra "Rasgo CNC"; os campos de tempo ficam desativados (G1).
4. **Regras marcadas** — em qualquer "Editar Operação da Peça", abrir o
   dropdown "Regra cálculo": todas as opções exceto "Rasgo CNC por
   comprimento geométrico" dizem "(informativa)".
5. **Receita união dois topos** — Catálogo Técnico → Peças → peça composta
   → separador Associados → Editar Associado → "Configurar como…" →
   **"União nos dois topos (cavilhas/parafusos)"**. DEVE pôr Zona "Dois
   topos", Aplicação "Quantidade por topo", Número de topos 2, Dimensão
   "Medida do topo", e o cursor fica na "Regra de quantidade (opcional)"
   para escolher a regra (ex.: por medida do topo). Confirmar com o botão
   "Simular quantidade…" (G2) que o qt_und dá o esperado.
6. **Receita acessório fixo** — no mesmo diálogo, escolher **"Acessório
   fixo por peça"**: quantidade volta a 1, regra configurável volta a
   "— sem regra —", zona Geral, modo "Quantidade total".

Validação recebida: 2026-07-12 — "já existe alguma melhoria"; o utilizador
conta aprender com o uso e quer, a prazo, IA dentro dos menus (sugerir
preenchimentos e analisar se o que o operador seleciona faz sentido).
Aprovou avançar para o G4 em nova conversa.

Nota a verificar no G4: no teste do utilizador, a receita de furação foi
aplicada numa operação CNC_VERTICAL com o guia em modo TARIFA ("cnc") — se
foi numa peça de painel, os tempos configurados não contam para o custo
(reforçar o aviso?); se foi numa ferragem, a natureza não chegou ao diálogo
nesse caminho.

Commit: `Receitas Configurar como nos dialogos de operacoes e associados`.

Próximo passo recomendado: G4 — sugestão por semelhança ("Copiar
configuração de X"): ao criar operação/associado, procurar configurações
existentes na mesma categoria/chave e propor copiar (determinístico; a
camada IA generativa fica para a visão futura).

## G4 implementado — sugestão por semelhança "Copiar configuração de…" (2026-07-12)

Alterações implementadas:

- Novo domínio puro `app/domain/configuracao_sugestoes.py`: dado o conjunto
  de configurações EXISTENTES da mesma operação (ou do mesmo componente
  associado), agrupa as configurações idênticas numa só sugestão, ordena por
  n.º de utilizações (desempate: mais recente, depois nome da origem) e
  produz um resumo humano (ex.: "4 furo(s) × 0,04 min, setup 0,5 min" ou
  "regra CAV300, por topo × 2, Medida do topo"). Determinístico, sem IA.
- Novo repositório `app/repositories/configuracao_sugestoes_repository.py`:
  fontes das sugestões de operação = ligações ativas `DefPecaOperacao`
  (com a peça) + operações ativas de linhas de MODELO ValueSet
  (`DefValuesetModeloLinhaOperacao`, com modelo › chave: opção). As
  operações de linhas de orçamento/item são cópias por orçamento e ficaram
  de fora de propósito. Associados = `DefPecaComponente` ativos (com a peça
  pai e o código da regra de quantidade).
- "Editar Operação da Peça": novo campo **"Copiar configuração de…"** por
  baixo do "Configurar como…". Atualiza ao mudar a Operação; sem
  configurações existentes mostra "— sem configurações desta operação para
  copiar —" desativado. Escolher uma sugestão copia regra, quantidade,
  construção do rasgo, tempos e unidade (o painel-guia G1 mostra logo a
  fórmula com os valores copiados). O tooltip de cada sugestão lista TODOS
  os sítios que usam aquela configuração.
- "Editar Associado": novo campo **"Copiar configuração de…"** que sugere
  as configurações do MESMO componente (mesma peça componente, ou mesma
  referência quando é ferragem/acessório) noutras peças pai; copia
  quantidade, regra base, regra de quantidade configurável, zona, dimensão,
  topos, modo e as fórmulas dimensionais do filho.
- Exclusões: a própria peça (detalhe da peça) e a própria linha de modelo
  ValueSet nunca aparecem como origem; nos diálogos de orçamento/item não é
  preciso excluir (as fontes são só de catálogo).
- ⚠️ do arranque (furação configurada em modo TARIFA): o guia G1 passa a
  mostrar um aviso REFORÇADO quando o utilizador preenche tempos numa
  operação de tarifa de painel: "⚠️ ATENÇÃO: os tempos que preencheu NÃO
  entram no custo … configure a operação na peça ou linha ValueSet de
  FERRAGEM." (só aparece com tempos preenchidos).

Testes automáticos: 2008 a passar (17 novos) — domínio das sugestões
(agrupamento/dedup, ordenação, filtros, resumos, associado por peça e por
referência), aviso reforçado do guia, e os dois diálogos offscreen
(preencher ao escolher, combo desativado sem sugestões, linha escondida sem
fontes, troca de operação/peça componente atualiza as sugestões).

Guião de teste local (caminhos exatos):

1. **Reiniciar a app** (pasta principal, branch `main`).
2. **Sugestão numa operação de ferragem** — ValueSets → Modelos → abrir um
   modelo com uma dobradiça JÁ CONFIGURADA (com operação CNC por furo) →
   escolher/criar OUTRA linha de dobradiça na mesma chave → "Operações da
   linha" → Nova Operação → escolher a MESMA operação CNC. DEVE aparecer o
   campo "Copiar configuração de…" com pelo menos uma sugestão do tipo
   "Modelo X › DOBRADICAS: DOBRADICA_Y — 4 furo(s) × 0,04 min, setup 0,5
   min". Escolhê-la preenche regra/quantidade/tempos/unidade de uma vez e a
   caixa-guia mostra o custo de exemplo. Pousar o rato na sugestão mostra
   onde ela é usada.
3. **Sugestão no Catálogo Técnico** — Catálogo Técnico → Peças → abrir uma
   peça → Operações → Nova Operação → escolher uma operação usada noutras
   peças (ex.: EMBALAMENTO): as configurações das outras peças aparecem
   para copiar; a peça atual nunca aparece como origem.
4. **Sem configurações** — escolher uma operação que ainda não está
   configurada em lado nenhum: o campo mostra "— sem configurações desta
   operação para copiar —" e fica desativado (cinzento).
5. **Sugestão num associado** — Catálogo Técnico → Peças → peça composta →
   Associados → Novo Associado → escolher uma peça componente (ex.: a
   cavilha) que já esteja configurada noutras peças: aparece "Copiar
   configuração de… Peça X — regra …, por topo × 2, Medida do topo".
   Escolher copia zona/topos/modo/dimensão/regra/fórmulas. Com tipo
   Ferragem/Acessório, a sugestão segue a REFERÊNCIA escrita.
6. **Aviso reforçado (⚠️ do G1–G3)** — numa peça de PAINEL (ex.:
   `COSTA_ONS_0022`) → Operações → Editar a operação `CNC_MECANIZACAO` →
   preencher "Tempo por unidade" 0,04: a caixa-guia passa a mostrar
   "⚠️ ATENÇÃO: os tempos que preencheu NÃO entram no custo…". Apagar o
   tempo faz o aviso desaparecer.

Commit: `Sugestoes Copiar configuracao de nos dialogos de operacoes e associados`.

Validação recebida: 2026-07-12 — o utilizador testou ("ficou melhor") e
fechou este ciclo. No teste real (operação CNC_VERTICAL numa linha de
dobradiça do modelo Roupeiro standard) o guia mostrou corretamente o modo
por TEMPO com a nota "Peça de FERRAGEM" — o contexto da natureza chega bem
ao diálogo das linhas ValueSet.

Estado: G1+G2+G3+G4 completos — fim do plano de configuração guiada.
Próximo: avaliação global do utilizador com dados reais; pendentes antigos
(placeholder "Selecionar origem…", ligação SISTEMAS_UNIAO, caixote de teste
completo) e a visão de IA nos menus.

> **Falha no registo (anotada a 2026-10-04):** entre 2026-07-12 e 2026-10-04 os
> guiões de teste não foram registados neste ficheiro. O Paulo confirmou que a
> regra se mantém. O que ficou para trás vai ser reposto numa sessão própria; daqui
> para a frente cada alteração regista aqui o seu guião.

## Cópia de segurança: a memória do Claude entra na cópia das 03:00 (2026-10-04)

Pedido do utilizador: a memória do Claude Code sobre este projeto (118 ficheiros
com as regras do Paulo, armadilhas e decisões) só existia neste PC, sem cópia.

- `scripts/backup_martelo.py` ganhou o passo **[5/5] memória do Claude**: comprime
  a pasta da memória para `memoria_claude_AAAA-MM-DD_HHMM.zip`, confere o zip
  (todos os ficheiros lá dentro, nenhum estragado) e põe-no na subpasta
  `Memoria_Claude` da pasta local e da do servidor.
- Rotação igual à da base (14 diárias, 8 semanais, 12 mensais, nunca menos de 3).
  Só mexe nos zips com o nome exato que o script gera — a cópia feita à mão a
  04-10 (`memoria_2026-10-04`) nunca é tocada.
- Se o passo da memória falhar, fica só um AVISO no `backup.log` e no
  `ultima_copia.txt`: **nunca deita abaixo a cópia da base**. Se for a base a
  falhar, a memória guarda-se na mesma.
- `--sem-memoria` desliga o passo; `--memoria <pasta>` escolhe outra pasta.
- **Nunca vai para o GitHub:** o repositório é público e a memória tem nomes de
  contas e a análise de segurança. Antes da primeira cópia foi retirada a única
  password que lá estava escrita.
- A tarefa agendada não precisou de mudar: corre o script da pasta principal.

Testes automáticos: 12 novos em `tests/test_backup_martelo.py` (caminho da
memória a partir da pasta principal e de um worktree, zip completo e conferido,
memória vazia não deixa zip, subpasta nos dois sítios, falhas só como aviso,
rotação e o que ela nunca pode tocar).

Guião de teste local:

1. Amanhã de manhã, no Explorador do Windows, abrir
   `\\SERVER_LE\_Lanca_Encanto\LancaEncanto\Dep._Orcamentos\Base_Dados_Orcamento\Backup_Martelo_V3\Memoria_Claude`.
   Deve lá estar `memoria_claude_2026-10-05_0300.zip`, ao lado da pasta
   `memoria_2026-10-04` (a cópia feita à mão).
2. Fazer duplo clique no zip: deve mostrar o `MEMORY.md` e os outros ficheiros `.md`.
3. Na mesma pasta `Backup_Martelo_V3`, a cópia da base de dados dessa noite deve
   estar lá como sempre (`martelo_v3_2026-10-05_0300.sql.gz`).

Validação recebida: — (por testar).

## Ferragens para o iMos: ferramentas STEP → DWG + imagem no repositório (2026-10-04)

Pedido do utilizador: separar a união `NIVELADOR_40086` em nivelador esquerdo e
direito (cada um com o seu código PHC, para o mapeamento do custeio nas listagens),
gerando os DWG e as imagens a partir dos STEP da Emuca; e guardar as ferramentas,
porque vão aparecer outros tipos de ferragens para converter.

Entregue na biblioteca do iMos (fora do repositório):
`EMUCA_4030705_NIVELADOR_LEVEL_UP_DIR` e `EMUCA_4030805_NIVELADOR_LEVEL_UP_ESQ`
(`.DWG` em `I:\Library\ConnDWG`, `.jpg` 256×256 em `I:\Library\Info\BITMAPS`), no
mesmo referencial do `GS_SH_6301_RECHTS/LINKS` que a união usava (as três cavilhas
coincidem), simplificados (cavilhas lisas, excêntricos e lingueta refeitos com
primitivas): 622 kB e 574 kB.

No repositório, `scripts/imos_ferragens/` (README com o passo a passo, o que muda
de ferragem para ferragem e as armadilhas da consola OEM do iX CAD):

- `step_para_dwg.ps1` — STEP → DWG com os sólidos soltos + SAT. Explode os blocos
  por passagens (conta-os antes), porque uma seleção vazia encrava a consola.
- `cortes.ps1` — corta o sólido em fatias e grava DXF R12 (é assim que se "vê" a
  peça sem CAD gráfico); avisa se o kernel falhar algum corte.
- `arestas.ps1`, `instalar_na_biblioteca.ps1` (nunca grava por cima; confere
  formato 2018, 256×256 e o hash).
- Python (`python -m scripts.imos_ferragens.<comando>`): `sat` (medir faces/eixos),
  `arame`, `vistas`, `imagem`, `sobrepor`, `ficha_pdf`.
- `exemplos/nivelador_levelup.ps1` — a montagem do nivelador, como modelo.

Validação feita por mim: a cadeia toda corrida de novo a partir dos STEP numa pasta
vazia dá sólidos com o mesmo volume e a mesma caixa dos que foram entregues
(direito 20 252,8923 mm³, esquerdo 20 415,5485 mm³) e a mesma imagem.

Testes automáticos: 19 novos em `tests/test_imos_ferragens.py` (SAT, leitura dos
cortes R12 com normal invertida, furo dentro de região, regiões sobrepostas,
contorno aberto, corte em falta, render, `.ps1` só ASCII, README completo).

Guião de teste local:

1. No iX Organizer → Element Manager → Uniões → _LANCA_ENCANTO → NIVELADORES →
   NIVELADORES_COZINHAS → NIVELADOR_EMUCA_40308_ESQ: no grupo que tinha o desenho
   `GS_SH_6301_links_D8630021017_L`, pôr o DWG novo do esquerdo, sem mexer nos pontos
   de inserção; "Preview Image" = o `.jpg` com o mesmo nome. Igual para o direito
   (no lugar do `rechts`).
2. Aplicar as uniões num módulo superior: as 3 cavilhas devem entrar nos furos Ø10
   da lateral, gancho em cima e virado para a parede; a imagem aparece na lista de
   ferragens. Confirmar que a barra da lingueta (97,5 mm abaixo da cavilha de cima)
   cai no 4.º furo do `4F_10MM_NIVELADOR_Lateral`.
3. Ferramentas: numa janela do PowerShell na pasta do Martelo, correr
   `.\scripts\imos_ferragens\step_para_dwg.ps1 -Step C:\Users\Utilizador\Downloads\40307.step -Pasta C:\Temp\teste_ferragem`
   — deve acabar em ~15 s a listar 8 `3DSOLID` e 1 `SURFACE`, com o aviso da SURFACE.

Validação recebida: — (por testar). Nota: às 21:04 já havia em `ConnDWG` versões
`_R` / `_L` destes DWG gravadas pelo iX CAD (os entregues ficaram como `.bak`).
A pedido dele, as imagens passaram a `_R` / `_L` como os DWG. O DWG
`EMUCA_4030805_NIVELADOR_LEVEL_UP.DWG`, que era igual byte a byte ao `_L`, foi
**movido** para `C:\Users\Utilizador\Downloads`: o `I:` não tem Reciclagem, por isso
não foi apagado. Os `.bak` já não existiam.

## Drawing Views do iMos: análise e propostas de layouts (2026-10-05)

Pedido do utilizador: explorar as "Drawing views" do iMos (plantas, alçados e cortes
automáticos com cotas). Já tinha tentado e nunca chegou a layouts válidos. É **só
análise**: não se mexeu na configuração do iMos nem na obra de teste, que foi lida
a partir de uma cópia.

Entregue no repositório:

- `docs/37_drawing_views_imos.md` — como funcionam (vistas = blocos `imosSect*` com
  camadas `AutoDims`/`ManualDims`/`Label`, princípios de cotagem/anotação/moldura,
  condições), o que o iX 2025 já faz sozinho (saída "Drawing Views" nos Output batches),
  o inventário da configuração atual, o diagnóstico da `APAGAR_03` (8 pontos) e o
  plano F0–F8.
- `docs/imos_drawing_views/Propostas_Layouts_A3.pdf` — 7 folhas A3:
  - índice;
  - diagnóstico com as vistas reais redesenhadas;
  - propostas de planta, alçado e corte;
  - folha única;
  - variante para o cliente.

  As propostas são **maquetas** desenhadas por cima das vistas reais da `APAGAR_03`.
  A verde, em cada folha, aparece a configuração do iMos que a produz.

Guião (leitura, não há código para testar):

1. Abrir o PDF. A folha 0 deve mostrar a planta, o alçado e o corte da `APAGAR_03`
   tal como o iMos os gerou, com os 8 problemas numerados.
2. Folhas 1 a 3: confirmar se o tipo de cotagem (cadeias, distâncias, etiquetas por
   posição + tabela) é o que a LE quer nos desenhos de obra.
3. Escolher por onde começar. A proposta é o alçado: F1 moldura `LE_A3_Obra`, depois
   F2 condições, F3 `LE_Alcado` e F4 `LE_Alcado_Pos`. Fazer cada passo no Element
   Manager, numa obra de teste **nova**.

Validação recebida (05-10, à tarde): o PDF agradou. As folhas 1 a 4 foram aprovadas, com
estes requisitos:

- tudo em A3 horizontal, sem "Lanca Encanto" nem "LE";
- cores por tipo de móvel;
- nome e medidas enquadrados no alçado;
- folha única com perspetiva, planta, alçado, corte e tabela.

Os nomes `LE_*` do plano passaram a `DV_*` (neutros).

### Volta 1 na base de testes `imos_LE_TESTES` (2026-10-05, tarde)

Autorizado pelo Paulo:

- escrever `DV_*` na `imos_LE_TESTES`;
- controlar o iX CAD;
- gravar na obra de teste ORC_260881_2604023 (ele tem cópia);
- copiar `DV_*` novos para `I:\Library\AttDWG`.

A `imos_LE` não foi tocada (só `SELECT`). Ferramentas novas em `scripts/imos_drawing_views/`
(README com a receita). O detalhe e os resultados estão no doc 37, secção 6b.

- **Na base de testes** (pasta `DV_Desenhos` de cada árvore):
  - 10 condições;
  - cotagem `DV_Planta`, `DV_Alcado` e `DV_Alcado_Frentes`;
  - etiquetas `DV_Alcado_Etiquetas`, `DV_Alcado_Etiquetas_Modulos` e `DV_Planta_Etiquetas`;
  - moldura `DV_A3_Obra`;
  - Output batch `DV_Desenhos_Obra`.
- **Em `I:\Library\AttDWG`:**
  - em uso: `DV_Etq_Modulo(_r)`, `DV_Etq_Nome(_r)` e `DV_Etq_Frente`;
  - sem uso, da 1.ª tentativa: `DV_Artigo_Medidas(_r)` e `DV_Frente_Medidas`. Só se
    apagam se o Paulo quiser.
- **Na obra de teste:** a planta e os 2 alçados foram refeitos com as `DV_*` (Refresh view)
  e gravados.
  - A planta e o alçado do fundo já saem como as folhas 1 e 2: cores por tipo, uma cadeia
    de alturas e as etiquetas certas.
  - Os layouts ainda têm a moldura antiga (STANDARD): falta correr o batch.

Guião de teste (iX CAD **aberto**, base `imos_LE_TESTES`):

1. No iX Organizer, abrir o Element Manager e carregar em "Atualizar" (⟳). Em Outputs →
   Output Batches deve aparecer a pasta `DV_Desenhos` com o `DV_Desenhos_Obra` (Modo
   Encomenda). Uma saída "Drawing Views": Layouts & PDF, planta e alçados com `DV_A3_Obra`
   e "Best scale".
2. Abrir o Order Manager, pesquisar `2604023` e escolher **ORC_260881_2604023**. Em Output
   Batches, marcar só `DV_Desenhos_Obra` e carregar em ✓.
3. Resultado esperado:
   - PDF em `C:\IMOS_Output_Batches\DV_Desenhos`;
   - na obra, layouts A3 novos (planta + 1 por parede) com a moldura neutra, legenda
     preenchida (Cliente JF_VIVA, Obra ORC_260881_2604023, Escala 1:N, Folha) e nenhum
     nome de campo a vermelho;
   - etiquetas dos módulos legíveis (texto de ~2,5 mm a 1:20).
4. No alçado da parede do fundo:
   - por baixo, 920 | 660 a azul e 720 a vermelho (coluna);
   - por cima, 1580 a magenta;
   - à direita, uma só cadeia 880 / 620 / 810 (2310);
   - nas portas, L×A ao centro.

**Por verificar:** o passo 2. No 1.º teste o iX CAD fechou-se durante o batch e não foi gerado
nada. Não houve erro no registo do Windows, por isso falta repetir com o iX CAD aberto.

## Drawing Views: batch dos roupeiros, ronda R1 (2026-10-06)

O objetivo final ficou acordado com o Paulo (doc 37, secção 6c): um Output batch por tipo
de obra, com o `IMOS.dwt` e o layout "1" intocados. A R1 criou na `imos_LE_TESTES`:

- o batch **`DV_Roupeiros`**, com as regras próprias `DV_Roup_*` (por agora cópias das de
  obra);
- a moldura **`DV_A3_Roupeiro`**, com uma legenda de 2 linhas:
  - linha 1: Artigo, Nome enc. iMOS, Enc. PHC, Ref. cliente, Obra, Entrega;
  - linha 2: Desenho, Escala, Folha, Desenhador, Data.

O `DV_Desenhos_Obra` ficou como estava.

Guião de teste (iX CAD **FECHADO**, base `imos_LE_TESTES`):

1. No iX Organizer, abrir o Element Manager e carregar em "Atualizar" (⟳).
   - Em Outputs → Output Batches → pasta `DV_Desenhos` devem aparecer o
     `DV_Desenhos_Obra` e o **`DV_Roupeiros`**.
   - Em Molduras deve aparecer a **`DV_A3_Roupeiro`**.
2. Fechar o iX CAD. A APAGAR_15 fica fechada para este teste.
3. No Order Manager, escolher **APAGAR_15**. Em Output Batches, marcar só **`DV_Roupeiros`**
   e carregar em ✓.
4. Resultado esperado em `C:\IMOS_Output_Batches\APAGAR_15_Submittals.pdf` (a cópia anterior
   é substituída):
   - a planta e a Vista 1 com o mesmo desenho e as mesmas cotas que hoje;
   - a legenda nova, com 2 linhas, sem Descrição e sem Cliente;
   - na linha de cima, **Artigo = RP_A_01**, 1571_01_26_JF_VIVA, 1571, 2604023, APAGAR_15
     e 20/10/2026;
   - na linha de baixo, Planta 1 / Vista 1, 1:16, a folha, Paulo e a data de hoje.
5. **Se o campo Artigo ficar vazio**, a legenda está certa mas as folhas de obra não
   preenchem o `IMOSARTICLEPOSITION`. Nesse caso volta-se ao assunto antes da R2.

**Por testar:** tudo (o batch corre no PC do Paulo).

**Resultado (06-10):** a legenda de 2 linhas está certa, mas o Artigo veio vazio.

## Drawing Views: roupeiros, ronda R2 (2026-10-06)

Na `imos_LE_TESTES` (doc 37, secção 6c):

- legenda v2: Artigo = `IMOSARTICLEPOSITIONHIERARCHY` + uma faixa de teste provisória com
  5 campos candidatos;
- alçado: etiqueta do artigo em baixo, por fora, e cotas a 14 mm;
- portas, alçado: L × A com os campos `IMOSPART*`;
- planta: largura das portas e nome do artigo à frente;
- blocos novos `DV_Lbl_PortaLxA(_r)` e `DV_Lbl_PortaL(_r)` em `I:\Library\AttDWG`.

Guião de teste (base `imos_LE_TESTES`):

1. **Teste das casas decimais.** Com a APAGAR_15 aberta no iX CAD, escrever `LUPREC`
   (Enter), `1` (Enter) e gravar (Ctrl+S). Fechar o iX CAD.
2. Element Manager → ⟳. Depois Order Manager → **APAGAR_15** → Output Batches → só
   **`DV_Roupeiros`** → ✓.
3. Em `C:\IMOS_Output_Batches\APAGAR_15_Submittals.pdf`:
   - **Legenda:** ver se o Artigo mostra RP_A_01, e qual dos 5 campos da faixa "teste:"
     traz alguma coisa (anotar o nome e o valor);
   - **Alçado:** a etiqueta "RP_A_01 / 5000x2500x600" está por baixo do roupeiro, fora do
     desenho, com a cota 5000 mais abaixo; nas portas aparece L × A ao centro, por exemplo
     **350.8x2344.4** (se sair 350.79x2344.40, o `LUPREC` não manda);
   - **Planta:** à frente de cada porta, a largura (350.8), e mais à frente RP_A_01, ao
     meio.
4. Se as etiquetas da planta saírem rodadas ou por cima das linhas, mandar o PDF assim
   mesmo.

**Resultado (06-10):**

- a planta com as larguras das portas ficou bem;
- o Artigo e os 5 campos de teste vieram vazios: não há campo de artigo nas folhas de obra;
- as portas saem com 2 casas (350.79), mesmo com `LUPREC` 1.

## Drawing Views: roupeiros, ronda R3 (2026-10-06)

Feito na `imos_LE_TESTES` (doc 37, R3):

- "Porta"/"Gaveta" por cima das medidas das frentes;
- "5000 X 2500 X 600" na etiqueta do artigo;
- na planta, o artigo com Alt/Cmp/Prof;
- no alçado, a cota das paredes em cima;
- a legenda sem a faixa de teste e sem o Artigo.

Guião de teste (iX CAD fechado):

1. Element Manager → ⟳. Depois Order Manager → **APAGAR_15** → Output Batches → só
   **`DV_Roupeiros`** → ✓.
2. No `C:\IMOS_Output_Batches\APAGAR_15_Submittals.pdf`:
   - **Planta:**
     - à frente de cada porta, "Porta" e por baixo 350.79;
     - mais à frente, ao meio, RP_A_01 a preto e por baixo, a azul, Alt: 2500, Cmp: 5000 e
       Prof: 600;
     - a cota azul continua do lado da parede (não há opção para a pôr à frente);
   - **Alçado:**
     - a cota verde das paredes (5000 e os 50) está **em cima**;
     - por baixo do roupeiro está "RP_A_01" e "5000 X 2500 X 600";
     - nas portas, "Porta" e por baixo "350.79 X 2344.40";
     - nas frentes de gaveta, "Gaveta" + medidas;
   - **Legenda:** só 2 linhas, sem a faixa "teste:" e sem a célula Artigo.

**Resultado (06-10):** a planta ficou boa.

- No L, as medidas das portas misturam-se com o desenho.
- Na planta faltam a etiqueta "Planta 1" e os indicadores das vistas: são anotativos a 1:16
  e as folhas têm `ANNOALLVISIBLE` = 0.

## Drawing Views: roupeiros, ronda R4 (2026-10-06)

Feito (doc 37, R4):

- portas em 3 linhas por cima da porta, por fora;
- moldura com `ANNOALLVISIBLE` = 1;
- batch de comparação `DV_Roupeiros_Zoom`;
- etiqueta simples da vista (para instalar);
- regra de corte lateral `DV_Roup_Corte_Lateral`.

Guião de teste:

1. Element Manager → ⟳.
   - Em Dimensioning → Side-view section dimensioning → `DV_Desenhos` → abrir
     **`DV_Roup_Corte_Lateral`**.
   - Na linha 2 (Horizontal carcass parts) confirmar que "Height dim. – Reference" diz
     **Between parts** e que "Offset of shelf to article" diz **Yes**. Se não, corrigir aí e
     dizer-me o valor certo.
2. Com o iX CAD fechado: Order Manager → APAGAR_15 → só **`DV_Roupeiros`** → ✓.
   - **Planta:** aparecem "Planta 1" e os indicadores "1 Vista 1" / "2 Vista 2".
   - **Alçados:** por cima de cada porta, fora do desenho, "Porta / L 359.83 / A 2481.40",
     sem se sobrepor às vizinhas. As cotas verdes ficam mais acima.
3. Depois, só **`DV_Roupeiros_Zoom`** → ✓. O PDF sai em `C:\IMOS_Output_Batches\Zoom`.
   Comparar com o do passo 2: o desenho deve encher mais a folha. Ver se as cotas e as
   etiquetas continuam todas visíveis.
4. **Corte lateral à mão** (iX CAD aberto, APAGAR_15):
   - 2D Drawing views → Create Section → Section type **Side view**;
   - Dimensioning principle **`DV_Roup_Corte_Lateral`**;
   - cortar a coluna do nicho (a do meio, com gavetas e nicho).
   - Esperado: a cadeia preta da altura total e da profundidade; a magenta com rodapé,
     tampos/fundos e rodateto; a vermelha com os nichos.
5. **Etiqueta simples da vista** (opcional, numa obra nova):
   - guardar os 2 ficheiros atuais de `%APPDATA%\imos AG\iX CAD 2025\config\DrawingFlags`;
   - copiar para lá os de `C:\Pasta_Transferencia_Ourem_Calvaria\DrawingFlags_simples`;
   - numa obra **sem vistas** correr o `DV_Roupeiros`;
   - esperado: só "Vista 1" pequeno, à esquerda do desenho, ao nível do chão.

**Resultado (06-10):**

- as etiquetas e os indicadores das vistas aparecem em todas as folhas;
- o Zoom é o preferido;
- o corte lateral fica como está.

## Drawing Views: roupeiros, ronda R5 (2026-10-06)

Feito (doc 37, R5):

- `DV_Roupeiros` com Zoom extents (e o `DV_Roupeiros_Zoom` retirado);
- os valores que o Paulo afinou passam a ser os do script;
- estilos DV_AZUL/MAGENTA/PRETO/VERDE com o texto centrado, sem fundo e ao lado quando não
  cabe.

Guião de teste:

1. **Estilos na APAGAR_15** (iX CAD aberto, obra aberta):
   - abrir `C:\Pasta_Transferencia_Ourem_Calvaria\Estilos_cota_R5\comandos_estilos_APAGAR_15.txt`
     no Bloco de Notas, Ctrl+A, Ctrl+C;
   - clicar na linha de comandos do iX CAD, colar com Ctrl+V e carregar em Enter se ficar à
     espera;
   - Ctrl+S e fechar o iX CAD;
   - em alternativa, à mão no Dimension Style Manager, nos 4 estilos:
     - **Text:** Vertical Centered, Horizontal Centered, Fill None;
     - **Fit:** "Text" + "Beside the dimension line" e "Suppress arrows" desligado.
2. **Para as obras novas:** guardar o `%APPDATA%\imos AG\iX CAD 2025\config\imosBlocks.dwg`
   atual e copiar por cima o de `Estilos_cota_R5`.
3. Element Manager → ⟳ (o `DV_Roupeiros_Zoom` desaparece). Depois Order Manager →
   APAGAR_15 → só **`DV_Roupeiros`** → ✓.
4. No `C:\IMOS_Output_Batches\APAGAR_15_Submittals.pdf`:
   - o desenho enche a folha, com escalas como 1:19.9;
   - as cotas têm o texto **ao meio da linha**, sem fundo branco;
   - os "50" pequenos ficam **ao lado**, com a linha prolongada, sem linha de chamada;
   - continuam as posições afinadas pelo Paulo (portas por cima, artigo da planta no canto
     da frente).

**Resultado (06-10):** ficou bem. O DV_PRETO só mudou depois de o Paulo o mudar à mão na
obra, e o DV_VERMELHO deve ficar igual aos outros.

## Drawing Views: roupeiros, ronda R6 (2026-10-06)

Feito (doc 37, R6):

- DV_VERMELHO centrado como os outros;
- folha com a perspetiva pelo Document Manager: princípio `DV_Roup_Perspetiva` + moldura
  `DV_A3_Roup_Persp`.

Guião de teste:

1. **Estilos:**
   - na APAGAR_15 aberta, colar na linha de comandos o
     `Pasta_Transferencia\Estilos_cota_R6\comandos_estilos_APAGAR_15.txt` (Ctrl+A/Ctrl+C no
     Bloco de Notas, Ctrl+V na linha de comandos) e Ctrl+S;
   - para as obras novas, copiar o `imosBlocks.dwg` da mesma pasta para o
     `config\imosBlocks.dwg` (por cima do da R5).
2. **Perspetiva à mão** (primeiro teste):
   - Element Manager → ⟳;
   - no iX CAD com a APAGAR_15: DESIGN → separador Output → Document Manager → escolher
     **`DV_Roup_Perspetiva`** → Apply → selecionar tudo (`ALL` + Enter);
   - esperado em `I:\Factory\Imorder\APAGAR_15\DOC\`: `DV_Perspetiva_3D` em PDF e em DWG,
     com o L inteiro em 3D (Realistic), na folha A3 com a legenda de 2 linhas.
3. **Se estiver bem:** Element Manager → Output batches → `DV_Desenhos` → **`DV_Roupeiros`**
   → acrescentar a saída **"Document Manager 2.0"** com o princípio `DV_Roup_Perspetiva`
   → Guardar. Depois disso eu leio o tipo na base e passo-o para o script.

**Resultado (06-10):** a perspetiva saiu (`APAGAR_15\DOC\DV_Perspetiva_3D`), mas o Paulo
vai usar os Document Managers que já tem. O `DV_Roup_Perspetiva` e a moldura
`DV_A3_Roup_Persp` foram retirados da base, e o `.dwt` da pasta TEMP do iX CAD foi apagado,
tudo a pedido dele. Os estilos (passo 1) continuam por testar.

## Drawing Views: textos e cotas à mão, ronda R7 (2026-10-06)

Feito (doc 37, R7):

- estilos de texto anotativos `DV_Texto` (2,5 mm de papel, camada preta) e `DV_Titulo` (5 mm,
  camada azul);
- Model a 1:20;
- cota atual `DV_VERMELHO`;
- comandos para a APAGAR_15 e um `IMOS.dwt` candidato em `Pasta_Transferencia\Estilos_R7`.

Guião de teste (A primeiro; B só se A ficar bem):

**A. Na APAGAR_15**

0. **imosBlocks:** copiar `Pasta_Transferencia\Estilos_cota_R6\imosBlocks.dwg` para
   `%APPDATA%\imos AG\iX CAD 2025\config\` (por cima do de 05-10). O que está em
   `config\DrawingFlags\` não é usado.
1. **Colar os comandos:**
   - na APAGAR_15, no separador **Model**, abrir
     `Pasta_Transferencia\Estilos_R7\comandos_R7_APAGAR_15.txt` no Bloco de Notas;
   - Ctrl+A, Ctrl+C, clicar na linha de comandos, Ctrl+V e Enter.
   - Esperado:
     - nenhum "Unknown command";
     - a última linha diz que o `DV_Texto` é o estilo de texto atual;
     - na barra de baixo, a escala de anotação está em 1:20;
     - a lista de cotas mostra `DV_VERMELHO`.
2. **Texto novo:**
   - camada `DV_Texto`, MTEXT "TESTE TEXTO". Esperado: no Model com ~50 mm de altura, preto
     na folha;
   - camada `DV_Titulo`, estilo `DV_Titulo`, "TESTE TITULO". Esperado: ~100 mm, azul.
3. **Cota à mão** (DIMLINEAR numa porta). Esperado: vermelha, número no meio da linha, sem
   linha de chamada.
4. **Textos que já existem:** selecionar o título `_01_26_JF_VIVA_()` → Propriedades → Estilo
   `DV_Titulo`. Se a "Altura do texto no papel" não ficar 5, escrever 5. Fazer o mesmo à lista
   de materiais com `DV_Texto` e 2,5.
5. **Layouts `1` e `1 (2)`** (ou voltar a correr o teu Document Manager):
   - esperado: o texto com a altura das letras da legenda (2,5 mm), o título com o dobro, e
     as cotas pequenas como as automáticas;
   - imprimir o PDF e ver se se lê bem;
   - no `1 (2)` (escala 1:25,6, fora da lista) podem sair um pouco mais pequenos: dizer-me.
6. Ctrl+S.

**B. Obras novas** (só depois de A):

7. Abrir no iX CAD o `Pasta_Transferencia\Estilos_R7\IMOS.dwt` (Abrir → tipo .dwt). Os 2
   textos aparecem enormes: é de propósito. Fazer o passo 4 nesses 2 textos e Ctrl+S.
8. Fechar o iX CAD. Em `config\`, mudar o nome do `IMOS.dwt` para `IMOS_antes_R7.dwt` e copiar
   para lá o novo.
9. Criar uma obra de teste (APAGAR_16). Esperado:
   - estilo de texto `DV_Texto`, cota `DV_VERMELHO` e escala 1:20 já escolhidos;
   - os 2 textos com tamanho normal no Model e no layout `1`.

**Resultado (06-10):**
- o imosBlocks da R6 está no `config\`;
- o Paulo instalou o IMOS.dwt da R7;
- o `-STYLE` não existe no iX CAD: os estilos de texto só vêm pelo IMOS.dwt;
- pediu que o `IMOS_Text35` (a cota que usa no Model) fique à escala dos DV_* → R8.

## Drawing Views: IMOS_Text35 e IMOS.dwt para o ciclo completo, ronda R8 (2026-10-06)

Feito (doc 37, R8):

- cota `IMOS_Text35` com as medidas e o comportamento dos `DV_*`. Continua vermelha, com setas
  e 1 casa decimal, e é a cota atual;
- os 2 textos do Model do IMOS.dwt com 5 e 2,5 mm de papel;
- ficheiros em `Pasta_Transferencia\Estilos_R8`.

Guião de teste (ciclo completo):

1. Fechar o iX CAD. Em `%APPDATA%\imos AG\iX CAD 2025\config\`, mudar o nome do `IMOS.dwt`
   (o da R7) para `IMOS_R7.dwt` e copiar para lá o `Estilos_R8\IMOS.dwt`.
2. Abrir o iX CAD e criar uma **obra nova**. Esperado no Model:
   - o título azul e a lista de materiais do tamanho de sempre (~100 e ~50 mm);
   - a escala de anotação em 1:20;
   - o estilo de texto `DV_Texto`;
   - a cota `IMOS_Text35`.
3. Desenhar os roupeiros como sempre. Cotar à mão com o `IMOS_Text35` (esperado: vermelha,
   texto ~50 mm no Model, setas, número ao meio, sem linha de chamada). Escrever com MTEXT e
   `DV_Texto` / `DV_Titulo` (camadas `DV_Texto` / `DV_Titulo` para a cor).
4. Correr o batch `DV_Roupeiros`, o teu Document Manager e os layouts `1`. Esperado: em todas
   as folhas e no PDF:
   - texto e cotas à mão com a altura das letras da legenda (~2,5 mm);
   - o título com 5 mm;
   - nada gigante.
5. Dizer o que ficou grande, pequeno ou fora do sítio, com o nome do layout.

**Resultado (06-10):**
- na APAGAR_16 o PDF do batch saiu vazio e a escala da legenda era 1:447154471544715520;
- causa: a etiqueta simples da vista (R4) não tem geometria → R9;
- o Paulo vai passar ele as DV_* para a `imos_LE` pelo Element Manager.

## Drawing Views: PDF vazio corrigido, ronda R9 (2026-10-06)

Feito (doc 37, R9): os blocos simples `imosLabelElevation` e `imosLabelPlanview` levam 2
pontos na camada Defpoints, que não imprime. Assim o iMos volta a pô-los junto à vista e não
em 1E20.

Guião de teste:

1. Fechar o iX CAD. Copiar os 2 DWG de `Pasta_Transferencia\DrawingFlags_simples_v2` para
   `%APPDATA%\imos AG\iX CAD 2025\config\DrawingFlags\` (por cima dos da R4).
2. **APAGAR_16:**
   - abrir;
   - no Bloco de Notas, abrir `1_redefinir_alcado.txt`, Ctrl+A, Ctrl+C;
   - Ctrl+V na linha de comandos e Enter. Quando pedir o ponto de inserção, carregar **Esc**;
   - fazer o mesmo com `2_redefinir_planta.txt`;
   - correr outra vez o batch `DV_Roupeiros`.
3. Esperado:
   - o PDF com a planta e os alçados;
   - na legenda, a escala com 1 casa decimal (ex.: `1:19.6`);
   - o "Planta 1" / "Vista 1" junto ao desenho.
4. (Alternativa ao passo 2) criar uma obra nova, que já apanha os blocos novos.

**Resultado (06-10):** na APAGAR_17 o PDF saiu certo (3 folhas, escala 1:17.6 / 1:14.2 /
1:20.4). O R9 está no GitHub.

## Drawing Views: etiquetas livres das cotas e desenho maior, ronda R10 (2026-10-06)

Feito (doc 37, R10):

- a 1.ª cota do alçado dos roupeiros passa de 9 para 14 mm (aplicado na `imos_LE_TESTES`);
- os pontos invisíveis da etiqueta da vista ficam só à volta do texto (`DrawingFlags_simples_v3`).

Guião de teste:

1. Fechar o iX CAD. Copiar os 2 DWG de `Pasta_Transferencia\DrawingFlags_simples_v3` para
   `config\DrawingFlags\` (por cima dos da v2).
2. Abrir a APAGAR_17:
   - colar `1_redefinir_alcado.txt` na linha de comandos, Enter e **Esc** no ponto;
   - o mesmo com `2_redefinir_planta.txt`;
   - Element Manager → ⟳ (para ler a cota a 14).
3. Correr o batch `DV_Roupeiros` e comparar com o PDF anterior. Esperado:
   - nos alçados, a cota verde de cima fica acima das etiquetas "Porta";
   - o "RP_A_0x / L X A X P" fica entre o desenho e a cota azul, sem lhe tocar;
   - menos espaço vazio à esquerda e em baixo; o desenho um pouco maior;
   - o "Planta 1" / "Vista 1" junto ao desenho.
4. **Se a etiqueta da vista aparecer num sítio estranho:** voltar a copiar os da v2 e dizer-me.
5. Se ficar bem: na `imos_LE`, Element Manager → cotagem do alçado `DV_Roup_Alcado` →
   distância da 1.ª cota = 14. Copiar os DWG da v3 para o `DrawingFlags` dos outros PCs.
6. **Cotas com o texto por cima e linha de chamada** (pedido do Paulo durante a R10):
   - com o iX CAD fechado, em `config\`, mudar o nome do `IMOS.dwt` para `IMOS_1456.dwt` e
     copiar os `Pasta_Transferencia\Estilos_R10\IMOS.dwt` e `imosBlocks.dwg` para lá;
   - numa obra nova, cotar uma porta estreita com o `DV_VERMELHO`. Esperado: o número sai por
     cima, com linha de chamada; o `IMOS_Text35` faz o mesmo;
   - nas obras já abertas (APAGAR_17) os estilos são os da obra: ficam como os deixaste.

**Resultado (06-10, APAGAR_01):** as etiquetas já não tocam nas cotas. Pedidos novos → R11.

## Drawing Views: "Vista 1" abaixo do chão e portas "A / L", ronda R11 (2026-10-06)

Feito (doc 37, R11):

- a etiqueta "Vista 1" / "Vista 2" dos alçados desce para baixo da linha do chão
  (`DrawingFlags_simples_v4`);
- portas e gavetas com "Porta / A / L" (altura em cima): blocos `DV_Lbl_Porta_AL` /
  `DV_Lbl_Gaveta_AL` na biblioteca, aplicado na `imos_LE_TESTES`.

Guião de teste:

1. Fechar o iX CAD. Copiar os 2 DWG de `Pasta_Transferencia\DrawingFlags_simples_v4` para
   `config\DrawingFlags\`.
2. Abrir a APAGAR_01 (já com o 3.º roupeiro de 2798):
   - colar `1_redefinir_alcado.txt` na linha de comandos, Enter e **Esc** no ponto;
   - colar `2_redefinir_planta.txt` da mesma maneira;
   - Element Manager → ⟳.
3. Correr o batch `DV_Roupeiros`. Esperado:
   - nos alçados, o "Vista 1" fica por baixo da linha do chão, sem tocar nas cotas da
     esquerda;
   - as portas mostram "Porta", por baixo "A 2561.40" e por baixo "L 412.33".
4. Se ficar bem, na `imos_LE`:
   - Element Manager → etiquetas `DV_Roup_Alcado_Etiquetas` → bloco das portas
     `DV_Lbl_Porta_AL` e das gavetas `DV_Lbl_Gaveta_AL`;
   - copiar os DWG da v4 para o `DrawingFlags` dos outros PCs.

## Drawing Views: nome do artigo a vermelho, ronda R12 (2026-10-06)

Feito (doc 37, R12):

- na planta, o nome do artigo e o valor do Cmp saem a vermelho;
- no alçado, o nome do artigo sai a vermelho e as medidas a azul;
- a posição do artigo de chão que o Paulo afinou (700 / −300) passou para o script.

Guião de teste:

1. Element Manager → ⟳.
2. Na APAGAR_01, correr o batch `DV_Roupeiros`. Esperado:
   - na planta, "RP_A_01(b)" a vermelho, por baixo "Alt:" azul, "Cmp: 2585" com o número a
     vermelho e "Prof:" azul, no sítio onde o puseste;
   - nos alçados, "RP_A_01(a)" a vermelho e "2435 X 2592 X 600" a azul.
3. Se ficar bem, na `imos_LE`, Element Manager:
   - em `DV_Roup_Planta_Etiquetas`, os blocos `DV_Lbl_Artigo_Planta_NV`;
   - em `DV_Roup_Alcado_Etiquetas`, o bloco `DV_Lbl_Artigo_Azul_NV`.

**Correção (06-10):** o artigo fica TODO a vermelho:
- alçado com o `DV_Lbl_Artigo_Verm`;
- planta com o `DV_Lbl_Artigo_Planta_Verm`;
- os `_NV` saíram.

## Drawing Views: DV_Roupeiros na imos_LE e limpeza da AttDWG (2026-10-06)

Feito (doc 37):

- o batch `DV_Roupeiros` e tudo o que usa foi copiado da `imos_LE_TESTES` para a **`imos_LE`**
  (`publicar_roupeiros.py`), conferido; o `DV_Desenhos_Obra` e as regras dele não foram;
- 28 blocos `DV_*` sem uso saíram de `I:\Library\AttDWG` para
  `Pasta_Transferencia\AttDWG_DV_sem_uso`.

Guião de teste:

1. Element Manager **ligado à `imos_LE`** → ⟳. Em Output Batches → `DV_Desenhos` deve
   aparecer só o `DV_Roupeiros`. As regras `DV_Roup_*`, a moldura `DV_A3_Roupeiro` e as
   condições `DV_*` devem estar nas pastas `DV_Desenhos`.
2. Numa obra (base oficial), correr o batch `DV_Roupeiros`. Esperado: o mesmo PDF que na
   base de testes, com o artigo todo a vermelho na planta e nos alçados.
3. Nos outros PCs que vão usar: copiar para `config\` o `IMOS.dwt` e o `imosBlocks.dwg`
   (`Estilos_R10`), e para `config\DrawingFlags` os DWG de `DrawingFlags_simples_v4`.
4. Se em uns dias nada se queixar da falta de um bloco, apagar a pasta `AttDWG_DV_sem_uso`.

## Lista Material: ResumoOrlas com REF_CLIENTE em F e «stock/enc» (2026-10-07)

O Paulo mudou o separador `ResumoOrlas` do modelo `Lista_Material_IMOS_MARTELO.xltm`. Os
títulos da tabela passaram a ser `stock/enc`, `Larg X Esp` e `Obs.`, e o REF_CLIENTE
passou para F1. A macro que gera o resumo tinha os títulos antigos escritos no código.

Feito:

- a macro `modResumoOrlas` passou a ter fonte no repositório (`scripts/vba/modResumoOrlas.bas`),
  e o `atualizar_macros_modelo_lista_material.py` passou a escrevê-la no modelo;
- REF_CLIENTE em **F1**, valor em **F2**. Numa obra antiga com o REF_CLIENTE em H1/H2,
  o H1/H2 é limpo;
- títulos: `Material | Nome_Orlas | ML_QT | stock/enc | Marca / Ref. | Larg X Esp | ML | Obs.`,
  com as larguras do modelo;
- cada linha com orla leva `stock/enc`. O que foi escrito à mão nessa coluna fica, menos o
  antigo `enc`, que passa a `stock/enc`. As obras antigas continuam a ser lidas pelos
  títulos antigos (`enc`, `Entrada Orlas`);
- a análise de custo do Martelo lê o `Larg X Esp` sem olhar a maiúsculas. Sem isto, as
  orlas das obras novas ficavam sem largura;
- foi escrito no modelo do servidor a 07-10 às 18:04, com cópia
  `Lista_Material_IMOS_MARTELO_backup_20261007_180455.xltm`. Numa cópia, o projeto VBA
  compila sem erros. Numa cópia da 1699, a macro deu as mesmas 6 linhas e os mesmos ML.

Guião de teste:

1. Produção → selecionar uma obra nova → **«Lista Material_IMOS»**, que cria o Excel a partir
   do modelo. Importar o IMOS como de costume, até a `LISTAGEM_CUT_RITE` ter peças com orlas.
2. No Excel, separador **LISTAGEM_CUT_RITE** → botão **«Calculo Orlas»**. Esperado no
   separador **ResumoOrlas**:
   - B1 «Cliente», E1 «ENC_PHC», **F1 «REF_CLIENTE»**; na linha 2 o cliente, a encomenda e
     **o REF_CLIENTE em F2**. H1/H2 vazios;
   - títulos da tabela na linha 3: `Material | Nome_Orlas | ML_QT | stock/enc | Marca / Ref. |
     Larg X Esp | ML | Obs.`;
   - em **todas** as linhas com orlas, a coluna E diz **`stock/enc`**; `Larg X Esp` no formato
     `22 x 1.0`.
3. Na coluna E, trocar uma linha para `stock`, escrever algo em `Obs.` e carregar outra vez
   em «Calculo Orlas». Esperado: o `stock` e a observação continuam lá.
4. Numa obra antiga (Excel criado antes de 07-10), nada muda: a macro está dentro de cada
   Excel e só as obras criadas a partir de agora têm a nova.
5. Gravar o Excel. Produção → a mesma obra → «Lista Material_IMOS» → janela «Análise da Lista
   Material» → separador **«Custo de produção (parcial)»**. Esperado: as orlas do
   ResumoOrlas aparecem com a largura (22, 25…), como antes.

## Enviar CUT-RITE: sem o Excel escondido (2026-10-07)

O envio para o CUT-RITE lê a `LISTAGEM_CUT_RITE` diretamente do ficheiro. Se essa leitura
falhasse, havia um plano B, trazido do V2: abrir o Excel escondido e correr as macros
`GERAR_ResumoOrlas` e `Copia_Listagem_Software_Cut_Rite`. As duas abrem mensagens, e a
segunda abre sempre «Listagem copiada para a memória!». Com o Excel invisível, ninguém
carregava no OK e o envio ficava parado no passo «A preparar a listagem CUT-RITE».

Feito:

- o plano B saiu (`cutrite_service.py`). Se o Martelo não conseguir ler a Lista Material,
  aparece uma janela «Enviar CUT-RITE» com o motivo e a linha de estado diz «Falha ao enviar
  para o CUT-RITE.». O motivo é «Grave e feche o Excel da obra e tente outra vez», com o
  caminho do ficheiro e o detalhe do erro;
- se faltar o separador `LISTAGEM_CUT_RITE`, a mensagem diz isso mesmo;
- o caso normal não muda. A 1715 lê-se bem (32 linhas), mesmo com o Excel aberto.

Guião de teste:

1. Produção → selecionar a obra 1715 → preencher o «Nome Plano CUT-RITE» → botão
   **«CUT-RITE»**. Esperado: igual a antes, o CUT-RITE recebe as peças.
2. Teste do erro (numa cópia, nunca na obra real): copiar uma Lista Material para uma obra
   de teste, abri-la no Bloco de Notas, apagar tudo e gravar. Produção → essa obra → botão
   **«CUT-RITE»**. Esperado: em poucos segundos, a janela «Enviar CUT-RITE» com «Nao
   consegui ler a Lista Material para o CUT-RITE. Grave e feche o Excel da obra…» e o
   caminho do ficheiro. O envio não fica parado e o Excel não aparece nos processos do
   Gestor de Tarefas.

## Produção: campo «Pesquisar» mais certeiro (2026-10-08)

O Paulo achava que a pesquisa da Produção nem sempre devolvia obras ligadas ao que escrevia.
Testado com as 623 obras da base dev, havia três problemas, e nenhum era a «consola» do print:

- **os sinónimos do «meu perfil» estragavam tudo.** Cada palavra de uma linha do perfil valia
  por todas as outras, incluindo «a», «de», «na». A linha «roupeiro; abrir; correr; …;
  cozinha | termos de móvel/artigo que uso na pesquisa» fazia `roupeiro`, `cozinha`, `cama`
  e `mesa` devolverem **as 623 obras**; «a Viva … | MÓVEIS J.F. VIVA» fazia `viva` apanhar
  qualquer obra com a palavra «a» ou de outro cliente «Móveis…» (372 obras);
- **as frases não funcionavam:** `obras da viva com consola` obrigava cada obra a ter «obras»,
  «da» e «com», e dava 0;
- **o pedaço de palavra apanhava o meio das palavras:** `laca` encontrava «contraplacado» e
  «instalacao», `porta` encontrava «transportadora», `aro` encontrava «claro».

A 1418 do print estava certa: «consola» está na **descrição do orçamento** («…1 roupeiro
consola 2 gavetas…»), que a pesquisa lê mas o detalhe da obra não mostra.

Feito (motor partilhado com os Orçamentos e o assistente):

- sinónimos frase a frase: «guarda-fatos» é uma forma com duas palavras, que só conta se a
  obra tiver as duas; «a Viva» é «viva». Linhas com mais de 6 formas são listas de
  vocabulário e já não contam como sinónimos (no perfil dele: a lista de 19 termos de
  móveis, «lacar; verniz; …; velatura» e «Guarnições…»);
- palavras de ligação e pedidos («de», «da», «com», «obras», «quero ver», «mostra»,
  «cliente»…) são ignoradas na pesquisa;
- pedaço de palavra só pelo **início** («roup» → roupeiro, «cancu» → cancun); os números
  continuam a valer pelo meio («877» → 260877);
- letras coladas a números separam-se («4gavetas» → «4 gavetas»);
- o `%` já funcionava e continua: `consola%gavetas` = as duas palavras, em qualquer campo;
- a linha de estado diz **onde** a pesquisa encontrou a obra selecionada: «Pesquisa
  encontrada em: Descrição produção, Notas 1.»;
- **a pesquisa deixou de ler a descrição do orçamento** (decisão do Paulo, 08-10): procura
  só nos dados da produção, os campos que se veem no menu. Com isso a 1418 sai de
  `consola`.

Antes → depois (base dev, 623 obras): `roupeiro` 623 → 294; `cozinha` 623 → 136; `viva`
372 → 132; `laca` 233 → 163; `obras da viva com consola` 0 → 8; `consola` 11 → 10 (a 1418 saiu).

Guião de teste (olhar para a etiqueta: BASE REAL ou dev):

1. Produção → «Limpar filtros» → desligar «As minhas obras» → Pesquisar: `cozinha`.
   Esperado: só obras com «cozinha» num campo; já não aparecem as obras todas (rodapé
   «N de 755» bem abaixo de 755).
2. Pesquisar: `consola`. Esperado: a **1418 já não aparece** (só tinha «consola» na
   descrição do orçamento).
3. Clicar na **0837**. Esperado: na linha de estado, «Pesquisa encontrada em: Descrição
   produção, Notas 1.».
4. Pesquisar: `obras da viva com consola`. Esperado: as obras da J.F. Viva do passo 2
   (antes dava 0).
5. Pesquisar: `consola%gavetas`. Esperado: só obras que têm as duas palavras.
6. Pesquisar: `laca`. Esperado: obras com lacagem/lacado/lacar; nenhuma só por
   «contraplacado».
7. Pesquisar: `viva`. Esperado: obras da J.F. Viva (ou com «viva» escrito); já não
   aparecem obras de outros clientes «Móveis…».
8. Apagar a pesquisa (✕). Esperado: a linha de estado deixa de dizer «Pesquisa encontrada
   em».

## Pesquisa IA copiável, Subsídio de Alimentação e menu IMOS IX (2026-10-10)

Três pedidos do Paulo no mesmo dia (maqueta do IMOS IX aprovada antes de programar).

**1. Pesquisa IA: copiar texto.** Nas tabelas só de leitura não dava para apanhar um
pedaço de texto: a linha inteira ficava selecionada e o Ctrl+C levava só a célula onde se
tinha clicado, sem se ver qual. Agora (ajudante `app/ui/helpers/tabela_copiavel.py`, nas 6
tabelas da Pesquisa IA): seleção célula a célula como no Excel; Ctrl+C copia o que está
selecionado (várias células saem com tabulações, prontas para o Excel); botão direito com
«Copiar», «Copiar a linha inteira» e «Copiar a tabela toda (com títulos)»; e a barra
**«Texto da célula:»** por cima dos separadores mostra o texto completo da célula escolhida,
para selecionar só uma parte (como a barra de fórmulas do Excel). A resposta IA também se
seleciona com Shift+setas.

**2. Registo de Horas: Subsídio de Alimentação.** Regra (respostas dele de 10-10): só nos
dias fora do horário normal — sábado, domingo, feriado e dia de férias trabalhado —,
**1,25 € por hora inteira**, máximo **10 € por dia**; dias úteis não contam, mesmo com horas
extra. Coluna «Subs. Alimentação» no ecrã, no PDF e na janela de envio; linha própria no
resumo e no email do dia 2, à parte do total de horas. Doc 36.

**3. Menu IMOS IX › Traduções do iX.** Substitui o `AtualizaIMOSMsgPTG.exe` (feito para o
iX 2023): lê o Excel `I:\imos_msg.xlsx`, compara com o `imos.msg` do iX deste PC, pede para
fechar o iX CAD e o Organizer, faz **sempre a cópia** do `imos.msg` antes de gravar e mostra
linha a linha o que mudou. Aviso ao entrar no Martelo quando o PC tem traduções por aplicar.
Acesso novo «IMOS IX», que nasce desligado. Doc 38.

Guião de teste (a app corre do `main` da pasta principal; reiniciar o Martelo):

*Pesquisa IA*

1. Orçamentos › Pesquisa IA → Pesquisar: `dobradiça x91` → separador **PHC**.
2. Clicar na célula «DOBRADIÇA 90ºC/ FECHO SUAVE X91». Esperado: a barra «Texto da célula:»
   mostra o texto completo.
3. Na barra, arrastar o rato só sobre `FECHO SUAVE` → Ctrl+C → colar no Bloco de Notas.
   Esperado: `FECHO SUAVE`.
4. Na tabela, clicar em `FF00495` e Ctrl+C → colar. Esperado: só `FF00495`.
5. Arrastar de `FF00495` até ao preço da mesma linha → Ctrl+C → colar no Excel. Esperado:
   cada valor na sua coluna.
6. Botão direito numa linha → «Copiar a tabela toda (com títulos)» → colar no Excel.
   Esperado: títulos na 1.ª linha e todos os artigos por baixo.
7. Na Resposta IA (à direita), selecionar uma frase → Ctrl+C → colar. Esperado: a frase.

*Registo de Horas* (fazer num mês de teste ou apagar os dias depois)

8. Registo de Horas → duplo clique num **sábado** → 4 horas → Guardar. Esperado: coluna
   «Subs. Alimentação» = `5,00 €`.
9. Duplo clique num **domingo** → 9 horas. Esperado: `10,00 €` (máximo do dia).
10. Um dia de **Férias** com 2h30. Esperado: `2,50 €` (só horas inteiras).
11. Um dia útil com 8h–17h + 20h–23h. Esperado: coluna vazia (dias úteis não contam).
12. No «Resumo do mês», a linha a ocre «Subsídio de alimentação» = soma dos dias
    (17,50 € com os passos 8–10).
13. «Folha em PDF». Esperado: coluna «Subs. Alim.» e a linha do subsídio no fim do resumo.
14. «Enviar à contabilidade…» (só ver, Cancelar). Esperado: coluna nova na tabela, linha no
    resumo e «• Subsídio de alimentação: …» no texto do email.

*Menu IMOS IX*

15. Entrar como **admin** → Configurações → Utilizadores e Acessos → coluna **«IMOS IX»** →
    marcar para o `paulo` → Guardar. Sair e entrar como `paulo`.
16. Esperado: na barra da esquerda, **IMOS IX** com o logótipo do iX, entre Produção e
    Registo de Horas.
17. IMOS IX → separador «Traduções do iX». Esperado: «Ficheiro do iX» =
    `C:\Program Files\imos AG\iX CAD 2025\BIN\MSG\imos.msg`, «✓ Encontrado: iX CAD 2025»;
    fichas do iX CAD/Organizer (aberto/fechado, conforme estiverem); «Excel: 19
    traduções»; «19 já certas» — este PC já tem tudo aplicado; linha de estado «Tudo
    certo…».
18. Testar com o ficheiro de teste (cópia de julho, em
    `Documentos\Teste_traducoes_iX\imos.msg`): «Procurar…» → escolher esse ficheiro.
    Esperado: «✓ Escolhido à mão neste PC», **4 por aplicar** em cima da tabela (1220
    Descrição → Materiais Usados, 6128, 10279, 18012) e o botão «Encontrar sozinho».
19. Com o iX CAD aberto → «Aplicar traduções». Esperado: janela «Feche o iX CAD e o iX
    Organizer» com «aberto»; «Continuar» desligado. Fechar os dois programas. Esperado: a
    janela passa sozinha a «fechado» e «Continuar» liga-se → Continuar.
20. Esperado: janela com o progresso: cópia `imos.msg.copia_2026-10-10_…`, as 4 linhas
    «antes → depois», «gravado e confirmado», resumo «4 alterada(s) · 15 já estavam
    certas». «Abrir pasta da cópia» abre a pasta de teste com a cópia.
21. Fechar. Esperado: «0 por aplicar», linha de estado «4 tradução(ões) aplicada(s)…».
    Carregar outra vez em «Aplicar traduções». Esperado: «Nada para aplicar» e nenhuma
    cópia nova.
22. «Repor uma cópia…» → escolher a cópia de hoje → Repor esta cópia → Sim. Esperado:
    volta a «4 por aplicar»; na pasta ficam as duas cópias (nenhuma apagada).
23. «Encontrar sozinho». Esperado: volta ao ficheiro do iX CAD 2025, «19 já certas».
24. Desmarcar «Avisar ao entrar no Martelo…». Esperado: linha de estado «Aviso
    desligado…». Voltar a marcar.

**Testado pelo Paulo a 10-10-2026** (IMOS IX na base real): «ficou muito bom e prático».
Pediu a seguir:

### Larguras das colunas nas Traduções do iX + ícones em todos os menus (2026-10-10)

- **Traduções do iX:** as 4 colunas ajustam-se arrastando a divisão dos títulos e a largura
  fica guardada por utilizador neste PC (o mesmo `ligar_persistencia_larguras` dos outros
  menus, chave `imos_ix_traducoes`). A coluna «Estado» enche o resto da tabela.
- **Barra lateral:** cada menu tem o seu ícone, como o do IMOS IX («fica mais fácil de
  identificar»). 14 ícones novos `app/ui/assets/icons/nav_*.svg`, no estilo dos botões
  (bege e castanho); a Ajuda usa o `ajuda.svg` que já existia; o IMOS IX mantém o logótipo
  do iX. Na linha selecionada o ícone vai sobre um quadradinho bege (os traços castanhos
  desapareciam no castanho da seleção). Lista em `MainWindow._ICONES_NAV`; um teste obriga
  a que todos os menus tenham ícone.

Guião de teste (reiniciar o Martelo):

1. Olhar para a barra da esquerda. Esperado: todos os menus com ícone — casa (Início),
   ponto de interrogação (Ajuda), folha com € (Orçamentos), barras (Dashboard), folha com
   lupa (Auditoria de Custeio), caixa (Arquivo V2), placas empilhadas (Matérias-Primas),
   lupa com estrela (Pesquisa IA), duas pessoas (Clientes), fábrica (Produção), caixa de
   encomenda (Encomendas PHC), barras das fases (Ponto Situação), triângulo de aviso
   (Ocorrências), logótipo do iX (IMOS IX), relógio (Registo de Horas), roda dentada
   (Configurações).
2. Clicar em Registo de Horas. Esperado: na linha selecionada (castanha) o relógio vê-se
   sobre um quadradinho bege.
3. IMOS IX › Traduções do iX: arrastar a divisão entre «Texto que o iX mostra agora» e
   «Texto da empresa (Excel)» para a esquerda. Esperado: a coluna estreita, as outras
   ajustam-se e «Estado» enche o fim.
4. Ir a outro menu, sair do Martelo e voltar a entrar como `paulo` → IMOS IX. Esperado: as
   larguras ficaram como as deixou.
5. Entrar com outra conta no mesmo PC. Esperado: essa conta vê as larguras de origem.

## Orçamentos: descrições pré-definidas no Info 1 e Info 2 (2026-10-11)

O Paulo usa o Info 1 e o Info 2 do orçamento para indicar os materiais («INTERIORES MLM
LINHO CANCUN», «FRENTES MDF BRANCO») e escrevia-os à mão. Esses textos já existem nas
**descrições pré-definidas** que se usam na descrição dos items; pediu para ter o mesmo
menu nos orçamentos.

Feito:

- **Novo Orçamento** e **Editar Orçamento**: botão **«Descrições…»** à direita do Info 1 e do
  Info 2. Abre o mesmo menu dos items (a mesma lista, de cada utilizador) e acrescenta no
  fim do campo as descrições marcadas, **uma por linha e sem o «-»/«*» nem a tabulação**
  que levam na descrição do item. Uma linha que o campo já tenha não se repete. As duas
  janelas ficaram um pouco mais largas (540) para o botão não roubar espaço ao texto.
- **Menu das descrições:** o título diz para onde vai o texto («Descrições pré-definidas →
  Info 1»; nos items «→ Descrição»); linha de estado nova em baixo («Marque…» / «2
  descrições marcadas — «Inserir» acrescenta-as ao campo «Info 1».»); dicas em todos os
  botões; e **adicionar ou editar uma descrição já não tira as marcas** às que estavam
  marcadas (antes, tinha de se marcar tudo outra vez).
- Componente partilhado: `app/ui/widgets/campo_descricoes_predefinidas.py`. Testes em
  `tests/test_descricoes_predefinidas_orcamento.py`.

O texto entra tal como está na lista (não passa a maiúsculas).

Guião de teste (reiniciar o Martelo; nada disto grava sem carregar em Guardar):

1. Orçamentos → **«Novo Orçamento»**. Esperado: ao lado do **Info 1** e do **Info 2** um
   botão «Descrições…»; com o rato por cima aparece a dica «…acrescentar as que marcar ao
   Info 1…».
2. «Descrições…» do **Info 1**. Esperado: janela «Descrições pré-definidas → Info 1» com a
   mesma lista do Novo Item; em baixo, a castanho: «Marque na caixa à esquerda as
   descrições a inserir no campo «Info 1» e carregue em «Inserir».»
3. Marcar «Interiores AGL MLM LINHO CANCUN 10/16/19mm» e «Frentes MDF HIDROFUGO BRANCO
   B3002/MA_19MM». Esperado: linha a verde «2 descrições marcadas — «Inserir» acrescenta-as
   ao campo «Info 1».»
4. «Inserir». Esperado: Info 1 com as duas linhas, sem «-» à frente e sem espaço no início;
   Info 2 continua vazio.
5. «Descrições…» do Info 1 outra vez → marcar «Interiores AGL MLM LINHO CANCUN…» (a mesma)
   e «Puxador Fresado 'J'» → Inserir. Esperado: só entra «Puxador Fresado 'J'» numa linha
   nova; a dos interiores não fica repetida.
6. «Descrições…» do **Info 2** → marcar «Dobradiças Blum» → «Adicionar» → texto `TESTE
   INFO` → OK. Esperado: `- TESTE INFO` aparece na lista e «Dobradiças Blum» **continua
   marcada**; linha de estado «1 descrição marcada…». (Depois pode selecionar `TESTE INFO`
   e «Eliminar», se não a quiser.) «Inserir». Esperado: Info 2 = «Dobradiças Blum».
7. **Cancelar** o Novo Orçamento (para não gastar um número de orçamento).
8. Na lista, selecionar o **261023** (J.F. Viva) → «Editar Orçamento». Esperado: o mesmo
   botão ao lado do Info 1 e do Info 2; o Info 1 tem o texto que já lá estava.
9. «Descrições…» do Info 1 → marcar «Frentes AGL MLM BRANCO B3768/SC 19mm» → Inserir.
   Esperado: a linha entra no fim, por baixo do texto que já existia. Cancelar (ou Guardar,
   se quiser ficar com ela).
10. Abrir um orçamento → separador **Items** → «Novo Item» → «Descrições pré-definidas…».
    Esperado: título «Descrições pré-definidas → Descrição»; ao inserir, a descrição do item
    continua como antes (com a tabulação e o «-» à frente).

## Orçamentos antigos: entrar no V3 com a versão seguinte (2026-10-19)

Caso real: o **260186 (INNERE)** já tem as versões **01 a 05** no servidor, feitas no
Martelo V2. Registado no V3 como «Orçamento antigo», entrava sempre como **01**, e os
ficheiros gravavam soltos na pasta escolhida, ao lado das pastas do V2. Na base real havia
6 antigos registados, cada um à sua maneira: uns com a pasta-mãe, outros com a pasta de uma
versão (`260427_PACE/03`, `260851_BRUNO_OLIVEIRA/02`) para contornar o problema.

Decisões do Paulo (19-10-2026):

- A versão do V2 que já tem ficheiros **não se reaproveita**. Cria-se a versão seguinte e
  copiam-se à mão os ficheiros que interessarem.
- **Os 6 antigos já registados ficam como estão**, incluindo o 260466 ligado à pasta
  `260446_JF_VIVA` (gralha antiga, fica assim).

Feito:

- **Novo Orçamento → «Orçamento antigo»**: linha nova **«Versão»** por baixo da pasta. Ao
  escolher a pasta, o Martelo lê as subpastas `01`…`05` e propõe a seguinte (**06**). Ao lado
  mostra onde vai gravar («grava em 260186_INNERE/06 · no servidor: 01, 02, 03, 04, 05»).
- Quem escolher a pasta **de uma versão** (`…/260186_INNERE/05`) fica com a **pasta-mãe**; o
  Martelo avisa por baixo do caminho.
- O **N.º orçamento** preenche-se sozinho a partir do nome da pasta, se estiver vazio.
- **Guardar** recusa uma versão cuja pasta já existe **com ficheiros** e diz qual é a
  seguinte. Se o número escrito não bater com o da pasta (o caso 260466 / 260446), pergunta
  antes de gravar (por omissão «Não»).
- Depois de guardar pergunta «Criar a pasta do orçamento agora?», como nos orçamentos
  normais. A pasta é a da versão, dentro da pasta-mãe.
- **Ficheiros:** PDF, Excel e relatórios destes registos novos gravam em
  `<pasta-mãe>/<versão>` (`260186_INNERE/06`). «Duplicar para versão 07…» vai para a `/07`.
- **Eliminar:** num antigo com pasta-mãe, «Eliminar Orçamento» com a pasta apaga **só a
  subpasta da versão do V3**, nunca a pasta-mãe com as versões do V2. Antes, nos que
  apontavam para a pasta-mãe, era a pasta-mãe inteira.
- Migração `20261019_119`: coluna `orcamentos.pasta_manual_por_versao` (0 nos registos
  antigos, que continuam a gravar diretamente na pasta escolhida). Testes em
  `tests/test_orcamento_antigo_versao.py`, `tests/test_novo_orcamento_antigo_versao.py`,
  `tests/test_export_paths.py` e `tests/test_orcamento_service.py`.

Guião de teste (reiniciar o Martelo; ver na etiqueta do topo se está na **BASE REAL** ou na
dev):

1. Orçamentos → **«Novo Orçamento»** → «Escolher cliente…» → INNERE RUI VIEGAS → marcar
   **«Orçamento antigo (registo manual)»**. Esperado: aparecem Ano, N.º orçamento, Pasta do
   orçamento e **Versão** («01» e «— escolha primeiro a pasta do orçamento —»).
2. Ano = **2026**, deixar o N.º orçamento **vazio** → «Escolher pasta…» → `Rede › server_le ›
   _Lanca_Encanto › LancaEncanto › Dep._Orcamentos › 2026 › 260186_INNERE` → «Selecionar
   pasta». Esperado: N.º orçamento = **260186**; Versão = **06**; ao lado «grava em
   260186_INNERE/06 · no servidor: 01, 02, 03, 04, 05».
3. Mudar a Versão para **05**. Esperado: texto ao lado a castanho «… — atenção: a pasta 05 já
   existe no servidor». Carregar em **Guardar**. Esperado: não grava; mensagem a vermelho «A
   versão 05 já existe no servidor e tem ficheiros (do Martelo V2). Escolha uma versão nova —
   a seguinte é a 06 — …».
4. «Escolher pasta…» outra vez, entrar em `260186_INNERE` e escolher a pasta **05** →
   «Selecionar pasta». Esperado: o caminho volta a ser o de `260186_INNERE` (sem o «/05») e por
   baixo «(escolheu a versão 05: ficou a pasta-mãe)»; Versão = **06**.
5. Mudar o N.º orçamento para **260187** → Guardar. Esperado: pergunta «O número do orçamento
   é 260187, mas a pasta escolhida é a do 260186 … Gravar assim mesmo?» → **Não**. Voltar a
   pôr **260186**.
6. Versão **06** → **Guardar**. Esperado: pergunta «Orçamento 260186_06 criado. Criar a pasta
   do orçamento agora?» → **Sim** → «Pasta criada: …\260186_INNERE\06». Na lista aparece o
   **260186**, versão **06**.
7. Com o 260186 / 06 selecionado → **«Pasta do Orçamento»**. Esperado: abre
   `260186_INNERE\06` (vazia); as pastas 01 a 05 continuam lá ao lado, intactas.
8. Abrir o orçamento, pôr um item e gerar o PDF do orçamento. Esperado: o PDF fica dentro de
   `260186_INNERE\06`, não solto na `260186_INNERE`.
9. (Opcional) «Editar Orçamento» → o botão diz **«Duplicar para versão 07…»**. Se duplicar,
   a pasta da 07 é `260186_INNERE\07`.
10. (Opcional, para ver que a pasta-mãe está a salvo) Selecionar a versão 07 criada no passo
    9 → «Eliminar Orçamento» → com a pasta. Esperado: a confirmação mostra só
    `…\260186_INNERE\07`; depois de eliminar, `260186_INNERE` e as pastas 01 a 06 continuam
    lá.
11. Um orçamento **normal** (sem «Orçamento antigo») continua igual: sem linha «Versão» e
    entra como 01.

Resultado: **testado pelo Paulo a 19-10** com a Catia, na base real. O 260186_06 ficou
criado e a pasta também.

### Terminal: avisos de tamanho da janela e relógios depois de mudar de utilizador (2026-10-19)

No mesmo teste, o terminal do VS Code mostrou duas coisas:

- **`QWindowsWindow::setGeometry: Unable to set geometry …`** (8 linhas por cada «Novo
  Orçamento»). Não é erro: a janela cresce para mostrar o texto novo (pasta, versão,
  avisos), o Qt pede a altura exata e o Windows, com o ecrã em escala, arredonda-a uns
  pixels para cima. Entrou no filtro do ruído do Qt (`app/config/qt_message_handler.py`),
  ao lado do «Could not parse stylesheet».
- **`ERRO Assistente dos Orçamentos: Could not locate a bind…`**. Era um erro a sério, que
  já vinha de antes. Na «mudança de utilizador» a janela de quem sai fecha-se mas não é
  destruída, e os relógios dela (Assistente dos Orçamentos, avisos do PHC, Registo de Horas,
  traduções do iX, aviso de versão nova) continuavam a dar horas. Sem ninguém entrado davam
  este erro; depois de outra pessoa entrar, corriam com a ligação dela mas com os dados de
  quem saiu (podiam mostrar à Catia o resumo ou as mensagens do Paulo). Agora, ao fechar a
  janela principal, param-se todos os relógios dela (`parar_relogios` em
  `app/ui/main_window.py`). Testes em `tests/test_main_window_parar_relogios.py`.

Guião de teste (reiniciar o Martelo a partir do VS Code, para ver o terminal):

1. Orçamentos → «Novo Orçamento» → marcar «Orçamento antigo» → escolher a pasta de um
   orçamento → Cancelar. Esperado: o terminal **não** mostra linhas
   `QWindowsWindow::setGeometry`.
2. Botão **«Sair»** no canto de cima, à direita (ao lado de «Reportar problema»). Na janela
   de login, esperar **mais de 10 minutos** sem entrar. Esperado: o terminal não mostra `ERRO Assistente dos Orçamentos`.
3. Entrar como **Catia** e trabalhar normalmente mais de 10 minutos. Esperado: não aparece
   nenhuma janela do Assistente nem mensagem de (Não) Adjudicado que seja do Paulo; no
   terminal, nenhum `ERRO`.

### Avisos de arranque depois de mudar de utilizador (2026-12-23)

Faltava uma parte da correção anterior: ao sair poucos segundos depois de abrir, o terminal
ainda mostrava `Could not locate a bind…`. A primeira verificação de cada aviso (entre 5 segundos
e 3 minutos depois de abrir) usava um relógio solto, que o `parar_relogios` não via. Agora esses
relógios pertencem à janela (`chamar_daqui_a` em `app/ui/helpers/relogios.py`) e param com ela.
Nos ajudantes de `app/ui/helpers/`, usar sempre `chamar_daqui_a` em vez de `QTimer.singleShot`.

Guião de teste (reiniciar o Martelo a partir do VS Code, para ver o terminal):

1. Entrar e, assim que a janela principal abrir (menos de 5 segundos), clicar em **«Sair»**, no
   canto de cima, à direita.
2. Na janela de login, esperar **1 minuto** sem entrar. Esperado: o terminal não mostra
   `ERRO Assistente dos Orçamentos` nem `Could not locate a bind…`.
3. Entrar com **outro utilizador** e esperar 4 minutos. Esperado: nenhum `ERRO` no terminal; os
   avisos que aparecerem são os de quem entrou.

## Items do orçamento: setas ↑/↓ para mudar a ordem (2026-10-19)

Pedido do Paulo: no separador **Items** de um orçamento, selecionar um ou mais items e
subi-los ou descê-los na lista. Até aqui ficavam pela ordem em que tinham sido criados.

Feito:

- Duas setas **↑** e **↓** à direita dos botões **STD / SERIE**. Cada clique move os items
  selecionados **uma posição**. Vários selecionados (Ctrl/Shift) andam juntos e mantêm a
  ordem entre eles; quando um bate no princípio ou no fim, os outros continuam até
  encostarem. Depois de mover, os items continuam selecionados, para se poder carregar
  outra vez.
- A ordem nova é a da coluna **Ordem**, do **PDF** e dos **relatórios**. Preços e totais não
  mudam.
- A versão fica numerada **1..N**: os buracos deixados por items removidos (havia 2 versões
  assim na base real) desaparecem ao primeiro movimento.
- As linhas de **suplemento** (placas não stock) são automáticas e ficam sempre no fim; não
  se movem.
- A base tem um índice único (versão, ordem). Trocar o 1 com o 2 diretamente chocava a meio,
  por isso a ordem nova grava-se em dois passos (`OrcamentoItemRepository.reordenar_items`).
  Regra pura em `app/domain/mover_selecao.py`; testes em
  `tests/test_orcamento_items_mover.py`.

Guião de teste (reiniciar o Martelo; se estiver na **BASE REAL**, no fim volte a pôr a ordem
como estava):

1. Orçamentos → selecionar o **261057** → «Abrir Orçamento» → separador **Items**. Esperado:
   à direita de **STD / SERIE**, dois botões **↑** e **↓**; com o rato por cima, «Subir os
   items selecionados uma posição na lista…».
2. Clicar na linha **3 (RP_03)** → **↑**. Esperado: RP_03 passa para a posição 2 (coluna
   Ordem = 2), RP_02 desce para 3, a linha continua selecionada e em baixo aparece «Item
   movido.». A Soma Preço Final continua **2.650,44 €**.
3. **↑** outra vez. Esperado: RP_03 na posição 1. **↑** mais uma vez. Esperado: nada mexe e
   aparece «A seleção já está na primeira posição.».
4. Clicar em RP_03, **Ctrl+clique** em RP_01 (as duas primeiras) → **↓**. Esperado: as duas
   descem juntas e RP_02 fica em 1. Aparece «2 items movidos.».
5. Separador **Relatórios** (ou gerar o PDF do orçamento). Esperado: os items saem pela
   ordem nova.
6. Sem nada selecionado (clicar numa zona vazia da tabela) → **↓**. Esperado: «Selecione os
   items a mover (Ctrl/Shift para escolher vários).».
7. Voltar a pôr RP_01, RP_02, RP_03 pela ordem original com as setas.

## Registo de Horas: Teletrabalho e várias entradas e saídas (2026-10-19)

Pedido do Paulo, com um mockup em HTML e 15 perguntas antes de mexer no código
(respostas e decisões em `docs/36_registo_horas.md`, secção «Teletrabalho e várias
entradas e saídas»).

Feito:

- Tipo de dia novo **Teletrabalho**, a seguir a «Dia útil». Conta **pelo relógio**: dentro
  do horário habitual das Definições (08:00–17:00) são horas normais, antes ou depois é
  extra, e o que faltar para as 8h desconta ao mês. Campo **«Ausência justificada»** (só
  neste tipo) para o tempo fora que não desconta. Extra junto com as dos dias úteis; sem
  subsídio de alimentação.
- **Linhas Entrada/Saída** em todos os tipos menos a Folga: uma por defeito, o botão
  **«+ Acrescentar entrada e saída»** acrescenta outra por baixo (até 6), o **✕** tira-a. O
  «2.º período» do dia útil passou a ser a linha 2. Os botões 17h…22h mudam a saída da
  última linha. As linhas ficam pela ordem do dia; linhas sobrepostas dão erro e não gravam.
- **Almoço automático:** um intervalo entre linhas à hora de almoço desliga «Descontar
  almoço» e a janela diz porquê.
- Fim de semana, feriado e férias: linhas (vazias por defeito), «Descontar almoço»
  desligado, e a caixa **«Só o total de horas»** (os dias antigos abrem assim).
- Folha do mês e janela de envio: coluna «Horário» com todas as linhas; no teletrabalho a
  coluna Extra mostra «+3h · −2h». **PDF:** uma coluna «Horário» em vez das duas
  Entrada/Saída. Resumo do mês: as extra e as faltas do teletrabalho cada uma no seu sítio.
- **Definições:** campo novo «Tipo de dia habitual» (Dia útil / Teletrabalho).
- Base: migração `20261019_120` (3 colunas em `registo_horas_dias`: `periodos`,
  `ausencia_min`, `falta_min`). Campo de hora que pode ficar vazio:
  `app/ui/widgets/campo_hora.py`. Testes em `tests/test_registo_horas_*.py`.
- Atenção: uma versão antiga do Martelo que abra uma folha com um dia de Teletrabalho dá
  erro. Fazer versão nova antes de o Pedro (ou o admin noutro PC) ver esses dias.

Guião de teste (reiniciar o Martelo; VS Code → «Martelo V3 — BASE REAL (martelo_v3)»,
entrar como **paulo** → menu **Registo de Horas**, mês de **outubro de 2026**). Os dias 20
a 24 são de teste: no fim apague-os (passo 13) ou ponha lá as horas verdadeiras.

1. **Duplo clique na terça 20.** Esperado: a janela tem 6 tipos de dia (**Teletrabalho**
   a seguir a «Dia útil»), uma linha **1 · Entrada 08:00 · Saída 17:00**
   com os botões 17h…22h à direita, o botão **«+ Acrescentar entrada e saída»**, e o
   resultado **«8»** / «8h trabalhadas · sem horas extra».
2. Marcar **Teletrabalho**. Esperado: o texto por baixo diz «Dentro do horário
   (08:00–17:00) são horas normais…» e aparece o campo **«Ausência justificada»**.
3. Na linha 1, Saída **10:00**. Carregar em **«+»** e na linha 2 escrever Entrada **13:00**,
   Saída **17:00**. Esperado: **«Descontar almoço» desliga-se sozinho** e aparece «Almoço
   não descontado: o intervalo 10:00 → 13:00 já inclui a pausa.»; resultado **«6 − 2»**, com
   «faltam 2h para as 8h: descontam ao mês» a vermelho.
4. Carregar em **«+»**. Esperado: os botões 17h…22h passam para a linha 3 (só a última linha
   os tem). Na linha 3 escrever Entrada **20:00**, Saída **23:00**. Esperado: **«6 + 3»** / «9h trabalhadas · 3h extra (fora do
   horário) · faltam 2h para as 8h: descontam ao mês».
5. **Ausência justificada 2,0 h**, Observações **«Consulta»**. Esperado: **«8 + 3»** /
   «9h trabalhadas · 2h de ausência justificada · 3h extra (fora do horário)».
6. **Guardar.** Esperado na folha, dia 20: Tipo **Teletrabalho**, Horário **«8h – 10h ·
   13h – 17h · 20h – 23h»**, Horas **8 + 3**, Normais **8**, Extra **+3h**, Observações
   «Teletrabalho – Ausência justificada 2h – Consulta». No resumo, «Dias registados: … ·
   teletrabalho: 1».
7. **Linhas sobrepostas:** duplo clique na **quarta 21** → «+» → linha 2 Entrada **11:00**,
   Saída **18:00**. Esperado: «—» e «As linhas 1 e 2 sobrepõem-se: das 11:00 às 17:00 estaria
   contado duas vezes.»; **Guardar** não grava (mensagem vermelha). Carregar no **✕** da
   linha 2: volta a «8».
8. **Fora de ordem:** ainda no dia 21, linha 1 Entrada **13:00** e Saída **17:00**; «+»;
   linha 2 Entrada **08:00**, Saída **12:00** e carregar em **Tab**. Esperado: as linhas
   trocam de lugar (1 = 08:00–12:00, 2 = 13:00–17:00), o almoço desliga-se sozinho
   (intervalo 12:00 → 13:00) e o resultado é **«8»**. **Fechar** sem guardar.
9. **Sábado 24:** duplo clique. Esperado: tipo **Fim de semana**, uma linha vazia
   «--:-- / --:--», «Descontar almoço» desligado, caixa **«Só o total de horas»** e a
   mensagem «Indique as horas trabalhadas: a entrada e a saída, ou marque «Só o total de
   horas».». Escrever **09:00–13:00**, «+», **14:00–17:00**. Esperado: **«7»** / «7h extra».
   **Guardar.** Na folha: Horário «9h – 13h · 14h – 17h», Subs. Alimentação **8,75 €**.
10. **Dia antigo:** duplo clique no **domingo 4**. Esperado: abre com **«Só o total de
    horas»** marcado, **3,0 h**, e a nota «Este dia foi registado só com o total…»;
    resultado «3». **Fechar.**
11. **Dia com 2.º período:** duplo clique na **segunda 19**. Esperado: duas linhas
    **08:00–17:00** e **17:00–20:00**, «8 + 3». **Fechar.**
12. **Folha em PDF.** Esperado: uma só coluna **«Horário»** (já não há Entrada/Saída duas
    vezes); dia 20 «8H – 10H · 13H – 17H · 20H – 23H», Extra «+3».
13. **Definições…** → campo novo **«Tipo de dia habitual»** → **Teletrabalho** → Guardar →
    duplo clique na **quinta 22** (sem registo). Esperado: abre já em **Teletrabalho**.
    Fechar e voltar a pôr nas Definições o tipo que quer de verdade. Por fim, apagar os dias
    de teste **20** e **24** (abrir o dia → **«Apagar dia»** → Sim) ou pôr lá as horas
    verdadeiras.

## Criar Encomenda IMOS: favoritos do Article Designer (2026-10-19)

Problema apanhado pelo Paulo: nas obras criadas pelo Martelo, no iX CAD › **Article
Designer**, as setas do **«Princípio de construção»** e da **«Informação de produção»**
abriam vazias. Nas obras criadas à mão no iX Organizer vêm logo preenchidas.

Causa (comparação da `1804_01_26_JF_VIVA`, do Martelo, com a `1804_01_26_JF_VIVA_copia`,
feita à mão): ao criar uma obra, o iX Organizer copia a lista global de favoritos
(`dbo.FAVORITES` com `INORDER` vazio, 891 linhas em 47 listas) para a obra nova. O Martelo
não fazia essa cópia. Antes de mexer no código, o Paulo correu o script
`scripts/imos_favoritos/copiar_favoritos_para_obra.sql` sobre a 1804 e as listas passaram a
aparecer.

Feito:

- **Criar Encomenda IMOS** copia a lista global de favoritos para a encomenda, na mesma
  transação que a cria. Só copia as listas que a obra ainda não tenha. Continua a ser só
  INSERT: o Martelo não altera nem apaga nada no iMos.
- O resumo final diz quantos favoritos foram copiados.
- O script SQL fica no repositório e serve para acertar à mão uma obra antiga criada pelo
  Martelo: abre-se no SSMS ligado à `imos_LE`, muda-se `@obra`, corre-se primeiro com
  `@ensaio = 1` e depois com `@ensaio = 0`.
- Código em `app/services/imos_escrita.py` (passo 4 do script PowerShell) e
  `app/ui/dialogs/imos_encomenda_dialog.py`. Testes em `tests/test_imos_escrita.py` e
  `tests/test_imos_encomenda_dialog.py`. Explicação completa no doc 21, fase E1.

Guião de teste (reiniciar o Martelo; usar a próxima obra verdadeira que precise de
encomenda no iMos):

1. **Produção** → selecionar a obra (a coluna **«Enc. iMos»** tem de estar vazia) → botão
   **Funções** → **«Criar Encomenda IMOS…»**. Confirmar o caminho e o nome como sempre.
2. **«Criar no IMOS»** → **Sim**. Esperado: a mensagem «Criado no iMos por …» com a linha
   «• <nome da obra> — DIR_ID …, PROADMIN …» e, por baixo dela, **«891 favoritos do Article
   Designer copiados»**. O número pode ser um pouco diferente: é o tamanho da lista global
   nesse dia.
3. **iX Organizer** → **↻** → abrir a obra no **iX CAD** (ou no Martelo: Funções → «Abrir no
   iX CAD»).
4. **Article Designer** → artigo novo → **Tipo de peça = Topo** → seta do **«Princípio de
   construção»**. Esperado: a lista vem preenchida (TP_I_2020, TP_O_2222, TMP_O_2222, …,
   TP_I_2000_CV_PRF_Ov03_Rf1).
5. **Tipo de peça = Lateral** → mesma seta. Esperado: LT_2020, LT_2202, LT_GAVTRO_2010, …
6. Seta da **«Informação de produção»**. Esperado: RODATETO, REGUA_HORIZONTAL, RODAPE,
   LATERAL, …
7. Se alguma lista vier vazia, dizer o nome da obra ao Claude: ele confirma na base quantas
   linhas a obra tem na `FAVORITES`.

## Guia do menu Produção para os colegas (2026-10-20)

Pedido do Paulo: com vários utilizadores e muitas opções, faltava uma apresentação que
explicasse o menu Produção — criar obras (do orçamento e da encomenda PHC), Novo
Modelo/Versão, encomenda e iX CAD do iMos, listas de ferragens, Lista Material (Excel),
CUT-RITE (enviar e PDF), Preparação, Imprimir, Exportar documentação, notificar o
cliente e Ocorrências. Formato escolhido por ele: **HTML + PDF**, que abre em qualquer PC
sem internet.

Feito (só documentação, o programa não mudou):

- `docs/guias/producao/`: 31 diapositivos com os ecrãs reais do Martelo (obra de exemplo
  26.1058_01_01_JF_VIVA) e marcações numeradas. Resultado num só ficheiro,
  `Guia_Producao_Martelo_V3.html` (modo leitura, modo apresentação, imprimir), e no
  `Guia_Producao_Martelo_V3.pdf`. Como se altera e reconstrói: `LEIA-ME.md` da pasta.
- Os prints, as imagens e os dois ficheiros finais **ficam fora do GitHub** (`.gitignore`
  da pasta): têm dados reais de clientes. O email do cliente aparece desfocado.
- `docs/guias/capturar_janela.py`: captura o Martelo janela a janela, limpo, para os
  guias dos outros menus.
- Prints tirados na base real só a abrir janelas e a cancelar: nada foi criado, enviado
  ou gravado.

Guião de teste (não é preciso reiniciar o Martelo):

1. Explorador de Ficheiros → `C:\Users\Utilizador\Documents\Martelo_Orcamentos_V3\docs\guias\producao`
   → duplo clique em **`Guia_Producao_Martelo_V3.html`**. Esperado: abre no Edge, com a
   barra castanha em cima («Martelo V3 · Guia do menu Produção») e os diapositivos uns por
   baixo dos outros, com os prints visíveis.
2. Carregar em **☰ Índice**. Esperado: lista dos 31 diapositivos; clicar em
   «Lista Material: o Excel em 4 passos» salta para o diapositivo 16.
3. Carregar em **▶ Apresentar**. Esperado: ecrã inteiro, um diapositivo de cada vez.
   **→** avança, **←** recua, **I** abre o índice, **Esc** volta ao modo leitura no mesmo
   diapositivo.
4. No diapositivo 2 (índice) clicar no cartão **«5 CUT-RITE»**. Esperado: salta para o 19.
5. Abrir **`Guia_Producao_Martelo_V3.pdf`**. Esperado: 31 páginas 16:9, uma por diapositivo.
6. Rever os textos: o que estiver mal explicado ou faltar, dizer ao Claude o número do
   diapositivo.

## Lista Material_IMOS: passo 4 (Análise) suprimido por agora (2026-10-20)

Pedido do Paulo: o módulo **Análise da Lista Material** (validar materiais e consultar
custos) ainda não está verdadeiramente concluído e a análise de custos vai ser repensada.
Para os colegas não o usarem a partir do fluxo da Lista Material, o passo 4 fica
suprimido por agora.

Feito:

- O passo 4 **continua a aparecer** (mesmo título, «LISTAGEM_CUT_RITE preenchida — passo 4
  de 4»), mas deixou de perguntar Sim/Não: é só um aviso a dizer que a análise está
  suprimida por agora porque vai ser melhorada. Ao fechar o aviso abre-se o Excel, como
  acontecia quando se respondia «Não».
- A linha de estado depois do passo 3 já não diz «a preparar o Assistente»; diz «falta o
  passo 4».
- Para voltar a ligar o passo 4 basta pôr `PASSO_4_ANALISE_LISTA_MATERIAL_ATIVO = True` em
  `app/ui/pages/producao_page.py`: o código antigo ficou lá, sem mexer.
- **Não mudou:** Funções › «Analisar/Completar Lista Material…» continua a abrir a análise
  a quem tiver o acesso «Análise Lista Material» (Utilizadores e Acessos).
- Testes em `tests/test_producao_page_import.py` (o passo suprimido e, com a constante a
  True, o comportamento antigo).

Guião de teste (reiniciar o Martelo; usar a próxima obra que precise de Lista Material,
com o CSV já exportado do iMos para `I:\Cutrite\Work\Cutrite_Import_CSV`):

1. **Produção** → selecionar a obra → botão **«Lista Material_IMOS»**. Se a lista já
   existir, escolher **«Criar nova»** (a antiga fica na pasta com a data e a hora no nome).
2. **«Lista Material criada — passo 1 de 4»** → **Yes**. Responder às perguntas da macro no
   Excel como sempre.
3. **«CSV IMOS importado — passo 2 de 4»** → **Yes**.
4. **«Listas de ferragens IMOS — passo 3 de 4»** → **Yes** (fechar a janela «Gerar listas
   iMOS» quando quiser) ou **No**. Esperado: a linha de estado por baixo dos botões diz
   «Listas de ferragens processadas; falta o passo 4.» (ou «… ignorada; falta o passo 4.»).
5. Esperado: aparece **«LISTAGEM_CUT_RITE preenchida — passo 4 de 4»** com o ícone de
   informação (i) e **só o botão OK**, com o texto «… O passo 4 — módulo Análise da Lista
   Material (validar materiais e consultar custos) — está suprimido por agora: a análise de
   custos vai ser melhorada antes de voltar a ficar disponível. …».
6. **OK**. Esperado: a janela da Análise da Lista Material **não** abre; abre-se o Excel da
   Lista Material e a linha de estado diz «LISTAGEM_CUT_RITE preenchida; a abrir o Excel
   para continuar o trabalho.»

## Criar Encomenda IMOS: abrir e gravar no iX CAD sem o Organizer (2026-10-22)

Pedido do Paulo: depois de criar a encomenda no Martelo, ainda era preciso ir ao iX
Organizer confirmar e gravar, abrir a obra no iX CAD e voltar a gravá-la como a
encomenda. A ideia é que o Martelo faça esse ciclo todo.

Análise e teste ao vivo antes do código (22-10, obra de teste `1804_02_26_JF_VIVA`): o
Organizer, ao criar uma encomenda, copia o `IMOS.dwt` da pasta config do iX CAD do PC para
`I:\Factory\Imorder\<obra>\<obra>.dwg`. Fazendo o mesmo, abrindo a obra pelo canal do iX
CAD e pedindo o `imosqsave` (a gravação rápida do iMos), a obra abriu e ficou gravada em
poucos segundos, sem janelas, com os mesmos ficheiros e os mesmos dados de uma obra feita
pelo caminho antigo. Detalhe no doc 21, fase E3.

Feito:

- **Criar Encomenda IMOS** tem a opção **«Abrir no iX CAD e gravar»**, marcada quando o
  PC tem o iX CAD (sem ele fica desligada e a dica diz porquê). Com ela marcada, depois de
  criar, o diálogo fecha-se e o Martelo prepara a pasta e o desenho, abre a obra no iX CAD
  e grava-a. Vai dizendo o que faz na linha de estado da Produção.
- Só grava se o separador ativo do iX CAD for mesmo a obra. Se a obra já tiver desenho, não
  se mexe nele: só é aberta.
- Com o iX CAD fechado, pergunta se o deve abrir (como no «Abrir no iX CAD») e grava
  depois de ele arrancar.
- Com a opção desmarcada fica tudo como antes.
- No disco o Martelo só cria (a pasta e o desenho, nunca por cima). Na base do iMos não
  escreve nada de novo: quem grava a obra é o iX CAD.
- Código em `app/services/imos_cad_service.py`, `app/ui/helpers/abrir_ix_cad.py`,
  `app/ui/dialogs/imos_encomenda_dialog.py` e `app/ui/pages/producao_page.py`. Testes em
  `tests/test_imos_cad_service.py`, `tests/test_abrir_ix_cad.py` e
  `tests/test_imos_encomenda_dialog.py`.

Guião de teste (reiniciar o Martelo; usar a próxima obra verdadeira que precise de
encomenda no iMos):

1. Deixar o **iX CAD aberto**, como normalmente. Não é preciso abrir o Organizer.
2. **Produção** → selecionar a obra (a coluna **«Enc. iMos»** tem de estar vazia) → botão
   **Funções** → **«Criar Encomenda IMOS…»**. Esperado: ao lado do botão «Criar no IMOS»
   está a caixa **«Abrir no iX CAD e gravar»** marcada; ao passar o rato, a dica fala do
   IMOS.dwt e de não ser preciso ir ao Organizer.
3. **«Criar no IMOS»** → **Yes**. Esperado: «Criado no iMos por …», com os favoritos
   copiados e, no fim, «A seguir o Martelo abre a obra no iX CAD e grava-a: acompanhe na
   linha de estado da Produção.» → **OK**. O diálogo fecha-se sozinho.
4. Olhar para a linha por baixo dos botões da Produção. Esperado, em poucos segundos:
   «A confirmar a encomenda no iMos…» → «Pedido enviado ao iX CAD…» → «Obra <nome> aberta
   no iX CAD; a seguir é gravada…» → «A gravar a obra <nome> no iX CAD…» → **«Obra <nome>
   aberta e gravada no iX CAD: pode desenhar.»**
5. **iX CAD**. Esperado: separador novo com o nome da obra, **sem asterisco** (está
   gravada), sem a janela «Guardar encomenda» e sem nenhum aviso. Os dados da encomenda
   (Nº Enc PHC, cliente, descrição) aparecem e, no Article Designer, as listas do
   «Princípio de construção» e da «Informação de produção» estão preenchidas.
6. **Explorador** → `I:\Factory\Imorder\<obra>`. Esperado: `<obra>.dwg`, `<obra>.bak`
   (com a data do IMOS.dwt, 06/10/2026), `<obra>.FXF`, `<obra>.PNG` e a pasta `XML`.
7. **Variante com o iX CAD fechado** (noutra obra): no passo 4 aparece «O iX CAD não está
   aberto. Quer que o Martelo o abra agora…?» → **Yes**. Esperado: «A abrir o iX CAD…» e,
   quando ele acaba de arrancar, o resto da sequência do passo 4 até «aberta e gravada».
8. **Variante com a caixa desmarcada**: o diálogo fica aberto depois de criar, a dizer que
   a encomenda já está criada, e o iX CAD não é tocado (como antes).
9. Se a linha de estado parar numa mensagem que manda gravar no iX CAD, gravar lá e dizer
   ao Claude o nome da obra e a mensagem que apareceu.

## Produção ↔ Escritório do Streamlit: Desenho → Aprovisionamento (2026-10-28)

Pedido do Paulo, com o «prompt mestre» do Leitor_PHC3 (Streamlit): quando uma obra passa a
**Produção** no menu Produção e se grava, o Martelo continua a fazer o que fazia (gravar,
supervisor, email ao cliente) e, além disso, avança esse modelo/versão no Escritório do
Streamlit, de `DESENHO` para `APROVISIONAMENTO` — o mesmo passo do botão «Enviar para o
Aprovisionamento» do Streamlit, registado «via MARTELO». No sentido contrário, quando alguém
dá esse passo no Streamlit, o Martelo avisa e propõe pôr a obra em Produção, na mesma caixa
do analisador de estados do PHC.

Fase 0 (só leitura, 28-10): esquema da base do Streamlit confirmado por `SELECT`; a conta do
Martelo no Streamlit (`Lanca_Encanto_ReadOnly`) só lia. Ao fim do dia o lado do Streamlit deu-lhe
`INSERT`+`UPDATE` em `Escritorio_Versoes` e `INSERT` em `Escritorio_Eventos`,
`TemposProducaoHistorico` e `TemposProducaoHistorico_` (confirmado com `fn_my_permissions`).
Decisões: as recomendações da Fase 0, todas aceites.

Feito:

- **Gravar → Produção.** Antes de gravar, o Martelo lê o Streamlit (uma só ida, ~1-2 s) e
  decide pelas regras do próprio Streamlit, pela mesma ordem: assistências (`A###`) e versões
  ≠ 01 não passam; a obra tem de estar no Escritório «com desenho» e com desenhador; quem
  grava tem de ter a permissão `Escritorio_Desenhos` (ou ser administrador) e ser o desenhador
  da obra; tem de haver Caderno de Encargos; se o modelo/versão já saiu do Desenho, diz quando
  e por quem. Os avisos do Streamlit (sem plano de corte, plano não enviado, sem materiais)
  aparecem numa caixa com **«Enviar mesmo assim» / «Só gravar no Martelo»**. Depois de gravar
  no Martelo, escreve no Streamlit numa só transação. **O Streamlit nunca impede nem desfaz o
  Gravar**: se não responder, a obra fica gravada e uma caixa diz como repetir.
- **Material só do cliente** (placas do cliente e orla do cliente ou não indicada): como no
  Streamlit, não passa pelo Aprovisionamento e fica logo libertado para a fábrica
  (`LIBERTAR_AUTO`, `libertada_por = 'sistema'`).
- **O registo** (`Escritorio_Eventos`): `tipo = AVANCAR`, `utilizador` = quem gravou (nome do
  Streamlit), `motivo = «Desenho concluído.»`, `detalhe` com `"via": "MARTELO"`, a versão do
  Martelo, o PC, a pasta da obra e, quando há, `em_nome_de` e os avisos aceites. Mais uma
  linha `escritorio` no Histórico do Tempos de Produção:
  `Desenho → Aprovisionamento · via MARTELO · motivo: Desenho concluído.`
- **Quem é quem.** Os nomes de utilizador não coincidem (Ana → `ana.felix`, paulo →
  `paulo_catarino`). O Martelo liga pelo nome da pessoa (completo, depois o primeiro nome);
  nunca pelo username sozinho, porque o `admin` do Martelo não é o `admin` do Streamlit.
  Correção à mão em `streamlit_mapa_utilizadores` (ex.: `admin=paulo_catarino`).
- **Funções › «Enviar para o Aprovisionamento»**: só o passo do Streamlit, para repetir (o
  Streamlit estava desligado) ou para uma obra que já estava em Produção. Não muda o estado
  no Martelo.
- **Aviso do Escritório (Streamlit → Martelo).** De 5 em 5 minutos o Martelo pergunta ao
  Streamlit se houve algo novo (o `MAX(id)` dos eventos); se houve, procura as **suas** obras
  em Desenho cujo modelo/versão já está no Aprovisionamento ou libertado e mostra a caixa
  «Aviso do Escritório (Streamlit)». As marcadas passam a Produção (e, com a opção do email
  ligada, propõe o email ao cliente como no Gravar); as desmarcadas não voltam a ser
  perguntadas (só se a etapa mudar); «Ver depois» volta no dia seguinte. Nunca faz uma obra
  recuar. É a única exceção à regra «Desenho e Produção são do utilizador»: aqui quem avançou
  foi o próprio desenhador, no Streamlit — o «4 - PRODUÇÃO» do PHC continua ignorado.
- **Interruptor** `streamlit_escrita_ativa` (Configurações › Caminhos do Sistema), **OFF por
  omissão**. Com ele desligado, o Gravar fica exatamente como antes. A conta SQL é a mesma de
  todas as leituras e já pode escrever: é este interruptor que segura a escrita. O aviso do
  Escritório (só leitura) funciona com ele desligado.
- Migração `20261028_121` (só acrescenta as duas definições; não cria tabelas). Aplicada na
  `martelo_v3_dev` e, a 28-10 à noite (com o sim do Paulo), na `martelo_v3`.
- Código: `app/domain/escritorio_streamlit.py` (regras), `app/services/escritorio_streamlit_service.py`
  (leitura), `app/services/escritorio_streamlit_escrita.py` (escrita — SQL fixo, só `INSERT` e
  `UPDATE` com compare-and-set, nunca `DELETE`; tem um modo `ensaio` que corre tudo e desfaz),
  `app/ui/helpers/escritorio_producao.py`, `app/ui/helpers/verificacao_escritorio_streamlit.py`,
  `app/ui/pages/producao_page.py`, `app/ui/dialogs/producao_phc_sync_dialog.py`,
  `app/ui/main_window.py`. Testes em `tests/test_escritorio_streamlit*.py` e
  `tests/test_verificacao_escritorio_streamlit.py`.
- Verificado ao vivo, só a ler: as mensagens saem certas para obras reais (sem CE, de outro
  desenhador, já enviada «em 28/10/2026 14:30 por bruno (via Streamlit)», já libertada); a
  `admin` do Martelo é recusada; as 6 obras da base real em Desenho que o Streamlit já avançou
  aparecem no aviso. **A escrita ainda não foi feita contra o Streamlit real.**
- **Segurança, por resolver:** o `scripts/create_default_system_settings.py` (repositório
  público) tem a password por omissão desta conta, que agora escreve. Rodar a password no SQL
  Server e tirá-la do script.

Primeiro teste do Paulo (28-10, 19h35–20h17, base REAL) — «não aconteceu nada» nos dois
sentidos. Causas, confirmadas pelo diário, pelo Martelo e pelo Streamlit (só leitura):

- **Martelo → Streamlit (obra 26.1831_01_01_JF_VIVA, gravada Desenho → Producao às 20:16):**
  a `martelo_v3` não tinha a definição `streamlit_escrita_ativa` (a migração 121 só estava
  na dev), por isso o Gravar ficou como antes, de propósito. O Streamlit, lido depois, dava
  esta obra como «pronta a seguir», só com o aviso «plano de corte não enviado».
- **Streamlit → Martelo (1866 às 20:14 e 1849 às 20:15, enviadas por `paulo_catarino`):**
  no Martelo as duas já estavam em **Producao** (desde as 15:00 e as 15:57). O aviso só
  propõe obras que no Martelo ainda estão em Desenho: não tinha nada a perguntar. Correto.
- **Ligação ao Streamlit intermitente:** às 19:37 e às 19:56 o aviso falhou com «Este
  anfitrião não é conhecido». O PC do Streamlit mudou outra vez de IP (agora 192.168.5.210) e
  a empresa não tem DNS interno: o nome resolve-se pela rede local e o SqlClient do PowerShell
  às vezes desiste ao fim dos 8 s (reproduzido: falha, e a tentativa seguinte liga).
  **Corrigido:** o Martelo pergunta primeiro o IP ao Windows e liga pelo IP; se o Windows não
  souber, fica o nome, como antes (`servidor_por_ip`). Nas Configurações continua o nome.
- **Mensagem de erro ilegível** («nÆo foi encontrado»): o PowerShell escreve na página de
  código 850 e o Martelo lia na 1252, por isso o erro também não se traduzia para «servidor
  desligado ou fora da rede». **Corrigido** (lê na página OEM).
- **Diário:** depois de uma falha, as seguintes só voltavam ao diário após uma volta com
  novidades; agora também após uma volta «sem novidades».

**Segundo teste (28-10, 21h01, base REAL): OK.** Com o interruptor ligado pelo `admin`, o
Paulo enviou do Martelo a obra **26.1800_01_01_JF_VIVA**. Conferido no Streamlit: evento 144
`AVANCAR` DESENHO → APROVISIONAMENTO por `paulo_catarino`, motivo «Desenho concluído.»,
`detalhe.via = "MARTELO"` (versão 1.0.29, posto); a versão no Aprovisionamento; a linha
`escritorio` no Histórico «Desenho → Aprovisionamento · via MARTELO · motivo: Desenho
concluído.». O aviso no sentido contrário ficou por testar (não havia mais obras em Desenho).

Para o segundo teste: aplicar a migração 121 na `martelo_v3` (passo 2 do guião) e ligar o
interruptor. A 1831 serve para o caso feliz (está em Producao: usar **Funções › «Enviar para
o Aprovisionamento»**). Para o aviso: pôr a 1849 (ou a 1866) em **Desenho** no Martelo,
gravar, **fechar e voltar a abrir o Martelo** e esperar ~1,5 min — a caixa «Aviso do
Escritório (Streamlit)» deve propô-la. (Sem reiniciar, só volta a procurar quando houver um
evento novo no Streamlit.)

Guião de teste (reiniciar o Martelo). **Atenção:** tanto na base de testes como na real, o
Martelo fala com o **Streamlit verdadeiro** — os passos 4 a 6 escrevem lá. Antes, fazer uma
cópia de segurança da base do Streamlit e escolher uma obra de teste.

1. **Interruptor desligado (nada muda).** Produção → uma obra em Desenho → Estado
   **Producao** → **Salvar**. Esperado: tudo como antes (supervisor, email ao cliente) e
   nenhuma caixa do Escritório.
2. **Ligar (como `admin`).** As definições do sistema só se gravam com a conta de
   administrador: o perfil normal (`paulo`) só as lê. **Sair** → entrar como **admin** →
   Configurações → **Caminhos do Sistema** → pesquisar `str` → linha «Streamlit - Enviar para
   o Aprovisionamento ao gravar uma obra em Produção (ON/OFF)» → valor **ON** → **Guardar
   Configurações** → «Configuracoes guardadas com sucesso.» → **Sair** e voltar a entrar como
   **paulo** (o Streamlit não conhece o `admin` do Martelo). Com a conta `paulo`, a página
   mostra «Só leitura…» e o Guardar fica cinzento (desde 28-10; antes dizia só «Nao foi
   possivel guardar» e o valor voltava a OFF).
3. **Recusa, sem escrever nada.** Produção → obra **26.1472_01_01_JF_VIVA** (do Paulo, ainda
   sem Caderno de Encargos no Streamlit) → **Funções** → **«Enviar para o Aprovisionamento»**.
   Esperado: caixa «Escritório (Streamlit)» com «Falta criar o Caderno de Encargos desta
   versão (no Streamlit) antes de a enviar.» Variantes: uma obra com Versão 02 → «Só a versão
   01 de cada modelo segue…»; entrar como **admin** → «Não encontrei «admin» entre os
   utilizadores do Streamlit…».
4. **Caso feliz (escreve no Streamlit).** No Streamlit, criar o Caderno de Encargos da obra
   de teste (ex.: 1472 modelo 01). No Martelo, Produção → essa obra (em Desenho) → Estado
   **Producao** → **Salvar**. Esperado: se faltar plano de corte/materiais, caixa com os
   avisos e os botões «Enviar mesmo assim» / «Só gravar no Martelo» → **Enviar mesmo
   assim**; depois o email ao cliente, como sempre; na linha de estado
   «… Escritório: ✔ Modelo 01 · Versão 01 enviado para o Aprovisionamento.»
5. **Conferir no Streamlit.** Escritório → **Aprovisionamento**: a obra aparece (até ~60 s ou
   «Atualizar»). **Histórico** da obra: «enviada» por `paulo_catarino`, motivo «Desenho
   concluído.» Tempos de Produção → **Histórico**: linha `escritorio` com
   «Desenho → Aprovisionamento · via MARTELO · motivo: Desenho concluído.»
6. **Repetir não duplica.** Funções → «Enviar para o Aprovisionamento» na mesma obra.
   Esperado: «Este modelo/versão já foi enviado em <data> por paulo_catarino (via MARTELO).»
   Para desfazer o ensaio: no Streamlit, Aprovisionamento → **«Devolver ao Desenho»**.
7. **Aviso Streamlit → Martelo.** No Streamlit, Desenhos → enviar para o Aprovisionamento
   outra obra tua que **no Martelo esteja em Desenho** (se já estiver em Producao, não há
   aviso — é o esperado). No Martelo, esperar até 5 minutos (ou reiniciar e esperar ~1,5 min). Esperado: caixa **«Aviso do Escritório (Streamlit)»** com a
   obra, «Desenho → Producao», Fonte «Escritório», «No Aprovisionamento desde <data> (…)» →
   **«Atualizar as marcadas»** → «1 obra(s) passada(s) a Produção no Martelo.» e a lista da
   Produção atualizada.
8. **Desmarcar / Ver depois.** Com duas obras no aviso: desmarcar uma e atualizar a outra →
   a desmarcada não volta a aparecer. Fechar com **«Ver depois»** → volta no dia seguinte.

## Registo de Horas: Teletrabalho só conta as horas fora do ponto (2026-10-28)

Pedido do Paulo: no Teletrabalho as horas das 08h–17h estão no **ponto da empresa**, por isso
o Martelo só deve contar as horas fora desse horário, todas como extra, sem descontar nada
(19h–21h = 2h extra; com a regra de 19-10 dava «0 + 2» e −6h no mês). Antes do código, um
mockup com 7 perguntas (`https://claude.ai/artifact/N3Rfgg521dgXB4jj3cD7qX`); ele aceitou
as 7 recomendações. Decisões em `docs/36_registo_horas.md`, secção «Teletrabalho: só as
horas fora do ponto».

Feito:

- **Regra nova do Teletrabalho:** o horário habitual das Definições fica no ponto e não conta;
  só contam as horas antes ou depois dele, todas extra; nada desconta. A folha mostra
  **«ponto + 2»** (ou só «ponto»). Uma linha que apanhe parte do horário conta só a parte de
  fora. Sem almoço; jantar e acerto ficam.
- **Janela do dia:** um dia novo de Teletrabalho abre com a **linha vazia**; cada linha diz
  «conta 2h», «conta 2h · 9h no ponto» ou «no ponto, não conta»; os botões 17h…22h, com a
  entrada vazia, põem a entrada às 17:00. Saiu a «Ausência justificada» e o «Descontar
  almoço» (só no Teletrabalho). Um dia sem linhas guarda-se («ponto») e o lembrete deixa de o
  pedir.
- **Resumo, PDF e email:** linha nova «Dias em teletrabalho (horário no ponto da empresa)».
- **Dias já gravados com a regra de 19-10:** botão **«Recalcular teletrabalho (N)…»** na página
  (só aparece se houver dias desses em meses ainda não enviados). Mostra o antes e o depois de
  cada dia e só grava com «Sim». Os meses já enviados não mudam. A janela de envio avisa se o
  mês ainda tem dias desses.
- Sem migração (as colunas `ausencia_min`/`falta_min` ficam a 0 nos dias novos). Testes em
  `tests/test_registo_horas_*.py`.

Guião de teste (reiniciar o Martelo; VS Code → «Martelo V3 — BASE REAL (martelo_v3)», entrar
como **paulo** → menu **Registo de Horas**, mês de **outubro de 2026**):

1. **Dias de teletrabalho já gravados.** Se já gravou dias de Teletrabalho em outubro, aparece
   em baixo, ao lado de «Importar da app antiga…», o botão **«Recalcular teletrabalho (N)…»**.
   Carregar. Esperado: uma lista com cada dia, por exemplo «ter 27/10:  0 + 2 (−6h)  →  ponto +
   2 (+2h)», e o total desses dias «passam de … para …». Conferir e carregar em **Sim**.
   Esperado: na folha esses dias passam a «ponto + N», o botão desaparece e a linha de estado
   diz «N dia(s) de Teletrabalho recalculado(s) com a regra nova». (Sem dias desses, o botão
   não aparece: passar ao 2.)
2. **Dia novo.** Duplo clique num dia útil de outubro sem registo (ex.: **sexta 30**) → marcar
   **Teletrabalho**. Esperado: o texto por baixo diz «Dia na empresa com horas extra fora do
   horário. Das 08:00 às 17:00 as horas ficam no ponto da empresa…»; uma linha **vazia**;
   não há «Descontar almoço» nem «Ausência justificada»; resultado **«ponto»** / «sem horas
   extra · o horário fica no ponto da empresa · não desconta nada».
3. Carregar no botão **19h**. Esperado: a linha fica **17:00–19:00**, com «conta 2h» a verde;
   resultado **«ponto + 2»** / «2h extra (fora do horário) · não desconta nada».
4. Mudar a Entrada para **08:00** (08:00–19:00). Esperado: continua **«ponto + 2»**; a linha
   diz «conta 2h · 9h no ponto» e o detalhe «08:00–17:00 fica no ponto da empresa».
5. Mudar para Entrada **19:00**, Saída **21:00** (o exemplo do pedido). Esperado: **«ponto +
   2»**. **Guardar.** Na folha: Horas **ponto + 2**, Normais vazio, Extra **+2h**, Observações
   «Teletrabalho». No resumo: «Descontos» não mexe e o «Total de horas extra» sobe 2h.
6. **Linha dentro do horário:** abrir outra vez o dia 30 → «+» → linha 2 **10:00–12:00**.
   Esperado: a linha 2 diz «no ponto, não conta» (cinzento) e o resultado fica **«ponto + 2»**.
   **Fechar** sem guardar.
7. **Jantar:** dia 30 → linha 1 **19:00–23:00** → marcar **«Descontar jantar»**. Esperado:
   **«ponto + 3»**. **Fechar** sem guardar.
8. **Dia sem horas fora:** duplo clique noutro dia útil por registar → **Teletrabalho** →
   deixar a linha vazia → **Guardar**. Esperado: grava; na folha Horas **«ponto»** e o dia
   deixa de aparecer «por registar».
9. **Folha em PDF.** Esperado: os dias de teletrabalho com Extra «+2»… e, no quadro do fim,
   depois do subsídio, a linha **«Dias em teletrabalho (horário no ponto da empresa)»** com o
   número de dias.
10. **Enviar à contabilidade…** (só ver; **não enviar**). Esperado: no resumo e no texto do
    email aparece «Dias em teletrabalho (horário no ponto da empresa): N». Carregar em
    «Corrigir primeiro».
11. Os dias usados no teste (30 e o do passo 8): apagar («Apagar dia» → Sim) ou pôr lá as horas
    verdadeiras.

## CSV do iMos para a Lista Material: coluna Sub_Artigo (2026-10-29, ENSAIO ronda 1)

Pedido do Paulo: no CSV que o iMos exporta para a Lista Material
(`I:\Cutrite\Work\Cutrite_Import_CSV\<obra>_Lista_Corte.csv`) não sai o nome dos artigos que
estão **dentro** do artigo principal (ex.: o bloco de gavetas `BL_3GVT_RP_01`, Group type =
Artigo, dentro do `RP_A_01_ESQ` na obra de teste `APAGAR_14`). Quer um `.cfg` novo com uma
coluna para esses sub-artigos; as colunas CNC/ABD/BHT podem sair. Não mexe no programa
Martelo: é um `.cfg` do iMos e um verificador. Detalhe em `scripts/imos_cfg/README.md`.

Descoberto:

- O `.cfg` que o iMos usa está **dentro da base** (`BINDATA`), não na pasta `I:\CFG`: tem de
  ser importado no princípio (Element Manager). O princípio de ensaio
  `EXPORT_CSV_CUT_RITE_LE_V1` tinha lá dentro o `Homag_DF_Productionmanager.cfg` — por isso o
  teste dele saiu em XML, em `I:\Cutrite\Work\Cutrite_Import_CSV\Productionmanager\Project.xml`.
- **Defeito que já existe:** o `ACCUMULATE` atual junta peças iguais de sub-artigos de RPs
  diferentes numa só linha, com o RP da primeira (as peças de sub-artigos têm `POSSTR`
  vazio). O total corta-se certo, mas a coluna Artigo fica errada. Visto em 5 obras com o CSV
  posterior à última gravação; ex.: `CRW_2128_2711_01`, «Gaveteiro Lateral Gaveta 451×135»
  são 6 no RP_01 + 6 no RP_02 + 6 no RP_03 e o CSV tem 18 no RP_01.

Feito (ronda 1, ensaio):

- `EXPORT_CSV_CUT_RITE_LE_V2.cfg` (em `I:\CFG` e em `scripts/imos_cfg`): igual ao atual nas
  colunas 1–19; coluna 20 **Sub_Artigo** (`IFEMPTY[POSSTR;ARTNR;TEXT[]]`: nome do artigo mais
  próximo quando a peça está num sub-artigo; vazio no resto); sem CNC/ABD/BHT; `ACCUMULATE`
  com `ARTNR_NR_ID`. Só no ensaio: 4 colunas `DIAG_*` e `SUBDIRNAME=TESTE_SUBARTIGOS`.
  **Erro meu (corrigido na ronda 2):** o ficheiro não foi para a subpasta; saiu na pasta de
  cima com o nome colado (`TESTE_SUBARTIGOSAPAGAR_14_Lista_Corte.csv`), porque o
  `SUBDIRNAME` só funciona se o nome do ficheiro começar por `\`.
- `scripts/imos_cfg/verificar_csv_subartigos.py`: compara o CSV com a base do iMos (só
  SELECT). Com o CSV atual da `APAGAR_14` dá «OK» (110 linhas).

Guião de teste (ronda 1):

1. **Element Manager** → **Processar transferência de dados** → pasta **LANCA_ENCANTO** →
   **EXPORT_CSV_CUT_RITE_LE_V1**. Em «Default Settings», botão **↓ (Importar)** → escolher
   `I:\CFG\EXPORT_CSV_CUT_RITE_LE_V2.cfg` (= `\\SERVER_LE\Homag_iX\CFG`). Esperado: o campo
   **File** passa a `EXPORT_CSV_CUT_RITE_LE_V2.cfg`. Não mexer em «Set as Default»,
   «Configuration of path» (Standard) nem «Output path» (`I:\Cutrite\Work\Cutrite_Import_CSV`).
   **Guardar**. (Nada se perde: o Productionmanager continua no princípio
   `Homag_DF_Productionmanager` e o ficheiro na pasta CFG.)
2. **iX CAD** com a obra **APAGAR_14** aberta → gravar com a caixa **«Lista de peças»**
   marcada → **DESIGN › Output › Processar transferência de dados** → marcar **só**
   `EXPORT_CSV_CUT_RITE_LE_V1` → ✓. Esperado: «Todos os ficheiros foram criados!» e o
   ficheiro novo `I:\Cutrite\Work\Cutrite_Import_CSV\TESTE_SUBARTIGOS\APAGAR_14_Lista_Corte.csv`.
   O `APAGAR_14_Lista_Corte.csv` da pasta de cima **não** muda.
3. Abrir esse CSV no Bloco de Notas. Esperado: o cabeçalho acaba em
   `Cliente_Final;Sub_Artigo;DIAG_ARTNR;DIAG_TOPO;DIAG_POSSTR;DIAG_ARTNR_NR_ID;`; as linhas do
   bloco de gavetas do **RP_A_01_ESQ** (Gaveteiro Tampo/Fundo/Lateral/Vista, Frente de gaveta,
   Gaveteiro Lateral/Traseira/Fundo Gaveta — 21 peças) têm `BL_3GVT_RP_01` na coluna
   Sub_Artigo; todas as outras linhas têm Sub_Artigo vazio.
4. **iX Organizer** → **Order Manager** → selecionar a obra **CRW_2128_2711_01** (obra
   antiga, só se lê) → **Processar transferência de dados** → **só**
   `EXPORT_CSV_CUT_RITE_LE_V1` → ✓. Esperado:
   `...\TESTE_SUBARTIGOS\CRW_2128_2711_01_Lista_Corte.csv`, com o «GAVETEIRO 3GV + 1VISTA» na
   coluna Sub_Artigo e as peças do gaveteiro **separadas por RP** (ex.: «Gaveteiro Lateral
   Gaveta 451×135» com Qt. 6 no RP_01, 6 no RP_02 e 6 no RP_03, e não 18 no RP_01).
5. Avisar o Claude: ele corre `verificar_csv_subartigos.py` nas duas obras, lê as colunas
   `DIAG_*` e prepara a versão final (sem `DIAG_*`, na pasta normal). Só depois se decide
   importar no princípio por defeito `EXPORT_CSV_CUT_RITE_LE` e ajustar o modelo da Lista
   Material (coluna U da `LISTA_ORDENADA` passa de «CNC» a «Sub_Artigo»).

### Ronda 2: colunas finais (2026-10-29)

Resultado da ronda 1 (o Paulo testou a `APAGAR_14`; a `CRW_2128_2711_01` ficou de fora por ser
antiga): `DIAG_ARTNR` sai certo — `BL_3GVT_RP_01` nas 10 linhas (21 peças) do gaveteiro do
`RP_A_01_ESQ`, o nome do RP nas outras — e o verificador dá «OK» (110 linhas, igual ao CSV
antigo, por isso o `ARTNR_NR_ID` no `ACCUMULATE` não estragou a junção). A coluna
`Sub_Artigo` (`IFEMPTY`) falhou: saiu ao contrário. O `TOPARTICLE_NAME[ARTNR_NR_ID]` também
funciona.

Decisões do Paulo: ordem `… Enc.; Cliente; Artigo; SubArtigo; Notas …` — a coluna **RP passa a
chamar-se Artigo** e a **SubArtigo** (= `DIAG_ARTNR`, ou seja `ARTNR`) fica à direita; o
ficheiro volta ao nome normal `<obra>_Lista_Corte.csv`; primeiro afina-se a exportação, depois
o Excel; é ele que importa o `.cfg` no princípio por defeito quando estiver afinado.

Feito: `EXPORT_CSV_CUT_RITE_LE_V2.cfg` final (em `I:\CFG` e no repositório) — colunas 1–15
iguais, 16 Artigo, 17 SubArtigo, 18 Notas, 19 Notas_1, 20 Cliente_Final (as duas últimas têm
dados em obras reais: 15 e 856 linhas em 500 CSV), sem `DIAG_*` nem `SUBDIRNAME`. Nas peças
fora de sub-artigo o SubArtigo repete o nome do artigo (é o que o `ARTNR` dá).

**Falta no Excel — não esquecer** (detalhe em `scripts/imos_cfg/README.md`, «Falta no
Excel»): a macro `Import_CSV_Imos_1` procura o cabeçalho «RP» e copia as colunas **por
posição**; com o CSV novo o SubArtigo cairia em **Notas** e as notas em Notas_1. Por isso o V2
**não vai para o princípio por defeito** antes de a macro passar a copiar por nome e a
`LISTA_ORDENADA` ganhar a coluna SubArtigo à direita de Artigo.

Guião de teste (ronda 2):

1. **Element Manager** → **Processar transferência de dados** → **LANCA_ENCANTO** →
   **EXPORT_CSV_CUT_RITE_LE_V1** → botão **↓ (Importar)** → outra vez
   `I:\CFG\EXPORT_CSV_CUT_RITE_LE_V2.cfg` (o ficheiro mudou; o iMos usa a cópia que tem na
   base, por isso é preciso importar de novo) → **Guardar**.
2. **iX CAD**, obra **APAGAR_14** → gravar com **«Lista de peças»** → **Processar transferência
   de dados** → **só** `EXPORT_CSV_CUT_RITE_LE_V1` → ✓. Se perguntar «Substituir ficheiro
   existente?» → **Sim**. Esperado: `I:\Cutrite\Work\Cutrite_Import_CSV\APAGAR_14_Lista_Corte.csv`
   (o normal, substituído — é obra de teste).
3. Abrir o CSV no Bloco de Notas (não gravar no Excel). Esperado: cabeçalho
   `Descricao;…;Enc.;Cliente;Artigo;SubArtigo;Notas;Notas_1;Cliente_Final;`; 110 linhas;
   `BL_3GVT_RP_01` na coluna SubArtigo das 10 linhas do gaveteiro do RP_A_01_ESQ; nas
   outras, o SubArtigo igual ao Artigo.
4. **Não** usar o V1 em obras reais até o Excel estar adaptado (o CSV tem o mesmo nome e a
   Lista Material importá-lo-ia com as colunas trocadas).
5. Avisar o Claude para conferir com o verificador.

### Ronda 3: SubArtigo vazio quando o nome é igual ao artigo (2026-10-29, ENSAIO)

Resultado da ronda 2: exportação OK (o Paulo confirmou no Excel). Pedido novo: a coluna
Artigo fica como está; a **SubArtigo só mostra o nome quando é diferente do nome do artigo
principal, senão fica vazia**.

Descoberto:

- O `IFEMPTY[x;se_vazio;se_não]` funciona (confirmado no XML do Productionmanager); o que
  falhou na ronda 1 foi o `TEXT[]` vazio. Para «vazio» usa-se o campo `VENEER_ID`, que está
  vazio em todas as peças das obras recentes (139 903).
- A coluna Artigo mostra a **posição**, que em ~9 % dos artigos é um número («1», «001») e não
  o nome (ex.: `1870_01_26_JF_VIVA`, artigo `RP_A_01a` na posição `1`). Por isso o SubArtigo
  compara **nome com nome**: `IFEQUAL[ARTNR;TOPARTICLE_NAME[ARTNR_NR_ID];VENEER_ID;ARTNR]`.
- Com esta regra também aparecem sub-artigos com posição própria e nome diferente («Peça de
  pontos», «Grupo Article Designer», `WC_A_01_MOB1_SUITE_B`); os artigos compostos com o mesmo
  nome (ex. `RP_D_15_RC_FRENTE`) ficam vazios.
- A sintaxe do `IFEQUAL` não está documentada: o ensaio leva 3 colunas `TESTE_*` no fim para a
  confirmar (e uma alternativa, se falhar).

Guião de teste (ronda 3):

1. **Element Manager** → **Processar transferência de dados** → **LANCA_ENCANTO** →
   **EXPORT_CSV_CUT_RITE_LE_V1** → **↓ (Importar)** → `I:\CFG\EXPORT_CSV_CUT_RITE_LE_V2.cfg`
   (mudou outra vez) → **Guardar**.
2. **iX CAD**, obra **APAGAR_14** → gravar com **«Lista de peças»** → **Processar transferência
   de dados** → **só** `EXPORT_CSV_CUT_RITE_LE_V1` → ✓ → «Substituir?» **Sim**. Se der erro,
   copiar a mensagem para o Claude.
3. Esperado em `I:\Cutrite\Work\Cutrite_Import_CSV\APAGAR_14_Lista_Corte.csv`:
   - **SubArtigo** = `BL_3GVT_RP_01` nas 10 linhas do gaveteiro do RP_A_01_ESQ e **vazio** em
     todas as outras;
   - no fim, `TESTE_IFEQUAL_TXT` = `DIFERENTE` no gaveteiro e `IGUAL` no resto;
     `TESTE_IFEMPTY_CAMPO` = `BL_3GVT_RP_01` no gaveteiro e vazio no resto;
     `TESTE_IFEMPTY_TXT` = `VAZIO` no gaveteiro e `CHEIO` no resto.
4. Avisar o Claude: ele confere com o verificador e tira as colunas `TESTE_*` (versão final).

### Ronda 4: versão final da exportação, regra do SubArtigo no Excel (2026-10-29)

Resultado da ronda 3: o SubArtigo continuou com `RP_A_01_*` nas peças fora de sub-artigos.
As 3 colunas de teste mostraram porquê: no iMos, `IFEQUAL` e `IFEMPTY` com um campo simples à
cabeça devolvem **sempre o valor desse campo** (até `IFEMPTY[POSSTR;TEXT[VAZIO];TEXT[CHEIO]]`
deu `RP_A_01_DIR`). Não há forma de fazer o «vazio se igual» no `.cfg`.

Decisão do Paulo: a regra passa para o **Excel** (como outras regras que a macro já faz ao ler
o CSV), e o CSV leva no fim uma coluna técnica **ArtigoNome** (nome do artigo principal,
`TOPARTICLE_NAME[ARTNR_NR_ID]`). O Excel compara o SubArtigo com ela, e não com a coluna
Artigo, porque o Artigo mostra a posição: nas cozinhas é `001`, `002`… (ex. `1431_02_26_CRW`,
posição `001` = `MB_01_GVT_PL`); comparar com o Artigo deixaria o SubArtigo preenchido em
todas as peças dessas obras.

Feito: `EXPORT_CSV_CUT_RITE_LE_V2.cfg` final em `I:\CFG` e no repositório — `… Cliente;
Artigo; SubArtigo; Notas; Notas_1; Cliente_Final; ArtigoNome`, SubArtigo = `ARTNR`, sem
colunas de teste. O verificador aplica a mesma regra que o Excel vai aplicar e dá «OK» com os
dados do ensaio da ronda 1 (que já traziam os dois nomes).

Guião de teste (ronda 4):

1. **Element Manager** → **Processar transferência de dados** → **LANCA_ENCANTO** →
   **EXPORT_CSV_CUT_RITE_LE_V1** → **↓ (Importar)** → `I:\CFG\EXPORT_CSV_CUT_RITE_LE_V2.cfg` →
   **Guardar**.
2. **iX CAD**, obra **APAGAR_14** → gravar com **«Lista de peças»** → **Processar transferência
   de dados** → **só** `EXPORT_CSV_CUT_RITE_LE_V1` → ✓ → «Substituir?» **Sim**.
3. Esperado em `I:\Cutrite\Work\Cutrite_Import_CSV\APAGAR_14_Lista_Corte.csv`: cabeçalho
   `…;Cliente;Artigo;SubArtigo;Notas;Notas_1;Cliente_Final;ArtigoNome;`; 110 linhas; SubArtigo =
   `BL_3GVT_RP_01` no gaveteiro do RP_A_01_ESQ e o nome do RP no resto (o Excel é que o vai
   apagar); ArtigoNome = `RP_A_01_ESQ`, `RP_A_01_DIR`, … em todas as linhas.
4. A seguir: adaptar o Excel da Lista Material (ver `scripts/imos_cfg/README.md`, «Falta no
   Excel»). Só depois o V2 vai para o princípio por defeito (é o Paulo que o importa).

**TESTADO (29-10-2026, 11h44):** o Paulo exportou a `APAGAR_14` com a versão final; o
`verificar_csv_subartigos.py` dá «OK» (110 linhas; colunas `…;Artigo;SubArtigo;Notas;Notas_1;
Cliente_Final;ArtigoNome`; as 21 peças do `BL_3GVT_RP_01` no `RP_A_01_ESQ`). A exportação
está afinada; falta o Excel. Por provar ainda: a correção do `ACCUMULATE` numa obra com o
mesmo sub-artigo em dois RPs.

### Ronda 5: coluna ISPEC, forma da peça (2026-10-29, ENSAIO)

Pedido do Paulo: pôr no CSV o `ISPEC` (0 = retangular de 4 lados, 1 = 4 lados com contorno,
2 = mais de 4 lados, 3 = não é painel), para o Excel avisar nas Notas que a peça tem forma
especial e pode ter CAM. Na `APAGAR_14` ele criou duas peças em L para testar: **PECA_L**
(«Topo», L desenhado com 6 orlas) e **RECORTE_L** («Teto», retangular com o recorte interior
`REC_CNT_L_CIMA_TRAS`).

Descoberto na base: PECA_L tem **ISPEC 2**; RECORTE_L tem **ISPEC 0**, porque o L é um
contorno interior (perfil `PTYPE='I'` na `IDBPRF`) e o contorno exterior continua com 4 lados.
Nas 160 obras recentes há **382 peças (48 obras) assim**, quase todas com recortes de rodapé
(`REC_CNT_L_RODAPE_FRENTE/TRAS`) — o ISPEC sozinho não as apanha. Valores do ISPEC nessas obras:
30 676 × 0, 84 × 1, 348 × 2, 108 × 3 e 30 × 4 (o 4 não está documentado). O `ACCUMULATE` não
junta peças de formas diferentes.

Feito: `.cfg` V2 com a coluna **ISPEC** depois de ArtigoNome e 3 colunas de ensaio
`TESTE_EDGECOUNT`, `TESTE_PRFCNT`, `TESTE_IDBPRF_PRFID` (campos do motor que podem contar ou
dizer os perfis, à procura de um que apanhe o recorte interior). O verificador confere o
ISPEC linha a linha e marca as peças com recorte interior.

Guião de teste (ronda 5):

1. **Element Manager** → **Processar transferência de dados** → **LANCA_ENCANTO** →
   **EXPORT_CSV_CUT_RITE_LE_V1** → **↓ (Importar)** → `I:\CFG\EXPORT_CSV_CUT_RITE_LE_V2.cfg` →
   **Guardar**.
2. **iX CAD**, obra **APAGAR_14** (com a PECA_L e a RECORTE_L) → gravar com **«Lista de
   peças»** → **Processar transferência de dados** → **só** `EXPORT_CSV_CUT_RITE_LE_V1` → ✓ →
   «Substituir?» **Sim**. Se der erro, mandar a mensagem ao Claude.
3. Esperado no `APAGAR_14_Lista_Corte.csv` (abrir no Bloco de Notas): 112 linhas (as 110 + as
   2 peças em L); coluna **ISPEC** = `2` na linha «Topo» (Artigo `PECA_L`) e `0` em todas as
   outras, incluindo «Teto» (Artigo `RECORTE_L`); nas `TESTE_*` não há resultado esperado:
   é o que se quer descobrir.
4. Avisar o Claude: ele confere e decide com o Paulo como apanhar o recorte interior.

**1.ª tentativa (29-10-2026, ~13h): «Erro no ficheiro!APAGAR_14_Lista_Corte.csv».** Não era o
`.cfg`: o CSV estava aberto noutro programa (Windows 0x80070020, «está a ser utilizado por
outro processo»; deixava ler mas não escrever, como o Excel) e o iMos não o conseguia
substituir. O ficheiro ficou como estava às 11h44. Neste PC não havia Excel visível; só um
`EXCEL.EXE -Embedding` invisível, aberto desde 27-10 às 14h29 por outro programa, sem livros.
Antes de exportar outra vez: fechar o que tiver o CSV aberto (Excel, também noutro PC; o painel
de pré-visualização do Explorador com o CSV selecionado). Para ver o CSV, usar o Notepad++.

**2.ª tentativa (29-10-2026, 14h38): caixas «Erro no ficheiro de configuração.
Chave:STRING_MAT / EDGECOUNT (e PRFCNT) / O campo não existe na base de dados!»**, uma atrás da
outra (uma por peça e por campo). Quem as mostrava era o `idbcclg.exe`, o motor da
transferência, que corre à parte do iX CAD e ficou preso. O OK enviado de fora não as
fechava, por isso o Claude terminou o processo, a pedido do Paulo.

O CSV ficou escrito até meio (54 linhas, a última cortada) e as linhas saíram com 23 colunas
em vez de 25, porque os campos que não existem desaparecem da linha. Mesmo assim mostrou o
que interessava:
- **ISPEC certo:** `2` no «Topo» (`PECA_L`) e `0` no «Teto» (`RECORTE_L`) e nas outras peças.
- **Nenhum `TESTE_*` serve:** `EDGECOUNT` e `PRFCNT` não existem, e o `IDBPRF_PRFID` sai vazio.

Os recortes interiores ficam para o plano B (princípio «Views» ou o Martelo ler a `IDBPRF`).

### Ronda 6: `.cfg` V2 final, sem colunas de ensaio (2026-10-29, TESTADO às 15h05)

Feito: `gerar_cfg_v2.py` com `TESTES = []`. O `.cfg` fica com 22 colunas,
`…;Cliente_Final;ArtigoNome;ISPEC;`, e foi copiado para `I:\CFG\EXPORT_CSV_CUT_RITE_LE_V2.cfg`
(igual ao do repositório).

Guião de teste (ronda 6):

1. Se voltar a aparecer uma caixa «IDBCCLG25» que não fecha: **Gestor de Tarefas** →
   **idbcclg** → **Terminar tarefa** (não mexe na obra).
2. **Element Manager** → **Processar transferência de dados** → **LANCA_ENCANTO** →
   **EXPORT_CSV_CUT_RITE_LE_V1** → **↓ (Importar)** → `I:\CFG\EXPORT_CSV_CUT_RITE_LE_V2.cfg` →
   **Guardar**. Sem isto o iMos continua com o `.cfg` do ensaio e as caixas voltam.
3. **iX CAD**, obra **APAGAR_14** → gravar com **«Lista de peças»** → **Processar
   transferência de dados** → **só** `EXPORT_CSV_CUT_RITE_LE_V1` → ✓ → «Substituir?» **Sim**.
   Não deve aparecer nenhuma caixa de erro.
4. Esperado no `APAGAR_14_Lista_Corte.csv` (abrir no Notepad++): 112 linhas de peças, todas
   com 22 colunas, a acabar em `…;ArtigoNome;ISPEC;`; **ISPEC** = `2` no «Topo» (Artigo
   `PECA_L`) e `0` nas outras, incluindo o «Teto» do `RECORTE_L`.
5. Avisar o Claude: ele corre o verificador (`verificar_csv_subartigos.py APAGAR_14`).

**Resultado (29-10-2026, 15h05): OK.** Sem caixas de erro. O CSV tem 112 linhas de peças +
cabeçalho, todas com 22 colunas e fim de linha CRLF. O verificador diz «Artigo, SubArtigo e
quantidades do CSV batem certo com a base» e «ISPEC certo em todas as linhas»: `2` no «Topo»
(`PECA_L`), `0` no «Teto» (`RECORTE_L`, que tem recorte interior e por isso não é apanhado
pelo ISPEC) e `0` nas outras. A exportação V2 está fechada. Falta:
- o Excel (README `scripts/imos_cfg`, «Falta no Excel»), incluindo o texto do aviso do ISPEC;
- o plano B para os recortes interiores;
- provar o `ACCUMULATE` numa obra com o mesmo sub-artigo em dois RPs;
- depois disto, o Paulo passa a V2 para o princípio por defeito.

### Ronda 7: `.cfg` V1 com Posicao, Artigo/SubArtigo e Piso (2026-10-29, ENSAIO)

O Paulo deu nomes novos, no `imos.msg`, aos campos do artigo no iX CAD:
- 10410 «Pos. Number» passa a **Posicao**;
- 6700 «Hierarchy» passa a **Hierarquia de Artigo**;
- 41 «Name of Element Group» passa a **Artigo/SubArtigo**;
- 1219 «Name» passa a **Piso**.

Pediu um `.cfg` com as colunas Posicao, Artigo/SubArtigo e Piso. Esse `.cfg` é o
`EXPORT_CSV_CUT_RITE_LE_V1.cfg`, feito a partir da V2, que fica como cópia de referência.

Descoberto na base:
- O Piso é a coluna `IDBINFO.CPID` do artigo. Na `APAGAR_14` o `RP_04_DIR` tem Posicao
  `Fração_A` e Piso `Piso 1º`; os outros artigos têm `.` (o valor por defeito).
- Num sub-artigo o «Name» é o ID dele (`49187` no `BL_3GVT_RP_01`).
- No `.cfg`, a Posicao e o Artigo/SubArtigo já existiam: são as colunas Artigo e SubArtigo da
  V2, com outro nome.
- Para o Piso usa-se `ART_CPID`. O prefixo `ART_` lê as colunas da `IDBINFO` do artigo da
  peça. Foi lido no motor (`IDBCCLG25.dll`) e a imos não o documenta: é o que este ensaio
  confirma.

Feito: `gerar_cfg_v1_piso.py` gera o `.cfg` com 23 colunas,
`…;Cliente;Posicao;Artigo/SubArtigo;Piso;Notas;Notas_1;Cliente_Final;ArtigoNome;ISPEC;`, e
copiou-se para `I:\CFG\EXPORT_CSV_CUT_RITE_LE_V1.cfg`. O `V1.cfg` antigo (ensaio do cabeçalho
da obra, de 07-10) ficou em `I:\CFG\EXPORT_CSV_CUT_RITE_LE_V1.cfg.copia_2026-10-29_173746`. O
verificador passou a conferir também o Piso.

Guião de teste (ronda 7):

1. Se o `EXPORT_CSV_CUT_RITE_LE_V1.cfg` estiver aberto no Notepad++, ele pergunta se quer
   recarregar: **Sim** (não gravar por cima).
2. **Element Manager** → **Processar transferência de dados** → **LANCA_ENCANTO** →
   **EXPORT_CSV_CUT_RITE_LE_V1** → **↓ (Importar)** → `I:\CFG\EXPORT_CSV_CUT_RITE_LE_V1.cfg` →
   **Guardar**.
3. **iX CAD**, obra **APAGAR_14** (com o `RP_04_DIR`: Posicao `Fração_A`, Piso `Piso 1º`) →
   gravar com **«Lista de peças»** → **Processar transferência de dados** → **só**
   `EXPORT_CSV_CUT_RITE_LE_V1` → ✓ → «Substituir?» **Sim**.
4. Se aparecer «Erro no ficheiro de configuração… ART_CPID… O campo não existe na base de
   dados!»: **Gestor de Tarefas** → **idbcclg** → **Terminar tarefa**, e avisar o Claude. O
   prefixo `ART_` não serve e o Piso tem de vir por outro caminho.
5. Esperado no `APAGAR_14_Lista_Corte.csv` (abrir no Notepad++): 112 linhas de peças, todas
   com 23 colunas.
   - Posicao: `Fração_A` nas linhas do `RP_04_DIR` e o nome nas outras.
   - Artigo/SubArtigo: `RP_04_DIR` (ou `BL_3GVT_RP_01` no gaveteiro do `RP_A_01_ESQ`).
   - Piso: `Piso 1º` nas linhas do `RP_04_DIR`; `.` nas dos outros artigos; `49187` nas do
     gaveteiro (é o «Name» do sub-artigo; o Excel vai corrigir).
6. Avisar o Claude: ele corre o verificador (`verificar_csv_subartigos.py APAGAR_14`).

**Resultado (29-10-2026, 18h26):** não houve caixas de erro e as 112 linhas saíram com 23
colunas. Posicao e Artigo/SubArtigo estão certos: `Apart_B`/`RP_01` (o antigo `RP_A_01_ESQ`,
agora com Piso `R/C`) e `Fração_A`/`RP_04_DIR`. **O Piso saiu vazio em todas as linhas.**

O código do motor explica porquê. O `ART_<campo>` não lê a `IDBINFO`: lê o «Name» do artigo e
procura o `<campo>` no artigo do **catálogo** com esse nome. Como «R/C» e «Piso 1º» não são
artigos do catálogo, vem vazio.

O campo que lê a coluna `CPID` do artigo é o **`CP90NAME`**, que a imos usa nos `.cfg` dela;
o `IDBINFO_CPID` faz o mesmo.

### Ronda 8: Piso com `CP90NAME` (2026-10-29, TESTADO às 19h40)

Feito: `gerar_cfg_v1_piso.py` com o Piso = `CP90NAME`. O resto do `.cfg` V1 fica igual (23
colunas) e foi copiado para `I:\CFG\EXPORT_CSV_CUT_RITE_LE_V1.cfg`.

Guião de teste (ronda 8):

1. **Element Manager** → **Processar transferência de dados** → **LANCA_ENCANTO** →
   **EXPORT_CSV_CUT_RITE_LE_V1** → **↓ (Importar)** → `I:\CFG\EXPORT_CSV_CUT_RITE_LE_V1.cfg` →
   **Guardar**.
2. **iX CAD**, obra **APAGAR_14** → gravar com **«Lista de peças»** → **Processar
   transferência de dados** → **só** `EXPORT_CSV_CUT_RITE_LE_V1` → ✓ → «Substituir?» **Sim**.
   Se o CSV estiver aberto no Excel, fechá-lo antes; se não, dá «Erro no ficheiro!».
3. Esperado no `APAGAR_14_Lista_Corte.csv` (abrir no Notepad++), coluna **Piso**:
   - `R/C` nas linhas do `RP_01` (Posicao `Apart_B`);
   - `49187` nas do gaveteiro `BL_3GVT_RP_01`: é o «Name» do sub-artigo, que o Excel vai
     trocar pelo `R/C` do principal;
   - `Piso 1º` nas do `RP_04_DIR`;
   - `.` nas outras.
4. Avisar o Claude: ele corre o verificador (`verificar_csv_subartigos.py APAGAR_14`).

**Resultado (29-10-2026, 19h40): OK.** O CSV tem 112 linhas de peças (196 peças) + cabeçalho,
todas com 23 colunas e fim de linha CRLF. O verificador confirmou Posicao, Artigo/SubArtigo,
quantidades, ISPEC e Piso em todas as linhas:

| Posicao | Artigo/SubArtigo | Piso | ArtigoNome | Linhas |
|---|---|---|---|---|
| `Apart_B` | `BL_3GVT_RP_01` | `49187` | `RP_01` | 10 |
| `Apart_B` | `RP_01` | `R/C` | `RP_01` | 21 |
| `Fração_A` | `RP_04_DIR` | `Piso 1º` | `RP_04_DIR` | 24 |
| `PECA_L`, `RECORTE_L`, `RP_A_01_DIR`, `RP_A_02_ESQ` | (o mesmo) | `.` | (o mesmo) | 57 |

ISPEC: `2` no «Topo» (PECA_L) e `0` nas outras. A exportação V1 fica fechada. Falta:
- o Excel (README `scripts/imos_cfg`, «Falta no Excel»):
  - procurar as colunas pelo nome (Posicao, Artigo/SubArtigo, Piso);
  - nas linhas de sub-artigos, pôr o Piso do principal (`R/C` em vez de `49187`);
  - `.` → vazio;
  - aviso do ISPEC nas Notas;
- passar o V1 para o princípio por defeito, o que o Paulo faz depois do Excel.

## Lista Material: lista de peças lida da base do iMos, em ENSAIO (2026-10-29)

Pedido do Paulo (29-10-2026, noite): explorar a lista de peças tirada diretamente da base do
iMos, como já se faz nas ferragens, em vez do CSV do `.cfg`. **Em ensaio e em paralelo**: o
caminho normal (CSV do `.cfg` + macro `Import_CSV_Imos_1`) **não muda**. Se ficar complexo,
aborta-se e volta-se ao CSV. Antes de mexer, o Paulo fez uma cópia do modelo:
`Lista_Material_IMOS_MARTELO - Cópia.xltm`.

Porquê: o `.cfg` não dá o Piso do artigo principal às peças dos sub-artigos (o gaveteiro da
APAGAR_14 saía com `49187`, o «Name» do próprio sub-artigo). Além disso, no CSV da 1608_03 o
`.cfg` junta numa linha peças iguais com notas diferentes: a nota «Rasgo 'Tupia' MDF 3MM 1
comp» passa para a peça errada no RP_APT4_14.

O que mudou:
- **Martelo** (`app/services/lista_corte_imos_base_service.py`): lê a obra na base do iMos
  (só SELECT) e escreve um CSV com as mesmas 22 colunas do CSV do `.cfg`, pela mesma ordem.
  No fim leva mais quatro colunas: `Artigo/SubArtigo`, `Piso` (do artigo principal, vazio
  quando é `.`), `ArtigoNome` e `ISPEC`. Compara com o CSV do `.cfg` e escreve um relatório.
- **Martelo, Produção** → **Funções** → **«Lista Material da base iMos (ensaio)…»**. Tudo vai
  para a subpasta `Ensaio_Lista_Base_iMos` da obra: o CSV, o relatório e o Excel
  `Lista_Material_<obra>_BASE.xlsm`. A Lista Material da obra não é tocada, e o Enviar
  CUT-RITE, o Analisar e os PDFs continuam a usar só a dela.
- **Modelo do Excel** (`Lista_Material_IMOS_MARTELO.xltm`, no servidor): ganha a macro
  **`Import_Base_Imos_1`**, que fica no fim do módulo `modImportCSVImos_1` (agora versionado em
  `scripts/vba`). Faz os mesmos passos da `Import_CSV_Imos_1`: Qt.=0, RP, Rasgo, ordem da
  DEFENICOES e Veio. A única diferença é que importa o CSV do Martelo. A `Import_CSV_Imos_1`
  ficou igual, letra a letra.

Confirmado antes de entregar:
- as 22 colunas são iguais às do CSV do `.cfg` em 8 obras (~2100 linhas);
- numa cópia do modelo, a macro compila. A LISTA_ORDENADA feita com a lista da base saiu igual
  à feita com o CSV do `.cfg`:
  - na **0993_04**, linha a linha;
  - na **1849_01**, com as mesmas peças e quantidades (só muda a ordem de linhas com a mesma
    descrição);
  - na **1608_03**, só nas 4 linhas do RP_APT4_14 em que o `.cfg` troca as notas.

Guião de teste:

1. Fechar o Martelo e voltar a abri-lo (para carregar a versão nova).
2. **Produção** → escolher a obra **1608_03_26_HIRONDELLES** (o CSV do iMos foi exportado a
   29-10 às 16h23). Confirmar que o campo **Nome Enc IMOS IX** diz `1608_03_26_HIRONDELLES`.
3. **Funções** → **«Lista Material da base iMos (ensaio)…»**.
4. Esperado na 1.ª caixa:
   - «Lista da base: 480 linhas, 748 peças»;
   - «CSV do iMos: … 499 linhas, 748 peças»;
   - «Resultado: 7 diferença(s)», todas no `RP_APT4_14_P_CORRER` (as notas «Rasgo 'Tupia'»
     e uma no CNC_1).

   Se o desenho tiver sido gravado depois das 16h23, aparece o aviso «o desenho foi gravado
   DEPOIS de o CSV ser exportado».
5. Clicar **Sim**. O Excel abre-se e a macro pergunta pelas linhas com **Qt.=0** (o
   RP_APT7_12 tem quantidade 0 no iMos): responder como na importação normal (**Não**).
6. Na caixa «A LISTA_ORDENADA do Excel de ensaio foi preenchida», clicar **Sim** para o
   AUTOMATION. No fim, o Excel de ensaio abre-se.
7. Esperado:
   - na pasta da obra, uma subpasta **`Ensaio_Lista_Base_iMos`** com 3 ficheiros:
     - `1608_03_26_HIRONDELLES_Lista_Corte_Base.csv`;
     - `1608_03_26_HIRONDELLES_Comparacao_com_CSV_iMos.txt`;
     - `Lista_Material_1608_03_26_HIRONDELLES_BASE.xlsm`;
   - a `Lista_Material_1608_03_26_HIRONDELLES.xlsm` da obra com a data de antes;
   - no Excel de ensaio:
     - o separador `1608_03_26_HIRONDELLES` tem, depois da coluna BHT, as colunas
       `Artigo/SubArtigo`, `Piso`, `ArtigoNome` e `ISPEC`;
     - a LISTA_ORDENADA e a LISTAGEM_CUT_RITE batem com a Lista Material da obra, exceto no
       RP_APT4_14. Lá, a nota «Rasgo 'Tupia' MDF 3MM 1 comp» fica só nas peças que a têm no
       iMos.
8. Repetir com a obra de ensaio do iMos que tem o gaveteiro (**APAGAR_14**), se houver obra no
   Martelo com esse Nome Enc IMOS IX. No separador da importação, as linhas do
   `BL_3GVT_RP_01` devem ter **Piso `R/C`**.

Por fazer, depois do ensaio:
- passar as colunas novas (Artigo/SubArtigo, Piso) para a LISTA_ORDENADA e a
  LISTAGEM_CUT_RITE;
- o aviso do ISPEC nas Notas;
- decidir se o caminho da base substitui o do CSV.

### Lista única, ronda 1: COLAR, frente em U, Artigo composto, aviso ISPEC (2026-11-19, ENSAIO)

Decisão do Paulo (19-11-2026): a Lista Material lida da base passa a ser a lista única. O `.cfg`
do iMos nunca exporta a peça-mãe de uma multipeça (com `MPE_MOTHER_NULL=1` sai com as medidas
a 0; regra R102 e `ferragens\CORREDICAS\FRENTE_VIDRO_U_LISTA_CSV.md` na pasta
CONFIGURACAO_FERRAGENS_IMOX_IX). Afina-se primeiro **só a lista de ensaio**; a **Lista
Material_IMOS** (botão próprio, modelo COLAR do servidor) **não muda** enquanto o Paulo não
aprovar.

O que mudou na «Lista Material da base iMos (ensaio)»:
1. **Modelo COLAR**: o Excel de ensaio nasce do `Lista_Material_IMOS_MARTELO_COLAR.xltm`, por isso
   a LISTAGEM_CUT_RITE tem a coluna **Colar** e as mesmas colunas, pela mesma ordem, da Lista
   Material_IMOS (nenhuma a mais).
2. **Macro nova só no Excel de ensaio**: depois de criar o livro, o Martelo escreve nele o módulo
   `modImportCSVImos_1` de `scripts/vba` (`escrever_modulo_vba_no_livro`). O modelo do servidor
   não é tocado. A `Import_Base_Imos_1` copia agora para a LISTA_ORDENADA **pelo nome das
   colunas**; a `Import_CSV_Imos_1` fica igual.
3. **Frente em U**: a peça-mãe (`MPE_TYPE=1`, «Peça na lista de corte» ligada, com filhas e
   «frente» no nome) sai numa linha **`Frente Gaveta |U|`** com Comp., Larg., Qt., Notas e CNC_1,
   **sem Material** (o Cut-Rite não a corta) e **sem orlas** (as filhas já as têm; senão o
   ResumoOrlas contava-as 2 vezes). As outras mães continuam de fora; saem só as filhas.
   **Atenção:** na TESTE02 há 6 455 mães com «Peça na lista de corte» ligada (Maleiro, Remate da
   base, Fundo, Prateleira amovível, Lateral...), e não só a frente em U. Por isso a regra está,
   por agora, limitada às frentes: falta o Paulo decidir.
4. **Coluna Artigo** (LISTA_ORDENADA e LISTAGEM_CUT_RITE): `ArtigoNome` quando o
   Artigo/SubArtigo é igual; senão `ArtigoNome_Artigo/SubArtigo_Descricao` (ex.:
   `RP_A_01_GV1_Gaveteiro Fundo`). A Posicao (RP) já não vai para o Artigo, mas continua no
   separador da importação, para a correção dos rasgos por posição.
5. **Saíram** do CSV e do separador da importação as colunas `Notas_1`, `Cliente_Final`, `CNC`,
   `ABD` e `BHT`. Confirmado antes: nenhuma fórmula, nenhum nome do modelo COLAR e nenhuma macro
   (o `modulo` e o `Preencher_Tabela_Cut_Rite` copiam pelo nome, e estes nomes não existem na
   LISTAGEM_CUT_RITE) nem o Martelo as usam. Na LISTA_ORDENADA estas colunas ficam vazias.
6. **Aviso do ISPEC**: antes do AUTOMATION, o Martelo avisa com a lista das peças com `ISPEC <> 0`
   (forma não retangular) **sem programa CAM**. Também fica no relatório
   `<obra>_Comparacao_com_CSV_iMos.txt`. «Tem CAM» = tem programa na `IDBCAMPROGRAM` (o `NCNO`
   está sempre preenchido e não serve).

Confirmado antes de entregar (APAGAR_02 da `imos_LE_TESTE02`, Excel feito num cópia local do
modelo COLAR, passos de importação e AUTOMATION corridos por COM):
- linha `Frente Gaveta |U|` 194 × 796, Qt. 1, nota «CNC-Recorte-> União 3 Peças+Frente com Vidro
  Interior…», Material vazio, orlas vazias; as 3 filhas saem com material;
- a Colar está na LISTAGEM_CUT_RITE, sem colunas a mais;
- o Artigo composto, por exemplo `RP_A_01_GV2_Gaveteiro Lateral Gaveta`;
- o aviso apanha o **Teto** (600 × 500, ISPEC 1) e o **Topo** (840.5 × 480.9, ISPEC 2).
- **O CNC_1 sai vazio em todas as peças**, também na mãe: a APAGAR_02 da TESTE02 não tem nenhum
  programa CAM na base (`IDBCAMPROGRAM` com 0 linhas; gravar a obra apaga-os até se gerar o CAM
  outra vez). Para aparecer o 10466, gerar o CAM da obra no iMos antes de fazer a lista.

Guião de teste:

1. Fechar o Martelo e voltar a abri-lo (a partir da pasta principal).
2. **Configurações** → **Ligação iMos** → **Base de dados** = `imos_LE_TESTE02` → **Guardar
   configuração**. A `APAGAR_02` da `imos_le` é outra, mais antiga. **No fim do teste, repor
   `imos_le`.**
3. (Opcional, para ver o CNC) No iMos, na TESTE02, gerar o CAM da `APAGAR_02` e gravar.
4. **Produção** → escolher uma obra de teste e pôr o **Nome Enc IMOS IX** = `APAGAR_02`.
5. **Funções** → **«Lista Material da base iMos (ensaio)…»**. Na 1.ª caixa, esperado:
   - «Frente em U: 1 linha(s) «Frente Gaveta |U|» sem material»;
   - sem CAM: «ATENÇÃO: 2 peça(s) não retangular(es) SEM programa CAM», com o Teto e o Topo.
6. **Sim** (criar o Excel). A macro pode perguntar pelas linhas com Qt.=0; responder como
   sempre.
7. Antes da pergunta do AUTOMATION, esperado: a caixa **«Atenção: 2 peça(s) NÃO
   retangular(es) sem programa CAM»** com o Teto e o Topo (se já houver CAM com programa para
   elas, não aparece). **OK** → **Sim** ao AUTOMATION.
8. No Excel `Ensaio_Lista_Base_iMos\Lista_Material_APAGAR_02_BASE.xlsm`, esperado:
   - separador `APAGAR_02`: termina em `Notas`, `Artigo`, `Artigo/SubArtigo`, `Piso`,
     `ArtigoNome`, `ISPEC`, e já não tem `Notas_1`, `Cliente_Final`, `CNC`, `ABD` nem `BHT`;
   - LISTAGEM_CUT_RITE com a coluna **Colar** a seguir à CNC_2 e o botão Colar;
   - linha **`Frente Gaveta |U|`**: Comp 194, Larg 796, Qt 1, Material **vazio**, orlas vazias,
     a nota da frente com vidro, Artigo `GAVETA_FRENTE_VIDRO` (e CNC_1 10466, se gerou o CAM);
   - as 3 filhas `Frente de gaveta` (194 × 60 Qt 2 e 60 × 676 Qt 1) com material;
   - coluna **Artigo**: `RP_A_01` nas peças do roupeiro, e `RP_A_01_GV1_Gaveteiro Fundo` etc.
     nas peças do gaveteiro.
9. Repor a base do iMos em **Configurações** → **Ligação iMos** (`imos_le`).

Por decidir (Paulo):
- as outras mães com «Peça na lista de corte» ligada: ficam de fora (como agora) ou saem também,
  sem material?
- a descrição `Frente Gaveta |U|` vale para todas as frentes em multipeça?
- o aviso do ISPEC só no Martelo (como agora) ou também dentro do botão AUTOMATION do Excel;
- depois de aprovar: levar tudo à Lista Material_IMOS (refazer o modelo COLAR com o
  `criar_modelo_lista_material_colar.py` + o novo `modImportCSVImos_1`) e ver o Enviar CUT-RITE
  com a linha sem material.

### Lista única, ronda 2: Artigo com a Descricao do artigo, Posicao, aviso das arestas (2026-11-19, ENSAIO)

Teste do Paulo na obra `1957_01_26_ILIDIO_RIBEIRO` da `imos_LE_TESTE02` (obra de cliente usada
só de passagem; os artigos de teste vão ser apagados por ele). Decisões dele:
- **Peça-mãe**: só a da frente de gaveta em U, como na ronda 1. As outras multipeças ficam de
  fora; no futuro pode haver outro tipo que também tenha de sair.
- **Coluna Artigo** = `ArtigoNome[_Artigo/SubArtigo]_Descricao`, com a **Descricao do artigo**
  (o campo «Descricao» do artigo principal no iMos, `IDBINFO.CPID`), e o Artigo/SubArtigo só
  quando é diferente do ArtigoNome. Ex.: `RP_A_01_MENINA`, `RP_A_01_GV1_MENINA`,
  `TRIANGULO_PECA_3LADOS`, `Peça de contorno_HEXAGUNO`. Conferido com o Excel que ele editou
  à mão: as 42 linhas iguais.
- A coluna **`Piso` passa a `Descricao`** (no separador da importação fica uma 2.ª «Descricao»;
  a macro procura da esquerda para a direita e apanha sempre a 1.ª, a da peça).
- Coluna nova **`Posicao`** no fim do separador da importação (a posição do artigo no iMos,
  hoje igual ao RP); ainda não se usa.
- **Aviso das peças não retangulares** (`ISPEC <> 0`): além de «sem programa CAM», avisa
  quando alguma aresta do contorno (`IDBPRF`, sem as interiores `PTYPE='I'`) não tem o perfil
  **`FRESAR_RECORTES_VARADO`** (`PRFID`, o «Nome de perfil») ou não está com
  **«Orla depois de CNC»**. A sequência lê-se no 1.º algarismo do `PRFB`: 3 = «Orla depois de
  CNC» (o Topo, com tudo certo, tem 32; as arestas normais `PRF_00` têm 12). Esta leitura do
  `PRFB` foi deduzida dos dados (o iMos não a documenta): **confirmar no teste**.
  Na 1957: o **Teto** (TRIANGULO) já tem CAM (furos, 10012) mas as 4 arestas estão com `PRF_00`
  → aviso; o **Topo** (HEXAGUNO, CAM 10099, 5 arestas com o perfil e 32) → sem aviso.

Confirmado antes de entregar (Excel feito numa cópia local do modelo COLAR, importação e
AUTOMATION por COM): separador da importação termina em `Artigo`, `Artigo/SubArtigo`,
`Descricao`, `ArtigoNome`, `ISPEC`, `Posicao`; LISTAGEM_CUT_RITE com o Artigo novo; a linha
`Frente Gaveta |U|` 193 × 796.5 com o CNC 10003 e sem material.

Guião de teste:

1. Fechar o Martelo e voltar a abri-lo (a partir da pasta principal).
2. **Configurações** → **Ligação iMos** → **Base de dados** = `imos_LE_TESTE02` → **Guardar
   configuração** (no fim, repor `imos_le`).
3. **Produção** → a obra 1957_01_26 → **Funções** → **«Lista Material da base iMos (ensaio)…»**.
   Esperado na 1.ª caixa: «ATENÇÃO: 1 peça(s) não retangular(es) que a CNC não vai recortar»
   com o **Teto (600.0 x 500.0, TRIANGULO_PECA_3LADOS; 4 lados, não retangular): aresta(s)
   1, 2, 3, 4 de 4 sem o perfil FRESAR_RECORTES_VARADO**. O Topo já não aparece.
4. **Sim** → importar → antes do AUTOMATION, a mesma peça na caixa «Atenção». **OK** → **Sim**.
5. No Excel `Ensaio_Lista_Base_iMos\Lista_Material_1957_01_26_ILIDIO_RIBEIRO_BASE.xlsm`
   (se ainda o tiver aberto, fechá-lo antes do passo 3), esperado:
   - separador `1957_01_26_ILIDIO_RIBEIRO`, colunas R a W: `Artigo`, `Artigo/SubArtigo`,
     `Descricao`, `ArtigoNome`, `ISPEC`, `Posicao`;
   - coluna Artigo igual à que o Paulo escreveu à mão (ex.: `RP_A_01_GV1_MENINA`);
   - LISTAGEM_CUT_RITE: coluna Artigo com os mesmos valores.
6. No iMos, no TRIANGULO: pôr o perfil `FRESAR_RECORTES_VARADO` em todas as arestas com
   «Orla depois de CNC», gravar e gerar o CAM. Repetir o passo 3: o Teto deixa de aparecer.
7. Para confirmar a leitura da sequência: deixar UMA aresta com o perfil mas com outra
   sequência (ex.: «Orla antes de CNC»), gravar, repetir o passo 3. Esperado: «aresta(s) N sem
   «Orla depois de CNC»».
8. Repor a base do iMos (`imos_le`).

Decidido na ronda 3 (abaixo): os perfis parecidos contam; só as arestas que não são lados retos.

### Lista única, ronda 3: lados retos, perfis de recorte e os passos 1 a 4 (2026-11-19, ENSAIO)

Respostas do Paulo à ronda 2:
- **Perfis de recorte aceites**: `FRESAR_RECORTES_VARADO`, `FRESAR_REC_VARADO_com_Orla_1mm`,
  `FRESA_REC_VARADO_com_Orla_05mm` e `SERRA_RECORTES_VARADO` (`PERFIS_RECORTE`).
- **Só as arestas que não são lados retos** precisam do perfil: os lados retos corta-os a serra.
  A base do iMos não guarda os pontos do contorno (procurado em `IDBGEOM`, `IDBSPP`, CAM: nada),
  por isso **lado reto = aresta com o comprimento ou a largura inteiros da peça** (folga 1 mm,
  `PRFLEN`). Limite conhecido: um lado reto mais curto do que a peça (no Teto do TRIANGULO, o
  lado de 253.9 de um trapézio 600 × 500) também aparece no aviso, e confirma-se à vista. A
  caixa do Martelo diz isso.
- Qualquer aresta com perfil de recorte tem de estar com «Orla depois de CNC» (1.º algarismo do
  `PRFB` = 3). Na 1957, a aresta 2 do Teto, que o Paulo pôs com o perfil, tem `PRFB` 32, como
  as 5 do Topo. Na ajuda do iMos não há nada sobre este código: confirmar no passo 6 abaixo.
- **O ensaio segue os passos 1 a 4 da Lista Material_IMOS** (antes parava no AUTOMATION):
  1. criar o Excel (com as preferências do assistente nas DEFENICOES, como a lista normal) e
     importar a lista da base; 2. AUTOMATION; 3. **listas de ferragens** (a mesma janela
     «Gerar listas iMOS»; as listas ficam na pasta da obra e o Martelo **copia-as** para a
     subpasta `Ensaio_Lista_Base_iMos`, porque a macro só procura na pasta do próprio Excel;
     depois a macro importa-as e o Martelo traz o custo); 4. o aviso do passo 4 e abre o Excel.
     No ensaio a Análise da Lista Material nunca abre (abriria a lista da obra, não a de ensaio).
  O código dos passos 3 e 4 é o mesmo para as duas listas (`_passos_3_e_4_lista_material`).

Confirmado antes de entregar, numa pasta de obra falsa no meu scratchpad (nada no servidor):
listas da 1957 geradas da TESTE02 (2_List_Ferragens, 4_Etiqueta_Palete, 5_Custo_Obra_Ferragens),
Excel de ensaio a partir do modelo COLAR, importação, AUTOMATION, cópia das listas, macro das
ferragens e custo: o Excel ficou com 1_FERRAGENS, 2_PURCH, 5_ETIQUETA_PALETE e
5_Custo_Obra_Ferragens. Aviso na 1957 como está: só o Teto, «aresta(s) 3 (648.5 mm), 4 (253.9 mm)
não é(são) lado(s) inteiro(s) da peça e não tem(têm) perfil de recorte».

Guião de teste:

1. Fechar o Martelo e voltar a abri-lo (pasta principal). Fechar o Excel de ensaio da 1957.
2. **Configurações** → **Ligação iMos** → `imos_LE_TESTE02` → **Guardar configuração**.
3. **Produção** → obra 1957_01_26 → **Funções** → **«Lista Material da base iMos (ensaio)…»**.
   Caixa «… — passo 1 de 4», esperado: «ATENÇÃO: 1 peça(s) …» com o Teto, arestas 3 (648.5 mm)
   e 4 (253.9 mm). **Yes**.
4. Caixa «Atenção» das peças (com a frase do lado reto mais curto) → **OK** → caixa «Lista da base
   iMos importada — passo 2 de 4» → **Yes**.
5. Caixa «Listas de ferragens IMOS — passo 3 de 4» → **Yes** → na janela «Gerar listas iMOS»,
   gerar as listas → fechar → a macro pergunta «Pretende importar…?» → **Sim** (e **Sim** a
   substituir separadores, se perguntar). Esperado: o Excel de ensaio com 1_FERRAGENS, 2_PURCH,
   5_ETIQUETA_PALETE e 5_Custo_Obra_Ferragens; na subpasta `Ensaio_Lista_Base_iMos`, cópias das
   listas; na pasta da obra, as listas originais.
6. Caixa do passo 4 → **OK** → abre o Excel.
7. Confirmar a sequência: no iMos, no Teto do TRIANGULO, pôr o perfil `FRESAR_RECORTES_VARADO` na
   aresta inclinada (648.5) com «Orla depois de CNC» e numa outra com «Orla antes de CNC» (ou o
   outro valor da lista); gravar; repetir o passo 3. Esperado: «aresta(s) N (…) com perfil de
   recorte mas sem «Orla depois de CNC»» só para essa. Se não aparecer, a leitura do `PRFB`
   está errada: dizer-me o que aparece.
8. Repor a base do iMos (`imos_le`).

### Lista única, ronda 4: o contorno verdadeiro da peça (XML do iMos) (2026-11-19, ENSAIO)

Achado: ao gravar, o iMos escreve `I:\Factory\Imorder\<obra>\PXM\PXM_<obra>_01_CADOUTPUT.xml`
(1 544 das 1 965 encomendas da pasta têm a pasta PXM). Cada `<part id=…>` traz, em
`<description>`, o `<contour>` com os pontos (cada `<segment>` é o ponto final; `cid` = nº da
aresta) e as `<edges>` com o perfil (`name`) e a sequência em texto (`do="before cnc"`,
`"on cnc"`, `"after cnc"`). O Martelo só lê este ficheiro.
- **Lado reto da serra** = segmento a direito, na horizontal ou na vertical, em cima do retângulo
  da peça. Fica resolvido o caso do lado reto mais curto (o 253.9 do Teto já não aparece) e o
  de uma peça em L (as arestas do recorte interior são retas mas precisam de CNC).
- Um segmento com mais do que o ponto final (arco, ou qualquer coisa que não se conheça) nunca
  conta como lado reto. **Ainda não se viu como o iMos escreve um arco**: é a peça 3 do teste.
- O XML só se usa se for da mesma gravação que a base (não mais de 2 min antes da gravação do
  desenho). Sem XML, fica a regra das medidas da ronda 3 e o aviso diz «[lados retos estimados
  pelas medidas]»; o relatório diz porquê.
- A ajuda do iMos (página «Edges» do Element Manager) confirma as três sequências: Edge before
  CNC / Edge on CNC / Edge after CNC. Na base: `kmsprof.WORKSEQU` 10/20/30, e o 1.º algarismo
  do `IDBPRF.PRFB` = 1/2/3; o 2.º = «Surface» (`TRIMSURF` + 1); `PRFP` = «Trim» (`TRIMNEXT`).
- Na 1957 como está: o Teto avisa só a aresta 3 (648.5 mm), a inclinada. O Paulo pôs o perfil na
  aresta 2, que é um lado reto: tem de passar para a 3.

Peças de teste pedidas ao Paulo (na 1957, TESTE02), para confirmar com dados reais:
1. **Teto do TRIANGULO**: passar o perfil `FRESAR_RECORTES_VARADO` da aresta 2 para a 3 (a
   inclinada), «Orla depois de CNC». Esperado: o Teto deixa de aparecer no aviso.
2. **Peça em L** 800 × 600 com recorte 300 × 300 num canto: perfil só numa das duas arestas do
   recorte. Esperado: aviso só da outra aresta do recorte.
3. **Canto redondo** 800 × 500, raio 150: perfil só no arco, «Orla depois de CNC». Esperado: sem
   aviso; e ver no XML como vem o arco.
4. **Chanfro** 800 × 500, 150 × 150: perfil no chanfro com «Orla na CNC». Esperado: «aresta(s) N
   (212.1 mm) com perfil de recorte mas sem «Orla depois de CNC»».
Depois de desenhar: gravar, gerar o CAM e repetir o guião da ronda 3 (passo 3 em diante).

**Resultado (19-11, 11:50, peças desenhadas pelo Paulo na 1957; testes internos meus):**

| Peça (posição) | Forma | Perfis | Aviso do Martelo |
|---|---|---|---|
| Teto (2) | trapézio | perfil na aresta 2 (lado reto) | aresta 3 (648.5 mm, a inclinada) sem perfil |
| Topo (5) | hexágono | todas com perfil, depois de CNC | nenhum |
| Fundo (6) | L 975 × 655, recorte 475 × 225 | só na 6 (recorte), depois | aresta 5 (475.0 mm, a outra do recorte) |
| Teto (6) | L igual | na 5 mas «Orla antes de CNC» | CAM só na Dummy; aresta 6 sem perfil; aresta 5 sem «Orla depois de CNC» |
| Teto (7) | canto redondo R250 | nenhum | CAM só na Dummy; aresta 3 (392.7 mm, o arco) sem perfil |
| Teto (8) | chanfro | na 3, depois de CNC | nenhum |
| Teto (9) | canto redondo R250 | na 3 mas «antes de CNC» | CAM só na Dummy; aresta 3 sem «Orla depois de CNC» |

- O **arco** vem no XML como `<segment … bulge="0.414…">` (o «bulge» do DXF = tan(ângulo/4)); o
  Martelo dá o comprimento do arco (392.7), não a corda (353.6). ISPEC 3 = «com arcos».
- Quando as arestas não pedem CNC, o iMos só gera programa na `Dummy_ABD`: o aviso diz «sem
  programa CAM numa CNC (só na máquina Dummy)».
- Artigo com o nome «.» (o iMos põe-no num artigo novo sem nome): a coluna Artigo fica com a
  posição (ex.: `7`).
- **Cuidado:** a lista lida enquanto o iMos está a gravar/gerar o CAM sai sem CNC (aconteceu-me
  às 11:50). Fazer a lista só depois de o iMos acabar.
- Ensaio completo no Excel (pasta de obra falsa no scratchpad): importação, AUTOMATION, listas de
  ferragens (1_FERRAGENS, 2_PURCH, 5_ETIQUETA_PALETE, 5_Custo_Obra_Ferragens): OK.

### Lista única, ronda 5: alerta nas Notas e simulação do fluxo do Martelo (2026-11-19, ENSAIO)

- O Excel que o Paulo gerou às 11:59 saiu com o código da **ronda 2** (relatório «aresta(s)
  1, 3, 4 de 4 sem o perfil…», sem passos 3 e 4): o Martelo dele estava aberto desde antes das
  rondas 3 e 4. **Fechar e voltar a abrir o Martelo** depois de cada ronda.
- **Alerta nas Notas** (pedido do Paulo): a peça com forma (`ISPEC <> 0`) que a CNC não vai
  recortar (sem CAM numa CNC, ou alguma aresta sem perfil de recorte / sem «Orla depois de CNC»)
  leva nas Notas `CAM NAO ATRIBUIDO OU NAO CORRETO`. A nota que vem do iMos fica: «nota do iMos +
  CAM NAO ATRIBUIDO OU NAO CORRETO» (`juntar_nota`). A comparação com o CSV do `.cfg` tira o
  alerta (`tirar_nota_cam`). Chega à LISTA_ORDENADA e à LISTAGEM_CUT_RITE (coluna Notas).
- **Simulação do botão do Martelo** (`scratchpad\simular_fluxo_1957.py`): corre os mesmos métodos
  da página (`_lista_material_base_imos` → `_passos_3_e_4_lista_material`), com «Sim» automático
  no Martelo e nas caixas da macro, base TESTE02 e uma pasta de obra falsa. Resultado na 1957
  (12:11): passo 1 (Excel do modelo COLAR com as DEFENICOES do assistente, macro de ensaio,
  importação) → aviso das 5 peças → passo 2 (AUTOMATION) → passo 3 (listas geradas, copiadas para
  a subpasta, importadas: 1_FERRAGENS, 2_PURCH, 5_ETIQUETA_PALETE, 5_Custo_Obra_Ferragens) →
  passo 4 (aviso e abre o Excel). Notas: Topo e Teto 8 só «Peça com CAM sutados»; Teto 2, Fundo 6,
  Teto 6, 7 e 9 com «Peça com CAM sutados + CAM NAO ATRIBUIDO OU NAO CORRETO».

Guião de teste:
1. **Fechar o Martelo** e voltar a abri-lo (pasta principal).
2. Ligação iMos = `imos_LE_TESTE02`; fechar o Excel de ensaio da 1957, se estiver aberto.
3. Produção → 1957_01_26 → Funções → «Lista Material da base iMos (ensaio)…» → responder **Yes**
   a tudo (passo 1, OK no aviso, passo 2, passo 3 → gerar as listas na janela → fechar → **Sim**
   na macro → passo 4 → OK).
4. Esperado no Excel: separadores 1_FERRAGENS, 2_PURCH, 5_ETIQUETA_PALETE e
   5_Custo_Obra_Ferragens; na LISTAGEM_CUT_RITE, coluna Notas como acima.
5. Repor a Ligação iMos (`imos_le`).

### Custo das ferragens: o separador 5_Custo_Obra_Ferragens ficava com o LOG (2026-11-19, CORRIGIDO)

Achado ao validar a lista de ensaio da 1957 (a lista de ferragens já trazia 1_FERRAGENS, 2_PURCH e 3_SPP depois do F213
na TESTE02). O separador **5_Custo_Obra_Ferragens** tinha as 2 linhas do LOG («Livro criado pelo Martelo V3») e o LOG tinha
desaparecido. **Também nas listas reais:** a `Lista_Material_1910_01_26_LINHAS_DIREITAS.xlsm` (19-11, 13:42) está assim.
- Causa: `import_hardware_cost` (`analise_lista_material_service.py`, desde a 1.0.15 de 08-09) chamava
  `Copy(After=…)` / `Copy(Before=…)` com o argumento POR NOME. Pela ligação COM tardia do Martelo o nome não chega ao
  Excel: a folha ia para um livro novo, escondido, e o Martelo mudava o nome ao último separador do livro (o LOG). Ao
  SUBSTITUIR era pior: apagava o separador antigo e mudava o nome a outro qualquer. Confirmado com o Excel verdadeiro.
- Correção: os argumentos vão por POSIÇÃO (`Copy(antes)` / `Copy(None, depois)`), confirma-se que entrou um separador a
  mais (senão pára sem gravar) e, ao substituir, só se apaga o antigo depois de a cópia estar no livro. O Excel a fingir
  dos testes passou a portar-se como o verdadeiro (ignora os argumentos por nome); testes novos do LOG e da substituição.
- Verificado com o Excel verdadeiro na cópia da 1957: LOG fica; 5_Custo_Obra_Ferragens com as 26 linhas da lista.
- **Listas já feitas:** ficam com o separador errado até se importar outra vez o custo (Análise da Lista Material →
  «Custo de produção (parcial)» → «Importar custo de ferragens…», ou o passo 3), com a versão nova. O LOG perdido não volta.
- Chega aos colegas só com uma **versão nova** (decisão do Paulo).

Guião de teste:
1. Fechar e voltar a abrir o Martelo (pasta principal); Ligação iMos = `imos_LE_TESTE02`.
2. Produção → obra 1957 → Funções → «Lista Material da base iMos (ensaio)…» → Yes a tudo; no passo 3 gerar as listas.
3. No Excel de ensaio: o separador **LOG** continua lá; **5_Custo_Obra_Ferragens** começa por «Custo da obra - ferragens»
   e tem as ferragens (não «Data / Utilizador / Ação»).
4. Repor a Ligação iMos (`imos_le`).

### Novidades de cada versão («What's New») (2026-11-19)

Pedido do Paulo: como nos programas a sério, quem instala uma versão nova vê o que mudou — antes de instalar e depois
— e as novidades ficam organizadas no servidor, com cada alteração a começar pela ÁREA (Orçamentos, Produção, Geral),
porque nem todos têm interesse em tudo.
- **Onde ficam:** subpasta `Novidades` da pasta dos instaladores
  (`\\SERVER_LE\_Lanca_Encanto\LancaEncanto\Dep._Orcamentos\Instalador_Setup_Martelo\Novidades`):
  `Novidades_Martelo_V3_<versão>.html` e `.pdf`. As da 1.0.32 ficaram também soltas na pasta (o Martelo encontra as
  duas; a subpasta ganha). O título do separador do navegador começa pela área («Produção · Martelo V3 1.0.33 —
  Novidades») e cada secção tem a etiqueta da área.
- **Antes de instalar:** a caixa do aviso da manhã e a do «Atualizar agora…» (Ajuda) têm o botão
  **«Ver as novidades da X»**; abre o HTML no navegador e a pergunta volta.
- **Depois de instalar:** no 1.º arranque da versão nova (15 s depois de abrir), caixa **«O Martelo foi atualizado
  para a versão X — Ver as novidades / Agora não»**. Quem saltou versões vê as de todas as que saltou. A versão já
  mostrada fica neste PC (`QSettings`, `novidades/ultima_versao_vista`); se as novidades ainda não estiverem no
  servidor, tenta no próximo arranque. Só no Martelo instalado.
- **Menu Ajuda:** caixa nova **«Novidades das versões»** com o caminho da pasta das atualizações, a lista das
  versões com novidades (HTML e PDF clicáveis), «Novidades desta versão» e «Abrir a pasta das atualizações»; linha de
  estado em baixo.
- Código: `app/domain/novidades_versao.py`, `listar_novidades` em `atualizacao_service.py`,
  `app/ui/helpers/novidades_versao.py`. As novidades escrevem-se à mão para cada versão (fonte no scratchpad da
  sessão; modelo: estilo da 1.0.32 com as etiquetas de área).

Guião de teste (depois de instalar a 1.0.34 num PC com a 1.0.33):
1. Antes de instalar: Ajuda → «Atualizar agora para a 1.0.34…» → na caixa, **«Ver as novidades da 1.0.34»**. Esperado:
   abre no navegador, com o separador «Geral · Martelo V3 1.0.34 — Novidades»; a caixa volta. Instalar.
2. Abrir o Martelo 1.0.34 e esperar 15 s. Esperado: «O Martelo foi atualizado para a versão 1.0.34» → «Ver as
   novidades» abre a 1.0.34 (e a 1.0.33, se o PC vinha da 1.0.32).
3. Fechar e abrir outra vez. Esperado: a caixa já não aparece.
4. Ajuda → «Novidades das versões»: o caminho da pasta, a lista 1.0.34 / 1.0.33 / 1.0.32 com PDF, «Novidades desta
   versão (1.0.34)» e «Abrir a pasta das atualizações» funcionam.

### Ensaio da lista: «[WinError 5] Acesso negado» e a macro que o Excel do Pedro não deixava escrever (2026-11-19)

Dois erros no ensaio («Lista Material da base iMos (ensaio)»), com a obra **1912_01_26_LINHAS_DIREITAS** na `imos_le`:

**1. PC do Paulo (1.0.34 instalada): «Não foi possível ler a encomenda no iMos: [WinError 5] Acesso negado»** na janela
«Gerar listas iMOS» do passo 3; às 16:12 e 16:14 (obra `_330`) o mesmo erro a criar o Excel de ensaio.
- **Não é da `imos_le` nem do SQL.** A obra foi lida na `imos_le` no passo 1 (50 linhas, 61 peças). O erro é do Windows
  a recusar ARRANCAR o PowerShell que o Martelo usa para ler o iMos/PHC e para o Excel (o diário mostra o rasto:
  `subprocess` → `CreateProcess` → `PermissionError: [WinError 5]`).
- Umas vezes sim, outras não, a segundos de distância; só no Martelo instalado (nunca a partir da pasta principal); nada
  nos registos do Windows Defender, da integridade do código nem do AppLocker; do `python.exe`, 20 arranques iguais
  passaram todos. É o padrão do **antivírus (Kaspersky, neste PC)** a travar o `Martelo_Orcamentos_V3.exe` (a 1.0.34 foi
  instalada às 15:27, executável novo para o antivírus). Por confirmar nos Relatórios do Kaspersky.
- Correção (`app/services/arranque_powershell.py`): os 4 sítios que arrancam o PowerShell (SELECT do iMos/PHC, escrita
  no iMos, Escritório do Streamlit, criação do Excel da Lista Material) passam por um só ponto: o `powershell.exe` vai
  pelo caminho completo da pasta do Windows; se o Windows recusar o arranque, tenta mais 2 vezes (1 s e 2 s depois — o
  processo não chegou a nascer, repetir não faz nada duas vezes); se continuar a recusar, a mensagem diz o que fazer
  (Kaspersky › Relatórios; pôr o Martelo como aplicação fidedigna). A janela «Gerar listas iMOS» passou a gravar o erro
  no diário (antes só aparecia na linha de estado) e diz para carregar em «Atualizar».
- Chega aos colegas só com uma **versão nova**.

**2. PC do Pedro: «O Excel não deixou escrever a macro no livro de ensaio … não é fidedigno».**
- As macros estavam ativas, mas isso só deixa CORRER macros (é o que a Lista Material_IMOS faz: corre as do modelo).
  Desde a ronda 1 de hoje, o ensaio ESCREVE o `modImportCSVImos_1` novo no livro de ensaio, porque ainda não está no
  modelo COLAR do servidor — e escrever código precisa de outra opção do Excel, na mesma página:
  **Ficheiro › Opções › Centro de Fidedignidade › «Definições do Centro de Fidedignidade…» › Definições de Macros ›
  Definições de macros do programador › «Confiar no acesso ao modelo de objeto do projeto VBA»**. No PC do Paulo está
  ligada; no do Pedro não.
- **Decisão do Paulo (19-11, 17h):** pôr a macro diretamente no modelo, para não dar o mesmo erro noutros PCs. Feito às
  17:25: `modImportCSVImos_1` do repositório escrito no **`Lista_Material_IMOS_MARTELO_COLAR.xltm`** do servidor
  (estava lá a versão de 29-10, igual à do repositório nesse dia; o projeto VBA compila; cópia
  `Lista_Material_IMOS_MARTELO_COLAR_backup_20261119_172506.xltm` ao lado). A `Import_CSV_Imos_1` (Lista
  Material_IMOS) continua a copiar por posição: para ela só muda a contagem de linhas do Veio, que passa a ver também
  a coluna Descrição (no CSV do `.cfg` há sempre material, por isso nada muda).
- O ensaio **deixou de escrever** a macro no livro (`escrever_modulo_vba_no_livro` saiu, e o `.bas` saiu do instalador):
  a opção do VBA deixa de ser precisa em qualquer PC. Só os Excel criados a partir de agora trazem a macro do modelo.
- `scripts/atualizar_macros_modelo_lista_material.py <COLAR.xltm> modImportCSVImos_1` passou a ser a maneira de mudar
  esta macro no COLAR; sem a lista de módulos recusa (o COLAR tem `modResumoOrlas` próprio, que ficava apagado).

Guião de teste:
1. Fechar e voltar a abrir o Martelo **da pasta principal**; Ligação iMos = `imos_le`.
2. Produção → obra **26.1912_01_01_LINHAS_DIREITAS** → Funções → «Lista Material da base iMos (ensaio)…» → «Yes» nos
   passos 1 e 2 → no passo 3 «Yes». Esperado: a janela «Gerar listas iMOS» mostra a «Última gravação do desenho» com
   data e hora (não «—») e «Gerar listas marcadas» fica ativo. Gerar → fechar → as ferragens entram no Excel de ensaio
   (1_FERRAGENS, 2_PURCH, 3_SPP, 5_ETIQUETA_PALETE, 5_Custo_Obra_Ferragens).
3. Com a 1.0.34 instalada (sem a correção): se voltar o «[WinError 5] Acesso negado», abrir o Kaspersky › Relatórios e
   ver se aparece o `Martelo_Orcamentos_V3.exe` bloqueado à mesma hora. Esperado: a entrada do Kaspersky confirma a causa.
4. PC do Pedro, **com a versão nova (1.0.35) e SEM ligar a opção do VBA**: Produção → obra 1912 → Funções → «Lista
   Material da base iMos (ensaio)…» → «Yes». Esperado: o Excel de ensaio é criado e a LISTA_ORDENADA é preenchida
   (passo 2), sem o erro «não é fidedigno».
5. Lista Material_IMOS normal (qualquer obra, qualquer PC): o botão «Lista Material_IMOS» importa como sempre (a
   macro normal não mudou).
6. Depois da versão nova instalada: num PC onde o antivírus trave o Martelo, a caixa diz «O Windows não deixou o Martelo
   arrancar o PowerShell (Acesso negado), nem à 3.ª tentativa…» com o que fazer, em vez de só «Acesso negado».

### Subartigos: nota `#MONTAR#` nas peças das zonas passadas a subartigo (2026-11-21, POR TESTAR)

Pedido do Paulo (21-11): regra da empresa — quando, no iMos, o utilizador passa uma zona do artigo principal a
subartigo, essa zona é para **montar internamente**. A peça cuja coluna `Artigo/SubArtigo` é **diferente** da
`ArtigoNome` leva a nota `#MONTAR#` na coluna **Notas** da LISTAGEM_CUT_RITE, para a fábrica a identificar.

- **Onde:** na macro de importação (`scripts/vba/modImportCSVImos_1.bas`, função `Marcar_Montar_Subartigos`), na
  folha da importação, logo a seguir à verificação do Rasgo e antes de passar para a LISTA_ORDENADA. É lá que estão as
  colunas `Artigo/SubArtigo` e `ArtigoNome` (não chegam à LISTA_ORDENADA nem à LISTAGEM_CUT_RITE). As Notas seguem pelo
  caminho de sempre: LISTA_ORDENADA → `Preencher_Tabela_Cut_Rite` (macro `modCutRite_Mapeamento`, só do modelo, copia a
  coluna Notas pelo nome) → LISTAGEM_CUT_RITE.
- **Notas:** vazia → `#MONTAR#`; com texto → `texto + #MONTAR#` (o texto fica; o « + » é o mesmo do alerta do CAM);
  já com `#MONTAR#` → fica como está. A comparação ignora maiúsculas/espaços; linha sem uma das duas colunas
  preenchida não leva nada; CSV sem as duas colunas (CSV antigo) → a regra não faz nada.
- **Aviso no fim da importação** (caixa «Subartigos: nota #MONTAR#», por artigo, peças = soma da Qt.):
  «No artigo RP_A_01 foi adicionada a nota #MONTAR# em 25 peças (subartigos BL01, NICHO). … Confirme na
  LISTAGEM_CUT_RITE (coluna Notas) se pretende manter.» Mais de 15 artigos → «… e mais N artigo(s).»
- Vale para as duas importações: `Import_Base_Imos_1` (lista da base do iMos, ensaio) e `Import_CSV_Imos_1`
  (CSV do `.cfg`, quando trouxer as duas colunas — o `.cfg` V1 tem-nas). O fluxo do CSV **não foi testado** por mim.
- **Provado numa cópia** da lista de ensaio da obra **1912_01_26_LINHAS_DIREITAS** (módulo escrito na cópia,
  compilado, `Import_Base_Imos_1` + `Preencher_Tabela_Cut_Rite`): 50 linhas; as 19 linhas de BL01 (14) e NICHO (5)
  levam `#MONTAR#` (as 4 «Gaveteiro Lateral Gaveta» ficam `Rasgo 13mm + … + Rebaixo16mm + #MONTAR#`); as 31 de
  RP_A_01, incluindo a `Sanca` da posição `RP_A_01_RDTT`, não levam nada; aviso «25 peças (subartigos BL01, NICHO)».
- **Modelo COLAR do servidor escrito (21-11, 10h10, com o sim do Paulo):**
  `scripts/atualizar_macros_modelo_lista_material.py <COLAR.xltm> modImportCSVImos_1`; cópia
  `Lista_Material_IMOS_MARTELO_COLAR_backup_20261121_101044.xltm` ao lado; os outros módulos ficaram iguais.
  O modelo de sempre não foi mexido. Só as listas criadas **a partir de agora** trazem a regra.

Guião de teste (depois de o módulo estar no modelo COLAR do servidor):
1. Fechar e voltar a abrir o Martelo **da pasta principal**; Configurações › Ligação iMos = `imos_le`.
2. Produção → obra **26.1912_01_01_LINHAS_DIREITAS** → Funções → «Lista Material da base iMos (ensaio)…» → «Yes» nos
   passos. Esperado: no fim da importação aparece a caixa «Subartigos: nota #MONTAR#» com «No artigo RP_A_01 foi
   adicionada a nota #MONTAR# em 25 peças (subartigos BL01, NICHO).» → OK.
3. Abrir o Excel de ensaio (`Ensaio_Lista_Base_iMos\Lista_Material_1912_01_26_LINHAS_DIREITAS_BASE.xlsm`) → folha
   LISTAGEM_CUT_RITE → filtrar a coluna Artigo por `RP_A_01_BL01_4P` e `RP_A_01_NICHO_4P`. Esperado: todas com
   `#MONTAR#` nas Notas; as «Gaveteiro Lateral Gaveta» com `Rasgo 13mm + Parede 11mm + Prof 10.5mm + Rebaixo16mm +
   #MONTAR#`.
4. Filtrar por `RP_A_01_4P` e `RP_A_01_RDTT` (Sanca). Esperado: nenhuma com `#MONTAR#`; as Guarnições continuam com
   `Rasgo 'Tupia' MDF 3MM 1 comp`.
5. Obra sem subartigos (ex. uma roupeiro simples): Esperado: nenhuma caixa «Subartigos» e nenhuma nota `#MONTAR#`.
6. Na LISTAGEM_CUT_RITE apagar à mão um `#MONTAR#` que não queira e «Enviar CUT-RITE». Esperado: segue o que lá ficou.

## Cópias de segurança: pasta nova no servidor (2026-11-06)

Pedido do utilizador (04-10): as cópias do Martelo passam a ficar em
`\\SERVER_LE\Backup\Backup_Martelo_V3`, junto dos outros backups da empresa (iMos,
Streamlit, PCs), em vez de `...\Dep._Orcamentos\Base_Dados_Orcamento\Backup_Martelo_V3`.

- O código mudou a 04-10 (`3ce83b3`): o `scripts/backup_martelo.py` usa a pasta nova por
  omissão (`PASTA_SERVIDOR`) e o instalador da tarefa também.
- Faltava a permissão: este PC entra no servidor com a conta `gestao`, que só podia ler a
  pasta nova. O administrador da empresa deu a escrita a 06-11.
- 06-11: as 161 cópias da pasta antiga (base, `Memoria_Claude` e `memoria_2026-10-04`)
  foram copiadas para a pasta nova e conferidas uma a uma (SHA-256). A cópia da antiga app
  das horas (`copia_app_antiga_horarios_2026-10-04.sql`) ficou na subpasta `Registo_Horas`.
- A tarefa «Martelo V3 - copia de seguranca» passou a usar `--copia
  "\\SERVER_LE\Backup\Backup_Martelo_V3"`. A hora e a conta não mudaram. A cópia de
  teste das 13h33 de 06-11 correu bem: base (65 tabelas, 5 procedimentos) e memória do
  Claude chegaram à pasta nova.
- A pasta antiga deixou de receber cópias e o Paulo apagou-a a 06-11.

Guião de teste:

1. Na manhã seguinte, no Explorador do Windows, abrir `\\SERVER_LE\Backup\Backup_Martelo_V3`.
   Deve estar lá a cópia dessa noite, `martelo_v3_<data>_0200.sql.gz` (cerca de 6,5 MB).
2. Abrir a subpasta `Memoria_Claude`: deve estar lá `memoria_claude_<data>_0200.zip`.
3. Abrir a subpasta `Registo_Horas`: deve estar lá
   `copia_app_antiga_horarios_2026-10-04.sql` (38 KB).

Validação recebida: — (por testar).

## Lista Material: coluna «Colar» para as colagens, em ENSAIO (2026-11-06)

Pedido do Paulo: testar na fábrica uma coluna nova, «Colar», na LISTAGEM_CUT_RITE, logo a
seguir à CNC_2. Serve para as peças que se colam para chegar à espessura do iMos: o material
tem uma espessura (Esp.Mat) e o iMos outra (Esp, coluna M), e a linha fica a vermelho. Até
agora escrevia-se nas Notas «colar 19+19 = 38» ou «colar ID 14+14». Passa a haver um código
(guia PROCESSO_ESPECIAL), preenchido por um menu: `[CNC_]conjunto[_orlas][_CNC]`, por
exemplo `CNC_20+21x2+22x2_O4L_CNC` ou `14+14_O4L_CNC`. **O modelo de sempre não muda**: o
ensaio usa uma cópia.

Decisões do Paulo (06-11-2026):
- o Cut-Rite passa a receber **24 colunas**, com a Colar a seguir à CNC_2;
- duas peças do mesmo ID sozinhas escrevem-se `14+14`;
- 2 comprimentos + 2 larguras escrevem-se `O4L`.

O que mudou:
- **Modelo novo no servidor** `Lista_Material_IMOS_MARTELO_COLAR.xltm`, ao lado do de
  sempre. É criado por `scripts/criar_modelo_lista_material_colar.py` a partir do de sempre,
  que fica igual. Tem:
  - a coluna Colar (V) e um botão verde «Colar»;
  - o menu de colagens, que abre com o botão ou com duplo clique numa célula da Colar
    (`frmColar`; regras no `modColar`);
  - a «Copia Listagem CUT_RITE» a copiar até à +Larg (agora a X) e a conferir a Colar antes.

  As macros estão em `scripts/vba/colar`. Ao inserir a coluna, o Excel acertou sozinho as
  fórmulas da Lacagem (Z → AA), o alerta vermelho do Material e a área de impressão.
- **Martelo, Produção → Funções → «Lista Material com coluna Colar (ensaio)…»**: o mesmo que
  o botão «Lista Material_IMOS», mas com o modelo novo. O livro é a Lista Material da obra:
  o Enviar CUT-RITE, o Analisar e os PDFs usam-no.
- **Enviar CUT-RITE**: 23 colunas como sempre; 24 quando o livro tem a Colar logo a seguir
  à CNC_2. Se a Colar estiver noutro sítio, para com uma mensagem. A verificação antes do
  envio avisa dos códigos mal escritos ou desencontrados (regras em
  `app/domain/codigo_colar.py`, iguais às do VBA).
- **Fica igual no modelo de sempre**, porque o Martelo procura estas colunas pela posição
  certa em cada modelo:
  - a ligação da folha Lacagem ao Tipo_Lacagem;
  - o SourceID / Estado_Assistente da Análise, que ia para AA/AB fixas e no modelo Colar
    apagava o Tipo_Lacagem.

Confirmado antes de entregar:
- todos os testes do Martelo passam;
- a regra do código dá o mesmo no VBA e no Python nos 14 casos do guia;
- numa cópia, com a obra 0993_04:
  - o livro criado tem a Colar na V e o SourceID na AB;
  - a AUTOMATION preencheu 336 linhas;
  - o menu gravou e editou conjuntos, e a verificação apanhou um conjunto desencontrado;
  - o Enviar CUT-RITE montou 24 colunas com o código na 22.ª;
- com o modelo de sempre, as colunas e o SourceID (AA) ficam como antes.

**Antes do teste: no Cut-Rite, acrescentar à lista de peças uma coluna de texto logo a seguir
à CNC_2.** Sem ela, uma lista do modelo Colar enviada para o Cut-Rite põe o código no
+comp e o +comp no +Larg.

Guião de teste:

1. Fechar o Martelo e voltar a abri-lo.
2. **Produção** → escolher a obra de teste (com o CSV do iMos já exportado) → **Funções** →
   **«Lista Material com coluna Colar (ensaio)…»**. Se a obra já tem Lista Material, escolher
   «Criar nova (substitui a atual)»: a anterior fica na pasta com a data no nome.
   - Esperado na linha de estado: «Lista Material criada (modelo de ensaio com a coluna
     Colar).»
3. **Passo 1 de 4** → Sim (importar o CSV do iMos). **Passo 2** → Sim (AUTOMATION), como
   sempre.
4. No Excel, separador **LISTAGEM_CUT_RITE**:
   - a coluna **V «Colar»** fica entre a CNC_2 e o +comp;
   - há um botão verde «Colar» por cima dela;
   - ao clicar numa célula da Colar aparece a dica «Duplo clique: menu Colar…».
5. **Duplo clique** na célula Colar de uma peça com o Material a vermelho, por exemplo um
   tampo de 38 mm em material de 19 mm (ID 14). Esperado:
   - abre «Colar - peças a colar (ensaio)», com essa peça no conjunto;
   - a lista de cima mostra só as linhas a vermelho.
6. **Conjunto da mesma peça duas vezes:**
   - no conjunto, selecionar a peça e clicar **+1**: o código fica «14+14»;
   - escolher «2 comprimentos (OC2)» e «2 larguras (OL2)»: fica «14+14_O4L»;
   - marcar «CNC depois da colagem»: fica «14+14_O4L_CNC»;
   - ao lado do conjunto deve aparecer «… 19x2 = 38 mm / Esp no iMos: 38 mm»;
   - clicar **Gravar nas peças do conjunto**. Esperado na linha de estado: «Código
     «14+14_O4L_CNC» gravado em 1 linha(s): ID 14.»
7. **Conjunto de linhas diferentes:**
   - selecionar o ID 20 em cima → **Juntar ao conjunto**;
   - pôr «Quantas de cada» = 2, selecionar o ID 21 → **Juntar**: o código fica «20+21x2»;
   - marcar «CNC antes da colagem» e **Gravar**.
   - Esperado: as linhas ID 20 e ID 21 ficam as duas com «CNC_20+21x2».
8. **Numeração mudada:**
   - inserir uma linha acima da ID 20 (os IDs andam um para a frente);
   - botão «Colar» → **Verificar toda a listagem**.
   - Esperado: aviso de que o código «CNC_20+21x2» não inclui o ID 21 e de que a numeração
     mudou.
   - Desfazer (Ctrl+Z) ou refazer o conjunto.
9. **Copia Listagem CUT_RITE**: com códigos a corrigir, pergunta antes de copiar. A cópia vai
   da A à X (24 colunas).
10. Gravar e fechar o Excel. **CUT-RITE → Enviar CUT-RITE**. Esperado:
    - com códigos desencontrados, aparece a caixa com «COLUNA COLAR — …»;
    - no Cut-Rite, os códigos ficam na coluna nova;
    - o +comp e o +Larg ficam nos sítios de sempre.
11. Numa obra qualquer, o botão **«Lista Material_IMOS»** continua a dar a lista sem a coluna
    Colar.

Por fazer, depois do teste:
- o Streamlit ainda não lê o código;
- se a Colar ficar, passar o modelo Colar a modelo de sempre. As correções às macros comuns
  (`atualizar_macros_modelo_lista_material.py`) só vão para o modelo de sempre; para o Colar,
  volta-se a correr o `criar_modelo_lista_material_colar.py`.

### Coluna «Colar», 2.ª ronda (2026-11-06, depois do 1.º teste na obra 1935_01_01_JF_VIVA)

Pedidos do Paulo, já no menu Colar:
- **Qt:** a Qt de cada peça do conjunto passa a ser quantas entram nele (5+5 → Qt 2), porque o
  Cut-Rite tem de cortar todas. A opção «Qt da peça = quantas entram no conjunto» vem marcada;
  com 1 peça desse ID, a Qt fica como estava.
- **Espessuras:** a soma das espessuras é aproximada, porque as colas também contam. O que
  manda é a Esp do iMos. O menu diz se a soma fica perto (até 2 mm) ou longe; se fica longe,
  sugere ver o conjunto ou se há material com essa espessura no Woodstore.
- **Excedente de corte:** +comp e +Larg a 20 por defeito, editáveis no menu. Ficam nas colunas
  +comp/+Larg das peças do conjunto e vão para o Cut-Rite, onde a etiqueta mostra a medida da
  peça e a de corte. Vazio = não mexe nessas colunas.
- **Pesquisa** por cima da lista das peças, para listas longas (todas as palavras escritas têm
  de aparecer).
- **Orlas depois da colagem num desenho da peça:** um retângulo com as proporções Comp x
  Larg da 1.ª peça do conjunto. Clica-se nas arestas C1/C2 (comprimentos) e L1/L2 (larguras)
  para pôr ou tirar a orla; o código das orlas vai aparecendo (OC2, OL1, O4L…). Há botões
  «4 lados (O4L)» e «Sem orla», e o «Raio / meia-lua (OR)».

«Tirar o código destas peças» não repõe a Qt nem o +comp/+Larg: o menu avisa para os rever.

Confirmado numa cópia (obra 0993_04):
- o projeto VBA compila e o VBA dá o mesmo que o Martelo nos 14 casos;
- o conjunto 3+3 pôs a Qt da peça 3 a 2 e +comp/+Larg a 20 (chegam ao Cut-Rite na 23.ª e
  24.ª colunas);
- a pesquisa «lateral» deixou 86 peças;
- ao abrir numa linha com código, o desenho fica com as arestas desse código.

O desenho não foi visto no ecrã: confirmar no teste que fica legível.

O modelo `Lista_Material_IMOS_MARTELO_COLAR.xltm` do servidor foi refeito. O da 1.ª ronda
ficou ao lado, como `..._COLAR_anterior_20261106_160328.xltm`. **A Lista Material da obra
1935_01 foi feita com o modelo da 1.ª ronda e não tem o menu novo**: para o ver, criar outra
vez a lista com a opção das Funções.

Guião de teste:

1. Produção → obra **26.1935_01_01_JF_VIVA** → Funções → «Lista Material com coluna Colar
   (ensaio)…» → «Criar nova (substitui a atual)». A anterior fica com a data no nome.
2. Passo 1 (CSV) e passo 2 (AUTOMATION) como sempre.
3. LISTAGEM_CUT_RITE → duplo clique na célula Colar do «Lateral» a vermelho (ID 3, 2358 x 75,
   Esp 30,2, material de 19).
4. No campo **Pesquisar**, escrever «lateral». Esperado: a lista fica só com as laterais.
5. No conjunto, selecionar o ID 3 e clicar **+1**. Esperado:
   - o código fica «3+3»;
   - ao lado do conjunto aparece «Esp no iMos: 30,2 mm (é a que manda)», depois «19x2 =
     aprox. 38 mm» e «LONGE da Esp do iMos…».
6. No desenho, clicar nas duas arestas compridas (C1 e C2). Esperado:
   - elas ficam castanhas;
   - «Orlas: OC2»;
   - o código fica «3+3_OC2».
7. Marcar «CNC depois da colagem»: o código fica «3+3_OC2_CNC». Os excedentes ficam a 20 e 20.
8. **Gravar**. Esperado:
   - na linha de estado: «Código «3+3_OC2_CNC» gravado em 1 linha(s): ID 3. Qt: ID 3 = 2.
     +comp 20 / +Larg 20.»;
   - na folha, a linha ID 3 fica com Qt 2, Colar «3+3_OC2_CNC», +comp 20 e +Larg 20.
9. Duplo clique outra vez na mesma célula Colar. Esperado: o menu abre a editar o conjunto,
   com as arestas C1/C2 castanhas e a CNC no fim marcada.
10. «Copia Listagem CUT_RITE» / Enviar CUT-RITE (com a coluna Colar já criada no Cut-Rite).
    Esperado: a etiqueta mostra a medida da peça e a de corte (+20).

### Coluna «Colar», 3.ª ronda: nº de conjuntos (2026-11-12)

Pedidos do Paulo, no menu Colar:
- **Nº de conjuntos (já colados).** Campo novo, a 1 por defeito: é o produto final, já colado.
  A **Qt (coluna E)** de cada peça passa a ser peças dela no conjunto x nº de conjuntos.
  - `47+47` com 8 conjuntos → Qt 16 no ID 47.
  - `47+48` com 6 conjuntos → Qt 6 no ID 47 e Qt 6 no ID 48.

  A opção «Atualizar a Qt (coluna E) para o corte» vem marcada; desmarcada, a Qt não mexe.
  Ao lado do conjunto aparece «Qt a cortar (N conjunto(s)): ID … = …». Ao editar um conjunto
  já gravado, o nº de conjuntos lê-se da Qt (Qt 16 em `47+47` → 8 conjuntos).
- **Desenho da peça:** mostra a linha **selecionada** no quadro 2 (antes era sempre a 1.ª),
  com o ID e a descrição. Sem nada selecionado, mostra a 1.ª.
- **Saiu o campo «Quantas de cada»:** cada peça entra 1 vez; para a mesma peça entrar mais
  vezes usa-se **+1** no quadro 2.
- **Saiu o botão «Tirar o código destas peças».**

Atenção: com a opção marcada, a Qt fica **sempre** peças no conjunto x conjuntos, também
com 1 conjunto. Uma peça com Qt 2 no iMos, numa colagem `47+48`, fica com Qt 1 se o nº de
conjuntos ficar a 1: pôr 2.

Correção ao lado: desde 12-11 o Excel abre os `.xltm` como livro novo mesmo com
`Editable=True`, e o «Gravar» ia parar a Documentos sem mexer no modelo. Os scripts
`criar_modelo_lista_material_colar.py` e `atualizar_macros_modelo_lista_material.py` passam a
gravar com `SaveAs` no próprio modelo.

Confirmado numa cópia (obra 0993_04):
- o projeto VBA compila;
- 7+7 com 8 conjuntos → Qt 16; 8+9 com 6 conjuntos → Qt 6 e 6;
- 1+2 editado para 3 conjuntos → Qt 3 e 3, e ao reabrir o menu o campo mostra 3;
- o desenho passa do ID 1 para o ID 2 ao selecionar a 2.ª linha;
- o Cut-Rite recebe as 24 colunas.

O modelo `Lista_Material_IMOS_MARTELO_COLAR.xltm` do servidor foi refeito; o de 06-11 ficou
ao lado, como `..._COLAR_anterior_20261112_153504.xltm`. As listas feitas antes têm o menu
antigo: criar outra vez a lista para testar.

Guião de teste:

1. Produção → a obra de teste → Funções → «Lista Material com coluna Colar (ensaio)…» →
   «Criar nova (substitui a atual)» → passo 1 (CSV) e passo 2 (AUTOMATION).
2. Duplo clique na Colar de uma peça (ex.: ID 47). No quadro 2, selecionar o 47 e clicar
   **+1**: o código fica «47+47».
3. Em «Nº de conjuntos (já colados)», escrever **8**. Esperado: «Qt a cortar (8
   conjunto(s)): ID 47 = 16».
4. **Gravar**. Esperado: na folha, a Qt do ID 47 fica **16** e a Colar fica «47+47».
5. Novo conjunto: duplo clique na Colar do ID 48. Na lista de cima, selecionar o ID 49 →
   **Juntar ao conjunto**: fica «48+49».
6. Clicar no 48 e depois no 49, no quadro 2. Esperado: o desenho muda para a peça
   selecionada (ID, descrição e medidas).
7. Nº de conjuntos **6** → Gravar. Esperado: Qt **6** no ID 48 e Qt **6** no ID 49.
8. Duplo clique outra vez na Colar do ID 47. Esperado: o menu abre com «47+47» e o nº de
   conjuntos a **8**.
9. Confirmar que já não há o campo «Quantas de cada» nem o botão «Tirar o código destas
   peças».

### Coluna «Colar», 4.ª ronda: aviso O4L, Notas, roda do rato (2026-11-12, obra 1854)

Pedidos do Paulo, no menu Colar:
- **Aviso ao gravar com orla nos 4 lados (O4L) e peças de medidas diferentes.** Se as peças
  do conjunto não têm todas o mesmo Comp x Larg, aparece «Não é possível orlar os 4 lados
  (O4L) com peças de dimensões diferentes», com a lista das medidas.
  - «Sim» grava mesmo assim (o utilizador pode ignorar).
  - «Não» não grava.
- **Lista das peças (quadro 1):** coluna nova **Notas** no fim; a pesquisa também procura
  nas Notas.
- **Quadro 2 (conjunto):** colunas novas **Comp** e **Larg**.
- **Roda do rato** nas duas listas. As listas dos formulários do Excel não andam com a roda;
  um gancho do Windows (só no Excel, enquanto o menu está aberto) faz a lista onde o rato
  passou por último andar 3 linhas por passo. O menu liga-o ao abrir e desliga-o ao fechar.

Armadilha do VBA, já com teste: um `Declare` partido em duas linhas com « _» faz o
`AddFromString` deixar uma linha «()» solta no fim do módulo, e o projeto deixa de
compilar. Os `Declare` ficam numa linha só.

Confirmado numa cópia (obra 0993_04):
- o projeto VBA compila;
- o quadro 1 tem 9 colunas (Notas na última);
- o quadro 2 tem 7 colunas, com o Comp e o Larg da peça;
- o menu abre e fecha com o gancho da roda ligado;
- os conjuntos e a Qt da 3.ª ronda continuam certos.

A roda e o aviso só se veem no ecrã: é no teste.

O modelo Colar do servidor foi refeito; o anterior ficou ao lado, como
`..._COLAR_anterior_20261112_163035.xltm`. Na pasta do modelo há agora 3 COLAR «anterior»:
podem ser apagados quando o ensaio fechar. **A lista da obra 1854 já aberta tem o menu
anterior**: criar outra vez a lista para testar.

Guião de teste (obra 1854):

1. Produção → obra 1854 → Funções → «Lista Material com coluna Colar (ensaio)…» →
   «Criar nova (substitui a atual)» → passo 1 (CSV) e passo 2 (AUTOMATION).
2. Duplo clique numa célula da Colar. Esperado:
   - o quadro 1 tem a coluna Notas no fim;
   - com o rato por cima da lista, a roda faz a lista subir e descer.
3. Juntar ao conjunto duas peças com medidas diferentes (ex.: um Comp diferente). Esperado:
   - o quadro 2 mostra o Comp e o Larg de cada uma;
   - a roda também mexe nesta lista.
4. Clicar em «4 lados (O4L)» → **Gravar**. Esperado: o aviso «Não é possível orlar os 4 lados
   (O4L) com peças de dimensões diferentes», com as medidas das peças.
   - «Não» → nada é gravado.
   - Repetir e responder «Sim» → grava.
5. Com duas peças de medidas iguais e O4L → Gravar. Esperado: grava sem aviso.
6. Fechar o menu e confirmar que a roda do rato continua normal na folha do Excel.

### ResumoOrlas com as colagens (2026-11-12, modelo COLAR)

Pedido do Paulo: o separador **ResumoOrlas** (ml de orla por material e orla, com 8 % de
desperdício) passa a contar as colagens da coluna Colar. **Só no modelo de ensaio COLAR**:
`scripts/vba/colar/modResumoOrlas.bas`, que o `criar_modelo_lista_material_colar.py` mete no
modelo. O modelo de sempre fica igual.

Regras:
- **Linhas sem Colar:** tudo como antes.
- **Linhas com Colar, orlas nas colunas ESQ/DIR/CIMA/BAIXO:** são orlas **antes de colar**. A
  largura da fita vem da **Esp.Mat** (19 → 22 mm) e o resumo usa o nome real do material
  (`..._19MM`).
- **Orlas depois de colar:** vêm do código (O4L, OC2, OC1, OL2, OL1, OR) e contam **uma vez
  por conjunto**:
  - **nº de conjuntos** = Qt do 1.º ID do código ÷ peças desse ID no conjunto. Por exemplo,
    `47+47` com Qt 16 dá 8 conjuntos e `47+48` com Qt 6 e 6 dá 6 conjuntos, contados uma vez
    e não duas;
  - **medidas:** as comuns às peças do conjunto. Só se orla o lado em que batem certo: os
    comprimentos se o Comp é igual em todas, as larguras se a Larg é igual. Se não batem,
    conta a maior e aparece um aviso;
  - **ml** = (nº de comprimentos × Comp + nº de larguras × Larg) ÷ 1000 × nº de conjuntos. O4L
    são 2 + 2, e **OR conta 1 comprimento** (decisão do Paulo);
  - **fita e material:** a largura da fita vem da **Esp.Final** (Esp do iMos), e o material
    aparece com essa espessura (ex.: `..._30MM`), como já era;
  - **orla:** a da própria peça, a 1.ª preenchida nas colunas Orla. Sem nenhuma, aparece um
    aviso e o conjunto não conta.
- **O desperdício de 8 % e o arredondamento para cima ficam iguais.**
- **Avisos novos** (folha Avisos_Orlas e caixa no fim): `COLAR_CODIGO_INVALIDO`,
  `COLAR_ID_EM_FALTA`, `COLAR_QT_NAO_DIVIDE`, `COLAR_LADO_NAO_BATE`, `COLAR_SEM_ORLA`.
- ~~**Correção de passagem:** o `..._30.MM`~~ — **desfeita a 12-11**: o `.MM` é um alerta de
  propósito (material colado), ver a secção seguinte.

**Menu Colar.** O aviso que era só para o O4L passa a ver lado a lado:
- orla nos comprimentos (ou OR) com Comp diferentes → aviso;
- orla nas larguras com Larg diferentes → aviso.

Pode ignorar, como antes. O quadro de informação diz que lados batem certo, ex.: «Comp igual
(2394): pode orlar os comprimentos · Larg diferentes: não orlar as larguras». O código aceita
conjuntos como `3x2+5`: duas peças do ID 3 e uma do ID 5.

Confirmado em cópias das obras 0993_04, 1935_01 e 1854_01. Refiz em Python estas regras e
comparei **todas as linhas** do ResumoOrlas, com o resultado **igual**:
- sem colagens;
- com 3 conjuntos: `X+X_O4L` com 8 conjuntos, `A+B_OC2+OR` com o mesmo Comp e 6 conjuntos,
  e `Cx2+D_OL1` com Larg diferentes e 3 conjuntos (dá o aviso «lado não bate»).

O projeto VBA compila e todos os testes do Martelo passam. O modelo COLAR do servidor foi
refeito; o anterior ficou `..._COLAR_anterior_20261112_181748.xltm`.

Guião de teste (obra 1854):

1. Produção → obra 1854 → Funções → «Lista Material com coluna Colar (ensaio)…» → «Criar nova
   (substitui a atual)» → passo 1 (CSV) e passo 2 (AUTOMATION).
2. **Antes de colar:** botão «Calculo Orlas» → anotar os ml do separador ResumoOrlas.
3. Colar uma peça com orla consigo própria (ex.: ID 9), 2 vezes → «O4L», **8 conjuntos** →
   Gravar. Esperado: Qt do ID 9 = 16.
4. «Calculo Orlas» outra vez. Esperado:
   - as orlas das colunas do ID 9 contam com Qt 16 e fita da Esp.Mat;
   - a mais, na mesma orla, 2 × (Comp + Larg) ÷ 1000 × 8 + 8 %, arredondado para cima. Se a
     Esp do iMos é diferente da do material, isto aparece numa linha à parte, com o material
     na espessura do iMos (ex.: `_38MM`).
5. **Conjunto com Larg diferentes e orla numa largura:**
   - colar ID 11 + ID 12 → «1 largura (OL1)» → Gravar;
   - esperado no menu: o aviso «Não é possível orlar as larguras (Larg diferentes)…». Responder
     «Sim» e gravar;
   - «Calculo Orlas» → esperado o aviso «Colagens (coluna Colar): 1» e, na folha Avisos_Orlas,
     `COLAR_LADO_NAO_BATE`.
6. Conferir que as linhas sem Colar dão os mesmos ml que antes.

### ResumoOrlas: material colado `_38.MM` e linha sem orla; Excel «Livro2» (2026-11-12, obra 1854)

Pedido do Paulo, depois de testar a obra 1854 (ID 45 + ID 45, O4L, sem orla nas colunas):

- **Nome do material colado:** família + **espessura depois de colar** + `.MM`, ex.
  `AGL_MLM_ACACIA_H1277/ST9_38.MM`. A espessura é a **soma das Esp.Mat** das peças do conjunto
  (19 + 19 = 38; `9x2+11` com 19 dá 57). Pode diferir um pouco da Esp do iMos (coluna M): manda
  a soma. A fita é pela mesma espessura. O `.MM` é o **alerta de material colado**, de propósito.
- **O `_30.MM` das linhas sem código volta** (a «correção» da secção anterior foi desfeita): é o
  alerta antigo de material que vai ser colado.
- **Conjunto sem orla nas colunas Orla:** já não desaparece. Aparece a linha do material colado com
  os ml e o **Nome_Orlas vazio**, para o utilizador escrever a orla. Continua o aviso
  `COLAR_SEM_ORLA` (com o texto novo), sem o aviso de espessura da orla.
- **O que o utilizador escreve nessa linha fica:** ao carregar outra vez em «Calculo Orlas», a linha
  sai com a orla que ele escreveu (e o Stock/Enc, Marca, LargXEsp, ML e Obs dele).

Confirmado em cópias das obras 0993_04, 1935_01 e 1854_01. O ensaio em Python compara **todas as
linhas** do ResumoOrlas e o resultado é igual, sem colagens e com 4 conjuntos:
- os 3 conjuntos da secção anterior;
- um conjunto `X+X_O4L` de uma peça sem orla, que dá a linha `..._24.MM` ou `..._20.MM` com o
  Nome_Orlas vazio.

Escrevi `PVC_1.0_TESTE_MAO` nessa linha e gerei outra vez: a orla e a Obs ficaram.

**Excel «Livro2.xlsx — Guardar alterações?» antes do passo 4.**
- **Causa:** o passo 2 (AUTOMATION) corre num Excel visível com os alertas ligados. No fim, o
  Martelo fechava a lista da obra e fazia `Quit`. Se as macros tinham deixado um livro em branco
  aberto («Livro2»), o Excel perguntava se o queria gravar.
- **Correção:** `lista_material_excel_com.fechar_excel` desliga os alertas, fecha **sem gravar**
  os livros que esse Excel (só do Martelo) ainda tem abertos, e sai. A lista da obra já foi gravada
  antes.
- **Onde:** no passo AUTOMATION (`execute_lista_material_workbook_macro`) e na importação das
  ferragens (`import_hardware_cost`).

Testes novos em `tests/test_lista_material_excel_fechar.py`. O modelo COLAR do servidor foi refeito;
o anterior ficou `..._COLAR_anterior_20261112_191137.xltm`.

Guião de teste (obra 1854):

1. Produção → obra 1854 → Funções → «Lista Material com coluna Colar (ensaio)…» → «Criar nova
   (substitui a atual)» → passos 1, 2, 3. Esperado: **não aparece** a caixa «Livro2.xlsx —
   Guardar alterações?». Só abre o Excel da obra.
2. No Excel: colar o ID 45 consigo próprio (2 vezes) → «O4L» → nº de conjuntos à escolha → Gravar.
3. Botão «Calculo Orlas». Esperado:
   - o aviso `COLAR_SEM_ORLA`;
   - no ResumoOrlas, uma linha `AGL_MLM_ACACIA_H1277/ST9_38.MM` (38 = 19 + 19) com os ml e o
     **Nome_Orlas vazio**.
4. Escrever a orla nessa linha (ex.: `PVC_1.0_ACACIA`) e uma Obs → «Calculo Orlas» outra vez.
   Esperado: a linha fica com a orla e a Obs escritas.
5. Um conjunto **com** orla nas colunas (ex.: ID com PVC, `X+X_O4L`). Esperado: a linha
   `..._38.MM | PVC_...` com os ml depois de colar. As orlas das colunas ficam no material de 19.
6. Numa peça sem código com Esp do iMos ≠ Esp.Mat. Esperado: a linha `..._30.MM` como sempre.

### Coluna «Colar», 6.ª ronda: orlas antes de colar; a Colar passa a ser a Lista Material de todos (2026-11-16)

Pedido do Paulo.

**1. Aviso das orlas antes de colar.** Ao «Gravar» no menu Colar, aparece uma janela nova
(`frmColarOrlas`) quando o código leva orla **depois** de colar (O4L, OC, OL, OR) e as peças do
conjunto já têm orla nas colunas Orla ESQ/DIR/CIMA/BAIXO:
- A janela diz: «Foi detetado que as peças contêm orla antes de colar», com a lista por peça
  (ex. `ID 7: ESQ PVC_1.0_BRANCO`), e pergunta «Pretende manter as orlas nas peças antes de colar
  e depois de colar?».
- **«Manter as orlas antes e depois de colar»:** grava o código e as orlas ficam (como até agora).
- **«Orlas só depois de colar (limpa as orlas das peças)»:** grava o código e **apaga as 4
  colunas Orla** das peças do conjunto. A orla que lá estava fica nas **Notas**: `Orla depois de
  colar: PVC_1.0_BRANCO`. Assim, o ResumoOrlas e a fábrica sabem que orla pôr depois de colar.
  Não se repete se gravar outra vez.
- **«Cancelar»** (ou Esc, ou o X da janela): não grava nada.
- **Sem orla depois de colar** («Sem orla»), ou peças sem orla nas colunas: não pergunta.

O **ResumoOrlas** vai buscar a orla depois de colar às colunas Orla. Se estiverem vazias, usa a
das Notas. Só se não houver em nenhuma é que a linha `_38.MM` fica com o Nome_Orlas vazio.

**2. O botão «Lista Material_IMOS» usa o modelo COLAR.** O botão principal do menu Produção
mantém o nome, mas cria a lista com `Lista_Material_IMOS_MARTELO_COLAR.xltm`. A opção «Lista
Material com coluna Colar (ensaio)…» saiu das Funções. O modelo de sempre fica no servidor, mas o
Martelo já não o usa nesse botão. A «Lista Material da base iMos (ensaio)» continuou com o modelo
de sempre até 19-11-2026; desde então usa também o COLAR (ver «Lista única, ronda 1»).
- **Atenção:** os colegas só veem o botão novo **com uma versão nova do Martelo**. A janela das
  orlas já está no modelo COLAR do servidor e serve para as listas novas criadas a partir de agora.
- **O Cut-Rite** recebe a coluna Colar (24 colunas) em todas as listas novas: tem de ter essa
  coluna na lista de peças.

**Confirmado numa cópia da obra 1854** (o projeto VBA compila):
- `ColarOrlasAntes` lista as orlas do ID 7 e do ID 8, e nada numa peça sem orla.
- A janela devolve «Manter» com Enter e «Cancelar» com Esc.
- `7+8_O4L` com «só depois»: as orlas das duas peças ficaram vazias e as Notas com `Orla depois
  de colar: PVC_1.0_BRANCO`. À 2.ª vez não se repete.
- O ResumoOrlas dá `AGL_MLM_BRANCO_B3768/SC_38.MM | PVC_1.0_BRANCO`, com a orla tirada das Notas.

Modelo COLAR do servidor refeito; o anterior ficou `..._COLAR_anterior_20261116_182236.xltm`.

Guião de teste:

1. Martelo → Produção → obra de teste (ex. 1854) → botão **«Lista Material_IMOS»** → «Criar nova
   (substitui a atual)» → passos 1, 2, 3. Esperado: a LISTAGEM_CUT_RITE tem a coluna **Colar** a
   seguir à CNC_2 e o botão «Colar». Funções já não tem «Lista Material com coluna Colar (ensaio)».
2. No Excel, botão «Colar» → juntar 2 peças **com orla** nas colunas Orla (ex. ID 7 e ID 8) → «4
   lados (O4L)» → Gravar. Esperado: a janela «Colar - orlas antes de colar» com as orlas de cada ID.
3. «Cancelar». Esperado: nada gravado (a coluna Colar das duas peças continua vazia).
4. Gravar outra vez → «Manter as orlas antes e depois de colar». Esperado: código `7+8_O4L` nas
   duas peças, orlas iguais, e na linha de estado «Orlas antes e depois de colar.».
5. Escolher as mesmas peças → Gravar → «Orlas só depois de colar». Esperado: as 4 colunas Orla
   das duas peças vazias e nas Notas `Orla depois de colar: PVC_...`.
6. «Calculo Orlas». Esperado: as orlas antes de colar dessas peças já não contam. Há uma linha
   `..._38.MM` com a orla das Notas e os ml depois de colar.
7. Um conjunto com «Sem orla», ou de peças sem orla. Esperado: grava sem a janela.

## Pesquisa IA: tabelas B&F de novembro + quadro de preços das Matérias-Primas (2026-11-21)

**Pesquisa IA (catálogos):** entraram a FI-03 Finsa (02-11), a T-17 Innovus (09-11) e a BF-82 EGGER
(11-11) no `12_Placas_Referencias_COMPLETO.xlsx` → `martelo_catalogos` (tabelas 12, 14 e 15) →
índice refeito. EGGER com preços iguais aos de 16-09 (só entra o Low Cost U708T); Finsa ~+2,8%;
Innovus ~+3% e 5 referências mudaram de grupo. Na pasta da IA ficaram os PDFs novos de FI-03,
T-17, BF-82, FI-02, T-04 e BF101; as versões antigas foram para `Pesquisa_Profunda_IA\_OBSOLETO\`,
que o indexador passou a ignorar (`PASTAS_IGNORADAS` em `pesquisa_ia_index_service.py`).
Scripts em `Pesquisa_Profunda_IA\_scripts\BF_PLACAS_20261121\`.

**Matérias-Primas: nada foi alterado.** Quadro para o Paulo validar:
`Tabelas Preços\Balbino Faustino\2026\ANALISE_PRECOS_MP_BF_v1_20261121.xlsx` (93 placas B&F:
preço atual × tabela nova × desconto real das faturas B&F de 12 meses no PHC). Depois de validado
(coluna OK = S), passa-se para a base.

Guião de teste:

1. Martelo → Orçamentos → **Pesquisa IA** → «Atualizar fontes» → escrever `12G`. Esperado: FINSA
   B&F, EXITUS A, 19 mm a **10,90 €**.
2. Escrever `U708T`. Esperado: EGGER B&F, Grupo 2, 8 mm 6,65 € e 19 mm 8,89 €.
3. Escrever `M999`. Esperado: grupo **EVERYDAY** (já não PROMO 2).
4. «Pesquisar catálogos (IA)» com `M999 FLW`. Esperado: só aparece o PDF `7_T17_..._2026_11_09`
   (os de 2025 já não).
5. Matérias-Primas → pesquisar `linho`. Esperado: PLC0035 com 10,90 € e 30% (ver a seguir).

**Gravado na base real (21-11-2026, 16h03), depois de o Paulo validar o quadro:** 69 das 93
matérias-primas mudaram (preço de tabela novo e/ou o desconto que ele escolheu); 24 já estavam
iguais. Critério dele: com os preços a subir, NÃO aumentar muito o desconto, para o líquido dos
orçamentos não baixar (ex. Linho Cancun 36% → 30%; grupos EGGER 20% → 25%; Innovus sem compras
20% → 15%). Gravado pelo `DefMateriaPrimaService` como utilizador paulo: histórico com origem
FORNECEDOR (69 linhas, uma por material) e preço anterior guardado. Os orçamentos já feitos não
mudam. Quadro validado: `Balbino Faustino\2026\ANALISE_PRECOS_MP_BF_v1_20261121.xlsx`.

6. Matérias-Primas → `PLC0035` → Editar → separador «Histórico de preços». Esperado: 10,60 € / 36%
   (EXCEL) e 10,90 € / 30% / líquido 8,01 € (FORNECEDOR, 21-11-2026, Paulo Catarino).
7. Pesquisar `EGGER GRUPO 6`. Esperado: 19 mm 17,62 € com 25% → líquido 13,22 €; 8 mm continua 20%.

## Pesquisa IA: a resposta do Ollama deixa de demorar minutos (2026-11-21, POR TESTAR)

**Causa (medida no registo do Ollama, `%LOCALAPPDATA%\Ollama\server.log`):** a pesquisa nas fontes
leva ~5 s e o modelo lê o pedido em 3–9 s; o tempo ia na ESCRITA. O `llama3.2` com temperatura 0
entrava às vezes num ciclo e repetia as mesmas linhas, e o Ollama deixava-o continuar até
10 × num_ctx: a 18-11 um pedido escreveu **81 920 tokens em 1h03**; a 21-11 um Martelo aberto desde
19-11 tinha um pedido a escrever desde as 17:13 (mais de 22 000 tokens). Como o Ollama atende um
pedido de cada vez, a pesquisa seguinte ficava em fila: o «A gerar resposta IA…» da captura do Paulo.
As respostas normais também eram compridas (600 a 3 455 tokens, 20 s a 1m50).

**O que mudou** (`app/services/ollama_local.py`, `pesquisa_ia_resposta_service.py`,
`pesquisa_ia_page.py`, `pesquisa_ia_fluxo.py`):
- limite de 800 tokens escritos por resposta (`num_predict`, ~25 s) e `repeat_penalty` 1.1;
- travão de ciclos: uma linha com 40+ letras que aparece pela 3.ª vez corta a resposta e fecha a
  ligação (o Ollama deixa de escrever). Com 12 letras cortava respostas boas («- Fornecedor: MADEIRAS»);
- pergunta nova ou espessura mudada manda PARAR a resposta em curso (antes esperava-se que acabasse);
  carregar outra vez em Pesquisar com a mesma pergunta já não a repete;
- `keep_alive` 30 min: o modelo fica na placa entre pesquisas (o padrão era 5 min);
- trechos de catálogos iguais (PDF em duplicado, ex. `7_BF107_..._20241009.pdf` e `... (1).pdf`) vão
  uma só vez, no máximo 6;
- o diário de bordo regista cada resposta: «Pesquisa IA — resposta | contexto … car. | 1.ª palavra … s
  | total … s».

**Medidas (PC do Paulo, Quadro P4000, `MDF%22` + 22 mm, base dev):** antes 27 s a 1m50 por resposta
e, no pior caso, sem fim; depois **1.ª palavra 2,5 s (modelo carregado) / 9,5 s (a carregar), total
20–29 s**. Pedido ao modelo: ~2 200–2 400 tokens (sem WoodStore na dev).

**Ollama:** este PC tem a 0.40.16; a 0.40.17 já foi descarregada pelo próprio Ollama e instala-se ao
reiniciá-lo (versão de correção; não era a causa). O modelo continua `llama3.2` — trocar é decisão do
Paulo (`modelo_local_ia` vale para todos os PCs). **Nota:** os PDF em duplicado na pasta
`Pesquisa_Profunda_IA` (`... (1).pdf`) não foram mexidos; quem decide é o Paulo.

Guião de teste (fechar e voltar a abrir o Martelo, para ele usar o código novo):

1. Orçamentos → **Pesquisa IA** → escrever `MDF 22`, escolher `22 mm`, «Responder ao pesquisar»
   ligado → Enter. Esperado: o painel da direita mostra as secções das fontes logo, e o «COMENTÁRIO IA»
   começa a aparecer em ~3–10 s e acaba em menos de ~30 s. Linha de estado: «Resposta gerada.»
2. Enquanto o comentário ainda está a ser escrito, mudar a espessura para `19 mm`. Esperado: a linha de
   estado diz «Resposta anterior interrompida: a pesquisa mudou.» e, ao premir Enter, a resposta nova
   começa sem esperar pela antiga.
3. Escrever `H3170` → Enter, e logo a seguir Enter outra vez. Esperado: «Já está a gerar a resposta a
   esta pesquisa…» e uma só resposta.
4. Botão «Reportar problema» (canto superior direito), ou o ficheiro do diário de bordo. Esperado: linhas «Pesquisa IA —
   resposta» com a 1.ª palavra e o total em segundos.

## Obras `_` (Cliente Final) gravadas como «Encomenda de Cliente»: o analisador mandava arquivar (2026-11-23, POR TESTAR)

**Caso:** `26._320_01_01_VOLHA` (obra 882 na `martelo_v3`), ainda em Desenho, apareceu no «Analisador diário
de estados do PHC» como «Desenho → Arquivado», fonte PHC, «7 - ARQUIVADO».

**Causa:** a obra nasceu no **Converter Orçamento** (orçamento 261106), que gravava SEMPRE
`tipo_pasta = «Encomenda de Cliente»`, mesmo com a encomenda `_320`. Com esse tipo, o analisador, o Ponto
de Situação e os preços tratavam-na como PHC: `_320` virava `320` e lia-se a **encomenda PHC 320** (outra
obra, já arquivada). Por isso o Ponto de Situação mostrava 100% e 696,09 € — números dessa outra obra. Na
base real é a única obra `_` com o tipo errado (as outras 105 estão como «Encomenda de Cliente Final»).

**O que mudou:**
- `producao_precos_service.tipo_encomenda(processo)`: nº que começa por `_` é sempre Cliente Final
  (Streamlit), seja qual for o `tipo_pasta` gravado. Usado no analisador diário
  (`producao_phc_sync_service`), no Ponto de Situação (`estado_producao_service`) e nos preços.
- `converter_orcamento` grava «Encomenda de Cliente Final» quando a encomenda escolhida começa por `_`.

**Por decidir (Paulo):** os dados da obra 882 não foram mexidos. Continua com `tipo_pasta = «Encomenda de
Cliente»` e a pasta está em `Dep_Producao\2026\Encomenda de Cliente\_320_VOLHA\...` (as outras `_` estão em
`Encomenda de Cliente Final\`). O código já a lê bem assim; corrigir o tipo e mudar a pasta é só arrumação.

Guião de teste (fechar e voltar a abrir o Martelo):

1. Produção → **Ponto de Situação** → pesquisar `_320`. Esperado: a obra `26._320_01_01_VOLHA` aparece com
   `_320` na coluna **Enc Streamlit** (e não na Enc PHC); % Global, setores e preço vêm da encomenda `_320`
   do Streamlit (no Streamlit está «Pendente», Stock/Preparação/Corte «Não tem») — já não 100% / 696,09 €.
2. Abrir o **Analisador diário de estados do PHC** (o mesmo botão/aviso das 09h00). Esperado: a
   `26._320_01_01_VOLHA` deixa de aparecer como «Desenho → Arquivado».
3. Orçamentos → um orçamento adjudicado com encomenda `_NNN` → **Converter para Produção**. Esperado: na
   Produção, o campo **Tipo Pasta** da obra nova diz «Encomenda de Cliente Final» e a pasta é criada em
   `Dep_Producao\<ano>\Encomenda de Cliente Final\`.

## Custeio: a Esp das peças passa a seguir a espessura do material do ValueSet (2026-11-23, POR TESTAR)

**Caso:** orçamento `261166_01`, item RP_01. No ValueSet do orçamento as prateleiras amovíveis estão em
`AGL MLM CINZA CLARO L166/SC 30MM` (30 mm). No custeio, a `PRAT_AMOV[2111]` das divisões «MOD 1PORTA+5PRT»
e «MOD 2PORTA+5PRT» ficou com **Esp = 19** (e Esp real 19), embora a «Esp MP» da linha já dissesse 30. As
costas `COSTA_ONS_0000` das mesmas divisões têm o mesmo problema: Esp 10 com material de 8 mm.

**Causa:** as linhas vieram de **Importar Módulo**. O módulo guarda a Esp como estava quando foi gravado
(«19» = a espessura do material desse orçamento antigo), e essa Esp passava por cima da espessura do material
que o ValueSet do item dá. Depois disso nada a corrigia: o quadro de diferenças ValueSet ↔ custeio só
comparava a «Esp MP», que estava certa.

**O que mudou** (`orcamento_item_custeio_linha_service`):
- Importar Módulo: numa **peça**, se a Esp do módulo é um **número fixo** e o material do ValueSet tem
  espessura, fica a espessura do material. Se a Esp do módulo é uma **fórmula** (`P`, `PM-1`, …), fica a
  fórmula, como antes.
- Quadro «diferenças entre o ValueSet e o custeio»: uma peça com Esp em número fixo diferente da espessura
  do material passa a aparecer, com o campo **Esp**. Ao atualizar, a Esp fica igual à do material.
- Os dados do 261166_01 **não foram mexidos**: corrigem-se pelo quadro (passo 2 do guião).

Guião de teste (fechar e voltar a abrir o Martelo):

1. Orçamentos → abrir `261166_01` → separador **Items** → item **RP_01** → **Custeio**. Confirmar que a
   `PRAT_AMOV[2111]` da divisão «MOD 1PORTA+5PRT» ainda mostra Esp 19 (é o estado antigo).
2. Nesse item, abrir o separador **ValueSet** e voltar ao separador **Custeio** (ou, no ValueSet, carregar
   em **Atualizar Custeio** sem linha selecionada). Esperado: aparece o aviso de diferenças; no quadro estão
   4 linhas com o campo **Esp**: 2× `PRAT_AMOV[2111]` (19 → 30) e 2× `COSTA_ONS_0000` (10 → 8). Se as costas
   a 10 forem de propósito, desmarcar essas duas. Carregar em atualizar.
3. Esperado: as prateleiras ficam com **Esp 30** e **Esp real 30**, e o Custo produzido do item muda
   (custo/orla da prateleira recalculados). A linha de estado diz «N linha(s) de custeio atualizadas…».
4. Voltar ao ValueSet e outra vez ao Custeio. Esperado: já não aparece aviso de diferenças.
5. Num item novo de teste, definir no ValueSet as prateleiras amovíveis em 30 mm e fazer **Importar Módulo**
   de um módulo com prateleiras (ex.: «MOD 1PORTA+5PRT»). Esperado: a `PRAT_AMOV[...]` entra logo com
   **Esp 30**; peças cuja Esp no módulo é fórmula (ex.: divisão com `P`) continuam com a fórmula.

## Lista de Material Integrada: estudo e plano por fases (2026-11-28, ESTUDO, sem código)

Projeto novo do Paulo: a lista de material sai do Excel e passa a viver na base do Martelo (área nova da
Produção, dados lidos da base do iMos, tabelas tipo Excel, exportação Excel/PDF/Cut-Rite). Estudo completo e
plano F0–F8 em `docs/39_lista_material_integrada_estudo.md`; obra de teste `1885_02_26_JF_VIVA` (só leitura).
Nada mudou no código nem nas bases. **À espera das respostas do Paulo à 1.ª ronda de perguntas** (secção 11
do doc 39) antes da Fase 0 (protótipo). Não há guião de teste nesta etapa: não há nada para testar.

### Lista de Material Integrada: protótipo F0 e respostas do Paulo (2026-11-28)

Respostas às duas rondas de perguntas e 4 decisões escritas no `LE_CLAUDE\01_MARTELO\00_CONTEXTO\DECISOES.md`
(doc 39, secção 11). Ensaio da base iMos corrido na obra de teste 1885_02 (referência: 270 linhas / 475 peças).
Protótipo: `docs/mockups/mockup_lista_material_integrada.html`. Guião de teste do protótipo (abrir no Edge/Chrome):

1. Abrir o ficheiro. Esperado: cabeçalho da 1885_02 (Ref. 2511034, Enc PHC 1885, entrega 10-12-2026), linha do tempo
   com «Importar» e «Verificar» feitas e «Preparar peças» em curso, separador Peças com 270 linhas.
2. Na linha do tempo clicar em «Lacagens» › «Saltar» › motivo «Obra sem lacagem». Esperado: a fase fica tracejada
   com «saltada: Obra sem lacagem»; em Histórico aparece a linha.
3. Peças: duplo clique na Comp da 1.ª linha, escrever `(400-20)/3`, Enter. Esperado: 126,67 com «ƒ» e fundo azul.
4. Arrastar a seleção por Comp e Larg de 5 linhas. Esperado: na barra de baixo Soma, Média e Contagem.
5. ▾ na coluna Descricao › deixar só «Costa» › Aplicar. Esperado: 17 linhas visíveis; «limpar filtros» repõe.
6. Botão direito numa linha › «Inserir linha copiada (duplicar)». Esperado: linha verde nova por baixo.
7. Ferragens › «Ver por: Artigo»; depois «+ Acrescentar do catálogo» › procurar «transformador» › Acrescentar.
   Esperado: grupo «Extra» com a linha verde e o preço das Matérias-Primas.
8. Por artigo › clicar entre dois artigos. Esperado: «✂ página nova» e o número de páginas sobe.
9. «Ver como o Pedro». Esperado: faixa vermelha «Em edição pelo Paulo… só para ler»; editar uma célula é recusado.

### Lista de Material Integrada: protótipo F0, 2.ª ronda — reimportar, colagens, orlas (2026-11-28 tarde)

Pedidos do Paulo depois de ver o protótipo: (1) reimportar do iMos sem perder o trabalho; (2) menu novo de colagens
com desenho à escala e PDF; (3) orlas com as referências do Streamlit. Tudo no protótipo e no doc 39 (secções 8.1,
9.1 e 9.2); nada no código da app nem nas bases. Chave estável da peça = Nº da peça do iMos (NCNO), confirmada em
16 obras / 3 129 peças. Guião (abrir `docs/mockups/mockup_lista_material_integrada.html`):

1. Peças: editar a Notas de uma linha (ex.: «NAO ESQUECER») e a Larg de outra com `(1000-20)/2`.
2. «Importar do iMos» › «Simular uma alteração no iMos». Esperado: quadro com 1 célula atualizada sozinha, as linhas
   editadas mantidas, 1 peça nova, 1 que saiu e 1 conflito (a Notas que editou e que o iMos também mudou), com
   «o meu / o do iMos». Escolher «o meu» › Aplicar: a nota fica, a Larg fica 490, a linha nova aparece a verde e a
   célula que veio do iMos tem uma barra verde-água.
3. Separador Colagens: conjunto «Prateleira reforçada 38 mm». Esperado: código `131+131_O4L_CNC`, material colado
   `AGL_MLM_LINHO_CANCUN_38.MM`, planta e corte à escala, avisos de orla do iMos + orla depois de colar.
4. Conjunto «Teto com reforço»: clicar na peça 2 na planta, mudar o «Desvio no Comp (X)», ver a peça mexer no
   desenho; desligar/ligar C1, C2, L1, L2 e ver o código mudar (2 comprimentos + 2 larguras = O4L).
5. «PDF das colagens». Esperado: pré-visualização de impressão com uma folha A4 por conjunto.
6. Separador Orlas. Esperado: 17 pares material + orla, 7 com Ref PHC do Streamlit (ex.: AGL Linho 19 + PVC_1.0_LINHO =
   FO00037), 10 «sem Ref PHC no Streamlit» (Nogueira H1714…), e o B3002 + PVC_1.0_BRANCO com uma lista para escolher.

### Lista de Material Integrada: janela de ensaio no Martelo (F0, 2.ª parte, 2026-11-28 noite)

Produção › Funções › «Lista Material Integrada (ensaio)…». Grava em `<pasta da obra>\Lista_Material_Integrada\
LMI_<obra>.json`; a Lista Material Excel não é tocada. Doc 39, secção 10. Guião (numa obra real, ex.: a 1885_02):

1. Produção › escolher a obra (com Nome Enc IMOS IX) › Funções › «Lista Material Integrada (ensaio)…».
   Esperado: lê o iMos, abre com as peças (~274 linhas na 1885_02) e a coluna NCNO preenchida; o ficheiro
   `LMI_<obra>.json` aparece na subpasta.
2. Peças: escrever `(1000-20)/2` numa Larg. Esperado: fica 490, a amarelo (passe o rato: mostra o valor do iMos).
   Mudar uma Notas. Selecionar várias medidas: a linha de estado mostra soma e média. Gravar.
3. No iMos, mudar uma medida de uma peça que NÃO editou e a nota da peça que editou; gravar no iMos. No Martelo:
   «Atualizar do iMos». Esperado: janela com 1 célula atualizada, as edições mantidas e 1 conflito (a nota) com
   «o meu / o do iMos»; Aplicar: a medida vem a verde-água, a sua Larg. 490 fica, a versão anterior vai para
   `_ARQUIVO`. (Uma peça nova no iMos entra a verde; uma apagada no iMos fica riscada.)
4. Colagens: na coluna Colar de duas linhas iguais escrever o mesmo código (ex.: `3+4_O4L`). Separador Colagens:
   «peças iguais», coladas por cima. Depois, numa peça grande e numa estreita (ex.: `CNC_49+13_OC2_CNC`):
   a estreita aparece encostada ao comprimento C1; mudar «Encosta» para C2, L1, L2; mudar o desvio ou arrastar
   a peça no desenho; «Rodar 90°». Esperado: o desenho e a frase por baixo acompanham.
5. «PDF das colagens». Esperado: PDF A4 ao alto com vários conjuntos por folha, cada um com a tabela das peças
   (B = base), a frase para o operador, o desenho à escala e a vista de lado.
6. Avisos › Orlas. Esperado na 1885_02: 7 combinações material + orla que não parecem da mesma cor (ex.: Nogueira
   H1714 com PVC branco). «Ir à linha» abre a peça; «Esta combinação está certa» deixa de avisar.
7. Avisos › CAM (numa obra com peças de forma, ex.: 1424_01_26_ROQUE_FILHOS). Esperado: lista das peças com o que
   corrigir no iMos; ao clicar, a imagem da peça do iMos (se tiver CAM) e o contorno com as arestas a vermelho.
8. Abrir a mesma lista noutro PC (ou com outro utilizador) com a 1.ª ainda aberta. Esperado: aviso «Lista em uso»
   e abre só para ver.

### Lista de Material Integrada: 3.ª ronda — colunas do Excel, ordem das peças, comandos do Excel, orlas (2026-11-29)

Produção › escolher a obra 1885_02 › Funções › «Lista Material Integrada (ensaio)…». Doc 39, secção 10 (3.ª ronda).

1. Abrir a lista. Esperado: abre sem perguntas (a lista que já gravou passa ao formato novo sem «mudanças do
   iMos»); colunas pela ordem do Excel com o ID primeiro; Veio em S/N; Cliente, Ref_Cliente, Processo, Grafico
   Orlas, Esp.Mat e Esp.Final a cinzento (passe o rato: diz de onde vêm).
2. «Ordenar peças» › «Sim» (renumerar). Esperado: Costa, Costas, Divisória, Painel Canto…, cada descrição com a
   maior medida primeiro, IDs 1, 2, 3…; as descrições que não estão na lista no fim.
3. «Ordem das peças…»: «Da obra…» (aparecem Travessa, RodaTeto…), acrescentar uma, subir/descer, Gravar ›
   «Sim» para ordenar. Esperado: a nova ordem aplica-se; voltando a abrir a janela a lista está lá.
4. Selecionar várias células (arrastar) › Ctrl+C › colar no Excel. Esperado: o mesmo bloco, em colunas.
5. Escrever 490 numa Larg., selecionar essa célula e as 3 de baixo › Ctrl+D. Esperado: as 4 com 490, a amarelo.
   Ctrl+Z: voltam; Ctrl+Y: refaz. Copiar um valor, selecionar 5 células de Notas › Ctrl+V: as 5 com o valor.
6. Clicar no título «Material» › desmarcar tudo e marcar só o NOGUEIRA › Filtrar. Esperado: só essas linhas e
   «Material ▼» no título; «Limpar filtros» mostra todas.
7. Ctrl+H: Pesquisar `PVC_0.4_LINHO`, Substituir por `PVC_0.4_BRANCO`, Em «Orla ESQ», «Só nas células
   selecionadas» (com umas linhas escolhidas). Esperado: «N células substituídas»; Ctrl+Z desfaz.
8. Botão direito › Cor de preenchimento › Amarelo; Inserir linha › Vazia, acima. Gravar, fechar e abrir.
   Esperado: a cor e a linha nova continuam.
9. Avisos › Orlas. Esperado: 7 combinações; coluna «Cores» (ex.: material BRANCO · orla BEGE); «Orlas da mesma
   cor» do MDF B3002 sem nenhuma CARVALHO (só PVC_0.4_BRANCO, PVC_1.0_BRANCO); a Nogueira sugere PVC_1.0_H1714 e
   PVC_1.0_COR.
10. Separadores Orlas / Placas / Lacagens / Por artigo. Esperado: 17 pares de orla (~1 055 ML com margem), 9
    materiais, 44 peças para lacar (escolher um Tipo_Lacagem: aparece na coluna das Peças), 24 artigos.

### Lista de Material Integrada: 4.ª ronda — Revisor, placas, por artigo, exportar, fases (2026-11-29 noite)

Produção › obra 1885_02 › Funções › «Lista Material Integrada (ensaio)…». Doc 39, secção 10 (4.ª ronda).

1. Abrir. Esperado: por cima, a linha das 12 fases («Importar do iMos» feita); «Orla» e «Grafico Orlas» não
   aparecem; a coluna RP chama-se «Posicao»; carregar em Esc não fecha a janela.
2. «Ordenar peças». Esperado: Costa → todas as de AGL LINHO 10MM primeiro (maior Comp primeiro), depois 19MM,
   NOGUEIRA, MDF… (descrição, material, Comp).
3. Peças: as células Material a laranja (ex.: Gaveteiro Lateral, Esp 30.2 em material de 19 mm; passe o rato).
   Duplo clique numa Tipo_Lacagem: aparece a lista (LACADO, VERNIZ…).
4. Botão «● Revisor» (vermelho: 1 erro). Esperado: separador Revisor com o Tampo (CAM) em 1.º, as espessuras, as
   Notas «Rasgo__mm» e as orlas; duplo clique leva à célula. Corrigir uma Notas: o Revisor atualiza sozinho.
5. Placas. Esperado: imagem e tracejado de cada material; com o Woodstore ligado, a placa (ex.: 2800 x 2070) e o
   nº de placas estimado; sem ligação, aparece o motivo a vermelho.
6. Lacagens: coluna Notas. Por artigo: as colunas do Excel e uma cor por artigo; «PDF A3 por artigo» grava e
   abre a pasta.
7. «Exportar…»: marcar PDFs e Excel › Exportar. Esperado: ficheiros `LMI_<obra>_*.pdf` e
   `Lista_Material_<obra>_INTEGRADA.xlsx` na pasta Lista_Material_Integrada; no Excel, LISTAGEM_CUT_RITE com
   Descricao, Material, Comp… e o ID na coluna S. Exportar de novo: o anterior vai para `_ARQUIVO`.
8. «Preferências…»: esconder/mostrar colunas, mudar a margem das orlas (separador Orlas recalcula), desligar
   uma regra do Revisor. Fechar e abrir: as escolhas ficaram (só para este utilizador).
9. Clicar na fase «Colagens» › «✓ Marcar feita»; «Lacagens» › «⤼ Saltar» (motivo). Esperado: a linha das
   fases mostra ✓ e ⤼ e o Histórico regista.
10. Botão direito numa célula: ícones em cada opção e as cores lado a lado; clicar numa cor pinta a seleção.

### Lista de Material Integrada: 5.ª ronda — placas, encomenda de orlas, quebras, lacagem, ferragens, Cut-Rite, colagens (2026-11-30)

Produção › obra 1885_02 › Funções › «Lista Material Integrada (ensaio)…». Doc 39, secção 10 (5.ª ronda).
Os PDFs e o Excel de ensaio já estão na pasta Lista_Material_Integrada da obra (exportados de noite).

1. Placas. Esperado: sem Tracejado; Material, Código Woodstore, Validação (✔ em 8 materiais, ✖ no Tampo
   PostForming), Comprimento, Largura, Esp (2850 x 2100 no Linho Cancun), Nº placas, Disponível (-138 a
   vermelho no MDF B3002). Rato em cima da imagem: aparece em grande. Botão direito › Ver no site do fabricante
   (abre a página EGGER do H1714) e › Escolher imagem….
2. Orlas. Esperado em cima a encomenda (14 orlas, ~1 044 ML; ex.: PVC_0.4_LINHO 22 x 0.4 = 329 ML, FO00035);
   escrever em Stock/enc. e Obs. (duplo clique); onde há duas Ref PHC, escolher na lista. Em baixo o resumo por
   material com Larg x Esp e ML final arredondado.
3. Por artigo: marcar «Ocultar peças do gaveteiro» (somem as Gaveteiro Lateral/Fundo/Traseira Gaveta).
   «Pré-visualizar e quebras…» › Automáticas › Guardar quebras. Esperado: as páginas à direita mudam; na
   tabela, a linha onde começa a página tem um traço por cima; o PDF A3 respeita as quebras.
4. Lacagens: preencher o cabeçalho (fornecedor, cor/RAL…), escolher Tipo_Lacagem nalgumas peças › «PDF para o
   fornecedor». Esperado: 2 páginas (cópia fornecedor e cliente) com o cabeçalho e só as peças com tipo.
5. Ferragens. Esperado: 43 ferragens, 9 perfis/calhas (Calha LED 45,09 ml com os cortes), 3 comprados; Ref
   suspeitas (phc, sem Ref) a vermelho; clicar mostra imagem e jogos à direita; marcar Receb/Envia; «Mostrar
   fora da lista» mostra as cavilhas; «Acrescentar extra…» com uma Ref PHC das Matérias-Primas; «PDF do
   armazém».
6. Peças: escolher 2 linhas › botão direito › «Colar as linhas escolhidas…» › 2 comprimentos, 1 largura, CNC
   depois › Escrever. Esperado: código tipo `59+269_OC2+OL1_CNC` nas duas linhas e «Orla depois de colar: …»
   nas Notas; no separador Colagens, os passos 1-4, os lados a laranja e a vista de lado com as 2 camadas.
7. «Enviar Cut-Rite» (com o Nome Plano CUT-RITE preenchido na Produção). Esperado: avisa dos erros do Revisor,
   grava `Lista_Material_<obra>_INTEGRADA.xlsx` e corre o envio de sempre. **Por testar com o CUT-RITE aberto.**
8. Exportar… › marcar tudo. Esperado: PDFs peças, por artigo, colagens, orlas, placas, lacagem, ferragens e o
   Excel (LISTAGEM_CUT_RITE, LISTAGEM_por_Artigo, ResumoOrlas, Encomenda_Orlas, MP_Placas, Lacagem, 1_FERRAGENS,
   2_PURCH, 3_SPP).
9. Por artigo: só as colunas ID e Artigo têm a cor do artigo (as outras sem preenchimento), também no PDF/Excel.
10. Arrastar a largura de uma coluna (ex.: Material nas Peças), fechar e abrir a lista. Esperado: a largura
    ficou (só para este utilizador); Preferências › Colunas à vista › «Repor as larguras das colunas» volta às automáticas.

### Lista de Material Integrada: 7.ª ronda — IDs, Cut-Rite, contas, colagens, colunas, orlas e ferragens (2026-11-30)

Produção › obra 1885_02 › Funções › «Lista Material Integrada (ensaio)…». Doc 39, secção 10 (7.ª ronda).

1. Peças › botão direito numa linha › Inserir linha › Vazia, acima. Esperado: a linha nova fica
   com o ID dessa posição e as de baixo sobem 1 (o código 188+188 passa a 189+189). Ctrl+Z desfaz.
2. Botão direito › Inserir linha › Cópia desta linha, numa linha de Teto, e mover a cópia para o
   fim (ou escrever «Teto» numa linha nova no fim). Esperado: pergunta «Reorganizar pela ordem» /
   «Manter aqui».
3. Escrever `=450+450` numa célula Comp. Esperado: 900 e um *f* azul no canto; o rato mostra a
   conta; duplo clique volta a mostrar `=450+450`. Exportar › Excel: a célula tem 900.
4. Escrever um Artigo com mais de 30 letras: o campo não deixa (máximo 30). Artigos que vêm assim do
   iMos ficam a vermelho (ex.: ID 159 RP_K_42_T3_DUPLEX_(a)_VARAO_RP_VARIAVEL).
5. «Enviar Cut-Rite». Esperado: pergunta se corta os artigos compridos; depois do envio o cabeçalho
   mostra 🔒 «Enviada para o Cut-Rite»; inserir linha vai para o fim; «Ordenar peças» explica que não
   pode; botão direito › «Desbloquear a ordem dos IDs…» volta a deixar.
6. Peças › ID 188 › botão direito › «Editar a colagem…». Esperado: abre com 2 conjuntos, +Comp/+Larg,
   O4L; mudar para 3 conjuntos e marcar «Limpar as orlas das peças» › Gravar. Esperado: Qt 6 com *f*
   («3 conjunto(s) × 2 peça(s)…»), +Comp 20, orlas da linha vazias; separador Colagens com o aviso
   «A colagem dá 38 mm… Esp 30.2»; Orlas › resumo com AGL_MLM_LINHO_CANCUN_38MM, PVC_1.0_LINHO, 43 x 1.0.
7. Botão direito no título de qualquer tabela (ex.: Por artigo › Cliente). Esperado: lista das colunas
   com visto; tirar uma esconde-a e fica memorizada ao reabrir.
8. Preferências › Por artigo: Acrescentar / Da obra… / Editar / Remover nas peças a ocultar.
9. Por artigo › «Pré-visualizar e quebras…» › Automáticas › Atualizar pré-visualização duas vezes.
   Esperado: sem «WinError 32»; o artigo escolhido lê-se bem. Os PDFs dizem «pag: 1/14»… no canto.
10. Orlas: duplo clique em ML a encomendar (escrever 300+20), Notas e Ref PHC; botão direito ›
    Inserir linha / Remover / Repor. Esperado: amarelo no mudado, a descrição PHC ao lado da Ref
    (ex.: FO00035 — ORLA PVC LINHO CANCUN 12G 22X0.4) e o preço €/ml; ao reabrir outra obra, a Ref
    escolhida para essa orla vem sugerida.
11. Ferragens: imagens nas linhas; «Ver por» Artigo/Fornecedor/Jogo; duplo clique no Artigo abre a
    lista dos artigos com o PDF; duplo clique em Qt/Notas/Cor/Preço para mudar; botão direito ›
    Inserir linha livre › Escolher imagem…; + Acrescentar › Das minhas listas… (criar uma lista
    «Enviar sempre» com «Régua extra», marcar e pôr na obra); PDF do armazém sem «Cliente» e sem
    preços.

### Lista de Material Integrada: 8.ª ronda — orlas das colagens, lacagem, ferragens, palete, rasgos e gaveteiro (2026-11-30)

Produção › obra 1885_02 › botão **Lista Material Integrada** (no lugar do «Atualizar dados V2»).
Doc 39, secção 10 (8.ª ronda).

1. Orlas: na encomenda há a coluna Origem e uma linha a laranja «Colagem (190+190_O4L)»
   PVC_1.0_LINHO 43 x 1.0, 10 ML; ML a encomendar e Larg x Esp a negrito e ao centro.
2. Peças › Tipo_Lacagem (duplo clique): A-1 Face + Topos … E- Outro. Preferências › Lacagem:
   acrescentar «F- Verniz», Gravar, ver que aparece.
3. Peças › botão direito numa linha › Copiar a(s) linha(s) inteira(s); noutra linha › Inserir a(s)
   linha(s) copiada(s) abaixo. Esperado: cópia abaixo, IDs renumerados; Ctrl+Z desfaz.
4. Escolher várias células com números: em baixo à direita Seleção · Soma · Média · Mín · Máx ·
   Contagem.
5. Clicar no 6 (Orlas) e no 7 (Ferragens) da linha do tempo: abre o separador.
6. Por artigo › Pré-visualizar e quebras: janela grande; esconder a coluna Cliente no separador
   (botão direito no título) e ver que o PDF também não a tem; separador Linhas: arrastar a linha
   azul para outra linha (ou duplo clique) › Guardar quebras › PDF A3 por artigo.
7. Ferragens: coluna Imagem; preços com €; perfis com os cortes por artigo por baixo (ex.: Varão
   SILK 850 × 7 no RP_K_37_T3_DUPLEX); duplo clique numa célula, escrever e Tab (passa à seguinte);
   copiar uma imagem no browser e Ctrl+V na Imagem de uma linha extra; botão direito › Copiar /
   Inserir a(s) linha(s) copiada(s) / Eliminar linha(s) acrescentada(s).
8. + Acrescentar › Do catálogo: escrever «corrediça» e Enter: só procura. Das minhas listas:
   janela grande, arrastar colunas, botão direito no título esconde; duplo clique na Imagem abre a
   sua pasta em Minhas_Imagens_Lista_Ferragens.
9. PDF do armazém: folhas FERRAGENS | PERFIS & CALHAS (SPP) | OBJETOS COMPRADOS | EXTRAS; puxadores
   Cubic/Arpa e porta de aro de alumínio com imagem; comprados com Dimensões.
10. Separador Etiqueta palete: escrever Peso 120 e volumes 1 / 3 › PDF da etiqueta (imagem da obra
    do iMos).
11. Ferramentas › Corretor de rasgos de gaveta: IDs 248/249 «Rasgo__mm» → «Rasgo 11mm» (fundo
    10 mm + 1). Ferramentas › Agrupar duplicados: Gaveteiro Vista (2 / 1), Gaveteiro Lateral
    Gaveta (20 / 6). Ctrl+Z desfaz.

### Lista de Material Integrada: 9.ª ronda — calhas FLOW, perfis no PDF, ferragens por conjuntos, desenho da peça e margens (2026-11-30)

Produção › obra 1885_02 › botão **Lista Material Integrada**. Doc 39, secção 10 (9.ª ronda).

1. Carregar em **Atualizar do iMos**. Ferragens › Perfis e calhas: «Calha Superior e Inferior Flow»
   com **4** cortes de 1929 (antes 6), 7,72 ml.
2. Exportar… › PDF das ferragens (armazém) › folha PERFIS & CALHAS: em cada perfil os cortes do
   maior para o menor (ex.: Varão SILK 985, 850, 845) e a imagem em todas as linhas; margens
   pequenas (5 mm).
3. Ferragens (agrupar por tipo): a Dobradiça BLUM 75B1550 seguida do Calço Euro H0, do Batente e do
   K-PUSH base + expulsador; a TANDEMBOX com as suas 6 peças seguidas; os 6 parafusos todos juntos
   no fim («Parafusos e fixação»). Os conjuntos têm fundo alternado; passar o rato na Descrição
   mostra o jogo de uniões. O PDF sai pela mesma ordem e com o mesmo fundo.
4. Avisos › escolher o Tampo 610 x 1800: os números 1 a 4 ficam fora da peça, o 3 a vermelho; ponto
   vermelho no início do lado 1; 2 pinos cinzentos em baixo (XX) e 1 à esquerda (YY); por baixo
   «O lado maior está em YY: rode a peça no iMos».
5. Exportar qualquer PDF (peças, por artigo, orlas, lacagem, etiqueta palete, colagens): margens
   de 5 mm, mais linhas por página.

### Lista de Material Integrada: quantidade dos artigos (Quantity in BOM) nas ferragens e perfis (2026-11-30)

1. No iMos, gravar a obra 1885_02 (com a MOB_BASE qt 4 e o RP_K_41 qt 2).
2. Produção › 1885_02 › Lista Material Integrada › **Atualizar do iMos**.
3. Peças: as do COZ_04_LL com Qt 4, as do LAV_02 com 8, as do MOD_INF_TANQUE_1PORTA com 12.
4. Ferragens › Tulha Menage 600: 8; TANQUE_COZINHA da MOB_BASE: 12; pés AXILO (base e regulável):
   195 cada (eram 111). Perfis: «Calha Superior e Inferior Flow» com 8 cortes de 1929 (4 × qt 2 do
   RP_K_41).
5. Agrupar por artigo: as quantidades de cada artigo da MOB_BASE já vêm multiplicadas.

### Lista de Material Integrada: pesquisa nas Ferragens e filtro pelas cores das Peças (2026-11-30)

1. Separador Ferragens › escrever «dobradi» na pesquisa (em cima à direita, diz «Pesquisar em
   ferragens…»): fica só a dobradiça BLUM; em baixo «1 de 62 linhas à vista». O X limpa.
2. Escrever «calha»: ficam as calhas (grupo Perfis); o grupo Ferragens esconde-se.
3. Separador Peças › clicar em «editada na lista» (amarelo): só as linhas mudadas na lista (na
   1885_02: 13 de 325). Clicar outra vez tira o filtro.
4. Clicar em «linha nova» e «atualizada do iMos» ao mesmo tempo: linhas de uma ou outra cor.
5. «saiu do iMos / apagada»: liga «Mostrar apagadas» e mostra só as riscadas.
6. «Limpar filtros»: desliga as cores, a pesquisa e os filtros das colunas.

### Lista de Material Integrada: 10.ª ronda — histórico de quem altera, aviso do iMos, eliminar linhas, PDF das orlas, ferragens e as minhas listas (2026-12-01)

Pedidos do Paulo depois de o Pedro testar. Produção › obra 1885_02 › botão **Lista Material
Integrada**. Doc 39, secção 10 (10.ª ronda).

1. **Histórico (quem criou e quem alterou).** Mudar uma Nota numa peça e carregar em **Gravar**.
   Separador Histórico: em cima «Criada por … em …», «Última gravação: <você> em …» e «Mexeram
   nesta lista: …»; na lista, a linha nova «Alterações gravadas: 1 célula(s) nas Peças». Fechar,
   entrar no Martelo com outro utilizador (ex.: Pedro), abrir a mesma lista, mudar uma ferragem e
   gravar: aparece a linha com o nome dele («…: ferragens»). Gravar sem mudar nada não escreve linha.
2. **Atualizar do iMos pede confirmação.** Carregar em **Atualizar do iMos**: aparece «Quer mesmo
   ler outra vez a obra na base do iMos? Isto NÃO é refrescar o ecrã…». **Não** → nada muda e a
   linha de baixo diz «Atualizar do iMos cancelado». **Sim** → atualiza como antes.
3. **Eliminar linhas a sério.** Peças › escolher 2 linhas (ex.: IDs 10 e 11) › botão direito ›
   **Eliminar linha(s)**. As linhas desaparecem e os IDs ficam seguidos (o 12 passa a 10). Já não
   há a caixa «Mostrar apagadas» nem «Recuperar linha(s)»; Ctrl+Z desfaz. Inserir uma linha vazia
   a seguir: fica com o ID seguinte, sem buracos. **Atualizar do iMos** (Sim): as peças eliminadas
   NÃO voltam (a linha de baixo diz «2 peça(s) do iMos eliminada(s) na lista ficaram de fora»).
   Listas antigas com linhas riscadas: ao abrir, essas linhas já não aparecem.
4. **Botão «Ordem das peças…»** saiu da barra de cima; está em **Preferências… › Geral › Ordem das
   peças**.
5. **PDF das orlas.** Exportar… › «PDF — Encomenda de orlas»: o PDF só tem a tabela da encomenda
   (Orla, Larg x Esp, ML, Ref PHC…), sem o «Resumo por material».
6. **Ferragens: botão direito.** Na Dobradiça BLUM: **Inserir linha vazia acima** → aparece uma
   linha verde logo acima, no grupo Ferragens (não no Extra). **Copiar linha(s) inteira(s)** (2
   linhas) e, noutra linha, **Inserir a(s) linha(s) copiada(s) abaixo (2)** → as 2 ficam logo
   abaixo, pela ordem copiada. **Inserir linha vazia abaixo** idem. **Eliminar linha(s)
   acrescentada(s)** tira-as. O PDF das ferragens mostra-as no mesmo sítio.
7. **As minhas listas de ferragens** (Ferragens › botão direito › «Inserir das minhas listas…»):
   - Colunas novas: Cor, Comp, Larg, Esp, Material, Fornecedor, Ref Fornecedor, Preço €, Endereço
     web, Origem (botão direito no título esconde/mostra).
   - Lista «Iluminação» › **Procurar no PHC…** › escrever «transf» › Enter › escolher um
     transformador › Acrescentar: a linha entra com a Ref PHC a cinzento (não se edita), Origem
     PHC, fornecedor e medidas do PHC. Duplo clique na Descrição e escrever «Transformador LED
     60 W»: fica.
   - **Das listas dos colegas…**: aparecem os utilizadores com listas (ex.: Pedro › Iluminação ›
     linhas); marcar 2 linhas (ou a lista toda) › Copiar as marcadas: entram na sua lista com
     Origem «Lista de Pedro › …». A lista do colega não muda.
   - Marcar as linhas e **Pôr as marcadas na obra**: na obra entram Ref, descrição, Qt, UN, cor,
     fornecedor, ref fornecedor, preço e medidas (Comp x Larg x Esp); Material e Endereço web
     ficam só na sua lista.
   - Botão direito numa linha com endereço web › **Abrir o endereço web**.
8. **As minhas listas: acertos (01-12, depois do 1.º teste do Paulo).** A janela abre quase do
   tamanho do ecrã. Botões com ícone e nomes novos: **Renomear…**, **Remover** (lista),
   **Inserir linha**, **Remover linha**; passar o rato por cima de cada um mostra o que faz.
   Arrastar a divisória à direita do título **Descrição** para a alargar; fechar com «Só gravar
   as listas» e voltar a abrir: a largura fica como a deixou (o mesmo para as outras colunas).

### Lista de Material Integrada: 11.ª ronda — separador «Custo da obra» (2026-12-01)

Estudo e mockup aprovados pelo Paulo (LE_CLAUDE › 03 › 01, `CUSTEIO_OBRA_*_20261201`). Doc 39,
secção 10 (11.ª ronda). Produção › obra **1885_02** › botão **Lista Material Integrada** › separador
**Custo da obra** (o último antes do Histórico). Na linha das fases, «Custo da obra» abre-o.

1. **Abrir.** Em cima 5 cartões: Custo materiais, Mão de obra e extras, Custo total («21 sem preço ·
   26 a confirmar»), Preço sugerido (castanho claro) e **Preço do orçamento 35.449,99 €** com
   «⚠ Orçamento partilhado com 26.1885_01_01_JF_VIVA…» (o 261023 v01 é das duas obras). À esquerda o
   **Resumo por categoria** (9 categorias, Total, Coeficiente 10 %, PREÇO SUGERIDO); à direita o
   **Mini painel** com 4 gráficos. Em baixo, as linhas por categoria (Placas aberta).
2. **Placas.** A 1885_02 ainda não tem plano no Cut-Rite: «Sem plano no Cut-Rite: 177,82 m² das
   peças + 20 %». Linho Cancun 19 mm a 8,01 €/m² (Matérias-Primas, PLC0035); 4 materiais a rosa
   «Sem preço» (B3822 10/16 mm, L166, Tampo PostForming).
   **Obra com plano** (ex.: 1958_01, depois de abrir a Lista Integrada dela): a Conta diz «Cut-Rite:
   4 placas 14,92 m² + 2 restos 1,64 m²» e a Qt é 16,56 m² (igual ao «Resumo painéis» do Cut-Rite).
3. **Orlas.** Abrir Orlas: todas a ocre «Família (sugerido)»; passar o rato no Preço: «Sem Ref PHC
   com preço: ORL0003 «ORLA PVC 1.0 BRANCO/CINZA/LINHO» (11,50 €/m² × fita 22 mm)…». PVC_1.0_H1714 22
   = 0,440 €/ml (madeiras, 20 €/m²).
4. **Editar.** Placas › duplo clique na Qt do Linho Cancun 19 mm › escrever `100+20` › Enter: Qt 120,
   célula azul; o custo, o resumo, os cartões e os gráficos mudam logo. Rato na Qt: «Calculado:
   213,385». Botão direito › **Repor o calculado nesta linha**: volta a 213,39. Duplo clique no Preço
   de uma placa rosa › `9,5` › Enter: deixa de ser rosa, Origem «À mão». Desmarcar «Incluir» numa
   linha: fica riscada e sai do custo.
5. **Margens.** No Resumo, Placas › escrever 5 › Tab: «Com margem» das placas sobe 5 % e o Preço
   sugerido também. Coeficiente 10 → 15: idem. A roda do rato por cima não muda nada.
6. **Linha extra.** Botão **Linha extra**: aparece em Extras «Linha nova (escreva a descrição)» já
   em edição; escrever «Transporte», Qt 1, Preço 120 → Extras 120 € + 10 %. Botão direito › Remover
   esta linha extra.
7. **Tempos.** **Consultar tempos Streamlit**: em baixo «Tempos do Streamlit lidos: … h registadas».
   Produção: setores com horas registadas por máquina (€/h da máquina V3), setores sem registo com
   as horas estimadas a ocre; o gráfico «Horas por setor» mostra contadas vs estimadas. Preparação:
   «Desenho no iMos (CAD)» com o tempo medido pelo Martelo (ex.: 4,7 h) e o Caderno de Encargos na
   Conta, a 35 €/h (DESENHO).
8. **Tempo da lista.** Trabalhar 5 minutos na Lista Material Integrada (ex.: mudar notas) e carregar
   em **Reler Cut-Rite e fontes**: «Lista Material (Excel e Lista Integrada)» passa a ter esse tempo
   (o Martelo grava o tempo de minuto a minuto; com o rato parado mais de 5 minutos deixa de contar).
9. **Fixar e atualizar preços.** **Fixar preços**: em cima à direita «📌 Preços fixados a … por …».
   Mudar o preço de uma placa nas Matérias-Primas (base de testes) › voltar › **Atualizar preços…**:
   lista com Fixado/Hoje; Aplicar → passa a ser o de hoje.
10. **Gravar** a lista, fechar e abrir: margens, edições, extras, preços fixados e tempos ficam. O
    Histórico diz «Alterações gravadas: custo da obra».
11. **PDF A3** e **Excel**: na pasta Lista_Material_Integrada da obra, `Custo_Obra_<obra>.pdf` (A3
    deitado: cartões, resumo e mini painel lado a lado; depois todas as linhas) e `.xlsx` (folha
    Linhas com Custo = Incluir × Qt × Preço; folha Resumo com as margens a amarelo: mudar uma margem
    no Excel acerta o Preço sugerido). Exportar de novo: o anterior vai para `_ARQUIVO`.
12. **Só ver.** Abrir a lista noutro PC enquanto está aberta (ou «abrir só para ver»): o separador
    mostra tudo mas não deixa editar nem fixar.

#### Acertos depois do 1.º teste do Paulo (2026-12-01)

1. **Custo da obra › Ferragens:** coluna nova **Descrição PHC** a cinzento ao lado da Ref (ex.:
   FF00060 → «DOBRADICA BLUM RETA 107º…»); duplo clique não a deixa mudar. A coluna **Preço** mostra
   «2,59 €», «0,630 €» (abaixo de 1 € com 3 casas).
2. **Ferragens (separador):** a Cavilha/Batente a 0,012 € aparece «0,012 €» (antes «0,01 €»).
   Duplo clique no Preço de uma ferragem › escrever `9,5 €` › Enter: fica 9,50 € (antes ficava sem
   preço por causa do «€»). Escrever `0,143`: fica 0,143 € (antes arredondava a 0,1).
3. **Painel de detalhe da ferragem** (à direita): «Preço un.» e «Total» com um só «€».
4. **As minhas listas de ferragens:** a coluna «Preço €» mostra «12,50 €»; escrever `12,5 €` ou
   `12,5` fica 12,50 €. **Procurar no PHC…**: preços com «€» e 3 casas abaixo de 1 €.

### Lista de Material Integrada: 12.ª ronda — PDF por artigo a encher o A3, ferragens com «f» e cores, linha escolhida (2026-12-04, POR TESTAR)

Pedidos do Paulo depois de usar a lista na obra real 1947_01_26_JF_VIVA. Ver doc 39 §10 (12.ª ronda).

**Guião de teste** (Produção › obra › **Lista Material Integrada**)

1. **Por artigo › Pré-visualizar e quebras…**: na 1947_01_26 continuam 12 páginas. A página 4 (33 linhas) enche a
   folha, com o Artigo a 18, a QT./COMP/LARG a 16 (a QT. a negrito) e o resto a 12. A página 8 (64 linhas) tem as
   linhas mais juntas e a letra mais pequena, mas cabe toda e lê-se.
2. Tirar uma quebra e voltar a pôr: a altura das linhas ajusta-se às linhas de cada página.
3. **Exportar… › PDF — Listagem por artigo (A3 horizontal)**: sai igual à pré-visualização. O PDF anterior vai para `_ARQUIVO`.
4. **Ferragens** › numa Qt escrever `20+20` e Enter: fica `40` a amarelo, com um *f* no canto. Passar o rato:
   «Conta: =20+20». Duplo clique: volta a aparecer a conta. Escrever `50`: o *f* desaparece.
5. **Ferragens** › arrastar por várias células (ou Ctrl+clique) › botão direito › **Cor de preenchimento** ›
   Verde: só essas células ficam verdes. **Sem cor** tira; Ctrl+Z desfaz. **Gravar**, fechar e abrir: continuam lá.
6. **Ferragens** › Ctrl+C numa célula copia só essa célula. Para a linha toda: botão direito › **Copiar linha(s)
   inteira(s)**.
7. **Peças** › clicar numa célula qualquer: a linha toda fica num tom suave entre dois traços finos, e o amarelo
   das células editadas continua a ver-se. O mesmo nas Ferragens.

**Acertos depois do 1.º teste do Paulo (04-12)**

8. **Ferragens** › Qt: escrever `468+256`. Fica `724` com o *f*, e a coluna ao lado, **Qt: conta e iMos**, mostra
   `=468+256 · iMos: 468`. As Qt mudadas antes desta versão mostram só o valor do iMos: a conta não ficou gravada.
9. **Placas** › copiar a imagem da textura no browser › clicar na célula da coluna **Imagem** › Ctrl+V: a textura
   enche a célula, também se alargar a coluna. Botão direito › **Voltar à imagem do iMos / Matérias-Primas** desfaz.
10. Clicar numa célula em Revisor, Orlas, Placas, Lacagens, Por artigo, Avisos e Custo da obra: a linha fica no tom
    suave, como nas Peças.

**Desenho da peça nas Peças e aviso falso de CAM (04-12)**

11. **Peças** › à direita da tabela aparece o desenho da linha escolhida: em cima a imagem da CNC, com os furos e
    fresagens; em baixo o contorno no iMos. Descer com a seta: o desenho muda com a linha. `◀ ▶` mostra as outras
    máquinas; duplo clique abre a imagem em grande.
12. Botão **Desenho da peça** (em cima, à direita) ou o `✕`: oculta o desenho e a tabela ocupa a largura toda.
    Arrastar a divisória muda a largura. Fechar e abrir a lista: fica como estava.
13. Obra 1947_01_26_JF_VIVA › **Avisos**: o Teto e o Fundo do RP_N_04_RC (926.6 x 618) já não aparecem em «CAM», e o
    Revisor já não os dá como erro.

**Depois do teste de 05-12** (antes de testar: fechar o Martelo e abri-lo outra vez a partir da pasta principal; a
lista gravada às 10:23 ainda tinha o texto antigo do cut-out, sinal de que o Martelo aberto era o de antes):

14. **Ferragens**: já não há a coluna «Qt: conta e iMos». Passar o rato numa Qt editada: a dica diz a fórmula e o valor
    do iMos. Escolher a linha: o painel da direita mostra o mesmo, em mais detalhe.
15. Uma peça recortada por um cut-out (arestas com `PRF_CORTE_sem_CAM`): **Avisos** › «CAM» já não a mostra, e o
    Revisor também não.
16. Obra nova, 1.ª leitura do iMos, **sem** gerar o CAM da H600 no iMos. Esperado: caixa «CAM das máquinas» com
    «LE_H600: o CAM desta máquina não foi gerado (nenhuma peça).», e a mesma linha no **Revisor** (aviso). Gerar o CAM e
    «Atualizar do iMos»: a caixa já não aparece. Mexer no desenho, gravar e não gerar o CAM: «os programas são de …,
    antes da última gravação do desenho … Gere o CAM de novo.». A LE_BHT_500 e a STANDARD não contam.
17. **Revisor**, espessuras: material `…_19MM` com 20 mm no iMos → **info**; `AGL_FOLHEADO_CARVALHO_19MM` com 21.5 mm
    ou um HPL/sanduíche com 20.8 mm → **info**; 21 mm num melamínico ou 38 mm (colagem) → **aviso**, como antes.
18. **Enviar para o Cut-Rite** (numa cópia de teste): depois do envio aparece «Enviada para o Cut-Rite» com as fases
    até «Enviar Cut-Rite» marcadas, «Exportar» desmarcada, e sem o Custo nem «Fechar a lista». «Marcar como feitas»:
    ficam verdes na barra das fases e no Histórico. «Agora não»: nada muda.
19. **Obra arquivada**: em Produção, escolher uma obra no estado **Arquivado** com a Lista Integrada gravada e por
    fechar › **Lista Material Integrada**. Esperado: abre no separador «Custo da obra» e aparece «Obra arquivada:
    fechar o custo», com os tempos do Streamlit a chegar, quantos preços mudaram desde que foram fixados (PHC,
    WoodStore, Matérias-Primas), as linhas sem preço (materiais novos) e o custo de hoje contra o orçamento. Com
    preços mudados, «Ver os preços agora» abre a escolha dos preços. A fase «Custo da obra» passa a «em curso».
    Nada fica gravado sem «Gravar». Numa obra que não esteja arquivada, ou com a lista já fechada, nada disto aparece.
20. **Aviso diário** (dias úteis, a partir das 9h00, uma vez por dia; ~2 min depois de abrir o Martelo): com obras
    suas Arquivadas e com a lista por fechar aparece «Martelo — listas de obras arquivadas por fechar», que se
    apresenta e diz quais são. Botão «Entendido, vejo hoje». Sem nenhuma: não aparece nada. À noite o Martelo está
    fechado, por isso a procura faz-se de manhã.
21. **Ferramentas logo na 1.ª importação** (obra nova com gaveteiros, sem lista gravada): Produção › Lista Material
    Integrada. Logo depois de abrir aparece o **Corretor de rasgos de gaveta** (se houver rasgos a corrigir) e a seguir
    **Agrupar duplicados (gaveteiro)**. Corrigir os rasgos, ignorar um, e agrupar a «Gaveteiro Vista». Gravar.
22. Mudar o gaveteiro no iMos, gravar e **Atualizar do iMos**. Esperado: as janelas **não** voltam a abrir; a linha de
    estado diz «Repetido depois de ler o iMos: Corretor de rasgos: N rasgo(s) corrigido(s); Agrupar duplicados: N
    linha(s) juntas. Ctrl+Z desfaz.». O rasgo ignorado no passo 21 continua como estava. Fica no **Histórico**.
    Ctrl+Z devolve a lista como o iMos a trouxe. Uma ferramenta que ainda não foi usada continua a ser oferecida.

**Teste na obra 1885_01_26_JF_VIVA (05-12, à tarde):**

23. **Janela própria:** Produção › obra 1885 › Lista Material Integrada. A lista abre numa janela com botão próprio na
    barra de tarefas (minimizar/maximizar). Clicar no Martelo: dá para usar os menus com a lista aberta. Carregar outra
    vez em «Lista Material Integrada» na mesma obra: traz a janela que já está aberta (não abre outra). Fechar o
    Martelo com a lista aberta e alterada: pergunta «Quer gravar?»; «Cancelar» deixa tudo aberto.
24. **Filtro de uma coluna** (Peças › clicar no título «Material»): clicar no **nome** de um valor marca/desmarca; a linha
    escolhida fica castanha com letra branca (lê-se). Clicar no quadrado continua a funcionar.
25. **Peças › botão direito numa peça › «Procurar o material no Woodstore…»**, numa peça com
    `MDF_MR_MLM_BRANCO_B3022/MA_25MM` (gralha). Esperado: a procura vem vazia com a nota «B3022 não aparece no
    Woodstore» e a 1.ª sugestão é `MDF_MR_MLM_BRANCO_B3822/MA_25MM` (★ 88 %). «Só a mesma espessura» marcado.
    «Usar esta placa»: as 12 peças passam a B3822 (a amarelo, editadas), as Placas, Orlas e Revisor acompanham, e fica
    no Histórico. Com algumas linhas escolhidas antes: a opção «Só nas linhas escolhidas». Ctrl+Z desfaz.
    «Só consultar / Fechar» não muda nada.
26. **Placas › botão direito › «Escolher a placa no Woodstore…»**: a mesma janela; troca em todas as peças.
27. **Placas › Preço €/m²:** os materiais com preço nas Matérias-Primas mostram, por exemplo,
    «8,01 €/m² (PLC0035 — AGL MLM LINHO CANCUN 12G 19MM)», a mesma conta do Custo da obra. Os outros ficam «—».
28. **Atualizar do iMos com um material novo:** depois da atualização, o material novo aparece logo nas Placas com o
    código e a validação do Woodstore (antes ficava «não existe no Woodstore» até fechar e abrir a lista — era o caso
    do `B3822/MA_10MM` na 1885). O mesmo ao escrever à mão um material novo na coluna Material.

### Lista de Material Integrada: 13.ª ronda — setas nas ferragens, pastas nas minhas listas, PDF por artigo e PDF do armazém ao alto (2026-12-10, POR TESTAR)

Pedidos do Paulo de 10-12-2026. Ver doc 39 §10 (13.ª ronda). **Fechar e reabrir o Martelo antes de testar.**

**Guião de teste** (Produção › obra › **Lista Material Integrada**)

1. **Ferragens** › «Ver por: **Tipo**». Ao lado da caixa «mostrar removidas» há duas setas (▲ ▼). Clicar numa linha do
   grupo Ferragens e carregar em ▲: a linha sobe uma posição e continua escolhida. ▼ desce-a.
2. Escolher 2 ou 3 linhas seguidas (Shift+clique) e carregar em ▼: descem juntas. Com Ctrl+clique em linhas
   separadas, cada uma mexe uma posição.
3. Linha no topo do grupo + ▲: nada muda e a linha de estado diz «já está no topo do grupo». As linhas não saem do
   grupo delas (Ferragens, Perfis, Comprados, Extra).
4. Em «Ver por: Artigo» (ou Fornecedor / Jogo de uniões) as setas não mexem: a linha de estado pede «Ver por: Tipo».
5. **Ctrl+Z** desfaz o último movimento. Botão direito › **Mover para cima / Mover para baixo** faz o mesmo que as
   setas; **Voltar à ordem automática** esquece a ordem mudada à mão.
6. **Gravar**, fechar e abrir a lista: a ordem mantém-se. **PDF do armazém** e o Excel saem pela mesma ordem.
7. **+ Acrescentar › Das minhas listas…**: a coluna «Listas» é agora uma árvore. As listas que já tinha (ILUMINAÇÃO,
   ROUPEIROS) continuam lá, na raiz, com as mesmas linhas.
8. Escolher ROUPEIROS › **Subpasta…** › nome `Portas de correr` › OK: aparece dentro de ROUPEIROS e fica escolhida.
   Com ela escolhida, **Subpasta…** outra vez › `Calhas`: fica uma subpasta dentro da subpasta. **Inserir linha** e
   escrever uma descrição: a linha fica só nessa subpasta (ROUPEIROS continua com as linhas dela).
9. **Renomear…** em «Portas de correr» › `Portas correr`: muda o nome e a «Calhas» continua lá dentro.
10. Botão direito numa lista › **Mover para outra pasta…** › escolher o destino (ou «raiz»): a lista muda de sítio com
    tudo o que tem dentro. **Remover** numa pasta com subpastas: a pergunta diz quantas subpastas e linhas vão sair.
11. **Só gravar as listas**, fechar a janela e voltar a abrir: a árvore está igual. **Das listas dos colegas…** mostra
    as listas deles com o caminho (ex.: `ROUPEIROS/Portas correr`).
12. **Exportar… › PDF — Listagem por artigo (A3 horizontal)**: o **ID** sai a negrito e maior (16); as linhas alternam
    branco / cinzento claro; as colunas ID e Artigo mantêm a cor do artigo. Letras (Helvetica): ID 16 negrito ·
    a **Descrição sai sempre em MAIÚSCULAS** (só no PDF; na lista fica como está) · todas as outras colunas 12, sem negrito · títulos das colunas 12 a negrito. Numa página muito cheia descem todas um pouco.
13. **Ferragens › PDF do armazém**: sai em **A4 ao alto**, sem a coluna «UN». A Descrição parte em várias linhas
    quando é comprida. Quando a unidade não é «UN» (ex.: ml), aparece junto da Qt («2.50 ml»).

14. **As minhas listas** › marcar 2 linhas (caixa na Descrição) › botão direito › **Mover para outra lista… (2)** ›
    escolher a lista de destino (ex.: `ILUMINAÇÃO/TRANSFORMADORES`) › OK: as 2 linhas saem desta lista e aparecem no fim
    da outra, com as imagens. Sem nenhuma marcada, movem-se as linhas escolhidas com o rato (ou a linha onde clicou).
15. Todas as opções do botão direito (na tabela e na árvore das listas) têm ícone.

16. **Ferragens** › botão direito numa linha › **Inserir das minhas listas…** › marcar 2 linhas › «Pôr as marcadas na
    obra»: as 2 linhas ficam logo **abaixo da linha onde clicou**, pela ordem da lista (antes iam para o fim). O mesmo
    com **Inserir do catálogo (Matérias-Primas / PHC)…**. Pelo botão «+ Acrescentar» (sem linha) continuam a ir para o
    grupo Extra.
17. **Peças** › escolher 2 linhas › botão direito: a opção chama-se agora **Colagem das peças selecionadas…** (era
    «Colar as linhas escolhidas…»); a janela que abre tem o mesmo título. Faz o mesmo que fazia.

**Resultado esperado:** nada do que já existia muda (listas antigas, ordem automática das ferragens enquanto não se
usarem as setas). Amostras dos dois PDF feitas com dados de exemplo; falta ver com uma obra real.

### Lista de Material Integrada: 14.ª ronda — Cut-Rite pela lista aberta, Preparação, lista geral de ferragens, cortes agrupados e PDF (2026-12-15, TESTADO pelo Paulo; falta a lista geral em dois PCs e o Cut-Rite real)

Pedidos do Paulo de 15-12-2026, depois dos testes dos colegas. Ver doc 39 §10 (14.ª ronda). **Fechar e reabrir o
Martelo antes de testar.**

**Guião de teste**

1. **Cut-Rite pela lista aberta.** Produção › obra A (ex.: `1885_02_26_JF_VIVA`) › **Lista Material Integrada**.
   Com a janela aberta, voltar ao Martelo e escolher na tabela da Produção **outra obra** (B). Na janela da lista A ›
   **Enviar Cut-Rite**. Esperado: a janela de progresso e o plano criado no Cut-Rite têm o **nome do plano da obra A**
   (`1885_02_01_26_…`), com as peças da lista A. Antes saía com o nome da obra B.
2. **Preparação de Produção.** Na lista › **Exportar…** › marcar «PDF — Listagem por artigo», «PDF — Ferragens
   (armazém)», «PDF — Orlas» e «Etiqueta da palete» › Exportar. Depois Produção › a mesma obra › **Preparação de
   Produção**. Esperado: as 4 linhas (Lista Material, Ferragens, Etiqueta Palete, Resumo ML Orlas) ficam a verde e o
   detalhe mostra o ficheiro `LMI_<obra>_….pdf`. Numa obra feita pelo Excel antigo (`6_Lista_Material_…pdf`,
   `1_List_Ferragens_…pdf`…) continuam a verde como antes. Com os dois, vale o mais recente.
3. **Ícone.** Com a Lista Material Integrada aberta, ver a barra de tarefas do Windows: a janela tem o ícone do
   Martelo (antes era um ícone em branco).
4. **As minhas listas: Subir / Descer.** Ferragens › **+ Acrescentar › Das minhas listas…**. Por cima da tabela há
   agora uma barra com **▲ Subir**, **▼ Descer** e **Lista geral…**. Escolher uma linha › ▼: desce uma posição.
   Escolher 2 ou 3 linhas (Shift ou Ctrl) › ▲: sobem juntas e continuam escolhidas. Sem linha escolhida movem-se as
   marcadas (caixa na Descrição). No topo ou no fim: a linha de estado avisa e nada muda.
5. **Lista dos colegas: colunas.** «Das listas dos colegas…»: arrastar a divisória à direita do título **Lista /
   Descrição**: a coluna alarga logo (antes só mexia empurrando as da direita). A janela também maximiza.
6. **Importar dos colegas pergunta a pasta.** Marcar 2 linhas de um colega › «Copiar as marcadas». Esperado: pergunta
   «para que pasta ou subpasta das suas listas?», com a lista atual sugerida. Escolher outra (ou escrever uma nova,
   ex.: `COZINHA/Baldes`) › OK: as linhas ficam nessa pasta, que passa a estar escolhida.
7. **Lista geral.** Em «As minhas listas» › **Lista geral…** (ou Ferragens › **+ Acrescentar › Da lista geral (de
   todos)…**, ou botão direito numa ferragem › **Inserir da lista geral (de todos)…**). Na 1.ª vez está vazia.
   **Nova…** › `BALDES` › **Inserir linha** e preencher 2 linhas (ou «Procurar no PHC…», ou «Das listas dos colegas…»,
   que aqui também mostra «(as minhas listas)» para encher a geral a partir das suas) › **Gravar a lista geral**.
8. Na lista geral, marcar 1 linha › **Importar para a minha lista…** › escolher a pasta › OK: a linha aparece nas
   suas listas, nessa pasta, com a origem «Lista geral › BALDES». Marcar outra › **Pôr as marcadas na obra**: aparece
   a verde nas ferragens da obra (abaixo da linha onde clicou, se entrou pelo botão direito; senão no grupo Extra).
9. **Dois ao mesmo tempo.** Com a lista geral aberta num PC, abri-la noutro PC (outro utilizador). Esperado: no 2.º
   abre «só para ver»: a linha de estado diz quem a está a editar, os botões de mudar e «Gravar a lista geral» ficam
   apagados, mas **importar** funciona. Fechar no 1.º e voltar a abrir no 2.º: já deixa mudar.
10. Mudar algo na lista geral e **Fechar** sem gravar: pergunta «Gravar agora, para todos os colegas?».
11. **Agrupar cortes de perfis.** Ferragens › «Ver por: Tipo» › grupo Perfis & Calhas › abrir um perfil com vários
    cortes (ex.: Rodapé PVC H120 com 1310, 2 × 543 e 520). Escolher 2 ou mais linhas de corte (Ctrl+clique) › botão
    **Agrupar cortes** (à direita das setas ▲ ▼) ou botão direito › «Agrupar os cortes escolhidos». Esperado: fica uma
    linha «⊞ Agrupado (N cortes num só)» com o comprimento total = soma de comprimento × Qt (543 com Qt 2 conta 1086)
    e, por baixo dela, os cortes que a formam.
12. Duplo clique no corte agrupado (ou botão direito › «Mudar o comprimento…») › escrever `1620`: o total passa a 1620
    e fica a amarelo. Duplo clique num corte solto ou num corte de dentro do grupo › outro valor: muda esse corte (e o
    total do grupo, se não foi mudado à mão). Campo vazio = volta ao valor do iMos / à soma. Os metros (Qt) do perfil
    acompanham. Botão direito › «Desagrupar» desfaz o grupo. Ctrl+Z desfaz cada passo.
13. **Ferragens › PDF do armazém.** Esperado: títulos das colunas em **MAIÚSCULAS e negrito**; letra das linhas um
    ponto acima (8); linhas alternadas branco / cinzento; na **QT só o número** (sem «ml»); as duas últimas colunas
    chamam-se **ENC** e **ENVIA** e são estreitas. Na folha dos perfis o corte agrupado sai numa linha só: em COMP
    (MM) o total e, por baixo, a conta (ex.: `1606` / `= 2×543 + 520`), Qt 1.
14. **Orlas › arrumar colunas.** No separador Orlas, arrastar o título de uma coluna para outro sítio (nas duas
    tabelas). Fechar e abrir a lista: a ordem mantém-se. Botão direito no título › **Repor a ordem das colunas**.
15. **Exportar… › PDF — Orlas.** Esperado, sempre por esta ordem (qualquer que seja a do ecrã): MATERIAIS | ORLA |
    LARG X ESP | REF PHC | ML | STOCK / ENC. | NOTAS. Sem a coluna Origem nem a «Descrição da orla (PHC)», mesmo
    que estejam à vista na lista. Títulos em maiúsculas e negrito, letra um ponto acima, linhas mais altas.
16. **Exportar… › PDF — Listagem por artigo.** Títulos em maiúsculas; letra um ponto acima (13; ID 17).

**Resultado esperado:** o resto fica igual. Falta ver a lista geral em dois PCs ao mesmo tempo.

**1.º teste do Paulo (15-12-2026, obra 1658_03):** agrupar cortes e mudar o comprimento ficaram OK. Pediu retoques,
feitos no mesmo dia (fechar e reabrir o Martelo):

17. **Exportar… › PDF — Orlas.** Já não sai a «Descrição da orla (PHC)» e as linhas ficam mais altas.
18. **PDF — Ferragens (armazém).** Nenhuma linha fica baixinha: uma ferragem sem imagem (ex.: «INTERRUPTOR ON/OFF
    S11 BRANCO») tem a mesma altura mínima (10 mm) das outras.
19. **Separador Ferragens.** O texto do botão **Agrupar cortes** está a preto.
20. **Coluna Imagem.** Duplo clique num corte de um perfil, mudar o comprimento, OK. Esperado: a coluna Imagem
    continua larga, com as imagens à vista. Arrastá-la para muito estreita e mexer na lista: volta ao mínimo.
21. **Ícone.** Abrir a lista de uma obra e olhar para a barra de tarefas do Windows. Esperado: o ícone do Martelo
    (quadrado bege com o logótipo castanho), não o ícone genérico. Se continuar genérico, dizer se a janela principal
    do Martelo tem o ícone certo.

**2.º teste do Paulo (15-12-2026):** ícone na barra de tarefas **OK**; PDF das orlas **OK**. A linha do interruptor
continuava baixa no PDF das ferragens: tinha uma imagem larga e baixa, e a altura mínima só valia para as linhas
sem imagem. Corrigido:

22. **PDF — Ferragens (armazém)** numa obra com ferragens de imagem baixa (ex.: 1658_03, «INTERRUPTOR ON/OFF S11
    BRANCO» e «CABO EXTENSOR PROLINE»). Esperado: todas as linhas com pelo menos 10 mm, a imagem ao centro.
23. **Separador Orlas › botão «PDF das orlas»** (em cima, à direita). Esperado: grava `LMI_<obra>_ORLAS.pdf` na
    pasta da obra e abre-o, igual ao de «Exportar…».

**3.º teste do Paulo (15-12-2026): «ficou ok».** Enviado para o GitHub no mesmo dia. Tema fechado por agora. Ficam
por ver, pelos colegas em obras reais: a lista geral de ferragens aberta em dois PCs ao mesmo tempo e o envio real
para o Cut-Rite a partir da lista (o Paulo vai avisá-los).

### Lista de Material Integrada: 15.ª ronda — «Env», Cortes/medidas no PDF, preço das placas pelo Woodstore/PHC e artigos com BOM 0 (2026-12-19, TESTADO pelo Paulo: ok; no GitHub; versão nova fica para depois)

Pedidos do Paulo de 19-12-2026 (obras `2069_01_26_STHINK` e `1910_01_26_LINHAS_DIREITAS`). Ver doc 39 §10 (15.ª
ronda). **Fechar e reabrir o Martelo antes de testar.**

**Guião de teste**

1. **«Env» no PDF.** Produção › obra `2069_01_26_STHINK` › **Lista Material Integrada** › separador **Ferragens** ›
   **PDF do armazém**. Esperado: as duas últimas colunas de todas as folhas chamam-se **ENC** e **ENV**, com a mesma
   largura (estreitas); já não aparece «ENVIA».
2. **Cortes / medidas das linhas à mão.** No mesmo PDF, folha **EXTRAS (inseridos à mão)**. Esperado: aparece a
   coluna **CORTES / MEDIDAS**, entre QT e ARTIGO, com «5 x 4.5» nas duas fitas LED FF01486 e «1800», «188 x 600 x
   38.5», «1000 x 21 x 21» nas outras, como no ecrã; as NOTAS (4600, 970) continuam na coluna NOTAS.
3. Numa obra sem nada escrito em «Cortes / medidas» nas ferragens nem nas extra: o PDF sai como antes (sem a coluna).
4. Separador **Ferragens** › numa ferragem do iMos, escrever algo na coluna **Cortes / medidas** (ex.: «cortar 1800»)
   › **PDF do armazém**. Esperado: a folha FERRAGENS ganha a coluna **CORTES / MEDIDAS** com esse texto.
5. **Preço das placas.** Obra `1910_01_26_LINHAS_DIREITAS` › **Custo da obra** › **Reler Cut-Rite e fontes**.
   Esperado: a placa `AGL_MLM_CARVALHO_SERRADO_M6054/NTL_30MM` deixa de estar «Sem preço»: vem das
   **Matérias-Primas** (PLC0047, encontrada pela descrição, que tem dois espaços antes de «30MM»). As outras três
   ficam como estavam.
6. **Placa só no PHC.** Numa obra com uma placa que não exista nas Matérias-Primas mas exista no Woodstore (código
   `FM…`): o preço vem do **PHC** (origem «PHC», chip azul), com a Ref `FM…` e a **Descrição PHC** ao lado. Se a placa
   do Woodstore for só «parecida», a origem é **«PHC (placa parecida)»** a amarelo e conta em «a confirmar».
7. Separador **Placas**: a coluna **Preço €/m² (interno)** mostra o mesmo preço; para as do PHC, «… €/m² (PHC: FM… —
   descrição)».
8. **Artigos com BOM 0.** No iMos IX, numa obra de teste, pôr um artigo com **Quantity in BOM = 0** e gravar. No
   Martelo › **Lista Material Integrada** (1.ª importação ou **Atualizar do iMos**). Esperado: pergunta «Artigos com
   quantidade 0 no iMos» com o nome do artigo, o número de peças com Qt 0 e quantas linhas de ferragens ficam de
   fora. **Não importar** (botão por defeito): as peças desse artigo não entram. **Importar com Qt 0**: entram com Qt 0
   (o Revisor avisa).
9. Fechar e abrir a mesma lista: **não volta a perguntar** (a resposta fica gravada). Só pergunta outra vez se
   aparecer outro artigo com BOM 0, ou se esse deixar de ter BOM 0 e voltar a ter.
10. As ferragens de um artigo com BOM 0 nunca entram (já era assim): no separador Ferragens não aparecem.

### Lista de Material Integrada: 16.ª ronda — Ferragens › «Trocar por equivalente…» (2026-12-19, TESTADO pelo Paulo: troca e imagem ok; no GitHub; tema fechado por agora; versão nova fica para depois)

Ideia do Paulo de 19-12-2026. Ver doc 39 §10 (16.ª ronda). **Fechar e reabrir o Martelo antes de testar.**

**Guião de teste**

1. Produção › obra `1885_02_26_JF_VIVA` › **Lista Material Integrada** › separador **Ferragens**.
2. Botão direito na linha `FF04035` «Canto Rodape_Aluminio_H120» › **Trocar por equivalente…**. Esperado: abre a
   janela «Trocar por equivalente» com a linha a trocar no topo, a pesquisa já com `canto%rodape%h120` e 6 artigos,
   do mais parecido para o menos (colunas Parecido, Origem, Ref PHC, Descrição, Cor, UN, Fornecedor, Preço). O
   `FF04035` aparece a cinzento com «(atual)».
3. Apagar `%h120` da pesquisa e carregar em **Enter**. Esperado: aparecem também os cantos H100 e H150, com
   percentagem mais baixa do que os H120.
4. Escrever `canto%rodape%preto` › Enter. Esperado: só os cantos pretos. Escrever `rodapé%canto` (com acento e
   pela ordem contrária): encontra os mesmos cantos que `canto%rodape`.
5. Voltar a `canto%rodape%h120`, escolher o **FF00283** «CANTO RODAPE PRETO H120» › **Trocar**. Esperado: na lista,
   no mesmo sítio, fica a linha `FF00283` a verde, cor PRETO, 2 UN, com o mesmo artigo; a `FF04035` desaparece. O
   título diz «1 trocada(s) por equivalente». Passar o rato na Descrição: «Trocada por … em …: estava FF04035 …».
   A linha nova **mantém a imagem** da antiga (mesmo que a cor da imagem não seja a do artigo novo).
6. Ligar **mostrar removidas**. Esperado: a `FF04035` aparece riscada, logo acima da nova.
7. Coluna **Preço un. (interno)** da linha nova: o preço é o do artigo novo (Matérias-Primas ou PHC), não o antigo.
8. **Ctrl+Z**. Esperado: volta a `FF04035` e a nova sai. Repetir a troca; depois botão direito na linha nova ›
   **Desfazer a troca (volta a linha original)**: o mesmo resultado.
9. Repetir a troca e abrir outra vez **Trocar por equivalente…** na mesma ferragem de outra obra (ou depois de
   desfazer). Esperado: o `FF00283` aparece no cimo, a negrito, com **★** (já foi escolhido antes). Vale para todos
   os colegas.
10. Linha `FF00017` «Corrediça Ext. Total Solft Close SILVER 450MM» › **Trocar por equivalente…**. Esperado: a
    pesquisa fica em `corredica%ext%total` (com todos os pedaços não havia nada, por causa do «Solft») e as
    corrediças aparecem ordenadas; ao escolher uma que no PHC é por PAR, aparece o aviso a laranja «No catálogo este
    artigo é por PAR e a linha está em UN: confirme a quantidade.»
11. Num **perfil** (ex.: rodapé PVC) › trocar por outro. Esperado: a linha nova fica nos Perfis, com os mesmos
    metros e os mesmos cortes.
12. **Gravar** e abrir o separador **Histórico**. Esperado: «Alterações gravadas: … ferragem trocada: FF04035
    «Canto Rodape_Aluminio_H120» → FF00283 «CANTO RODAPE PRETO H120»».
13. **PDF do armazém**: sai a linha nova (no sítio da antiga) e não sai a riscada.
14. Botão direito numa ferragem › **Inserir do catálogo (Matérias-Primas / PHC)…** › escrever `grelha%rodape%450`.
    Esperado: a pesquisa com `%` também funciona aqui.

**Por ver numa obra real:** depois de uma troca, mudar no iMos a quantidade dessa ferragem e fazer **Atualizar do
iMos**: a linha trocada mantém a quantidade antiga e fica com aviso a vermelho na Ref («troca: no iMos a quantidade
passou de 2 para 4»).

### Lista de Material Integrada: pesquisa multitexto na janela «Placas do Woodstore» (2026-12-20, TESTADO pelo Paulo: ok)

Pedido do Paulo de 20-12-2026: o campo de pesquisa da janela do Woodstore passa a aceitar vários pedaços separados
por `%`, como as outras pesquisas do Martelo (usa o mesmo `termo_tokens` da Biblioteca de módulos e o `normalizar`
do motor de pesquisa). Têm de existir todos, por qualquer ordem, no código, no decor ou na espessura; maiúsculas e
acentos não contam; o espaço continua a separar. **Fechar e reabrir o Martelo antes de testar.**

**Guião de teste**

1. Produção › obra `1885_02_26_JF_VIVA` › **Lista Material Integrada** › separador **Peças**.
2. Botão direito numa peça › **Procurar o material no Woodstore…**. Esperado: abre a janela «Placas do Woodstore»,
   com o código da cor já escrito na pesquisa (como antes).
3. Apagar a pesquisa e escrever `branco%19`. Esperado: só ficam as placas que têm «branco» **e** «19» (a ordem não
   interessa: `19%branco` dá o mesmo). A linha de estado por baixo diz «N de M placas do Woodstore».
4. Escrever `mdf%branco%b3822`. Esperado: só as placas com os três pedaços.
5. Escrever `cancun` (sem acento) ou `CANCUN`. Esperado: encontra o mesmo que com acento ou em minúsculas.
6. Escrever `branco%linho`. Esperado: nada (nenhuma placa tem as duas palavras).
7. Passar o rato por cima do campo de pesquisa. Esperado: a dica explica os pedaços separados por `%`.
8. Separador **Placas** › botão direito num material › **Escolher a placa no Woodstore…**. Esperado: é a mesma
   janela, com a mesma pesquisa.

### Lista de Material Integrada: sugestões ao escrever nas Notas das Peças (2026-12-20, TESTADO pelo Paulo: ok)

Pedido do Paulo de 20-12-2026 (opção A): como no Excel, ao escrever nas Notas aparece por baixo da célula a lista
das notas **já escritas nesta lista (nesta obra)**. Decisão dele: só a obra aberta; nada se grava à parte, não
passa para outras obras nem mistura notas de outros utilizadores. Ordem: primeiro as notas de peças do mesmo tipo
(1.ª palavra da Descrição: «Porta», «Portas Dir»… contam como «porta»), depois as que começam pelo que se escreveu,
depois as mais usadas. Notas quase iguais (maiúsculas, acentos, espaços a mais) aparecem uma só vez, na forma mais
escrita. A parte «Orla depois de colar: …» (escrita pelo Martelo) e as linhas eliminadas não entram.
**Fechar e reabrir o Martelo antes de testar.**

**Guião de teste**

1. Produção › obra `1885_02_26_JF_VIVA` › **Lista Material Integrada** › separador **Peças**.
2. Numa linha de **Porta**, escrever nas Notas `Lacar 1 face + pux tic-tac` e Enter.
3. Noutra linha de **Porta**, começar a escrever nas Notas `tic`. Esperado: abre por baixo da célula uma lista
   com «Lacar 1 face + pux tic-tac» (o texto escrito procura-se também a meio da nota).
4. Seta para baixo › Enter (ou Tab). Esperado: a célula fica com a nota completa e **continua aberta para
   alterar**; escrever ` 2x` e Enter. Esperado: grava «Lacar 1 face + pux tic-tac 2x».
5. Numa lateral escrever nas Notas `Lacar 2 faces` (2 ou 3 linhas). Depois, numa **Porta**, escrever `lac`.
   Esperado: «Lacar 1 face + pux tic-tac» aparece **antes** de «Lacar 2 faces» (é a nota das portas). Numa
   **lateral**, escrever `lac`: agora «Lacar 2 faces» vem primeiro.
6. Escrever `LACAR 1 FACE` numa peça e, noutra, `lac`. Esperado: a nota aparece uma só vez (maiúsculas não contam).
7. Escrever `Lac` e Enter **sem** usar a seta. Esperado: grava «Lac» (a lista não escolhe sozinha). Tab sem
   escolher passa à célula seguinte, como sempre. Esc fecha a lista.
8. Abrir outra obra e escrever `lac` nas Notas. Esperado: só aparecem as notas dessa obra.

### Lista de Material Integrada: Custo da obra pergunta «Pretende fixar os preços?» (2026-12-21, TESTADO pelo Paulo: ok)

Pedido do Paulo de 21-12-2026: os colegas esquecem-se de fixar os preços e, ao reabrir a lista, os preços mudam
sem saberem porquê. Com os preços **ainda não fixados**, ao **mudar de separador** ou **fechar a lista** (também
ao fechar o Martelo) aparece «Pretende fixar os preços?» (Sim / Não / Cancelar), se o utilizador:
- mudou algum campo no Custo da obra (descrição, Qt, preço, Incluir, margem, coeficiente, linha extra, repor,
  tempos do Streamlit), **ou**
- ficou **30 segundos seguidos** no separador a ver o que está proposto (uma passagem rápida não pergunta).

Decisões dele: **Sim** fixa (ao fechar, fixa **e grava logo**, sem o «Quer gravar?»); **Não** cala o aviso até
voltar a mexer num campo do Custo da obra; **Cancelar** fica no separador (ou não fecha). Nunca pergunta com os
preços já fixados, nem a quem só pode ver a lista. Código: `SeparadorCustoObra.deve_perguntar_fixar` /
`perguntar_fixar` (`app/ui/widgets/lista_material_custo.py`) e `_saiu_do_custo` / `_pode_fechar`
(`lista_material_integrada_dialog.py`). Testes: `tests/test_lista_material_custo_fixar_aviso.py`.
**Fechar e reabrir o Martelo antes de testar.** Usar uma obra **com os preços por fixar** (o selo ao lado dos
botões diz «Preços de hoje (ainda não fixados)»).

**Guião de teste**

1. Produção › escolher uma obra com lista › **Lista Material Integrada** › separador **Custo da obra**.
   Confirmar o selo «Preços de hoje (ainda não fixados)».
2. Clicar logo no separador **Peças** (menos de 30 s). Esperado: **não** pergunta nada.
3. Voltar ao **Custo da obra**, esperar **30 segundos** sem mexer e clicar em **Peças**. Esperado: aparece
   «Pretende fixar os preços?». Carregar em **Cancelar**. Esperado: continua no Custo da obra; selo igual.
4. Clicar em **Peças** outra vez › **Não**. Esperado: passa para Peças. Voltar ao Custo da obra, esperar 30 s e
   sair outra vez. Esperado: **não** volta a perguntar (o «Não» calou-o).
5. No Custo da obra, duplo clique no **Preço** de uma ferragem › escrever `9,99` › Enter. Sair logo para
   **Peças**. Esperado: pergunta (mexeu num campo). Carregar em **Sim**. Esperado: passa para Peças; ao voltar,
   o selo diz «📌 Preços fixados a 21-12-2026 hh:mm por …»; a linha de baixo pede para gravar.
6. Fechar a lista no **X** › «Quer gravar as alterações?» › **Não** (a lista volta como estava: por fixar).
7. Abrir a mesma lista › Custo da obra › esperar 30 s › fechar no **X**. Esperado: «Pretende fixar os preços?».
   **Cancelar**: a lista fica aberta. Fechar outra vez no X › **Sim**. Esperado: fecha **sem** perguntar
   «Quer gravar?». Reabrir: o selo diz «📌 Preços fixados…».
8. Com essa lista (já fixada) › Custo da obra › mudar um preço › mudar de separador e fechar. Esperado: **nunca**
   pergunta pelos preços (só o «Quer gravar?» de sempre).
9. Noutra obra por fixar › Custo da obra › esperar 30 s › fechar o **Martelo** inteiro (X da janela principal).
   Esperado: aparece «Pretende fixar os preços?»; **Cancelar** não fecha o Martelo.

### Cópias de segurança às 21:30, com tudo o que é preciso para repor o Martelo (2026-12-03)

Além da base `martelo_v3`, vão para `\\SERVER_LE\Backup\Backup_Martelo_V3` os catálogos, o Martelo V2, o
código, os ficheiros do Martelo (com o `.env`), a configuração das ferragens do iMos e o último
instalador. Guardam-se 14 dias. Como repor:
`docs/40_repor_o_martelo_num_pc_novo.md`.

**Guião de teste**

1. No dia seguinte, abrir `\\SERVER_LE\Backup\Backup_Martelo_V3\ultima_copia.txt`: diz a data da véspera,
   21:30, e «OK» sem «COM AVISOS».
2. Na mesma pasta há três `.sql.gz` com essa data (`martelo_v3`, `martelo_catalogos`, `orcamentos_v2`).
3. `Codigo` e `Memoria_Claude` têm um ficheiro com essa data; `Ficheiros` tem dois.
4. `Instalador` tem só o instalador da última versão.
5. Trocar a password da conta das cópias: correr `scripts\trocar_password_copias.py` e escrever a password do
   root do MySQL. Resultado: «Feito: a password antiga deixou de servir e a nova está no .env».

### Orçamentos: janela «Montar por passos», primeira versão (2026-12-03, POR TESTAR)

Botão novo na lista de itens do orçamento. Monta roupeiros de abrir a partir do desenho do cliente, com 3D e
o preço do custeio a cada passo, e cria itens normais. O método atual não mudou.

- O preço é o do custeio do Martelo: o item é montado numa transação que se desfaz sempre. Só «Criar no
  Martelo» grava.
- O que está a meio fica guardado neste PC (`%LOCALAPPDATA%\Martelo_Orcamentos_V3\passos`). A pasta do
  orçamento é só lida.
- Código: `orcamento_passos_service.py` (monta), `orcamento_passos_dados_service.py` (lê),
  `orcamento_passos_dialog.py` (janela), `app/ui/assets/passos` (ecrã).
- **Instalador:** a janela usa o navegador interno do Qt, que o instalador ainda não levava (cerca de 300 MB
  antes de comprimir). Confirmar na próxima versão que a janela abre no programa instalado.
- **Fica para depois:** módulos empilhados e com nicho, cantos, portas de correr, imagem 3D na lista de itens,
  leitura do desenho por IA.

**Guião de teste** (base de desenvolvimento, orçamento 260002, versão 05)

1. Orçamentos › abrir `260002_05` › Itens › **Montar por passos**. Abre uma janela com o desenho à esquerda.
   As setas `‹ ›` mudam de página; a roda do rato aproxima.
2. **Juntar roupeiro** › Altura `2580`, Largura `1900`, Prof. `600`, Qt. `1` › **Começar a montar**. Aparece o
   roupeiro em 3D e, passado cerca de um segundo, o preço.
3. **Está certo, seguinte** › em «Direita» escolher **Lateral à vista**. O preço sobe e aparece a diferença.
4. **Está certo, seguinte** › Módulo 1: Largura LM `800`. O módulo 2 passa a 1100 no 3D.
5. **Está certo, seguinte** (Interior) › carregar em `+` numa prateleira; **Juntar da biblioteca** › FERRAGENS ›
   ROUPEIROS › escolher uma peça; **Juntar das Matérias-Primas** › escrever `calcas` › escolher. Cada uma aparece
   na lista, com `×` para a tirar, e o preço muda.
6. **Está certo, seguinte** (Portas) › Puxador › **Mudar** › escolher outro com «todo este artigo». Muda no 3D.
   **Abrir portas** mostra dobradiças e interior.
7. Separador **Linhas de custeio** › clicar numa linha: a peça acende no 3D. Mudar a Qt. e tirar uma linha com
   `×`; **Repor 1 tirada** volta a pô-la.
8. Voltar a **Montar por passos** › **Está certo, seguinte** › ler o texto da folha › **Está pronto**.
9. No Resumo, **Criar 1 item no Martelo** › **Ver os itens**. O item novo está na lista com a mesma medida,
   descrição e preço. Abrir **Custeio do Item**: tem as linhas todas e pode ser alterado.
10. Fechar a janela a meio de outro roupeiro e voltar a abrir: está tudo como ficou.

O módulo de iluminação LED e os módulos mais recentes só existem na base real.

### Orçamentos: «Montar por passos», segunda ronda (2026-12-03, POR TESTAR)

Depois do primeiro teste do Paulo:

- **Vai e volta:** os itens que já existem abrem nos passos como estão no custeio. O que foi mudado à mão
  fica assinalado e não se perde. Se alguém mudar o item entretanto, a janela recusa gravar e avisa.
- **Materiais do orçamento:** ecrã próprio para ver e mudar o ValueSet do orçamento, ou trazer um modelo.
  Nada se apaga: as outras opções continuam na lista.
- **Ferragens no 3D:** dobradiças, puxadores, pés, suportes e varões desenhados na quantidade do custeio.
- **Nichos, módulos empilhados e módulos iguais** já se montam.
- **Leitura do desenho por IA:** propõe medidas, módulos e materiais. Só saem as imagens das páginas
  escolhidas. Precisa do componente `anthropic` (`pip install anthropic`) e da chave de cada pessoa, que fica
  no Gestor de Credenciais do Windows. Testada só com uma resposta simulada.
- **Instalador:** além do navegador interno do Qt, deve levar o `anthropic`. Confirmar na próxima versão.

**Guião de teste** (num orçamento com um item de roupeiro, de preferência uma cópia)

1. Orçamentos › abrir o orçamento › Itens › **Montar por passos**. Os itens que já existem aparecem em cima, com
   o preço igual ao da lista de itens.
2. Abrir um item. Diz «Este item já está no Martelo» e, se houver, quantas linhas foram mudadas à mão. Por
   baixo do 3D, «No custeio e no desenho» diz as ferragens: têm de ser as do custeio.
3. Passo **Interior** › mudar uma prateleira com `+` › **Gravar no item**. Fechar a janela e abrir o **Custeio
   do Item**: a quantidade está lá.
4. No custeio, mudar o material de uma linha à mão e gravar. Voltar a **Montar por passos** › separador **Linhas
   de custeio**: a linha tem a marca de mudada à mão e o material novo.
5. **Materiais do orçamento** › numa linha, **Mudar** › escolher outro › **Gravar no ValueSet do orçamento**.
   Fechar e abrir o ValueSet do orçamento: esse material é a primeira escolha.
6. Voltar ao item › **Materiais deste artigo** › **Usar os materiais do orçamento**. O preço muda; só fica
   gravado com **Gravar no item**. **Deixar como estava** deita a alteração fora.
7. **Pedido** › **Rodar** vira a página do desenho.
8. **Pedido** › **Ler o desenho com IA**. Sem o componente ou sem a chave, diz o que falta e o resto da janela
   continua a funcionar.

### Produção: «Lista Material_IMOS» passa a ler as peças do iMos; saem os ensaios das Funções (2026-12-03, POR TESTAR)

Pedido do Paulo, para a fase de transição: a lista faz-se por um de dois botões da barra, o Excel
(**Lista Material_IMOS**) ou a **Lista Material Integrada**.

- Em **Funções** já não há «Lista Material da base iMos (ensaio)» nem «Lista Material Integrada (ensaio)».
- **Lista Material_IMOS** faz o que fazia a primeira: lê as peças na base do iMos, sem o CSV exportado.
- O Excel fica na pasta principal da obra, `Lista_Material_<obra>.xlsm`: é o que o CUT-RITE e a Análise usam. Na
  subpasta `Lista_Base_iMos` ficam só o CSV que a macro lê e a comparação com o CSV do iMos.
- Se a base do iMos não der as peças, o Martelo pergunta se se cria o Excel pelo método antigo (CSV do iMos).
- Os ficheiros das subpastas antigas `Ensaio_Lista_Base_iMos` ficam onde estão.

**Guião de teste** (fechar e reabrir o Martelo antes)

1. Produção › escolher a obra `1885_02_26_JF_VIVA` › **Funções**. As duas opções «(ensaio)» já não aparecem.
2. **Lista Material_IMOS**. Se a obra já tiver lista, pergunta se abre a existente ou cria nova; a anterior fica
   guardada na mesma pasta, com a data no nome.
3. Passo 1 de 4: aparece o número de linhas e peças › **Sim**. O Excel abre e importa as peças.
4. Passo 2 › **Sim** (AUTOMATION). Passo 3 › **Sim** (listas de ferragens). Passo 4: aviso, e o Excel abre.
5. Abrir a pasta da obra: `Lista_Material_1885_02_26_JF_VIVA.xlsm` está na pasta principal. Fazer um PDF pelos
   botões do Excel e confirmar que fica na mesma pasta.
6. **CUT-RITE** › **Enviar CUT-RITE**: usa este Excel. Numa obra com frente de gaveta em U, a linha
   `Frente Gaveta |U|` vai sem material: confirmar que o Cut-Rite a aceita e não a corta.
7. **Lista Material Integrada** (botão verde): abre como antes.

### Produção: mensagens compridas com os botões à vista e exportações da Lista Integrada na pasta da obra (2026-12-03, POR TESTAR)

O Paulo testou a «Lista Material_IMOS» na 1885_02: lista e PDFs certos.

- **Mensagens compridas** (em todo o Martelo): quando o texto não cabe no ecrã, a mensagem abre na horizontal, com
  barra para correr o texto, e os botões ficam sempre à vista. No passo 1 de 4 da Lista Material aparecem só as
  6 primeiras diferenças; a lista completa está no ficheiro da comparação, em `Lista_Base_iMos`.
- **Lista Material Integrada:** os PDF e o Excel exportados vão para a pasta principal da obra. O Excel chama-se
  `LMI_<obra>_LISTA_MATERIAL.xlsx`, para o CUT-RITE não o trocar pelo da Lista Material_IMOS. As versões
  anteriores vão para `Lista_Material_Integrada\_ARQUIVO`.
- O **Custo da obra** (PDF e Excel) continua na subpasta `Lista_Material_Integrada`: o «Imprimir» traz todos os PDF da
  pasta principal já marcados, e os custos iam para a fábrica.

**Guião de teste** (fechar e reabrir o Martelo antes)

1. Produção › obra `_319_01_26_CRW` › **Lista Material_IMOS**. Se já houver lista, escolher «Criar nova»: a anterior
   fica guardada. No passo 1 de 4 vê-se «… e mais 33» e os botões **Yes** e **No**. Responder **No**: nada muda.
2. Obra `1885_02_26_JF_VIVA` › **Lista Material Integrada** › **Exportar…** › marcar um PDF e o Excel › **Exportar**.
   Abre a pasta principal da obra, com os ficheiros `LMI_1885_02_26_JF_VIVA_…`.
3. **Funções** › **Imprimir**: esses PDF aparecem na lista, já marcados. Desmarcar os que não são para imprimir.

### Orçamentos: ler o desenho neste computador, sem chave (2026-12-04, POR TESTAR)

Em «Montar por passos», o botão **Ler o desenho com IA** tem duas opções: **Neste computador (Ollama)** e
**Claude (chave API)**. Na primeira, o desenho não sai do PC. Precisa do Ollama com um modelo que leia imagens
(testado com o `qwen3.5:9b-q4_K_M`).

Medido em 7 pedidos (19 roupeiros): 20 a 60 segundos por página; altura certa em 17, largura em 16 e
profundidade em 16. Lê bem os materiais. Não lê o interior, nem conta bem as portas: os módulos são os que o
Martelo sugere pela largura. Dos lados, o que não percebe fica assinalado para confirmar.

**Guião de teste**

1. Orçamentos › abrir um orçamento com o desenho do cliente na pasta › Itens › **Montar por passos** › **Pedido**.
2. **Ler o desenho com IA** › **Neste computador (Ollama)** › deixar marcada só uma página › **Ler páginas**.
3. **Fechar** a caixa e continuar a trabalhar. A linha de baixo diz em que roupeiro vai. Quando acabar, a
   proposta abre sozinha.
4. Confirmar as medidas com o desenho. Os roupeiros que já existem vêm desmarcados. **Usar o que escolhi**: os
   novos aparecem na lista. Nada fica gravado no orçamento.
5. Abrir um deles: em azul está o que falta confirmar. **Já confirmei** esconde o aviso.
6. Ler outra vez e fechar a janela a meio: fecha sem esperar.
7. Escolher **Claude (chave API)** sem chave: diz o que falta.

**Correções depois do 1.º teste do Paulo (261168_01, 04-12)**

A leitura acabou bem, mas a imagem da janela ficou parada em «A ler…». Não se conseguiu repetir o bloqueio; a
janela passa a redesenhar-se quando a leitura acaba. Confirmar:

1. 261168_01 › **Montar por passos** › **Ler o desenho com IA** › **Ler páginas**: o botão conta o tempo. Com o
   modelo frio e a placa gráfica ocupada pelo iX CAD, pode demorar perto de 3 minutos.
2. Passar para outro programa enquanto lê e voltar no fim: a proposta «O que a IA leu» está à vista.
3. O orçamento não tem materiais: a proposta pede o modelo de ValueSet. **Usar este modelo** grava-o no orçamento
   e aparecem os materiais do desenho (lacado, linho, DTC).

### Orçamentos: «Configurar 3D» em janela própria e base do configurador (2026-12-09, POR TESTAR)

Pedido do Paulo (09-12). O botão «Montar por passos» passa a chamar-se **Configurar 3D**, com ícone próprio, e abre
numa **janela independente** (como a Lista Material Integrada): pode continuar a usar o Martelo com ela aberta. Há uma
janela por orçamento; carregar outra vez no botão traz a que já está aberta para a frente. A lista de itens atualiza-se
quando a janela grava alguma coisa e quando fecha. Ao sair do Martelo, as janelas fecham com ele.

Em «Materiais do orçamento», o modelo de ValueSet escolhe-se numa **tabela** (Código, Nome, Descrição, Observações,
Tipo), com os separadores **Utilizador** e **Global**, em vez da lista curta.

Por baixo (ainda sem ecrã novo), a base do configurador 3D:

- Fase A — `app/domain/configurador_zonas.py`: divisão linear e árvore de zonas.
- Fase B — `app/domain/configurador_traducao.py` e `zonas` no `orcamento_passos_service.py`: da configuração para o custeio.
- Fase C — tabela nova `orcamento_item_configuracoes` (migração `20261209_123`), modelo e `app/services/configurador_service.py`:
  guarda o desenho de cada item. **Sem a migração aplicada o Martelo funciona como sempre** (só não guarda o desenho).
  Na base real, a migração tem de ser aplicada pelo Paulo (precisa da conta root, por causa das permissões).

**Guião de teste**

1. Orçamentos › abrir um orçamento › Itens: o botão chama-se **Configurar 3D** e tem um cubo como ícone.
2. Carregar no botão: abre uma janela à parte, com o seu botão na barra de tarefas. Voltar ao Martelo e mudar de
   menu: a janela continua aberta.
3. Carregar outra vez em **Configurar 3D** no mesmo orçamento: não abre segunda janela, vem a primeira para a frente.
4. Na janela › **Materiais do orçamento**: à direita há a tabela dos modelos, com **Utilizador** e **Global**. O modelo
   mais usado com o cliente vem assinalado. **Usar** grava-o no ValueSet do orçamento.
5. Criar um item na janela (**Criar no Martelo**): a lista de itens do Martelo, por trás, atualiza-se sozinha.
6. Fechar o Martelo com a janela aberta: a janela fecha também.

### Orçamentos: «Configurador 3D novo (ensaio)» dentro da janela «Configurar 3D» — fase D, primeira parte (2026-12-09, POR TESTAR)

Pedido do Paulo (09-12): avançar para o ecrã 3D dentro do Martelo, para testar.

A janela «Configurar 3D» continua a abrir nos passos de sempre. No canto de baixo, à direita, há o botão
**Configurador 3D novo (ensaio) ›**, que passa para o ecrã novo: é o simulador (zonas, divisão linear, pegas, íman,
esconder, isolar, gavetas, LED…), agora ligado ao Martelo.

- A página está em `app/ui/assets/configurador/`. **É gerada**: a fonte é o simulador
  (`LE_CLAUDE\01_MARTELO\TEMAS\01_Orcamentos_Custeio\SIMULADOR_3D\`, script `construir_martelo.py`). Não editar no Martelo.
- `martelo.js` traduz o desenho de cada artigo para peças da **Biblioteca de peças** (pelo código da variante) dentro de
  zonas, e pede o preço ao custeio (`cfg_simular`) ou cria o item (`cfg_criar`). A página não faz contas de preço.
- O que não existe na Biblioteca (portas de correr, sapateira, recortes…) aparece como aviso «fora da biblioteca, falta
  orçamentar à mão». Nunca se inventa preço.
- O desenho a meio fica num rascunho neste computador, por orçamento. Ao criar, o desenho fica guardado com o item
  (tabela `orcamento_item_configuracoes`, se a migração `20261209_123` já estiver aplicada).
- `scripts/atualizar_base_real.py`: aplica as migrações pendentes na base real (pede a password do root no momento).

**Limites desta primeira parte**

- Só cria artigos novos. Reabrir no 3D um item já criado ainda não está feito.
- Os materiais são os do orçamento (ValueSet). Mudar o material no ecrã 3D ainda não passa para o Martelo.
- A fita LED só leva a calha; transformador, cabos e sensor juntam-se no custeio.
- A estimativa da barra de baixo é do simulador; o preço que vale é o do botão «Preço do Martelo».

**Guião de teste**

1. Orçamentos › abrir um orçamento **com ValueSet** (ex.: 261168_01) › Itens › **Configurar 3D**.
2. Canto de baixo, à direita › **Configurador 3D novo (ensaio) ›**. Em cima, ao centro, a barra escura diz o código do
   orçamento e quantas peças da Biblioteca conhece.
3. Aba **Biblioteca** › clicar em «Roupeiro 3 vãos»: aparece no 3D.
4. **Preço do Martelo**: abre um quadro com o artigo, o número de linhas e o preço do custeio. Nada fica gravado.
5. Mudar a largura do artigo (pega vermelha ou campo «Largura L») e pedir outra vez o preço: muda.
6. Juntar uma «Sapateira» a uma zona e pedir o preço: aparece o aviso «fora da biblioteca».
7. **Criar no Martelo**: o quadro diz «criado (item N)». Na lista de itens do Martelo, por trás, aparece o item novo.
   Abrir o **Custeio do Item**: há uma divisão «Corpo», as peças da estrutura e uma divisão por zona.
8. Carregar outra vez em **Criar no Martelo**: o artigo já criado não é criado segunda vez.
9. Fechar a janela e voltar a abrir no mesmo orçamento › ecrã novo: o desenho está lá como ficou.
10. **‹ Passos e materiais** volta ao ecrã dos passos (leitura do desenho com IA, materiais do orçamento).

### Orçamentos: configurador 3D com separadores de itens e «Começar a montar» a abri-lo (2026-12-09, POR TESTAR)

Pedido do Paulo (09-12): o configurador novo passa a ser o caminho normal; tem de mostrar os itens do orçamento e
deixar passar de um para o outro.

- **«Começar a montar»** (ecrã «Pedido») abre o configurador 3D novo. Os roupeiros da lista entram lá com as medidas
  (uma caixa por roupeiro: laterais, teto, fundo, costas e rodapé). Shift + clique ainda abre os passos antigos.
- **Separadores de itens**, na faixa escura por baixo do cabeçalho: «Todos», um por artigo e «+ Artigo».
  - «novo» = ainda não está no orçamento; «no Martelo» = já é um item (com o preço);
  - «sem desenho 3D» = item que já estava no orçamento e foi feito sem o configurador (abre um quadro que explica e
    deixa desenhá-lo de novo como artigo novo).
- Com um separador escolhido vê-se só esse artigo, o título diz **«A montar: R3 · item 3 de 7»** e os botões passam a
  «Preço de R3» e «Criar R3 no Martelo». Em «Todos» valem para todos.
- Os itens criados no configurador reabrem com o desenho guardado.

**Guião de teste**

1. Orçamentos › 261168_01 › Itens › **Configurar 3D**. No «Pedido», a lista dos roupeiros › **Começar a montar**.
2. Abre o configurador novo. Na faixa escura: «Todos», os roupeiros da lista (**novo**), os itens que já estão no
   orçamento (**sem desenho 3D**, com o preço) e «+ Artigo».
3. Clicar num roupeiro «novo»: vê-se só esse, com as medidas do «Pedido». O título diz «A montar: R1 · item 1 de N».
4. Pôr-lhe peças (aba Peças, ou um modelo da aba Biblioteca dentro de uma zona) › **Preço de R1**: o preço aparece no
   quadro e no separador.
5. Passar para o separador seguinte: muda o artigo no 3D e o título.
6. **Criar R1 no Martelo**: o separador passa a «no Martelo» e o item aparece na lista de itens do Martelo.
7. Clicar num «sem desenho 3D»: abre o quadro com as medidas e o preço do item.
8. «Todos»: vêem-se os artigos lado a lado; «Preço de todos» dá o total.
9. Fechar a janela e voltar a abrir: os separadores e os desenhos estão como ficaram.

### Orçamentos: configurador 3D — alterar um item criado, preço do Martelo na barra, materiais e modelos gravados (2026-12-09, POR TESTAR)

Pedidos do Paulo (09-12, ao testar o 261226_01).

- **Artigo novo começa vazio:** só o volume com as medidas. As divisões, as peças e os módulos vêm depois.
- **Alterar um item já criado:** com o separador de um item «no Martelo», o botão passa a **Atualizar RP_04 no Martelo**.
  O item é o mesmo; as linhas de custeio são refeitas a partir do desenho. Se o item foi mexido no custeio depois de o
  configurador o gravar, aparece um aviso e só substitui com **Substituir mesmo assim**.
- **Barra de baixo:** mostra o **preço do Martelo** do artigo que se está a montar, recalculado sozinho depois de cada
  alteração (a estimativa do desenho deixou de aparecer). Em «Todos» mostra a soma dos itens.
- **Materiais:** o desenho usa os materiais do orçamento (cores e espessuras). O que se mudar no «ValueSet do artigo»
  vai para o ValueSet do item no Martelo. Material mudado numa só peça ainda não passa (aparece um aviso).
- **Uniões:** por baixo da regra aparece a referência e a descrição da ferragem que está a ser considerada (a do ValueSet,
  ou a que o utilizador escolher).
- **Modelos gravados:** «Gravar na biblioteca» (painel do artigo) guarda o modelo num ficheiro deste computador
  (`%LOCALAPPDATA%\Martelo_Orcamentos_V3\passos\configurador_biblioteca.json`), comum a todos os orçamentos. Aparecem na aba
  **Biblioteca › Os meus módulos**.

**Guião de teste**

1. Orçamento de teste › **Configurar 3D** › **Abrir o configurador 3D ›** › **+ Artigo**: aparece só o volume (tracejado).
2. Painel da direita › ligar laterais, teto, fundo… ou **Caixa completa**. A barra de baixo diz «a calcular…» e depois o
   preço do Martelo.
3. Escolher o fundo › variante **FUNDO[2000]+PES**: em «Uniões», por baixo da regra dos pés, aparece a referência e a
   descrição do pé do ValueSet.
4. **Criar … no Martelo**. O separador passa a «no Martelo».
5. Mudar a largura do artigo: a barra mostra o preço novo e «(no orçamento: X € — por atualizar)».
6. **Atualizar … no Martelo**: o quadro diz «atualizado (item N)». No custeio do item, as linhas são as do desenho novo.
7. No custeio do Martelo, mudar a quantidade de uma linha desse item. Voltar ao configurador, mudar outra medida e
   **Atualizar**: aparece o aviso de que o item foi alterado no custeio. **Cancelar** não mexe; **Substituir mesmo assim** refaz.
8. Painel do artigo › **Gravar na biblioteca** › dar um nome. Fechar o Martelo todo, voltar a abrir, abrir o configurador
   noutro orçamento › aba **Biblioteca** › «Os meus módulos»: o modelo está lá.

### Orçamentos: configurador 3D — materiais pela linha do ValueSet, roupeiro sem portas, varão preto e números das zonas (2026-12-11, POR TESTAR)

Pedidos do Paulo (11-12, ao corrigir o 261173_01).

- **Material de cada peça = a linha dela no ValueSet, prioridade 1.** Cada peça da Biblioteca tem a sua chave
  (`chave_valueset_material`): uma «Lateral_Acabamento» segue `MATERIAL_LATERAL_ACABAMENTO`, um «Tampo_Acabamento»
  `MATERIAL_TAMPO_ACABAMENTO`, um teto `MATERIAL_TETOS`, etc. O 3D passa a mostrar esse material (cor e espessura), que é o
  mesmo que o custeio usa. Vale o ValueSet do **item**; se for igual, o do orçamento.
- **Painel da peça › «Material da peça»:** a primeira opção é `mat_default` (diz a linha e a prioridade 1); a seguir vêm as
  outras prioridades da mesma linha, «igual a» outra linha, e a procura nas Matérias-Primas. Nas **ferragens** (dobradiças,
  corrediças, varão, pés…) a lista também mostra as prioridades 2, 3… do ValueSet.
- **Lateral inserida à mão** (numa zona ou no artigo): nasce com a variante **Lateral [2011]**.
- **Roupeiro sem portas** (artigo sem portas nem gavetas exteriores): não há material de frentes. Remates verticais,
  rodapé, rodateto, lateral de acabamento e painéis de acabamento ficam com o material do caixote, no 3D e no custeio
  (vai como troca de material da peça). O utilizador pode escolher outro material na peça.
- **Varão preto:** num roupeiro sem portas com caixote que não é branco, o varão por defeito é o preto do ValueSet
  (a opção com «PRETO» no nome; hoje o `FER0092`), e os suportes laterais também. Aparece um aviso a explicar a regra, e o
  utilizador pode escolher outro varão na peça. «Branco» = a cor ou a descrição da placa tem «BRANC».
- **Números das zonas no 3D:** botão **N.º zonas** na barra por cima do desenho. Zonas 1, 2, 3…; subzonas «subzona/zona»
  (1/1, 2/1, 3/1). São só etiquetas, em tom suave: não mexem em peças, regras nem ferragens.
- De caminho: os suportes laterais do varão passam a usar a chave certa (`FERRAGEM_SUPORTE_LATERAL_VARAO`), por isso um
  suporte escolhido à mão passa agora para o custeio.

Código: `orcamento_passos_dados_service.py` (`chaves_material_das_pecas`, `opcoes_valueset`, `valueset_simples_do_item`),
`orcamento_passos_dialog.py` (`cfg_inicio`) e a página gerada em `app/ui/assets/configurador/` (fonte: simulador).
Testes: `tests/test_configurador_service.py` (3 novos) e a bateria `BATERIA_REGRAS_VALUESET_20261211_v1.py` do simulador
(46 verificações na página verdadeira, com o custeio em simulação).

**Guião de teste** (orçamento de testes 261226_02)

1. Orçamentos › abrir o 261226_02 › **Configurar 3D** › **Abrir o configurador 3D ›** › **+ Artigo** (2500 × 1000 × 600).
2. Painel da direita › ligar **Lateral esquerda**: na lista ao lado fica **Lateral [2011]**.
3. Ligar as outras peças da caixa e **Portas** (2). Clicar numa zona › «Peças de estrutura nesta zona» › ligar **Teto** e
   escolher a variante **Tampo_Acabamento [2222]**. Abrir a peça (›): em «Material da peça» lê-se
   `mat_default (ValueSet «tampo acabamento», prioridade 1) → …` com a placa dessa linha do ValueSet do orçamento.
4. Na mesma lista escolher outra placa (🔍 Matérias-Primas). **Preço de …**: no quadro, a linha `TAMPO_ACABAMENTO_2222`
   tem a placa escolhida. Voltar a `mat_default`: a linha volta à placa do ValueSet.
5. Clicar numa porta › «Ferragens» › Dobradiças: a lista mostra `mat_default (ValueSet, prioridade 1)` e as prioridades 2 e 3.
6. Desligar as **Portas**. Juntar **Remate vertical**, **Rodateto** e **Lateral de acabamento**: no 3D ficam com a cor do
   caixote; ao abrir a peça lê-se «regra: sem portas → material do caixote».
7. Com o caixote numa placa que não é branca, meter um **Varão** numa zona: fica o varão preto, e nos avisos (canto de cima
   do 3D) aparece «roupeiro sem portas e caixote que não é branco — pela regra o varão é o preto…». Abrir o varão ›
   Ferragens › escolher outro: o aviso desaparece e fica o escolhido.
8. Voltar a ligar as **Portas**: remate, rodateto e lateral de acabamento voltam ao material do ValueSet; o varão volta ao normal.
9. Dividir o artigo em 3 colunas e uma delas em 3 na horizontal: aparecem **1/1, 2/1, 3/1, 2, 3** em cinzento claro.
   Botão **N.º zonas** (barra por cima do 3D): esconde e volta a mostrar. O preço não muda.

### Orçamentos: configurador 3D — prateleira amovível a 1 mm da frente e pegas das arestas com cor e íman (2026-12-11, POR TESTAR)

Pedidos do Paulo (11-12, 2.ª mensagem do dia).

- **Prateleira amovível:** no desenho ficava recuada 20 mm da frente da zona; passa a ficar recuada só **1 mm**
  (`LARG = PM − 1`), também quando é ela que divide a zona. No custeio a prateleira continua a levar a medida da
  Biblioteca de peças (`LM × PM`); só as prateleiras dentro de um bloco, que vão com a medida desenhada, ficam 19 mm mais fundas.
- **Pegas das arestas** (os 4 círculos da peça escolhida): a pega que se arrasta, ou que já foi mexida, muda de cor:
  **verde** = com folga (dentro da zona); **amarelo** = ancorada (alinhada com o limite da zona ou do volume, ou a tocar
  noutra peça); **vermelho** = passa da zona ou entra noutra peça. Arestas por mexer continuam azuis.
- **Íman:** ao arrastar, a menos de 6 mm de outra peça ou do limite da zona a aresta encosta-se sozinha (amarelo).
  Com **Alt** não há íman e o passo é de 1 mm. A linha de ajuda por baixo do 3D diz a folga ou quanto passa, e de que peça.
- A cor antiga das pegas (verde = aumentada, laranja = recuada) deixou de existir.

Testes: `BATERIA_ARESTAS_20261211_v1.py` do simulador (28 simulações na página verdadeira).

**Guião de teste** (orçamento de testes 261226_02)

1. **Configurar 3D** › **+ Artigo** › ligar a caixa completa (sem portas, para ver melhor) › clicar na zona › **+ Prateleira**.
2. Olhar de lado: a prateleira chega quase à frente das laterais (1 mm), em vez de ficar 20 mm atrás.
3. Clicar na prateleira: aparecem 4 pegas azuis. Arrastar a pega da **direita** para a direita, devagar: fica **amarela** ao
   tocar na lateral (a linha de ajuda diz «ancorada: «Lateral»» e «(íman)»).
4. Com **Alt** carregado, continuar a arrastar para a direita: fica **vermelha** («passa N mm»). Arrastar para a esquerda,
   para dentro da zona: fica **verde** («folga de N mm»).
5. Largar a pega a 3 ou 4 mm da lateral sem Alt: salta para a lateral e fica amarela.
6. Pega da **frente**: puxar para fora da zona fica vermelha; alinhada com a frente da zona fica amarela.
7. Escolher o **teto** e puxar a pega da direita para dentro da lateral: vermelha; de volta ao sítio: encosta e volta a azul.

### Orçamentos: configurador 3D — medidas de um módulo dentro de uma zona (profundidade própria), rodapé a 75 mm e rodateto a 70 mm (2026-12-11, POR TESTAR)

Pedidos do Paulo (11-12, 3.ª mensagem do dia, ao corrigir o RP_01_ALL do 261173_01: a coluna da direita é menos funda).

- **Painel de um módulo que está dentro de uma zona › «Medidas desta zona»:** três campos.
  - **Altura A** e **Largura L**: mudam a divisão do artigo de fora (a zona vizinha fica com o resto). Ficam bloqueados
    quando a zona ocupa toda a altura (ou toda a largura) do artigo: aí a medida é a do artigo.
  - **Profund. P**: profundidade só deste módulo, menor do que a da zona (ex.: coluna de 400 num roupeiro de 580).
    Vazio = a profundidade da zona. Com profundidade própria aparece **«fica encostado»: Atrás (parede)** (por defeito)
    ou **À frente**, e o botão **Voltar à profundidade da zona**.
- No custeio, as peças desse módulo saem com a profundidade dele (laterais, teto, fundo, prateleiras mais estreitos).
- **Rodapé** novo nasce com **75 mm** de altura e **rodateto** com **70 mm** (antes 80 e 50). Os que já estão desenhados não mudam.
  O rodapé de PVC continua a 100.

Testes: `BATERIA_MEDIDAS_ZONA_20261211_v1.py` do simulador (18 verificações, com o custeio em simulação).

**Guião de teste** (orçamento de testes 261226_02)

1. **Configurar 3D** › **+ Artigo** 2500 × 2000 × 580 › no painel, «Dividir em colunas» **2** › meter um módulo da
   Biblioteca (roupeiro de 2 portas) em cada coluna.
2. Clicar no módulo da direita (modo **Artigo**, ou duas vezes em **Auto**): no painel aparece **Medidas desta zona**
   com Altura (bloqueada), Largura e Profund. P.
3. Escrever **400** em Profund. P: o módulo da direita fica menos fundo, encostado atrás; o da esquerda não muda. O preço
   em baixo desce.
4. Em «fica encostado» escolher **À frente**: o módulo avança e as portas ficam alinhadas com as do vizinho.
5. Escrever **700** em Largura L: a coluna da direita fica com 700 e a da esquerda com o resto.
6. Apagar o valor da profundidade (ou **Voltar à profundidade da zona**): volta a 580.
7. Painel do artigo › ligar **Rodapé (placa)** e **Rodateto**: nascem com 75 mm e 70 mm.

### Orçamentos: configurador 3D — descrição escrita à mão acompanha o desenho; grampas só no rodapé de PVC (2026-12-11, POR TESTAR)

Pedidos do Paulo (11-12, depois de gravar e validar os 4 roupeiros do 261173_01).

- **Descrição do item escrita à mão:** antes ficava parada («fica assim mesmo que o desenho mude»), e por isso o
  RP_01_ALL não ganhou as linhas do rodapé e do rodateto. Agora o título e as linhas que o utilizador mudou ficam, e o
  que mudar depois no desenho entra ou sai sozinho nas linhas em que ele não mexeu (rodapé, rodateto, puxador,
  dobradiças, gavetas, varões, remates…). Vai para o item ao **Criar** ou **Atualizar**. O desenho guarda a descrição
  automática do momento em que se escreveu (`descAuto`), que é a base da comparação; numa descrição antiga, sem base, só
  se juntam as linhas de assuntos que ela ainda não tem.
- **Grampas:** o **rodapé em placa** deixa de levar grampas no desenho; passam para o **rodapé de PVC**, que é quem as usa
  (no custeio já era assim: a peça «RODAPE_PVC/ALUM+GRAMPAS»).

Testes: `BATERIA_DESCRICAO_20261211_v1.py` do simulador (14 verificações).

**Guião de teste** (orçamento de testes 261226_02)

1. **Configurar 3D** › artigo com caixa e 2 portas › painel do artigo › **Descrição no orçamento**: mudar a linha do
   puxador para «- Puxador tic-tac» e o título. Por baixo passa a dizer «Escrita à mão: o título e as linhas que mudou ficam…».
2. Ligar **Rodapé (placa)** e **Rodateto**: na caixa aparecem «- Rodapé H75» e «- Rodateto H70», a seguir aos pés; o
   título e o puxador continuam como os escreveu.
3. Desligar o **Rodateto**: a linha sai. Meter um **Varão**: aparece «- 1 Varão».
4. **Criar … no Martelo**: no orçamento, a descrição do item é a da caixa.
5. Abrir o rodapé em placa › «Ferragens»: já não há grampas. Trocar para **Rodapé PVC**: tem o perfil e as grampas.

### Orçamentos › Relatórios: botão «Exportar Desenhos 3D» (2026-12-11, POR TESTAR)

Pedido do Paulo (11-12): dar ao cliente, ao lado do orçamento, as imagens 3D dos itens feitos no «Configurar 3D».
Ele validou primeiro um PDF de ensaio do 261173_01 e pediu: portas abertas quase transparentes (o que interessa é o
interior), câmara do lado que tem lateral de acabamento, sem logótipo, PDF à parte (nem todos os itens têm 3D).

- **Botão novo** na barra de exportações do «Relatório de Orçamento», a seguir ao Plano de Corte: **Exportar Desenhos 3D**.
- Gera `Desenhos_3D_<n.º>_<versão>.pdf` na pasta da versão: uma página A4 ao baixo por item, com duas imagens em
  perspetiva (**portas fechadas** e **portas abertas**), o código, o título, Altura × Largura × Profundidade e o número
  do item no orçamento. **Sem preços e sem logótipo.** Os itens sem desenho 3D ficam de fora; se nenhum tiver, avisa.
- As imagens saem do desenho **gravado no item** (não do rascunho de quem está a montar), tiradas por uma página do
  configurador que não se vê e que só pode ler: nada é gravado no orçamento. Demora cerca de 1 segundo por item.
- Não entra no «Exportar TUDO» (é opcional).

Código: `app/services/desenhos_3d_pdf_export.py` (PDF), `OrcamentoExportService.exportar_desenhos_3d`,
`app/ui/dialogs/desenhos_3d_captura.py` (página escondida, `PedidosSoLeitura`), botão em `orcamento_relatorios_page.py`,
e `fotos()` em `martelo.js` (fonte no simulador). Testes: `tests/test_desenhos_3d_pdf_export.py` e 2 em
`tests/test_configurador_service.py`.

**Guião de teste**

1. Orçamentos › abrir um orçamento com itens feitos no «Configurar 3D» (ex.: 261226_02) › separador **Relatórios** ›
   **Relatório de Orçamento**.
2. Carregar em **Exportar Desenhos 3D**: o cursor fica em espera, a linha de estado diz «Desenhos 3D: RP_… (1 de N)…» e
   no fim aparece «PDF dos desenhos 3D criado em: …».
3. **Abrir Pasta** › abrir `Desenhos_3D_<n.º>_<versão>.pdf`: uma página por item, portas fechadas à esquerda e abertas
   (transparentes, a ver-se o interior) à direita; sem preços.
4. Num orçamento só com itens feitos à mão: o botão diz que não há desenhos 3D para exportar.
5. Mudar um item no «Configurar 3D» sem carregar em «Atualizar … no Martelo» e exportar outra vez: o PDF mostra o que está
   gravado no orçamento, não o rascunho.

### Orçamentos: configurador 3D — puxador tic-tac desenhado dentro do móvel, atrás da porta (2026-12-11, POR TESTAR)

Pedido do Paulo (11-12): o tic-tac não se vê por fora; os outros puxadores continuam na frente da porta.

- **Puxador tic-tac** (`FER0105`, ou qualquer puxador com «TIC-TAC» / «PUSH» na descrição) numa porta de abrir: deixa de
  aparecer na frente da porta. Passa a ser desenhado **dentro do móvel**, atrás da porta, **do lado oposto às
  dobradiças**, e não roda com a porta. Um por porta (2 portas = 2 fechos).
- **Onde fica preso:** a altura de referência são os **1050 mm do chão** (ou o mais perto disso que a porta deixar).
  Se junto à aresta livre da porta houver uma peça ao alto (lateral, divisória), fica nela, a essa altura. Senão fica na
  peça deitada mais próxima dessa altura: por baixo de uma prateleira ou do teto, ou por cima do fundo.
- **Outros puxadores:** continuam desenhados na frente da porta, como antes.
- Só muda o desenho: o custeio continua com 1 puxador por porta. Gavetas não mudaram.

Testes: `BATERIA_TICTAC_20261211_v1.py` do simulador (25 verificações na página verdadeira).

**Guião de teste** (orçamento de testes 261226_02)

1. **Configurar 3D** › artigo com caixa e **2 portas** › clicar numa porta › «Ferragens» › Puxador › escolher o
   **FECHO TIC-TAC** (`FER0105`); aceitar mudar também na outra porta.
2. Com as portas **Fechadas**: a frente fica lisa, sem puxador.
3. Com as portas **Abertas** (ou «Sem portas»): vêem-se 2 fechos azuis ao meio, um de cada lado da junta das portas,
   no fundo do móvel (interior vazio).
4. Meter uma **prateleira** perto de 1 m de altura: os fechos passam para baixo dela.
5. Dividir o artigo em 2 colunas (divisória ao meio): os fechos passam para a divisória, a 1050 mm do chão, um de cada lado.
6. Artigo de **1 porta**: o fecho fica na lateral do lado oposto às dobradiças; trocar o lado das dobradiças e ele muda de lateral.
7. Trocar o puxador para o «J» fresado: os fechos desaparecem e o puxador volta a ver-se na frente das portas.

### Orçamentos: configurador 3D — guarnição em «L» (esquerda, direita, cima, baixo) (2026-12-11, POR TESTAR)

Pedido do Paulo (11-12): uma linha «Guarnição» nas «Peças do artigo», com as opções do grupo REMATES/GUARNICOES da
Biblioteca de peças, desenhada em «L», sempre à frente das outras peças, e com as regras de recuar / aumentar arestas.

- **4 linhas novas** na janela «Peças do artigo»: Guarnição esq., dir., de cima e de baixo. Cada uma tem a lista de
  variantes do grupo REMATES/GUARNICOES (as mesmas 11 peças da Biblioteca). Também aparecem nas peças de uma zona.
- **Por defeito é produzida:** «Guarnição Produzida [2222]» de 70 mm (a frente) + «Enchimento Guarnição [2000]» de
  75 mm (a aba que vai para trás, do lado de dentro, encostada ao móvel). São 2 peças no custeio, cada uma com a medida desenhada.
  A aba pode ser [2000], [0000] ou «Sem aba». A largura da frente e a da aba mudam-se no painel da peça.
- **Largura 0 = a do artigo:** numa zona a guarnição nasce assim (fica com a largura da zona); nas arestas ainda se
  pode recuar ou aumentar.
- **Desenho:** a frente fica à frente do volume (vê-se inteira de frente; as outras peças ficam atrás). Esquerda e
  direita vão de cima a baixo; as de cima e de baixo ficam entre elas. Não muda as medidas da caixa.
- **Guarnição Compra L:** é uma barra comprada à unidade. A regra escolhe a barra da mesma família das
  Matérias-Primas: 15 mm de espessura ao alto, 12 mm deitada, a mais curta que chegue e que tenha preço. Se o
  comprimento passar da barra, contam-se 2 unidades. No painel («Ferragens») pode trocar-se a barra ou a quantidade.
  Vai para o custeio como a peça «Guarnição Compra L», com a barra escolhida.
- **Roupeiro sem portas:** a guarnição fica no material do caixote (a regra dos remates). Um artigo só com a
  guarnição segue a linha «guarnições» do ValueSet.
- **Arestas:** as mesmas pegas e cores (verde, amarelo, vermelho) e o íman; a medida de corte segue as arestas.

Ficheiros: página gerada em `app/ui/assets/configurador/` (fonte: simulador, `catalogo_pecas.json`, `model.js`,
`app.js`, `martelo.js`). Sem alterações no Python nem na base de dados.
Testes: `BATERIA_GUARNICAO_20261211_v1.py` do simulador (8 casos na página verdadeira, com o custeio em simulação).

**Guião de teste** (orçamento de testes 261226_02)

1. Orçamentos › abrir o 261226_02 › **Configurar 3D** › **+ Artigo** (2400 × 1000 × 600) com caixa e 2 portas.
2. Painel do artigo › «Peças do artigo» › ligar **Guarnição esq.**: aparece uma régua de 70 mm à frente do móvel, de
   cima a baixo, com a aba para trás do lado do móvel (ver de cima: faz um «L»). Na lista ao lado está
   «Guarnição Produzida[2222]».
3. Ligar **Guarnição dir.**, **de cima** e **de baixo**: as de cima e de baixo ficam entre as duas verticais.
4. **Preço de …**: no detalhe aparecem 4 linhas «Guarnição Produzida» e 4 «Enchimento Guarnição», com as medidas do
   desenho (2400 × 70, 860 × 70, 2400 × 75, 860 × 75).
5. Clicar na guarnição esquerda › «Arestas» › **Direita = 30**: a frente passa a 100 mm e a pega fica verde.
   **Esquerda = 12**: passa do volume, pega vermelha. Repor arestas.
6. Na lista da guarnição esquerda escolher **Guarnição Compra L**: a régua fica mais fina (15 mm) e no painel, em
   «Ferragens», aparece a barra de 2500 × 70 × 15/25, 1 unidade. Na guarnição de cima escolher o mesmo: barra de
   2200 × 70 × 12/25, 1 unidade.
7. Mudar a largura do artigo para **3200**: a guarnição de cima passa a contar **2 unidades** da barra de 2500 (12 mm).
8. Artigo novo **2500 × 150 × 600**, sem mais nada › ligar **Guarnição esq.** › no painel, «Largura da frente» = **0**:
   a frente fica com 150 mm. **Gravar na biblioteca** com o nome «GUARNICAO_L»: fica disponível para os outros artigos.

### Orçamentos: configurador 3D — folgas por gaveta e material da caixa separado do da frente (2026-12-11, POR TESTAR)

Pedido do Paulo (11-12): só se podia mexer nas folgas do conjunto das gavetas; e o material da frente nem sempre é o
da caixa da gaveta.

- **Folgas por gaveta** (gavetas exteriores): ao clicar numa frente no 3D, as «Arestas» passam a ser só dessa gaveta.
  No painel há a escolha **«Só a gaveta N» / «Todas as gavetas»** (a 1 é a de baixo). As folgas do conjunto e as de
  cada gaveta somam-se. O painel diz que gavetas têm folgas próprias.
- **Para o custeio:** frentes com medidas diferentes vão em linhas separadas (uma por medida).
- **Material:** o painel da gaveta (exterior ou interior) tem agora três escolhas: **frente**, **caixa** (lados,
  traseira e frente intermédia) e **fundo**. Por defeito (`mat_default`) cada uma segue a sua linha do ValueSet:
  frentes de gaveta, lados de gaveta e fundo de gaveta, prioridade 1 (a do item, senão a do orçamento). Mudar a
  frente não mexe na caixa, e ao contrário.
- A folga lateral e a folga entre frentes (parâmetros) continuam a ser do conjunto.

Ficheiros: página gerada em `app/ui/assets/configurador/` (fonte: simulador, `model.js`, `app.js`, `martelo.js`).
Sem alterações no Python nem na base de dados.
Testes: `BATERIA_GAVETAS_FOLGAS_20261211_v1.py` do simulador (5 casos na página verdadeira, com o custeio em simulação).

**Guião de teste** (orçamento de testes 261226_02)

1. **Configurar 3D** › **+ Artigo** (2000 × 1000 × 600) com caixa › «Peças do artigo» › ligar **Gavetas exteriores** (3).
2. Clicar na frente da gaveta **do meio** no 3D. No painel, em «Arestas», aparece «Só a gaveta 2» escolhido.
   **Cima = −20**: só essa frente encolhe 20 mm em cima; as outras duas ficam iguais.
3. Escolher **«Todas as gavetas»** › **Direita = −3**: as três frentes recuam 3 mm à direita.
4. Clicar na gaveta **de cima** › «Só a gaveta 3» › **Baixo = 10**: só essa cresce 10 mm para baixo. O painel diz
   «Gavetas com folgas próprias: 2, 3».
5. **Preço de …**: no detalhe aparecem 3 linhas de gaveta, cada uma com a sua medida de frente.
6. No painel da gaveta há «Material da frente da gaveta», «Material da caixa da gaveta» e «Material do fundo da
   gaveta», cada um em `mat_default` com a sua linha do ValueSet. Em «Material da caixa» escolher outra placa: no 3D
   (gaveta aberta) os lados e a traseira mudam de cor e a frente não. No preço, as linhas dos lados e da traseira
   ficam com essa placa.
7. Em «Material da frente» escolher outra placa: a caixa não muda.
8. Numa zona, inserir uma **gaveta interior** e repetir o passo 6.

### Orçamentos: configurador 3D — subir ou descer o caixote e guarnições com a aba do lado do móvel (2026-12-11, POR TESTAR)

Pedido do Paulo (11-12), ao testar o 261170_01: com guarnição em baixo e em cima (em zonas de 70 mm) e módulos com pés,
o caixote subia a altura dos pés dentro da zona e não havia forma de o acertar; e os nomes das guarnições estavam trocados.

- **Fundo › «Subir (+) ou descer (−) o caixote»** (parâmetro novo, em mm): move o caixote todo (fundo, laterais, costas,
  interior e portas) em relação à altura dos pés ou do rodapé. Exemplo: módulo com pés por cima de uma zona com uma
  guarnição de 70 mm → **−70**: o caixote fica à altura dos pés a contar do chão e as laterais crescem 70 mm.
- **Guarnições:** a aba (enchimento) passa a ficar do lado de **dentro**, encostada ao móvel. Assim a «Guarnição esq.»
  é a do lado esquerdo e a «de baixo» é a de baixo. Os desenhos feitos antes (guarnições em zonas) trocam de nome
  sozinhos ao abrir e ficam iguais no ecrã.
- Só muda o desenho e as medidas das peças do caixote; no custeio as laterais de um módulo dentro de uma zona
  continuam a levar a altura da zona (já era assim).

Testes: `BATERIA_GUARNICAO_20261211_v1.py` do simulador (casos g9 e g10 novos).

**Guião de teste** (orçamento 261170_01, ou um igual no 261226_02)

1. **Configurar 3D** › abrir o RP_01. As guarnições estão iguais; no painel das zonas, a da esquerda chama-se agora
   «Guarnição esq.», a da direita «Guarnição dir.», a de baixo «Guarnição de baixo» e a de cima «Guarnição de cima».
2. Clicar no **fundo** do módulo da direita › «Parâmetros» › **Subir (+) ou descer (−) o caixote = −70**: o caixote
   desce até ficar tapado pela guarnição de baixo; as portas descem com ele.
3. Repetir no módulo da esquerda. Pôr **20**: o caixote sobe 20 mm. Pôr **0**: volta ao sítio dos pés.
4. **Preço de RP_01**: o preço não muda com este valor.

### Orçamentos: configurador 3D — puxador «J» fresado com comprimento e altura; linha dos remates na descrição (2026-12-11, TESTADO pelo Paulo: portas e gavetas)

Pedido do Paulo (11-12), ao validar o 261238_01: o puxador «J» é fresado na aresta da porta e o cliente pede o
comprimento e a altura (ex.: «até 120»); o preço é sempre o mesmo. E a descrição automática escrevia «Remates
Verticais (Parede)» por causa dos enchimentos do bloco de gavetas.

- **Puxador «J» fresado** (`FER0103`, ou qualquer puxador com «FRESADO» na descrição) numa porta de abrir: deixa de
  ser a barra preta na frente e passa a ser um **rasgo na aresta livre da porta** (lado oposto às dobradiças).
- No painel das portas aparece o grupo **«Puxador «J» fresado»** com 2 campos: **Comprimento (mm)** e **Altura a
  partir do chão (mm)**. Comprimento 0 = por defeito (200 mm, à altura dos puxadores: 1050 mm do chão). Altura 0 =
  o puxador começa na base da porta. O puxador cabe sempre na porta (numa porta alta suspensa fica em baixo).
- Botão **«Aplicar a todas as portas do roupeiro»**: copia as duas medidas para as portas de todos os módulos.
- **Descrição do item:** com comprimento definido, a linha do puxador leva as medidas, por exemplo
  «Puxador PUXADOR "J" FRESADO (1200 mm, desde a base da porta)» ou «(200 mm, a 1000 mm do chão)». Sem medidas, fica
  como antes.
- **Preço:** não muda (a mesma ferragem, 1 por porta). As medidas ficam guardadas no desenho do item.
- **Descrição, remates:** a linha «Remate(s) Vertical(is) (Parede)» conta só os remates de parede; os enchimentos de
  35 mm do bloco de gavetas (réguas sem orla, para a gaveta não bater na porta nem na dobradiça) continuam no preço e
  na lista do custeio, mas já não aparecem como remates.

Testes: `BATERIA_PUXADOR_J_20261211_v1.py` do simulador (19 verificações).

**Guião de teste** (orçamento 261238_01, ou um igual no 261226_02)

1. **Orçamentos** › abrir o 261238_01 › **Configurar 3D** › abrir o RP_01. Com as portas fechadas, cada porta tem um
   rasgo cinzento curto (200 mm) na aresta do lado do puxador, a meio da altura; já não há barras pretas.
2. Clicar numa porta do módulo da esquerda. No painel, grupo **«Puxador «J» fresado»**: **Comprimento = 1200**,
   **Altura a partir do chão = 0**. O rasgo dessas 2 portas passa a ir da base da porta até 1,20 m.
3. Carregar em **«Aplicar a todas as portas do roupeiro»**: as portas do módulo da direita ficam iguais.
4. Separador da **descrição** do artigo: a linha do puxador diz «(1200 mm, desde a base da porta)».
5. Mudar para **Comprimento = 200** e **Altura = 1000**: o rasgo fica curto, a começar a 1 m do chão; a descrição
   passa a dizer «(200 mm, a 1000 mm do chão)».
6. **Preço de RP_01**: igual ao de antes de mexer nas medidas.
7. Abrir o **RP_02** (sem remates de parede): na descrição não aparece a linha «Remates Verticais (Parede)».
   No **RP_01** aparece «Remate Vertical (Parede)» (um só).
8. No **RP_03**, as 2 portas por cima do nicho (tic-tac) não têm rasgo.

**Puxador «J» nas frentes de gaveta** (pedido do Paulo no mesmo dia, depois de validar as portas)

- Numa frente de gaveta com o puxador «J» (normalmente gavetas exteriores) o rasgo fica **deitado, na aresta de cima**
  da frente, em vez da barra. Por defeito ocupa a largura toda da frente.
- No painel das gavetas exteriores, grupo **«Puxador «J» fresado»** › **Comprimento (mm)**: 0 = a largura toda; com um
  valor, o rasgo fica centrado e a descrição do item leva «(gavetas: 300 mm)». O preço não muda.

9. No **RP_03** do 261238_01, as 4 gavetas exteriores têm um rasgo cinzento ao comprido, na aresta de cima de cada
   frente; já não têm a barra preta.
10. Clicar numa frente › grupo «Puxador «J» fresado» › **Comprimento = 300**: os 4 rasgos ficam com 300 mm, centrados;
    a linha do puxador na descrição passa a ter «gavetas: 300 mm». Voltar a pôr **0**: largura toda e sem medidas.
11. Os blocos de 3 gavetas interiores (sem puxador) não têm rasgo.

### Orçamentos: configurador 3D — biblioteca de modelos: mudar de grupo a arrastar e notas do modelo (2026-12-11, TESTADO)

Pedido do Paulo (11-12): um modelo que fosse parar ao grupo errado não tinha forma fácil de mudar; e queria notas
associadas a cada modelo, para ajudar na pesquisa e na escolha.

- **Mudar de grupo a arrastar:** no separador «Biblioteca», arrastar o cartão de um modelo para o **título** de outro
  grupo (ou para cima dos cartões desse grupo, ou para o texto «Vazio»). O título do grupo fica com um tracejado
  vermelho enquanto se passa por cima. O botão ▤ do cartão («Mudar de grupo») continua a existir e serve também para
  criar um grupo novo.
- **Notas do modelo:** botão novo **✍** no cartão. Escreve-se para que serve o modelo, quando se usa e palavras para
  a pesquisa. A nota aparece em itálico no cartão e por inteiro no modelo em grande (ao passar o rato). O botão fica
  com fundo mais escuro quando o modelo tem notas. Texto vazio apaga a nota.
- **Pesquisa:** a caixa «Procurar na biblioteca…» passa a procurar também nas notas.
- Os modelos de fábrica e os recortes não mudam de grupo nem levam notas. As notas ficam no ficheiro da biblioteca
  (campo `nota`); os modelos que já existem ficam iguais.

Testes: `BATERIA_BIBLIOTECA_20261211_v1.py` do simulador (12 verificações, numa cópia da biblioteca).

**Guião de teste** (qualquer orçamento › **Configurar 3D** › separador **Biblioteca**)

1. Arrastar o cartão `RP_NICHO_ABERTO+2P_CIMA+4_GVT_EXTERIORES` (está em «Blocos para zonas») para o título
   **ROUPEIROS**: o título fica tracejado a vermelho; ao largar, o modelo passa para «Roupeiros» e aparece o aviso
   «… passou para Roupeiros». O contador dos dois grupos muda.
2. Arrastar um modelo para o texto «Vazio…» do grupo **WC**: passa para WC. Voltar a arrastá-lo para «Roupeiros».
3. Arrastar um modelo para o 3D: continua a entrar no projeto como antes (não muda de grupo).
4. No cartão do mesmo modelo, carregar em **✍** › escrever «nicho alto para TV, gavetas exteriores» › OK. A nota
   aparece em itálico por baixo das medidas; ao passar o rato, aparece «Notas: …» no modelo em grande.
5. Em «Procurar na biblioteca…» escrever **tv gavetas**: fica só esse modelo. Apagar a pesquisa.
6. Carregar outra vez em **✍**, apagar o texto › OK: a nota desaparece.
7. Fechar e voltar a abrir o «Configurar 3D»: os grupos e as notas ficaram guardados.

**Validação recebida (11-12-2026):** o Paulo testou no ecrã o arrastar entre grupos e as notas: «biblioteca testada e ok».

No mesmo dia, a pedido dele, os nomes dos 11 modelos da biblioteca do PC dele foram revistos e todos ficaram com nota
(a biblioteca vive fora do repositório, em `%LOCALAPPDATA%`; cópia anterior em `passos\_ARQUIVO\`). Regra dos nomes:
`RP_<n>_PORTAS_<interior>`, com `PRAT`, `VARAO`, `GVT`, `GVT_INT` (gavetas interiores) e `GVT_EXT` (exteriores). O modelo do
passo 1 do guião chama-se agora `RP_NICHO_TV+4_GVT_EXT+2_PORTAS_CIMA`.

### Orçamentos: configurador 3D — rondas do Codex de 12 a 14-12 (3D 12.12b a 12.14f) (POR GUARDAR no git, POR TESTAR pelo Paulo)

De 12 a 14-12-2026 o configurador foi desenvolvido pelo ChatGPT/Codex. O registo dessas rondas (o que mudou, como usar e
o roteiro de aceitação) está em `docs/CONFIGURADOR_3D_CODEX.md`, e não neste documento. Inclui alterações **fora do
configurador** que mudam o Martelo de todos os dias e que o Paulo ainda tem de confirmar: a lista de Itens e o separador
Custeio deixaram de recalcular sozinhos ao abrir (mostram os preços gravados e avisam); os parafusos P2 das uniões passam a
vir do ValueSet do orçamento quando faltam no artigo; arquivo de envios (migração 124, já aplicada na base real pelo
Codex); painel «Versões por posto» (migração 125, por aplicar); botão de tema claro/escuro.

### Orçamentos: configurador 3D — recuperação do rascunho, conferência legível e lavandaria (3D 12.14g) (2026-12-14, POR TESTAR)

Continuação do Claude a partir da nota de passagem do Codex. Detalhe técnico em `docs/CONFIGURADOR_3D_CODEX.md`, secção
«3D 12.14g».

- **Rascunho («Gravar dados e 3D»):** cada gravação guarda ao lado a cópia anterior (`….json.anterior`); se o ficheiro do
  rascunho ou da biblioteca ficar ilegível, abre a cópia anterior e avisa; o ficheiro ilegível fica guardado à parte, não
  se apaga. Se a escrita falhar, o botão fica «Por gravar · Tentar de novo» (nunca «Gravado») e, ao fechar a janela,
  aparece um aviso.
- **Conferência («Comparar / versão», «Verificar orçamento 3D»):** a peça de origem aparece pelo nome («Peça Teto · 964 ×
  580 mm · n.º 2 de 2») em vez de códigos internos; «sem custo» diz o motivo (referência em falta, preço em falta, preço
  registado a 0,00 €, quantidade zero…); as linhas retiradas à mão do custeio aparecem como tal e não são repostas.
- **Lavandaria:** aviso quando o resguardo escolhido à mão não corresponde à largura nova do móvel. Medidas de fabrico,
  modelo do tanque e unidades de compra continuam **por confirmar com o Paulo**.

Testes: `tests/test_rascunho_3d_recuperacao.py` (7), `tests/test_conferencia_3d_e_lavandaria.py` (3) e casos novos em
`tests/ensaio_configurador_qt.py`. Tudo com dados fictícios.

**Guião de teste** (usar o orçamento de testes **261226_02**; nunca uma versão já enviada)

1. Orçamentos › abrir o 261226_02 › **Configurar 3D**. No cabeçalho deve ler-se «● Ligado ao Martelo · 3D 12.14g».
2. Biblioteca › Lavandarias › arrastar **1 porta + tanque Sanidusa** para o 3D. Sem escolher referências, carregar em
   **Gravar dados e 3D**: o botão passa a «Gravar dados e 3D · ✓ Gravado às hh:mm:ss» e a linha de estado diz «Rascunho
   local … guardado neste computador. Custeio inalterado.»
3. Fechar a janela do configurador e voltar a abrir **Configurar 3D**: a lavandaria está lá, igual. Na lista de Itens do
   orçamento não apareceu nenhum item novo.
4. No Explorador, abrir `%LOCALAPPDATA%\Martelo_Orcamentos_V3\passos\`: ao lado de `martelo_v3_<n>_3d.json` existe agora
   `martelo_v3_<n>_3d.json.anterior`.
5. (Opcional, simular ficheiro estragado) Com o configurador **fechado**, abrir o `martelo_v3_<n>_3d.json` no Bloco de
   notas, apagar a segunda metade do texto e gravar. Abrir **Configurar 3D**: aparece «Não foi possível ler o rascunho
   deste orçamento neste computador. Foi aberta a última cópia válida…» e o desenho é o da gravação anterior. Depois da
   gravação seguinte, a pasta fica com um `….json.ilegivel_<data>_<hora>` (o ficheiro estragado, guardado).
6. Num artigo já gravado e desbloqueado › **Comparar / versão** › **Simulação completa**: nas linhas com diferença, o
   texto começa pela peça («Peça … · comp × larg mm»), sem códigos do género `c12:3:`.
7. No custeio desse item (fora do 3D), apagar uma linha de ferragem e gravar. Voltar ao 3D › **Comparar / versão**: a
   linha aparece como «só na simulação 3D … retirada à mão do custeio depois de gravado o desenho · a conferência não a
   repõe». Fechar sem aplicar nada: a linha continua apagada no custeio.
8. Na lavandaria do passo 2, secção **Lavandaria** do artigo: escolher à mão um resguardo de 600 e mudar a largura do
   móvel para 800 › **Verificar orçamento 3D**: aparece o aviso «resguardo escolhido à mão (…) não indica a largura
   atual de 800 mm». Pôr o resguardo em automático: o aviso desaparece (se houver uma única opção de 800).


## 3D 12.14h — LED num só sítio, cabo distribuidor Y, coluna de canto da lavandaria e recálculo ao abrir (14-12-2026)

Estado: código e testes locais, por guardar no git e POR TESTAR pelo Paulo. Pormenor técnico em
`docs/CONFIGURADOR_3D_CODEX.md` (secção «3D 12.14h»).

O que mudou:
- **LED:** a calha deixa de entrar no custeio do roupeiro quando o LED vai num item separado. Sem «Configurar sistema LED»
  gravado, vale o sistema por defeito em item LED separado.
- **Cabo distribuidor Y:** linha nova na janela «Iluminação»; 1 cabo (FER0031) por cada par de calhas verticais nas laterais.
- **Lavandaria:** tanque só no desenho (opcional no custeio); o modelo «1 porta + tanque Sanidusa» saiu da Biblioteca;
  modelo novo «Coluna alta canto cego esquerdo / direito».
- **Itens e Custeio:** voltam a recalcular sozinhos quando o custeio foi editado, mas só em versões por enviar. Versões
  enviadas ou bloqueadas mantêm os preços gravados.

Guião de teste (ver primeiro a etiqueta da base no canto: testar no 261244_01, que está em «Falta Orçamentar»):

1. Abrir o Martelo, Orçamentos, 261244_01, botão do configurador 3D. No canto de cima deve ler-se «3D 12.14h».
2. Escolher o **RP_06** (tem calha LED e ainda não tem sistema LED definido). Carregar em «Verificar orçamento 3D».
   Esperado: aviso «LED · sistema por defeito em item LED separado…»; na comparação, as 3 linhas «CALHA_LED» aparecem a sair
   do custeio do RP_06 e aparece o item «LED RP_06». Nada é gravado até aceitar.
3. Selecionar a calha no desenho, «Configurar sistema LED». Esperado: a janela «Iluminação · RP_06» tem a linha nova
   «Cabo distribuidor Y (1 por par de calhas verticais, laterais esq. e dir.)» com o FER0031 escolhido.
4. Num artigo com LED vertical «nas duas laterais» (ou mudar a calha para Vertical, lado «Ambas»): o resumo no topo da
   janela diz «1 par(es) de calhas verticais… 1 cabo(s) distribuidor Y». «Aplicar e simular». Esperado: o item LED tem 1
   linha FER0031 com quantidade 1. Com a calha numa só lateral, não aparece.
5. Gravar o RP_06. Abrir o item RP_06 no separador Custeio. Esperado: já não há linhas «ILUMINACAO_CALHA_LED» no roupeiro;
   na lista de Itens há um item «LED RP_06» com a calha, sensor, transformador e cabos.
6. Biblioteca do configurador, grupo «Lavandarias». Esperado: já não aparece «1 porta + tanque Sanidusa» de fábrica
   (continua a cópia do Paulo); aparecem «Coluna alta canto cego esquerdo» e «… direito».
7. Arrastar «Coluna alta canto cego esquerdo» para o desenho. Esperado: coluna 2500 × 1160 × 600 com dois caixotes (o de
   baixo com 1900 mm), painel de canto de 640 mm à esquerda, porta à direita a toda a altura, 4 prateleiras no lado tapado,
   6 pés. No painel do artigo, «Canto cego · lado tapado»: trocar para «Direito» e ver o desenho espelhar.
8. Mudar a largura do artigo para 1300. Esperado: o painel de canto continua com 640 mm e a porta alarga.
9. Simular o preço. Esperado no custeio: 4 laterais (2 de 1900 e 2 com o resto), 2 tetos, 2 fundos, 2 costas, 2 laterais de
   canto de 530 mm, 4 prateleiras, 1 porta com dobradiça de canto (prioridade 3), 1 remate vertical 2222 de 640 mm, 6 pés
   pela prioridade 2 e a operação manual «MONTAGEM MODULO DE CIMA (DE FABRICA)» com 35 min.
10. Na cópia do módulo do tanque, secção «Lavandaria»: com «Tanque (opcional)» sem referência, a simulação já não trava e
    o tanque não aparece no custeio; as 2 barras Albeam saem ao metro e os 4 suportes à unidade.
11. Fora do configurador: num orçamento por enviar, mudar uma quantidade numa linha do custeio de um item, voltar à lista
    de Itens. Esperado: o preço do item acompanha a alteração sem carregar em «Atualizar Custos». Num orçamento já
    «Enviado», abrir a lista de Itens: os preços ficam como estavam e, se o custeio estiver por conferir, a linha de estado
    diz «Versão enviada ou bloqueada · preços gravados mantidos».

Por decidir pelo Paulo: tema escuro e parafusos P2 das uniões a virem do ValueSet do orçamento (2 testes à espera).


## 3D 12.14i — vidro do tampo (RP_05) e testes pendentes fechados (14-12-2026)

Estado: código e testes locais, por guardar no git e POR TESTAR pelo Paulo. Bateria completa: 6637 passam, 0 falham.

- **RP_05 do 261244_01:** não entrava no custeio porque o vidro do tampo (FER0078, ao m²) era recusado como placa. Agora
  o vidro é aceite e cada vidro segue com as medidas da abertura.
- **Tema escuro:** fica (pedido do Paulo). **Parafusos das uniões:** entram por regra, como as cavilhas (decisão do Paulo).
- **Coluna de canto da lavandaria:** aprovada pelo Paulo.

Guião de teste:

1. Fechar e voltar a abrir o Martelo (para carregar o código novo). Orçamentos, 261244_01, configurador 3D. No canto de
   cima deve ler-se «3D 12.14i».
2. Selecionar o **RP_05** e simular o preço. Esperado: já não aparece «FER0078 é uma placa»; o artigo tem preço.
3. Gravar o RP_05 e abrir o item no separador Custeio. Esperado: duas linhas «VIDRO INCOLOR (6MM)», unidade M2, cada uma
   com quantidade 1 e medidas 620 × 450 mm (artigo de 1640 × 650), com custo maior que zero.
4. Na consola do VS Code não devem voltar a aparecer linhas «ERRO Montar por passos: cfg_simular: FER0078…».


## 3D 12.14j — lavandaria: 5 módulos novos, máquina de lavar e tipo de vidro (14-12-2026)

Estado: código e testes locais, por guardar no git e POR TESTAR pelo Paulo. Bateria completa: 6637 passam, 0 falham.
O RP_05 (12.14i) foi confirmado pelo Paulo.

Guião de teste:

1. Fechar e reabrir o Martelo. Orçamentos, abrir um orçamento de teste, configurador 3D. No canto deve ler-se «3D 12.14j».
2. **Vidro do tampo:** selecionar um artigo com tampo de vidros (ex.: RP_05 do 261244_01), abrir «Ferragens soltas do
   artigo». Esperado: campo «Tipo de vidro do tampo» com os vidros ao m² (incolor, fosco, temperado, laminado). Escolher
   outro: os dois vidros mudam e o preço simulado acompanha.
3. **Biblioteca ▸ Lavandarias:** devem aparecer «Inferior 1 porta», «Coluna máquina + gavetão + gaveta de correr»,
   «Superior de parede 1 porta», «Superior de parede 2 portas», «Coluna alta despenseiro 1 porta» e «Máquina de lavar
   (só desenho, fora do custeio)».
4. **Inferior 1 porta:** inserir. Esperado: 600 × 880 × 600, 1 porta, 1 prateleira, 4 pés. Simular: laterais 2111,
   teto 2100, fundo 2200, costa inset, pés pela prioridade 2 e «MONTAGEM MODULO» 30 min.
5. **Superior 1 porta e 2 portas:** inserir. Esperado: 600 (ou 1000) × 900 × 350, suspensos; atrás da costa 2 travessas
   verticais; por baixo um fundo de acabamento; no de 2 portas, divisória e uma prateleira de cada lado. Mudar a altura
   para 1000: as travessas acompanham. Simular: 2 × TRAVESSA_2200, 1 × FUNDO_ACABAMENTO_2222, montagem 30 min, sem remates.
6. **Coluna despenseiro:** inserir. Esperado: 600 × 2500 × 600, 1 porta, 5 prateleiras, 4 pés, montagem 40 min.
7. **Coluna da máquina:** inserir. Esperado: 650 × 1410 × 600; em baixo o gavetão (300) e por cima a frente da gaveta de
   correr (70); em cima o caixote com a máquina desenhada. Simular: aparece o aviso do fundo de alumínio sem referência
   (não trava). Selecionar o «Caixote da máquina», secção Lavandaria, escolher o fundo de alumínio: o aviso desaparece e
   a ferragem entra. No custeio: FRENTE_GAVETA, FUNDO_GAVETA_2222, CORREDICA, «MONTAGEM GAVETEIRO» 1 e «MONTAGEM GAVETA» 2.
   A máquina não aparece em nenhuma linha. Em «Máquina no desenho» pode esconder-se.
8. **Máquina de lavar (só desenho):** inserir. Esperado: aparece no 3D; na aba do artigo lê-se «só desenho · fora do
   custeio»; «Atualizar» não cria item nenhum para ela.

## 3D 12.14k — gaveta de correr, modelos de lavandaria editáveis e acertos (14-12-2026)

O que mudou: a gaveta de correr passou a ser um tipo de gaveta (com corrediça e puxador editáveis); os modelos de lavandaria
ficaram editáveis na biblioteca; superiores sem pendurais; montagem da coluna da máquina 30 + 2×15 min; despenseiro com as
prateleiras pelo divisor 1:1:1:1:1:1. Os testes automáticos passam (6637) e o ensaio do configurador dá «OK».

Guião de teste:
1. Fechar e reabrir o Martelo. Orçamentos, abrir um orçamento de teste, configurador 3D. No canto deve ler-se «3D 12.14k».
2. Biblioteca, grupo Lavandarias. Cada modelo deve ter no cartão os botões de notas (✍), grupo (▤), alterar (✎) e tirar (×).
   Escrever uma nota num deles e arrastar outro para o grupo «Outros»: a nota aparece no cartão e o modelo muda de grupo.
3. Clicar em ✎ no «Inferior 1 porta», mudar a largura para 500 e «Gravar na biblioteca» › Atualizar. O cartão passa a mostrar
   500 de largura.
4. Inserir a «Coluna máquina + gavetão + gaveta de correr». Clicar na frente de cima (70 mm): deve abrir como gaveta
   («Frente gaveta 2»), com corrediça e puxador para editar. Abrir a gaveta no 3D: vê-se o fundo e as duas corrediças, sem
   laterais.
5. No painel dessas gavetas, em «Tipo da gaveta 2», escolher «Madeira» e subir a altura para 170: passa a gaveta normal, com
   caixa. Voltar a «De correr» e 70.
6. Simular a coluna. No custeio devem estar: o gavetão, FRENTE_GAVETA 67 × 647, FUNDO_GAVETA_2222, CORREDICA 1, PUXADOR 1,
   MONTAGEM GAVETEIRO 30 min × 1 e MONTAGEM GAVETA 15 min × 2. Tirar o puxador da gaveta de correr e simular: a linha do
   PUXADOR dessa gaveta desaparece.
7. Inserir um roupeiro, clicar numa zona e carregar em «+ Gaveta de correr»: entra uma gaveta de 70 mm com corrediça. Simular:
   frente de gaveta, fundo 2222 e corrediça.
8. Inserir o «Superior 1 porta» e simular: a costa é COSTA_INS_0000+RASGO (sem pendurais).
9. Inserir a «Coluna alta despenseiro» e clicar no interior: a divisão é 1:1:1:1:1:1, com 5 prateleiras amovíveis. Mudar para
   1:1:1:1 e ver que ficam 3.

## 3D 12.14l — profundidade da gaveta pela corrediça (14-12-2026)

O que mudou: a caixa da gaveta passa a ter a profundidade da corrediça aplicada (500 por defeito; se não couber, a maior que
couber). Se as matérias-primas não tiverem essa medida, vai para custeio a mais próxima, com aviso. O fundo da gaveta de correr
usa o material do fundo de gaveta. Os testes automáticos passam (6637) e o ensaio do configurador dá «OK».

Guião de teste:
1. Fechar e reabrir o Martelo. Orçamentos, abrir um orçamento de teste, configurador 3D. No canto deve ler-se «3D 12.14l».
2. Biblioteca › Lavandarias, inserir a «Coluna máquina + gavetão + gaveta de correr» (profundidade 600). Clicar numa frente de
   gaveta: no painel deve ler-se «Caixa da gaveta com 500 mm de profundidade, igual à corrediça aplicada».
3. Mudar a profundidade do artigo para 520. A caixa passa a 450 mm e a corrediça muda para a de 450 mm da mesma família (se a
   família não tiver 450, aparece um aviso a dizer qual vai para custeio).
4. Mudar a profundidade para 430: a caixa passa a 350 mm.
5. Voltar a 520 e simular. A linha CORREDICA (e a da gaveta) deve trazer a corrediça aplicada, e o FUNDO_GAVETA_2222 a
   largura 450.
6. Clicar no fundo da gaveta de correr: o material é o do fundo de gaveta (não o das frentes).

## 3D 12.14m — lavandaria em L: dois artigos para validar (14-12-2026)

O que mudou: há dois modelos novos na biblioteca, «Lavandaria em L · lado esquerdo (4070 × 630)» e «Lavandaria em L · lado
direito (1960 × 600)». São uma proposta para validar. Os testes automáticos passam (6637) e o ensaio dá «OK».

Guião de teste:
1. Fechar e reabrir o Martelo. Orçamentos, abrir o orçamento da lavandaria, configurador 3D. No canto deve ler-se «3D 12.14m».
2. Biblioteca › Lavandarias. Clicar em «Lavandaria em L · lado esquerdo». Deve entrar um artigo de 2500 × 4070 × 630 com, da
   esquerda para a direita: remate de 100, 2 máquinas, tanque, 2 colunas de 530 e a coluna de canto (porta de 540). Por cima
   das máquinas e do tanque há um varão.
3. Clicar em «Lavandaria em L · lado direito». Entra um artigo de 2500 × 1960 × 600: 2 colunas de 650 e o módulo aberto de
   660 com 5 prateleiras. Rodá-lo 90° e encostá-lo ao canto do lado esquerdo, para o desenho ficar em L.
4. Abrir o ValueSet de cada artigo: corpo L166 19 mm (PLC0029), costas L166 8 mm (PLC0027), frentes MDF B3002 (PLC0056).
5. Simular o lado esquerdo. Conferir: 2 remates (100 e 550), 4 portas, rodapé PVC nos 3 módulos com pés mais 0,49 m solto,
   1 varão, pés FER0059 e nenhuma gaveta.
6. Simular o lado direito. Conferir: 2 portas, rodapé PVC, 0,6 m de rodapé solto (dobra), 2 cantos FER0064 e o módulo aberto
   todo em MDF B3002.
7. Passar os dois para o custeio: ficam dois itens.

## 3D 12.14n — mover os artigos no chão (14-12-2026)

O que mudou: os artigos feitos de vários módulos (como a lavandaria em L) já se arrastam com o rato, e o painel do artigo tem a
secção «Mover no chão». Os testes automáticos passam e o ensaio dá «OK».

Guião de teste:
1. Fechar e reabrir o Martelo, abrir o orçamento da lavandaria e o configurador 3D. No canto deve ler-se «3D 12.14n».
2. Inserir os dois lados da lavandaria em L. Clicar numa coluna do lado direito e arrastar pelo chão: o artigo inteiro move-se.
3. Clicar no nome do artigo do lado direito (separador de cima) para ver o painel do artigo. Carregar em «⟳ Rodar 90°» e
   depois em «Em L à direita»: o artigo encosta à frente do lado esquerdo, na ponta direita.
4. Carregar em «+10» e «−10» em «Esquerda / direita» e em «Parede / frente»: o artigo anda 10 mm de cada vez.
5. Escrever 3470 em «Da esquerda» e 630 em «Da parede»: o artigo fica nessa posição.

## 3D 12.14o — gaveta de caixa de madeira com a profundidade da corrediça (14-12-2026)

O que mudou: no custeio, os lados e o fundo da gaveta de caixa de madeira passam a ter a profundidade da corrediça aplicada
(antes saíam com a profundidade do móvel). Os testes automáticos passam e o ensaio dá «OK».

Guião de teste:
1. Fechar e reabrir o Martelo, abrir um orçamento por enviar e o configurador 3D. No canto deve ler-se «3D 12.14o».
2. Inserir um roupeiro com 600 mm de profundidade e juntar «Gavetas exteriores» (3 gavetas, caixa de madeira).
3. Simular. Na conferência, os lados da gaveta devem ter 500 mm de comprimento e o fundo 500 mm numa das medidas; a corrediça
   é a de 500 mm.
4. Mudar a profundidade do artigo para 520 e simular outra vez: lados e fundo passam a 450 e a corrediça à de 450 mm.
5. Passar para o custeio e abrir o item: a linha da gaveta tem 450 na coluna da espessura (é a profundidade da caixa) e os
   lados e o fundo têm 450.

## 3D 12.14p — portas de correr FLOW 2 no custeio (14-12-2026)

O que mudou: as portas de correr deixaram de ser só desenho. Vão para o custeio as portas, as calhas (2 em cima e 2 em baixo),
um jogo de carros por porta e 2 conjuntos de amortecedores por roupeiro, com as referências do ValueSet do orçamento
(linhas «SISTEMA_CORRER…»). Os testes automáticos passam e o ensaio dá «OK».

**Fora da versão 1.0.42 (decisão do Paulo, 16-12-2026):** as portas de correr no custeio ainda estão em testes e não vão
para os colegas. No Martelo instalado ficam como na 1.0.41 (só desenho, com o aviso «fora da biblioteca, falta orçamentar à
mão», e sem os campos Sistema, Sobreposição e Puxador). A correr pelo VS Code continuam ligadas, para o Paulo testar. O
interruptor está em `ensaios_configurador()` (`app/services/orcamento_passos_dados_service.py`): quando o Paulo validar,
passa a devolver sempre `True`.

Guião de teste (só pelo VS Code):
1. Fechar e reabrir o Martelo, abrir um orçamento por enviar e o configurador 3D. No canto deve ler-se «3D 12.14p».
2. Biblioteca › Roupeiros › «Roupeiro de correr». Entra um roupeiro de 1800 × 2600 × 650 com 2 portas de correr.
3. Clicar numa porta. No painel há «N.º de portas», «Sistema» (Emuca FLOW 2), «Sobreposição entre portas» (20) e «Puxador»
   (Sem puxador).
4. Simular. Na conferência devem aparecer: 2 portas com 891 mm de largura, 2 calhas de cima e 2 de baixo de 2,35 m, 2 jogos de
   rodízios e 2 amortecedores.
5. Mudar a largura do artigo para 2700 e o n.º de portas para 3. Simular: 3 portas, as 4 calhas passam às de 3,90 m, 3 jogos de
   rodízios e continuam 2 amortecedores.
6. Em «Puxador» escolher «Calha puxador (Wave / Style)» e simular: entram 3 calhas puxador, a de 2,7 m.
7. Passar para o custeio e conferir as linhas no item.


## 3D 12.14q — Proteger o móvel e a opção LED (16-12-2026)

Usar apenas duas sessões de ensaio A e B numa instalação isolada com dados fictícios. Usar um novo exemplo independente em cada repetição.

1. Em Orçamentos, abrir um orçamento fictício em trabalho. Em «Configurar 3D», criar um roupeiro de abrir de 2400 × 1000 × 600 mm (altura × largura × profundidade), com uma prateleira. Em «Iluminação», escolher uma calha vertical e item LED separado. Gravar no Martelo. Confirmar dois itens e anotar medidas, quantidades e referências.
2. Em A, alterar uma medida de peça editável, por exemplo o comprimento de uma prateleira de 950 para 940 mm, sem alterar o volume do artigo. Abrir «Comparar / versão» e «Pré-visualizar atualização seletiva». Deixar a prévia aberta.
3. Em B, abrir Itens e o Custeio do LED. Escrever «Revisto em B» nas observações de uma linha e gravar. Registar o estado dos dois itens.
4. Em A, escolher «Aplicar atualização seletiva» e confirmar. Espera-se um aviso de conflito. Reabrir os itens e confirmar que a observação de B continua presente, a medida de A não foi aplicada e não há duplicações.
5. Repetir com a observação no móvel. Repetir também com o LED em preço manual. Em «Rever custeio protegido» deve abrir a comparação sem substituir linhas. «Atualizar todos» mantém o artigo protegido.
6. Para testar preços, usar um exemplo com uma diferença de preço simulada na referência fictícia. Em «Comparar / versão» abrir «Escolher preços por linha», aceitar uma proposta e pré-visualizar. Repetir o passo 3 antes de confirmar. O preço proposto não deve ser aplicado.
7. Noutro ensaio, bloquear em B a versão de teste antes da confirmação em A. Espera-se recusa. Reabrir «Configurar 3D» e confirmar «Versão bloqueada», sem atualização de todos nem aplicação de preços ou medidas. «Simulação completa» deve continuar disponível. Repetir numa versão fictícia marcada como enviada, sem efetuar qualquer envio.
8. Como controlo, repetir os passos 1 e 2 sem edição em B. Confirmar apenas a medida proposta e verificar que o LED fica igual.


## 3D 12.14r — ValueSet do item no desenho e na simulação (16-12-2026)

Usar apenas um orçamento fictício novo em ambiente isolado, com placas de ensaio PLC1 branca e PLC2 carvalho, ambas de 19 mm.

1. Em Orçamentos, definir no ValueSet do orçamento a prioridade 1 das laterais, tetos e fundos em PLC1 e das portas em PLC2.
2. Em «Configurar 3D», criar dois artigos A e B com 2200 × 600 × 600 mm (altura × largura × profundidade) e uma porta de abrir. Em A, escolher explicitamente PLC1 na lateral direita. Deixar a esquerda em mat_default. Criar os dois itens e fechar o configurador.
3. Em Itens, selecionar A e abrir «ValueSet do Item». Escolher PLC2 para MATERIAL_LATERAIS e PLC1 para MATERIAL_PORTAS na prioridade 1. Guardar as escolhas do item. Manter B e o orçamento como estavam.
4. Reabrir «Configurar 3D», escolher A e consultar o ValueSet do artigo. Esperam-se laterais PLC2 e portas PLC1. No desenho, a lateral esquerda fica em carvalho, a direita mantém a escolha manual branca e a porta fica branca. Teto e fundo continuam brancos.
5. Escolher B. Ambas as laterais devem estar brancas e a porta em carvalho. Voltar a A e usar «Comparar / versão» e «Simulação completa». Conferir as referências propostas sem aplicar alterações. Fechar a comparação com «Manter custeio e fechar».
6. Confirmar no Martelo que a simulação não alterou os itens nem o ValueSet do orçamento. No «ValueSet do Item» de A, voltar a colocar as laterais em PLC1. Reabrir o desenho. A lateral esquerda volta ao branco e a porta continua branca.
7. Num rascunho de A, escolher PLC2 para as portas e usar «Gravar dados e 3D» sem atualizar o item. Reabrir. A escolha pendente deve continuar no rascunho e o item gravado deve manter as portas em PLC1.


## 3D 12.14s — Rever o impacto de prioridades no orçamento (16-12-2026)

Usar um orçamento fictício novo em ambiente isolado. Usar duas placas de ensaio com custos diferentes, PLC1 e PLC2, de 19 mm.

1. Em Orçamentos, definir PLC1 como prioridade 1 das laterais. Em «Configurar 3D», criar A, B e C com 2200 × 600 × 600 mm, uma porta de abrir e laterais em mat_default. Em A definir quantidade 3 e, em «Iluminação», uma calha vertical com item LED separado. Em B escolher explicitamente PLC1 na linha das laterais do artigo. Gravar os itens.
2. Em Itens › Custeio de C, escrever «Teste manual» numa observação e gravar. Criar ainda D à mão sem desenho. Registar o estado dos cinco itens, incluindo o LED.
3. Reabrir «Configurar 3D» › «ValueSet». No seletor de destino escolher «Orçamento». Em «Materiais», mudar MATERIAL_LATERAIS de PLC1 para PLC2. Selecionar «Rever impacto no orçamento».
4. Conferir a ordem das referências antes e depois, o artigo A com quantidade 3 e a opção LED uma única vez. Os custos e preços da linha já incluem a quantidade. B deve manter a escolha do artigo, C deve aparecer protegido e D sem desenho. Conferir os motivos em «Fora dos totais». Os totais são a soma dos itens simulados.
5. Escolher «Voltar sem gravar». As escolhas devem continuar no editor. Fechar sem aplicar e voltar a abrir. A prioridade original e os cinco custeios devem manter-se.
6. Repetir a alteração. Com a prévia aberta, editar a observação de C numa segunda sessão fictícia e gravar. Tentar «Confirmar e gravar ValueSet» na primeira. A aplicação deve ser recusada. Fechar e reabrir para obter a situação atual.
7. Repetir sem edições concorrentes e confirmar. O padrão do orçamento passa a PLC2. Antes de qualquer atualização dos artigos, confirmar em Itens que os custeios, os preços, a observação de C e o LED continuam como estavam. Ao fechar, manter apenas o rascunho.
8. Numa versão de ensaio nova com uniões P1 e sem P2, escolher em «ValueSet» › «Orçamento» › «Ferragens» uma referência de parafusos ativa em «Parafusos P2». Rever o impacto. A prévia deve manter P1 e mostrar a nova P2. Cancelar. Reabrir e confirmar que a P2 continua por definir.


## 3D 12.14t — Conferir desenho e custeio sem alterar o gravado (16-12-2026)

Usar apenas um orçamento fictício novo em ambiente isolado. Os casos sem origem e sem preço usam dados preparados no ensaio, sem editar registos reais.

1. Em Orçamentos › «Configurar 3D», criar um roupeiro de abrir de 2200 × 1000 × 600 mm, com duas portas e duas prateleiras. Usar PLC1 nas laterais. Gravar o artigo, registar as referências e quantidades e reabrir.
2. Escolher uma lateral e mudar apenas o material no rascunho para PLC2. Abrir «Comparar / versão» › «Simulação completa». Esperar uma linha da mesma origem com PLC1 → PLC2. Conferir os valores anterior e proposto. Escolher «Manter custeio e fechar».
3. Usar «Verificar orçamento 3D». Confirmar a mesma troca. As referências gravadas no Custeio devem continuar em PLC1. Uma troca inversa entre peças de origens diferentes deve produzir dois avisos mesmo que a soma fique igual.
4. Num exemplo preparado com duas composições antigas iguais sem origem, abrir «Comparar / versão». Confirmar o aviso de consulta. Alterar a ordem das peças idênticas não deve produzir diferenças. Se só existir um par compatível com referências distintas, a troca aparece como provável. Com duas repetições de cada lado e quantidades diferentes, esperar «Correspondência ambígua» e um traço na diferença. Os botões de aplicação seletiva não devem aparecer.
5. No exemplo de ferragem com quantidade 4 e preço líquido em falta, confirmar «Preço em falta». Na variante com preço explicitamente registado a zero, esperar a indicação de preço registado a zero. Na variante com preço positivo e custo zero, verificar o aviso de revisão do cálculo. Uma linha com custo nulo na base deve dizer «Por calcular».
6. Conferir o exemplo com uma linha retirada à mão e outra acrescentada sem origem. Ambas devem permanecer identificáveis em separado, mesmo com referências iguais. As uniões P1 e P2 também devem aparecer separadas.
7. Fechar mantendo o custeio, voltar a Itens › Custeio e conferir que preços, medidas, quantidades, linhas manuais e exclusões permanecem iguais ao início. Não atualizar os artigos durante o ensaio.

## 3D 12.14u — Conferir ferragens e lados das gavetas (16-12-2026)

Ensaio num orçamento novo e fictício, em ambiente isolado. Os números são apenas exemplos de teste.

1. Preparar na biblioteca de ensaio uma porta com sete dobradiças acima de 2400 mm e três nas restantes alturas. Na prateleira amovível usar três suportes por topo acima de 400 mm de profundidade e dois nos restantes casos, em dois topos. No fundo com pés usar oito acima de 300 mm de profundidade e quatro nos restantes casos.
2. Em Itens, abrir Configurar 3D. Criar um móvel de 2600 × 1000 × 600 mm com duas portas de abrir, uma prateleira amovível e fundo com pés. Selecionar as variantes de ensaio. Confirmar no painel a fórmula dos Itens e a ausência do aviso de empeno.
3. Abrir as portas. Contar sete dobradiças por folha, seis suportes e oito pés. Simular o custeio e comparar por módulo. Duplicar a quantidade de móveis e verificar que o total duplica uma única vez.
4. Reduzir a profundidade para 350 mm. Confirmar quatro suportes. Reduzir novamente até o fundo medir menos de 300 mm de profundidade e verificar os quatro pés. Verificar também os valores exatos nos limites da regra.
5. Introduzir quatro dobradiças por porta à mão no desenho alto. Confirmar a indicação de quantidade manual. Se a simulação continuar com sete por porta, verificar a diferença 8 / 14 antes de aplicar. Limpar a quantidade no desenho e confirmar o regresso à regra. Não substituir o custeio manual.
6. Experimentar uma gaveta interior e duas exteriores em variantes com lados de madeira. Usar primeiro a orla 0000 e depois 2011 nos lados, reabrindo o configurador entre bibliotecas de ensaio. Comparar as quatro arestas de ambos os lados de cada caixa. Uma diferença real deve continuar visível. Testar também uma caixa metálica sem lados de madeira.
7. Fechar sem aplicar e confirmar que os dados gravados se mantêm. Registar o código da variante, as medidas da peça e as quantidades observadas se houver uma diferença.

## 3D 12.14v — Adaptar portas e gavetas ao vão (16-12-2026)

Usar um orçamento fictício novo em ambiente isolado. Não aplicar ao custeio de trabalho.

1. Abrir Configurar 3D. Desenhar uma porta de abrir e acertar a largura da folha, descontadas as folgas, para 610 mm. Confirmar que não há aviso de largura. Com 610,1 mm esperar um aviso. Testar uma folha estreita e uma prateleira amovível com vão superior a 900 mm. Não devem surgir os antigos avisos de largura mínima e de flexão. Conferir os suportes.
2. Criar uma zona livre de 599 mm de largura útil e inserir da biblioteca um roupeiro de duas portas com duas prateleiras e dois varões. Cancelar e confirmar que a zona continua livre. Repetir e escolher «Uma porta». Verificar as quatro peças interiores e simular o custeio da folha, dobradiças e puxador. Noutro vão repetir com «Manter duas portas». Com 600 mm a inserção deve ocorrer sem pergunta. Confirmar que a biblioteca mantém duas portas.
3. Num módulo de ensaio sem portas, rodapé ou outras divisões, inserir três gavetas exteriores. Selecionar uma frente e clicar em «Adaptar ao vão». Verificar que 1:1:1 produz alturas iguais. Em «Divisão do topo para a base» escrever 1:1:2. A gaveta inferior tem o dobro da altura das outras, antes dos ajustes locais.
4. Introduzir 150mm:1:1. Aumentar a altura do módulo e confirmar que a frente superior mantém 150 mm e as outras repartem o restante. Experimentar uma medida fixa superior ao vão. Deve ficar a divisão anterior.
5. Introduzir 6mm:1:28mm:1:28mm:1:28mm. Num vão de referência de 900 mm sem ajustes locais, confirmar três frentes de 270 mm, 6 mm no topo e 28 mm entre as frentes e na base. Voltar a 3*1 e editar as folgas de cima, baixo, entre frentes, esquerda e direita. Comparar «Por fora» e «Por dentro» e confirmar o recuo frontal e a reserva atrás.
6. Abrir os painéis individuais, numerados desde a base. Escolher metal sem puxador na gaveta 1, madeira com puxador e corrediça própria na 2 e madeira sem puxador na 3. Recuar uma aresta apenas na gaveta 2. Simular e conferir referências, medidas, orlas e quantidades de cada grupo. Guardar o desenho fictício, reabrir e validar as escolhas. «Voltar às medidas manuais» deve recuperar as medidas anteriores à adaptação.
7. Noutro vão livre inserir uma gaveta interior, ativar «Adaptar ao vão» e premir duas vezes «Acrescentar gaveta e repartir». Experimentar 1:1:2, alterar a altura e conferir as três frentes. Colocar puxador numa só, verificar o recuo atrás da porta e simular. Confirmar uma variante com puxador e duas sem ele.
8. Num vão com prateleira e gaveta interior, tentar ativar a distribuição. Confirmar que a prateleira se mantém. Fechar sem aplicar alterações ao custeio.

## 3D 12.14w — Adaptar módulos, selecionar faces e conferir rodapés (16-12-2026)

Ensaio com um orçamento fictício novo numa instalação de ensaio. Não aplicar ao custeio de trabalho.

1. Em Configurar 3D criar um volume vazio com 1000 mm de largura, 600 de profundidade e 2200 de altura. Em Peças do artigo escolher a face superior do cubo e inserir o teto. Na vista complementar escolher a esquerda e definir Costas. Abrir novamente a face para verificar a variante. Experimentar também numa zona vazia independente.
2. Noutro volume vazio das mesmas dimensões, marcar as quatro faces de Rodapé PVC. Clicar nos nomes para abrir cada peça. Confirmar no desenho frente e traseira inteiras, com as laterais entre ambas. Com espessura de 12 mm, sem recuos e sem frentes ou costas, esperar 1000 + 1000 + 576 + 576 mm. Simular e conferir 3,152 m no total, com as grampas por troço. Uma divergência de comprimento ou um perfil não identificado deve aparecer na conferência.
3. Ativar também as quatro faces de Rodateto. Com placa de 19 mm ao alto esperar duas peças de 1000 e duas de 562 mm. Alterar o recuo frontal e confirmar o comprimento dos retornos. Desmarcar só a traseira e verificar que a frente se mantém. Repetir com rodapé de placa, considerando a largura entre laterais quando não está à frente dos pés.
4. Num vão vazio de 1500 × 2000 mm de largura e altura inserir o roupeiro simples de duas portas. Esperar três portas e o varão 70 mm abaixo da prateleira neste modelo. Alterar o vão para 1000 × 2450 mm. Verificar duas portas e a nova altura do interior. Mudar uma posição à mão e voltar a alterar o vão. A posição editada deve manter-se. Testar também a opção Manual e a pergunta abaixo de 600 mm.
5. Inserir o bloco de três prateleiras de 1200 mm num vão de 1800 mm. Verificar cinco prateleiras. Voltar a 1200 mm e confirmar três. Repetir alterando o material da última prateleira adicional antes de reduzir a altura. A peça editada deve ser preservada. Confirmar as quantidades e os suportes na simulação.
6. Criar três gavetas exteriores. Verificar no painel, de cima para baixo, Gaveta 3, Gaveta 2 e Gaveta 1. Alterar a aresta inferior da 1 e confirmar que muda a frente de baixo. Conferir as medidas de corte por frente. Colocar um acessório na 1 e abrir a gaveta inferior. Reabrir também um exemplo fictício anterior com acessório na gaveta de cima, que deve continuar em cima.
7. Escolher uma corrediça nas Matérias-Primas só para a segunda gaveta, simular e confirmar a referência e a profundidade. Diminuir a profundidade disponível e rever eventuais avisos ou substituição proposta. Fechar sem aplicar e comparar o custeio manual antes e depois.

## 3D 12.14x — Limites por modelo e sensor de porta (16-12-2026)

1. Num projeto fictício e numa biblioteca de ensaio, criar um roupeiro simples de duas portas. Em Peças do artigo, abrir «Limites do modelo». Confirmar que os seis campos estão vazios.
2. Definir largura mínima 600, altura máxima 2200 e profundidade mínima 550 mm. Gravar como novo modelo de ensaio.
3. Inserir numa zona de 599 × 2201 × 549 mm (L × A × P). Escolher uma porta. Confirmar três avisos no painel e na lista do 3D. Abrir o aviso e confirmar o módulo selecionado. As medidas do vão mantêm-se.
4. Redimensionar para 600 × 2200 × 550 mm. Confirmar que os três avisos desaparecem. Repetir em modo manual. Introduzir largura máxima 590 e confirmar o aviso de intervalo inválido. Limpar o máximo e confirmar que o mínimo continua ativo.
5. Inserir novamente o modelo. Confirmar que as edições locais não mudaram a biblioteca. Manter a regra dos 610 mm por folha e apenas a regra de suportes nas prateleiras.
6. Num móvel com teto, porta de abrir, rodateto de 70 mm e LED vertical, selecionar S41. Abrir a porta e confirmar o círculo na frente do teto, centrado na espessura. Repetir com a porta a cobrir o remate e sem cobrir.
7. Desativar o teto no ensaio. Confirmar que o sensor desaparece do desenho e o remate fica livre. Voltar a ligar o teto. Conferir a quantidade e a referência do sensor na simulação de LED, sem aplicar ao orçamento.

## 3D 12.14y — Ponto 5.4, conjuntos de artigos (16-12-2026)

1. Num projeto de ensaio sem dados reais, criar três módulos com larguras de 800, 500 e 700 mm, profundidade 600 mm e um rodapé PVC frontal por módulo. Usar quantidade 1. Confirmar que «Limites do modelo» desapareceu e que o cubo continua disponível.
2. Clicar fora dos móveis. Em Projeto, abrir «Compor em fila, L ou U». Dar um nome e manter todos na fila principal. Verificar 2000 × 600 mm na planta. Trocar a ordem com as setas e voltar à ordem inicial.
3. Passar o segundo artigo para o lado esquerdo. Confirmar o L com a frente virada para a direita. Experimentar o lado direito e verificar a orientação inversa. Cancelar e confirmar que o desenho inicial se mantém.
4. Reabrir. Escolher o segundo à esquerda e o terceiro à direita. Com posição e folga a zero, confirmar o U de 2000 × 1300 mm. Com folga de 30 mm, confirmar 2060 × 1330 mm. A folga é de ensaio. Verificar as portas e os puxadores no 3D.
5. Aplicar e verificar a posição dos três artigos. Conferir os três perfis e o total de 2 m na prévia e na simulação de custeio, sem aplicar ao orçamento. Não somar outra vez o resumo do conjunto.
6. Guardar e reabrir o projeto fictício. Aumentar a largura principal para 900 mm. Clicar no conjunto marcado «rever posição» e reaplicar. Confirmar o avanço de 100 mm no lado direito.
7. Experimentar «Desagrupar sem mover» e desfazer. Com outro artigo fora do conjunto a ocupar o mesmo volume, verificar que a sobreposição impede aplicar. Afastar o conjunto para resolver.
8. Confirmar que a posição do S41 validada na 12.14x se mantém e que uma folha de abrir acima de 610 mm continua a gerar aviso.

## 3D 12.14z — Opções rápidas do módulo (16-12-2026)

1. Em projeto fictício, inserir um roupeiro simples de 550 mm com uma porta de abrir e uma prateleira. Selecionar o artigo. Procurar «Opções rápidas» junto às medidas.
2. Alterar a largura para 1000 mm. Escolher «Manter 1 porta». Verificar o aviso de folha acima de 610 mm. Repor 550 e alargar novamente. Escolher «Mudar para 2 portas». Verificar as duas folhas e a mesma prateleira. Repetir em modo automático, com a cota e com a pega lateral.
3. Selecionar uma porta no painel, escolher dobradiças à direita e abrir a porta. Mudar para a esquerda. Experimentar a opção «Sem» e cancelar. Confirmar que a frente se mantém.
4. Num volume com altura livre, escolher duas gavetas exteriores. Colocar um acessório na inferior, aumentar para três e verificar a posição do acessório. Rever as alturas no editor de gavetas. Verificar no desenho se há interferência com o interior.
5. Numa zona dedicada, adaptar as gavetas interiores ao vão. Escolher um puxador individual. No artigo, mudar a quantidade de três para quatro. Se a divisão era personalizada, cancelar e verificar que se manteve. Repetir e aceitar a divisão igual. Conferir quatro caixas e um puxador na simulação de custeio, sem aplicar.
6. Clicar fora do móvel. Confirmar que o menu de composição da 12.14y desapareceu. Usar Planta (tecla 3), mover e rodar os artigos. Verificar que os artigos já posicionados não foram reorganizados.

## 3D 12.15a — Ponto 5.4 da tabela do Paulo, separar frentes e interiores (16-12-2026)

1. Num projeto fictício, criar um roupeiro de 2200 × 900 × 600 mm (A × L × P). Usar duas portas de abrir, duas gavetas exteriores e uma prateleira. Ajustar uma folga da porta e a aresta inferior de uma gaveta. Registar o interior útil.
2. Selecionar o artigo. Em «Opções rápidas» → «Frente do módulo», escolher «Sem frente neste nível». Conferir o novo espaço útil. Cancelar e verificar que continuam presentes as quatro frentes.
3. Repetir e premir «Aplicar frente». Verificar que a prateleira permanece, a profundidade aumenta e o painel indica as frentes guardadas. Na simulação, confirmar a ausência de portas, dobradiças, gavetas exteriores e respetivas corrediças. Não aplicar ao orçamento.
4. Guardar o desenho de ensaio e reabrir. Escolher «Portas de abrir», depois «Gavetas exteriores» e por fim «Portas e gavetas». Aplicar cada opção e conferir as quantidades no desenho e na simulação. No fim verificar as folgas e as medidas iniciais.
5. Noutro módulo, criar dois vãos com uma divisória, fixando um em 400 mm. Inserir um bloco com prateleira nesse vão. Retirar a frente exterior, aumentar a profundidade 50 mm e repor as portas. A divisória deve acompanhar os 50 mm e o vão fixo deve manter 400 mm.
6. Experimentar uma combinação sem altura para as portas. Confirmar que a prévia explica o conflito e não altera o desenho. Usar Desfazer após uma troca válida.
7. Distinguir a opção de vista «Sem portas», que só oculta, da troca aplicada no módulo, que altera as peças da simulação. Conferir também as frentes dos blocos interiores, que são independentes.

## 3D 12.15b — Ponto 5.5, fichas de gavetas e LED (17-12-2026)

1. Num projeto fictício de ensaio, selecionar um artigo simples com duas portas e uma gaveta exterior. Em Opções rápidas confirmar que desapareceu o texto «false». Abrir «Ficha de gavetas» e fechar. Confirmar que o desenho e as escolhas se mantêm.
2. Criar três gavetas exteriores. Escolher lateral metálica para a inferior, uma corrediça das Matérias-Primas e um puxador na segunda. Ajustar uma aresta. Conferir na ficha a numeração a partir de baixo, a folga final entre frentes, os cortes, as orlas, os materiais e as referências das ferragens.
3. Na segunda gaveta, clicar em «Editar gaveta 2». Alterar a corrediça e voltar a abrir a ficha. Comparar a profundidade da caixa, o comprimento da referência quando disponível e o que aparece na simulação de custeio. Repetir com uma referência que não caiba e verificar os avisos.
4. Num bloco interior, adaptar quatro gavetas à zona. Confirmar que a ficha do artigo inclui as quatro. Desativar as frentes exteriores com «Frente do módulo». As exteriores guardadas ficam fora da ficha. As interiores mantêm-se.
5. Inserir calhas LED verticais em ambas as laterais de uma zona com portas e teto. Configurar S41 e um transformador válido. Abrir «Ficha LED». Conferir comprimentos, sensores, consumo, reserva de potência e referências. Comparar o cabo Y por par e os cabos por transformador e calha com a simulação.
6. Clicar em «Editar sistema LED». Alternar entre item separado e incluído no móvel. Confirmar o destino e que o material só entra uma vez. Desativar o cabo Y e confirmar a sua ausência. Num ensaio com referência inválida verificar a mensagem na ficha.
7. Comparar por unidade de artigo. Abrir e fechar as fichas não deve aplicar alterações ao orçamento. Não usar dados nem orçamentos reais.

## Produção — criar no Martelo um Modelo/Versão que começou no Streamlit (17-12-2026)

Pedido do Paulo (obra 1447, Modelo 04 / Versão 01, utilizador Ruben): o «Novo Modelo/Versão» recusava um Modelo/Versão que já existisse no Streamlit. Passa a deixar criar.

- O aviso «já existe no Streamlit» deixa de bloquear: informa, e diz se a pasta no servidor já está criada (SIM/NÃO).
- Pasta já criada: é usada tal como está (não é recriada nem se mexe no que lá está). Pasta por criar: é criada como numa obra nova.
- Clicar numa Versão da árvore preenche os campos Modelo e Versão. No grupo «Registos no Streamlit» cada Versão diz «já está no Martelo» ou «falta criar no Martelo (pasta criada: sim/não)».
- Continua bloqueado: o que já é processo no Martelo e as pastas que existem sem registo em lado nenhum. Se a consulta ao Streamlit falhar, também não se cria nada.
- Nada é escrito no Streamlit ao criar: o processo fica ligado à mesma obra pela chave ano + encomenda + modelo + versão. As sugestões («Sugestão Modelo/Versão») continuam a saltar os números ocupados no Streamlit.
- Ficheiros: `app/services/producao_service.py`, `app/ui/dialogs/nova_versao_processo_dialog.py`, `app/ui/pages/producao_page.py`, `tests/test_modelos_versoes_streamlit.py`.

Guião de teste (Martelo a correr pelo VS Code, ou depois de sair versão):

1. Menu **Produção**. Pesquisar `1447` e selecionar um dos processos da BLUE BAU (por exemplo `26.1447_03_01_BLUE_BAU`).
2. Carregar em **Novo Modelo/Versão**. Na árvore, abrir «Registos no Streamlit (com ou sem pasta)»: as Versões dos Modelos 01 a 03 que já são processos dizem «já está no Martelo»; a do Modelo 04 diz «falta criar no Martelo (pasta criada: sim)» (ou «não», se a pasta ainda não existir).
3. Clicar em «Versão 01» do Modelo 04. Esperado: os campos passam a `04` e `01`; aparece a âmbar «O Modelo 04 / Versão 01 já existe no Streamlit. Pode criá-lo no Martelo…» com «Pasta no servidor já criada: SIM/NÃO»; o botão **Criar** fica ativo.
4. Escrever `03` / `01` (já existe no Martelo). Esperado: aviso a vermelho e **Criar** desativado. Voltar a clicar no Modelo 04 / Versão 01.
5. Carregar em **Criar**. Esperado: aparece o processo `26.1447_04_01_BLUE_BAU` em estado Desenho; a linha de estado diz se a pasta já existia («foi usada tal como está») ou se foi criada. Carregar em «Abrir» ao lado da «Pasta da obra»: os ficheiros que lá estavam continuam iguais.
6. No Streamlit («Caderno de Encargos»), 2026 / 1447 / Modelo 04 / Versão 01: continua uma só linha, com o mesmo plano de corte.
7. Voltar a **Novo Modelo/Versão** e escolher 04 / 01. Esperado: agora está bloqueado (já existe no Martelo).

## 3D 12.15c — Encostos e peças comuns em Planta (17-12-2026)

1. Num projeto fictício, criar dois módulos de 800 mm de largura, 600 mm de profundidade e 850 mm de altura, ambos ao nível do chão. Inserir em cada um um rodapé frontal PVC de 100 mm com a mesma referência e um rodateto de 60 mm. Conferir os comprimentos individuais na simulação.
2. Premir 3 para Planta. Alinhar os módulos lado a lado, à mesma profundidade. Procurar o traço verde na junta e a proposta no painel do projeto ou do artigo. Confirmar um perfil de 1600 mm, um rodateto contínuo e 1600 × 600 mm de superfície de referência (0,96 m²).
3. Abrir «Totais da proposta por referência». Confirmar 1,6 m de perfil. Voltar à simulação e verificar dois perfis de 800 mm, um em cada artigo. A proposta não acrescenta linhas nem transfere custos.
4. Afastar 1 mm, sobrepor ou colocar o segundo sobre o primeiro. A junta desaparece. Voltar a encostar e mudar só a altura do perfil ou o material do rodateto. Conferir os troços separados.
5. Ensaiar rodapé em placa à frente dos pés e depois entre laterais. Só se unem os cortes que se tocam. Testar dois remates verticais de frente de 70 mm na junta. Confirmar 140 mm de largura se forem compatíveis. Rodados 90°, permanecem duas peças de 70 mm.
6. Formar um L com um retorno de 800 × 600 mm à esquerda, rodado 90°, à frente dos dois artigos. Formar um U com outro retorno à direita, rodado 270°. No U, sem folgas nem recuos, conferir três troços frontais de PVC de 800, 400 e 800 mm, total de 2 m. Confirmar fisicamente os encontros antes de usar as medidas.
7. Testar dois grupos separados, selecionar um artigo e voltar ao projeto. Mudar para 3D e voltar a Planta. Validar visualmente o painel no posto sem abrir orçamentos reais.

## 3D 12.15d — Gavetas e encontros com formas especiais (17-12-2026)

1. Num projeto de ensaio fictício, criar um bloco com três gavetas exteriores. Adicionar um acessório apenas à gaveta 1, em baixo. Conferir uma unidade na simulação.
2. Em «Editar gavetas», usar o botão de menos para passar a duas gavetas e o de mais para voltar a três. Confirmar o acessório em baixo e uma unidade em ambos os casos. Repetir nas opções rápidas.
3. Passar o acessório para a gaveta 3. Tentar reduzir para duas. Confirmar o aviso e a manutenção das três gavetas até mudar o acessório.
4. Num catálogo fictício com corrediças da mesma família de 500 e 400 mm, escolher 500 mm numa caixa em madeira. Reduzir a profundidade até caberem 450 mm e não 500 mm. Conferir 400 mm na ficha, nas peças da caixa e na simulação. Aumentar novamente e confirmar a escolha inicial de 500 mm. Se nem 400 mm couberem, confirmar o erro e rever a referência antes de usar a simulação.
5. Em Planta, alinhar dois artigos de 800 × 600 mm com rodapés frontais iguais. Encostar um retorno normal de 600 mm de profundidade em L. Verificar o desconto dos 600 mm na frente da fila. Repetir com um retorno com recorte. A fila deve conservar os 1600 mm e mostrar o aviso de forma especial. Conferir também o rodateto e manter o custeio por artigo.

## 3D 12.15e — Corrediças de orçamento e pontos 6.3 a 6.7 (17-12-2026)

1. Usar apenas um projeto fictício. Na família de teste com referências de 400 e 500 mm, reservar espaço para uma caixa de madeira de 450 mm. Na ficha confirmar caixa de 450 mm e referência de 500 mm só para custeio. Na simulação conferir as mesmas medidas. Com 450 mm em catálogo preferir a exata. Com apenas 400 mm em automático, verificar a estimativa inferior. Uma escolha manual de 400 mm que caiba mantém-se.
2. Em Planta, alinhar dois artigos de 800 mm ao chão e deixar um intervalo de 50 mm. Conferir 1650 mm de fila, 1600 ocupados e 50 livres. Ligar e desligar os números de zona e verificar a preferência independente na vista 3D.
3. Encostar os artigos. Com perfis iguais de 762 mm recuados 19 mm de cada lado, verificar a alternativa de 1562 mm e os 38 mm acrescentados na junta. Os dois perfis continuam separados na simulação. Alterar uma referência e confirmar que a alternativa desaparece.
4. Selecionar um artigo, aguardar a simulação e abrir «Conferir peças». Expandir uma referência e clicar na peça. Comparar quantidades, cortes das placas e comprimento do rodapé PVC com as linhas da simulação. Rever à parte linhas sem unidade comparável e componentes do LED.
5. Na Biblioteca, escolher um modelo guardado. Criar uma variante com nome diferente, abrir pelo lápis e inserir no projeto. Ativar «Só modelos usados no projeto». Confirmar a contagem e verificar que o modelo original manteve as medidas.
6. No painel Projeto, abrir «Editar vários módulos». Marcar dois de três artigos simples. Indicar apenas a altura e verificar a prévia. Cancelar e confirmar que nada mudou. Repetir e aplicar. Conferir o terceiro artigo, as profundidades e a elevação. Usar Ctrl+Z uma vez e confirmar a reposição dos dois.

## 3D 12.15f — Costa inset, seleção e atalhos (17-12-2026)

1. Num projeto fictício confirmar a revisão no cabeçalho. Inserir uma caixa simples com costa inset e verificar os segundos dígitos das orlas nas variantes e no desenho.
2. Escolher uma costa Onset e voltar a Inset. Conferir teto 2100, laterais 2111 e fundo 2200. Repetir com fundo 2000 + pés e confirmar 2200 + pés, sem acrescentar outro conjunto na simulação. Uma peça que já tem orla traseira deve conservar a variante.
3. Numa cópia fictícia anterior com os avisos, selecionar o artigo e usar «Aplicar orlas da costa inset». Conferir o desaparecimento dos avisos das peças corrigidas. Desfazer com Ctrl+Z.
4. Em Auto, selecionar o artigo e clicar repetidamente no mesmo vão até chegar à costa. Experimentar com uma prateleira e um bloco interior. Testar também os modos Artigo, Zona e Peça.
5. Na zona, procurar «+ Varão extraível». Cancelar a pesquisa e confirmar que nada foi inserido. Repetir, selecionar uma ferragem unitária fictícia e conferir uma unidade no custeio e o sentido frente–trás. Verificar que o cesto saiu dos atalhos.
6. Com uma peça selecionada, confirmar «Conferir peças» no topo do painel direito e comparar com o botão da barra inferior. Com dois artigos elegíveis, abrir «Editar vários módulos» à esquerda em Projeto. Cancelar sem aplicar.
7. Na Biblioteca, criar uma variante de um modelo guardado. Abrir a cópia pelo lápis, alterar e atualizar apenas a variante. Conferir que o original está intacto.

## 3D 12.15g — «LED por baixo» da prateleira (18-12-2026)

Correr pelo VS Code (`python -m app.main`), num orçamento de testes (261226_02) ou num projeto fictício.

1. Orçamentos › abrir o orçamento › «Configurar 3D». Confirmar no cabeçalho «3D 12.15g».
2. Inserir um roupeiro de 1 porta e clicar numa prateleira amovível. No painel da direita, em Parâmetros, tem de aparecer «LED por baixo: Não | Sim» ao lado de «Varão por baixo», em «Não».
3. Escolher «Sim». No 3D aparece a fita por baixo da prateleira, a toda a largura menos 10 mm de cada lado, a 50 mm da frente. No painel passam a existir «Ficha LED» e «Configurar sistema LED».
4. Abrir «Ficha LED»: uma calha com o comprimento do vão menos 20 mm (num vão de 882 mm, 862 mm), descrita como «calha por baixo de prateleira», 1 transformador, cabos e sensor por artigo.
5. Pôr também «Varão por baixo: Sim». Ficam os dois por baixo da mesma prateleira e a ficha LED continua com uma só calha.
6. Dividir uma zona na horizontal com «Prateleira fixa», clicar nessa prateleira e ligar «LED por baixo». A ficha LED passa a ter duas calhas.
7. Simular. O LED sai como «opção LED» em item separado (calhas ao metro, cabo por calha, transformador, sensor e rasgo CNC); no móvel não entra nenhuma calha. Em «Configurar sistema LED», mudar para «Incluído no móvel» e simular outra vez: as mesmas linhas passam para o móvel.
8. «Gravar dados e 3D», fechar e voltar a abrir: as duas prateleiras continuam com «Sim» e a fita desenhada.
9. Abrir um desenho anterior a esta revisão e clicar numa prateleira: «LED por baixo» está em «Não» e o preço não muda.
10. Canto cego (Biblioteca): numa meia prateleira ligar «LED por baixo» e confirmar que a fita só acompanha a meia largura.
11. Num item com uma linha do custeio mexida à mão, ligar o LED numa prateleira e «Atualizar no Martelo»: o Martelo avisa que o custeio foi alterado e não mexe nas linhas.

## 3D 12.15h — LED por baixo: profundidade, rasgos e arrastar a fita (18-12-2026)

1. «Configurar 3D» pelo VS Code; no cabeçalho «3D 12.15h». Roupeiro de 1 porta, clicar numa prateleira, «LED por baixo: Sim».
2. Aparece «LED: profundidade (frente:trás)» com 50mm:1. Clicar em «1:0»: a fita vai para trás; «0:1»: à frente; «1:1»: a meio. Com «LED por baixo: Não» o campo desaparece.
3. Simular e abrir a opção LED: há «Rasgo LED» com os metros da calha e «Passagem de fio» desde a prateleira até ao topo do roupeiro.
4. No 3D, clicar na fita (não na prateleira). Em Arestas só aparecem «esquerda» e «direita», com o título «Arestas da fita LED».
5. Arrastar a pega da esquerda para fora: a pega fica amarela ao encostar à lateral (íman) e vermelha se passar. Arrastar para dentro: verde. A prateleira não mexe.
6. Abrir «Ficha LED»: a calha tem o comprimento novo. Gravar, fechar e reabrir: a fita mantém o comprimento.

## 3D 12.15i — Altura A de um módulo dentro de uma zona (18-12-2026)

1. «Configurar 3D» pelo VS Code; no cabeçalho «3D 12.15i». Abrir um artigo com módulos em colunas (ex.: RP_06 com «|| 900mm:2:2») e clicar num dos módulos.
2. Em «Medidas desta zona», a «Altura A» já não está bloqueada; por baixo diz «a do artigo · pode encurtar». Escrever 2400 (num artigo de 2600) e Enter.
3. O módulo fica com 2400, encostado em baixo, e por cima aparece uma zona vazia de 200 mm. As outras colunas não mudam. Simular: o módulo entra com 2400.
4. Escrever 2300: a zona vazia passa a 300 mm. Escrever outra vez 2600: as zonas voltam a ser uma só.
5. Escrever 2700: aparece o aviso de que o máximo é a altura do artigo, e nada muda.
6. (12.15j) Encurtar outra vez para 2400. Aparece «Encostado: Em baixo | Em cima», em «Em baixo». Clicar «Em cima»: o módulo sobe e a zona vazia de 200 mm passa para baixo. Mudar a altura para 2300 com o módulo em cima e voltar a «Em baixo». Escrever 2600: as zonas juntam-se.

## 3D 12.15k — Mover um módulo dentro de uma zona (18-12-2026)

1. «Configurar 3D» pelo VS Code; no cabeçalho «3D 12.15k». Abrir o RP_06 do 261267_01 e clicar no módulo de 500 × 140 (zona 3/5), em vista de planta.
2. No painel, por baixo de «Medidas desta zona», há a secção «Mover o módulo» com «Frente (+) / trás (−)» e «Direita (+) / esquerda (−)».
3. Com o módulo «À frente», escrever −100 em «Frente (+) / trás (−)» e Enter: o módulo recua 100 mm, com as mesmas medidas (2392 × 500 × 140). A linha por baixo diz «à frente: 100 mm para dentro».
4. Escrever −460: fica encostado atrás (600 − 140 = 460). Escrever −500: passa 40 mm para fora da zona, atrás, e a linha diz «40 mm para fora».
5. Escrever 50 em «Direita (+) / esquerda (−)»: o módulo anda 50 mm para a direita; os módulos vizinhos e a divisão «970mm:500mm:500mm:20mm:1» não mudam.
6. Simular antes e depois de mover: as peças e o preço são os mesmos.
7. «Repor a posição»: o módulo volta ao sítio e os dois campos ficam a 0. Gravar, fechar e reabrir com um deslocamento: mantém-se.

## 3D 12.15l — Recorte de pilar: pés no 3D e canto do «L» (18-12-2026)

1. «Configurar 3D» pelo VS Code; no cabeçalho «3D 12.15l». Abrir o RP_06 do 261267_01 e escolher o módulo com o recorte de pilar (pilar 250 × 250, à esquerda).
2. Sem portas e sem rodapé à frente, vêem-se os pés por baixo do fundo. O pé de trás do lado do pilar aparece encostado ao pilar, do lado de dentro, e não dentro dele.
3. Tirar o recorte de pilar e voltar a inseri-lo: os pés mantêm-se nos dois casos (antes desapareciam todos ao inserir).
4. Olhar de cima (planta) para o canto do «L»: a peça da frente vai até à face de fora da peça de lado e tapa-lhe a espessura; não fica quadrado aberto no canto.
5. Mudar o pilar para o canto direito: o mesmo, em espelho.
6. «Conferir peças»: «Recorte pilar (frente)» tem de largura a largura do pilar menos a lateral mais 19 mm (pilar de 250 com lateral de 19: 250).

## 3D 12.15m — Recorte de viga: canto do «L» fechado (18-12-2026)

1. «Configurar 3D» pelo VS Code; no cabeçalho «3D 12.15m». Num roupeiro, inserir «Recorte de viga» (altura 300, profundidade 300).
2. Ver de lado: a peça da frente desce até à face de baixo da peça de baixo e tapa-lhe a espessura; não fica quadrado aberto no canto.
3. «Conferir peças»: «Recorte viga (frente)» tem de largura a altura da viga menos o teto mais 19 mm (viga de 300 com teto de 19: 300).

## 3D 12.15n — Pés juntos à mão fora do custeio e aviso do recorte (18-12-2026)

1. «Configurar 3D» pelo VS Code; no cabeçalho «3D 12.15n». Abrir o 261267_01, separador RP_02.
2. «Simular»: já não aparecem «Pés por módulo · desenho 20 / custeio 16» nem «Pés niveladores · FER0198 ausente do custeio».
3. Na simulação, o módulo aberto «MOD_ABERTO_6_PRAT_AMOV» tem uma linha FER0198 «PE NIVELADOR ILHARGA» com 4 unidades; os outros módulos continuam com 4 pés FER0058 cada.
4. Separador RP_06: o aviso «tem recorte de pilar/viga — as peças atravessadas aparecem recortadas no 3D…» já não aparece na lista de avisos.

## 3D 12.15o — Fechadura, avento, pendurais e ligadores juntos à mão no custeio (18-12-2026)

1. «Configurar 3D» pelo VS Code; no cabeçalho «3D 12.15o». Num roupeiro de 2 portas de ensaio (orçamento de testes 261226_02), clicar nas portas e, em uniões, juntar «Fechadura».
2. «Simular»: há uma linha da fechadura com 2 unidades (uma por porta) e não aparece «… ausente do custeio».
3. Clicar numa lateral e juntar «Nivelador oculto (conj.)». Simular: 1 unidade na simulação.
4. Num módulo com gavetas com puxador e num fundo «+PES», simular antes e depois: as quantidades de puxadores e de pés não mudam (não repetem).
5. Com sensor S41 numa porta: continua a ser contado só pelo sistema LED.

## 3D 12.15p — «Atualizar todos» com custeio diferente e desenho igual (18-12-2026)

1. Fechar a janela «Configurar 3D» e voltar a abrir pelo VS Code; no cabeçalho «3D 12.15p». Abrir o 261267_01.
2. «Simular» (todos): nos RP_02 a RP_05 já não aparece «Pés por módulo · desenho 20 / custeio 16»; continua «Preço gravado … → simulado …» enquanto não se atualizar.
3. Sem mexer em nenhum desenho, clicar «Atualizar todos». Para cada um dos RP_02 a RP_05 aparece a confirmação com «Preço unitário X → Y» (o gravado e o de hoje). Confirmar.
4. No fim, os quatro artigos aparecem como «atualizado»; o RP_06 e os que não mudaram de preço aparecem como «Sem alterações no desenho · mantido».
5. No Martelo, Custeio do RP_02: há a linha FER0198 «PE NIVELADOR ILHARGA» com 4 unidades, e o preço do item é o novo.
6. «Simular» outra vez: já não há «Preço gravado → simulado». «Atualizar todos» outra vez: todos «mantido».

## Base nova do iMos `imos_LE2`: desenho de frentes e obras com o mesmo número interno (22-12-2026)

O `DIR_ID` guardado na obra só é único dentro de uma base do iMos: 17 números são de obras diferentes na `imos_LE` e na
base nova. O Martelo passa a aceitá-lo só quando o número da obra (antes do primeiro «_») é o mesmo. Nas encomendas novas,
o desenho de frentes é `FOLGAS_FRENTES_STD`, exceto na `imos_LE`, que continua com `FOLGAS_FRENTES_2022`.

1. **Configurações** → **Ligação iMos** → **Base de dados** = `imos_LE2` → **Testar ligação e permissões** → **Guardar
   configuração**. A definição é de todos os PCs que usam a mesma base do Martelo: testar no Martelo de desenvolvimento.
2. iX Organizer ligado à `imos_LE2`.
3. **Produção** → obra de ensaio com `APAGAR` no cliente simplex → **Funções** → **Criar Encomenda IMOS…** → criar e abrir.
   Esperado: a encomenda aparece no Organizer em `LANCA_ENCANTO` / ano / cliente, com o desenho de frentes `FOLGAS_FRENTES_STD`.
4. Repor a **Base de dados** em `imos_le`.

## `imos_LE` e `imos_LE2` ao mesmo tempo: o Martelo escolhe a base em cada obra (23-12-2026)

As obras em curso acabam-se na `imos_LE`; as novas fazem-se na `imos_LE2`. Em cada obra o Martelo descobre onde a encomenda
foi **feita** (número interno a partir de 20001 = `imos_LE2`) e usa essa base em: Abrir no iX CAD, Lista Material_IMOS,
Lista Material Integrada e Gerar listas iMOS. A **Base de dados** da Ligação iMos passa a dizer só onde nascem as
encomendas **novas**.

Ao abrir uma obra, se o iX do PC estiver ligado à outra base, o Martelo pergunta, espera que o iX CAD e o Organizer fechem,
muda a linha `IMOSDB_DATABASE` do `%APPDATA%\imos AG\iX CAD 2025\config\IMOS.INI` e abre a obra. O original fica em
`IMOS_ANTES_DO_MARTELO.INI`. Um nome que já exista na outra base não se pode criar (a pasta dos desenhos é a mesma).

Testar no Martelo de desenvolvimento, com **Base de dados** = `imos_LE2` e o iX ligado à `imos_LE2`:

1. **Gerar listas iMOS** na obra `1367_01`. Esperado: «na base imos_LE». Na `1367_02`: «na base imos_LE2».
2. **Abrir no iX CAD** a `1367_01`. Esperado: diz que é da `imos_LE` e pergunta se liga o iX; pede para fechar o iX CAD e o
   Organizer; abre o iX e a obra. No Organizer não existe o `PRF_FENOLICO_4,2X13` (está na `imos_LE`).
3. **Abrir no iX CAD** a `1367_02`. Esperado: o mesmo, de volta à `imos_LE2`.
4. Responder **Não** na pergunta: nada muda e a obra não abre.
5. **Criar Encomenda IMOS…** com o nome `2136_01_26_JF_VIVA`. Esperado: bloqueado, «já existe na base imos_LE».

## Lista Material Integrada: aviso de orla em corte em ângulo (sutado) (24-12-2026)

Quando uma aresta cortada em ângulo leva orla, o iMos dá a medida de corte umas décimas mais curta e a CNC corta recuado do
vértice. A Lista Material Integrada passa a avisar, em qualquer ângulo, ao ler o iMos (gerar, abrir e «Atualizar do iMos»). É só
uma chamada de atenção: a medida **não** é corrigida na lista. O que se ignora fica gravado na lista, peça a peça, e só volta a
ser perguntado se mudar a definição de peça, a orla ou o ângulo. A definição sem orla só é sugerida se existir na base da obra.
Decisões e regra: `avisos_sutado` em `lista_material_integrada_service.py`.

Testar no Martelo de desenvolvimento, com uma obra da Produção cujo **Nome Enc IMOS IX** seja `APAGAR_05` (base `imos_LE2`):

1. **Produção** → escolher a obra → **Lista Material Integrada**. Esperado: janela «Orla em corte em ângulo» com 2 peças do
   artigo `7`, definição `LT_2101`, sugestão `LT_0101`: a `10350` (ESQ a 18,2°, Larg 0,05 mm) e a `10351` (ESQ a 26,8°,
   Larg 0,12 mm). A `10348` (já com `LT_2000`) não aparece.
2. Carregar em **Vou alterar no CAD**. Esperado: lembra que é preciso gravar e gerar o CAM outra vez; se a lista ainda não
   existia, não é criada nem abre; se já existia, abre como estava gravada.
3. Abrir outra vez, tirar o visto à `10351` e carregar em **Ignorar**. Esperado: a lista abre. No separador **Revisor** há 2
   avisos «Orla em corte em ângulo» (nunca erros); o da `10350` diz «Ignorada por … em …».
4. **Atualizar do iMos** → **Sim**. Esperado: pergunta só pela `10351`. Carregar em **Ignorar**.
5. **Atualizar do iMos** outra vez, e fechar e abrir a lista. Esperado: já não pergunta; os 2 avisos continuam no Revisor.
6. No iX CAD, mudar a definição da `10350` para `LT_0101`, gravar, gerar o CAM e **Atualizar do iMos**. Esperado: não pergunta e
   o aviso da `10350` sai do Revisor. Com outra definição que ainda leve orla nesse lado (ex.: `LT_2100`), volta a perguntar.
7. Sem sugestão: pôr orla só num dos dois lados em esquadria de uma `LT_2101` (a sugestão seria `LT_2001`, que não existe).
   Esperado: o aviso aparece com a coluna «Definição sugerida» vazia.
8. Com a lista aberta para editar noutro PC, abrir **só para ver**. Esperado: não pergunta nada; os avisos veem-se no Revisor.

## Consultar e criar placas (24-12-2026)

**Produção → Funções → Consultar e criar placas…** mostra, numa linha por placa, se ela existe no iMos (`imos_LE2`), no
Woodstore, no PHC e nas Matérias-Primas, mesmo com nomes diferentes. Se não existir, propõe o nome, prepara o pedido à Dulce (para
colar no Teams) e grava um ZIP em `I:\Library\ImportExport\ZIP`, que se importa à mão no Organizer. Só lê as bases de dados.
A mesma janela abre na Lista Material Integrada, com o botão direito num material.

Regras do nome em `app/domain/placas_nomes.py`; leitura, sugestões e ZIP em `app/services/criar_placas_service.py`. O botão do ZIP
precisa do acesso **Criar placas iMos** (nasce desligado; ligar ao Paulo e ao Pedro).

Testar no Martelo de desenvolvimento, com a ligação ao WoodStore preenchida em **Configurações → Caminhos do Sistema**. Entrar com
`admin`, ou ligar primeiro o acesso em **Configurações → Utilizadores e Acessos**:

1. **Produção → Funções → Consultar e criar placas…**, sem escolher obra. Esperado: ao fim de uns 10 segundos aparece a lista, com
   cerca de 1 690 placas.
2. Em **Pesquisar** escrever `h1180 19`. Esperado: `AGL_MLM_CARVALHO_HALIFAX_H1180/ST37_19MM`, com «sim» em IMOS, Woodstore e PHC.
   Clicar nela: aviso a vermelho «Já existe no iMos» e os dois botões de baixo desligados.
3. Mudar a **Espessura** para `22`. Esperado: Descrição 1 `AGL_MLM_CARVALHO_H1180/ST37_22MM`, nome `AGL_MLM_CARV_H1180ST37_22MM`,
   pasta `AGLOMERADO\MELAMINAS\22MM` e aviso «Falta também em: PHC, Woodstore».
4. **Pedido à Dulce… → Copiar e fechar** e colar no Teams (sem enviar). Esperado: PHC e Woodstore, com o Material code igual à
   Descrição 1.
5. Pesquisar `h3430 8` e escolher `AGL_MLM_PINHO_ALAND_H3430/ST22_8MM`. Esperado: «Já existe no PHC e no Woodstore. Só falta no
   iMos.», referência `FM01149` e cor `EG_H3430_ST22`.
6. **Criar ZIP para o iMos… → Sim**. Esperado: `AGL_MLM_PINH_H3430ST22_08MM.zip` em `I:\Library\ImportExport\ZIP`.
7. No Organizer, ligado à `imos_LE2`: **Integração → Importar**, escolher o ZIP e confirmar que só aparece esta placa. Depois de
   importar, mudá-la da pasta «Importar» para `_LANCA_ENCANTO\AGLOMERADO\MELAMINAS\08MM`.
8. Na janela, **Atualizar** e pesquisar `h3430 8`. Esperado: «sim» também no IMOS, e já não deixa criar outra.
9. Numa **Lista Material Integrada**, botão direito num material, no separador das Placas e na grelha das Peças →
   **Consultar / criar esta placa…**. Esperado: a janela abre já com esse material.
10. Entrar com um utilizador sem o acesso. Esperado: consulta e pedido funcionam; o botão do ZIP está desligado e diz porquê.
11. Sem ligação ao Woodstore (na base de desenvolvimento, sem a ligação preenchida). Esperado: a consulta funciona, mas o
    pedido e o ZIP ficam desligados, porque a Descrição 1 tem de ser igual ao Material code do Woodstore.

### Textura nova dentro do ZIP (24-12-2026)

Quando a referência ainda não tem cor no iMos e há uma imagem dela em `I:\Library\IVIS`, a janela propõe uma **cor nova** e o ZIP
leva a placa, a cor, a imagem (mais leve) e o DWG. Código em `app/services/textura_imos_service.py`. O DWG é feito pelo iX CAD do
próprio PC (uns 3 segundos), por isso o PC tem de ter o iX CAD instalado. Nada se grava na biblioteca: é o Organizer que lá põe os
ficheiros ao importar.

1. **Produção → Funções → Consultar e criar placas…** e pesquisar `m6226 19`. Escolher `AGL_MLM_CARVALHO_M6226/NTL_19MM`.
   Esperado: em **Cor**, `INNOVUS_M6226_NTL · nova, com a imagem IN_M6226.jpg`, com a madeira ao lado e «Veio ao alto na imagem».
2. **Criar ZIP para o iMos…**. Esperado: o resumo diz «Cor: INNOVUS_M6226_NTL (nova, com a imagem IN_M6226.jpg)». Carregar em
   **Sim**. Esperado: `AGL_MLM_CARV_M6226NTL_19MM.zip` em `I:\Library\ImportExport\ZIP`.
3. No Organizer, ligado à `imos_LE2`: **Integração → Importar**. Esperado: só esta placa e esta cor. Importar e mudar a placa da
   pasta «Importar» para `_LANCA_ENCANTO\AGLOMERADO\MELAMINAS\19MM`.
4. Fechar e abrir o Organizer e o iX CAD. Esperado: a cor mostra a madeira e, aplicada numa peça, o veio fica ao comprimento.
5. Na janela, pesquisar `b3768 22`. Esperado: propõe a cor que a casa já usa no branco, e não uma nova.
6. **Escolher imagem…** com uma imagem do fornecedor. Esperado: a cor nova passa para o topo com essa imagem; os nomes que já
   tinham sido acertados à mão ficam na mesma.
7. Num PC sem iX CAD. Esperado: **Escolher imagem…** desligado, com a razão na dica; o resto funciona como antes.

## Criar Encomenda IMOS: base de dados à vista e janela mais alta (25-12-2026)

A primeira linha de «Onde vai ser criada» diz a **base de dados** da ligação com que a encomenda vai ser gravada, e a pergunta
de confirmação repete-a. Se a ligação falhar, a linha fica a vermelho com «não confirmada» e não se pode criar. A tabela de
baixo mostra as 14 linhas; num ecrã baixo a parte de cima ganha barra e os botões vêem-se sempre.

Testar sem criar nada:

1. **Configurações → Ligação iMos**: ver o nome em **Base de dados** (não mudar).
2. **Produção**: escolher uma obra ainda sem encomenda no iMos → **Funções → Criar Encomenda IMOS…**. Esperado: a primeira linha é
   **Base de dados**, a negrito, com esse mesmo nome e «ligação confirmada». Vêem-se as cinco linhas, sem barra.
3. Olhar para «O que vai ser gravado na encomenda». Esperado: vê-se tudo até à linha **Email**, e não há espaço vazio por baixo da
   caixa do nome.
4. **Verificar de novo**. Esperado: a linha da base mantém-se, com «ligação confirmada».
5. **Criar no IMOS**. Esperado: a pergunta começa por «Base de dados: …». Responder **Não**: nada é criado.
6. Num portátil, ou com o Windows a 125% ou 150%, abrir a mesma janela. Esperado: **Criar no IMOS** e **Fechar** à vista.

## Correções da auditoria geral (27-12-2026)

Correções feitas depois da auditoria geral de 26-12-2026 (antes da 1.0.45): contas do custeio, vários utilizadores ao mesmo
tempo, entradas e pastas, e melhorias baratas do configurador 3D («3D 12.16a»). Os números são os dos achados da auditoria.
**Leva a migração 126** (alarga as duas colunas do desperdício das linhas de custeio; não apaga nada): tem de ser aplicada antes
de se usar este código, senão o login mostra «A base de dados ainda não foi atualizada para esta versão».

Decisões do Paulo de 26-12: abrir «Itens» ou «Custeio» com custos por atualizar só avisa (substitui a de 14-12); no custeio o
desperdício é sempre percentagem (0,5 = 0,5 %).

Nada disto foi visto na aplicação a correr: os guiões abaixo são para o Paulo testar.

### Grupo B — Vários utilizadores: ficheiros partilhados, versão e ligação (achados 8, 9, 10, 11)

Testes vizinhos: `429 passed`. Ficheiros novos: `app/services/ficheiro_partilhado.py`, `tests/test_auditoria_concorrencia_ficheiros.py`, `tests/test_auditoria_versao_base.py`.

| Achado | O que mudou |
|---|---|
| 8 | Equivalências e «Decisões»: se o ficheiro existe e a leitura falha, **não se grava**; aparece aviso na linha de estado. |
| 9 | Ao gravar a lista (da obra e geral), o programa confere se outro colega gravou entretanto; se sim, **recusa** e diz quem e a que horas. |
| 9 | Trinco: validade de 12 h passa a **2 h**, renovada em cada gravação; botão **«Tomar a edição»** com confirmação. Se não se conseguir trancar, abre só para ver. |
| 9 | Ficheiro temporário com o nome do PC e do processo. |
| 10 | No login, aviso se a versão do programa não bate com a da base (não bloqueia). |
| 11 | Tempos-limite na ligação à base: 10 s a ligar, 120 s a ler e a escrever. |

**Limites a saber**
- «Tomar a edição» na lista geral: a janela fecha e é preciso reabrir para editar.
- A conferência «alguém gravou entretanto» é por janela aberta; o ecrã das listas arquivadas, se ler o mesmo ficheiro, refresca a marca.
- O arquivo do V2 (`app/services/v2_arquivo_service.py:217`) ficou sem tempos-limite.
- Os cliques dos botões novos não têm teste automático; só o serviço por baixo.

#### Guiões de teste
**8 — Equivalências**
1. Produção → abrir uma obra → Lista Material Integrada → Ferragens → botão direito numa ferragem → «Trocar por equivalente» → escolher um artigo.
2. Esperado: a troca fica feita; a linha de estado diz «Trocada: …».
3. Abrir `_LISTA_GERAL\EQUIVALENCIAS_FERRAGENS.json`: os pares antigos continuam lá e há mais um.

**9 — Dois PCs na mesma lista**
1. PC 1 e PC 2: abrir a Lista Material Integrada da mesma obra. No PC 2, na caixa «Lista em uso», escolher «Tomar a edição» e confirmar.
2. PC 2: mudar uma célula e Gravar. Esperado: grava.
3. PC 1: mudar outra célula e Gravar. Esperado: aviso «A lista foi gravada por … às … depois de a abrir. Não foi gravada por cima.»
4. PC 1: fechar e reabrir. Esperado: vê-se a alteração do PC 2.
5. Repetir em Ferragens → «Lista geral» → «Gravar a lista geral».

**9 — Trinco**
1. PC 1: abrir a lista de uma obra e deixá-la aberta.
2. PC 2: abrir a mesma. Esperado: caixa «Lista em uso» com três botões com tooltip: «Abrir só para ver», «Tomar a edição», «Cancelar».
3. Lista geral: com o PC 1 a editar, abrir no PC 2. Esperado: abre só para ver, com o botão «Tomar a edição» no rodapé. Carregar → confirmar → a janela fecha → reabrir: já se pode editar.

**10 — Aviso de versão** (na base de desenvolvimento)
1. Entrar no Martelo normalmente. Esperado: nenhum aviso.
2. Na `martelo_v3_dev`: anotar `SELECT version_num FROM alembic_version`, mudar para `20270101_999`, entrar. Esperado: «Este computador tem uma versão antiga do Martelo (x.y.z). Atualize antes de trabalhar.» e o Martelo abre.
3. Mudar para uma revisão antiga e entrar. Esperado: «A base de dados ainda não foi atualizada para esta versão. Fale com o Paulo.»
4. Repor o valor anotado.

**11 — Tempos-limite**
1. Uso normal (entrar, abrir orçamento, «Atualizar Custos»): tudo igual.
2. Com o Martelo aberto, desligar o cabo de rede e abrir um menu. Esperado: erro ao fim de, no máximo, 2 minutos, em vez de «Não responde» sem fim.


### Grupo C — Entradas e pastas (achados 16, 19, 23 e pequenos)

Testes vizinhos: `494 passed`. Ficheiros novos: `app/ui/helpers/abrir_link.py`, `tests/test_auditoria_nome_cliente_pasta.py`, `tests/test_auditoria_eliminar_obra.py`, `tests/test_auditoria_importacoes.py`, `tests/test_auditoria_pequenos.py`.

| Achado | O que mudou |
|---|---|
| 16 | O nome do cliente é limpo antes de entrar no nome da pasta (`\ / : * ? " < > |`, tabs e quebras de linha passam a `_`). 16 nomes normais dão exatamente o mesmo de antes (teste). |
| 16 | O nome abreviado com esses caracteres passa a ser recusado com mensagem, em Novo Processo e Clientes. |
| 19 | Eliminar obra: primeiro sai o registo, só depois a pasta. A confirmação diz quantas ocorrências (tickets) se perdem. |
| 23 | Importador de matérias-primas: pára se faltar a coluna da referência, descrição ou preço; célula que não é número é erro da linha; negativos são erro; referência repetida dá aviso; um só commit no fim; ficheiro que não é Excel tem mensagem clara. |
| 23 | Preços dos catálogos: «1e3», «12mm», «0x10» deixam de virar preço. |
| 32 | Link da matéria-prima só abre páginas web (`http`/`https`). |
| 30 | Formatadores não rebentam com números infinitos; regras de quantidade com mais de 500 caracteres dão mensagem em vez de erro. |

**Para o Paulo validar**
1. `Casa & Jardim Lda.` passa a `CASA_&_JARDIM_LDA` (sem o ponto final). O Windows já cortava esse ponto ao criar a pasta, por isso a pasta no disco é a mesma.
2. Eliminar obra: se a pasta tiver um nome inesperado, não existir ou estiver fora da pasta base, o programa avisa e sai **sem apagar nada** (decisão do Paulo a 27-12). Só quando a pasta passa nas verificações e depois falha ao apagar (ficheiro em uso) é que o registo já saiu e a pasta fica, com aviso.
3. Importador: as linhas com erro são saltadas e as boas gravam-se. Se preferires «um erro cancela tudo», é dizer.
4. Catálogos: «7.94 €/m2» e «1,5 EUR» numa célula de preço leem-se como 7,94 e 1,5 (decisão do Paulo a 27-12). Sem moeda («12mm», «7.94/m2») a célula continua a não ser preço.
5. Não feito: escapar o `_` na pesquisa (hoje `JF_VIVA` também encontra «JF VIVA», o que até dá jeito).

#### Guiões de teste
**16 — Nome do cliente na pasta**
1. Clientes → «Clientes Temporários» → criar um cliente com nome abreviado `TESTE/AUD`. Esperado: aviso de caracteres que não podem entrar no nome de uma pasta.
2. Abrir um orçamento antigo de um cliente normal (ex.: JF_VIVA) → «Abrir pasta». Esperado: abre a mesma pasta de sempre.

**19 — Eliminar obra** (com uma obra de teste)
1. Produção → escolher a obra → Ocorrências → registar 2 tickets.
2. Produção → «Eliminar» → «Pasta e registo» → Sim. Esperado: a confirmação final diz «ATENÇÃO: esta obra tem 2 ocorrência(s) (tickets)…».
3. Numa obra sem tickets, a confirmação não fala de ocorrências.
4. Abrir um Excel da pasta de outra obra de teste e eliminar «Pasta e registo». Esperado: «O registo da obra foi eliminado, mas a pasta NÃO foi apagada e continua no servidor: …».

**23 — Importador de matérias-primas** (linha de comandos, sempre com `--dry-run`)
1. Cópia do Excel sem a coluna PRECO_TABELA. Esperado: «O Excel não tem a(s) coluna(s) obrigatória(s): PRECO_TABELA…».
2. Cópia com um preço `abc`, um comprimento `-100` e uma Ref_LE repetida. Esperado: erros por linha e aviso da referência repetida.
3. Um `.txt` com o nome mudado para `.xlsx`. Esperado: «O ficheiro não é um Excel válido (.xlsx/.xlsm).»

**Link da matéria-prima**
1. Matérias-Primas → editar um material → Link: `C:\Windows\System32\calc.exe` → «Abrir». Esperado: não abre; «Só se abrem páginas web…».
2. Link `www.egger.com` → «Abrir». Esperado: abre o navegador.

**Regras de quantidade**
1. Colar uma expressão com mais de 500 caracteres. Esperado: «Expressão demasiado longa (máximo 500 caracteres)».
2. `CEIL(COMP/500)` continua a dar 4 para COMP = 2000.


### Grupo D — Configurador 3D, revisão «3D 12.16a»

Verificado: ensaio do ecrã (`tests/ensaio_configurador_qt.py`) OK; `161 passed` nos testes do configurador; sintaxe dos JS conferida.
Ficheiros: `app/ui/assets/configurador/app.js`, `martelo.js`, `index.html`; `docs/CONFIGURADOR_3D_CODEX.md` (secção nova); `tests/ensaio_configurador_qt.py`.

| Melhoria | O que mudou |
|---|---|
| Modo cliente | Botão «Modo cliente» em cima, à direita, e tecla **F9**. Esconde custo, margens, linhas de custeio, referências e preços de compra; fica só o preço. Desligado por omissão. |
| Botões no canto do 3D | «Portas abertas / fechadas», «Cotas», «↶» e «↷» (anular e refazer) no canto de cima, à esquerda, do desenho. |
| 2.º móvel encostado | «+ Artigo» e «Colar artigo» nascem encostados ao último, na mesma parede e elevação (antes a 300 mm). |
| Total em «Todos» | Quando há artigos por gravar, aparece «há N artigos por atualizar» e o total fica esbatido. |

**Limites a saber**
- **Ninguém viu ainda os botões num ecrã verdadeiro**: o ensaio corre sem janela. Ver se o grupo do canto tapa alguma cota.
- O modo cliente **não fica guardado**: ao reabrir a janela volta a desligado. Guardar por PC pede uma ação nova na ponte Python.
- No modo cliente, dois materiais com a mesma descrição ficam iguais nas listas (a referência sai).
- No separador «Variantes» fica à vista a «Estimativa local · total» (é um total de venda estimado). Diz se a queres escondida.
- Os itens já gravados que entram num rascunho pela primeira vez continuam a 300 mm uns dos outros.
- **A fonte `SIMULADOR_3D\src\` não foi tocada.** Depois do teu OK, copiam-se os 3 ficheiros (o `index.html` à mão, 6 sítios) para as duas árvores voltarem a ficar iguais.

#### Guiões de teste
Entrada: Orçamentos → abrir o 261226_02 → Itens → «Configurar 3D» → «Abrir projeto completo». No cabeçalho deve ler-se «3D 12.16a».

**Modo cliente**
1. Clicar no separador de um artigo e esperar pelo preço. Em baixo vê-se Peças, Ferragens, Custo, Margens, Linhas e «Conferir peças».
2. Clicar em «Modo cliente» ou carregar em F9. O botão fica vermelho.
3. Esperado: em baixo só o preço (e «Total × N» se a quantidade for maior que 1). Desaparecem «Custeio e peças ›», «Comparar / versão» e «Verificar orçamento 3D».
4. Clicar numa porta: as listas mostram só o nome do material ou da ferragem, sem «FER…» nem euros.
5. F9 outra vez: volta tudo.

**Portas, cotas, anular e refazer**
1. No canto de cima, à esquerda, do desenho há 4 botões pequenos.
2. «Portas abertas»: as portas fecham e o botão passa a «Portas fechadas». Outra vez: abrem.
3. «Cotas»: as medidas desaparecem; outra vez: voltam.
4. Mudar a «Largura L» de 1000 para 1200 → «↶»: volta a 1000 → «↷»: volta a 1200. O mesmo com Ctrl+Z e Ctrl+Y.

**Segundo móvel encostado**
1. «+ Artigo» duas vezes e depois «Todos». Esperado: os dois encostados, sem intervalo (vê-se bem na «Planta»).
2. Com um artigo suspenso (Elevação 400), «+ Artigo» cria o novo também a 400.

**Total em «Todos»**
1. Com artigos novos por gravar, clicar em «Todos». Esperado: «Total gravado · … · por atualizar», valor mais apagado e «há 2 artigos por atualizar».
2. «Criar / atualizar todos» e confirmar: o aviso desaparece.


### Grupo A — Erros de contas e custeio (achados 1, 2, 3, 4, 5, 6, 15, 18)

Testes vizinhos (213 ficheiros): `2131 passed` (a única falha era a constante da revisão, já subida para a 126).
Ficheiros novos: `alembic/versions/20261226_126_alargar_desperdicio_custeio.py`, `tests/test_auditoria_custeio_contas.py` (34 testes).

| Achado | O que mudou |
|---|---|
| 1 | QT 0 deixa de cobrar furação, rasgo, revestimento e operação manual. QT vazia continua a valer 1. |
| 2 | No custeio o desperdício é **sempre percentagem**: 0,5 = 0,5 % (antes era lido como 50 %). Vale para o cálculo, para o diálogo do acabamento e para a cópia da matéria-prima para a linha e para o ValueSet. O importador do Excel mantém a regra antiga, de propósito. |
| 3 | As duas colunas do desperdício passam a aguentar a placa inteira (`Numeric(12,4)`). **Migração 126 nova, por aplicar pelo Paulo.** |
| 4 | Trocar o material de uma linha Não-Stock esquece o desperdício guardado do material antigo. Mudar só o preço mantém-no. |
| 5 | Editar uma célula do custeio (ou colar do Excel) grava só o campo editado. |
| 6 | Abrir «Itens» ou «Custeio» **só avisa** «Custos por atualizar»; recalcula no botão. |
| 15 | «2.484,55» passa a ser lido como 2484,55. «2.400» é **recusado** com «Escreva 2400 ou 2,4» na coluna «Ajuste» dos Itens, nas células QT/Comp/Larg/Esp do custeio e no colar do Excel. |
| 18 | «Atualizar» de um item faz um só commit; se falhar a meio, o item fica como estava. |

**Efeitos a saber**
- Achado 6: depois de mexer no custeio de um item, a lista de Itens mostra os preços antigos e «Custos por atualizar» até se carregar em «Atualizar Custos». Antes atualizava sozinha. Nota-se sobretudo com itens do configurador 3D.
- Achado 15: o diálogo «Novo Item» e os diálogos de material e ValueSet continuam a ler «2.400» como 2,4 (preenchem os próprios campos com ponto; corrigir pede mexer nisso primeiro).
- 4 testes antigos, que fixavam o «recalcula ao abrir» de 14-12, foram ajustados à decisão de 26-12 (`test_recalculo_ao_abrir.py` ×2, `test_orcamento_items_page_import.py`, `test_relatorios_sem_recalcular.py`).
- Nada disto foi visto na aplicação a correr; a migração 126 não foi aplicada em nenhuma base.

#### Guiões de teste
**1 — QT 0.** Orçamento → item → Custeio do item. Numa peça com furação ou rasgo, pôr «QT und» = 0 e «Atualizar». Esperado: o custo de produção dessa linha fica 0. Repetir numa operação manual de 30 min: tempo e custo ficam 0.

**2 — Placa Não-Stock quase cheia.** Item com uma peça grande (ex.: 2400 × 2400 em placa 2800×2070 a 10 €/m², desperdício 0). Relatórios → marcar a placa como Não-Stock → «Atualizar Custos». Esperado: custo da placa 57,96 € (antes 93,60 €); repetir o «Atualizar» dá o mesmo.

**3 — Placa Não-Stock com peça pequena** (depois da migração 126). Item com uma só peça de 200×250 em placa 2800×2070 a 30 €/m², placa Não-Stock → «Atualizar Custos». Esperado: sem erro; custo da placa 173,88 €.

**4 — Trocar o material.** Linha com a placa A (10 %) marcada Não-Stock → «Atualizar Custos». Trocar o material para a placa B (15 %, normal) → «Atualizar Custos». Esperado: a linha fica com 15 %.

**5 — Dois colegas no mesmo item.** Abrir o mesmo item em dois PCs. PC 1: Comp da linha 5 de 2000 para 2400. PC 2, sem recarregar: Larg da mesma linha para 500. Recarregar nos dois. Esperado: Comp = 2400 e Larg = 500.

**6 — Só avisar ao abrir.** Orçamento em trabalho → custeio de um item → mudar uma quantidade → voltar a Itens. Esperado: os preços não mudam; a linha de estado diz «Custos por atualizar · …». Abrir «Custeio»: abre logo, com o mesmo aviso. «Atualizar Custos»: recalcula e o aviso desaparece.

**15 — Números com ponto.** Itens → coluna «Ajuste»: `-1.000` + Enter → não grava; «… tanto pode ser -1000 como -1. Escreva -1000 ou -1.» `-1.000,00` → grava −1000 €. Custeio do item → Comp: `2.400` → recusa; `12.5` ou `12,5` → aceita.

**18 — Um commit por item.** Não se vê no ecrã. «Atualizar Custos» num orçamento grande tem de dar os mesmos totais de antes.

**Nota sobre o achado 2.** A regra mudou em todo o custeio. 12 testes antigos que fixavam «0,20 quer dizer 20 %» foram ajustados (7 em `test_custos.py`, 4 em `test_orcamento_item_custeio_linha_service.py`, 1 em `test_custeio_linha_acabamento_dialog_import.py`), cada um com a nota da decisão de 26-12. Guião: no custeio de um item, numa linha de placa com 1 m² a 10 €/m², escrever 0,5 no desperdício → o custo da matéria-prima passa a 10,05 € (antes 15,00 €).

**Margem e desconto ficaram como estavam** (um valor abaixo de 1 ainda é lido como fração ao copiar da matéria-prima). Contei na base real, só leitura: em margens e descontos há **um único** valor entre 0 e 1, numa `margem_lucro_pct` de uma versão de orçamento; nas matérias-primas e nos ValueSets, nenhum. Fica para o Paulo decidir se quer a mesma regra aí.


## 27-12-2026 — Configurador 3D, revisão «3D 12.16b»

Pedidos do Paulo depois de ver a 12.16a. Só ecrã: custeio, preços e desenhos gravados ficam como estavam. Detalhe técnico em `docs/CONFIGURADOR_3D_CODEX.md` (secção «3D 12.16b»).
Ficheiros: `app/ui/assets/configurador/app.js`, `martelo.js`, `index.html`; `app/ui/dialogs/desenhos_3d_captura.py`; `app/ui/pages/orcamento_relatorios_page.py`; `app/services/versoes_postos.py`; `tests/ensaio_configurador_qt.py`; `tests/test_configurador_service.py`.

| Pedido | O que mudou |
|---|---|
| Botões do canto | Saíram «Portas abertas», «Cotas», ↶ e ↷ do canto do desenho. Ficam os da faixa de cima (também no modo cliente). |
| Ecrã de entrada | Orçamento sem artigos: «Começar por um modelo», com até 9 modelos da biblioteca (os seus primeiro) e «Móvel vazio». |
| Interiores prontos | 5 cartões: «Só prateleiras», «Maleiro + varão + 2 prateleiras», «2 varões + 2 prateleiras», «Maleiro + varão + bloco 3 gavetas», «Prateleiras + bloco 3 gavetas»: um clique põe o interior na coluna; «Aplicar a todas as colunas». Nos dois últimos, em baixo entra o módulo `BLOCO_3_GVT_INT` da Biblioteca (610 mm), numa zona só dele. |
| «Falta alguma coisa?» | Lembretes: porta sem puxador, roupeiro de abrir sem rodapé, coluna vazia, caixote sem frentes nem interior. Pastilha azul em baixo, à esquerda, e pergunta antes de criar / atualizar e antes do PDF «Desenhos 3D». |

**Limites a saber**
- O interior pronto **substitui tudo o que está na coluna**, incluindo a fita LED e as prateleiras fixas que a dividiam. Portas, frentes, laterais e ajustes ficam. Ctrl+Z desfaz.
- As alturas são as de fábrica (maleiro a 380 mm do topo, varão 70 mm abaixo, gavetas de 190 em 190 mm): acertam-se depois à mão.
- «Sem rodapé» só avisa em artigos com portas de abrir, com 1500 mm ou mais de altura e pousados no chão. «Coluna vazia» só avisa atrás de portas de abrir.
- No PDF «Desenhos 3D» contam os desenhos **gravados** nos itens, não o rascunho.
- A fonte `SIMULADOR_3D\src\` não foi tocada: copia-se depois do OK.
- Visto num navegador fora do Martelo (ecrã de entrada, cartões e pastilha). **Não visto:** a janela do Martelo e a pergunta dos Relatórios.

#### Guiões de teste
Entrada: Orçamentos → abrir o 261226_02 → Itens → «Configurar 3D» → «Abrir projeto completo». No cabeçalho deve ler-se «3D 12.16b».

**0 — Botões do canto**
1. Olhar para o canto de cima, à esquerda, do desenho. Esperado: não há botões.
2. Na faixa por cima do desenho: «Fechadas» fecha as portas, «Abertas» abre; «Cotas» esconde e mostra as medidas; ↶ e ↷ anulam e refazem.
3. Carregar em F9 (modo cliente). Esperado: a faixa de cima continua lá e os mesmos botões funcionam. F9 outra vez para sair.

**1 — Ecrã de entrada**
1. Abrir o «Configurar 3D» num orçamento sem itens (ou num orçamento de testes novo). Esperado: na área do desenho, «Começar por um modelo», com cartões (desenho, nome e «A × L × P: … mm»); os seus modelos aparecem primeiro; o último cartão é «Móvel vazio».
2. Clicar num modelo seu (por exemplo um `RP_2_PORTAS_…`). Esperado: o artigo aparece no desenho com as medidas do modelo, o painel desaparece e à esquerda há 1 artigo.
3. Ctrl+Z. Esperado: o artigo sai e o painel volta.
4. Clicar em «Móvel vazio». Esperado: um volume vazio de 2400 × 1000 × 600.
5. Com o painel à vista, «Ver a biblioteca toda ›». Esperado: abre o separador «Biblioteca», à esquerda.

**2 — Interiores prontos**
1. Biblioteca → inserir um roupeiro de 3 colunas (ou «+ Artigo» e «Dividir em colunas: 3»). Clicar no artigo. À direita, por baixo de «Interior», há «Interiores prontos» com 5 cartões, por esta ordem: «Só prateleiras», «Maleiro + varão + 2 prateleiras», «2 varões + 2 prateleiras», «Maleiro + varão + bloco 3 gavetas», «Prateleiras + bloco 3 gavetas» (já não há «Sapatos»).
2. Clicar em «2 varões + 2 prateleiras» sem escolher coluna. Esperado: nada muda e aparece «Há 3 colunas: clique dentro de uma no desenho, ou marque «Aplicar a todas as colunas»».
3. Clicar dentro da coluna do meio (modo «Zona», ou clicar até a zona ficar escolhida). Clicar em «2 varões + 2 prateleiras». Esperado: só essa coluna fica com maleiro, varão, prateleira a meio e 2.º varão; as outras colunas e as portas não mudam.
4. Ctrl+Z: a coluna volta ao que era. Ctrl+Y: volta a ter os 2 varões.
5. Na coluna da esquerda, «Maleiro + varão + 2 prateleiras». Esperado: maleiro e varão em cima e 2 prateleiras em baixo (a 300 e a 600 mm do chão da coluna).
6. Passar o rato pelo cartão «Maleiro + varão + bloco 3 gavetas». Esperado: a dica diz «…entra o módulo «BLOCO_3_GVT_INT» da sua biblioteca (610 mm de altura)…». Se a Biblioteca não tiver esse modelo, os dois cartões com bloco aparecem apagados e o clique só avisa.
7. Clicar no artigo, marcar «Aplicar a todas as colunas» e clicar em «Maleiro + varão + bloco 3 gavetas». Esperado: cada coluna fica com o gaveteiro em baixo (laterais, teto, fundo, 3 gavetas, recuado 75 mm da frente, 610 mm de altura, à largura da coluna) e maleiro + varão por cima; as portas não mudam. Um só Ctrl+Z desfaz as 3 colunas. Desmarcar a caixa no fim.
8. Clicar numa coluna (na zona de cima ou no próprio gaveteiro) e em «Prateleiras + bloco 3 gavetas». Esperado: só essa coluna muda: gaveteiro em baixo (um só, não dois) e prateleiras por cima. Depois «Só prateleiras»: o gaveteiro sai e a coluna fica só com prateleiras.
9. Num roupeiro montado com um módulo da biblioteca por coluna (com portas): clicar no módulo de uma coluna e em «Só prateleiras». Esperado: só o interior desse módulo muda; as portas do módulo ficam.
10. «Preço de …». Esperado: o preço reflete o interior novo, como se as peças tivessem sido postas uma a uma.

**3 — «Falta alguma coisa?»**
1. Roupeiro de 2 portas completo (com rodapé, puxador e interior). Esperado: em baixo, à esquerda, só a pastilha dos avisos; não há pastilha azul.
2. Clicar nas portas → nas ferragens, desligar o puxador. Esperado: pastilha azul «Falta alguma coisa? (1)»; clicar nela mostra «… : 2 portas sem puxador»; clicar na linha escolhe as portas.
3. Voltar a ligar o puxador e escolher o tic-tac ou o «J» fresado. Esperado: o lembrete desaparece.
4. Janela «Peças do artigo» → desligar o rodapé. Esperado: «… : roupeiro de abrir sem rodapé». Ligar «Pés». Esperado: passa a «… : sem rodapé (tem pés à vista) — só para lembrar». Voltar a ligar o rodapé.
5. Escolher a zona e apagar as peças do interior (Del). Esperado: «… : coluna vazia (… × … mm) — falta o interior?».
6. Tirar as portas. Esperado: «… : caixote sem frentes nem interior». Pôr uma prateleira. Esperado: sem lembretes (roupeiro sem portas é normal).
7. Com um lembrete ativo (por exemplo, portas sem puxador), clicar em «Criar … no Martelo» (ou «Atualizar …»). Esperado: janela «Falta alguma coisa?» com a lista e os botões «Voltar» e «Continuar mesmo assim». «Voltar»: nada é gravado e em cima lê-se «Nada gravado: reveja o desenho.». Repetir e «Continuar mesmo assim»: segue como antes (nome do item, preço, confirmação).
8. Gravar um item com um lembrete (por exemplo sem puxador). Fechar o 3D → Relatórios → «Exportar Desenhos 3D». Esperado: pergunta «Desenhos 3D — falta alguma coisa?» com a lista. «Voltar»: não cria PDF e a linha de estado diz «Desenhos 3D: PDF não gerado (voltou para rever os desenhos).». Repetir e «Continuar mesmo assim»: o PDF é criado.
9. Num orçamento sem lembretes, «Exportar Desenhos 3D» cria o PDF sem perguntar nada.

## 27-12-2026 — Configurador 3D, revisão «3D 12.17a»: roupeiros sutados vistos de frente

Roupeiros por baixo de escadas ou com o teto inclinado de um lado ao outro. Detalhe técnico em `docs/CONFIGURADOR_3D_CODEX.md` (secção «3D 12.17a»).
Ficheiros: `app/ui/assets/configurador/model.js`, `view3d.js`, `app.js`, `martelo.js`; `app/domain/configurador_traducao.py`; `app/services/versoes_postos.py`; `tests/ensaio_configurador_qt.py`; `tests/test_configurador_traducao.py`.

| Pedido | O que mudou |
|---|---|
| Forma do volume | Botão «Forma do volume (sutado)…» no painel do artigo: desenha-se a linha de cima do volume, vista de frente (clicar na linha cria um ponto; arrastar ou escrever a medida). |
| Peças | O teto acompanha a rampa; laterais e divisórias ficam com a altura que a rampa dá; costas e portas ficam com o canto de cima cortado em ângulo; prateleiras e varões encurtam. |
| Avisos | O que não cabe por baixo da rampa, porta com as dobradiças do lado mais baixo, portas de correr (não suportadas), rodateto. |
| Custeio | A peça recortada vai com a medida do retângulo que a envolve e soma-se «CORTE SUTADO CNC 5 EIXOS», a 3 minutos por metro, na máquina `CNC_5_EIXOS`. |

**Limites a saber**
- Um artigo sem sutamento fica exatamente como era (desenho, peças, custeio).
- Só a linha de cima se edita; o chão e os dois lados ficam direitos. Um sutamento por artigo.
- Gavetas e acessórios não são recortados: se não cabem, aparece um aviso de erro.
- Rodateto e guarnições não acompanham a rampa.
- **A confirmar:** contam como corte sutado o topo em ângulo das laterais e divisórias, as pontas do teto em rampa e as arestas inclinadas das portas e das costas. As prateleiras encurtadas não contam.
- A tarifa é a da máquina `CNC_5_EIXOS` (Configurações → Máquinas). Sem essa máquina, a linha do corte não entra e fica um aviso.
- A fonte `SIMULADOR_3D\src\` não foi tocada: copia-se depois do OK.
- **Não visto:** a janela verdadeira do Martelo, o editor com o rato verdadeiro e o PDF «Desenhos 3D».

#### Guiões de teste
Entrada: Orçamentos → abrir o 261226_02 → Itens → «Configurar 3D» → «Abrir projeto completo». No cabeçalho deve ler-se «3D 12.17a».

**0 — Nada muda sem sutamento**
1. Abrir um artigo que já existe e clicar em «Preço de …». Esperado: o mesmo preço de antes desta revisão; nenhum aviso novo.

**1 — Criar o sutamento**
1. Biblioteca → inserir um roupeiro de 3 portas e 3 colunas. Clicar no artigo. No painel da direita: «Altura A» 2400, «Largura L» 1500.
2. Por baixo de «Quantidade / Elevação», clicar em «Forma do volume (sutado)…». Esperado: janela «Forma do volume (sutado) · vista de frente» com o retângulo do artigo, a linha de cima a vermelho e uma lista com «Canto esquerdo» e «Canto direito».
3. Na lista, em «Canto direito», escrever 900 na «Altura (mm)» e carregar em Tab. Esperado: o desenho passa a uma rampa; por cima da linha lê-se o comprimento e o ângulo (cerca de 2121 mm · 45,0°); em baixo «Sutado: altura de 2400 a 900 mm.».
4. Clicar a meio da linha vermelha. Esperado: aparece um ponto novo («Ponto 1») na lista. Arrastá-lo com o rato: a posição e a altura mudam ao milímetro. Clicar no «×» desse ponto: sai.
5. «OK». Esperado: o roupeiro fica em rampa no 3D: lateral direita baixa, divisórias cada uma com a sua altura, teto inclinado, costas e 3 portas com o canto de cima cortado. No painel, ao lado do botão: «Sutado: altura de 2400 a 900 mm».
6. Botão «Frente» (vista de frente) e «Fechadas». Esperado: as 3 portas desenham a rampa.
7. Ctrl+Z. Esperado: volta o retângulo, tal como estava. Ctrl+Y: volta o sutado.

**2 — Avisos**
1. Com o roupeiro sutado, abrir a pastilha dos avisos (em baixo, à esquerda). Esperado: «Porta 3 sutada com as dobradiças do lado mais baixo…» e, se havia prateleiras ou varões altos nas colunas baixas, «… fica fora do contorno: não se desenha nem entra no custeio…».
2. Pôr uma gaveta interior alta na coluna da direita (a 700 mm). Esperado: aviso vermelho «Gaveta não cabe por baixo da rampa…». Tirar a gaveta: o aviso sai.

**3 — Custeio**
1. «Preço de …». Esperado: nas linhas do custeio, a lateral direita com cerca de 919 mm de comprimento; 3 linhas de portas, cada uma com a sua altura; o teto com cerca de 2068 mm; e uma linha de operação manual «CORTE SUTADO CNC 5 EIXOS · 7,03 m» na máquina CNC de 5 eixos, com 21,08 minutos (metros × 3). Os metros mudam com o interior e as portas do modelo.
2. «Criar … no Martelo». Esperado: o item fica com a linha «- Roupeiro sutado: altura de 2400 a 900 mm» na descrição. Fechar e voltar a abrir o 3D: o artigo continua sutado.
3. Voltar à janela «Forma do volume (sutado)…», «Repor retângulo», «OK», «Atualizar …». Esperado: o preço volta ao do roupeiro direito e a linha do corte sutado desaparece.

**4 — PDF**
1. Relatórios → «Exportar Desenhos 3D». Esperado: o roupeiro sutado aparece em rampa, com portas fechadas e abertas.

## 27-12-2026 — Configurador 3D, revisão «3D 12.17b»: sutados com a forma real, bisel, rodateto em rampa e vista de lado

Pedidos do Paulo depois de testar a 12.17a. Detalhe técnico em `docs/CONFIGURADOR_3D_CODEX.md` (secção «3D 12.17b»).
Ficheiros: `app/ui/assets/configurador/model.js`, `view3d.js`, `app.js`, `martelo.js`; `app/services/versoes_postos.py`; `tests/ensaio_configurador_qt.py`.

| Pedido | O que mudou |
|---|---|
| Volume com a forma real | A caixa vermelha do artigo, o tracejado do volume e as caixas das zonas aparecem cortados pelo contorno. |
| Corte sutado onde as peças tocam | Laterais e divisórias com o topo em bisel; prateleiras com a ponta em ângulo; teto com as pontas a prumo contra as laterais. |
| Rodateto | Fica paralelo ao teto (acompanha a rampa), ao alto ou deitado. Saiu o aviso «não acompanha». A guarnição de cima faz o mesmo. |
| Editor | Seletor «Frente / Lado / Cima». «Lado» (sótão a descer para trás) funciona; «Cima» fica para a próxima fase. Campo novo «Inclinação (°)». |

**Limites a saber**
- Artigo sem sutamento: igual ao que era.
- Um sutamento por artigo: escolher outra vista apaga a forma desenhada (pede um segundo clique).
- Vista de lado: as portas ficam retangulares; varões que não cabem saem com aviso; gavetas não são recortadas.
- **Mudou no custeio:** as prateleiras com a ponta em ângulo e a lateral do lado alto passam a contar como corte sutado (na 12.17a não contavam).
- A fonte `SIMULADOR_3D\src\` não foi tocada.
- **Não visto:** a janela verdadeira do Martelo e o PDF «Desenhos 3D».

#### Guiões de teste
Entrada: Orçamentos → abrir um orçamento de testes → Itens → «Configurar 3D» → «Abrir projeto completo». No cabeçalho deve ler-se «3D 12.17b».

**1 — Forma real e bisel (vista de frente)**
1. Biblioteca → roupeiro de 3 portas. «Altura A» 2400, «Largura L» 1500. «Forma do volume (sutado)…» → em cima está escolhido «Frente» → «Canto direito», «Altura (mm)» 900 → «OK».
2. Clicar no artigo. Esperado: a caixa vermelha e o tracejado do volume acompanham a rampa (não é um retângulo).
3. «Abertas» (ou esconder as portas) e aproximar o cimo de uma divisória. Esperado: o topo da divisória e das laterais está cortado em ângulo, encostado ao teto, sem degrau; a prateleira que toca na rampa tem a ponta em ângulo.
4. Clicar dentro da coluna do meio. Esperado: a zona escolhida aparece com o canto de cima cortado pela rampa.

**2 — Rodateto**
1. Janela «Peças do artigo» → «Rodateto» › «Frente», 70 mm. Esperado: o rodateto fica inclinado, paralelo ao teto, com as pontas a prumo; não aparece nenhum aviso sobre o rodateto.
2. Clicar no rodateto → «Deitado»: Sim. Esperado: continua a acompanhar a rampa, deitado.
3. «Preço de …». Esperado: linha do rodateto com cerca de 2191 mm de comprimento (o troço da rampa) e 70 de largura; a linha «CORTE SUTADO CNC 5 EIXOS» sobe (as duas pontas do rodateto contam).

**3 — Editor: inclinação e vista de lado**
1. «Forma do volume (sutado)…». Na coluna «Inclinação (°)» do «Canto direito» escrever -30 e carregar em Tab. Esperado: a altura desse canto passa a 1534 mm e o desenho mostra «30,0°».
2. Clicar em «Lado». Esperado: mensagem «Mudar de vista apaga a forma desenhada… Clique outra vez em «Lado» para confirmar.». Clicar outra vez em «Lado»: o desenho passa a um retângulo com a profundidade (600 mm) em baixo, «frente ← … → costas», e os cantos chamam-se «Frente» e «Costas».
3. «Costas», «Altura (mm)» 1200 → «OK». Esperado: no 3D o teto desce para trás; as laterais e divisórias ficam cortadas em ângulo; as costas ficam baixas; as 3 portas continuam retangulares, com a altura toda; as prateleiras lá de cima ficam mais curtas na profundidade.
4. Passar o rato por «Cima». Esperado: está apagado e a dica diz «na próxima fase».
5. «Preço de …». Esperado: laterais com a altura toda (2400 e pouco) e a linha «CORTE SUTADO CNC 5 EIXOS»; ao criar o item, a descrição tem «- Roupeiro sutado para trás: altura de 2400 a 1200 mm».
6. Num roupeiro com portas de correr, dar-lhe um sutamento de «Lado». Esperado: não aparece o erro das portas de correr. Com sutamento de «Frente» o erro aparece.
7. Ctrl+Z repõe a forma anterior.

## 27-12-2026 — Configurador 3D, revisão «3D 12.17c»: módulo dentro de uma zona acompanha a rampa

Pedido do Paulo ao testar a 12.17b: num volume sutado, o teto, o rodateto e a guarnição em «L» de cima postos num
módulo que está DENTRO de uma zona ficavam direitos e cortados. Ficheiros: `app/ui/assets/configurador/model.js`
(`sutar`), `martelo.js` (marca da revisão), `app/services/versoes_postos.py`, `tests/ensaio_configurador_qt.py`.

| Pedido | O que mudou |
|---|---|
| Peças da face inclinada | A face «Topo» de um módulo dentro de uma zona é a face inclinada: teto, rodateto e guarnição de cima acompanham o ângulo, como já acontecia no artigo de fora. |
| Bloco por baixo | Um módulo numa zona onde a rampa não chega (bloco de gavetas em baixo) fica direito. |
| Interior do módulo | Prateleiras e divisórias ficam por baixo do teto inclinado do próprio módulo. |
| Aviso a mais | Saiu o aviso «não cabe por baixo da rampa» do módulo: as peças são recortadas; gavetas e acessórios que não cabem continuam a dar erro. |
| Arestas sutadas | Confirmado pelo Paulo: toda a aresta sutada conta para o corte na CNC de 5 eixos (prateleiras em ângulo e lateral alta incluídas). |

Verificado: ensaio do ecrã (bloco «12.17c») e quatro casos no navegador (frente 2000→2400, lado 2400→1800, dois
troços, bloco em baixo). Não verificado: janela do Martelo, PDF «Desenhos 3D», custeio na base real.

### Guião de teste (Paulo)

1. Abrir o Martelo pelo ramo (mesmo comando) e confirmar «3D 12.17c» no topo do configurador.
2. «Configurar 3D» → artigo novo «Volume vazio», 2400 × 1000 × 600 → «Forma do volume (sutado)…» → «Frente»: 2000 à esquerda, 2400 à direita → «OK».
3. Arrastar da Biblioteca um roupeiro de 2 portas para dentro da zona. Esperado: o teto do módulo fica inclinado, encostado à rampa; laterais com o topo em ângulo; portas cortadas.
4. Com o módulo escolhido, em «Peças do artigo» ligar «Rodateto › Frente» e «Guarnição de cima». Esperado: as duas ficam paralelas ao teto inclinado.
5. Dividir a zona na horizontal (800 mm em baixo) e pôr um bloco com teto na zona de baixo. Esperado: o teto desse bloco fica direito.
6. «Preço de …». Esperado: a linha «CORTE SUTADO CNC 5 EIXOS» com os metros de todas as arestas sutadas × 3 min.
7. Repetir o passo 2 com «Lado» (2400 à frente, 1800 atrás). Esperado: o teto do módulo desce para trás; o rodateto da frente fica direito.

## 27-12-2026 — Configurador 3D, revisão «3D 12.18a»: costas no sutado, mover o módulo para cima / baixo e sutado visto de cima

Pedidos do Paulo ao testar a 12.17c. Ficheiros: `app/ui/assets/configurador/model.js` (`sutar`, `laySub`), `app.js`
(painel «Mover o módulo»), `martelo.js` (marca), `app/services/versoes_postos.py`, `tests/ensaio_configurador_qt.py`.

| Pedido | O que mudou |
|---|---|
| Costa passa por cima do teto inclinado | Acontecia com a costa (e as outras peças) de uma «Zona com peças» metida dentro de um módulo: não «via» o teto do módulo de fora. Agora pára nele: onset na face de baixo do teto, inset entra o rasgo. Com rodateto desce com o teto. |
| Costa onset «por fora» | Não mudou: numa «Zona com peças» sem laterais / teto seus a costa onset fica dentro da zona, encostada atrás (igual num artigo direito). Fica por fora quando as laterais e o teto são do mesmo módulo da costa. **A decidir pelo Paulo.** |
| Mover o módulo | Campo novo «Cima (+) / baixo (−)», em mm. Só muda a posição: peças e preço iguais. |

Verificado: ensaio do ecrã (`OK`) e quatro casos medidos no navegador (onset / inset, com e sem rodateto, 1.º e 2.º
nível). Não verificado: janela do Martelo com o módulo `RP_1_PORTA_6_PRAT` do Paulo (está na base, não lhe mexi).

### Guião de teste (Paulo)

1. Abrir o Martelo pelo ramo e confirmar «3D 12.18a» no topo do configurador.
2. «Configurar 3D» → «Volume vazio» 2400 × 1000 × 600 → «Forma do volume (sutado)…» → «Frente»: 1800 à esquerda, um ponto a 600 mm com 2400, 2400 à direita → «OK».
3. Arrastar o `RP_1_PORTA_6_PRAT` para dentro da zona (o mesmo caso do erro). Rodar o 3D para ver por trás. Esperado: a costa de 10 mm acaba no teto inclinado, não passa por cima dele.
4. Com o módulo escolhido, «Peças do artigo» → «Rodateto» › «Frente». Esperado: o teto desce e a costa desce com ele (não vai até ao cimo do volume).
5. Clicar na costa → «Tipo»: «Inset (em rasgo)». Esperado: a costa entra 7,5 mm no teto inclinado. Voltar a «Onset».
6. Clicar no módulo (dentro da zona) → painel da direita, «Mover o módulo» → «Cima (+) / baixo (−)»: 100. Esperado: o módulo inteiro sobe 100 mm; a nota diz «Vertical: 100 mm para cima»; «Preço de …» igual ao de antes.
7. Escrever −50. Esperado: desce 50 mm em relação à zona. «Repor a posição»: volta ao sítio.

### 12.18a — Sutado visto de cima (parede de trás em ângulo)

O que mudou: no editor «Forma do volume (sutado)…» o botão «Cima» passou a funcionar. Desenha-se a linha de TRÁS do
volume vista de cima (a frente do móvel fica em baixo e é sempre direita). As costas acompanham a parede, uma por
troço; teto, fundo e prateleiras são recortados em planta; laterais e divisórias ficam menos fundas; portas e frentes
não mudam (portas de correr permitidas). Toda a aresta em ângulo entra em «CORTE SUTADO CNC 5 EIXOS» (3 min por
metro); as peças pagam o retângulo que as envolve. A frente em ângulo fica para a próxima fase (botão «Cima · frente»
apagado). Ficheiros: `model.js` (`perfil`, `perfilAbs`, `caixaSutada`, `sutar`), `view3d.js` (`sutada`), `app.js`
(`formaVolume`), `martelo.js` (descrição).

Guião de teste (Paulo):

1. Biblioteca → roupeiro de 3 portas. «Altura A» 2400, «Largura L» 1500, «Profund. P» 600.
2. «Forma do volume (sutado)…» → clicar em «Cima». Esperado: desenho com «frente do móvel · 1500 mm» em baixo; colunas «Profundidade (mm)» e «Ângulo (°)».
3. Clicar a meio da linha vermelha (cria um ponto) e escrever «Posição X» 900. No «Canto direito», «Profundidade (mm)» 300. Esperado: mensagem «Parede de trás em ângulo: profundidade de 600 a 300 mm.»; o troço da direita mostra «26,6°». «OK».
4. No 3D, «Abertas» e ver de cima. Esperado: o canto de trás à direita está chanfrado; o teto e o fundo têm esse canto cortado; a lateral direita é menos funda (cerca de 290 mm); a divisória da direita e as prateleiras dessa coluna também; as 3 portas estão iguais.
5. Rodar para ver por trás. Esperado: duas costas — uma direita (até aos 900 mm) e uma «Costas (em ângulo)» encostada à parede inclinada.
6. Clicar no artigo. Esperado: a caixa vermelha e o tracejado têm o canto chanfrado. Por baixo do botão lê-se «Parede de trás em ângulo: profundidade de 600 a 300 mm».
7. «Preço de …». Esperado: duas linhas de costas (uma com cerca de 668 mm de comprimento), lateral direita com 289 de largura, e a linha «CORTE SUTADO CNC 5 EIXOS · … m» com 3 minutos por metro. Ao criar o item, a descrição tem «- Roupeiro com a parede de trás em ângulo: profundidade de 600 a 300 mm».
8. Pôr uma gaveta interior na coluna da direita. Esperado: erro «Gaveta não cabe à frente da parede em ângulo…» se a parede lhe passar por cima; tirar a gaveta.
9. Num roupeiro de portas de correr, dar-lhe a mesma forma em «Cima». Esperado: não aparece o erro das portas de correr.
10. Voltar ao editor e clicar em «Frente». Esperado: pede um segundo clique (só há um sutamento por artigo). Passar o rato por «Cima · frente»: apagado, «na próxima fase». Ctrl+Z repõe.

## 27-12-2026 — Configurador 3D, revisão «3D 12.18b»: divisor de zona em ângulo (versão mínima)

Pedido do Paulo: dividir uma zona com ângulo, como no imos («Tipo de definição: Ângulo»). Ficheiros:
`app/ui/assets/configurador/model.js` (`lay`, `layout`, `sutar`), `app.js` (`grupoPanel`), `martelo.js` (marca),
`app/services/versoes_postos.py`, `tests/ensaio_configurador_qt.py`.

| Pedido | O que mudou |
|---|---|
| Divisor com ângulo | Numa divisão em altura, o painel «Grupo de zonas» tem o campo «Ângulo do divisor (°)». O divisor (prateleira, teto, fundo ou virtual) fica inclinado na largura e as peças da zona de baixo são cortadas por ele. |
| Custeio | A aresta em ângulo entra em «CORTE SUTADO CNC 5 EIXOS» (3 min por metro); o divisor paga a medida desenhada. |
| O que NÃO faz | A zona de cima continua com o chão direito (aviso se tiver peças). Não se junta com a forma do volume na mesma peça (erro). Só divisão em altura. |

Verificado: ensaio do ecrã e quatro casos só com o motor. Não verificado: janela do Martelo.

### Guião de teste (Paulo)

1. Confirmar «3D 12.18b» no topo do configurador.
2. Roupeiro de 2 portas, 2400 × 1000 × 600. Clicar numa zona → dividir em altura (prateleira fixa) com «1:400mm».
3. Clicar numa das duas zonas → no painel da direita, botão «Abrir o grupo (divisor) ›» → painel «Grupo de zonas». Em «Ângulo do divisor (°)» escrever 20. Esperado: a prateleira fixa desce para a direita, a partir de onde estava à esquerda; tudo o que está na zona de baixo fica cortado por baixo dela.
4. Escrever −20. Esperado: desce para a esquerda.
5. «Tipo de divisor»: «Teto (topo)». Esperado: a peça inclinada passa a ser um teto. «Virtual»: não há peça, mas a zona de baixo continua cortada.
6. Pôr uma prateleira na zona de cima. Esperado: aviso «A zona por cima do divisor em ângulo continua com o chão direito…».
7. «Preço de …». Esperado: o divisor com o comprimento do troço inclinado e a linha «CORTE SUTADO CNC 5 EIXOS».
8. Escrever 0. Esperado: volta tudo ao que era (mesmo preço).
9. Escrever 60 numa zona de baixo com pouca altura. Esperado: erro «Divisor em ângulo: 60° é demais para a zona de baixo…» e o divisor fica direito.

## 28-12-2026 — Configurador 3D, revisão «3D 12.18c»: recuos da zona, ângulo do divisor em «Dividir esta zona», «Desenhar» abre só o volume

Pedidos do Paulo. Ficheiros: `app/ui/assets/configurador/model.js` (`recuar`, `lay`, `divide`, `joinGroup`), `app.js`
(`recuosZona`, `campoAngulo`, `divideLeaf`, painel «Zona»), `martelo.js` (`no`, `vincular`, marca),
`app/services/versoes_postos.py`, `tests/ensaio_configurador_qt.py`, `tests/test_configurador_traducao.py`.

| Pedido | O que mudou |
|---|---|
| Recuos de zona (como no imos) | Com uma zona escolhida, a secção «Recuos da zona» tem 6 campos: Esquerda / Direita, Cima / Baixo, Frente / Trás. −50 = a zona fica 50 mm mais pequena desse lado; o lado oposto não mexe. Não é mover. |
| Custeio dos recuos | As peças de dentro da zona vão com as medidas da zona encolhida (no custeio a zona vai como uma divisão virtual com a faixa vazia). |
| Divisor em ângulo: não se via | «Dividir esta zona» → sentido «═ Horizontal» → campo «Ângulo (°)». E no painel da zona de um grupo em altura: «Ângulo do divisor do grupo (°)». |
| «Desenhar» num item novo | O configurador abre só o volume com as medidas do item, sem laterais, teto, fundo e costas. |

Verificado: ensaio do ecrã, teste Python do tradutor e painel dos recuos visto no navegador. Não verificado: janela do
Martelo, custeio na base real.

### Guião de teste (Paulo)

**A · Recuos da zona**
1. Confirmar «3D 12.18c» no topo do configurador.
2. «+ Artigo» → no painel da direita «Caixa sem rodapé» → medidas 2400 × 1000 × 600 → «Dividir em colunas: 2». Clicar na zona da esquerda e pôr-lhe uma prateleira.
3. No painel «Zona», descer até «Recuos da zona» (fica antes de «Dividir esta zona»). Em «Direita» escrever −50. Esperado: a caixa vermelha da zona fica 50 mm mais estreita do lado direito (fica um vazio de 50 mm até à divisória); a prateleira encurta 50 mm; o lado esquerdo não mexe; a zona da direita e a divisória ficam iguais.
4. Em «Cima» escrever −50. Esperado: o cimo da zona desce 50 mm; o fundo fica onde está (a prateleira não muda de altura).
5. Em «Trás» escrever −30 e em «Frente» −20. Esperado: a prateleira fica 50 mm menos funda, afastada 30 mm das costas.
6. Em «Esquerda» escrever 30 (positivo). Esperado: o campo volta a 0 e nada muda (a zona não cresce para fora).
7. «Preço de …». Esperado: a prateleira com o comprimento 50 mm mais curto (passo 3) e a largura cerca de 50 mm menor (passo 5).
8. Ctrl+Z. Esperado: desfaz o último recuo. Botão «Repor recuos». Esperado: a zona volta ao tamanho todo e o preço volta ao inicial.
9. Na zona da direita, «Módulo nesta zona» → escolher um bloco de 2 portas. Clicar no módulo: por baixo de «Mover o módulo» está «Recuos da zona». «Direita» −50 e «Cima» −60. Esperado: o módulo fica 50 mm mais estreito e 60 mm mais baixo (as peças dele encolhem), encostado à esquerda e em baixo. Comparar com «Mover o módulo → Direita (+) / esquerda (−)» −50: aí o módulo desloca-se inteiro e não muda de medidas.
10. Com recuos numa zona, «Dividir» essa zona em «1:1». Esperado: as duas zonas novas ficam dentro do espaço já recuado. Clicar numa → «Abrir o grupo (divisor) ›»: os recuos estão no painel «Grupo de zonas».

**B · Divisor em ângulo**
1. Roupeiro 2400 × 1000 × 600. Clicar numa zona. Em «Dividir esta zona» escolher «═ Horizontal». Esperado: aparece o campo «Ângulo (°)» por baixo de «Tipo de divisor» (com «‖ Vertical» ou «⤢ Profundidade» não aparece).
2. «Tipo de divisor»: Prateleira fixa. «Ângulo (°)»: 15. «Divisão linear»: 1:400mm. «Dividir». Esperado: a prateleira fixa fica inclinada, a descer para a direita, e o que está na zona de baixo é cortado por ela.
3. Fica escolhida a zona de baixo. No painel «Zona», por baixo de «Divisor do grupo (tipo)», está «Ângulo do divisor do grupo (°)» com 15. Escrever −15. Esperado: passa a descer para a esquerda. Escrever 0. Esperado: divisor direito.

**C · «Desenhar» num item novo**
1. Orçamento → ecrã «Pedido e materiais» → juntar um item novo com medidas (ex.: 2400 × 1000 × 600) → botão «Desenhar» da linha.
2. Esperado: o configurador abre com o volume vazio (só o tracejado com as medidas), sem laterais, teto, fundo nem costas. No painel da direita estão «Caixa completa» e «Caixa sem rodapé» para pôr as peças de uma vez.
3. Abrir um item que já tinha desenho. Esperado: abre como estava.

## 28-12-2026 — Configurador 3D, revisão «3D 12.18d»: recuos da zona para fora, mover a guarnição, aba «Enchimento Guarnição[2200]»

Pedidos do Paulo depois de testar a 12.18c. Ficheiros: `app/ui/assets/configurador/model.js` (`recuar`, guarnição),
`app.js` (`recuosZona`, «Mover a guarnição»), `martelo.js` (`no`, aba da guarnição, marca), `catalogo_pecas.js` (aba),
`app/domain/configurador_zonas.py` (`crescer`), `alembic/versions/20261228_127_enchimento_guarnicao_2200.py`,
`app/services/versoes_postos.py`, `tests/ensaio_configurador_qt.py`, `tests/test_configurador_traducao.py`,
`tests/test_migracao_enchimento_guarnicao_2200.py`.

| Pedido | O que mudou |
|---|---|
| Recuos da zona para fora | Os 6 campos de «Recuos da zona» aceitam positivos: +50 = a zona cresce 50 mm para fora desse lado (de −3000 a 3000). O lado oposto, as zonas vizinhas e as peças à volta não mudam. No custeio as peças de dentro vão com as medidas crescidas. |
| Mover a guarnição em «L» | No painel da guarnição, por baixo de «Parâmetros», a secção «Mover a guarnição»: «Esquerda (−) / Direita (+)» e «Baixo (−) / Cima (+)», em mm. Só muda a posição; cortes e custeio iguais. |
| Aba da guarnição | Peça nova «Enchimento Guarnição[2200]» (orla nos 2 comprimentos), criada por migração a partir da [2000]. As guarnições novas nascem com «Enchimento [2200]»; as já desenhadas ficam como estavam. Enquanto a base não tiver a peça nova, a aba vai para o custeio como [2000], com aviso. |

**Migração por aplicar (Paulo):** `20261228_127` cria a peça «Enchimento Guarnição[2200]» na Biblioteca de peças (só
insere; não apaga nem altera nada). Na pasta principal do Martelo:
`.venv\Scripts\python.exe .claude\worktrees\auditoria-correcoes-20261226\scripts\atualizar_base_real.py --ver` (só mostra
a versão) e depois o mesmo sem `--ver` (pede a password e o «SIM»). Depois de aplicar, confirmar no ValueSet em uso que
a chave «Material Enchimentos» tem material (é a mesma chave da [2000]).
Enquanto a migração não for aplicada, o Martelo aberto com este código mostra ao entrar o aviso «A base de dados ainda
não foi atualizada para esta versão. Fale com o Paulo.» (`REVISAO_ESPERADA` subiu para `20261228_127`); é só aviso, não
impede de trabalhar.

Verificado: ensaio do ecrã, testes Python do tradutor e da migração (em SQLite). Não verificado: janela do Martelo,
migração na base MySQL, custeio na base real.

### Guião de teste (Paulo)

**A · Recuos da zona para fora**
1. Confirmar «3D 12.18d» no topo do configurador.
2. «+ Artigo» → «Caixa sem rodapé» → 2400 × 1000 × 600 → «Dividir em colunas: 2». Clicar na zona da esquerda e pôr-lhe uma prateleira.
3. No painel «Zona» → «Recuos da zona» → «Direita»: 50. Esperado: a caixa vermelha da zona fica 50 mm mais larga para a direita (entra na divisória e na zona vizinha); a prateleira fica 50 mm mais comprida; o lado esquerdo não mexe; a zona da direita e a divisória ficam iguais.
4. «Cima»: 50. Esperado: o cimo da zona sobe 50 mm; o fundo fica.
5. «Frente»: 20 e «Trás»: 30. Esperado: a prateleira fica 50 mm mais funda (30 para trás, 20 para a frente).
6. «Preço de …». Esperado: a prateleira com o comprimento +50 (passo 3) e a largura cerca de +50 (passo 5).
7. «Direita»: −50. Esperado: volta a funcionar como na 12.18c (a zona fica 50 mm mais estreita).
8. «Repor recuos». Esperado: a zona volta ao tamanho que tinha e o preço ao inicial.
9. Zona da direita → «Módulo nesta zona» → um bloco de 2 portas → clicar no módulo → «Recuos da zona» → «Direita»: 50 e «Cima»: 60. Esperado: o módulo fica 50 mm mais largo e 60 mm mais alto, sem sair do sítio do lado esquerdo e em baixo.

**B · Mover a guarnição**
1. Roupeiro com caixa. No painel do artigo juntar «Guarnição esq.», «Guarnição dir.», «Guarnição de cima» e «Guarnição de baixo».
2. Clicar na guarnição da esquerda. No painel, por baixo de «Parâmetros», está «Mover a guarnição». «Esquerda (−) / Direita (+)»: 30. Esperado: a frente e a aba andam 30 mm para a direita, juntas; as medidas não mudam.
3. «Baixo (−) / Cima (+)»: −20. Esperado: descem 20 mm.
4. Repetir na da direita, na de cima e na de baixo. Esperado: o mesmo em todas.
5. «Preço de …» antes e depois de mover. Esperado: igual (as mesmas peças, com as mesmas medidas).
6. Pôr 0 nos dois campos. Esperado: a guarnição volta ao sítio.
7. Artigo sutado (rampa no teto) com «Guarnição de cima»: «Baixo (−) / Cima (+)»: −40. Esperado: a guarnição desce 40 mm e continua a acompanhar a rampa. (Para cima não passa da rampa.)
8. Módulo dentro de uma zona com guarnição: clicar na guarnição do módulo e mover. Esperado: o mesmo.

**C · Aba «Enchimento [2200]»**
1. ANTES de aplicar a migração: juntar uma guarnição nova. Em «Parâmetros» → «Aba para trás (faz o «L»)» está escolhido «Enchimento [2200]». «Preço de …». Esperado: a aba aparece como «Enchimento Guarnição[2000]» e há o aviso «…ainda não existe na Biblioteca de peças…: vai para o custeio como [2000]».
2. Aplicar a migração (acima) e reiniciar o Martelo. Menu da Biblioteca de peças → grupo REMATES/GUARNICOES. Esperado: existe «Enchimento Guarnição[2200]», igual à [2000] mas com orlas C1 = 2, C2 = 2, L1 = 0, L2 = 0, e com corte + orlagem.
3. Voltar ao configurador, mesma guarnição → «Preço de …». Esperado: a aba vai como «Enchimento Guarnição[2200]», sem aviso.
4. Mudar a aba para «Enchimento [2000]», «Enchimento [0000]» e «Sem aba». Esperado: funcionam como antes.
5. Abrir um desenho antigo com guarnição. Esperado: a aba continua em «Enchimento [2000]» e o preço não muda.

## 28-12-2026 — Revisão «3D 12.18e»: peça maior do que a placa (aviso + «Dividir»), «Exportar TUDO» com os Desenhos 3D, email com os desenhos do cliente, descrição automática

| Tema | O que mudou |
|---|---|
| Peça maior do que a placa | O configurador avisa quando a medida de corte de uma peça não cabe na placa do material dela (comprimento × largura das Matérias-Primas; a peça pode rodar). Sem medidas da placa no material, não avisa. Clicar no aviso seleciona a peça. |
| «Dividir» a peça | No painel da peça, por baixo de «Medida de corte»: «Sentido» (Vertical / Horizontal) e «Divisão linear» (`1:1:1:1`, `1200mm:1`…). A peça passa a N pedaços encostados, cada um com a sua medida e a sua linha no custeio. Vale para laterais, lateral de acabamento, teto, fundo, costas e painéis livres. |
| «Exportar TUDO» | Depois das 6 exportações gera também o PDF dos «Desenhos 3D», se houver itens do «Configurar 3D». Não pergunta «Falta alguma coisa?»: gera e diz na linha de estado quantos lembretes há. Sem itens 3D, diz na linha de estado. |
| Email do orçamento | Junta aos anexos os PDF e imagens da pasta do orçamento (pasta da versão e pasta do orçamento, só o nível de cima) cujo nome começa pela «Ref. Cliente». Aparecem na lista de anexos e podem ser tirados. |
| Descrição automática | Artigo sem portas com nome só de código: «CLOSET SEM PORTAS». Artigo de lavandaria: «LAVANDARIA» e código `LAV_01`, `LAV_02`… ao inserir um módulo de lavandaria. Linhas iguais (rodapé / rodateto de vários módulos) aparecem uma só vez. |

Sem migrações. Verificado: ensaio do ecrã do configurador e testes Python (com serviços e diálogo de mentira; nenhum
email enviado). Não verificado: janela do Martelo, orçamento 261292, custeio na base real, envio de email verdadeiro.

**Atenção ao preço:** dividir uma peça muda o custeio (mais peças para cortar e orlar; a área de placa é a mesma). Numa
variante composta (ex.: fundo com pés) as ferragens da Biblioteca contam por pedaço: confirmar a quantidade.

### Guião de teste (Paulo)

**A · Peça maior do que a placa** (orçamento 261292, item RP_01)
1. Abrir o RP_01 no «Configurar 3D». Confirmar «3D 12.18e» no topo.
2. Abrir a lista de avisos (botão «⚠ … avisos», por cima do desenho). Esperado: um aviso do género «RP_01: Costas com 3060 × 2425 mm não cabe na placa PLC… (2800 × 2070 mm) — divida a peça: painel da peça › Dividir». (Se não aparecer: ver nas Matérias-Primas se esse material tem «Comprimento» e «Largura» preenchidos.)
3. Clicar no aviso. Esperado: a costa fica selecionada e o painel da direita mostra «Medida de corte» e, logo por baixo, «Dividir».
4. Em «Dividir»: «Sentido» = «‖ Vertical»; «Divisão linear» = `1:1:1:1` + Enter (ou o atalho `1:1:1:1`). Esperado: a costa passa a 4 pedaços lado a lado («Costas 1/4» … «4/4»), cada um com cerca de 765 × 2425; por baixo do campo lê-se «4 pedaços: …»; o aviso da placa desaparece.
5. «Preço de …». Esperado: a costa aparece numa linha com quantidade 4 e a medida do pedaço.
6. «Divisão linear» = `1200mm:1`. Esperado: 2 pedaços, um de 1200 e outro com o resto; no custeio, 2 linhas.
7. «Sentido» = «═ Horizontal» e `1:1`. Esperado: 2 pedaços, um por cima do outro, com a largura toda; o aviso volta (cada pedaço continua com 3060 de comprimento).
8. «Divisão linear» = `1` (ou apagar). Esperado: a costa volta a ser uma peça só e o preço volta ao inicial.
9. Repetir o passo 4 num teto, num fundo, numa lateral e numa lateral de acabamento. Esperado: no teto e no fundo, «Vertical» parte na largura e «Horizontal» na profundidade; na lateral, «Vertical» parte na profundidade e «Horizontal» na altura.
10. Clicar numa porta ou numa prateleira. Esperado: não há «Dividir» (ficaram de fora).

**B · «Exportar TUDO» com os Desenhos 3D** (Orçamentos → abrir o orçamento → separador «Relatórios» → «Relatório de Orçamento»)
1. Num orçamento com itens feitos no «Configurar 3D», clicar «Exportar TUDO». Esperado: a caixa do resumo com os 6 ficheiros e a nota «A seguir: PDF dos Desenhos 3D…».
2. Fechar a caixa. Esperado: a linha de estado mostra o progresso das imagens e, no fim, a caixa «PDF dos desenhos 3D criado em: …»; a linha de estado diz «Desenhos 3D: PDF criado com N item(ns).» e, se houver lembretes, «Atenção: N lembrete(s) «Falta alguma coisa?»…». Não aparece a pergunta «Falta alguma coisa?».
3. «Abrir Pasta». Esperado: lá estão os 6 ficheiros e o `Desenhos_3D_<num>_<versão>.pdf`.
4. Num orçamento sem itens 3D, «Exportar TUDO». Esperado: só o resumo; a linha de estado diz «Exportar tudo: sem itens feitos no «Configurar 3D» — o PDF dos Desenhos 3D não foi gerado.»
5. Botão «Exportar Desenhos 3D» sozinho. Esperado: continua como antes (pergunta «Falta alguma coisa?» se houver lembretes).

**C · Email com os desenhos do cliente** (mesmo separador)
1. Num orçamento com «Ref. Cliente» preenchida (ex.: 2607053), pôr na pasta do orçamento um PDF e uma imagem com o nome começado por essa referência (ex.: `2607053_planta.pdf`).
2. «Enviar Orçamento por Email». Esperado: na lista de anexos do email estão o PDF do orçamento e os ficheiros começados por 2607053; a linha de estado diz «Email: N desenho(s) do cliente juntos aos anexos…».
3. Selecionar um desenho na lista e «Remover selecionado». Esperado: sai da lista (não é apagado da pasta).
4. «Cancelar» (ou enviar para si próprio para ver os anexos a chegar).
5. Orçamento sem «Ref. Cliente». Esperado: só o PDF do orçamento, como antes.

**D · Descrição automática** («Configurar 3D»)
1. «+ Artigo» (RP_nn), caixa sem portas nem gavetas. Ver a descrição no painel do artigo. Esperado: título «CLOSET SEM PORTAS».
2. Juntar 2 portas. Esperado: «ROUPEIRO 2 PORTAS ABRIR» (como antes).
3. Biblioteca → Lavandarias → «Inferior 1 porta». Esperado: o artigo novo chama-se `LAV_01`; outro módulo de lavandaria dá `LAV_02`.
4. Num RP_nn, meter um módulo de lavandaria numa zona. Esperado: título da descrição «LAVANDARIA».
5. Estante com 4 módulos em zonas, cada um com rodapé H100 e rodateto H100. Esperado: «Rodapé H100 · Frente» e «Rodateto H100 · Frente» aparecem uma só vez.

## 28-12-2026 — Configurador 3D, revisão «3D 12.18f»: dividir rodapé e rodateto; corrigir um orçamento já enviado

**A · Dividir o rodapé ou o rodateto**
1. Orçamento 261226_02 → «Configurar 3D» → artigo com mais de 2,85 m de largura, com rodapé em placa e rodateto.
2. Abrir a pastilha dos avisos. Esperado: «Rodapé (placa) · Frente com … não cabe na placa … — divida a peça: painel da peça › Dividir».
3. Clicar no aviso. Esperado: o rodapé fica selecionado e o painel da direita mostra «Dividir».
4. Sentido «‖ Vertical», atalho `1:1`. Esperado: dois rodapés encostados, cada um com metade do comprimento; o aviso desaparece.
5. «Preço de …». Esperado: no custeio, uma linha de rodapé com quantidade 2 e o comprimento de cada pedaço.
6. Repetir no rodateto. Escrever `1` no campo. Esperado: volta a peça inteira.

**B · Corrigir um orçamento já enviado**
1. Abrir um orçamento no estado «Enviado» (ex.: 261292_01) → «Configurar 3D». Esperado: em cima «🔒 Só consulta», botão «🔒 Versão bloqueada» apagado e, ao lado, «🔓 Desbloquear para corrigir».
2. Clicar em «🔓 Desbloquear para corrigir». Esperado: pergunta de confirmação. Escolher «Desbloquear».
3. Esperado: em cima passa a «🔓 Desbloqueada para corrigir»; o botão volta a «Atualizar RP_01 no Martelo» (ou «Rever custeio protegido»).
4. Mudar uma peça de um artigo e carregar em «Atualizar … no Martelo». Esperado: o custeio e o preço do item mudam; o estado do orçamento continua «Enviado».
5. Fechar o configurador e voltar a abrir. Esperado: está outra vez «🔒 Só consulta».
6. Entrar com outra conta, abrir o mesmo orçamento e carregar em «🔓 Desbloquear para corrigir» → «Desbloquear». Esperado: mensagem «Só <nome>, que criou este orçamento, o pode desbloquear.» e a versão continua bloqueada.

## Lista Material Integrada: copiar para colar à mão no Cut-Rite (29-12-2026)

Peças › botão direito › **Copiar para colar no Cut-Rite**: copia as linhas escolhidas, inteiras, com as colunas pela ordem do
Cut-Rite (a mesma lista de colunas do «Enviar Cut-Rite», `EXCEL_CUTRITE`) e os mesmos valores (resultado das contas, ponto em vez
de vírgula). Colunas que a lista não mostra (Orla «%», Gráfico Orlas, Esp.Mat, Esp.Final, Tipo_Lacagem) vão no sítio delas.
Não muda a lista: não marca «enviada para o Cut-Rite» nem prende os IDs. **TESTADO pelo Paulo a 29-12-2026: colou bem no
Cut-Rite verdadeiro** (no `main`, `50d59ef`, e no GitHub).

1. **Produção** → escolher uma obra com lista → **Lista Material Integrada** → separador **Peças**.
2. Escolher 2 ou 3 células de linhas diferentes (por exemplo só na coluna Notas) → botão direito → **Copiar para colar no
   Cut-Rite**. Esperado: a linha de estado diz «N linha(s) copiada(s) pela ordem do Cut-Rite…».
3. Colar num Excel vazio, na célula A1. Esperado: uma linha por peça, sem títulos; coluna A = Descrição, B = Material, C = Comp,
   D = Larg, E = Qt, F = Veio, K = Artigo, M = Esp, S = ID, T e U = CNC_1 e CNC_2, V = Colar.
4. No Cut-Rite, abrir a lista de peças, pôr o cursor na **1.ª coluna (Descrição)** de uma linha vazia e colar (Ctrl+V).
   Esperado: cada valor na coluna certa (Material code, Comprim, Largura, Quantidade, Fibra, %, Cliente, N.Enc, Proc, RP, NOTAS,
   ESP, Gráfico Orlas, as 4 orlas, ID, CNC1, CNC2, Colagens).
5. Comparar uma dessas linhas com a mesma peça enviada pelo botão **Enviar Cut-Rite**. Esperado: iguais.
6. Voltar à lista. Esperado: não aparece «🔒 Enviada para o Cut-Rite» por causa desta cópia, e os IDs não mudaram.
7. Com um filtro ligado nas Peças, escolher tudo (Ctrl+A) e copiar para o Cut-Rite. Esperado: só vão as linhas à vista.

## Lista Material Integrada: o filtro de uma coluna só mostra os valores das linhas à vista (29-12-2026)

Peças › clicar no título de uma coluna: a lista de valores da janela «Filtrar» passa a ter só os valores das linhas que passam
os **outros** filtros (das outras colunas, da pesquisa «Pesquisar nas peças…» e das cores da legenda), como no Excel. O filtro
da própria coluna não conta para a lista dela, para se poder voltar a marcar o que se tinha tirado. O contador «N valor(es)
diferentes» acompanha. Um valor que estava marcado mas já não existe nas linhas à vista deixa de aparecer; ao carregar em
**Filtrar** sai do filtro dessa coluna (igual ao Excel). Só o separador Peças tem esta janela. **TESTADO pelo Paulo a
29-12-2026: «ficou ok»** (no `main`, `9e84bfb`, e no GitHub).

1. **Produção** → obra `2152_01_26_JF_VIVA` → **Lista Material Integrada** → separador **Peças**.
2. Clicar no título **Material**. Esperado: 5 valores («5 valor(es) diferentes nesta coluna.»). **Cancelar**.
3. Clicar no título **Artigo** → deixar marcado só `RP_A_01` → **Filtrar**. Esperado: 20 de 43 linhas à vista.
4. Clicar no título **Material**. Esperado: só 3 valores (`AGL_MLM_LINHO_CANCUN_10MM`, `AGL_MLM_LINHO_CANCUN_19MM`,
   `MDF_MR_MLM_BRANCO_B3002/MA_19MM`) e «3 valor(es) diferentes nesta coluna.». **Cancelar**.
5. Clicar outra vez no título **Artigo**. Esperado: continuam os 2 artigos (`RP_A_01` marcado, `RP_A_02` por marcar).
6. Escrever `10MM` em «Pesquisar nas peças…» e clicar no título **Descricao**. Esperado: só as descrições das linhas à vista.
7. **Limpar filtros** e clicar no título **Material**. Esperado: outra vez os 5 valores.


## 3D 12.19a — portas de correr FLOW 2, primeira volta (29-12-2026)

Base: estudo da `imos_LE2` e respostas do Paulo (`LE_CLAUDE\...\SIMULADOR_3D\PORTAS_CORRER_IMOS_LE2_20261229_v2.md`, secção 8).

O que mudou:

- **Profundidade pelo sistema, já não 80 mm fixos.** `SISTEMAS_CORRER.F2` passou a ter `rec` 7,75 (recuo da porta da frente), `entre` 9
  (folga entre as duas filas), `int` 13 (folga até ao interior) e `prof(e) = rec + 2e + entre + int`: cerca de 68 mm com portas de 19
  e 62 mm com portas de 16.
- **1.ª porta à frente, 2.ª atrás, e repete** (antes a 1.ª ficava atrás).
- **4 amortecedores por roupeiro**, com 2, 3 ou 4 portas (antes 2).
- **Avisos novos:** porta com mais de 1100 mm ou menos de 400 mm de largura; calha puxador Wave / Style com porta de mais de 17 mm;
  lembrete «faltam 2 × N esticadores» quando o puxador não é a calha (ainda não há peça de esticador na Biblioteca).
- Texto de ajuda da peça «Portas de correr» atualizado.

Fica igual: portas com HI − 12 de altura e (LI + 20 × (N − 1)) / N de largura; 2 + 2 calhas pela barra que serve (2,35 ou 3,90 m);
1 jogo de carros por porta; aviso de peso. As portas de correr continuam desligadas no Martelo instalado (`ensaios_configurador()`).

Fora desta volta: o aro (guarnições de 20, rodapé e rodateto com enchimento onde entram as calhas), calhas U do painel de 16, peça de
esticador, puxador de embutir (falta a matéria-prima), sistemas Canal e Monocarril, SPACE+.

### Guião de teste (Martelo arrancado da pasta principal, pelo VS Code)

1. Orçamentos › abrir o **261226_02** › separador dos itens › «Configurar 3D». A marca de cima tem de dizer «3D 12.19a».
2. Aba **Biblioteca** › modelo «Roupeiro de correr» › inserir. Resultado: roupeiro com 2 portas de correr; rodando o 3D para ver de
   cima, a porta da **esquerda (1.ª) está à frente** e a da direita atrás.
3. Clicar numa porta › no painel, «N.º de portas» = 2, largura do artigo = **1800**. Resultado: 2 portas de 891 mm de largura, com
   20 mm de sobreposição.
4. «Preço» do artigo. Resultado na lista: 2 portas, 2 calhas de cima + 2 de baixo (barra de 2,35 m), 2 jogos de carros,
   **4 amortecedores**. Nos avisos: «faltam 4 esticadores de porta (2 por porta)».
5. Mudar a largura do artigo para **2600** com 2 portas. Resultado: aviso «cada porta tem … mm de largura, acima dos 1100 mm do
   sistema Emuca FLOW 2; ponha mais portas». Com 3 portas o aviso desaparece.
6. Largura **1500** com 4 portas. Resultado: aviso «abaixo dos 400 mm».
7. «Puxador» = «Calha puxador (Wave / Style)» com portas de 19. Resultado: aviso «pede portas de 16 mm» e o lembrete dos
   esticadores desaparece.
8. Medir a profundidade do interior (prateleira ou lateral interior) num roupeiro de 600 de fundo com portas de 19: o interior acaba
   cerca de **68 mm** antes da frente (antes eram 80).

Não verificado por mim na janela do Martelo; só no ensaio do ecrã (`tests/ensaio_configurador_qt.py`, «OK») e na bateria.


## 3D 12.19b e 12.19c — sistema de correr à vista e aro das portas de correr (29-12-2026)

12.19b (sem guião na altura): calhas de cima e de baixo, amortecedores, carros e puxador desenhados no 3D; o custeio não mudou.

12.19c:

- **Aro à volta das portas de correr** (opção nova «Aro à volta das portas» na peça «Portas de correr»; por defeito «Sem aro»):
  uma guarnição vertical de 20 mm de cada lado, de cima a baixo e com 160 mm de fundo; o caixote fica entre elas; as portas correm à
  frente do caixote, do rodapé ao rodateto; um enchimento por baixo e outro por cima das portas, onde entram as calhas.
- Contas: largura entre guarnições = largura do artigo − 40; altura das portas = altura − rodapé − rodateto − 12.
- Custeio: 2 guarnições verticais («Guarnição Produzida [2222]») e 2 enchimentos («Enchimento Guarnição [0000]»), além do rodapé e do
  rodateto do artigo.
- Os carros deixaram de se ver na face das portas (ficam na folga de cima e de baixo).

### Guião de teste (Martelo arrancado da pasta principal, pelo VS Code)

1. Orçamentos › abrir o **261290_01** › «Configurar 3D». A marca de cima tem de dizer «3D 12.19c».
2. Com o `RP_01` (2400 × 1800 × 600, 2 portas de correr) em «Fechadas». Resultado: já não se veem os blocos escuros nos cantos das
   portas; ficam só as calhas, finas, por cima e por baixo.
3. Clicar numa porta. No painel, em «Parâmetros», **«Aro à volta das portas» = «Com aro (guarnições + enchimentos)»**. Resultado:
   - aparece uma guarnição vertical de cada lado, de cima a baixo;
   - o rodapé passa para a frente e fica com **118**; aparece um **rodateto de 50** em cima;
   - as portas ficam entre as guarnições, do rodapé ao rodateto: **2 portas de 890 × 2220** (largura (1800 − 40 + 20) / 2;
     altura 2400 − 118 − 50 − 12).
4. Botão «Sem portas» (em cima do 3D). Resultado: vê-se o caixote, mais estreito 20 mm de cada lado, as calhas, e os dois
   enchimentos (um à frente do fundo do caixote, outro por cima do teto).
5. «Preço» do artigo. Resultado na lista: 2 portas 2220 × 890; 2 linhas de guarnição 2400 × 160; 2 linhas de enchimento com 1760 de
   comprimento (o de cima com 160 de largura); rodapé 1760 × 118; rodateto 1760 × 50; calhas, carros e 4 amortecedores como antes.
6. Mudar a altura do rodapé (clicar no rodapé › «Altura») para **75**. Resultado: as portas crescem para 2263 de altura.
7. Voltar a «Sem aro». Resultado: as guarnições e os enchimentos desaparecem e as portas voltam para dentro do caixote. O rodapé de
   118 e o rodateto ficam (tiram-se ou mudam-se à mão).
8. Artigo com as medidas do imos: largura **1970**, altura **2456**, com aro, rodapé 118 e rodateto 50. Resultado: portas de
   **975 × 2276**, como no `RP_CORRER_02`.

Verificado por mim: ensaio do ecrã («OK») e duas imagens tiradas fora do ecrã (com portas e sem portas). Não verificado: a janela do
Martelo, o preço num orçamento real e se as peças «Guarnição Produzida [2222]» e «Enchimento Guarnição [0000]» existem na Biblioteca
da base onde ele testa (se faltarem, sai o aviso «não existe na Biblioteca de peças»).


## 3D 12.19d — portas de correr: peças do aro, montagem e ferragens à vista por dentro (29-12-2026)

Reparos do teste do Paulo à 12.19c:

- Aro: na vertical «Remate Vertical [2222]»; enchimentos de cima e de baixo «Enchimento Guarnição [2200]»; rodapé «Rodapé [2222]»
  e rodateto «Rodateto [2222]» (o rodapé e o rodateto mudam de variante no momento em que se escolhe «Com aro»).
- Operação manual nova «MONTAGEM PORTA CORRER»: 30 min por porta (corte dos perfis de alumínio + montagem do sistema na porta).
- Esticadores: 2 por porta sem calha puxador; entram no custeio se existir um esticador nas Matérias-Primas, senão fica o aviso.
- No 3D, por dentro do roupeiro, veem-se os rodízios (blocos escuros nos cantos das portas) e os esticadores (2 barras por porta).

### Guião de teste (Martelo arrancado da pasta principal, pelo VS Code)

1. Orçamentos › abrir o **261290_01** › «Configurar 3D». A marca de cima tem de dizer «3D 12.19d».
2. Clicar numa porta do `RP_01`. Em «Aro à volta das portas» escolher **«Sem aro»** e logo a seguir **«Com aro»** (é ao escolher
   «Com aro» que o rodapé e o rodateto mudam de variante). Resultado: o desenho fica como estava.
3. Clicar no rodapé. Resultado: em «Variante (orlas)» está **[2222]**. Clicar no rodateto: também **[2222]**.
4. Com as portas «Fechadas», rodar o 3D para ver o roupeiro por trás, por dentro (como no último recorte do teste da 12.19c).
   Resultado: na face de dentro de cada porta veem-se **4 blocos escuros** (rodízios, nos cantos) e **2 barras verticais**
   (esticadores).
5. Clicar numa porta › «Puxador» = «Calha puxador (Wave / Style)». Resultado: as 2 barras dos esticadores desaparecem; os rodízios
   ficam. Voltar a «Sem puxador».
6. «Preço» do artigo. Resultado na lista:
   - 2 linhas **Remate Vertical [2222]** de 2400 × 160;
   - 2 linhas **Enchimento Guarnição [2200]** com 1760 de comprimento;
   - **Rodapé [2222]** e **Rodateto [2222]**;
   - operação **MONTAGEM PORTA CORRER**, 30 min × 2 (uma por porta);
   - esticadores: 4 unidades de ferragem solta, se as Matérias-Primas tiverem um esticador; senão, nos avisos, «faltam 4
     esticadores de porta».
7. Mudar para 3 portas (clicar numa porta › «N.º de portas» = 3). Resultado: a operação passa a 30 min × 3 e os esticadores a 6.
8. No painel do artigo, em «Operações manuais», a frase da montagem automática fala agora também das portas de correr. Desligar a
   caixa: a «MONTAGEM PORTA CORRER» sai do preço (como a das gavetas). Voltar a ligar.

Verificado por mim: ensaio do ecrã («OK»), bateria completa (7040 testes) e imagens tiradas fora do ecrã, por dentro do roupeiro.
Não verificado: a janela do Martelo; o preço num orçamento real; a troca de variante do rodapé e do rodateto ao escolher «Com aro»
(não tem ensaio automático); se as Matérias-Primas da base de teste têm o esticador.


## 3D 12.19e — sistemas de correr: quantidades, aro com guarnição «L», ValueSet e puxadores Viefe (31-12-2026)

Pedidos do Paulo ao retomar as portas de correr:

- Rodízios: conjunto / jogo (FLOW 2 FER0197, «CONJ ESQ/DIR» FER0055 e FER0192) = 1 por porta; rodízio avulso (FER0056 em baixo,
  FER0057 em cima) = 2 por porta.
- Amortecedores FLOW 2: 1 conjunto por porta (antes 4 por roupeiro). Com o rodízio de cima que já traz o amortecedor, não repete.
- Aro: opção nova «Com aro e guarnição «L» em cima e em baixo» (frente «Guarnição Produzida [2222]» de 70 + enchimento [2200];
  na vertical continua o «Remate Vertical [2222]» de 160).
- Modelos ValueSet: ao abrir o modelo, as descrições acompanham as Matérias-Primas (os preços não).
- Seletor «Selecionar Matéria-Prima»: ordena por coluna.
- Matérias-Primas: 4 puxadores de embutir Viefe, FER0206 a FER0209, por validar.

### Guião de teste (Martelo arrancado da pasta principal, pelo VS Code)

1. Matérias-Primas › pesquisar «VIEFE». Resultado: FER0206 CUBIC 160, FER0207 TAP Ø40, FER0208 TAP Ø60, FER0209 CLOS 160, todos PUXADOR / FERRAGENS / INTERFER, com «POR VALIDAR» nas Observações.
2. Matérias-Primas › editar a descrição de uma ferragem de correr (ex.: acrescentar um «X» no fim da FER0050) › Guardar.
3. Configurações › Modelos ValueSet › abrir «1_ROUP_STD». Resultado: a linha de estado diz «1 descrições atualizadas pelas
   Matérias-Primas» (ou mais, se a matéria-prima estiver em várias linhas) e a linha da FER0050 mostra a descrição nova. Um
   nome de opção escrito à mão não muda. Voltar a pôr a descrição como estava e reabrir o modelo.
4. No mesmo modelo: «Editar Linha» numa linha de correr › «Selecionar Matéria-Prima» › clicar no título «Preço líquido».
   Resultado: a lista ordena pelo preço como número (um preço de 4 € antes de um de 11 €); novo clique inverte. Escolher uma linha com
   duplo clique: entra a matéria-prima dessa linha, não a que estava nessa posição antes de ordenar.
5. Orçamento 261290_01 › «Configurar 3D». A marca tem de dizer «3D 12.19e».
6. Clicar numa porta do roupeiro › em «Aro à volta das portas» escolher «Com aro e guarnição «L» em cima e em baixo»; em
   «Puxador» escolher «Calha puxador (Wave / Style)». Resultado: nas «Peças do artigo», o rodapé e o rodateto ficam com a
   variante «Guarnição Produzida[2222]» e 70 de altura.
7. «Preço». Resultado para 2 portas: 2 calhas de cima e 2 de baixo FLOW (a barra de 2,35 m se chegar, senão a de 3,90 m);
   rodízios FLOW 2 qt 2 (1 por porta); amortecedor FLOW 2 qt 2 (1 por porta); calha puxador WAVE qt 2 (a de 2,35 m se a porta
   tiver até 2350 de altura); 2 «Remate Vertical [2222]» de 160; 2 «Guarnição Produzida [2222]»; 2 «Enchimento Guarnição
   [2200]»; «MONTAGEM PORTA CORRER» 30 min × 2. Com portas de 19 mm sai o aviso «a calha puxador Wave / Style pede portas de 16 mm».
8. No ValueSet do item, trocar o rodízio de baixo para FER0056 e o de cima para FER0057 › «Preço». Resultado: 4 de cada
   (2 por porta). Trocar o de cima para FER0055: 2 (1 por porta) e a linha do amortecedor desaparece.
9. Em «Puxador» escolher «Puxador de embutir» e, na ferragem do puxador, um dos Viefe. Resultado: 1 puxador por porta e, sem
   calha puxador, o aviso dos esticadores (ainda não há esticador nas Matérias-Primas).

Verificado: ensaio do ecrã («OK»), testes novos do serviço dos modelos e do seletor, bateria completa, e uma simulação fora do
ecrã com as referências reais. Não verificado: a janela do Martelo; o preço real; os passos 2 a 4 e 8 e 9 à mão; 3 ou mais portas.

## 3D 12.19f — portas de correr: puxador, esticadores e calha U no painel; amortecedor FLOW 2 por calha (31-12-2026)

Pedidos do Paulo depois de validar as Matérias-Primas e o modelo `1_ROUP_STD`:

- No painel das portas de correr aparecem as ferragens que entram (puxador de embutir ou calha puxador, esticadores, calha U),
  para trocar a referência, a quantidade ou tirar.
- Puxador de embutir: por defeito o 1.º «PUXADOR…» da linha «Puxador Portas Correr» do ValueSet (o Viefe TAP Ø60). No 3D o
  TAP é redondo; o CUBIC e o CLOS são retangulares.
- Esticadores: opção «Pela regra / Com / Sem». Pela regra entram sem calha puxador e não entram com Wave / Style. 1 por porta
  até 600 mm de largura, 2 acima disso; FER0211 (EVEN 2290) para portas de 2390 mm ou mais, FER0210 (EVEN 1970) abaixo disso.
- Calha U: opção «Pela regra / Sem / Em cima / Em baixo / Cima e baixo». Pela regra entra em baixo com o rodízio FER0056 e em
  cima com o FER0055. Ao metro, pela largura da porta.
- Amortecedor FLOW 2 (FER0192): 1 conjunto por calha de cima (2 por roupeiro). FER0055: 1 por porta.
- Matérias-Primas: esticadores FER0210 e FER0211, por validar.

### Guião de teste (Martelo arrancado da pasta principal, pelo VS Code)

1. Matérias-Primas › pesquisar «ESTICADOR». Resultado: FER0210 «ESTICADOR P/ PORTA ROUPEIRO EVEN 1970 MM» (Ref PHC FF00741) e
   FER0211 «… EVEN 2290 MM» (Ref PHC FF00997), EMUCA, com «POR VALIDAR» nas Observações. Validar tipo, preço e margem.
2. Orçamento 261290_01 › «Configurar 3D». A marca tem de dizer «3D 12.19f».
3. Clicar numa porta do RP_01. Resultado: nos parâmetros há dois grupos novos, «Esticadores de porta» e «Calha U na porta
   (reforço dos rodízios)», os dois em «Pela regra».
4. Com «Calha puxador (Wave / Style)» escolhida: por baixo, em «Ferragens (pela regra, editáveis)», aparece só a linha «Calha
   puxador (Wave / Style)», com a WAVE anodizado mate e 2 un. Por dentro do roupeiro não há esticadores.
5. Escolher «Puxador de embutir». Resultado: a lista de ferragens passa a ter «Puxador de embutir» (Viefe TAP Ø60, 2 un) e
   «Esticador de porta» (4 un: 2 por porta, porque cada porta tem mais de 600 mm). No 3D vê-se um disco redondo em cada porta
   e, por dentro, 2 esticadores por porta.
6. Na linha «Puxador de embutir», escolher o CUBIC 160 (procurar «CUBIC»). Resultado: no 3D o puxador passa a retangular.
7. Em «Esticadores de porta» escolher «Sem esticadores». Resultado: a linha «Esticador de porta» sai da lista e os esticadores
   desaparecem do 3D. Voltar a «Pela regra».
8. Em «Calha U na porta» escolher «Cima e baixo». Resultado: aparecem «Calha U em cima da porta» e «Calha U em baixo da porta»,
   cada uma com cerca de 1,78 ml (2 portas de 890), e no 3D um perfil no topo de cima e no de baixo de cada porta. Voltar a
   «Pela regra»: saem as duas (os rodízios são FLOW 2).
9. «Preço». Resultado para 2 portas com puxador de embutir: calhas FLOW 2 + 2; rodízios FLOW 2 qt 2; amortecedor FLOW 2 qt 2
   (1 por calha de cima); «Puxador» qt 2 com o Viefe escolhido; esticadores qt 4 (FER0210 se a porta tiver menos de 2390 de
   altura, FER0211 se tiver mais); remates, guarnições e enchimentos como na 12.19e; «MONTAGEM PORTA CORRER» 30 min × 2.
10. No ValueSet do orçamento, pôr o rodízio de baixo FER0056 na prioridade 1 › voltar ao 3D › «Preço». Resultado: rodízio de
    baixo qt 4 (2 por porta) e uma linha «Calha porta correr U» qt 2 com a largura da porta. Repor a prioridade.

Verificado: ensaio do ecrã («OK») com estes casos, bateria completa e simulação fora do ecrã com as referências reais. Não
verificado: a janela do Martelo; o preço real; os passos 6, 8 e 10 à mão.

## 31-12-2026 — Configurador 3D 12.19g: material das portas de correr + 261290_01 montado

**O que mudou:** as portas de correr passam a usar por defeito a linha «Material Portas Correr» do ValueSet (no
261290_01 é o MDF de 16 mm). Os 5 roupeiros de correr do 261290_01 foram montados no rascunho 3D (6 artigos; o RP_03,
em L, são o RP_03 e o RP_03B), com FLOW 2, calha puxador vertical, aro com guarnição «L» de 70 em cima e em baixo e
régua vertical de 160 [2222].

**Guião de teste**

1. Fechar o configurador 3D, se estiver aberto, e abrir o Martelo pela pasta principal.
2. Orçamentos › 261290_01 › «Configurar 3D». A marca tem de dizer «3D 12.19g».
3. No RP_01 pode aparecer a pergunta «a revisão do rascunho difere… Abrir o desenho gravado?»: responder **Cancelar**
   (mantém o rascunho novo).
4. Devem estar 6 artigos: RP_01 (5 portas, 4460), RP_02 (5 portas, 4690), RP_03 (4 portas, 2950), RP_03B (2 portas,
   2050), RP_04 (2 portas, 1753) e RP_05 (2 portas, 1250).
5. Clicar numa porta do RP_01: o material tem de ser o MDF de 16 mm («Material Portas Correr») e não deve aparecer o
   aviso «a calha puxador Wave / Style pede portas de 16 mm».
6. «Sem portas»: 5 colunas (prateleiras; 3 com maleiro, varão e 3 gavetas; 1 com maleiro, varão e 2 prateleiras).
7. «Preço» em cada artigo e conferir no custeio: portas no MDF de 16 mm, 2 + 2 calhas FLOW, 1 jogo de rodízios por
   porta, 2 amortecedores FLOW 2, 1 calha puxador por porta, 2 réguas verticais [2222], 2 guarnições [2222],
   2 enchimentos [2200] e «MONTAGEM PORTA CORRER» de 30 min por porta.
8. No RP_01 e no RP_02 o aviso «vão 2 barras por calha, com emenda» é esperado (a calha maior tem 3,90 m).
9. O RP_03B ainda não tem item: «Criar no Martelo» cria-o.

**Resultado esperado:** 6 artigos sem erros de desenho; portas de 2258 × 900 (RP_01), 2398 × 946 (RP_02),
2398 × 743 (RP_03), 2398 × 1015 (RP_03B), 2396 × 867 (RP_04) e 2393 × 615 (RP_05).

## 31-12-2026 — Configurador 3D 12.19h: calhas no sítio, barras de 2,35 m, bloco sem recuo, Page Up / Page Down

**Guião de teste**

1. Fechar o configurador 3D e voltar a abrir: Orçamentos › 261290_01 › «Configurar 3D». A marca tem de dizer «3D 12.19h».
2. RP_01, «Sem portas»: as calhas (barras escuras) têm de estar dentro do roupeiro, em cima e em baixo, de um remate
   vertical ao outro. Ver o mesmo no roupeiro que foi rodado para o «L».
3. Clicar num bloco de gavetas: em «Divisão linear do grupo (profundidade)» deve estar `0:1` e as frentes das gavetas
   ficam à face da frente do caixote.
4. Com o rato por cima do painel da direita, carregar em Page Down e Page Up: o painel desce e sobe. O mesmo no da esquerda.
5. «Preço de RP_01»: calha superior FLOW de 2,35 m × 4 e calha inferior FLOW de 2,35 m × 4, com o aviso «vão 2 barras
   de 2350 mm por calha, com emenda».

**Resultado esperado:** calhas no sítio em todos os artigos (também nos deslocados e rodados), blocos de gavetas sem
recuo e 4 + 4 calhas de 2,35 m no RP_01 e no RP_02.

## 31-12-2026 — Configurador 3D 12.19i: bloco de gavetas a 30 mm e 2 calhas puxador por porta

**Guião de teste**

1. Fechar o configurador 3D e voltar a abrir: Orçamentos › 261290_01 › «Configurar 3D». A marca tem de dizer «3D 12.19i».
2. Num roupeiro de correr, Biblioteca › arrastar um bloco de gavetas para uma zona vazia. Clicar no bloco: em
   «Divisão linear do grupo (profundidade)» deve estar `30mm:1`. Os blocos que já lá estavam ficam como estão.
3. RP_01 (calha puxador Wave / Style), portas «Fechadas»: cada porta tem uma calha puxador em cada uma das 2 verticais.
4. «Preço de RP_01» › «Simulação completa»: a linha «PUXADOR_PORTA_CORRER» tem quantidade 10 (5 portas × 2).
5. Num roupeiro com «Puxador de embutir»: continua 1 puxador por porta.

**Resultado esperado:** bloco novo com `30mm:1`; 2 calhas puxador por porta no 3D e no custeio; puxador de embutir sem alteração.

## 31-12-2026 — Configurador 3D 12.19j: refazer custeio pelo desenho, contas nas medidas, portas de correr abertas

**Guião de teste**

1. Fechar o Martelo e voltar a abri-lo (a parte nova do botão está no Python). Orçamentos › 261290_01 › «Configurar 3D».
   A marca tem de dizer «3D 12.19j».
2. Separador RP_01 (🔒 Protegido) › «Rever custeio protegido» › «Refazer custeio pelo desenho». Aparece a confirmação
   com o preço antigo e o novo; escolher «Eliminar e refazer». O separador deixa de dizer «Protegido» e mostra o preço novo.
3. No Martelo, Custeio do RP_01: as linhas antigas do teste saíram e estão lá só as do desenho.
4. Clicar no RP_01 e, em «Largura L», escrever `4460-650` e Enter: o campo mostra `3810` a vermelho e, por baixo,
   «ƒ = 4460-650». Clicar no campo: aparece a conta para corrigir. Escrever `4460`: a conta desaparece.
5. Vista «Abertas» num roupeiro de 5 portas (RP_01): a última porta abre para dentro do roupeiro.
6. RP_01, RP_02 e RP_03B: os avisos «Enchimento de baixo / de cima (calhas) … não cabe na placa» desaparecem. Em
   «Sem portas» cada enchimento aparece em 2 pedaços e, em «Preço», há 4 linhas de enchimento [2200] em vez de 2.

**Resultado esperado:** custeio do RP_01 igual ao desenho, sem linhas antigas; medidas aceitam contas e mostram-nas;
nenhuma porta de correr fica fora do roupeiro quando abertas; enchimentos maiores do que a placa partidos em 2.

## 31-12-2026 — Auditoria antes da versão nova: envio para o Cut-Rite que falha e código do erro no aviso de versão

Relatório completo: `LE_CLAUDE\01_MARTELO\TEMAS\07_Arquitetura_Build_Qualidade\AUDITORIA_PRE_VERSAO_20261231_v1.md`.

- **Lista Material Integrada:** quando o «Enviar Cut-Rite» falhava (29-12, obra 2150_01_01) ou nem começava, a lista
  ficava dada como enviada, com os IDs presos. Agora desfaz só o que esse envio marcou e avisa.
- **Aviso de versão no login:** o diário passa a dizer o código do erro do MySQL («OperationalError 1142» = a conta não
  pode ler a tabela `alembic_version`). O aviso só funciona depois de o Paulo dar esse direito às contas (ver relatório).

**Guião de teste**

1. Produção › obra pequena › «Lista Material Integrada» › «Enviar Cut-Rite» com tudo normal. Esperado: plano criado,
   caixa das fases, cadeado dos IDs, como antes.
2. Repetir numa obra de teste e fechar o Cut-Rite a meio do envio. Esperado: a Produção mostra «Não foi possível concluir
   o envio para o CUT-RITE»; na lista, a linha de estado diz «O envio para o CUT-RITE falhou: a lista não ficou dada como
   enviada. Corrija e envie outra vez.»; a caixa das fases fecha-se sozinha se ainda estiver aberta; não há cadeado nos
   IDs; no separador «Histórico» aparece «O envio para o Cut-Rite falhou: a lista não ficou dada como enviada».
3. Numa lista que já tinha sido enviada com sucesso, repetir o passo 2. Esperado: os IDs continuam presos (as etiquetas
   já feitas não mudam).
4. Com duas listas abertas, «Enviar Cut-Rite» na primeira e logo a seguir na segunda. Esperado: «Já está um envio para o
   CUT-RITE a decorrer» e a segunda lista não fica marcada como enviada.
5. Fechar e abrir o Martelo; abrir `%LOCALAPPDATA%\Martelo Orcamentos V3\diario_martelo.log`. Esperado: se o aviso de
   versão não conseguir ler a base, a linha diz «Revisão da base indisponível (OperationalError 1142)».

**Resultado esperado:** um envio falhado nunca deixa a lista «enviada»; um envio bom fica como sempre.

## 31-12-2026 — Configurador 3D: portas de correr FLOW 2 ligadas também no Martelo instalado

Decisão do Paulo (31-12-2026): `ensaios_configurador()` passa a devolver sempre `portas_correr: True`. Até aqui as
portas de correr só entravam no custeio com o Martelo a correr pelo código; no instalador ficavam «fora da biblioteca».

**Guião de teste** (só se pode fazer depois de instalar a versão nova)

1. Num PC com o Martelo instalado na versão nova: Orçamentos › abrir um orçamento de teste › «Configurar 3D».
2. Juntar «Portas de correr» a um roupeiro. Esperado: o painel mostra os campos do sistema (sistema, sobreposição,
   puxador, aro, esticadores, calha U) e não aparece o aviso «fora da biblioteca».
3. «Preço». Esperado: linhas das portas, calhas, carros, amortecedores e puxadores com custo.
4. Abrir o 261290_01 › «Configurar 3D». Esperado: os artigos com portas de correr abrem sem avisos de «fora da
   biblioteca» e o preço é o mesmo que se vê no Martelo a correr pelo código.

**Resultado esperado:** portas de correr com custeio iguais no instalador e no código.

## 31-12-2026 — Versão 1.0.45

Versão pedida pelo Paulo a 31-12-2026, depois da auditoria. Leva tudo o que entrou no `main` desde a 1.0.44 (`34c6c23`).
Bateria completa antes de subir o número: 7046 testes passaram. Sem migrações por aplicar (base real na `20261228_127`).
Novidades para os colegas: `Novidades_Martelo_V3_1.0.45.html` e `.pdf`, na pasta `Novidades` do servidor.

**Guião de teste** (num PC com a 1.0.45 instalada)

1. Instalar `Setup_Martelo_V3_1.0.45.exe` por cima e abrir o Martelo. «Reportar problema» (em cima à direita).
   Esperado: a 1.ª linha diz 1.0.45. Ao entrar não aparece nenhum aviso de versão.
2. Ajuda › «Novidades das versões». Esperado: abre a página da 1.0.45.
3. Orçamentos › 261290_01 › «Configurar 3D». Esperado: a marca diz «3D 12.19j»; os 6 artigos com portas de correr
   abrem sem avisos «fora da biblioteca»; «Preço» dá o mesmo valor que no Martelo a correr pelo código. Não gravar se
   o preço for diferente.
4. Num orçamento de teste, «Configurar 3D» › juntar «Portas de correr» a um roupeiro › «Preço». Esperado: linhas das
   portas, calhas, rodízios, amortecedores e puxadores com custo.
5. Produção › obra pequena › «Lista Material Integrada» › «Enviar Cut-Rite» com tudo normal. Esperado: plano criado,
   caixa das fases e cadeado dos IDs, como antes.
6. Numa obra de teste, repetir e fechar o Cut-Rite a meio do envio. Esperado: «O envio para o CUT-RITE falhou: a lista
   não ficou dada como enviada. Corrija e envie outra vez.»; sem cadeado nos IDs; linha do envio falhado no «Histórico».
7. Com duas listas abertas, «Enviar Cut-Rite» na primeira e logo a seguir na segunda. Esperado: «Já está um envio para
   o CUT-RITE a decorrer».
8. Produção › Funções › «Consultar e criar placas…» › criar o ZIP de um material com textura nova, importar no
   Organizer e ver no iX CAD se a textura bate certo (guião da secção «Textura nova dentro do ZIP»).
9. Orçamento com «Ref. Cliente» › Relatórios › «Enviar Orçamento por Email». Esperado: os desenhos do cliente aparecem
   na lista de anexos. Cancelar.
10. Custeio de um item: escrever `0,5` no desperdício de uma placa. Esperado: conta como 0,5 %.

**Resultado esperado:** versão 1.0.45 em todos os PCs, portas de correr com custeio no instalador e um envio falhado
para o Cut-Rite nunca deixa a lista «enviada».

**Não verificado antes de publicar:** o programa instalado (só o que vai dentro do instalador), o «Enviar Cut-Rite» com
o Cut-Rite verdadeiro e as portas de correr no instalador.

## 31-12-2026 — Configurador 3D 12.19k: calha puxador Wave / Style leva sempre a calha U em cima e em baixo

Reparo do Paulo: porta de correr com puxador vertical Wave / Style e a calha U em «Pela regra» não tinha calha U no
custeio. A regra só olhava para os rodízios (FER0055 / FER0056); com os rodízios FLOW 2 dava zero. Passa a valer:
calha puxador Wave / Style + «Pela regra» = calha U em cima e em baixo, ao metro, com a largura da porta.
Só no código (`main` local); os colegas só a recebem na próxima versão instalada.

**Guião de teste** (Martelo a correr pelo código, num orçamento de teste, por exemplo o 261226_02)

1. Orçamentos › abrir o orçamento › «Configurar 3D». Esperado: a marca em cima diz «3D 12.19k».
2. Biblioteca › juntar um roupeiro de correr de 2 portas (ou «Portas de correr» num roupeiro). Clicar numa porta.
3. No painel, «Puxador» = «Calha puxador (Wave / Style)»; deixar «Calha U na porta (reforço dos rodízios)» em
   «Pela regra». Esperado: em «Ferragens (pela regra, editáveis)» aparecem «Calha U em cima da porta» e «Calha U em
   baixo da porta», cada uma com os metros = n.º de portas × largura da porta (2 portas de 900 mm = 1,8 ml), e no 3D
   vê-se a calha em cima e em baixo de cada porta.
4. «Preço». Esperado: linha «CALHA_PORTA_CORRER_U» com quantidade 4 (2 portas × cima e baixo) e comprimento = largura
   da porta, com a referência da linha «Sistema Correr Calha U» do ValueSet (FER0054 no modelo habitual).
5. Mudar «Calha U na porta» para «Sem» › «Preço». Esperado: a linha da calha U desaparece.
6. Voltar a «Pela regra» e mudar o puxador para «Puxador de embutir». Esperado: com os rodízios FLOW 2 não há calha U
   (como antes).
7. Abrir o orçamento onde viu a falha › «Configurar 3D» › «Atualizar todos». Esperado: os artigos com Wave / Style
   avisam que o preço mudou e pedem confirmação; depois de confirmar, o custeio já tem a calha U.

**Resultado esperado:** com puxador Wave / Style, a calha U de cima e de baixo está sempre no custeio, salvo se for
tirada à mão no painel.

**Não verificado:** na janela verdadeira do Martelo (só no ensaio do ecrã, com dados fictícios) nem no orçamento onde
o Paulo viu a falha (não sei o número).

## 02-01-2027 — Converter Orçamento na viragem de ano: o ano da obra é o da encomenda, não o do orçamento

Visto pelo Paulo na base real: o orçamento 261287 (de 2026, cliente J.F. VIVA) tem a encomenda PHC nº 1 de 2027. O
«Converter Orçamento» usou o ano do orçamento e criou a obra `26.0001_01_01_JF_VIVA`: foi ao PHC buscar a encomenda
nº 1 de **2026**, que é da PCTS (datas e descrição dos artigos), e ligou a obra à pasta `2026\…\0001_PCTS`, onde
deixou um atalho. A obra da PCTS nunca existiu no Martelo (é do tempo do V2), por isso nada foi escrito por cima.

O que mudou (só no código, `main` local; os colegas só recebem na próxima versão instalada):

- Depois de escolher o orçamento, o Martelo pergunta o **Ano da encomenda**, já preenchido com o ano em que o PHC tem
  esse número de encomenda **para esse cliente** (o mais recente). Sem PHC, propõe o ano atual e diz que não
  confirmou. O campo é editável.
- Se, no ano escolhido, a encomenda do PHC for de outro cliente, a conversão pára e nada é criado.
- Se já existir uma obra com esse ano e número (escrito `1` ou `0001`), pára e diz de que cliente é.
- A pasta: se a que existe no servidor (ou a pasta-mãe) tiver o nome de outro cliente, o Martelo avisa e só a usa
  com um «Sim» (a resposta por omissão é «Não»). Os botões que ligam a pasta sozinhos (Lista Material, CUT-RITE…)
  deixam de ligar uma pasta de outro cliente.
- A pasta do ano (`Dep_Producao\2027\Encomenda de Cliente\…`) é criada quando ainda não existe.
- Encomendas de Cliente Final (`_320`) deixam de ir ao PHC buscar datas e descrições (traziam as da encomenda 320).
- A lista do «Converter Orçamento» dá um orçamento como «já passado para produção» pela obra ligada a ele, mesmo que
  a obra seja de outro ano; uma obra do mesmo ano e número mas de outro cliente já não o esconde.

**Guião de teste** (Martelo a correr pelo código; olhar para a etiqueta da base)

1. Produção › «Converter Orçamento» › escolher o 261287 (J.F. VIVA, Nº Enc PHC 0001) › OK.
   Esperado: aparece «No PHC, a encomenda 0001 deste cliente é de 2027.» com o Ano **2027** preenchido.
2. OK. Esperado: «Obra criada: 27.0001_01_01_JF_VIVA», Data Início 02-01-2027, Data Entrega 30-01-2027, Descrição
   artigos com «Proposta no. 1287…» e o roupeiro de 6 portas.
3. À pergunta «Quer criar agora a pasta…», o caminho proposto é
   `…\Dep_Producao\2027\Encomenda de Cliente\0001_JF_VIVA\0001_01_JF_VIVA\0001_01_01_JF_VIVA`. «Sim». Esperado: a
   pasta 2027 é criada com essa estrutura e fica gravada na obra; o atalho do orçamento fica em `0001_JF_VIVA`.
4. Na página Produção: Ano 2027, Nome Plano CUT-RITE e Nome Enc IMOS IX `0001_01_27_JF_VIVA`, contador «Obras 2027: 1».
5. Contraprova: noutro orçamento de 2026 com encomenda de 2027, mudar o Ano para 2026 na pergunta. Esperado: aviso
   «No PHC, a encomenda nº … de 2026 é de «…», não do cliente deste orçamento» e nenhuma obra criada.
6. «Converter Orçamento» outra vez: o 261287 já não aparece; a pesquisar por ele, o motivo é «já foi passado para
   produção (27.0001_01_01_JF_VIVA)».

**Resultado esperado:** a obra nasce no ano da encomenda, com os dados e a pasta do cliente certo.

**Não verificado:** na janela verdadeira do Martelo (só testes automáticos e uma consulta de leitura ao PHC
verdadeiro, que deu 2027 para a J.F. VIVA e travou o 2026).

**Reposição (02-01-2027, com o «sim» do Paulo):** a obra id 1025 da `martelo_v3` passou a `27.0001_01_01_JF_VIVA`
(ano 2027, datas 02-01-2027 / 30-01-2027, descrição da encomenda de 2027, pasta vazia para ser criada em 2027 pelo
botão «Abrir»). O atalho e a cópia na pasta da PCTS são apagados à mão pelo Paulo. Com a obra já corrigida, os passos
1 a 3 do guião fazem-se com outro orçamento de 2026 que tenha encomenda de 2027; para a 27.0001 basta «Abrir» a
pasta e confirmar o caminho do passo 3.

### Revisão da mudança de ano nos outros menus (02-01-2027)

Corrigido (o mesmo erro, noutro sítio):

- **Novo Processo:** a verificação de obra repetida comparava o texto (`1` contra `0001`); agora é a mesma encomenda.
- **Preço externo das encomendas de Cliente Final:** o total do Streamlit era somado só pelo número. O Streamlit
  recomeça a numeração em cada ano (a `_000` é de 2026), por isso a `_007` de 2027 ia receber o preço da de 2026.
  Passa a ser por ano e número.
- **Menu Encomendas (3 separadores):** o «Ano mínimo» estava fixo em 2026; passa a ser o ano anterior ao atual.

Visto e certo, sem mexer:

- Novo Processo: propõe o ano atual, procura no PHC / Streamlit por número **e** ano, cria a pasta do ano.
- Orçamentos: a numeração de 2027 começa em 270001; a proposta do PHC usa o ano de hoje; a pasta do ano é criada.
- Nomes Cut-Rite e iMos, pasta `ANO_2027` do iMos, Lista Material, analisador de estados e preços do PHC: usam o
  ano da obra. É por isso que o ano da obra tem de ser o da encomenda.
- Pasta CNC `<ano>_MPR`: usa o ano de hoje e é criada ao enviar (decisão do Paulo: pasta nova em cada ano).
- Contador «Obras 2027», Ocorrências, Início, Registo de horas (feriados calculados para qualquer ano).

**Decidido pelo Paulo (02-01-2027):** no «Novo Modelo/Versão» feito em 2027 para uma encomenda de 2026, o ano
continua a ser o da encomenda de origem (2026), no Martelo e nas pastas. Mudar para 2027 faria a obra colidir com a
encomenda PHC do mesmo número em 2027. O código já fazia assim; nada foi alterado.

**Guião de teste (revisão)**

1. Encomendas › separador das encomendas PHC. Esperado: «Ano mínimo» = 2026 (ano anterior); «Carregar» mostra 2026 e 2027.
2. Produção › «Novo Processo» › PHC. Esperado: Ano 2027 proposto; pesquisar a encomenda 2 (ou outra de 2027) mostra
   o cliente de 2027; OK cria `27.0002_01_01_…` e a pasta em `Dep_Producao\2027\Encomenda de Cliente\`.
3. Produção › «Novo Processo» com Ano 2027 e a encomenda 1. Esperado: aviso de que a encomenda já tem obra
   (27.0001_01_01_JF_VIVA), sem criar outra.

### Orçamentos: o Nº Enc PHC fica sempre com 4 algarismos (02-01-2027)

Pedido do Paulo: o PHC dá «2», mas o que identifica a encomenda no Martelo são 4 algarismos. Ao escrever «2» no
orçamento fica gravado «0002».

- `normalizar_numero_encomenda` (em `orcamento_encomenda_phc_service.py`): números puros levam zeros à esquerda até
  4 algarismos; `_320` (Cliente Final) e textos ficam como estão. Vale para o «Editar Orçamento», para o orçamento
  novo e para qualquer gravação das encomendas de uma versão.
- «2» e «0002» contam como a mesma encomenda: não entram as duas na mesma versão, e o botão «Principal» e o
  «Converter Orçamento» aceitam as duas formas (há 2 orçamentos antigos na base real gravados sem zeros: 710 e 977;
  não foram alterados).

**Guião de teste**

1. Orçamentos › pesquisar 2611033 › «Editar Orçamento» (261166_01). Em «Encomendas PHC» escrever `2` › «Adicionar».
   Esperado: a lista mostra `★ 0002`.
2. Escrever `0002` › «Adicionar». Esperado: aviso de que a encomenda «0002» já existe nesta versão.
3. «Guardar». Esperado: a coluna «Enc PHC» da lista de orçamentos mostra `0002`.
4. Produção › «Converter Orçamento». Esperado: o 261166 aparece com a encomenda `0002` e, ao escolher, o Ano
   sugerido é 2027.
