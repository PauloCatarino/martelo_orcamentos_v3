# Martelo V3 · Configurador 3D · 13 de dezembro de 2026

## Revisão 3D 12.14a · 14 de dezembro de 2026

### Conferência e atualização por linha

Num artigo gravado e desbloqueado, abrir «Comparar / versão» → «Operações, ferragens e orlas». A decisão inicial é «Manter». Marcar as linhas a aceitar, conferir a prévia do preço unitário com margens e confirmar. Os valores da tabela são custos diretos. Nas orlas, o custo da operação de orlagem também entra no recálculo da produção. Uma prévia desatualizada obriga a repetir a comparação.

A ação aplica diferenças em linhas existentes de origem identificável. Inclui operações do desenho com a mesma descrição, tempo e custo CNC na mesma máquina, ferragens compatíveis e orlas de placas com as mesmas dimensões e quantidades. Preserva as outras linhas, incluindo extras manuais. Não insere nem elimina componentes, não substitui listas de operações locais, não altera o desenho gravado e não recalcula o LED separado. Para mudanças estruturais, usar uma nova versão. Alterar apenas o preço líquido continua disponível em «Escolher preços por linha».

### Configurador

- Prateleiras horizontais fixas e amovíveis, incluindo as com varão, recuperam «Material da peça». A opção «Seguir» transmite ao custeio a chave de origem juntamente com a referência. Isto permite distinguir preços locais diferentes para a mesma placa.
- Nas gavetas exteriores, regular o recobrimento adicional por frente em cima e em baixo. A caixa fica limitada pelo espaço útil. Uma colisão detetada com outra placa no mesmo módulo impede a simulação desse artigo. A verificação usa volumes retangulares na posição fechada. Confirmar à parte recortes, ferragens, movimento e interferências entre módulos.
- A regra de pés da biblioteca usa a medida de corte do fundo quando disponível. Mantêm-se os ajustes explícitos e a conferência das divergências. Verificar no posto as fórmulas específicas da biblioteca real.
- Portas de aro permitem escolher dobradiças, puxador ou ambos por folha. Por defeito não somam extras. Confirmar o conteúdo da cotação. A projeção da textura usa o eixo do comprimento de corte e pressupõe veio vertical no JPG.
- O ValueSet apresenta alternativas em linhas expandidas. O inspetor mostra prioridades do item e mantém a procura nas Matérias-Primas.

### Apresentação e validação

O botão de tema no cabeçalho memoriza a preferência local. O tema escuro mantém tabelas e campos claros para preservar as cores de estado. Confirmar no Windows os menus e formulários específicos de Produção e Orçamentos. O configurador Web mantém o seu tema próprio.

Ensaios com dados fictícios em SQLite e Qt fora do ecrã. O caso de quatro placas usa um preço de teste fictício sem alterar o catálogo. Não valida o orçamento real nem o preço comercial. Sem instalador ou migração de dados.

## Revisão 3D 12.13e · 13 de dezembro de 2026

### Fase 1 · Orlas de peças compostas

Em «Verificar orçamento 3D», a simulação compara cada componente de placa com a variante da biblioteca por aresta C1, C2, L1 e L2. A mensagem identifica a origem, a peça composta e cada diferença. Nas gavetas, a conferência separa os grupos e considera a quantidade de cada variante. A conferência emite avisos sem corrigir o custeio.

### Fase 2 · Preços por linha

Num artigo 3D gravado e desbloqueado, abrir «Comparar / versão» → «Escolher preços por linha». Cada linha começa em «Manter». Marcar «Aceitar» nas pretendidas, pré-visualizar o efeito no preço unitário do artigo, escolher «Gravar só os preços aceites» e confirmar. Para recusar todas basta fechar. A decisão vale para esta comparação.

Só são propostas diferenças de preço líquido com ligação inequívoca à linha gravada, referência compatível e consumo com custo positivo. Artigos com preço manual e LED separado ficam fora desta ação. As quantidades, operações, orlas, observações, desperdícios e linhas manuais mantêm-se. Os preços aceites são edições locais protegidas e ficam registados no histórico. O desenho e o ValueSet mantêm os valores anteriores, pelo que simulações futuras podem voltar a mostrar diferenças.

A gravação recalcula a proposta e rejeita uma prévia desatualizada. Ensaios isolados com SQLite e interface Qt, incluindo duas portas iguais, operação manual, edição concorrente e troca de aresta L1. Sem publicação ou migração da base real.

## Revisão 3D 12.13d · 13 de dezembro de 2026

### Portas de abrir compradas

Selecionar as portas no configurador 3D. Em **Construção da porta → Fornecimento**, escolher **Aro de alumínio + vidro**. O perfil V01-52 tem 51,8 × 21,2 mm e aba de 7,7 mm. O V07 tem 20 × 20 mm. O desenho admite alumínio natural, preto mate e branco, com vidro incolor, fumado ou espelho. O vidro de 4 mm é uma simplificação visual. O espelho é opaco e não reproduz o reflexo da cena.

Introduzir a descrição e o custo de compra por folha sem IVA a partir da cotação do fornecedor. O preço é comum às folhas do conjunto. Rever a cotação quando mudarem medidas, perfil ou acabamento. O programa não consulta o fornecedor. Cada folha gera uma ferragem local PORTA_ARO em UND com dimensões na descrição. Não existe ficha nova nas matérias-primas. A porta substitui o painel e as ferragens automáticas associadas. Se o fornecedor não incluir dobradiças, puxadores ou trabalhos adicionais, orçamentá-los à parte. O Martelo aplica as margens do orçamento. Falta de preço impede o cálculo. A cotação acompanha o desenho gravado no item e é limpa na transferência temporária e na gravação do módulo em biblioteca.

### ValueSet e textura local

A importação no 3D inclui as alternativas ativas e as respetivas operações, por categoria, no destino escolhido. Expandir as opções sob cada chave para consultar as prioridades. Uma referência principal indisponível mantém a chave anterior com aviso. Rever também as alternativas indisponíveis. O modelo original fica intacto. A simulação usa uma cópia e a gravação continua explícita. Conflitos de prioridade com edições locais podem exigir revisão.

No exemplo do 261246_01 a designação local da linha inclui H1307/ST19. O nome da peça e a pesquisa da textura consideram a descrição dessa linha. O ficheiro EG_H1307_ST19.jpg existe na pasta IVIS. Se o acabamento exato faltar, o simulador procura outro JPG do mesmo decor. A imagem não altera a referência nem o custo.

### Conferência e comparação

A conferência de orlas considera código, metros esperados pelas regras do Martelo, referência, custo e exclusões. Nas origens de estrutura com uma só placa compara também o código da variante com a linha gerada. As composições com várias placas ainda não permitem atribuir cada aresta à peça desenhada de forma inequívoca. A conferência de operações manuais verifica quantidade, máquina, minutos e custo. A comparação de operações associadas considera também parâmetros e repetições.

**Comparar / versão** mostra as quantidades, os preços líquidos e os custos gravados e propostos por linha. Alterações de referência ou dimensão podem aparecer como retirada e nova linha. Linhas indistinguíveis são emparelhadas primeiro por igualdade de conteúdo. A comparação é de consulta. O custeio manual mantém a proteção e os desenhos com uma assinatura antiga podem exigir nova conferência. Continua pendente a aceitação individual de alterações comerciais com histórico.

Validação em isolamento com 357 testes Python e ensaio Qt WebEngine. O teste de reabertura conserva o preço das duas folhas. O teste de importação conserva uma operação na prioridade 3. A pasta IVIS foi consultada apenas para confirmar o ficheiro. O orçamento real 261246_01 não foi aberto nem convertido. Sem migração real e sem instalador.

## Revisão 3D 12.13c · 13 de dezembro de 2026

### Painel de versões

Em Gestão de utilizadores, o administrador pode abrir «Versões por posto». O painel distingue a versão executada da instalada no Windows e compara cada uma com a publicada. Um arranque pelo código local pode mostrar simultaneamente «Código local» e «Atualizar». Cada par de conta e computador guarda apenas o último início de sessão comunicado. «Sem registo» não confirma se o computador está atualizado.

A migração 20261213_125 ficou por aplicar em produção. A recolha depende da tabela, dos acessos de leitura e gravação e de um novo início de sessão pelo código que inclui o registo. O ensaio com 12 utilizadores fictícios em SQLite cobriu a pesquisa, a atualização do painel e a ausência da tabela. A reversão da migração recusa eliminar registos existentes. Em MySQL 8.0.42 temporário, a migração e a reversão com tabela vazia passaram. Dois registos por cada uma das 12 contas fictícias resultaram em 12 linhas atualizadas. A reversão com dados foi bloqueada como previsto. Falta validar nos postos reais após ativação. Não foi criado instalador.

### Fase 1 · Conferência do custeio

Na biblioteca local JF_VIVA · validar, o modelo `ILHA_5+5_J_2_CAIXOTES_2_VIDROS` mantém dois caixotes independentes. A moldura de 100 mm e a travessa central de 200 mm deixam duas aberturas de 620 × 450 mm na ilha de 1640 × 650 mm. Cada vidro incolor FER0078 tem 6 mm e representa 0,279 m², num total de 0,558 m² antes de folgas. FER0085 corresponde à aresta e não substitui o vidro. A cópia de teste do utilizador foi preservada.

A conferência compara referência, quantidade e custo positivo por origem dos acessórios. Atribuir a área total a uma única abertura gera alertas, mesmo com o total correto. Confirmar à parte encaixes, maquinação e grelha de veludo. Continua pendente a cobertura completa das orlas e operações de blocos repetidos.

### Fase 2 · Estabilidade das versões

Na duplicação profunda, a verificação antes da gravação confere a correspondência das linhas com os artigos, os vínculos entre componentes, os campos de preço e as operações, incluindo repetições. A perda de uma operação cancela a cópia mesmo sem diferença no preço. A comparação comercial por linha com histórico e aceitação individual continua pendente.

A seleção de testes de configurador, versões, arquivo, transferência e passos passou com 148 testes. O ensaio Qt do configurador também passou. Estes ensaios não alteraram a base real.

## Revisão 3D 12.13b · OpenAI Codex · 13 de dezembro de 2026

A base real martelo_v3 foi migrada de 20261209_123 para 20261213_124 após cópia e restauro isolado em MySQL 8.0.42. A rotina martelo_aplicar_grants foi executada por autorização explícita. Os perfis gerais podem também alterar e eliminar retratos. Falta ensaio com uma conta de colega. Usar código atualizado nos postos que enviam. O arquivo começa nos novos envios e não reconstitui envios antigos.

Copiar artigo guarda o último desenho numa área local por conta, base e posto. Colar artigo cria um novo rascunho com quantidade 1, outros identificadores e numeração RP_XX. Usa o ValueSet do destino. Conserva referências explícitas, ferragens e operações desenhadas. Rever as exceções de material e os preços. A cópia não transporta o custeio manual, notas ou preços locais. A importação da biblioteca permanece independente.

O configurador avisa sobre a orla traseira da costa inset, separa a prateleira inclinada da régua da sapateira e ajusta a moldura da ilha de 100 mm às dimensões. O vidro corresponde à abertura livre. Confirmar encaixe e maquinação. A referência FER0096 cobre o fundo de veludo, confirmar grelha à parte.

### Propostas JF_VIVA para validação

Os itens estão na base com preço zero. Os desenhos e os dois novos modelos estão no posto do utilizador. Os oito ValueSets de orçamento estavam vazios. Carregar o modelo adequado e conferir o resultado antes de gravar o custeio. Nenhum envio realizado.

| Versão | Itens | Rever antes de fechar |
|---|---:|---|
| 261239_01 | 6 | Profundidade reduzida no RP_04 e trombone de 400 mm num vão de 350 mm |
| 261240_01 | 6 | Troço de 270 mm no RP_02, nicho e trombone |
| 261241_01 | 2 | Guarnições em L aproximadas, divisão superior do RP_02 |
| 261242_01 | 4 | Pilares, remate e posições para rasgos e cavidades do LED do cliente ainda por incluir |
| 261243_01 | 3 | RP_03 para máquinas, folgas, puxador e apoios. Duas profundidades no RP_02 |
| 261244_01 | 8 | U705 indicativo, MDF para lacar, guarnições, quadro elétrico e ilha RP_05. Portas bronze excluídas. Lavandaria em L pendente |
| 261245_01 | 8 | Sapateira, duas gavetas e nicho RP_08. Aplicar o M6342 com o preço indicado pelo Paulo, em vez do material provisório |
| 261246_01 | 2 | H+H e armário em H1307 indicativo. Aro de alumínio e vidro por cotar |

Validação de 162 testes Python e ensaio Qt com cópia e colagem. Conferidas as associações às 39 linhas e a tradução em Qt com a ponte de gravação desativada. Os seis opcionais LED requerem revisão dos sensores e potências. Este ensaio não valida o preço final. Não repetir a inserção de itens.

## Revisão 3D 12.13a · OpenAI Codex · 13 de dezembro de 2026

### Instalação e âmbito

A nova tabela orcamento_retratos depende da revisão Alembic 20261213_124, sobre 20261209_123. Migração testada em SQLite isolado. Aplicação na base real registada na revisão 12.13b. Reiniciar o Martelo depois da instalação. Enquanto a tabela faltar, o envio pelo menu de relatórios avisa e permite desistir. Uma mudança manual para Enviado continua a proteger a versão e fica documentada no histórico como envio sem retrato. O downgrade recusa eliminar um arquivo com registos.

### Arquivo e recuperação

O repositório arquiva na transição para Enviado. A confirmação de um novo envio por email também arquiva sem fazer recuar o estado. O serviço guarda cabeçalho da versão, itens, placas não stock, variáveis, módulos, ValueSets e operações de ambos os níveis, linhas, operações, configurações e ligações LED. O JSON é comprimido e verificado por SHA-256. A soma de verificação deteta corrupção acidental. Não equivale a uma assinatura digital. O arquivo reflete a base no registo do envio. Não inclui o PDF, os dados comuns do cliente, catálogos externos, ficheiros de trabalho ou rascunhos. O envio SMTP e a transação da base são independentes. Se falhar o registo depois de enviar, conferir o arquivo antes de qualquer reenvio.

Em Comparar / versão → Arquivo de envios, selecionar a data, comparar e recuperar numa nova versão. São mostrados campos alterados, registos adicionados ou removidos e a existência de alterações em JSON. A recuperação mantém o original, cria uma cópia em Falta Orçamentar e remapeia relações e desenhos. Uma referência externa entretanto eliminada pode impedir a recuperação. Não inferir o conteúdo de envios antigos a partir da base atual.

### Estabilidade, conferência e atualização

A consulta de Itens e Custeio mantém preços gravados. O custeio individual evita recalcular na primeira consulta ou sem alterações nos blocos. Rever os avisos de valores desatualizados e usar as ações de atualização deliberadamente. O 3D também respeita is_locked. Isto não é um bloqueio geral de todas as edições manuais nos restantes menus. A duplicação profunda compara campos de preço e custo entre itens e linhas antes de confirmar. O lote ignora desenhos gravados sem alterações detetadas.

A conferência compara contagens em falta ou excesso por referência, incluindo placas. Operações ativas por linha participam na assinatura e nas diferenças de composição. A proteção inclui operações de linha e de ValueSet do item. Alguns desenhos anteriores com operações podem exigir revisão individual por terem uma assinatura anterior. A comparação seletiva enumera medidas e quantidades com valores anterior e proposto. As operações e ferragens manuais permanecem e as fórmulas dependentes podem recalcular. Mudanças de estrutura, materiais ou correspondência ambígua continuam a exigir outra estratégia. A gravação regista o preço anterior e proposto no histórico de 3D. A conferência não demonstra que o modelo de origem contém todas as ferragens necessárias.

### Ensaios

392 testes de regressão passaram, incluindo migração, reversão, integridade, reenvio, recuperação com LED e alteração concorrente de uma operação. Ensaio Qt com ponte simulada. Ensaios de composição de biblioteca executados em memória com catálogo local, separados do custeio oficial. Não houve alterações de orçamentos reais. Próximas verificações incluem recuperar em MySQL de teste, conferir o PDF efetivamente enviado e comparar operações com as regras de cada variante.

## Revisão 3D 12.12l · OpenAI Codex

O configurador só grava em «Falta Orçamentar» e «Não Enviado» (ESTADOS_POR_ENVIAR). Nos restantes estados, todos os itens ficam com cadeado, mesmo sem alterações manuais. O serviço volta a ler e bloqueia a linha da versão na transação de cada escrita, incluindo atualização forçada ou seletiva, criação, gravação isolada de desenho, ValueSet do orçamento e remoção de pedidos. A simulação continua disponível. A duplicação parte da versão gravada na base e não recupera o valor de um PDF. A proteção aplica-se ao configurador e ao fluxo por passos. Não repara diferenças anteriores nem bloqueia outros menus do Martelo.

Ao fechar, o aviso identifica os pendentes e assinala os protegidos. A partir de onze artigos a lista completa fica nos detalhes. Cancelar é a opção predefinida. Numa versão bloqueada só é possível cancelar ou guardar rascunho local. A referência inicial do desenho é registada após a primeira apresentação. Rascunhos anteriormente marcados como pendentes mantêm essa marca.

Validação em dados isolados com 274 testes e ensaio Qt. Verificados também os botões e as dicas do aviso em modo editável e bloqueado. Em caso de divergência com uma proposta emitida, comparar com a cópia enviada antes de duplicar ou rever o custeio.

## Revisão 3D 12.12k · OpenAI Codex

- Novas portas de abrir cobrem por defeito o rodapé e o rodateto. Os dois parâmetros continuam editáveis. Novos remates de parede usam REMATE_VERTICAL_2222 de 100 mm, rodado 90°. A faixa de canto cego continua frontal com 150 mm. Os enchimentos interiores mantêm as variantes próprias. Os valores novos são aplicados na criação da instância, preservando a leitura dos desenhos antigos.
- Na biblioteca privada local foram corrigidos 11 conjuntos de portas. Foi acrescentado apenas RP_ABERTO_PRAT+VARAO+BLOCO_3_GVT em Roupeiros. A cópia anterior ficou junto ao JSON com extensão .bak. O modelo fechado conserva a divisão de profundidade de 75 mm.
- O modelo aberto usa frentesInternas na caixa, faceFrente no conjunto de gavetas e recuoTampo nos dois tetos do bloco. O principal fica à face e o subtampo TETO_2100 fica entre as laterais, 50 mm atrás da face. O configurador envia os comprimentos e larguras finais dos dois tampos ao custeio. O recuo é editável na peça.
- A retirada das últimas portas de um artigo com varão ou suportes que seguem a prioridade 2 mostra uma notificação com as referências resolvidas. A mudança mantém-se no desenho até o utilizador atualizar o orçamento.
- Ensaios de interface Qt, regra de aviso com branco e não branco e 270 testes Python aprovados. Com os materiais reais, no modelo de 800 × 2500 × 600, os três limites frontais das gavetas ficam aos 600 mm. O subtampo mede 654 × 540 e termina aos 550 mm. Validação da configuração enviada para custeio, sem regravação de orçamentos nem simulação sobre a versão enviada ao cliente.

## Revisão 3D 12.12j · OpenAI Codex

- O closet em U usa retornos de 1610 mm. Cada retorno agrupa um canto cego aberto de 1040 mm e um módulo de 570 mm com duas prateleiras e dois varões. No canto, 600 mm correspondem à profundidade do módulo central e 150 mm ao painel visível. O lado cego é definido de frente para cada módulo. O campo canto.aberto permite retirar a porta sem gerar o aviso de porta em falta.
- A regra de varões e suportes laterais considera a ausência de portas no artigo inteiro, incluindo módulos interiores. Gavetas não contam como portas. Interior branco usa prioridade 1, outros interiores usam 2. Escolha direta da peça prevalece. As prioridades são procuradas pelo número, primeiro no item e depois no orçamento. O suporte central mantém a regra anterior.
- A conferência, a comparação e o detalhe usam a descrição do custeio e, na sua ausência, a da matéria-prima. O agrupamento continua por função, referência e unidade.
- Ao editar a altura ou o comprimento do J, o configurador pergunta em que outros grupos de portas com J do mesmo artigo se deve aplicar apenas essa medida. A configuração da porta é partilhada pelo conjunto de folhas do módulo.
- No ensaio real só o RP_07 foi atualizado. A revisão anterior do rascunho local pode gerar pedido de escolha ao reabrir. Escolher «Abrir gravado» para obter os retornos novos. As 204 linhas da nova simulação coincidiram com as gravadas em códigos, referências, tipos, unidades totais, custos e tempos. Testes automatizados em Qt e 270 testes Python. Continuam a requerer revisão a profundidade das corrediças e os vãos dos cantos.

## Revisão 3D 12.12i · OpenAI Codex

### Canto e biblioteca

A peça oculta passa a ser uma lateral real, com os eixos de uma peça frontal e medidas da zona cega. As três laterais usam LATERAL_2011 e a respetiva chave MATERIAL_LATERAIS. A costa é COSTA_ONS_0000. A dobradiça segue a prioridade 3 de FERRAGEM_DOBRADICA. A migração em memória reconhece os cantos antigos pelo painel marcado cego. Nos cantos antigos com FER0014 assume-se que era a predefinição do modelo. Rever as exceções antes de atualizar o custeio.

Acrescentadas ENCHIMENTO_GUARNICAO_2222 e REMATE_VERTICAL_2222 à biblioteca real e ao catálogo do 3D, mantendo as anteriores. Para outras bases é necessário criar também as definições correspondentes. As fontes catalogo_pecas.json e biblioteca_pecas.json estão em LE_CLAUDE. O ficheiro distribuído é catalogo_pecas.js.

### Prioridades e desenho

A lista visual vs_ops evita referências repetidas. vs_prioridades conserva todas as posições. Uma prioridade específica no material da peça ou na ferragem consulta o item e depois o orçamento. Uma referência manual continua a prevalecer. Uma prioridade especial em falta impede simular com uma referência arbitrária. A corrediça da gaveta de madeira segue o ValueSet quando disponível e o desenho assinala profundidade insuficiente. Confirmar folgas e adequação antes de produção.

O campo retorno de um submódulo admite 90 e -90 graus. A geometria e seleção usam grupos locais rodados. O cálculo mantém os eixos da peça. O exemplo de closet aberto usa quatro blocos no mesmo artigo, os dois centrais com três gavetas cada, prateleira amovível e varão. Os modelos pessoais foram usados por cópia. O ValueSet de linho é local ao closet e os remates à parede têm exceção branca.

Validação · 270 testes Python e ensaio Qt. A simulação dos dois cantos confirmou três laterais, costa sem orlas e cinco dobradiças de prioridade 3 por canto. Sete artigos reais criados por pedido do utilizador, reabertos e simulados de novo com preço e assinatura de composição idênticos nos sete. São propostas por rever. A leitura do desenho foi feita nesta sessão pelo Codex. Não foram alterados os modelos privados nem o orçamento anterior.

## Revisão 3D 12.12h · OpenAI Codex

### Canto cego no configurador

Em Biblioteca → Roupeiros há dois modelos de fábrica, esquerdo e direito segundo o lado oculto visto de frente. O cartão cria um artigo novo. Com um artigo selecionado, «Aplicar ao artigo» e «Aplicar ao desenho» substituem a estrutura, conservando vínculo, dimensões, quantidade e ValueSet. Rever alterações próprias das peças antes de substituir o desenho. Não houve inserção na biblioteca privada nem alteração de orçamentos reais.

- Base proposta a validar com o IMOS, em mm, altura 2600 × largura 1000 × profundidade 600. Zona cega de 580 incluindo remate de 150. Ao aplicar a outro artigo começa com 58% da largura e alturas das prateleiras proporcionais.
- A lateral oculta segue MATERIAL_LATERAIS. A porta e o remate cobrem as reservas inferior e superior. Pés de 75 e reserva superior de 70, sem adicionar automaticamente rodapé ou rodateto físicos ao custeio. Validar a dobradiça FER0014, os seis pés, as duas prateleiras inteiras, as três parciais e o varão.
- No inspetor pode inverter o lado, ajustar zona cega, remate e reserva superior e escolher prateleiras inteiras ou parciais. O modelo destina-se a orçamentação.

### Comparar / versão

A comparação apresenta preço unitário e diferenças por componente, com quantidades e custos agrupados por identificação, referência ou máquina e unidade. A simulação completa também funciona em itens associados ainda sem desenho gravado. «Manter custeio e fechar» fecha a comparação sem gravar. Uma atualização completa posterior continua sujeita às proteções próprias. «Criar nova versão» copia a versão gravada inteira. O rascunho e a janela continuam no original. Abrir a cópia na lista antes de experimentar alterações.

A pré-visualização seletiva usa uma transação revertida. A aplicação requer confirmação e revalida revisão, estado do custeio, configuração, composição e preço. Conserva as linhas manuais, as operações, as ferragens adicionais e a descrição comercial. Altera medidas e quantidades com correspondência segura e recalcula as fórmulas dependentes. Os preços derivados podem mudar. Não funde mudanças estruturais, de referências, de ValueSet ou de sistema LED. Bloqueia dimensões do item com opção LED associada, conflitos de medidas e correspondências ambíguas.

A gravação integral passa a guardar _origens e _medidas no JSON privado. A duplicação profunda remapeia os identificadores. _preservar mantém a proteção de trabalho manual após atualização seletiva. Desenhos antigos sem ligação segura permitem comparar. Evitar regravar por cima de custeio revisto só para criar essa ligação. Experimentar primeiro numa cópia.

Validação em dados de ensaio · 270 testes pytest aprovados e ensaio Qt com ponte simulada aprovado. Cobertura de lados espelhados, aplicação a item, comparação sem desenho anterior, edição concorrente, troca de identidade, preservação de operação e ferragem e independência da cópia. Falta a validação pelo utilizador com o catálogo e o orçamento de trabalho.

## Revisão 3D 12.12g · OpenAI Codex

### Custeio revisto no Martelo

Ao abrir o 3D, o preço guardado continua como referência no separador e na lista do projeto. A simulação pode divergir. Os artigos com alterações locais ou anteriores à conferência completa aparecem como protegidos. Consultar e simular continua disponível.

- Atualizar todos e a atualização ao fechar ignoram os protegidos. Para substituir, selecionar um único artigo, rever diferenças e autorizar expressamente a substituição. Cancelar mantém as linhas. A confirmação fica associada ao estado verificado e perde validade se houver nova edição.
- O serviço regista _estado com os dados do móvel, linhas ativas, exclusões, tempos, valores e opções locais, incluindo o LED associado. A assinatura é independente dos IDs das linhas. Ao duplicar, conservar _estado da última gravação 3D. A marca antiga com IDs ainda é recalculada na cópia. Não recalcular _estado a partir de linhas já editadas, pois isso removeria a proteção.
- Uma divergência é um aviso conservador. Não há fusão automática de linhas manuais com peças geradas. A proteção aplica-se ao fluxo do configurador. Outros comandos do Martelo, como Atualizar Custos, continuam independentes. Para testar, usar orçamentos de ensaio sem tocar em versões finalizadas.
- Nos diálogos locais do orçamento e do item, editar Descrição no orçamento preenche Opção até ao limite de 150 caracteres. Uma edição posterior de Opção continua possível. Colar dados usa a descrição de origem, preservando chave e código de opção de destino. Não há atualização retroativa nem escrita na biblioteca de modelos ou nas matérias-primas.
- Testes adicionais em tests/test_configurador_revisoes.py, tests/ensaio_configurador_qt.py e nos dois serviços de linhas de ValueSet. Exercitar a edição de nomes, exclusão de MP, confirmação desatualizada, cópia de versão, custeio LED e proteção em lote. Reiniciar o Martelo para carregar a interface e o serviço da mesma revisão.

## Revisão 3D 12.12f · OpenAI Codex

### Conferência de gavetas e operações

O botão Rever junto ao preço mostra os avisos da simulação do artigo. A verificação global também compara o gravado com a simulação por código, referência, unidade, quantidade, custo, minutos manuais e CNC. Na gravação, os avisos surgem em lista e admitem confirmação explícita.

- No martelo.js, configDe guarda fora da configuração uma lista transitória dos grupos de gavetas. A chave u liga as frentes e caixas às linhas da biblioteca. As gavetas exteriores agrupam por dimensões e ferragens. O 3D usa a chave própria da traseira quando definida.
- conferirGavetas confronta frente, laterais, fundo, traseira, frente intermédia, corrediças e puxadores por função e referência. Verifica operações manuais enviadas, máquina, quantidade, tempo total e custo positivo, incluindo LED separado. Os tempos CNC associados a peças são comparados com o gravado. Ainda não há uma regra que deduza do desenho todas as operações de maquinação necessárias.
- O serviço compara a composição simulada e recalculada antes de confirmar a transação do móvel e LED. Uma diferença anula a gravação mesmo com preço igual. O resumo SHA-256 exclui IDs temporários e a ordem das linhas. Não é guardado no desenho. Aplicável à gravação pela interface atual do configurador.
- Testes em SQLite e Qt com dados de ensaio. Passaram 145 testes Python e o ensaio Qt. Incluem dois grupos de três gavetas no total, placa partilhada, omissões, duplicações, alterações com o mesmo preço e reversão conjunta do móvel e LED. Reiniciar o Martelo por completo para carregar Python e JavaScript.
- Confirmar na biblioteca real as variantes metálicas e com frente intermédia, códigos especiais e ferragens incluídas em conjuntos. Os avisos indicam diferenças a rever. Uma referência comum não demonstra equivalência entre componentes. Os módulos fechados da biblioteca sem desenho de componentes não permitem esta verificação individual.
- Em cópia de ensaio, comparar três gavetas exteriores de duas alturas, uma interior, uma com laterais metálicas e um artigo com LED separado. Verificar os tempos e o custo da montagem. Reabrir e duplicar a versão. Guardar as divergências por código para afinar as correspondências.

## Revisão 3D 12.12e · OpenAI Codex

### Gavetas e confiança no custeio

- O inspetor mostra a altura do vão, o espaço livre superior e as alturas das frentes. Nas exteriores, a posição 1 é a de baixo. Cada valor inclui a folga vertical. Zero reparte o restante pelas posições livres ao redimensionar. O campo alturas guarda as exceções e gadj guarda as arestas individuais.
- Nas interiores, «Ocupar zona por igual» distribui as gavetas existentes com 4 mm de intervalo editável. É uma operação pontual. Depois de mudar o vão, repetir se necessário. As alturas e posições continuam editáveis. Havendo prateleiras ou outros obstáculos, reservar primeiro uma zona própria.
- Deixou de ser criada a travessa automática e de se descontar a sua espessura. Prateleiras explícitas mantêm-se. Conceito de referência da [divisão virtual no imos iX](https://support.imos3d.com/fileadmin/imosOnlineHelp/iX2023/ENG/SR2/mc_kb/mc_oh/Topics/iX_AD_Parameters_Divider.html).
- A caixa usa a frente ajustada. Com menos de 70 mm de altura de frente, ou espaço insuficiente em largura ou profundidade, há aviso e a caixa não é desenhada. É um limite de simulação. Resolver o aviso antes de aceitar o preço. As fórmulas internas da biblioteca de produção não foram alteradas.
- O ensaio Qt verifica a ausência da travessa, ocupação total, ajuste individual, caixas dentro das frentes, excesso, agrupamento por dimensão, reabertura do desenho serializado, proteção de prateleiras e medidas enviadas para custeio. Os 143 testes Python passaram. Falta comparar em cópia do orçamento os componentes calculados pelas fórmulas reais. A simulação pode mudar face a desenhos antigos, incluindo o número de peças para ferragens diversas.
- Ensaio sugerido em 261248_01 numa cópia. Usar três gavetas exteriores num vão de 900 mm sem rodapé. Fixar 160 mm na primeira e zero nas outras duas. Com 3 mm entre frentes, verificar 157, 367 e 367 mm. Comparar a simulação, o gravado e a nova versão. Repetir com duas interiores e uma folga diferente.

### Texturas

O [catálogo Polyrey](https://www.polyrey.com/pt_pt/decors) forneceu mais 358 JPG conferidos por SHA-256. A IVIS ficou com 373 PY_ e 2167 JPG no total. [Inventário adicional](IVIS_POLYREY_PT.csv). Uma amostra por código identificado no nome do ficheiro. Podem faltar variantes e correspondências ambíguas. A descrição deve incluir Polyrey e o código.

## Revisão 3D 12.12d · OpenAI Codex

### Começar pelo pedido

O ecrã inicial apresenta os itens do orçamento, incluindo pedidos sem linhas de divisão. As opções LED acompanham o artigo de origem. **Desenhar** abre uma caixa base sem portas com as dimensões e quantidade do item. **3D** reabre o desenho. **ValueSet** abre o editor nesse artigo. **Abrir projeto completo** deixa a seleção em Todos. Os itens sem desenho continuam acessíveis pelos separadores. A coluna de remoção só admite pedidos sem preço, custeio, desenho ou rascunho associado, após confirmação. Os documentos com preço manual ou modalidade especial ficam fora da conversão automática.

O vínculo usa o ID do item e a versão. Código, tipo e campo Item são preservados. A descrição é sugerida a partir do desenho. Se faltarem medidas são propostos valores com aviso. Ao gravar um artigo novo ainda sem vínculo, se houver itens disponíveis, o configurador pergunta onde gravar. A lista privilegia correspondências de nome e medidas. Ao associar desta forma usam-se as medidas e quantidade do desenho. Confirmar sempre o destino. Um custeio anterior sem desenho requer confirmação de substituição.

### Editar e verificar

- **Editar** abre o formulário nativo de linha em modo de cópia. Escolher uma matéria-prima semelhante e adaptar descrição, preços e desperdício. A edição mantém a referência da matéria-prima de base. A referência técnica não passa a ser um novo produto de catálogo. Operações, prioridade e criação de opções ficam no editor completo. Os modelos ValueSet e as matérias-primas não são alterados.
- **Simular diferença** compara o custo para o utilizador em preço de venda unitário e a diferença total dos desenhos abertos, sem LED separado. É uma estimativa. Em particular, a mudança de padrão do orçamento é ensaiada como escolha por linha nos artigos que herdam. Confirmar a simulação final após aplicar.
- **Verificar orçamento 3D** compara referências dos componentes visíveis, preços em falta, quantidades em unidades, opções LED, artigos sem desenho e quantidades agregadas por referência e unidade entre custeio gravado e simulado. Não certifica todas as correspondências peça a peça, orlas e operações CNC. Uma referência comum pode ocultar componentes ou haver agrupamentos válidos. O total é dos desenhos concluídos. A atualização de vários artigos é sequencial, com possibilidade de resultado parcial.
- Ao fechar a janela no 3D com alterações, escolher atualizar os pendentes, guardar apenas o rascunho ou cancelar. Concluir primeiro os diálogos abertos. O tratamento dos pedidos e do 3D usa páginas diferentes. Voltar ao pedido grava o rascunho local.
- Ensaios com 143 testes e Qt WebEngine fora do ecrã. Casos novos incluem pedido sem duplicação, preservação dos dados iniciais, remoção protegida, edição local, simulação sem escrita, reposição da herança, deteção de alterações, seleção inicial e conferência com linhas em falta. A confirmação nativa ao sair e a concorrência entre dois postos precisam de validação interativa. Sem alteração de orçamentos reais.

### IVIS e continuação

[Inventário das imagens](IVIS_INNOVUS_FINSA_POLYREY.csv) com origens e SHA-256. Foram adicionadas 175 Innovus (IN_), 204 Finsa DUO (FI_) e 15 Polyrey (PY_). Total de 394 JPEG novos e 1809 JPG na pasta. Cobertura parcial. Há 85 imagens pequenas da Finsa e uma da Innovus. Para códigos ambíguos indicar a marca na descrição. Nenhuma imagem pré-existente substituída.

Próximos passos recomendados por ordem de risco

1. Associar cada componente à linha gerada com um identificador estável, incluindo orlas, acessórios e operações. Verificar as exceções em móveis com blocos repetidos.
2. Comparar versões com a mesma referência e condições comerciais diferentes. Permitir aceitar ou recusar uma atualização por linha, com histórico do valor anterior.
3. Completar as alternativas e operações dos modelos. Rever simultaneamente as exceções LED e a resolução das texturas pequenas. A aprendizagem automática e a troca XML com IMOS ficam para fases próprias.

## Histórico · Revisão 3D 12.12c · OpenAI Codex

Reiniciar o Martelo a partir do projeto no VS Code e confirmar a marca **3D 12.12c**. A janela aberta anteriormente pode conservar a página e a sessão Python antigas.

### Utilização

1. Abrir **ValueSet** na barra do desenho ou **Editar ou importar ValueSet** no artigo. Com artigo selecionado, o destino inicial é o rascunho desse artigo. Sem seleção, é o orçamento. Confirmar o nome antes de aplicar.
2. Escolher **Todos** ou uma categoria. **Importar modelo** abre o seletor nativo com pesquisa e separadores Utilizador e Global. O filtro de categoria delimita a importação. O texto de pesquisa apenas reduz as linhas visíveis. **Editadas** inclui todas as diferenças por aplicar, mesmo as ocultas pela pesquisa.
3. Editar as referências da cópia. **Aplicar ao artigo e simular** atualiza o desenho e o rascunho local. Criar ou atualizar o artigo no Martelo grava o custeio. **Gravar ValueSet do orçamento** escreve os padrões da versão. Rever e atualizar os artigos afetados. Fechar ou mudar de destino pede confirmação se houver alterações pendentes.
4. A prioridade de cada peça com referência própria mantém-se. Uma peça ligada a outra chave acompanha essa chave. O submódulo herda as escolhas por linha do artigo, mantendo as suas próprias exceções. Um sistema LED já configurado mantém as escolhas explícitas. Confirmar a calha e o transformador nesse menu.

### Limites da importação

O seletor lê os modelos visíveis ao utilizador e copia a referência da primeira linha ativa por chave, ordenada por prioridade e ID. Linhas sem referência disponível ficam sinalizadas e preservam a escolha anterior. Não altera a biblioteca. A cópia rápida usa as opções e preços do Martelo. Não duplica o conjunto completo de alternativas, operações personalizadas, condições comerciais ou prioridades secundárias do modelo. Para uma importação integral utilizar o editor nativo do Martelo. Uma referência aplicada ao artigo fica explícita mesmo quando coincide com o orçamento. Escolher **Herdar** para voltar a acompanhar o padrão.

### Texturas

Na [coleção portuguesa EGGER](https://www.egger.com/pt/mobiliario-design-de-interiores/?new_flag=true) foram cruzadas as páginas de decorativos do [índice público](https://www.egger.com/sitemap/s/pimedp-0.xml) com os JPG em I:\Library\IVIS. Havia 1380 JPG, 666 EG_. Das 382 combinações de código e acabamento, 289 códigos distintos, faltavam 35. Foram acrescentados 35 JPEG do CDN oficial, da imagem Raport para CAD, sem substituir existentes. A segunda comparação encontrou zero códigos em falta. A [lista de ficheiros](IVIS_EGGER_26_PT.csv) regista origem, dimensões e SHA-256. A cobertura é por nome e código, não uma validação visual de cada imagem antiga.

A imagem explícita, o nome IMOS e o acabamento exato conservam preferência. Na sua ausência pode ser usado outro JPG do mesmo código por inteiro. H3395 mantém a imagem anterior. A alternativa é só visual, sem trocar referência, acabamento de custeio ou preço.

### Verificação e prioridades seguintes

- 139 testes aprovados, incluindo seletor Qt nativo em SQLite, cancelamento e leitura sem gravação. Ensaio Qt WebEngine aprovado com ponte simulada, importação parcial, isolamento entre artigos, atualização visual e gravação apenas da chave alterada. O orçamento real de teste ficou intacto.
- Primeiro, comparar por peça a referência, quantidade e custo simulado com o gravado após reabertura e duplicação de versão. Começar por dois artigos, uma lateral a seguir portas, uma exceção fixa e um LED separado. Alertar para mudanças de preço sem as aceitar automaticamente.
- Depois, apresentar as diferenças antes de aplicar um modelo, incluindo exceções e impacto em euros por artigo. Distinguir equivalência de referência de equivalência de operação e preço. Rever em especial os puxadores fresados e as corrediças com várias prioridades.
- A seguir, identificar alterações no ValueSet de iluminação incompatíveis com o sistema LED fixado. Registar propostas da IA aceites e corrigidas por utilizador e cliente, sujeitas a validação antes de reutilização.

## Histórico · Revisão 3D 12.12b · OpenAI Codex

- Arranque pelo VS Code no projeto Martelo_Orcamentos_V3. Após reiniciar o processo, a faixa de ligação mostra 3D 12.12b. O orçamento 261248_01 não foi modificado.
- As referências PLC0041 a PLC0044 não tinham ficheiro de imagem. A janela privilegia a imagem explícita, depois procura o nome IMOS e o decorativo com o acabamento exato na pasta IVIS, vizinha de Info. O ensaio Qt opcional TESTE_H3395=1 confirmou que EG_H3395_ST12.jpg chega ao material Three.js. O ensaio habitual continua isolado. A consulta SQL de imos_leteste02 não ficou disponível. Nenhuma dependência adicional de SQL IMOS para o carregamento.
- Selecionar a calha numa zona e usar Configurar sistema LED no painel direito. A configuração aplica-se ao artigo principal com todas as suas calhas. S41 FER0038 para portas iluminadas, S15 FER0122 ou S3 FER0121 para toque. O S41 aparece no topo do grupo de portas abrangido pela calha, a 50 mm do lado oposto à dobradiça ou centrado no par. A posição é ilustrativa. Os blocos sem iluminação não devem gerar sensores. Se a quantidade manual não coincidir com os apoios disponíveis, rever a distribuição.
- Estimativa editável de 3 W por sensor aceite pelo utilizador, sem valor de especificação técnica. Reserva de 20% na sugestão de transformadores e acréscimo de 20% no rasgo de fio. Calha FER0144, cabos FER0033 e FER0142, CNC_5_EIXOS, dois minutos por metro, cavidade com custo fixo. O modo automático minimiza o número de transformadores e depois a potência total. Não substitui a verificação de circuitos. As escolhas anteriores são preservadas.
- Biblioteca local por base e utilizador Martelo. Biblioteca anterior permite importar cópias da coleção comum sem apagar a origem. Exportar cópia e Importar modelo utilizam um ficheiro .martelo3d, sem transferir o projeto inteiro. Não há envio automático nem sincronização central.
- Testes de regressão incluem duas contas, portas estreitas e largas, portas sobrepostas em altura, comandos, rasgos, opções, artigo correto e imagem ST12 sem troca por ST9.

## Mensagem para copiar para o Claude

> A revisão atual é 3D 12.14a. Consulta a entrada desta revisão antes de continuar. Preserva as cópias, os itens existentes e a separação entre a biblioteca e a transferência temporária. Preserva o arquivo de envios, a recuperação em cópia e a consulta de preços sem recálculo automático. Preserva o bloqueio por estado na transação, a consulta e a identificação dos pendentes ao fechar. Preserva a variante aberta com subtampo e a distinção entre remates de parede, cantos e enchimentos. Preserva as regras de varão para closet aberto, a descrição local nas comparações e a propagação opcional do J. Preserva as prioridades do ValueSet, as três laterais [2011], a costa onset [0000], as variantes [2222] e os retornos do closet. Conserva os cantos cegos espelhados, a comparação, a proteção das linhas manuais e o remapeamento de origens na duplicação. Preserva as proteções do custeio revisto, a confirmação individual e o nome local das opções de ValueSet. Preserva a conferência por origem e função, os minutos manuais e CNC e a validação da composição na transação conjunta. Preserva as alturas individuais, o ajuste pela frente final e a ausência de travessa automática. Confere a expansão das caixas no custeio real antes de validar preços. Preserva a continuidade do item pelo ID, a edição local, a simulação revertida, os controlos de revisão e a confirmação ao sair. Consulta os limites da conferência e os testes antes de alterar o fluxo. Preserva a escolha explícita entre rascunho e orçamento, o seletor nativo Utilizador/Global, a importação por categoria e a pesquisa de textura por código EGGER. Consulta os limites da importação rápida e a lista de prioridades desta nota. O OpenAI Codex alterou o configurador 3D no Martelo V3 e sincronizou os quatro JavaScript alterados com as fontes em LE_CLAUDE/01_MARTELO/TEMAS/01_Orcamentos_Custeio/SIMULADOR_3D/src. A nota de entrega está em docs/CONFIGURADOR_3D_CODEX.md. Antes de continuar, compara as alterações locais nas duas pastas para preservar o trabalho existente. Mantém o custeio oficial do Martelo, os três níveis de materiais, as revisões e a gravação conjunta do móvel com a opção LED. O objetivo é orçamentação, com prioridade às referências, quantidades, preços e alternativas. As tolerâncias milimétricas de produção ficam para uma fase futura. Valida as alterações em dados de ensaio. A próxima prioridade é confirmar as regras JF_VIVA, as referências e os tempos de LED, os modelos de biblioteca e a equivalência entre o desenho, a simulação e a versão gravada. Regista as decisões e os resultados para podermos continuar em conjunto.

## O que mudou

- O editor ValueSet mostra orçamento e artigo lado a lado, com filtro por linha, herança e pesquisa de matérias-primas. O orçamento só muda com o botão próprio. As escolhas do artigo atualizam o rascunho e passam ao custeio quando o artigo é gravado. As seleções por linha prevalecem sobre os grupos simples. Na peça, mat_default segue a regra existente. Uma ligação a outra chave MATERIAL_ acompanha a sua referência. As prateleiras individuais com escolha própria levam a troca ao custeio.
- A janela procura por referência a imagem associada à matéria-prima na pasta de imagens IMOS configurada. Carrega uma amostra local até 1024 px. Sem imagem utilizável mantém a aproximação visual. A pré-visualização não certifica tonalidade, escala nem sentido do veio. O PDF usa uma ponte de leitura própria e não foi validado com as texturas reais.
- A simulação e o detalhe de custos usam o motor do Martelo. O total gravado inclui os itens LED separados. No resumo da simulação o subtotal dos desenhos exclui essa opção e surge também o total com LED. As variantes antigas continuam a usar uma estimativa local, agora identificada. As novas variantes ficam separadas por versão. Não há migração automática das variantes antigas da chave global.
- O desenho, o custeio e a eventual opção LED ficam na mesma transação por artigo. O lote pode concluir parcialmente. Uma revisão diferente impede a atualização, mesmo com confirmação de substituição de alterações manuais. O valor previsto é conferido na gravação. Um preço de catálogo novo pode alterar a simulação. O preço guardado só muda mediante gravação. A revisão não é um arquivo de todas as edições. A duplicação profunda preserva a versão anterior e remapeia os itens LED na nova versão.
- O botão LED atua sobre o artigo selecionado com calhas inseridas nas zonas. O modo configurado usa material ao metro e acessórios por unidade. A opção separada é outro item normal, entra no total do orçamento e repete a quantidade do móvel. Uma opção já criada não é apagada ao mudar de modalidade. O programa bloqueia essa alteração enquanto o item separado existir. O percurso antigo de calha avulsa continua disponível com aviso de materiais em falta.
- As sugestões de IA usam as divisões extraídas para procurar até três modelos locais do grupo Roupeiros. A classificação considera dimensões, contagens, LED e portas de correr. O utilizador escolhe o modelo ou o volume vazio. Não existe treino automático, reconstrução exata do interior nem sincronização central dos modelos. Os desenhos anteriores sem proposta estruturada não ganham informação retroativamente.

## Roteiro de aceitação com uma cópia de ensaio

1. Abrir um orçamento de teste com referências diferentes para portas, laterais e acabamentos. Alterar uma lateral para seguir portas, mudar portas no artigo e voltar a herdar. Conferir textura, referência e preço em Custeio e peças. Repor mat_default e confirmar a lateral de origem.
2. Alterar apenas o orçamento. Confirmar que os artigos com exceções continuam independentes. Simular, gravar e reabrir. Distinguir o valor guardado da simulação. Repetir com uma referência sem imagem e uma sem preço.
3. Criar uma porta com mais de 650 mm e duas com menos de 200 mm cada. Os limiares são avisos experimentais apenas para portas de abrir.
4. Num móvel com 2600 mm e uma calha a 1900 mm, confirmar 0,84 m de passagem vertical com os 20% adicionais. Testar duas calhas verticais, os dois modos de preço, sensores, transformador, cabos e três operações CNC. Conferir quantidades, preço por artigo, subtotal e total com LED. A passagem é estimada por calha até ao topo, sem descontar percursos comuns.
5. Duplicar a versão completa, mudar a calha e confirmar que o item LED e o móvel da versão anterior se mantêm. Reabrir um rascunho mais antigo noutro posto e confirmar que não substitui a revisão mais recente.
6. Com uma proposta de ensaio e modelos guardados em Roupeiros, verificar as sugestões e conferir o interior antes de confirmar. Repetir com biblioteca vazia.

## Decisões JF_VIVA por validar

- A [Essani](https://www.essani.pt/shop/category/destaques-sensores-1826) distingue S40 de portas e S41 PIR. A [ficha oficial do S41](https://www.essani.pt/shop/destaques-sensores-1826/sensor-pir-movimento-s41-5585) indica 60 W de potência. Esse valor não foi usado como consumo do sensor. Foram aceites S15 e S3 para toque e S41 para movimento. Os 3 W por sensor são uma estimativa editável até confirmação da ficha.
- A referência comercial [VersaLine V1 de 3 m e 36 W](https://suministroslozano.com/2084-7738-led-versaline-v1-3m-24v-36w-30-40k.html) corresponde a 12 W/m. A [página da gama Essani](https://www.essani.pt/campanhas/versaline) não confirma por si a variante em stock. A indicação de 24 V e 3000 K é a preferência de orçamento. Confirmar a referência escolhida, a potência, a margem e a compatibilidade. A sugestão procura a primeira potência suficiente nas descrições de transformadores 24 V, com 20% de reserva.
- O PIR considera apenas os grupos de portas que cobrem as calhas. Ajustar o número de grupos quando houver portas individuais. Toque usa um sensor por artigo. Um cabo por calha e um de alimentação por transformador. O cálculo admite múltiplas unidades da mesma potência. Os tempos iniciais são 2 min/m para cada rasgo e são editáveis. A cavidade parte de um custo fixo antes de margens, convertido em minutos pelo custo/hora da máquina.
- Falta validar em MySQL com postos distintos, catálogo real, partilha de imagens e orçamentos históricos. O ensaio Qt usa dados artificiais e uma ponte simulada. A passagem para IMOS XML continua fora desta entrega.

## Verificação técnica

As rotinas Python abaixo passaram em SQLite temporário. O ensaio independente abre Qt WebEngine fora do ecrã e usa o motor de desenho real, com o catálogo de preços e a ponte substituídos por dados de teste.

```powershell
.venv/Scripts/python.exe -m pytest tests/test_configurador_service.py tests/test_configurador_zonas.py tests/test_configurador_traducao.py tests/test_configurador_revisoes.py tests/test_orcamento_passos.py tests/test_duplicar_versao_operacoes_valueset.py tests/test_orcamento_repository_nova_versao.py tests/test_orcamento_item_duplicar.py tests/test_desenhos_3d_pdf_export.py -q --tb=short
.venv/Scripts/python.exe -X utf8 tests/ensaio_configurador_qt.py
```

As alterações do motor estão em app/ui/assets/configurador e nas fontes do simulador. A alteração de IA está em app/ui/assets/passos/passos_ia.js. A gravação e as revisões passam por configurador_service.py, orcamento_passos_service.py, orcamento_passos_dados_service.py, orcamento_passos_dialog.py e orcamento_repository.py. Os testes novos estão em tests/test_configurador_revisoes.py e tests/ensaio_configurador_qt.py.


## Continuação após validação JF_VIVA · 13 de dezembro de 2026

O utilizador adiou a criação e distribuição do instalador. O pacote 1.0.41 de 11 de dezembro na pasta oficial é idêntico ao instalador local por SHA-256. O código de desenvolvimento ainda indica 1.0.41 mas inclui alterações posteriores, entre elas o arquivo e o configurador 12.13b. A consulta de 13 de dezembro confirmou leitura e inserção para 12 de 12 contas ativas na tabela do arquivo. O diário de arranque é local. As permissões não comprovam que o código atualizado esteja instalado nos postos.

### Trabalho pendente por ordem de validação

1. Conferir os retornos dos 39 rascunhos JF_VIVA, materiais provisórios, grelhas, maquinações, LED e peças especiais. Comparar por peça e operação o desenho, a simulação e o custeio gravado.
2. Aprofundar os testes de reabertura e duplicação, preservar alterações manuais e tratar conflitos da atualização seletiva e dos itens LED. Validar proteção dos restantes menus de versões enviadas.
3. Completar a previsão do impacto em euros dos ValueSets, prioridades, alternativas, operações e incompatibilidades com o sistema LED.
4. Registar apenas correções validadas para JF_VIVA, evoluir os módulos inteligentes e estudar a correspondência com o IMOS sem envio para produção.

Antes de distribuir, prever um registo central da versão por posto e último arranque, incluindo uma identificação da compilação. Testar o futuro instalador num posto piloto com perfil normal, confirmar envio e recuperação em ambiente isolado e preparar reversão sem perda de dados. Aguardar indicação do utilizador para empacotar.


## 3D 12.14b — conferência e edição

- Em **ValueSet**, expanda as prioridades para comparar descrição, referência e preço líquido por unidade. Nos seletores de materiais use Ctrl+C na origem e Ctrl+V no destino dentro da mesma janela. A cópia inclui medidas, desperdício, orlas e preços. A chave continua a ser a do destino. Reveja antes de aplicar ao artigo ou gravar o orçamento.
- Em **Ferragens → FERRAGEM UNIOES**, as cavilhas continuam em P1. Se faltar P2 no artigo, a montagem consulta a opção P2 ativa e inequívoca do orçamento. Se faltar em ambos, selecione a referência de parafusos no ValueSet do orçamento, grave e simule novamente. Uma prioridade local tem precedência. Confirme linhas antigas já gravadas em separado.
- A regra de pés lê também o componente de ferragem PES indicado por referência no fundo composto. As quantidades manuais mantêm precedência.
- A descrição local de uma placa livre pode identificar uma textura IVIS mesmo com palavras separadas por sublinhados. Verifique a textura na máquina com acesso à pasta configurada.
- Na sapateira selecione a variante e o material da prateleira amovível. Em **Régua frontal da sapateira**, ajuste a largura inicial de 70 mm, o tipo e o material da frente. O desenho e a proposta de custeio passam a incluir as duas peças. Reveja o preço de desenhos antigos antes de atualizar.
- A barra de deslocamento horizontal do custeio fica visível nos dois temas. Para validar em ambiente isolado, teste as colunas finais numa janela estreita.


## 3D 12.14c — PDF e conferência das uniões

A captura dos desenhos aceita a leitura das texturas IVIS pela mesma rotina do configurador. Aguarda a conclusão dos pedidos antes de entregar as vistas aberta e fechada. Se a espera exceder o limite de tentativas, a exportação avisa qual foi o artigo afetado. Quando a imagem não existe mantém a representação de recurso do configurador. O relatório continua a usar o desenho gravado no artigo e ignora rascunhos.

A comparação apresenta as uniões sem referência ou sem preço por prioridade, quantidade e número de linhas, distinguindo o gravado do simulado. Se a prioridade não ficou registada, pede confirmação. A conferência não modifica o custeio.

A biblioteca local inclui o modelo RP_NICHO_ABERTO_2GAV_2PORTAS_921 em Blocos para zonas. A composição de 921 × 2430 × 600 mm distribui 450 mm pelas duas gavetas lado a lado, 1450 mm pelo nicho e 530 mm pelas portas superiores. Os acabamentos seguem o ValueSet de destino, sem transportar os preços locais.

Ensaio isolado de exportação com o mesmo módulo em dois decorativos, M6342 e H1307/ST19. Ambas as vistas foram conferidas em cada página do PDF.


## 3D 12.14d — reabrir acabamentos locais

As peças dos submódulos consultam também as opções do ValueSet do artigo a que pertencem. Isto permite recuperar a descrição de uma placa livre depois de fechar o configurador, mesmo sem a edição temporária no rascunho. Um desenho anterior continua a precisar de uma descrição identificável no ValueSet ou no próprio desenho.

Os novos desenhos e rascunhos guardam as descrições de textura por chave, referência e prioridade. O registo é visual e não altera as linhas de custeio. A imagem continua a ser lida na pasta IVIS. A descrição específica da edição atual prevalece sobre a guardada. A transferência para outro orçamento e a biblioteca de modelos descartam estes dados visuais de origem para respeitar o ValueSet de destino.

Nas comparações seletivas de preços e componentes, placas com a mesma referência e descrições diferentes ficam assinaladas para conferência. O utilizador pode continuar a rever as outras linhas. Esta proteção também se aplica à confirmação no serviço.


## 3D 12.14e — revisão das fases 1 e 2

Em Comparar / versão, abrir Escolher preços por linha ou Operações, ferragens e orlas. Cada decisão começa em Manter. O impacto soma só as opções aceites e representa custo por artigo antes das margens. Para preços líquidos usa a quantidade e o desperdício da linha gravada. Para orlas inclui o material e a orlagem. A pré-visualização calcula o preço de venda unitário pelo motor do Martelo.

As linhas com bloqueio manual ficam de fora. A comparação de componentes explica os conflitos de quantidade ou referência local e impede a substituição indireta do preço ou descrição local de uma ferragem. O plano volta a conferir as proteções na confirmação. Um conflito exige nova comparação. A atualização seletiva de medidas também respeita o bloqueio e as quantidades manuais.

Validação isolada em 14/12/2026 com 375 testes aprovados e ensaio Qt WebEngine aprovado. Inclui proteção ativada após a prévia, conservação do preço manual, custo da orlagem e impacto da seleção. A exportação da textura foi confirmada pelo utilizador. A reabertura do RP_08 com M6342 aguarda validação no posto.

### Próximas prioridades por risco

1. Fase 1 — mostrar as linhas sem correspondência única, novas e removidas, agrupadas por peça composta. Conferir separadamente cavilhas P1, parafusos P2, pés, orlas e operações. Distinguir custo zero de referência ausente. As linhas ambíguas ficam fora da seleção.
2. Fase 2 — simular duas sessões a editar o móvel e a opção LED entre a prévia e a confirmação. Garantir que o conflito preserva ambos e verificar bloqueios em todos os menus de versões enviadas.
3. Fases 1 e 2 — testar reabertura e duplicação de artigos com placas livres, prioridades locais e custeio manual. Comparar textura, referências, preços e PDF com o original. Usar os casos JF_VIVA como referência de validação.
4. Depois — prever o impacto de trocar a prioridade do ValueSet no conjunto do orçamento, separando opcionais LED. Exportação para IMOS reservada para uma fase futura.


## 3D 12.14f — rascunhos, conferência e lavandarias

**Gravar dados e 3D** guarda o projeto e a biblioteca alterada no rascunho local do orçamento. O botão indica a hora após confirmação e volta ao estado normal após uma edição. Funciona antes de completar referências. Para retomar, abrir o configurador no mesmo posto e perfil. A gravação automática continua ativa e pode substituir esse rascunho. Este botão não cria versões, não aplica edições pendentes de janelas abertas e não altera o custeio.

**Verificar orçamento 3D** e **Comparar / versão** separam componentes por código da composta e prioridade. Nas linhas com a mesma identificação, a comparação usa primeiro as origens únicas do desenho. Nos desenhos antigos sem origem recuperável compara as linhas iguais antes de mostrar diferenças e assinala emparelhamentos ambíguos. Mudanças de referência ou medidas podem surgir como duas linhas exclusivas. Só a conferência usa estes emparelhamentos. A aceitação seletiva mantém as proteções anteriores.

**Biblioteca → Lavandarias → 1 porta + tanque Sanidusa** começa em 600 × 850 × 600 mm (L × A × P), com pés de 100 mm sujeitos às regras do artigo. Laterais 2111, fundo 2200 com pés, costa baixa 2222 com 250 mm e largura do vão. Sem teto. Na secção Lavandaria do artigo escolher as referências. A cuba e os suportes são esquemáticos. Confirmar modelo, folgas e corte antes de produção.

Duas travessas, quatro terminais, um tanque e um resguardo. O perfil em ML usa o vão interior como comprimento provisório por travessa. Para outras unidades confirmar se a referência se vende por peça ou por barra inteira. Emuca indica alumínio anodizado mate e perfis de 2350 mm. O resguardo automático requer uma única opção com a largura nominal no nome. A escolha explícita prevalece. Sem referência válida a simulação pede correção e o rascunho continua disponível.

Validação em dados fictícios com 375 testes e ensaio Qt. Verificados resguardos de 600, 800, 900 e 1000 mm, falta de opção para 700 mm, tanque em falta, linhas do módulo, gravação local e diferenças compensadas entre compostas. Falta validar referências comerciais e o aspeto com o modelo Sanidusa definitivo.


## 3D 12.14g — Claude · recuperação do rascunho, conferência legível e lavandaria (14 de dezembro de 2026)

Ronda feita pelo Claude Code a partir da nota `PASSAGEM_CLAUDE_20261214_12_14f.md`, pela sequência proposta (pontos 2 e 3, e a parte do ponto 1 que não depende do utilizador). Só código, testes e documentação locais. Base real intocada, sem instalador, sem envio para o GitHub. Nenhum orçamento real foi aberto nem recalculado.

### Como se trabalhou nos JavaScript

As quatro fontes em `LE_CLAUDE\...\SIMULADOR_3D\src` e as cópias em `app/ui/assets/configurador` coincidiam à entrada (descontando a primeira linha «GERADO»). Nesta ronda só mudou `martelo.js`, com a mesma edição aplicada às duas cópias e conferida com `diff`. O `construir_martelo.py` não foi corrido. Quem continuar pode editar a fonte e correr o construtor, ou repetir este método; o que não pode é deixar as duas árvores diferentes.

### Ponto 2 · Recuperação do rascunho («Gravar dados e 3D»)

- `guardar_rascunho` (em `app/services/orcamento_passos_dados_service.py`) escreve num ficheiro temporário, força a escrita em disco, confere o que ficou escrito e só então troca. O rascunho que lá estava passa a `<nome>.json.anterior` (última cópia válida). Um ficheiro principal ilegível nunca substitui essa cópia: fica à parte como `<nome>.json.ilegivel_AAAAMMDD_HHMMSS`. Nada é apagado.
- `ler_rascunho` abre a cópia anterior quando o principal falta ou está ilegível. `ler_rascunho_com_estado` diz se isso aconteceu. `cfg_inicio` devolve `recuperado` (lista com `rascunho` e/ou `biblioteca`) e a página mostra um aviso com botão «Entendi». Vale para o rascunho do orçamento, para a biblioteca por conta e para o «Pedido».
- `cfg_guardar` deixou de responder «gravado» sem ter escrito: sem projeto nem biblioteca recusa («nada para guardar»); uma falha de escrita chega à página como erro com a pasta onde está a cópia válida, e fica em `PedidosPassos.falha_rascunho` até uma gravação correr bem.
- No ecrã, o botão passa a «Por gravar · Tentar de novo» também quando falha a gravação automática (antes só a barra de estado o dizia). Ao fechar a janela, se a última gravação falhou, aparece um aviso em vez de fechar em silêncio.
- Limite que se mantém: não há histórico de versões por clique. A cópia anterior é só a gravação imediatamente anterior, e a gravação automática (900 ms depois de cada edição) também a roda. Uma «fotografia» do rascunho à abertura da janela seria o passo seguinte, se o utilizador quiser.
- M6342: ensaio com o caso do nicho RP_08 em dados fictícios (placa livre com descrição local e `texturas3d`). O rascunho guarda e reabre a descrição e a textura; o item gravado, a marca e as linhas de custeio ficam iguais. A comparação do PDF com o artigo verdadeiro continua por fazer no posto.

### Ponto 3 · Conferência («Comparar / versão» e «Verificar orçamento 3D»)

- **Peça de origem legível.** As mensagens deixaram de mostrar chaves internas (`c12:3:…`). Mostram «Peça <nome da composta> · comprimento × largura mm · n.º 2 de 2» quando há várias iguais (`origemLegivel`).
- **Custo zero não é preço em falta.** `motivoSemCusto` separa: referência em falta; preço em falta (linha sem preço líquido); preço líquido registado a 0,00 €; quantidade zero; operação sem minutos; operação com minutos mas sem custo (custo/hora da máquina); custo 0,00 € apesar de ter preço e quantidade. Usado nas linhas exclusivas, nas gavetas, nas operações, nas uniões e nos avisos gerais. Uma linha igual no gravado e no simulado mas sem custo passa a aparecer na lista (antes ficava escondida por não haver diferença).
- **Exclusões manuais.** `ler_item(..., comparar_3d=True)` devolve `excluidas_3d`: origens que o desenho gravou e cuja linha já não existe no custeio. A comparação marca essas linhas como «retirada à mão do custeio depois de gravado o desenho · a conferência não a repõe». Linhas só no custeio sem origem ficam «sem origem no desenho gravado · pode ter sido acrescentada à mão». Linhas com campos mudados à mão dizem quais (material, quantidade, acabamento). A leitura normal mantém o formato anterior.
- **Sem alterações às regras de aplicação.** A aceitação seletiva continua igual: linhas ambíguas, repetidas ou sem origem ficam fora (`frequencias`/`contagem` em `precos_linhas`), e desenhos antigos sem `_origens` recusam a aplicação automática. Há agora teste que o prova.

### Ponto 1 · Lavandaria (só o que não depende do utilizador)

- Resguardo escolhido à mão e largura mudada depois: a escolha mantém-se (regra do 12.14f) mas passa a haver aviso quando o nome da opção indica uma largura diferente da do móvel. Voltar a «automático» escolhe a opção da largura nova.
- Pés: confirmado por teste que, com fundo `FUNDO_2200+PES`, não sai peça `PES` a mais.
- Percurso até ao motor Python com referências fictícias (`BAR`, `SUP`, `SAN`, `RES6`, `RES8`): 2 barras ao metro pelo vão (custo = 2 × vão × preço/m, sem desperdício), 4 suportes, 1 tanque, 1 resguardo; ao mudar a largura e atualizar, as barras acompanham o vão e nada fica a dobrar.
- Por confirmar com o utilizador antes de qualquer medida ou preço: modelo do tanque Sanidusa; unidade de compra da barra Albeam (metro, barra inteira de 2350 mm ou conjunto); suportes ao par ou à unidade; recorte e folgas.

### Testes desta ronda

```powershell
.venv/Scripts/python.exe -m pytest tests/test_rascunho_3d_recuperacao.py tests/test_conferencia_3d_e_lavandaria.py -q
.venv/Scripts/python.exe -X utf8 tests/ensaio_configurador_qt.py
```

- `tests/test_rascunho_3d_recuperacao.py` (7): rascunho incompleto fecha e reabre sem tocar no custeio; cópia anterior a cada gravação; falha de escrita (disco cheio) e falha na troca do ficheiro preservam a última cópia válida; ficheiro truncado abre a cópia anterior e fica guardado à parte; gravar sem dados não indica sucesso; caso M6342.
- `tests/test_conferencia_3d_e_lavandaria.py` (3): linha retirada à mão identificada; desenho antigo sem origens só serve para conferir; lavandaria até ao motor.
- `tests/ensaio_configurador_qt.py`: casos novos de origem legível, P1/P2 separados, motivos de custo zero, exclusão manual, linha manual, composição antiga igual e ambígua, mudança de referência, orlas e operações, resguardo manual com mudança de largura, pés só no fundo, e botão com falha de gravação.
- Atenção a quem mexer no ensaio Qt: os passos do ValueSet dependem de esperas fixas de 70 ms. Acrescentar esperas a meio desloca a simulação automática de preço e faz falhar «destino artigo». Os casos novos com esperas foram postos no fim.

### Encontrado ao atualizar (por decidir pelo utilizador)

- A bateria completa do Martelo tem 3 testes a falhar por alterações das rondas 12.13/12.14 fora do configurador, que não foram tocadas nesta ronda: `test_main_window_has_navigation_tree` (botão de tema), `test_associado_nao_cai_para_prioridade_um_quando_prioridade_dois_vazia` (os parafusos P2 passam a vir do ValueSet do orçamento quando faltam no artigo; o duplo de teste não tem `scalars`) e `test_separador_custeio_so_recalcula_quando_o_custeio_mexeu` (o separador Custeio deixou de recalcular sozinho). São mudanças de comportamento no Martelo de todos os dias: o utilizador decide se ficam (e atualizam-se os testes) ou se voltam atrás.
- Este documento refere orçamentos de clientes e valores em euros. O repositório é público: rever antes de o incluir num envio para o GitHub.

### Próximos passos sugeridos

1. Respostas do utilizador sobre a lavandaria e, com elas, a geometria e as unidades verdadeiras.
2. Ponto 4 da nota (concorrência): duas sessões entre a prévia e a confirmação, incluindo o LED; menus de versões enviadas ou bloqueadas.
3. Repetir a reabertura do RP_08 com M6342 no posto e comparar o PDF.
4. Decidir os 3 testes acima e como registar no git o trabalho das rondas 12.12 a 12.14 (está todo por guardar).


---

## 3D 12.14h — Claude · LED num só sítio, cabo distribuidor Y, coluna de canto da lavandaria, recálculo ao abrir

Data: 14-12-2026. Pedidos do Paulo depois de testar o 261244_01. Nada foi gravado na base real (só leitura para diagnóstico).
Fontes `SIMULADOR_3D\src\` e cópias em `app\ui\assets\configurador\` continuam iguais (menos a 1.ª linha).

### LED: a calha nunca entra duas vezes
- Causa do que o Paulo viu: num artigo com calha desenhada mas sem «Configurar sistema LED» gravado, a calha entrava como
  peça `CALHA_LED` no custeio do móvel (era o caso dos RP_06, RP_07 e RP_08). Com o sistema gravado ia para o item LED.
- Regra nova (`sistemaLed` em `martelo.js`): o LED de um artigo fica num só sítio.
  1. Há sistema gravado (`m.luz`): vale o que lá está (item separado ou incluído no móvel).
  2. Não há, mas há calha desenhada: vale o sistema por defeito em **item LED separado** (os mesmos valores com que a
     janela «Iluminação» abre). A calha não entra no custeio do móvel. Sai o aviso «LED · sistema por defeito em item LED
     separado…».
  3. O sistema por defeito não se consegue montar (falta uma referência ou a máquina): a calha fica no móvel, como antes,
     com o aviso antigo. Não se perde custo.
- O sistema por defeito fica gravado no desenho (`desenho.luz`) quando o artigo é gravado.
- No serviço não foi preciso mexer: ao regravar, a calha sai do móvel e o item LED é criado (teste
  `test_calha_led_passa_do_movel_para_o_item_led_sem_duplicar`).
- Efeito nos artigos já gravados sem sistema LED: só muda quando o Paulo os reabrir e gravar; a conferência mostra as
  linhas da calha a sair do móvel e o item LED novo.

### Cabo distribuidor Y
- Linha nova na janela «Iluminação»: «Cabo distribuidor Y (1 por par de calhas verticais, laterais esq. e dir.)».
- Conta-se um cabo por cada par de calhas verticais na mesma zona (LED vertical «nas duas laterais»). Uma só lateral não leva.
- Por defeito usa o `FER0031` (existe nas matérias-primas, à unidade). «Sem cabo distribuidor Y» desliga.
- Desenhos antigos com o sistema gravado sem este campo passam a contar o cabo por defeito quando têm pares verticais.
- `medirLed` devolve `pares`; `planoLed` junta a linha `caboY`.

### Lavandaria
- Respostas do Paulo: o tanque é só representação (sem recorte); a barra Albeam compra-se à barra de 2350 mm mas o custeio é
  pelo consumo ao metro (o preço das matérias-primas já é ao metro); os suportes são à unidade.
- O tanque deixou de ser obrigatório: sem referência fica só no desenho e não entra no custeio; com referência entra.
- O modelo de fábrica «1 porta + tanque Sanidusa» saiu da Biblioteca (vale a cópia que o Paulo editou). A função
  `lavandaria()` e `TEMPLATES.lavandaria` ficam para os desenhos gravados e para os ensaios.
- Modelo novo «Coluna alta canto cego esquerdo / direito» (`colunaCantoLavandaria`, categoria Lavandarias):
  - artigo 2500 × 1160 × 600 com dois caixotes empilhados (divisão virtual `1900mm:1`): o de baixo com laterais `LATERAL_2011`
    a 1900 mm, o de cima com o resto; cada caixote tem teto, fundo, costa sobreposta e a sua lateral de canto
    (`LATERAL_2000`, material do caixote, largura fixa 530 mm: `canto.lateral`);
  - no artigo: 6 pés pela prioridade 2 (pés boné), 1 porta a toda a altura com dobradiça de canto (prioridade 3) e o painel
    de canto de 640 mm em `REMATE_VERTICAL_2222` (material das frentes). Quando a largura do móvel muda, muda a porta;
  - 4 prateleiras amovíveis no lado tapado, sem varão;
  - operação manual «MONTAGEM MODULO DE CIMA (DE FABRICA)» de 35 min;
  - lado esquerdo / direito no painel do artigo (passa para os dois caixotes), como nos roupeiros de canto cego.
- No modelo: `canto.lateral` (largura fixa da lateral de canto), `canto.painel` (o remate ocupa a zona tapada toda),
  `canto.caixotes` (a lateral cega está nos caixotes) e `canto.semRemate` (caixote sem remate próprio).

### Recálculo ao abrir (fora do configurador)
- O Codex tinha desligado o recálculo automático na lista de Itens e no separador Custeio. Resposta do Paulo: «deve
  recalcular se for editado» (num orçamento há itens do configurador e itens custeados à mão).
- Agora: versão em trabalho (por enviar e sem bloqueio) volta a recalcular quando o custeio foi editado; versão enviada ou
  bloqueada mantém os preços gravados e só avisa. Regra em `RelatorioConsumosService.versao_em_trabalho`.

### Verificação
- Ensaio Qt «OK» com casos novos: LED por defeito em item separado, sem sistema possível, cabo Y (por defeito, desligado,
  uma só lateral), tanque só no desenho, coluna de canto esquerda e direita (peças, medidas, tradução e descrição).
- Bateria completa: 6633 passam, 2 falham (as duas mudanças do Codex que esperam decisão do Paulo: tema escuro e
  parafusos P2 das uniões a virem do ValueSet do orçamento).
- Na base real existem todas as peças usadas pela coluna e o `FER0031`. Na `martelo_v3_dev` falta `REMATE_VERTICAL_2222`.

### Por confirmar com o Paulo
- Coluna de canto: medidas por defeito (2500 × 1160 × 600), lateral de canto de 530 mm a contar da lateral do lado tapado,
  painel de canto com 2400 mm de altura e porta com 2380 mm, e se existe uma divisória entre a zona da porta e a zona tapada
  (os desenhos do iMos parecem mostrar uma; a lista de peças dele não a tem).
- «Prateleiras rodadas»: entraram como prateleiras amovíveis normais (`PRAT_AMOV[2111]+SUP_PRAT`) com meia largura.
- Ponto 4 (duas sessões em simultâneo) continua por fazer.


---

## 3D 12.14i — Claude · vidro do tampo (RP_05 do 261244_01) e fecho dos 2 testes pendentes

Data: 14-12-2026 (fim da tarde). Fontes `SIMULADOR_3D\src\` e cópias em `app\ui\assets\configurador\` iguais.

### RP_05 não entrava no custeio
- Erro no diário: «FER0078 é uma placa. Junte uma peça da biblioteca e mude-lhe o material.» O RP_05 tem tampo com dois
  vidros (`tampoJF: "duplo"`); o vidro `FER0078` (VIDRO INCOLOR 6 mm) vende-se ao m² e ia como referência solta. O motor
  recusava qualquer referência solta ao m², para não deixar entrar placas sem corte nem orlas.
- Correção em dois sítios:
  1. `orcamento_passos_service.py`: `_e_vidro(materia)` (tipo «VIDRO»). O vidro é aceite solto; as placas continuam recusadas.
  2. `martelo.js` (`configDe`): cada vidro do tampo segue como uma linha com quantidade 1 e as medidas da abertura livre
     (`comp` × `larg` em mm), porque o custeio de uma linha ao m² calcula a área a partir das medidas. Antes seguia a área
     no campo da quantidade e o custo dava zero.
- Testes: `test_vidro_ao_m2_entra_solto_com_medidas_e_placa_continua_recusada` e caso «vidros do tampo com medidas» no ensaio Qt.
- Por confirmar pelo Paulo no posto: reabrir o RP_05 e ver os dois vidros no custeio (620 × 450 mm no artigo de 1640 × 650).

### Decisões do Paulo (fecham os 2 testes que falhavam)
- **Tema escuro fica.** Foi pedido por ele: o Windows está em modo escuro para cansar menos a vista e o Martelo não estava
  preparado. `test_main_window_has_navigation_tree` passou a pedir `tema.estilo_navegacao` e o botão do tema.
- **Parafusos das uniões por regra, como as cavilhas.** Cavilhas e parafusos estão no mesmo componente composto. Fica a
  regra do Codex: se o artigo só tem a prioridade 1, a prioridade 2 das uniões vem do ValueSet do orçamento, e nunca se
  trocam parafusos por cavilhas. Teste novo `test_associado_unioes_p2_em_falta_no_artigo_vem_do_valueset_do_orcamento`.
- **Coluna de canto da lavandaria:** aprovada como está; as prateleiras amovíveis ficam como estão. O Paulo vai preparar
  os próximos módulos de lavandaria.

### Verificação
- Bateria completa: **6637 passam, 0 falham**. Ensaio Qt «OK».
- Git: nada guardado nem enviado. O Paulo ainda está a remodelar o configurador; contexto e decisões atualizam-se no fim.


---

## 3D 12.14j — Claude · 5 módulos de lavandaria, gaveta de correr, máquina de lavar (só desenho) e tipo de vidro do tampo

Data: 14-12-2026 (noite). Fontes `SIMULADOR_3D\src\` e cópias em `app\ui\assets\configurador\` iguais. O RP_05 foi
confirmado pelo Paulo («já entra no custeio, está ok»).

### Tipo de vidro do tampo
- `app.js` (`avulsasEditor`): com `tampoJF`, aparece «Tipo de vidro do tampo», com os vidros ao m² das Matérias-Primas
  (tipo VIDRO, unidade M2). A escolha aplica-se a todos os vidros do tampo; a área continua a vir das medidas.

### Módulos novos (Biblioteca ▸ Lavandarias) — medidas por defeito tiradas dos PDF do iMos
| Chave | Modelo | L × A × P | Construção |
|---|---|---|---|
| `lavInf1` | Inferior 1 porta | 600 × 880 × 600 | laterais 2111, teto 2100, fundo 2200, costa inset, 4 pés P2, 1 prateleira, montagem 30 min |
| `lavMaq` | Coluna máquina + gavetão + gaveta de correr | 650 × 1410 × 600 | 4 pés P2; caixote de baixo (370) com gavetão 300 e gaveta de correr 70; caixote da máquina em acabamento 2222, sem costas, com fundo de alumínio |
| `lavSup1` / `lavSup2` | Superior de parede 1 / 2 portas | 600 / 1000 × 900 × 350 | costa inset com pendurais, 2 travessas verticais 2200 atrás da costa, fundo de acabamento 2222 por baixo, prateleira(s), divisória no de 2 portas, montagem 30 min, sem remates |
| `lavDesp` | Coluna alta despenseiro 1 porta | 600 × 2500 × 600 | como o inferior, 5 prateleiras amovíveis, montagem 40 min |
| `lavObjMaq` | Máquina de lavar (só desenho) | 600 × 850 × 600 | objeto: aparece no 3D, nunca vai para o custeio |

### Mecanismos novos
- `caixoteLavandaria(o)` em `model.js`: a construção comum (variantes e pés P2, como na coluna de canto).
- **Painéis que seguem o artigo** (`o.segue`: `travE`, `travD`, `fundoAcab`): recalculados em cada desenho a partir de L/A/P.
- **Gaveta de correr** (`painel` com `pratCorrer`, `altFrente`): desenha frente e fundo por cima das gavetas exteriores.
  No custeio: `FRENTE_GAVETA` + `FUNDO_GAVETA_2222` + `CORREDICA` (prioridade 1) + «MONTAGEM GAVETA» da regra.
- **Lavandaria por partes** (`m.lavandaria.partes = ["resguardo"]`): só o fundo de alumínio; sem referência avisa e não trava.
- **Só desenho**: `m.objeto` (artigo solto) e `m.maquina` (dentro do caixote da máquina). `soDesenho(m)` em `martelo.js`
  tira o objeto do preço, das alterações por atualizar, da simulação e de «criar/atualizar»; `configDe` recusa-o.
- `m.tit`: título próprio na descrição automática.

### Verificação
- Ensaio Qt «OK», com casos para os 5 módulos, a gaveta de correr, a máquina e a escolha do vidro.
- Bateria completa: 6637 passam, 0 falham. As 17 peças usadas existem na Biblioteca da base real (consulta só de leitura).
- **Não verificado:** aspeto no ecrã (a captura automática do 3D não funcionou) e o custeio com as peças reais.

### Por confirmar pelo Paulo
- Pés: usei `FUNDO_2200` + peça «Pés» (prioridade 2), e não o conjunto `FUNDO_2200+PES`, para garantir o pé boné.
- Superiores: largura por defeito 600/1000 sem remates (no iMos o corpo tem 560 + 2 remates de 20); fundo de acabamento
  por baixo do volume (900 + 19); costa com pendurais.
- Coluna da máquina: caixote da máquina sem costas; montagem pela regra das gavetas (gaveteiro 60 + 2 × 30), sem
  operação extra para o caixote da máquina.

## 3D 12.14k — Claude · gaveta de correr como tipo de gaveta, modelos de lavandaria editáveis e respostas do Paulo

Pedido do Paulo depois de testar a 12.14j no ecrã (14-12-2026).

**Gaveta de correr (prateleira de correr)**
- Deixou de ser um painel (`pratCorrer`). É agora um **tipo de caixa de gaveta**: opção `C` «De correr (frente + fundo)» no
  parâmetro `caixa` de `gavetas_ext` e `gaveta_int` (`catalogo_pecas.json`), com as variantes `GAVETA_CORRER` e
  `GAVETA_CORRER+PUXADOR`. Frente, corrediça e puxador seguem as mesmas regras de uma gaveta normal.
- Componentes `caixa_gaveta`: com `CAIXA_C == 1` só entra «Fundo gaveta de correr» (material das frentes, orla 2222); lateral,
  costas e fundo normal ficam com `CAIXA_C == 0`.
- `model.js`: `caixaGaveta` aceita frentes baixas (mínimo 35 mm em vez de 70) quando é de correr e desenha as duas corrediças.
  Nas gavetas exteriores há **tipo por gaveta**: `o.caixas = {indice: "N"|"F"|"M"|"C"}` (como `o.alturas`), passado ao
  catálogo como `CAIXA_*` só para essa gaveta; a frente guarda `p.caixa`.
- `martelo.js`: função `gavetaCorrer(...)`. Para o custeio vai peça a peça: `FRENTE_GAVETA` (comp = altura, larg = largura,
  como nas gavetas normais), `FUNDO_GAVETA_2222`, `CORREDICA` (prioridade 1, ou a referência escolhida à mão) e `PUXADOR`
  quando a frente o tem. A montagem entra pela regra das gavetas (ou pelas operações do artigo).
- `app.js`: botão «+ Gaveta de correr» no Interior do artigo e na zona escolhida (`addItem("gaveta_int", zona, y, {caixa:"C",
  alt:70})`); no editor das gavetas exteriores, campo «Tipo da gaveta N» (Como o conjunto / Madeira / … / De correr).
- A coluna da máquina passou a `gavetas_ext {n:2}` com `alturas {0:300, 1:70}` e `caixas {1:"C"}`.

**Modelos de lavandaria editáveis (regra para os módulos criados por IA)**
- `SEMENTES` em `app.js`: os 8 modelos de lavandaria deixaram a lista fixa `NA_BIBLIOTECA` e são copiados para a biblioteca
  do utilizador (`lib`, com `fab: <chave do TEMPLATE>` e código `MOD-nnn`) por `semearLib()`, ao arrancar e quando o Martelo
  entrega a biblioteca gravada. Ficam com notas, mudar de grupo, alterar e tirar, como qualquer modelo gravado.
- Tirar um modelo de fábrica só o marca `oculto` (não volta a ser semeado). Alterar e «Atualizar» grava por cima da cópia do
  utilizador; o TEMPLATE do código fica intacto.
- **Regra do Paulo:** um módulo novo criado por IA entra sempre assim (TEMPLATE + chave em `SEMENTES`), para ele o analisar,
  corrigir e gravar.

**Respostas do Paulo aplicadas**
- Superiores de parede: costa `COSTA_INS_0000+RASGO`, sem pendurais (fixam-se pelas travessas). Largura por defeito 600.
- Coluna da máquina: `ops_auto:false` e operações próprias — gaveteiro 30 min, 2 gavetas × 15 min. Caixote da máquina sem costa.
- Despenseiro: as 5 prateleiras amovíveis passaram a divisor horizontal «1:1:1:1:1:1» (`pt:"prateleira"`).
- Pés: fica FUNDO_2200 + peça «Pés» pela prioridade 2. Fundo de acabamento por baixo dos superiores: confirmado.

**Verificação:** ensaio Qt «OK» (casos novos: 8 modelos na biblioteca editável sem duplicar; superiores com 704 e sem 705;
despenseiro por divisor; gaveta de correr com corrediça desenhada, só fundo, puxador que entra e sai, troca de tipo por gaveta;
montagem 30 + 2×15; gaveta de correr interior num roupeiro). Bateria completa: 6637 passam. Fontes e cópias iguais.
Por ver no ecrã pelo Paulo. Nada guardado no git.

## 3D 12.14l — Claude · profundidade da gaveta pela corrediça e fundo da gaveta de correr

Regras do Paulo (14-12-2026), em `caixaGaveta` de `model.js`:
- A corrediça por defeito é a de 500 mm. Quando não cabe (espaço livre atrás da frente menos 10 mm), vai a maior que couber:
  450, 400, 350, 300, 250.
- **A caixa da gaveta tem, em profundidade, o comprimento da corrediça aplicada** (`c.PM = prof + 70`, que alimenta as fórmulas
  `PM - 70` dos componentes). Vale para a caixa de madeira e para a gaveta de correr; a lateral metálica fica como estava.
- O comprimento lê-se da matéria-prima (`MP[ref].comp` ou «(500MM)» na descrição); a família é a descrição sem o comprimento.
  Se a referência do ValueSet / da prioridade não tiver a medida pedida, troca-se pela da mesma família com essa medida.
  Se a família não a tiver, vai para custeio **a mais próxima**, com aviso (`L.notasGavetas`, mostrado no painel das gavetas e
  na lista de avisos). A caixa mantém a medida pedida.
- Uma corrediça escolhida à mão que caiba é respeitada (a caixa toma o comprimento dela).
- `martelo.js`: `comCorredica(trocas, frente)` envia `FERRAGEM_CORREDICA` com a referência aplicada quando foi trocada pela
  regra (gavetas exteriores, interiores e de correr).
- Fundo da gaveta de correr: material `fundo_gaveta` (MATERIAL_FUNDO_GAVETA, o da peça FUNDO_GAVETA_2222), não o das frentes.

**Limite conhecido:** nas gavetas de caixa de madeira o custeio calcula lateral e fundo pelas fórmulas da Biblioteca de peças
(a partir da profundidade da zona), não pela corrediça. A conferência das gavetas mostra a diferença. Na gaveta de correr o
fundo vai com as medidas do desenho, por isso já segue a regra.

**Verificação:** ensaio Qt «OK» (caixa 500 com corrediça de 500; móvel de 520 → caixa 450 e corrediça de 400 por não haver 450,
com aviso e troca no custeio; móvel de 470 → 400). Bateria completa: 6637 passam. Fontes e cópias iguais. Nada guardado no git.

## 3D 12.14m — Claude · lavandaria em L (dois artigos para validar)

Proposta para o Paulo validar, a partir do esboço do cliente e das respostas dele (14-12-2026). Um item é um artigo a direito,
por isso o L são **dois artigos** (dois itens no custeio); no 3D roda-se o do lado direito.

- `model.js`: `lavandariaLEsquerda()` e `lavandariaLDireita()`, TEMPLATES `lavLEsq` e `lavLDir`, semeados na biblioteca do
  utilizador (`SEMENTES`). Os módulos entram como sub-artigos em zonas virtuais (`zonasV`), acertados por `lavNoL`
  (largura, profundidade, pés boné H120 e ValueSet do artigo).
- **Lado esquerdo, 4070 × 2500 × 630:** remate vertical de 100; zona de 1820 com 2 espaços de máquina (610 + 610, só desenho)
  e o tanque (600) em baixo, e um varão por cima a todo o comprimento (sem tampo); 2 colunas de prateleiras de 530; coluna de
  canto cego de 1090 (porta 540, painel de canto 550).
- **Lado direito, 1960 × 2500 × 600:** 2 colunas de prateleiras de 650 e um módulo aberto de 660, sem portas, todo em MDF
  B3002 (laterais, tampo e fundo de acabamento, costa e 5 prateleiras pelo divisor 1:1:1:1:1:1).
- **ValueSet do artigo:** corpo PLC0029 (L166 19), costas PLC0027 (L166 8), frentes PLC0056 (MDF B3002), rodapé FER0065,
  pés FER0059. Só entram as referências que existem nas matérias-primas do posto (`vsLavL`).
- **Rodapé PVC/alumínio H120:** peça `rodape_pvc` só nos módulos com pés (tanque e colunas). Como a peça não tem comprimento
  próprio, o troço visível da coluna de canto (0,49 m), a dobra na lateral de acabamento (0,6 m) e os 2 cantos (FER0064, de
  H150, por não existir o de H120) vão como ferragens soltas.
- Sem gavetas. O tanque usa o modelo de fábrica (`lavandaria()`); o Paulo pode trocá-lo pela cópia que editou.

**Verificação:** ensaio Qt «OK» (medidas, canto de 1090 com painel 550 e porta 537, contagens de peças, rodapés, pés, ValueSet,
módulo aberto em B3002, os dois modelos na biblioteca). Bateria completa: 6637 passam. Fontes e cópias iguais.
Conferido, só em leitura, que o ValueSet do orçamento de destino tem as linhas necessárias (costas, laterais, portas, perfil e
terminais do tanque, fundo de alumínio, dobradiça com prioridade 3, pés, rodapé, varão). Por ver no ecrã. Nada guardado no git.

## 3D 12.14n — Claude · mover os artigos no chão

O Paulo rodava os artigos da lavandaria em L mas não os conseguia mover. Causa: o arrastar só começava com o artigo de topo
escolhido, e num artigo feito de módulos em zonas o clique escolhe o módulo de dentro.
- `app.js`, arrastar: basta estar escolhido qualquer módulo do mesmo artigo (`topId(sel.mod) === topId(pk.part.mod)`); move-se
  sempre o artigo de topo (`grabFloor(modOf(topId(sel.mod)))`).
- Painel do artigo, secção nova «Mover no chão»: campos «Da esquerda» (X) e «Da parede» (Z), passos de −100, −10, +10 e +100
  nos dois sentidos, e botões «Em L à direita», «Em L à esquerda», «Ao lado, à direita» e «Ao lado, à esquerda», que encostam
  o artigo ao maior dos outros artigos assentes no chão (pela pegada `Model.foot`).
- Respostas do Paulo: tanque fica o de fábrica (só representação), costa do módulo aberto em 19 mm, varão com suportes.

**Verificação:** ensaio Qt «OK» (painel, encosto em L à direita e passo de 100 mm). Bateria completa a passar. Por ver no ecrã.

## 3D 12.14o — Claude · gaveta de caixa de madeira: custeio pela profundidade da corrediça

Decisão do Paulo (14-12-2026): a caixa de madeira segue a mesma regra da gaveta de correr.
- Na Biblioteca de peças, a gaveta composta guarda a profundidade no campo `esp` (por defeito `PM`); os lados usam
  `PAI_ESP` no comprimento e o fundo também. Bastava enviar essa medida.
- `martelo.js`: as linhas `GAVETA_CAIXA_MADEIRA(+PUXADOR)`, exteriores e interiores, levam `esp = profCorr` (a corrediça
  aplicada). O agrupamento das gavetas exteriores passa a separar profundidades diferentes.
- `app/domain/configurador_traducao.py`: `_peca` deixava cair o campo `esp`; passou a aceitá-lo.
- Sem corrediça com a medida pedida nas matérias-primas, vale a regra já existente: vai a mais próxima da família, com aviso.

**Verificação:** teste novo `test_caixa_da_gaveta_com_a_profundidade_da_corredica` (lado 450 × 160, fundo 450 × 540 com
`esp` 450); ensaio Qt «OK» (a linha da gaveta leva `esp` 450). Artigos já gravados só mudam quando forem reabertos e gravados.

## 3D 12.14p — Claude · portas de correr FLOW 2 no custeio (primeira ficha de sistema)

Até aqui as «Portas de correr» eram só desenho («fora da biblioteca»). Decisões do Paulo (14-12-2026): começar pelo Emuca
FLOW 2; sobreposição de 20 mm; 2, 3 ou 4 portas sempre em 2 calhas em cima e 2 em baixo (a mesma calha, embutida); os
amortecedores ficam nas calhas de cima, 2 conjuntos por roupeiro seja qual for o número de portas; sem calha puxador por defeito;
a calha vai inteira para custeio, escolhendo a barra que serve o comprimento; carros e amortecedores de 50 kg.

- `model.js`: `SISTEMAS_CORRER` (ficha: `dh` 12, `prof` 80, `calhas` 2, `amortecedores` 2, `pesoMax` 50), exportada. As portas
  passam a medir-se pelo interior do caixote (`rect`): altura `HI − DH`, largura `(LI + SOB × (N − 1)) / N`, postas com a
  sobreposição pedida, alternadas pelas duas calhas.
- `catalogo_pecas` (`.js` e `.json`): parâmetros novos `sis` (sistema), `sob` (sobreposição, 20) e `pux` (sem puxador / de
  embutir / calha puxador); fórmulas novas; as ferragens fixas do catálogo (Placard) saíram.
- `martelo.js`: em vez de «fora da biblioteca», seguem `PORTA_SIMPLES` × N (com o material da frente), `CALHA_SUP_SISTEMA_CORRER`
  × 2 e `CALHA_INF_SISTEMA_CORRER` × 2 (a barra mais curta da família da prioridade 1 que serve o vão, pelo comprimento da
  matéria-prima; se nenhuma chega, várias barras e aviso), `RODAS_PORTA_CORRER_SUP` × N (o jogo já traz os de baixo: a linha
  `RODAS_PORTA_CORRER_INF` só entra se o ValueSet tiver outra referência), `AMORTECEDOR_PORTA_CORRER_SUP` × 2 e, se pedido,
  `PUXADOR_PORTA_CORRER` × N (barra pela altura da porta) ou `PUXADOR` × N. Aviso de peso acima dos 50 kg por porta
  (estimativa a 750 kg/m³) e de peça em falta na Biblioteca.
- A profundidade tirada ao interior continua nos 80 mm (por confirmar com o Paulo; pelas cotas da Emuca seriam cerca de 60).
- Por fazer: SPACE+ (portas à frente do móvel), alinhar divisórias com as sobreposições, aviso de gaveta atrás de duas portas,
  operação de montagem das portas de correr.

**Verificação:** ensaio Qt «OK» (2 portas a 1800, 3 portas a 2700 com calha de 3,90 m e calha puxador, 4 portas a 3600 com
puxador de embutir, carros de baixo com referência própria). Por ver no ecrã e com as referências reais.


## 3D 12.14q — Conflitos entre a prévia e a confirmação (16-12-2026)

- Em app/services/configurador_service.py, a confirmação da atualização completa, das medidas e dos preços volta a verificar o conjunto. A transação bloqueia as linhas existentes do móvel e da opção LED, os ValueSets dos itens e as operações. Recusa LED em falta, de outra versão, com preço manual ou modalidade incompatível. A assinatura inclui marcas de edição manual e fator de série quando presentes. Desenhos antigos com essas marcas podem passar a aparecer protegidos.
- A substituição integral de custeio protegido ficou impedida, mesmo com o antigo parâmetro forcar. Em martelo.js, «Rever custeio protegido» abre a comparação. Um conflito novo mantém o conjunto e pede nova comparação. Em versões enviadas ou bloqueadas, a comparação permite consultar e simular, sem aplicação seletiva. Ajustada a mensagem da ponte em app/ui/dialogs/orcamento_passos_dialog.py.
- Comparadas as árvores antes da edição. Só mudou martelo.js nas duas pastas, conferido sem cabeçalho gerado e diferenças de fim de linha. Catálogos, matérias-primas e HTML têm diferenças prévias entre as árvores e ficaram intactos. BUILD em app/services/versoes_postos.py atualizado para 20261216-3D12.14q.
- Testes em tests/test_configurador_revisoes.py e tests/test_configurador_service.py. 18 combinações de três ações com seis alterações entre a prévia e a confirmação. O retrato dos itens, linhas e desenho depois da edição do segundo posto mantém-se após a recusa.
- 180 testes passaram (test_configurador*.py, test_orcamento_passos.py, test_conferencia_3d_e_lavandaria.py e test_rascunho_3d_recuperacao.py). tests/ensaio_configurador_qt.py passou, incluindo a revisão individual e os menus de consulta.
- Limite do ensaio com dados fictícios em SQLite. As sessões intercalam operações e a segunda confirma antes da primeira. Fica por testar a contenção simultânea em MySQL isolado e a utilização em dois postos. Sem alterações a orçamentos reais.


## 3D 12.14r — Materiais do ValueSet do item ao reabrir (16-12-2026)

- A ponte já devolvia as diferenças do item em it.vs e as opções ativas por prioridade em it.vs_ops. A abertura de desenhos com vsChaves vazio ou antigo podia ignorar essas diferenças e incluir as linhas em herdar na simulação.
- Em martelo.js, atualizarMateriaisItem reconcilia as linhas MATERIAL_ na abertura da mesma revisão antes de desenhar. O simulador trabalha sobre uma cópia do desenho gravado. As linhas alteradas num rascunho pendente conservam as suas escolhas. Uma referência que regressou à do orçamento volta a ser herdada quando a opção ativa o confirma e não há uma escolha geral diferente. O seletor e a simulação usam as escolhas do artigo. A opção «Herdar» continua disponível.
- Em model.js, vsGeral separa a escolha geral das exceções. As laterais servem de referência à espessura do corpo, sem impor o material a tetos ou fundos com outra linha. Mantêm-se as referências específicas das peças e prioridades. As alterações nas duas árvores foram comparadas antes e depois. BUILD em app/services/versoes_postos.py atualizado para 20261216-3D12.14r.
- 181 testes passaram em SQLite isolado (test_configurador*.py, test_orcamento_passos.py, test_conferencia_3d_e_lavandaria.py e test_rascunho_3d_recuperacao.py). O novo caso em tests/test_configurador_revisoes.py confirmou a simulação de dois itens após alterar apenas um e a conservação dos dados. tests/ensaio_configurador_qt.py passou com dois desenhos, seletores, lateral manual, teto independente, módulo numa zona, rascunho pendente e regresso ao padrão.
- A leitura atualiza-se ao reabrir o projeto. Não há atualização em tempo real entre postos. Apenas referências disponíveis no catálogo 3D são sincronizadas. Por verificar visualmente no posto com os dados de ensaio do guião. Sem alterações à base real, à distribuição ou ao menu das portas de correr.


## 3D 12.14s — Impacto do ValueSet na versão em trabalho (16-12-2026)

- No editor de ValueSet, o destino «Orçamento» passa por «Rever impacto no orçamento». A janela compara as prioridades e mostra quantidades, referências alteradas, custo produzido e preço antes e depois. Os totais abrangem apenas as linhas simuladas. A comparação por artigo continua disponível no destino «Artigo».
- O serviço novo app/services/configurador_impacto_service.py lê a lista completa de itens da versão, incluindo os que não estão no ecrã. Compara os desenhos gravados sob os padrões atuais e os propostos. Cada montagem usa um ponto de salvaguarda próprio e a transação de prévia é revertida. A estimativa usa o motor atual nas duas colunas para isolar o efeito das escolhas. Não inclui alterações em rascunho nem representa o total final com condições comerciais.
- Cada item aparece uma vez. Uma opção LED separada tem linha própria. Preços manuais, itens especiais, desenhos em falta, custeio protegido, escolhas próprias sem herança e resultados indisponíveis aparecem com motivo fora dos totais. As uniões podem herdar P2 mesmo com P1 própria. Versões anteriores, bloqueadas ou enviadas e os orçamentos reservados ficam fora desta ação.
- A confirmação verifica uma assinatura das escolhas, prioridades e operações da versão, margens, lista de itens e estado dos desenhos e custeios associados. Uma alteração detetada invalida a prévia. Apenas o ValueSet do orçamento é gravado. No 3D, os artigos com diferenças ficam assinalados para revisão. Não há atualização automática do custeio.
- Ficheiros associados em app/services (configurador_service.py, orcamento_passos_service.py e versoes_postos.py), app/ui/dialogs/orcamento_passos_dialog.py e martelo.js nas duas árvores. Cópias comparadas antes da edição e conferidas depois. BUILD 20261216-3D12.14s.
- Ensaios com dados fictícios em SQLite e Qt. 189 testes passaram em test_configurador*.py, test_orcamento_passos.py, test_conferencia_3d_e_lavandaria.py e test_rascunho_3d_recuperacao.py. Os casos novos em tests/test_configurador_revisoes.py incluem quantidades, LED, proteção, alteração de P2, edição local, falha parcial e conflito antes de gravar. tests/ensaio_configurador_qt.py passou com cancelamento e confirmação. O limite de tempo do ensaio passou para 75 segundos.
- Por verificar no posto de ensaio o aspeto e o tempo de resposta de uma versão grande. A prévia faz duas simulações por desenho elegível. Falta medir a contenção em MySQL isolado. Sem envio, instalador ou distribuição.


## 3D 12.14t — Conferência de composições, referências e custos (16-12-2026)

- Em martelo.js, «Comparar / versão» e «Verificar orçamento 3D» usam a mesma comparação. Uma origem gravada única e uma posição simulada única com tipo, composição, prioridade, código e unidade compatíveis permitem mostrar a referência anterior e a nova na mesma linha, mesmo se o total se mantiver. Mudanças de dimensões também aparecem. As linhas excluídas do custeio e as acrescentadas sem origem ficam separadas.
- Sem ligação ao desenho, a conferência agrupa por composição, prioridade, tipo, código, unidade e medidas da linha e da peça de origem. Desconta pares idênticos independentemente da ordem, procura referências únicas e assinala uma eventual troca como provável. Várias correspondências possíveis ficam em linhas separadas, sem diferença monetária inventada. A aproximação serve apenas para consulta.
- A comparação identifica no gravado e na simulação preço líquido em falta, preço registado a zero, quantidade zero, custo por calcular e custo zero apesar de preço e quantidade. O aviso mantém-se quando há outros custos na linha. Os valores ausentes não contam como zero na diferença. A leitura específica de conferência mantém o preço unitário ausente do artigo.
- Em app/services/orcamento_passos_service.py, origens_seguras verifica se existem identificadores de linha válidos e origens individuais sem repetições. Usada também em configurador_service.py, configurador_impacto_service.py e app/ui/dialogs/orcamento_passos_dialog.py. Desenhos sem ligações seguras ficam protegidos contra substituição completa e aplicação seletiva, com os comandos de aplicação ocultos. A consulta não repõe exclusões.
- BUILD em app/services/versoes_postos.py atualizado para 20261216-3D12.14t. Árvores JavaScript comparadas antes da edição e cópias de martelo.js conferidas depois.
- 195 testes passaram em SQLite isolado (test_configurador*.py, test_orcamento_passos.py, test_conferencia_3d_e_lavandaria.py e test_rascunho_3d_recuperacao.py). tests/ensaio_configurador_qt.py passou com trocas compensadas, composições repetidas, preços e custos em falta, exclusões e diferenças ambíguas. Não foram usados orçamentos reais.
- Falta validar visualmente no posto de ensaio. Uma origem antiga em falta não é reconstruída nem gravada. Quando a identidade da peça muda ou não há base suficiente para ligar referências, a conferência mostra as linhas em separado.

## 3D 12.14u — Ponto 5.1, regras dos Itens e avisos (16-12-2026)

- A abertura do configurador recolhe por variante os associados ativos da biblioteca, incluindo os da peça principal. Usa a expressão ativa ou a quantidade fixa e a configuração de topos. O motor local calcula as dobradiças por folha, os suportes por prateleira e os pés pelo fundo. Mantém as escolhas manuais. O painel identifica a regra ou a quantidade manual. O desenho distribui os suportes e deixa de limitar a oito os pés associados.
- Na simulação, a conferência compara os três totais por módulo e identifica quantidades em falta. A comparação é global por família dentro do módulo. Diferenças que se compensem podem não ser detetadas. Não grava correções. Mantém-se o cálculo dos Itens e a proteção do custeio gravado.
- Os lados de gavetas interiores e exteriores usam C1, C2, L1 e L2 da peça identificada na variante. Sem identificação única fica a previsão anterior sujeita a conferência. Removido o aviso de empeno em altura. Limites de largura e vão por confirmar.
- Limitações da prévia local. QT_PAI é 1 por peça desenhada. Uma regra ambígua, inválida ou superior a 100 unidades gera aviso e previsão provisória. Sem associação conhecida mantém-se a estimativa do catálogo 3D. Falta comparar as variantes do posto em ambiente de ensaio, incluindo fundos sem associação, referências alternativas e regras dependentes da quantidade do pai.
- BUILD 20261216-3D12.14u. As duas árvores foram comparadas antes da edição. app.js, martelo.js, model.js e view3d.js conferidos depois, descontando o cabeçalho gerado. Passaram 196 testes em SQLite isolado e o ensaio Qt com ponte simulada. Guião em docs/17. Sem alteração das portas de correr, envio ou distribuição.
- Estudo de gavetas para discussão. O [Article Designer](https://support.imos3d.com/fileadmin/imosOnlineHelp/iX2023/ENG/SR2/mc_kb/mc_oh/Topics/iX_AD.html) organiza o artigo por zonas. A [construção livre de gavetas](https://support.imos3d.com/fileadmin/imosOnlineHelp/iX2023/ENG/SR2/mc_kb/mc_oh/Topics/Drawer_FreeConst.html) considera as peças envolventes no cálculo das frentes e folgas. Proposta para o Martelo a validar com o Paulo — distribuição por proporções no vão, folgas do conjunto e locais, tipo de caixa, corrediça e puxador por gaveta. Sem integração ou exportação nesta revisão.

## 3D 12.14v — Portas em zonas estreitas e distribuição adaptativa de gavetas (16-12-2026)

- Um aviso de largura por folha de abrir acima de 610 mm, medido na peça final. Retirados os avisos de largura mínima e flexão da prateleira. Mantêm-se os suportes por regra. Na inserção de um modelo com duas portas de abrir abaixo de 600 mm de largura útil, a escolha permite uma porta, duas ou cancelar. Aplica-se a módulos com portas na própria estrutura, exceto cantos. Só a cópia inserida é adaptada. Uma porta usa divisão igual e mantém o lado de abertura definido no modelo.
- No inspetor, «Adaptar ao vão» opta pela distribuição guardada em distribGav na estrutura de gavetas exteriores ou no nó das interiores. planoGavetas calcula as alturas das frentes após deduzir as folgas. A expressão lê-se do topo para a base e deve corresponder ao número de gavetas. Aceita partes proporcionais, comprimentos fixos com mm e pelo menos uma parte variável. Na forma intercalada, os n+1 valores de folga substituem as folgas verticais comuns. A primeira gaveta nos controlos locais continua a ser a inferior.
- As exteriores têm construção por fora ou por dentro. As interiores mantêm-se no vão. Os dois modos admitem folgas, recuo frontal e reserva atrás. O desenho conserva os ajustes de arestas e os valores manuais anteriores. Alterar a quantidade pela interface repõe proporções iguais. Se a expressão deixar de caber após redimensionar, verificar os avisos e as medidas manuais antes de aplicar.
- opcoesGaveta, caixas e gadj guardam escolhas locais nas exteriores. A simulação agrupa as frentes por medidas, caixa, profundidade e ferragens. Os puxadores interiores são uniões da gaveta. A variante de custeio segue caixa e puxador. A frente intermédia continua dependente da composição de madeira disponível na biblioteca. Conferir a simulação de componentes antes de aplicar.
- BUILD 20261216-3D12.14v. Comparadas as árvores de JavaScript antes das edições e conferidas as cópias de app.js, model.js e martelo.js depois. Passaram os 196 testes do configurador em SQLite isolado e o ensaio Qt com ponte simulada, incluindo os limites, cancelamento, altura variável, folgas explícitas, opções locais e configuração para custeio. Guião em docs/17.
- Falta validar no posto as folgas de fabrico, as combinações de caixas e as referências das corrediças com uma biblioteca de ensaio representativa. A distribuição ocupa a zona reservada às gavetas. Não se implementaram o alinhamento às filas de furos nem maquinações automáticas. Sem ligação ao imos, alterações às portas de correr, instalação ou envio.

## 3D 12.14w — Ponto 5.2, adaptação dos módulos e peças por face (16-12-2026)

- Nas novas inserções elegíveis, adaptarModelo captura a posição relativa no vão original. O modo Manual conserva as medidas atuais. A abertura de desenhos antigos não ativa as regras por si só. Excluem-se do automatismo os cantos, lavandarias especiais, objetos, módulos de custeio mmod e estruturas com portas de correr.
- As portas de abrir iguais sem ajustes locais conservam a quantidade inicial como mínimo e podem aumentar até oito para respeitar 610 mm por folha, considerando folgas. Mantém-se a pergunta abaixo de 600 mm. Manter duas ou alterar a quantidade à mão desativa a regra nessa porta. A divisão por vão conserva o método anterior.
- Em vãos simples, as prateleiras, sapateiras, varões e LED acompanham a altura. Conserva-se a distância do varão à prateleira próxima. Em vãos só de prateleiras regularmente espaçadas, o intervalo inicial determina os suplementos até ao limite de 24. Não são retiradas prateleiras originais nem suplementos editados. Mover uma peça à mão fixa a sua posição. A profundidade continua a comandar a escolha automática das corrediças.
- Duas vistas complementares do cubo dão acesso às seis faces do artigo ou zona. Uma face preenchida abre o inspetor, onde se pode mudar o tipo. As alternativas de peça usam a posição de montagem da face. Uma porta numa lateral ou nas costas não tem animação própria de abertura lateral ou traseira.
- Rodapé de placa, perfil PVC/alumínio e rodateto têm seletores por face. A posição é independente e a altura reservada corresponde à maior altura aplicável. O critério inicial para os cantos é frente e traseira passantes, com cortes laterais entre elas, considerando espessuras e recuos. Falta validar esta junta em fabrico e rever situações com cortes especiais, remates deitados ou ajustes manuais de aresta.
- Cada troço origina uma entrada na simulação. O perfil composto transmite o comprimento ao único filho direto em ML identificado como perfil, sem alterar as grampas. A conferência valida os comprimentos por origem. Validar o mapeamento com uma biblioteca de ensaio representativa antes de utilizar em produção.
- Painel e medidas de corte ordenados como as gavetas exteriores no desenho. A 1 está em baixo. Acessórios antigos conservam a posição através da conversão da numeração na interface. As expressões de distribuição continuam do topo para a base.
- Corrediças escolhidas nas Matérias-Primas. Não está prevista biblioteca por fabricante nem distribuição por fila de furos. Ficam para especificar os processamentos dianteiros iguais, regras de maquinação por corrediça e validação de folgas e referências de fabrico.
- BUILD 20261216-3D12.14w. Comparadas as duas árvores JavaScript antes das edições e conferidos os ficheiros alterados após a edição. Passaram 197 testes com dados fictícios e o ensaio Qt com ponte simulada. Guião em docs/17. Sem orçamento de trabalho, instalador ou envio.

## 3D 12.14x — Ponto 5.3, limites por modelo e posição do S41 (16-12-2026)

- Os módulos simples compatíveis com a adaptação têm seis limites opcionais em mm. O artigo guarda limitesModelo, que acompanha a cópia da biblioteca e a inserção na zona. Campos vazios ou zero retiram o limite. As medidas extremas são válidas. Um mínimo superior ao máximo gera um aviso de intervalo.
- O painel e a lista de avisos usam as medidas atuais do módulo, incluindo submódulos e modo manual. Sem imposição de medidas, sem limites novos nos desenhos antigos e sem alteração das regras de portas e prateleiras.
- O S41 procura um teto sobre a posição do sensor, inclusive junto à base de um rodateto coberto pela porta. Sem teto compatível omite-se a representação. O símbolo fica na frente, centrado na espessura, também com a seleção automática por LED e porta. Mantêm-se o agrupamento, a referência e a quantidade no custeio.
- Passaram 197 testes e o ensaio Qt com dados fictícios em ambiente isolado. Guião em docs/17. Confirmar visualmente o S41 no posto. A maquinação CNC fica no IMOS.

## 3D 12.14y — Ponto 5.4, composição em fila, L e U (16-12-2026)

- Retirados o painel e os avisos de limites da 12.14x a pedido do Paulo. Os dados antigos ficam inativos. O S41 foi validado pelo Paulo e a sua representação mantém-se.
- Projeto → Compor em fila, L ou U. A composição guarda nome, origem, folga e lista ordenada de identificadores com ramo. Admite conjuntos independentes. Exclui artigos já agrupados noutro conjunto, objetos, máquinas e artigos com portas de correr. A prévia desenha as frentes e calcula a dimensão em planta. Há aviso se exceder a parede. Sobreposição com volumes exteriores bloqueia a aplicação.
- Frente principal da esquerda para a direita. Retornos a 90° e 270° do canto para fora, com costas alinhadas. Reserva a maior profundidade do ramo vizinho e a folga indicada nos dois eixos. Os cantos ficam vazios. A verificação geométrica usa volumes, sem prever o movimento de frentes ou puxadores.
- Aplicar altera x, z e rotação dos artigos selecionados. A edição das medidas continua independente. Reabrir e reaplicar para alinhar após alterações. Desagrupar conserva as posições. Não há reorganização automática ao abrir desenhos.
- Resumo das peças existentes por tipo e material para uma unidade de cada artigo desenhado. Rodapés, rodatetos e remates verticais em metros, tetos com variante TAMPO em área. Não cria peças contínuas, remates de canto ou linhas adicionais de custeio. As quantidades do orçamento e a conferência de custos continuam por artigo.
- 197 testes e ensaio Qt passaram em ambiente isolado com dados fictícios. Guião em docs/17. Falta a confirmação visual dos encontros no posto.

## 3D 12.14z — Opções rápidas e decisão ao alargar (16-12-2026)

- No painel de módulos simples, escolher a quantidade de portas de abrir e gavetas exteriores. Uma porta permite escolher o lado das dobradiças. A quantidade explícita usa folhas iguais e fixa a escolha. A estrutura interior permanece. Ao alargar um módulo de uma folha para além de 610 mm de folha útil, perguntar se mantém uma ou divide. O aviso mantém-se se escolher uma.
- Quantidade das gavetas interiores nas zonas adaptadas e acesso ao editor nas manuais. Alterar a quantidade adaptada reparte por igual. Confirmação ao reduzir ou substituir divisão personalizada. A gaveta 1 continua em baixo. Acessórios das gavetas exteriores mantêm a posição a contar da base no seletor rápido.
- Retirados menu e cálculo de composição da 12.14y. Mantidas posições e vista Planta. Metadados antigos ficam inativos.
- Ponto de situação segundo a tabela do Paulo. 5.4 parcial, portas de abrir editáveis sem reconstruir o interior, sem troca integral de sistemas. 5.5 parcial, editores e conferência de gavetas e LED já disponíveis, sem fichas comuns de sistema. 5.6 pendente, composição manual em planta, sem automatismo de peças comuns.
- 197 testes e ensaio Qt passaram em ambiente isolado com dados fictícios. Guião em docs/17. Falta validar no posto as pegas e as interferências entre gavetas e interiores.

## 3D 12.15a — Ponto 5.4 da tabela do Paulo, frentes independentes (16-12-2026)

- Em módulos simples, «Frente do módulo» oferece quatro combinações de portas de abrir e gavetas exteriores. A escolha é local ao nível selecionado. A prévia calcula o artigo numa cópia, apresenta as medidas úteis e impede a aplicação se criar erros geométricos detetados. Cancelar conserva o original.
- A estrutura ativa alimenta desenho e custeio. frentesGuardadas conserva a última peça desativada de cada tipo, posição, identificador e opções. Na reposição recupera a peça, sem recriar a árvore interior. As divisórias e os submódulos acompanham o espaço disponível pelas regras do desenho. As escolhas automáticas podem adaptar-se às novas medidas.
- As caixas de seleção e a opção «Sem» guardam as frentes compatíveis. Uma quantidade diferente permite repor a anterior ou substituí-la. Eliminar uma peça explicitamente continua a ser uma operação distinta. Duplicar gera identificadores novos. Biblioteca e transferência tratam os preços dos aros guardados como os ativos.
- Sem migração de desenhos anteriores. Não é uma biblioteca de versões de frentes. Os blocos especiais e os sistemas de correr ficam fora desta funcionalidade. Não se alterou o processo de confirmação do custeio.
- 197 testes e ensaio Qt passaram em ambiente isolado com dados fictícios. Guião em docs/17. Falta a validação visual no posto e a gravação e reabertura pela interface do Martelo num ambiente de ensaio.

## 3D 12.15b — Ponto 5.5, fichas de sistema (17-12-2026)

- No Martelo, os botões das fichas aparecem no módulo ou na peça correspondente. A consulta reúne o artigo principal e os seus blocos por unidade, sem gravar, criar linhas ou aplicar alterações ao orçamento. A edição abre os editores existentes.
- FICHAS_GAVETA reúne alturas mínimas de caixa e a opção de laterais metálicas. Os cortes, orlas e ferragens provêm das peças ativas do desenho. A ficha mostra grupos interiores e exteriores, folga resultante entre frentes, profundidade útil, profundidade da caixa, comprimento conhecido da guia, substituições e avisos. Gaveta 1 em baixo. A seleção de referências continua nas Matérias-Primas.
- FICHAS_LED reúne comandos, referências predefinidas e a regra de grupos de porta do S41. A ficha usa medirLed e a mesma montagem de planoLed que a simulação. Indica o destino, comprimentos, quantidades, potência, reserva, transformadores, sensores, cabos e avisos. Uma montagem automática incompleta mantém a regra anterior da calha no móvel.
- Corrigido o literal «false» que aparecia nas opções rápidas quando não havia uma única porta. Sem mudanças nas portas de correr ou em processos de fabrico.
- 197 testes e ensaio Qt passaram com dados fictícios. Guião em docs/17. Falta a conferência visual e das referências no posto de ensaio. A ficha descreve o desenho atual, sem leitura do custeio manual gravado.

## 3D 12.15c — Ponto 5.6, encostos automáticos em Planta (17-12-2026)

- A vista Planta usa as posições atuais dos artigos principais, sem menu de composição nem grupos gravados. Encostos por aresta com altura comum, tolerância numérica de 0,01 mm. Rotações em quartos de volta. Contacto apenas num vértice, artigos em pisos distintos e volumes sobrepostos não formam junta. A linha verde acompanha o arrasto e o painel atualiza ao largar.
- O painel do projeto mostra os grupos. O painel do artigo mostra o respetivo grupo. A análise usa uma unidade de cada artigo desenhado. Sem alterações nos desenhos, no custeio dos itens ou em intervenções manuais.
- Medem-se os troços visíveis dos rodapés e rodatetos após descontar zonas tapadas em toda a altura da peça. Unem-se segmentos contíguos alinhados de referência, variante, orlas e secção compatíveis. Remates verticais frontais podem unir-se pela largura. Os rodados são peças separadas. A área sobre os volumes, sem balanço, é uma referência independente dos cortes existentes de tampo de acabamento. Os tetos estruturais mantêm-se individuais.
- Totais indicativos por referência em metros ou m². Não se escolhe o artigo que pagaria uma peça partilhada. Não se unificam as linhas na simulação. Confirmar limites de fornecimento, recuos e juntas de canto. Formas especiais ficam assinaladas para conferência. Máquinas, objetos e módulos com portas de correr ficam fora.
- 197 testes e ensaio Qt passaram em ambiente isolado com dados fictícios. Guião em docs/17. Falta a validação visual no posto.

## 3D 12.15d — Correções 6.1 e 6.2 (17-12-2026)

- Na edição de gavetas exteriores e nas opções rápidas, a mudança de quantidade preserva os acessórios pela posição a contar de baixo. Impede retirar uma gaveta com acessório específico até o utilizador o mudar. Mantém o formato antigo dos dados.
- Caixas sem lateral metálica seguem a corrediça de comprimento conhecido que cabe no vão, com a folga existente de 10 mm. Quando falta a medida prevista, a alternativa mais próxima da mesma família tem de caber. A referência guardada mantém-se. Sem alternativa compatível, a ficha assinala erro e as medidas ficam por validar. A advertência por si só não impede a simulação.
- Em Planta, a forma especial continua identificada no grupo. O volume envolvente dessa forma deixa de descontar rodapés e rodatetos vizinhos. Os contactos entre módulos normais conservam os descontos. A proposta mantém o custeio por artigo.
- 197 testes e ensaio Qt com dados fictícios passaram. Guião em docs/17. Falta a validação visual no posto.

## 3D 12.15e — Corrediças de orçamento e pontos 6.3 a 6.7 (17-12-2026)

- A regra de corrediças substitui a de 12.15d. A caixa sem lateral metálica segue o espaço útil, com 10 mm de reserva e 500 mm por defeito. Respeita comprimentos manuais conhecidos que caibam. Na mesma família prefere a medida exata, depois a menor superior, por fim a maior inferior. A ficha distingue a estimativa de custeio da profundidade física.
- 6.3. Planta com nome, medidas, direção da frente, zonas opcionais e intervalos na fila principal junto à parede. A ocupação usa a união dos intervalos em X.
- 6.4. Em filas direitas alinhadas e compatíveis, apresenta uma alternativa contínua para rodapés, rodatetos e tampos de acabamento já desenhados. Mantém recuos exteriores. Confirmar interferências e limites de fornecimento. Não soma nem reparte custos. Remates verticais e cantos mantêm as regras anteriores.
- 6.5. «Conferir peças» consulta a simulação por artigo, incluindo LED simulado. Agrupa referências por placas e ferragens, compara quantidades, cortes ao milímetro sem distinguir orientação e perfis PVC em metros. Permite selecionar peças com ligação ao desenho. Unidades sem conversão segura exigem conferência. Não lê intervenções manuais gravadas.
- 6.6. Filtro por modelos guardados usados no projeto, contagem por ocorrência e criação de variante independente.
- 6.7. Edição conjunta de altura, profundidade e elevação dos artigos principais elegíveis. Prévia, campos facultativos e uma ação de desfazer. Exclui geometrias e sistemas especiais segundo as regras das frentes separáveis.
- 197 testes e ensaio Qt isolado passaram. Guião em docs/17. Falta validação visual no posto.

## 3D 12.15f — Costa inset e acesso às ferramentas (17-12-2026)

- Corrigida a revisão apresentada no cabeçalho. Projeto à esquerda dá acesso à edição de grupo com dois ou mais módulos elegíveis. O inspetor permite pedir uma nova conferência do artigo principal e descarta a resposta se o desenho mudar.
- Na escolha de costa inset e na inserção de peças normais compatíveis, teto 2100, laterais 2111 e fundo 2200 preservando a variante com pés. Não reescreve desenhos antigos ao abrir. O botão no inspetor permite corrigir as orlas em falta no módulo. Voltar a onset não remove orlas.
- Auto percorre zonas e peças atingidas pelo raio do rato no mesmo artigo. Varão extraível é uma ferragem unitária escolhida nas Matérias-Primas, representada na profundidade. Sem comprimento conhecido usa o vão menos 20 mm para a representação. Mantém cestos existentes.
- 209 testes de regressão, incluindo Produção, e ensaio Qt isolado passaram. Falta a conferência visual no posto, com o guião em docs/17.

## 3D 12.15g — «LED por baixo» da prateleira (18-12-2026, Claude)

Pedido do Paulo: pôr LED por baixo da prateleira amovível ou fixa, como já se põe o varão.

- **Catálogo:** parâmetro novo `led` («LED por baixo», `N` / `S`, por defeito `N`) nos tipos `prateleira` e `prateleira_fixa`, ao lado do `varao`. Editado nas duas cópias (`src\catalogo_pecas.json` e `app/ui/assets/configurador/catalogo_pecas.js`). Não há variante «+LED» na Biblioteca de peças: a variante da prateleira não muda.
- **Modelo (`model.js`):** `ledSob(o, r, sel, shelf, meia)`, junto ao `varaoSob`. Desenha uma peça de tipo `led` (chave `<id>:led`, marca `ledSob: true`, mesma seleção da prateleira) encostada à face de baixo. Chamada nos três sítios onde nasce uma prateleira: item de zona, meia prateleira do canto cego e divisor horizontal (amovível ou fixa). Funciona em conjunto com o varão.
- **Custeio (`martelo.js`):** nada de caminho novo. Como a peça é de tipo `led`, o `sistemaLed` / `medirLed` / `planoLed` que já existiam contam-na: calha ao comprimento, cabo da calha, rasgo CNC ao metro, passagem de fio e, por artigo, transformador, cabo e sensor. Vai no item LED separado (por defeito) ou incluído no móvel, conforme «Configurar sistema LED». Sem sistema possível (falta uma referência), só a calha fica no móvel (`CALHA_LED`), uma vez, com o aviso de sempre. Na ficha LED estas calhas aparecem como «calha por baixo de prateleira»; no custeio têm a origem `led0`, `led1`… como as restantes.
- **Painel (`app.js`):** a opção aparece em Parâmetros, ao lado de «Varão por baixo». Com «Sim», a prateleira mostra «Ficha LED» e «Configurar sistema LED». Desenhos antigos sem o campo mostram «Não» (`o.p[k] ?? d.def`) e não ganham LED.
- **Provisório, igual ao LED que já existia, por confirmar com o Paulo:** comprimento = largura do vão − 20 mm (meia prateleira: meio vão − 20 mm); posição a 50 mm da frente, sem escolha por prateleira; rasgo CNC contado ao metro como nas outras calhas; transformador, cabo e sensor por artigo e não por prateleira.
- **Testes:** `tests/test_configurador_led_prateleira.py` (5 casos em SQLite: amovível + fixa, com varão, meia prateleira, desenho antigo, custeio mexido à mão não é tocado) e um bloco novo no `tests/ensaio_configurador_qt.py` (catálogo, painel, posição da fita, 3D, custeio, LED + varão, reabertura, divisores, meia prateleira, sem sistema possível). 208 testes da seleção do configurador, 3 de versões e o ensaio Qt passaram. Falta a conferência visual no posto, com o guião em docs/17.
- `BUILD` 20261218-3D12.15g. As quatro fontes JavaScript de `src\` continuam iguais às do Martelo, descontando a 1.ª linha.

## 3D 12.15h — Respostas do Paulo ao LED por baixo da prateleira (18-12-2026, Claude)

Respostas do Paulo às perguntas da 12.15g (deixam de ser provisórias):

1. **Profundidade:** por defeito `50mm:1`, mudável pela regra do divisor, como na fita LED. Parâmetro novo `led_pos` («LED: profundidade (frente:trás)», texto com atalhos `1:1`, `50mm:1`, `0:1`, `1:0`) em `prateleira` e `prateleira_fixa`. Só aparece no painel com «LED por baixo: Sim».
2. **Comprimento:** largura do vão − 20 mm (meia prateleira: meio vão − 20 mm). Confirmado.
3. **Rasgos:** a prateleira leva rasgo ao comprimento do LED e as laterais levam rasgo para passar o fio até ao teto. As duas regras já existiam no `planoLed` («Rasgo LED» ao metro e «Passagem de fio» do LED até ao topo do artigo, com 20 % de reserva) e mantêm-se.
4. **Transformador, cabo e sensor:** um por artigo. Confirmado.
5. **Prateleira amovível:** o LED é opcional (Sim / Não); com «Sim» leva o rasgo do fio na lateral desde a altura do LED até ao teto (regra do ponto 3).
6. **Arrastar o comprimento da fita:** clicar na fita no 3D escolhe a prateleira com as arestas da fita. Só há pegas no comprimento (esquerda / direita); o semáforo é o mesmo das peças (verde com folga, amarelo encostada à lateral ou divisória, com íman a 6 mm, vermelho a passar). Os ajustes ficam em `ledAdj` da prateleira (no item ou em `sx[i]` do divisor), não mexem nas arestas da prateleira e entram no comprimento da calha no custeio.

- Código: `target()` em `app.js` passou a envolver `alvo()`: com `sel.key` terminado em `:led` devolve `adj = o.ledAdj`. Peça com `arestas: "x"` limita as pegas (3D, cores e painel). `ledSob` em `model.js` lê `led_pos` e `ledAdj` (só `x0`/`x1`).
- Testes (12.15h): ensaio Qt com profundidade à frente / meio / atrás, rasgo da calha e do fio, campo escondido com «Não», pegas só no comprimento, semáforo verde / amarelo / vermelho, custeio a seguir o arrasto e reabertura. 211 testes da seleção do configurador e o ensaio Qt passaram. `BUILD` 20261218-3D12.15h.

## 3D 12.15i — Altura A editável num módulo dentro de uma zona (18-12-2026, Claude)

Pedido do Paulo: em «Medidas desta zona» a largura já mudava a zona, mas a «Altura A» estava bloqueada («a do artigo»).

- Com uma divisão horizontal por cima da zona, a Altura A muda essa divisão, como a largura (`setKidSize`).
- Sem divisão horizontal (a zona ocupa a altura toda do artigo de fora), encurtar divide a zona em `<A>mm:1` virtual (`Model.divide(..., "h", ..., true)`): o módulo fica em baixo e por cima fica uma zona vazia, sem peças nem custeio. O módulo de baixo passa a ter essa altura no custeio (zona do bloco). As outras colunas não mexem.
- Voltar a escrever a altura toda junta outra vez as duas zonas (`Model.mergeAt`), mas só se a de cima continuar vazia. Mais do que a altura do artigo de fora: aviso e nada muda. Zona vazia com menos de 60 mm: aviso.
- O módulo nasce encostado em baixo, com a zona vazia por cima. **12.15j (resposta do Paulo, «Poder escolher»):** com a zona vazia criada ao encurtar, aparece «Encostado: Em baixo | Em cima», que troca a ordem das duas zonas (`kids`, `sizes` e `ratio` invertidos). A altura continua a mudar-se no mesmo campo e voltar à altura toda junta as zonas nos dois casos. Ensaio Qt alargado; 211 testes e o ensaio Qt passaram. `BUILD` 20261218-3D12.15j.
- Testes: ensaio Qt (encurtar, voltar a mudar, voltar à altura toda, passar do máximo, vizinho intacto, custeio com a altura nova). 211 testes da seleção do configurador e o ensaio Qt passaram. `BUILD` 20261218-3D12.15i.

## 3D 12.15k — Mover um módulo dentro de uma zona (18-12-2026, Claude)

Pedido do Paulo: como no «deslocar zona» do imos, mover o módulo escolhido (frente/trás, esquerda/direita) sem lhe mudar as medidas. Até aqui só dava para mudar a profundidade e escolher «Atrás | À frente».

- Dois campos novos no sub-artigo: `mvz` (mm; positivo = para a frente, negativo = para trás) e `mvx` (mm; positivo = para a direita, negativo = para a esquerda). Limite ±3000. Zero apaga o campo.
- `laySub` em `model.js` soma-os a `sub.zin` e `sub.x`. Não mexem na zona, nas medidas do módulo nem nos vizinhos, e o módulo pode sair da zona (não há limite pela zona, tal como no imos).
- Painel do módulo (`app.js`, a seguir a «Medidas desta zona»): secção «Mover o módulo» com os dois campos, uma linha que diz a quantos mm fica da face de trás e da frente da zona, e «Repor a posição».
- Só posição: a configuração de custeio fica igual (só muda o `desenho`). Sair da zona («Tirar da zona», «Pôr solto», copiar, gravar na biblioteca) apaga o deslocamento.
- Por fazer, se o Paulo pedir: arrastar com o rato na planta; deslocar em altura; aviso quando o módulo entra noutro.
- Testes: ensaio Qt (mover, medidas e vizinho iguais, custeio igual, repor). 182 testes da seleção do configurador e o ensaio Qt passaram. `BUILD` 20261218-3D12.15k.

## 3D 12.15l — Recorte de pilar: pés no 3D e canto do «L» (18-12-2026, Claude)

Dois problemas vistos pelo Paulo no RP_06 do 261267_01.

- **Pés que desapareciam.** Num módulo com os pés como união do fundo («FUNDO+PES»), o recorte de pilar deixa o fundo «recortado» no desenho, e o `view3d.js` não desenhava uniões em placas recortadas. Agora os pés do fundo desenham-se sempre; o que cairia dentro do pilar passa para junto dele (50 mm para dentro do móvel). As outras uniões continuam a não se desenhar em placas recortadas. Era só desenho: o custeio já contava os pés (as ferragens ficam na peça, os «buracos» são só do 3D).
- **Canto do «L».** A peça da frente tinha `LX - ESP_LAT` e acabava na face da peça de lado: o canto ficava aberto (19 × 19). Passa a `LX - ESP_LAT + ESP` (`medidas2` do `recorte_pilar` no `catalogo_pecas.json`) e cobre a espessura da peça de lado, com o pilar à esquerda ou à direita (`model.js`: `D ? xi1 - s[0] : xi0`). A peça da frente fica 19 mm mais larga na lista de peças e no módulo «RECORTE» do custeio.
- O recorte de viga tem a mesma construção (canto aberto) e não foi mexido: fica à espera de o Paulo dizer qual das peças cobre a outra.
- Testes: ensaio Qt (4 pés antes e depois do pilar, o de trás fora do pilar; frente do «L» a cobrir a peça de lado, esquerda e direita). 182 testes da seleção do configurador e o ensaio Qt passaram. `BUILD` 20261218-3D12.15l.

## 3D 12.15m — Recorte de viga: canto do «L» fechado (18-12-2026, Claude)

Resposta do Paulo («Sim, igual ao pilar»): no recorte de viga a peça da frente desce e cobre a espessura da peça de baixo.

- `medidas2` do `recorte_viga` no `catalogo_pecas.json`: `AY - ET` passa a `AY - ET + ESP`. Em `model.js` a peça da frente começa em `yTop - AY - s[2]` (a face de baixo da peça de baixo) e continua a acabar no teto.
- A peça da frente fica 19 mm mais alta na lista de peças e no módulo «RECORTE» do custeio (viga de 300 com teto de 19: 281 passa a 300).
- Testes: ensaio Qt (frente a começar na face de baixo da peça de baixo e a acabar no teto). 182 testes da seleção do configurador e o ensaio Qt passaram. `BUILD` 20261218-3D12.15m.

## 3D 12.15n — Pés juntos à mão fora do custeio e aviso do recorte (18-12-2026, Claude)

Vistos pelo Paulo no 261267_01 (RP_02: «Pés por módulo · desenho 20 / custeio 16» e «FER0198 ausente do custeio»).

- **Causa dos pés em falta.** O módulo aberto «MOD_ABERTO_6_PRAT_AMOV» tem o fundo numa variante de acabamento (sem «+PES») e os pés FER0198 juntos à mão como união do catálogo (`un: [{k: "pes", ref}]`). Uma união do catálogo só ia para o custeio dentro da variante composta da peça; `soltasDe` só enviava uniões de referência livre (sem `k`). Com uma variante sem pés, ficavam no desenho e fora do custeio.
- **Correção (`martelo.js`, `estruturaDe`).** União `pes` numa peça de estrutura cuja variante não tem `un: ["pes"]`: vai como ferragem solta, com a referência e a quantidade que o desenho calculou. Com a variante «+PES» nada muda (os pés continuam a ir na peça, sem repetir).
- **Por ver:** as outras uniões do catálogo (fechadura, avento, pendurais, ligadores, nivelador oculto) seguem o mesmo caminho e podem ter a mesma falha quando a variante não as traz; e os pés em prateleira fixa / divisor. Não foram mexidas: confirmar caso a caso antes de generalizar, para não duplicar no custeio.
- **Aviso tirado.** «tem recorte de pilar/viga — as peças atravessadas aparecem recortadas no 3D; a lista de peças mantém a medida inteira…» saiu de `check` em `model.js`: as peças horizontais mantêm a medida inteira no custeio e é isso que está certo (resposta do Paulo).
- Testes: ensaio Qt (pés soltos com fundo de acabamento, sem repetir com «+PES», sem o aviso). 182 testes da seleção do configurador e o ensaio Qt passaram. `BUILD` 20261218-3D12.15n.

## 3D 12.15o — As outras uniões do catálogo juntas à mão também vão para o custeio (18-12-2026, Claude)

Resposta do Paulo («Sim, verifica»). Sonda no ensaio Qt, união a união e peça a peça (`unioes` do `catalogo_pecas.json`, cada `aplica`): com uma variante que não traz a união, **ficavam no desenho e fora da configuração de custeio** o nivelador oculto (lateral, costas), os pendurais (costas, lateral), a fechadura (portas, gavetas exteriores, gaveta interior, painel), o avento (portas, painel), os ligadores (lateral, teto, fundo, painel) e, no painel, dobradiças, puxador e suportes.

- **Correção (`martelo.js`, `soltasDe`).** A regra da 12.15n passou a geral: união do catálogo (`u.k`) numa peça cuja variante não a traz (`un` ou `on` da variante) vai como ferragem solta, com a referência e a quantidade que o desenho calculou. Vale para as peças de estrutura e para as do interior de uma zona.
- **Sem repetir:** se a variante já traz a união (fundo «+PES», costas «+PENDURAIS», gaveta «+PUXADOR», porta «+DOBRADICA+PUXADOR»), nada muda. O **sensor S41** fica de fora: quem o conta é o sistema LED.
- **Não sondado:** uniões em divisores (prateleira fixa, divisória, divisão de profundidade), que têm outro caminho (`divisores`, `trocasDe`).
- **Limite da verificação:** a sonda vê a configuração que o ecrã envia ao Martelo, não o custeio calculado pelo serviço. A confirmação final é o «Simular» num artigo real com uma destas ferragens.
- Testes: ensaio Qt (fechadura em 2 portas e nivelador oculto soltos; puxador da variante e S41 sem repetir). 182 testes da seleção do configurador e o ensaio Qt passaram. `BUILD` 20261218-3D12.15o.

## 3D 12.15p — «Atualizar todos» não saltava artigos com custeio diferente (18-12-2026, Claude)

Visto pelo Paulo no 261267_01: a simulação já contava os pés niveladores (12.15n), mas o preço gravado dos itens não mudava («Preço gravado X → simulado Y») e continuava o aviso «Pés por módulo · desenho 20 / custeio 16». Ele já tinha visto casos parecidos.

- **Causa.** Em `correr` (`martelo.js`), o «Atualizar todos» saltava o artigo cujo desenho não mudou desde que foi aberto («Sem alterações no desenho · mantido»). Mas o preço pode mudar sem o desenho mudar: regras de tradução novas (como a 12.15n), ValueSet, preços das matérias-primas. Atualizar um artigo sozinho não tinha este salto.
- **Correção.** Com o desenho igual, o lote faz primeiro a simulação e só mantém o artigo se o preço de hoje for o gravado (móvel e, havendo, o item LED; tolerância de meio cêntimo). Se for diferente, segue para a gravação normal, que mostra «Preço unitário X → Y» e pede confirmação. A simulação feita é reaproveitada (não se simula duas vezes). O custeio protegido continua a ser saltado antes disto.
- **Aviso «Pés por módulo».** `conferirFerragens` só contava as linhas de pés das peças (`FERRAGEM_PE_NIVELADOR`, `PES`); os pés soltos enviados pelo desenho (união junta à mão) passam a contar, pelo tipo «PES» da matéria-prima. Só nos pés: dobradiças e suportes ficam como estavam.
- Testes: ensaio Qt (lote com desenho igual e preço igual: mantido; preço diferente: segue para a gravação). 182 testes da seleção do configurador e o ensaio Qt passaram. `BUILD` 20261218-3D12.15p.

## 3D 12.16a (Claude, 26-12-2026) — Modo cliente, botões no canto do 3D, 2.º artigo encostado

Saiu da auditoria de 26-12 (`audit_configurador.md` e `pesquisa_configuradores.md`, no tema 07 do LE_CLAUDE): o configurador usa-se à frente do cliente e a barra de baixo mostrava sempre custo e margens. **Só ecrã:** nenhuma regra de custeio, de peças ou de ferragens mudou, nem o formato do desenho gravado. Portas de correr não foram tocadas.

- **Modo cliente (`index.html`, `app.js`, `martelo.js`).** Botão «Modo cliente» no cabeçalho, ao lado de «? Ajuda e atalhos», e tecla **F9**. Liga a classe `modo-cliente` no `body`; tudo o que é só de dentro leva a classe `so-interno` e fica escondido por uma regra de CSS (`body.modo-cliente .so-interno{display:none!important}`). Os textos de listas (opções de `select`), que o CSS não consegue cortar, usam `cliente()` em `app.js`. Desligado por omissão.
  - Barra de baixo: ficam o preço e o «Total × N» (quantidade > 1) e o «LED separado / un»; saem «Peças», «Ferragens», «Outros», «Custo», «Margens», «Linhas», «Conferir peças», «⚠ Rever» e «Custeio e peças ›».
  - Faixa de cima: saem «Comparar / versão» e «Verificar orçamento 3D»; o botão principal sai só quando diz «Rever custeio protegido» (abre a comparação de custos). «Preço de…», «Criar / Atualizar…» e «Gravar dados e 3D» ficam.
  - Janela «Preço do Martelo» / «Gravado no Martelo»: saem a coluna «Linhas» e os blocos «linhas do custeio do Martelo» e «Opção LED» (com a coluna «Custo»). Impacto do ValueSet: saem «Variação de custo» e as três colunas de custo; as de preço ficam.
  - Painéis: as listas de materiais e de ferragens mostram só a descrição (sem referência nem preço de compra); a pesquisa das Matérias-Primas mantém a referência e perde o preço; saem o preço das ferragens soltas, o custo das operações manuais (ficam máquina e minutos), «Compra por porta sem IVA» da porta de aro, «Ferragens diversas (cêntimos por peça)», «Cavidade por sensor (€ de custo)» do sistema LED e o «Conferir peças» do painel.
  - **Fica à vista de propósito:** o preço de venda nos separadores, no painel e nas listas de artigos; os avisos; a «Estimativa local» do separador «Variantes»; as referências nas janelas técnicas (ValueSet, ficha LED, ficha de gavetas, descrição dos avisos).
  - **Memória:** guarda-se em `localStorage` (`cfg3d_cliente`), como as larguras das colunas. No Martelo a página não guarda nada entre sessões: **o modo volta a desligado sempre que se abre a janela.** Para ficar guardado por posto é preciso uma ação nova na ponte Python (`orcamento_passos_dialog.py`), que não foi tocada nesta ronda.
- **Botões fixos no canto do 3D (`index.html`, `app.js`).** Grupo `.canto` em cima, à esquerda, dentro do `#viewport`: «Portas abertas / Portas fechadas» (o mesmo que a tecla O; mostra o estado), «Cotas» (chama o botão «Cotas» da faixa), «↶» e «↷». Nada de novo por baixo: o anular / refazer (120 passos) e o Ctrl+Z / Ctrl+Y já existiam e estavam ligados; os botões da faixa de cima continuam lá.
- **2.º artigo encostado (`martelo.js`, `novoArtigo`).** «+ Artigo» e «Colar artigo» deixam de pôr o artigo novo a 300 mm: nasce encostado ao lado direito do artigo mais à direita (0 mm). O «+ Artigo» fica também com o mesmo afastamento da parede e a mesma elevação. Nenhum íman nem teste contava com os 300. **Não mexido:** os itens do orçamento com desenho gravado que entram num rascunho pela primeira vez continuam a 300 mm uns dos outros (`martelo.js`, ao abrir).
- **«Todos» com total desatualizado (`martelo.js`, `precoAtivo`).** No separador «Todos» a barra mostra o total **gravado**. Quando há artigos novos ou alterados (os mesmos que o fecho da janela conta, `pendentes()`), aparece ao lado «há N artigos por atualizar», o rótulo passa a «Total gravado · inclui opções LED · por atualizar» e o valor fica esbatido. Não simula nada sozinho. Fica à vista no modo cliente.
- **Por fazer:** guardar o modo cliente por posto (ponte Python); `BUILD` em `app/services/versoes_postos.py` continua em 20261218-3D12.15p (ficheiro Python, fora desta ronda), mas o cabeçalho do ecrã já diz «3D 12.16a»; guião no `docs/17`; copiar `app.js`, `martelo.js` e `index.html` para a `SIMULADOR_3D\src\` (as duas árvores ficaram diferentes até lá; no `index.html` de `src\` aplicar à mão: as linhas `<script>` são diferentes).
- Testes: bloco «12.16a» no fim do `tests/ensaio_configurador_qt.py` (tooltips e marca de revisão; portas e cotas no canto; 2.º e 3.º artigo encostados, com afastamento e elevação; barra normal com custo e margens; modo cliente sem eles e com o preço e o «Total × 2»; conferências escondidas; pesquisa sem preço de compra; aviso em «Todos»; F9; anular / refazer no canto e por Ctrl+Z / Ctrl+Y). 161 testes dos `tests/test_configurador*.py` e o ensaio Qt passaram; `node --check` sem erros em `app.js` e `martelo.js`. Falta a conferência visual no posto: o ensaio corre sem janela e não mostra se os botões do canto tapam alguma coisa.

## 3D 12.16b (Claude, 27-12-2026) — Sem botões no canto, ecrã de entrada, interiores prontos, «Falta alguma coisa?»

Pedidos do Paulo depois de ver a 12.16a. **Só ecrã:** nenhuma regra de custeio, de peças ou de preços mudou, nem o formato do desenho gravado. Portas de correr e SPACE+ não foram tocadas.

- **Botões do canto do 3D retirados (`index.html`, `app.js`).** Saíram o grupo `.canto` e os `#c-portas`, `#c-cotas`, `#c-undo`, `#c-redo` (HTML, CSS e JS): repetiam a faixa de cima. O resto da 12.16a fica. **Modo cliente:** não esconde a faixa de cima (só esconde o que tem a classe `so-interno`), por isso «Abertas / Fechadas / Sem portas», «Cotas», ↶ ↷ e a tecla O continuam lá.
- **Ecrã de entrada (`app.js`, `renderInicio`; CSS `#inicio`).** Com o projeto sem artigos, a área do desenho mostra «Começar por um modelo»: até 9 cartões da biblioteca que já existe e, no fim, «Móvel vazio». Ordem: modelos do utilizador (grupo «Roupeiros» primeiro, depois os outros), depois os de fábrica (`NA_BIBLIOTECA` sem o «vazio», depois os `SEMENTES` que estão na biblioteca). Cada cartão tem miniatura (`svgFront`), nome e «A × L × P». O clique chama `insertModule(make())`, o mesmo do cartão da Biblioteca (guarda o `libId`, dá o nome `RP_nn` no Martelo). «Ver a biblioteca toda ›» abre o separador Biblioteca. O painel sai quando há artigos e volta se ficarem zero (Ctrl+Z incluído). Nenhum modelo novo foi criado.
- **Interiores prontos por coluna (`app.js`: `colunasDe`, `colunasSel`, `aplicarInterior`, `painelInteriores`).** Secção «Interiores prontos» no painel da direita, com o artigo escolhido (por baixo de «Interior») e com uma zona escolhida (logo por baixo do título «Zona», no lugar dos botões «Encher automaticamente»). Cinco cartões com desenho, por esta ordem (lista do Paulo, 27-12), e a caixa «Aplicar a todas as colunas»:
    1. «Só prateleiras»: prateleiras repartidas por igual (uma por cada 360 mm, menos uma).
    2. «Maleiro + varão + 2 prateleiras»: maleiro a 380 mm do topo, varão 70 mm abaixo, prateleiras a 300 e a 600 mm do chão da coluna.
    3. «2 varões + 2 prateleiras»: maleiro e varão em cima; prateleira a meio (metade da altura menos 50) e 2.º varão 70 mm abaixo dela. É o antigo «2 varões», só com o nome mudado.
    4. «Maleiro + varão + bloco 3 gavetas»: a coluna divide-se na horizontal por um divisor virtual («610mm:1»); a zona de baixo recebe o módulo gaveteiro da biblioteca; a de cima leva maleiro e varão.
    5. «Prateleiras + bloco 3 gavetas»: igual, com prateleiras repartidas na zona de cima.
  - Os cartões 1 a 3 põem peças soltas na zona (`PRESETS`, como «+ Prateleira», «+ Varão»). Os `PRESETS` «Gavetas soltas + prateleiras» e «Sapatos» não têm cartão (`soVao`): ficam só nos botões «Encher o vão» do separador Peças.
  - **Bloco de gavetas (cartões 4 e 5, `bloco: true`).** Não há modelo de fábrica: é o modelo **`BLOCO_3_GVT_INT`** da biblioteca do utilizador (categoria «Blocos para zonas»: volume vazio com divisão em profundidade «75mm:1» para o recuo da frente e, lá dentro, teto, laterais, fundo, enchimentos e 3 gavetas). Procura-se **pelo nome** (`BLOCO_GAVETAS`, `blocoGavetas()`), porque o `id` e o código mudam de biblioteca para biblioteca. Entra como em «Módulo nesta zona»: `clone` + `libId` + `Model.reid` + `Model.migrate` + `Model.adaptarModelo` + `Model.putSub`. A altura é a que o modelo traz (610 mm); largura e profundidade adaptam-se ao vão. Sem o modelo na biblioteca, os dois cartões ficam apagados e o clique só avisa. Coluna onde não sobram 300 mm por cima do bloco fica como estava.
  - O nó da coluna fica marcado `pronto: true`: conta como uma coluna só, para um novo cartão trocar tudo (bloco incluído), mesmo com o bloco escolhido no desenho.
  - **Coluna** = uma zona simples, uma zona já dividida só por prateleiras (conta inteira) ou uma coluna `pronto`. Divisões verticais, em profundidade e virtuais percorrem-se por dentro, e os módulos metidos em zonas também (a coluna é o interior do módulo). Ficam de fora: módulo do Martelo (`mmod`), objeto, espaço de máquina, canto cego e zonas tapadas por gavetas exteriores.
  - **Substituir:** troca só o interior da coluna. A zona fica a mesma (o mesmo `id` e os ajustes `adj`); a estrutura do artigo e do módulo (portas, frentes, laterais) não é tocada. Uma alteração = um passo no anular / refazer (`change`).
  - Com várias colunas e nenhuma escolhida, o cartão não faz nada e pede para clicar numa coluna ou marcar «Aplicar a todas». Peças que não cabem numa coluna (gaveta num vão estreito) ficam de fora e o aviso diz em quantas colunas.
  - **Limites:** sai tudo o que estava na coluna, incluindo fita LED e prateleiras fixas que a dividiam; as alturas são as dos `PRESETS` (maleiro a 380 mm do topo, varão 70 mm abaixo), ajustam-se depois à mão; uma coluna dividida por um divisor virtual ou vertical é tratada como várias colunas.
- **«Falta alguma coisa?» (`app.js`, `faltas`; `martelo.js`; Python do PDF).** Lembretes do desenho, nunca bloqueiam:
  - **Porta sem puxador:** porta de abrir sem ferragem de puxador. Qualquer puxador conta (tic-tac, «J» fresado, união junta à mão). Portas de aro, de correr e peças «cegas» não entram; roupeiro sem portas não é avisado.
  - **Sem rodapé:** artigo com portas de abrir, com 1500 mm de altura ou mais e pousado no chão (elevação 0), sem rodapé em placa nem em PVC e sem guarnição em baixo. Com pés, o texto é só «sem rodapé (tem pés à vista) — só para lembrar».
  - **Coluna vazia:** coluna sem nada, com pelo menos 150 × 300 mm, num artigo ou módulo com portas de abrir. Nichos abertos, zonas pequenas e o módulo do tanque não contam.
  - **Caixote sem frentes nem interior:** tem 2 laterais e não tem portas, gavetas, peças nem divisões.
  - **Onde aparece:** pastilha azul «Falta alguma coisa? (N)» ao lado da pastilha dos avisos (só quando há lembretes; clicar abre a lista e cada linha escolhe a peça ou a zona); antes de «Criar / Atualizar … no Martelo» e de «Atualizar todos» (`correr`, com «Voltar» e «Continuar mesmo assim», pela `confirma` que já existia); antes do PDF «Desenhos 3D» dos Relatórios (`MARTELO_CFG.faltas(ids)` lido por `Captura3D._ver_faltas`; a pergunta é uma `QMessageBox` em `orcamento_relatorios_page.py`). No PDF contam os desenhos **gravados** nos itens, não o rascunho.
  - Não entra na lista `warns` nem na conferência de custeio; no modo cliente fica à vista, como os outros avisos.
- **Revisão:** cabeçalho «3D 12.16b» (`martelo.js`) e `BUILD` 20261227-3D12.16b (`app/services/versoes_postos.py`).
- **Por fazer:** copiar `app.js`, `martelo.js` e `index.html` para a `SIMULADOR_3D\src\` depois do OK do Paulo (as duas árvores continuam diferentes desde a 12.16a); guardar o modo cliente por posto.
- Testes: bloco «12.16b» no fim do `tests/ensaio_configurador_qt.py` (canto sem botões e portas pela faixa no modo cliente; ecrã de entrada com modelo do utilizador primeiro, clique, anular e «Móvel vazio»; os 5 cartões por ordem, interior numa coluna, anular, refazer, cartões com bloco apagados sem o modelo, bloco de gavetas da biblioteca em todas as colunas num só passo de anular, troca de um interior com bloco por outro, coluna dividida por prateleira, blocos em zonas; cada lembrete e os casos que não devem avisar; pergunta antes de criar com «Voltar» e «Continuar mesmo assim»). No resto do ensaio a pergunta está desligada (`s.faltas=()=>[]`), para não interromper os blocos antigos. `tests/test_configurador_service.py`: caso novo para a decisão do PDF. Visto num navegador (página servida em `127.0.0.1`, fora do Martelo): ecrã de entrada, cartões dos interiores e a pastilha com a lista. **Não visto:** a janela verdadeira do Martelo e a pergunta dos Relatórios antes do PDF.

## 3D 12.17a (Claude, 27-12-2026) — Roupeiros «sutados» vistos de frente

Pedido do Paulo: roupeiros por baixo de escadas e com o teto inclinado de um lado ao outro. Decisões dele: o utilizador edita a forma do volume numa vista 2D de frente (só linhas retas); um sutamento por artigo (havendo mais, divide-se em artigos); o teto acompanha a rampa; a peça sutada paga a placa normal e soma-se o corte na CNC de 5 eixos a 3 minutos por metro de corte sutado; o interior continua a funcionar por zonas direitas. Vista de lado e de cima ficam para outra fase. Portas de correr e SPACE+ não foram tocadas.

**Invariante:** um artigo sem contorno (ou com as alturas todas iguais à do artigo) dá exatamente as mesmas peças, a mesma configuração de custeio e o mesmo JSON. Está no ensaio Qt (peças e configuração comparadas antes, com contorno retangular e depois de anular).

- **Dados (`model.js`).** Campo novo no artigo, dentro do `desenho` (sem migração): `m.contorno = {vista: "frente", pts: [[x, h], …]}`. É a linha de **cima** do volume, de x = 0 a x = largura, em mm, com as alturas contadas do chão do artigo. O chão e os dois lados ficam direitos. `Model.perfil(m)` devolve os pontos acertados (por ordem; o primeiro em 0 e o último na largura; alturas até à do artigo) ou `null` quando é um retângulo; `Model.alturaEm(m, x)` dá a altura a x mm do lado esquerdo. A altura do artigo (`m.h`) é sempre a do ponto mais alto. Só o artigo de fora tem contorno: o de um módulo metido numa zona é ignorado.
- **Editor (`app.js`, `formaVolume`).** Botão «Forma do volume (sutado)…» no painel do artigo, por baixo de «Quantidade / Elevação» (não aparece em módulos do Martelo, objetos e cantos cegos). Abre a janela `#modal` com um desenho SVG: clicar na linha vermelha cria um ponto; arrasta-se o ponto (ao mm, 10 mm no mínimo entre pontos, altura de 50 mm até à do artigo); lista com «Posição X» e «Altura» de cada ponto e «×» para o tirar; cotas de cada troço (comprimento e ângulo); «Repor retângulo», «Cancelar», «OK». O «OK» é um passo no anular / refazer (`change`). Com o artigo sutado o botão fica destacado e ao lado lê-se «Sutado: altura de 2400 a 900 mm».
- **Motor (`model.js`, `sutar`, chamado no fim de `layout` do artigo de fora).** As zonas não mudam: são as **peças** que são recortadas, as do artigo e as dos módulos lá dentro. Cada peça fica à mesma distância da rampa que tinha do cimo do retângulo (a porta 10 mm, o interior a espessura do teto e o rodateto).
  - **Ao alto** (laterais, divisórias, laterais de acabamento, remates rodados): ficam com a altura que o perfil lhes dá no seu X (a maior das duas faces). Topo em ângulo = corte sutado igual à profundidade da peça.
  - **De frente** (costas, portas, painéis, remates): canto de cima cortado em ângulo. Fica o polígono em `p.poly` (pontos `[x, y]` do desenho) e a caixa passa a ser a que envolve o polígono. Corte sutado = comprimento das arestas inclinadas.
  - **Deitadas** (prateleiras amovíveis e fixas, varões, fita LED): encurtam até onde o perfil as deixa passar. Corte direito: não conta como sutado.
  - **Teto:** sai o teto direito e entra uma peça por troço do perfil (`rotZ` = ângulo em radianos, comprimento = o do troço, largura e orla as do teto; as ferragens do teto ficam na primeira). Corte sutado = largura do teto por cada topo em ângulo (as duas pontas de um troço inclinado e cada junta entre troços com ângulos diferentes).
  - Cada peça mexida fica com `rc: true`, com `cut.L` / `cut.W` = retângulo que a envolve e com `sut` = mm de corte sutado. `L.sutado = {avisos, fora, corte}`.
  - **Não se recortam:** gavetas (frentes e caixas), acessórios, pés, cestos, varão extraível. Se a rampa lhes passa por cima, ficam desenhados e sai um aviso de erro.
- **3D (`view3d.js`).** Peça com `poly` = `THREE.ExtrudeGeometry` do polígono (função `sutada`); peça com `rotZ` roda sobre o seu centro. Valem para a vista 3D, a vista «Frente» e o PDF «Desenhos 3D» (são as mesmas malhas). As dobradiças de uma porta sutada repartem-se pela altura do lado delas.
- **Avisos (pastilha dos avisos geométricos, `check`).** Prateleira, varão ou fita LED toda fora do contorno: «… fica fora do contorno: não se desenha nem entra no custeio»; gaveta ou outra peça que não se recorta: «… não cabe por baixo da rampa» (erro); módulo numa zona mais alto do que a rampa deixa; porta sutada com as dobradiças do lado mais baixo; portas de correr num artigo sutado (erro: não suportado); rodateto (não acompanha a rampa). Não há regras automáticas de ferragens: as dobradiças contam-se pela altura da caixa da porta.
- **Custeio (`martelo.js`, `configurador_traducao.py`).**
  - Peça recortada vai com a medida desenhada (`comp` / `larg` do retângulo que a envolve): laterais, teto (uma linha por medida de troço), costas e as outras peças de estrutura (ramo novo antes do genérico em `estruturaDe`); prateleira encurtada e varão encurtado (`itensFolha`); divisórias e prateleiras fixas do artigo levam `comp` / `larg` em `divisores["zona:i"]`, e o Python passa a respeitá-las (antes recalculava sempre pela caixa da zona). Peças não recortadas seguem como antes (só quantidade; o Python calcula com H / L / P).
  - Portas: uma porta sutada não se junta a uma direita com a mesma caixa (a chave do grupo leva «s»).
  - Peças do interior todas fora do contorno não entram (`L.sutado.fora`).
  - **Corte sutado:** uma operação manual por artigo, como o «Rasgo LED»: descrição «CORTE SUTADO CNC 5 EIXOS · 7,03 m», máquina `CNC_5_EIXOS`, minutos = metros × `Model.MIN_CORTE_SUTADO` (3), quantidade 1. A tarifa é a da máquina `CNC_5_EIXOS` em Configurações → Máquinas (a mesma do rasgo do LED); nada foi inventado. Se a máquina não existir, o serviço avisa e a linha não entra (comportamento que já existia).
- **Descrição do item.** Linha nova «Roupeiro sutado: altura de 2400 a 900 mm».
- **Limites desta fase.**
  - Só a linha de cima; chão e lados direitos; uma vista («frente»); sem curvas.
  - A espessura do teto em rampa mede-se na vertical como se fosse direita (diferença de poucos mm em rampas fortes); a lateral fica com a altura da face mais alta, e a lateral do lado alto, que não muda de altura, não soma corte sutado.
  - O rodateto e as guarnições não acompanham a rampa (aviso no rodateto).
  - Recorte de pilar / viga junto com contorno não foi ensaiado.
  - O topo em ângulo das laterais e divisórias e as pontas do teto contam como corte sutado; as prateleiras encurtadas não. **A confirmar pelo Paulo.**
  - As miniaturas (`svgFront`) continuam a mostrar o retângulo.
  - «Conferir peças» e a estimativa local usam a medida do retângulo que envolve a peça.
- **Revisão:** cabeçalho «3D 12.17a» (`martelo.js`) e `BUILD` 20261227-3D12.17a (`app/services/versoes_postos.py`).
- **Por fazer:** copiar `model.js`, `view3d.js`, `app.js` e `martelo.js` para a `SIMULADOR_3D\src\` depois do OK do Paulo (o `model.js` e o `view3d.js` também mudaram nesta ronda); vista de lado (sótão a descer para trás) e de cima.
- Testes: bloco «12.17a» no fim do `tests/ensaio_configurador_qt.py` (invariante; botão e janela com explicações; clique na linha, arrastar, tirar ponto, escrever a medida; contorno 2400 → 900 num roupeiro de 3 portas: alturas das laterais e divisórias, portas e costas com polígono, teto com o comprimento da rampa e rodado, malhas do 3D, avisos, gaveta que não cabe, medidas e operação no custeio, descrição, anular e refazer). `tests/test_configurador_traducao.py`: 3 casos novos (medida desenhada do divisor; invariante sem medidas; custeio em SQLite com as medidas e os minutos do corte). Captura do 3D feita a partir da página do ensaio (sem janela). **Não visto:** a janela verdadeira do Martelo, o editor com o rato verdadeiro e o PDF «Desenhos 3D».

## 3D 12.17b (Claude, 27-12-2026) — Sutados: forma real do volume, bisel, rodateto em rampa e vista de lado

Pedidos do Paulo depois de testar a 12.17a na janela verdadeira. **Invariante mantido:** artigo sem contorno = peças, custeio e JSON iguais (ensaio Qt).

- **Dados.** `m.contorno.vista` passa a aceitar `"lado"`: `pts = [[u, h], …]` com `u` = distância à **frente** do artigo (0 = frente, profundidade = costas) e o perfil esticado na largura. `"frente"` fica como era. Continua a haver um só contorno por artigo. `Model.perfil(m)` e `Model.alturaEm(m, u)` servem as duas vistas. «Cima» ainda não existe.
- **Motor (`model.js`).** `sutar` deixou de ter um caso por tipo de peça: `perfilAbs` põe o perfil nas coordenadas do desenho (`U` = eixo do perfil, `E` = eixo em que é esticado) e `cortaRet` corta um retângulo `[u0,u1] × [y0,y1]` pelo perfil.
  - **Todas as placas ficam com polígono** (`p.poly` = pontos `[u, y]`; `p.polyEixo` = `"x"` na vista de frente, `"z"` na de lado). É isto que dá o **bisel**: topo das laterais e divisórias cortado pelo ângulo da rampa (também a lateral do lado alto), ponta das prateleiras em ângulo (mais compridas em baixo do que em cima), canto das costas e das portas.
  - **Teto, rodateto e guarnição de cima acompanham a rampa:** uma peça por troço do perfil, em paralelogramo com as pontas a prumo (encostam às laterais sem degrau), à mesma distância do contorno que tinham do cimo do retângulo. Já não há `rotZ`; fica `p.ang` (radianos). O rodateto ao alto ou deitado (`deitado`) usa a mesma regra. O rodateto atravessado ao perfil (o dos lados num sutado de frente; o da frente num sutado de lado) só desce para a altura do perfil nesse sítio.
  - **Vista de lado:** laterais e divisórias com polígono, costas mais baixas (topo em bisel), teto inclinado para trás, prateleiras mais curtas na profundidade (ponta de trás em bisel). **Portas e frentes ficam retangulares**, com a altura que o volume tem à frente. Portas de correr não dão erro nesta vista (só na de frente).
  - Medida de corte = retângulo que envolve a peça. Nas peças que acompanham a rampa: comprimento do troço + espessura × tangente do ângulo.
  - **Corte sutado (`p.sut`, mm):** peça de frente para o perfil (costas e portas de frente; laterais de lado) = comprimento das arestas inclinadas; as outras (bisel) = o comprimento da peça ao longo do corte (profundidade na vista de frente, largura na de lado), uma vez por peça. Teto e rodateto: por cada ponta em ângulo, a largura do teto, a profundidade do rodateto deitado, ou a altura (na vertical) do rodateto ao alto. **Mudou face à 12.17a:** as prateleiras em bisel e a lateral do lado alto passam a contar.
  - `L.sutado` ganhou `k` (folga do interior até ao contorno). `Model.caixaSutada(top, caixa, k)` devolve a caixa cortada pelo contorno (ou `null` se fica um retângulo).
- **3D (`view3d.js`).** `sutada(p)` estica o polígono no eixo certo (`polyEixo`). Em `drawOverlay`, a caixa vermelha do artigo, o tracejado do volume, a caixa do grupo de zonas e as caixas e o enchimento das zonas (escolhida, alvo de largar, realce) passam por `caixa()`, que usa `Model.caixaSutada`: mostram a forma real. Pegas e cotas ficam onde estavam.
- **Editor (`app.js`, `formaVolume`).** Seletor «Frente | Lado | Cima» no topo («Cima» desativado: «na próxima fase»). Mudar de vista com uma forma já desenhada pede um segundo clique e substitui a forma. Coluna nova «Inclinação (°)»: escrever o ângulo do troço acerta a altura do ponto. Na vista de lado os cantos chamam-se «Frente» e «Costas» e a posição é a «Distância à frente».
- **Custeio (`martelo.js`).** Rodateto, rodapé, remates e laterais de acabamento passam a mandar **uma linha por peça desenhada** (antes só a primeira): com contorno de vários troços há um rodateto por troço; sem contorno há uma peça só, como antes. A descrição na vista de lado é «Roupeiro sutado para trás: altura de … a … mm». O resto é o da 12.17a (medidas desenhadas + operação «CORTE SUTADO CNC 5 EIXOS» a 3 min/m).
- **Limites.**
  - A folga até à rampa mede-se na vertical: com o teto de 19 mm a 45°, as peças do interior entram cerca de 8 mm no teto no desenho (não se vê) e ficam com essa medida a mais.
  - Juntas entre troços do teto e do rodateto são a prumo, não em meia-esquadria.
  - Vista de lado: varão e fita LED que não cabem inteiros na profundidade saem (com aviso); gavetas não são recortadas (aviso de erro se a rampa lhes passa por cima); as dobradiças e as ferragens não mudam.
  - Guarnição de cima com vários troços: no custeio só entra o primeiro troço da frente (com um troço só, que é o normal, está certo).
  - Miniaturas (`svgFront`) continuam retangulares. Recorte de pilar / viga junto com contorno não foi ensaiado.
- **Revisão:** «3D 12.17b» (`martelo.js`) e `BUILD` 20261227-3D12.17b.
- **Por fazer:** vista «Cima» (parede em ângulo); copiar os quatro `.js` para a `SIMULADOR_3D\src\` depois do OK do Paulo.
- Testes: bloco «12.17a / 12.17b» do `tests/ensaio_configurador_qt.py` (bisel das laterais, divisórias e prateleira; teto em paralelogramo; caixas com a forma real; rodateto ao alto e deitado com medida, corte e custeio; guarnição de cima; inclinação escrita; vista de lado completa, com portas de correr; anular). **Não visto:** a janela verdadeira do Martelo e o PDF «Desenhos 3D».

## 3D 12.17c (Claude, 27-12-2026) — Sutados: módulo dentro de uma zona acompanha a rampa

- **Causa:** em `sutar` (`model.js`) só as peças do artigo de fora (`listas[0]`, `p.mod === m.id`) eram tratadas como
  «encostadas ao teto»; o teto, o rodateto e a guarnição de cima de um sub-artigo eram só recortados.
- **Agora:** o mesmo ciclo corre para cada lista (`mods = [m, ...subs]`). Num sub-artigo a peça só acompanha se a rampa
  lhe tocar (`toca`): um bloco numa zona de baixo fica direito. `kL[li]` = folga do interior por lista (a espessura do
  teto do próprio módulo), para as peças de dentro ficarem por baixo do teto inclinado.
- Saiu o aviso «« módulo » não cabe por baixo da rampa» (as peças adaptam-se; gavetas e acessórios dão o seu erro).
- O tempo-limite do `tests/ensaio_configurador_qt.py` passou de 75 s para 120 s (o ensaio demora cerca de 70 s).
- **Decisão do Paulo:** toda a aresta sutada entra no corte da CNC de 5 eixos.
- **Revisão:** «3D 12.17c» e `BUILD` 20261227-3D12.17c. **Por fazer:** vista «Cima»; escolher faces inclinadas com
  vários troços uma a uma; copiar os `.js` para a `SIMULADOR_3D\src\` depois do OK do Paulo.

## 3D 12.18a (Claude, 27-12-2026) — Sutados: costas de um módulo dentro de outro módulo; mover o módulo para cima / baixo; vista de cima

**1 · Costas que passavam por cima do teto inclinado.**
- **Causa:** em `sutar` (`model.js`), a folga do interior (`kL[li]`) de cada lista de peças era só a do teto do PRÓPRIO
  módulo. Uma «Zona com peças» (módulo de 2.º nível, sem teto seu) dentro de um módulo com teto ficava com a folga do
  artigo de fora (0 num «Volume vazio»): a costa, a lateral e as outras peças dela subiam até ao contorno, por cima do
  teto inclinado e do rodateto do módulo onde estão. As listas e `mods[li]` já batiam certo (os sub-módulos de 2.º
  nível já chegavam a `sutar`).
- **Agora:** cada módulo herda a folga do módulo onde está metido (`o.subs[li - 1].parent`, procurado pelo `id`; os
  pais vêm sempre antes dos filhos na lista). O teto do módulo de fora passa a ser a peça onde as de dentro param.
- **Resultado (medido):** costa onset de uma «Zona com peças» pára na face de baixo do teto inclinado; costa inset
  entra o rasgo (7,5 mm) no teto; com rodateto descem as duas com o teto. No módulo de 1.º nível nada mudou: a costa
  onset fica 2 mm abaixo da face de cima do teto (recobre-o por trás) e a inset entra o rasgo.
- **O que NÃO mudou (fica para decidir):** uma costa onset posta numa «Zona com peças» que não tem laterais / teto
  seus fica DENTRO da zona, encostada atrás, entre as peças do módulo de fora (igual num artigo direito). Só fica
  «por fora» das laterais e do teto quando essas peças são do mesmo módulo da costa. Pô-la por trás das peças do
  módulo de fora obrigava a encurtar essas peças na profundidade: muda medidas e preços de artigos direitos.
- **Limite:** a folga mede-se na vertical (como desde a 12.17b): numa rampa a 45° as peças de dentro entram cerca de
  8 mm no teto de 19 mm no desenho.

**2 · Mover o módulo: «Cima (+) / baixo (−)».** Campo novo `sub.mvy` (mm, ±3000), ao lado de `mvx` e `mvz`: em
`laySub` soma-se a `sub.elev`. Só posição: medidas, zona e custeio iguais. Painel do módulo dentro de uma zona
(`app.js`): três campos em linha, nota com «Vertical: N mm para cima / baixo», «Repor a posição» tira os três. Sai
também ao tirar o módulo da zona, ao copiar e em `reid`.

**3 · Sutado visto de CIMA (parede de trás em ângulo, canto chanfrado).**
- **Dados.** `m.contorno.vista` aceita `"cima"`: `pts = [[x, p], …]` com `x` = distância ao lado esquerdo e `p` = a
  PROFUNDIDADE do volume nesse sítio, contada da frente. A frente fica direita (em z = profundidade do artigo); a linha
  é a parede de TRÁS. A profundidade do artigo (`m.d`) é sempre a do ponto maior. Continua a haver um só contorno por
  artigo. `Model.perfil(m)` serve as três vistas (nesta, o 2.º número de cada ponto é profundidade, não altura; o
  mesmo vale para `Model.alturaEm`).
- **Motor (`model.js`).** Não há um segundo motor: `sutar` ganhou a medida `V` que o perfil limita — a altura (`y`) nas
  vistas de frente e de lado; na de cima a profundidade contada da frente (`z` ao contrário). `perfilAbs` devolve
  `{U: "x", E: "y", V: "z"}`; `v0de`, `abs` e `poeV` fazem a troca de coordenadas; `cortaRet` é o mesmo.
  - **As costas acompanham a parede** (como o teto acompanha a rampa): uma peça por troço, em paralelogramo em planta,
    à distância da parede que tinham (0 na onset, o recuo na inset). Nome «Costas (em ângulo)». Corte sutado = a
    altura da costa por cada ponta em ângulo.
  - **Teto, fundo, prateleiras (fixas e amovíveis):** polígono em planta (`p.poly` = pontos `[x, z]`,
    `p.polyEixo = "y"`); corte sutado = comprimento da aresta em ângulo.
  - **Laterais, divisórias, laterais de acabamento, rodapé / rodateto dos lados:** menos fundas, com a aresta de
    trás em bisel; corte sutado = a altura da peça.
  - **Portas e frentes não mudam** (a frente é um retângulo): portas de correr são permitidas, sem erro.
  - Varão e fita LED encurtam; gavetas e acessórios não se recortam (erro «… não cabe à frente da parede em
    ângulo»); os pés de trás chegam-se à frente até caberem (só desenho).
  - A folga do interior (`kInt`) nesta vista é `zi0` (o que as costas ocupam). Módulos dentro de zonas (1.º e 2.º
    nível): a costa do módulo também acompanha a parede, se a parede lhe tocar.
  - `Model.caixaSutada` devolve a caixa em planta (`polyEixo: "y"`) nesta vista: caixa vermelha, tracejado e zonas
    com a forma real.
- **3D (`view3d.js`, `sutada`).** `polyEixo === "y"`: o polígono `[x, z]` é esticado na altura.
- **Editor (`app.js`, `formaVolume`).** «Cima» ativo, com a mesma interação: a frente do móvel fica em baixo, a linha
  vermelha é a parede de trás; colunas «Profundidade (mm)» e «Ângulo (°)». O «OK» acerta a profundidade do artigo pelo
  ponto maior. Botão novo «Cima · frente», desativado («na próxima fase»): frente em ângulo, com portas rodadas.
- **Custeio (`martelo.js`).** Sem código novo além da descrição: as peças vão com a medida desenhada (retângulo que
  as envolve), as costas com uma linha por medida de troço, e a operação «CORTE SUTADO CNC 5 EIXOS» soma todas as
  arestas em ângulo (3 min por metro). Descrição: «Roupeiro com a parede de trás em ângulo: profundidade de 600 a
  300 mm».
- **Limites.** Só a parede de trás (os lados e a frente ficam direitos). A espessura das costas em ângulo mede-se na
  profundidade (como a do teto na vertical). Juntas entre troços das costas a prumo, não em meia-esquadria. Rodapé e
  rodateto de TRÁS não acompanham a parede (são recortados). O varão encurta em vez de se chegar à frente. As
  ferragens (suportes, dobradiças) não mudam. Miniaturas e a vista «Planta» das zonas continuam retangulares.
- **Por fazer:** frente em ângulo; copiar os `.js` para a `SIMULADOR_3D\src\` depois do OK do Paulo.

- **Ensaio do ecrã, armadilha dos temporizadores:** a página do ensaio não tem janela e, passado cerca de um minuto,
  o Chromium só acorda os `setTimeout` encadeados de minuto a minuto. Cada `await espera()` posto no fim do ensaio
  custava 60 s (o ensaio passou de 70 s para 205 s e depois para 10 minutos). Os blocos novos cedem a vez com
  `cede()` (um `MessageChannel`, sem temporizador): o ensaio todo demora cerca de 90 s. O tempo-limite ficou em 300 s
  (era 120 s), por margem. **Quem juntar blocos ao fim do ensaio deve usar `cede()`, não `espera()`.**
- **Revisão:** «3D 12.18a» e `BUILD` 20261227-3D12.18a.
- Testes: ensaio do ecrã — costa onset / inset e lateral de 2.º nível no teto inclinado (bloco «12.18a»); campo
  «Cima (+)», posição das peças + 80 mm, custeio igual, repor (bloco «12.15k»); vista de cima (segundo bloco
  «12.18a»): invariante, editor, laterais, teto e fundo, costas por troço, portas iguais, divisória e prateleiras,
  malhas do 3D, caixa do volume, custeio e descrição, gaveta que não cabe, portas de correr, costa onset, anular,
  módulo dentro de uma zona. **Não visto:** a janela verdadeira do Martelo e o PDF «Desenhos 3D».

## 3D 12.18b (Claude, 27-12-2026) — Divisor de zona em ângulo (divisão horizontal), versão mínima

Pedido do Paulo: no imos a divisão linear de uma zona pode ter «Tipo de definição: Ângulo» (o plano divisor fica
inclinado). Aqui as zonas são caixas e continuam a ser: esta é a forma mais simples que cabe sem refazer o motor de
zonas. **Invariante:** sem ângulo (ou 0) nada muda — peças, custeio e JSON iguais (ensaio Qt).

- **Dados.** `node.ang` (graus, de −60 a 60) no nó de uma divisão **horizontal** (`dir: "h"`), ao lado de `pt` e
  `virt`: vale para os divisores desse grupo. Positivo = o divisor desce para a direita; negativo = desce para a
  esquerda. O lado alto fica onde o divisor direito estava.
- **Motor (`model.js`).** Em `lay`, ao fechar cada zona de uma divisão com ângulo, guarda-se em `planos` o que foi
  posto na zona de BAIXO (as peças do artigo criadas nessa zona e as listas dos módulos lá dentro) e a peça do
  divisor. No fim do `layout`, antes do sutado do artigo, cada plano corre a mesma função `sutar` com um perfil de
  dois pontos e três opções novas: `o.so` (só estas peças), `o.plano` (a peça que acompanha o plano: o divisor) e
  `o.H` (a altura do lado alto).
  - O divisor (prateleira fixa ou amovível, teto, fundo) fica em paralelogramo, com as pontas a prumo; medida =
    comprimento do troço + espessura × tangente; corte sutado = as duas pontas × a profundidade.
  - As peças da zona de baixo ficam cortadas por baixo do divisor (bisel / canto cortado, como no sutado). Num módulo
    dentro dessa zona, o teto acompanha o plano. Divisor «Virtual»: não há peça, só o corte.
  - Gavetas e acessórios que o plano atravessa: erro «… não cabe por baixo da rampa».
  - `L.sutado` passa a existir também nestes artigos (avisos, `fora`, `corte`), somado ao do contorno se houver.
- **Painel (`app.js`, `grupoPanel`).** Campo «Ângulo do divisor (°)» no painel «Grupo de zonas», por baixo de «Tipo
  de divisor», só nas divisões em altura.
- **Custeio.** Sem código novo: o divisor vai com a medida desenhada (`divisores["zona:i"]`), as peças cortadas com
  o retângulo que as envolve, e as arestas em ângulo entram em «CORTE SUTADO CNC 5 EIXOS» (3 min por metro).
- **Limites (com aviso em vez de desenho errado).**
  - A zona de CIMA continua com o chão direito, à altura do lado alto: fica uma cunha vazia entre ela e o divisor.
    Se tiver peças, sai o aviso «A zona por cima do divisor em ângulo continua com o chão direito…».
  - Ângulo que desce mais do que a altura da zona de baixo menos 50 mm: erro e o divisor fica direito.
  - Uma peça só leva um corte: divisor em ângulo junto com a forma do volume (sutado), ou dois divisores em ângulo
    sobre a mesma peça, dá erro «… já foi cortada por um divisor em ângulo…» e fica só o primeiro corte.
  - Só divisão horizontal, inclinada na largura. Divisões verticais / em profundidade e inclinação para trás: não.
  - As caixas das zonas no 3D (escolhida, realce) continuam retangulares. As portas do artigo não mudam.
  - O campo só existe no painel «Grupo de zonas» (não nos atalhos de dividir).
- **Diferença para o imos:** lá as duas zonas ficam limitadas pelo plano e pode escolher-se a face inclinada. Aqui só
  a zona de baixo é cortada. Para as duas zonas a sério é preciso zonas não retangulares no motor (por fazer).
- **Revisão:** «3D 12.18b» e `BUILD` 20261227-3D12.18b. Testes: bloco «12.18b» do ensaio do ecrã (campo, divisor em
  paralelogramo, divisória cortada, zona de cima com aviso, custeio, ângulo negativo, ângulo a mais, 0 repõe tudo) e
  4 casos corridos em Node só com o motor (teto como divisor com módulo por baixo; virtual; com gaveta; junto com
  contorno). **Não visto:** a janela verdadeira do Martelo.

## 3D 12.18c (Claude, 28-12-2026) — Recuos da zona; ângulo do divisor em «Dividir esta zona»; «Desenhar» abre só o volume

**1 · Recuos da zona** (os «recuos de zona» do imos). Não é mover: a zona fica mais pequena do lado indicado e o lado
oposto não mexe. É o mesmo que uma divisão virtual com uma faixa vazia desse lado, sem criar zonas.
- **Dados.** `node.rec = {x0, x1, y0, y1, z0, z1}` (mm, **sempre ≤ 0**; só as chaves com valor) em qualquer nó da
  árvore de zonas (folha ou grupo): `x0` esquerda, `x1` direita, `y0` baixo, `y1` cima, `z0` trás, `z1` frente.
  Negativo recua, como nas «Arestas» das peças. Positivo não é aceite (a zona não cresce para fora: obrigava a
  encurtar as peças à volta).
- **Motor (`model.js`).** `recuar(r, rec)` no início de `lay`: encolhe o retângulo da zona antes de tudo o resto, por
  isso as peças do interior, as divisões filhas, o módulo metido na zona (`laySub`), `leaves` e `nodes[id].r` (caixa
  vermelha, tracejado, cotas) usam já a zona encolhida. Do lado recuado as folgas das portas sobrepostas (`r.o`)
  ficam como na zona de dentro de uma divisão virtual. `divide` passa os recuos da folha para o grupo que a
  substitui e `joinGroup` devolve-os à zona junta. Copiar / colar zona e a biblioteca levam `rec` (vai no nó).
- **Custeio (`martelo.js`, `no`).** O tradutor Python (`configurador_traducao.py`) refaz as medidas das zonas pela
  árvore, não pelo desenho: sem isto as prateleiras iam com a largura da zona inteira. Por isso a zona com recuos vai
  embrulhada em divisões `VIRTUAL` com a faixa em mm (`<id>_rx` largura, `<id>_ry` altura, `<id>_rz` profundidade,
  contada da frente). **Sem alterações no Python.** Os blocos em zonas já iam com as medidas desenhadas.
- **Painel (`app.js`, `recuosZona`).** Secção «Recuos da zona» com 6 campos em 3 pares (Esquerda / Direita, Cima /
  Baixo, Frente / Trás), nota e botão «Repor recuos». Aparece no painel «Zona» (antes de «Dividir esta zona»), no
  painel do módulo metido numa zona (por baixo de «Mover o módulo») e no painel «Grupo de zonas».
- **Limites.** Recuo maior do que a zona: a zona fica a 0 (não se desenha nada lá dentro) e o custeio pode recusar a
  divisão. Ao colar uma zona noutra, valem os recuos da zona copiada (os da zona de destino perdem-se). «Dividir em
  colunas» (1–4) do painel do artigo refaz a raiz e tira os recuos dela.

**2 · Ângulo do divisor onde o Paulo o procurou.** O campo da 12.18b só estava no painel «Grupo de zonas». Agora:
- «Dividir esta zona», com o sentido «═ Horizontal»: campo «Ângulo (°)» (`ui.div.ang`, 0 por defeito); o «Dividir» (e os
  atalhos 1:1, 1:1:1…) põe-no em `node.ang` do grupo criado e o campo volta a 0.
- Painel «Zona», quando a zona pertence a um grupo horizontal: «Ângulo do divisor do grupo (°)», por baixo de
  «Divisor do grupo (tipo)». É o mesmo `node.ang` do painel «Grupo de zonas» (`campoAngulo`, um só código).
- O motor não mudou: valem os limites da 12.18b (só a zona de baixo é cortada).

**3 · «Desenhar» num item sem desenho abre só o volume.** `vincular` (`martelo.js`) deixou de pôr
`estrutura: M.caixa({rod: 0})` (2 laterais, teto, fundo, costas): o artigo nasce com `estrutura: []`, só com as
medidas do item. Apanha os dois caminhos que criam o artigo de um item editável sem desenho: abrir o configurador
com `?item=<id>` (botão «Desenhar» do ecrã «Pedido e materiais») e clicar no separador «sem desenho 3D». **Não
mudou:** itens com desenho gravado, «+ Artigo» e «Desenhar de novo no 3D» (já eram só o volume), modelos da
biblioteca, comando rápido, leitura IA (`novoArtigo` com `pedido`). Commit separado, para se poder reverter sozinho.
Atenção: um item aberto assim e gravado sem lhe pôr peças vai para o custeio sem peças de estrutura.

- **Revisão:** «3D 12.18c» e `BUILD` 20261228-3D12.18c.
- Testes: ensaio do ecrã — bloco «12.18c» dos recuos (painel, direita = divisão virtual `1:50mm`, positivo recusado,
  cima / baixo / frente / trás, árvore do custeio, dividir e juntar, anular, repor, módulo na zona), bloco do ângulo
  (campo só no sentido horizontal, «Dividir» com 15°, campo do grupo no painel da zona, 0 repõe) e o artigo do item
  13 sem peças; `tests/test_configurador_traducao.py::test_recuos_da_zona_vao_como_divisoes_virtuais`.
  **Não visto:** a janela verdadeira do Martelo nem um custeio na base real.
- **Ensaio lento (não é destes blocos):** nesta máquina o ensaio demorou entre 1 min 46 s e 4 min 50 s (limite: 300 s).
  Medido: os blocos «12.18c» gastam meio segundo; o tempo vai-se antes, nos blocos antigos que usam `espera()`
  (temporizador): quando a máquina está mais lenta passam do 1.º minuto e cada um custa 60 s. Por resolver: trocar
  esses `espera()` por `cede()` ou subir o limite.

## 3D 12.18d (Claude, 28-12-2026) — Recuos da zona para fora; mover a guarnição; aba «Enchimento Guarnição[2200]»

**1 · Recuos da zona também para FORA.** `node.rec` passa a aceitar positivos (de −3000 a 3000, o limite de «Mover o
módulo»): negativo recua (igual à 12.18c), positivo faz a zona crescer para fora desse lado. O lado oposto não mexe;
as zonas vizinhas e as peças à volta não são encurtadas (se a zona entrar numa peça, é com o utilizador).
- **Motor (`model.js`, `recuar`).** `v = -rec[k]` sem o `max(0, …)`: o mesmo código encolhe ou aumenta o retângulo. Como
  é no início de `lay`, as peças de dentro, as divisões filhas, o módulo metido na zona, a caixa vermelha e as cotas
  usam a zona crescida. Do lado mexido (para dentro ou para fora) as folgas das portas sobrepostas (`r.o`) ficam a 0.
- **Custeio.** Uma divisão virtual não consegue aumentar, por isso: os negativos continuam a ir como divisões
  `VIRTUAL` (12.18c, sem mudança) e os positivos vão no próprio nó da árvore, em `crescer: {x0, x1, y0, y1, z0, z1}`
  (só os lados com valor, mm). `configurador_zonas.py`: `Zona.crescer`, lido em `zona_de_dict` e aplicado por
  `_crescida()` no início de `percorrer` (aumenta a `Caixa` antes de dividir); valores negativos ou ilegíveis não contam.
  Sem `crescer` o tradutor dá exatamente o mesmo. Blocos e módulos em zonas já iam com as medidas desenhadas.
- **Painel (`app.js`, `recuosZona`).** Os mesmos 6 campos; tooltip e nota novos («negativo recua, positivo aumenta»).
- **Limites.** Não há aviso novo quando a zona crescida entra numa peça vizinha. Com recuo negativo num lado e positivo
  no outro do mesmo eixo, a árvore do custeio leva as duas coisas (faixa virtual + `crescer`).

**2 · Mover a guarnição em «L».** `o.mv = {x, y}` (mm; só as chaves com valor) na peça `guarnicao`: x = esquerda (−) /
direita (+), y = baixo (−) / cima (+). `model.js`: soma-se à origem da frente e da aba (andam juntas); não mexe em
`GC` / `GL`, por isso cortes, orlas, ferragens e custeio ficam iguais. Não está no catálogo (não é parâmetro): é um
campo da peça, como `adj`. `app.js` (`inspectPiece`): secção «Mover a guarnição» por baixo de «Parâmetros», 2 campos
com tooltip, limite ±3000, 0 ou vazio tira. «Afastar do início» continua a existir e é outra coisa (afasta e encurta).
- **Sutado.** A guarnição de cima continua a acompanhar a rampa: movida para baixo fica paralela à rampa, mais abaixo,
  com o mesmo corte. Movida para CIMA volta a encostar à rampa (o motor não deixa passar do contorno). Movida para o
  LADO é recortada pela rampa no sítio novo: aí o corte pode mudar (é o que a peça seria de verdade).

**3 · Aba da guarnição: «Enchimento Guarnição[2200]» por defeito.**
- **Peça nova na Biblioteca:** migração `20261228_127_enchimento_guarnicao_2200.py` (revisão `20261228_127`, depois da
  `20261226_126`). Só INSERT, idempotente: copia a linha de `ENCHIMENTO_GUARNICAO_2000` em `def_pecas` (todas as
  colunas, lidas da base) para `ENCHIMENTO_GUARNICAO_2200` / «Enchimento Guarnição[2200]», com orlas 2-2-0-0, série de
  revisões nova, e copia as linhas dela em `def_peca_operacoes`, `def_peca_componentes` e `def_peca_user_prefs`
  (bibliotecas pessoais onde a [2000] está). Sem a [2000], ou já com a [2200], não faz nada. Não cria tabelas.
  `REVISAO_ESPERADA` (`versoes_postos.py`) subiu para `20261228_127`: até a migração ser aplicada, o login avisa que a
  base ainda não foi atualizada (só aviso).
- **Catálogo (`catalogo_pecas.js`, tipo `guarnicao`).** `params.aba`: opção nova `D` = «Enchimento [2200]», que passa a
  ser o defeito; `aba_cod.D`; a variante [2200] entra em `guarnicao_aba.vm`. ATENÇÃO: este ficheiro é gerado pelo
  simulador (`LE_CLAUDE\…\SIMULADOR_3D\construir_martelo.py`); a mesma alteração tem de ir à fonte, senão perde-se na
  próxima geração.
- **Base sem a peça nova (`martelo.js`, custeio da guarnição).** Se `IDS` não tiver a [2200] e tiver a [2000], a aba vai
  para o custeio como [2000] (como até à 12.18c), com o aviso «…ainda não existe na Biblioteca…: vai como [2000]».
- **Desenhos antigos.** Cada guarnição guarda a aba em `o.p.aba` desde que nasce (`inst` copia os defeitos): as já
  desenhadas ficam em `S` ([2000]) e não mudam de preço. Só as guarnições NOVAS nascem com a [2200] (mais uma orla de
  1,0 mm num comprimento da aba, quando a peça existir na base).

- **Revisão:** «3D 12.18d» e `BUILD` 20261228-3D12.18d.
- **Ensaio:** o limite do `tests/ensaio_configurador_qt.py` subiu de 5 para 15 minutos (com a máquina ocupada passava
  dos 5 e saía com código 2 sem dizer nada).
- Testes: ensaio do ecrã — recuos para fora (direita, cima, baixo, trás, frente, limite, árvore do custeio com
  `crescer`, repor, módulo na zona), «Mover a guarnição» (4 posições, módulo numa zona, sutado, custeio igual) e a aba
  (defeito [2200], base sem a peça = [2000] com aviso, desenho antigo fica [2000]);
  `tests/test_configurador_traducao.py::test_recuos_para_fora_aumentam_a_zona`;
  `tests/test_migracao_enchimento_guarnicao_2200.py` (SQLite). **Não visto:** a janela verdadeira do Martelo, a
  migração numa base MySQL, um custeio na base real.

## 3D 12.18e (Claude, 28-12-2026) — Peça maior do que a placa: aviso e «Dividir»; descrição automática (closet, lavandaria, linhas repetidas)

**1 · Aviso «não cabe na placa».** `Model.check` (`model.js`): para cada peça com corte e material, compara a medida de
corte com a placa do material (`MP[ref].comp` × `MP[ref].larg`, que vêm de `comprimento` / `largura` das
Matérias-Primas em `materias_para_configurador`). Regra em `cabeNaPlaca`: a mesma do plano de corte
(`plano_corte.py`, `rotacao=True`) — a peça pode rodar na placa; **sem** os 3 mm de serra do plano de corte e com 0,5 mm
de tolerância. Material sem as duas medidas: não avisa. As Matérias-Primas não dizem se a placa tem veio, por isso o
aviso não o considera (uma peça que só cabe rodada num material com veio não é avisada).
- Texto: «`<artigo>`: `<peça>` com C × L mm não cabe na placa `<ref>` (C × L mm) — divida a peça: painel da peça ›
  Dividir» (a dica só nas peças que se podem dividir). Nível «aviso»; clicar seleciona a peça (`sel` do aviso).

**2 · «Dividir» a peça.** `o.div = {dir: "v" | "h", expr}` na peça da estrutura; `expr` é a divisão linear das zonas
(`parseDiv`: `1:1:1:1`, `1200mm:1`, `3{1}`…). Vazio ou `1` = peça inteira (apaga `o.div`).
- **Motor (`model.js`, `dividida`, chamada no fim de `piece`).** A placa já calculada é trocada por N pedaços
  encostados, sem folga: `key` = `<id>:dvN`, `name` = «Costas 1/4», caixa e `cut` do pedaço, mesma orla, `dv: {i, n}`.
  As ferragens da peça (`hw`) ficam no 1.º pedaço. «v» = cortes verticais (eixo x; numa lateral, o z); «h» = cortes
  horizontais (eixo y; num teto ou fundo, o z). Da esquerda para a direita / de baixo para cima / de trás para a frente.
  Divisão que não cabe (medidas fixas ≥ a peça, ou pedaço < 1 mm): a peça fica inteira e sai erro de fórmula.
- **Peças que se dividem (`Model.DIVIDE`):** lateral, lateral de acabamento, teto, fundo, costas e painel livre, do
  artigo e dos blocos dentro de zonas. **De fora:** portas e gavetas, prateleiras / divisórias / peças do interior,
  rodapé, rodateto, remates, guarnição, lateral do canto cego, costa do tanque e a gaveta de correr. Módulos da
  Biblioteca de Módulos metidos numa zona (`mmod`) desenham os pedaços mas vão para o custeio como módulo (sem divisão).
- **Custeio (`martelo.js`, `estruturaDe`).** Ramo novo, antes dos outros: peça com pedaços (`p.dv`) vai com uma linha por
  medida (`qt` = pedaços iguais, `comp` / `larg` do pedaço), como já iam as peças recortadas. Ferragens soltas da peça
  contam uma vez (não uma por pedaço). Sem alterações no Python. **Atenção:** numa variante composta (ex.:
  `FUNDO+PES`) a Biblioteca calcula as ferragens por linha: dividida em 4, leva-as 4 vezes — rever o preço.
- **Painel (`app.js`, `inspectPiece`).** Secção «Dividir», logo por baixo de «Medida de corte»: «Sentido» (‖ Vertical /
  ═ Horizontal), «Divisão linear» (texto) e atalhos `1`, `1:1`, `1:1:1`, `1:1:1:1`; por baixo, a lista dos pedaços.
  Expressão que não se lê: aviso rápido e nada muda.
- **Sutado / divisor em ângulo:** os pedaços entram no recorte como peças normais, mas não foi ensaiado.

**3 · Descrição automática do item (`martelo.js`, `descricaoAuto`).**
- **a) «CLOSET SEM PORTAS»:** artigo sem portas nem gavetas exteriores cujo nome é só um código (`RP_01`, `R2`,
  «Artigo novo»: `^[A-Z]{1,4}_?\d+$`). Antes o título era o próprio código. Um nome que diz o que é («Estante»,
  «Caixa») continua a ser o título; com portas não muda; `m.tit` manda sempre.
- **b) Lavandaria (commit próprio, fácil de reverter):** título «LAVANDARIA» quando o artigo, ou um módulo dentro dele,
  é de lavandaria (`a.lavandaria`, `a.maquina`, nome começado por «Lavandaria» ou código `LAV_nn`) e não tem título
  próprio (`m.tit`); a coluna de canto continua «COLUNA DE CANTO…». `proximoNome(prefixo = "RP")` aceita «LAV»;
  `insertModule` (`app.js`) dá `LAV_01`, `LAV_02`… aos módulos de lavandaria inseridos como artigo (antes ficavam com
  o nome do modelo, ex.: «Lavandaria · inferior 1 porta»); duplicar um `LAV_nn` dá o `LAV` seguinte. A máquina de lavar
  (só desenho) não muda de nome. «+ Artigo» continua a dar `RP_nn` (não sabe o que o artigo vai ser).
- **c) Linhas iguais uma só vez:** `[...new Set(linhas)]` (um rodapé / rodateto por módulo em zonas dava N linhas
  iguais). Na descrição mexida à mão (`descricaoMista`) as linhas automáticas repetidas também saem; as escritas pelo
  utilizador não se tocam.

- **Revisão:** «3D 12.18e» e `BUILD` 20261228-3D12.18e. Sem migrações.
- Testes: ensaio do ecrã — bloco «12.18e» da placa (sem medidas não avisa; aviso com medidas e dica; clicar no aviso;
  vertical `1:1:1:1`; `1000mm:1`; horizontal; expressão ilegível; repor = retrato inicial; teto, fundo, lateral,
  lateral de acabamento e peças de um bloco numa zona) e bloco da descrição (closet, com portas, só gavetas, título
  próprio, lavandaria, códigos `LAV_nn`, linhas repetidas, descrição à mão). **Não visto:** a janela verdadeira do
  Martelo, o orçamento 261292 e um custeio na base real.

## 3D 12.18f (Claude, 28-12-2026) — «Dividir» no rodapé e no rodateto; «Desbloquear para corrigir» numa versão enviada

- **Dividir.** `DIVIDE` (`model.js`) passa a incluir `rodape` e `rodateto` (placa). O aviso «não cabe na placa» destas
  peças já traz a dica, e o painel da peça mostra a secção «Dividir». Custeio: o ramo dos pedaços (`estruturaDe`) vem
  antes do ramo do rodapé / rodateto, por isso vai uma linha por medida com a quantidade. O rodapé PVC não muda.
  Não ensaiado: rodateto dividido num artigo sutado (um rodateto por troço da rampa).
- **Desbloquear.** Pedido do Paulo: corrigir um orçamento já enviado sem criar a versão 02. `DESBLOQUEADAS` (conjunto de
  ids de versão, em `orcamento_passos_service.py`) faz o `bloqueio_3d` devolver vazio. A ação `cfg_desbloquear` da janela
  junta a versão; o `done` da janela tira-a. Vale só neste Martelo e enquanto o configurador dessa versão está aberto; o
  estado do orçamento não muda e o que foi enviado continua no arquivo de envios. Fica registo no diário (aviso).
  No ecrã: botão «🔓 Desbloquear para corrigir» ao lado de «🔒 Versão bloqueada», com confirmação; a marca de cima passa
  a «🔓 Desbloqueada para corrigir». Só quem criou o orçamento (`Orcamento.created_by_id`) o pode desbloquear (decisão do Paulo, 28-12);
  outro utilizador recebe a mensagem «Só <nome>, que criou este orçamento, o pode desbloquear.». Orçamento antigo sem
  dono registado: qualquer um.
- Testes: `test_estado_bloqueia_3d_mesmo_apos_abrir` (desbloquear, gravar deixa de ser travado pelo bloqueio, voltar a
  bloquear); ensaio: rodapé dividido 1:1:1 e botão de desbloquear visível com a versão bloqueada.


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


## 3D 12.19b — sistema de correr à vista no 3D (29-12-2026)

Registo feito na 12.19c (a 12.19b ficou sem secção). Só desenho, o custeio não mudou: 2 calhas em cima e 2 em baixo e 4 amortecedores
como peças sem corte (`role: "estrutura"`, `kind: "rail"` / `"barra_escura"`), postas na folga de 6 mm por cima e por baixo das portas;
carros e puxador (de embutir ou calha Wave / Style) desenhados com a porta em `view3d.js`; a porta leva `door.n` e `door.pux`.

## 3D 12.19c — aro das portas de correr e carros fora da face da porta (29-12-2026)

Feito na conversa «portas de correr no configurador», no `main` da pasta principal. Base: secção 8-A do estudo
`LE_CLAUDE\...\SIMULADOR_3D\PORTAS_CORRER_IMOS_LE2_20261229_v2.md` (artigos `RP_CORRER_01` / `RP_CORRER_02`).

O que mudou:

- **Parâmetro novo `aro` na peça `portas_correr`** (`N` por defeito, `S` = com aro). Os desenhos antigos não mudam.
- **Com aro (`model.js`, `aroC`):**
  - o caixote encolhe `ga` = 20 mm de cada lado (`bx0` / `bx1`); **LI = L − 40**;
  - o rodapé e o rodateto «à frente» do artigo passam para a frente do volume (`m.d`, antes `CD`) e vão de guarnição a guarnição;
  - as portas correm à frente do caixote, entre as guarnições, do rodapé ao rodateto (`rc`); **HI = H − rodapé − rodateto**.
    Com rodapé 118 e rodateto 50 dá as medidas do imos (L 1970, H 2456 → portas 975 × 2276);
  - peças novas, de corte: `:gvE` / `:gvD` = guarnição vertical (H × `gp` 160, tipo `guarnicao`) e `:enB` / `:enC` = enchimento de
    baixo e de cima, onde entram as calhas (tipo `guarnicao_aba`, orla 0000). O de cima tem `ench` 160 de fundo e fica por cima do
    caixote, atrás do rodateto; o de baixo fica à frente do caixote, atrás do rodapé (fundo = zona das portas − espessura do rodapé).
- **Custeio (`martelo.js`, ramo `portas_correr`):** cada guarnição vertical vai como `GUARNICAO_PRODUZIDA_2222` e cada enchimento
  como `ENCHIMENTO_GUARNICAO_0000`, com a medida desenhada. O rodapé e o rodateto continuam a ser as peças do artigo.
- **Painel (`app.js`):** ao escolher «Com aro», o rodapé à frente de 75 passa a 118 e, se não houver rodateto, junta-se um de 50.
  Mudam-se depois nas peças, como sempre.
- **Carros (`view3d.js`):** deixaram de sair para a frente da porta; ficam na folga por cima e por baixo.
- Ensaio desligado (Martelo instalado): o parâmetro `aro` também sai do menu.

Suposições, por confirmar com o Paulo no CAD: a posição exata dos enchimentos e do rodapé (o estudo não a leu); o fundo do enchimento
de baixo (no imos 80, aqui o que sobra à frente do caixote); a orla das guarnições verticais (no imos 2020, aqui a variante
«Guarnição Produzida [2222]», a única que existe); o material do rodapé segue a regra normal do rodapé (corpo), as guarnições
verticais seguem as frentes.

Fora desta ronda: calhas U do painel de 16, peça de esticador, puxador de embutir (falta a matéria-prima), espessura e puxador porta a
porta, modelo pronto na Biblioteca, sistemas Canal e Monocarril.

Testes: `tests/ensaio_configurador_qt.py` («OK»), bloco «Portas de correr FLOW 2», caso «Aro».


## 3D 12.19d — reparos do teste do Paulo à 12.19c (29-12-2026)

O Paulo testou a 12.19c no 261290_01 e pediu quatro coisas.

- **Peças do aro (decisão do Paulo, substitui as suposições da 12.19c):** na vertical `REMATE_VERTICAL_2222` (antes
  `GUARNICAO_PRODUZIDA_2222`); enchimentos de cima e de baixo `ENCHIMENTO_GUARNICAO_2200` (antes `_0000`); rodapé `RODAPE_2222` e
  rodateto `RODATETO_2222`. As duas primeiras estão no `model.js` (peças `:gvE` / `:gvD` / `:enB` / `:enC`) e no ramo
  `portas_correr` do `martelo.js`. O rodapé e o rodateto são peças do artigo: é o `app.js` que lhes aplica a variante [2222]
  (`vmApply`) no momento em que se escolhe «Com aro». Num desenho que já tinha o aro ligado é preciso voltar a escolher «Com aro»
  (ou mudar a variante à mão).
- **Operação de montagem:** regra nova `operacoes_regra.porta_correr` no `catalogo_pecas.js` = «MONTAGEM PORTA CORRER», máquina
  MANUAL, **30 min por porta** (corte dos perfis de alumínio + montagem do sistema na porta). Entra no ramo `portas_correr`
  (`opera(...)`), com ou sem aro, e respeita a caixa «montagem automática» do artigo (`ops_auto`), como as gavetas. O Paulo ainda
  valida o tempo.
- **Esticadores no custeio:** 2 por porta quando o puxador não é a calha Wave / Style. Vão como **ferragem solta** se as
  Matérias-Primas tiverem um esticador: o que tiver «7089662» na descrição, ou o único com «ESTICADOR» na descrição. Sem nenhum,
  ou com vários sem o 7089662, fica o aviso «faltam N esticadores» e nada entra (não se escolhe preço às cegas).
- **3D por dentro (`view3d.js`):** cada porta de correr mostra na face de trás o corpo dos 4 rodízios (blocos escuros nos cantos) e,
  sem calha puxador, 2 esticadores (barras verticais a 1/4 e 3/4 da largura). É só desenho.

Por confirmar: a referência certa do esticador nas Matérias-Primas (no imos é o Emuca 7089662, Ref PHC FF00741); o tempo de 30 min.

Fora desta ronda, como antes: calhas U do painel de 16, puxador de embutir (falta a matéria-prima), espessura e puxador porta a
porta, modelo pronto na Biblioteca, sistemas Canal e Monocarril.

Testes: `tests/ensaio_configurador_qt.py` («OK»; casos novos: operação de montagem, esticadores com matéria-prima) e a bateria
completa (7040 testes). A troca de variante do rodapé e do rodateto no painel não tem ensaio automático.


## 3D 12.19e — quantidades do sistema de correr, aro com guarnição «L», ValueSet e seletor (31-12-2026)

Pedidos do Paulo ao retomar as portas de correr (orçamento de teste 261290_01: FLOW 2, puxador WAVE anodizado mate).

- **Rodízios (ramo `portas_correr` do `martelo.js`):** a quantidade sai da descrição da matéria-prima da linha do ValueSet.
  Conjunto / jogo (`CONJ`, `JOGO`, `KIT` ou `SUP/INF` na descrição: FER0197 FLOW 2, FER0055 e FER0192 «CONJ ESQ/DIR», FER0129
  Klein) = 1 por porta; rodízio avulso (FER0056 de baixo, FER0057 de cima) = 2 por porta. Se a linha de cima e a de baixo têm a
  mesma referência, conta-se uma vez só (como antes).
- **Amortecedores:** 1 conjunto esq/dir por porta (antes 4 por roupeiro). Se o rodízio de cima já é o conjunto com amortecedor
  (mesma referência, ou «AMORTECEDOR» na descrição), a linha do amortecedor não sai. Com 2 portas dá o mesmo que «1 conjunto
  por calha de cima»; com 3 ou mais portas em 2 calhas fica por confirmar com o Paulo qual das duas regras vale.
  `SISTEMAS_CORRER.F2.amortecedores` (4) passou a servir só o desenho.
- **Aro com guarnição «L» (parâmetro `aro` = `G`, opção nova no painel):** como o aro `S`, mas a peça da frente em cima e em
  baixo é a «Guarnição Produzida [2222]» de 70 mm e a aba do «L» é o enchimento [2200] onde entram as calhas. Não há peça nova:
  o rodapé e o rodateto da frente continuam a ser as peças do artigo (dão a altura às portas) e ganharam no catálogo a variante
  `GUARNICAO_PRODUZIDA_2222`, que o `app.js` aplica ao escolher a opção (rodapé de 75 ou 118 passa a 70; rodateto novo de 70).
  No `model.js`, `aroC` vale para `S` e `G`. A variante foi escrita à mão no `catalogo_pecas.js` dos assets: se o catálogo for
  regenerado pela Biblioteca (`aplicar_variantes_martelo.py`), é preciso repô-la.
- **Perfis à unidade ou ao metro:** nada mudou no código; a função `barra()` já escolhe, na família da prioridade 1, a barra mais
  curta que serve (ex.: WAVE de 2,35 m para uma porta de 2248) e, ao metro, manda o comprimento.
- **Modelos ValueSet (fora do configurador):** ao abrir um modelo, as descrições copiadas das Matérias-Primas são alinhadas
  (`DefValuesetModeloLinhaService.alinhar_descricoes_com_materias_primas`): muda a `descricao_materia_prima`; o nome da opção e a
  descrição no orçamento só mudam se ainda eram a cópia antiga; linhas «editado localmente» não se tocam. Os preços continuam
  a não mudar sozinhos («Verificar preços…»). Os ValueSet dos itens de orçamentos não são tocados.
- **Seletor de matérias-primas (`materia_prima_picker_dialog.py`):** ordena ao clicar no título da coluna; preços e medidas
  ordenam pelo número; a escolha segue a linha depois de ordenada.
- **Matérias-Primas (base real, pedido do Paulo):** criados FER0206 a FER0209, puxadores de embutir Viefe (CUBIC 160, TAP Ø40,
  TAP Ø60, CLOS 160, preto mate), marcados «POR VALIDAR» nas Observações. Usam-se nas portas de correr com «Puxador de embutir».

**Verificação:** ensaio do ecrã «OK» (casos novos: rodízio avulso a 2 por porta, conjunto com amortecedor sem linha de
amortecedor, aro com guarnição «L» escolhido no painel); testes novos do serviço e do seletor; simulação fora do ecrã do
roupeiro 2400 × 1800 × 600 com as referências reais do 261290_01.

**Não verificado:** a janela do Martelo; o preço num orçamento real; 3 ou mais portas com a regra dos amortecedores; se a
operação de corte de alumínio que o Paulo pôs no ValueSet repete parte dos 30 min de «MONTAGEM PORTA CORRER».

## 3D 12.19f — portas de correr: ferragens editáveis no painel, esticadores, calha U e puxador de embutir (31-12-2026)

Pedidos do Paulo depois de validar as Matérias-Primas e o modelo `1_ROUP_STD` (orçamento de teste 261290_01).

- **Ferragens da porta de correr no painel («Ferragens (pela regra, editáveis)»):** a peça `portas_correr` do catálogo passou a
  ter `ferragens` «por conjunto»: `puxador` (de embutir), `calha_puxador` (Wave / Style), `esticador`, `calha_u_sup` e
  `calha_u_inf`. Cada uma tem `se` (só entra com certa opção da peça) e o painel só mostra as que entram. Em cada linha
  escolhe-se a referência (prioridades da linha do ValueSet ou qualquer matéria-prima), a quantidade e «incluir». O custeio
  (`martelo.js`, ramo `portas_correr`) lê estas ferragens do desenho (`hwc`), já com o que se mudou no painel. Calhas de cima e de
  baixo, rodízios e amortecedores continuam a ser contados só no `martelo.js`, pelas linhas `SISTEMA_CORRER_*`.
- **Campos novos nas regras do catálogo (`ferragens()` do `model.js`):** `vs` começado por `@` = chave do ValueSet do Martelo
  (ex.: `@SISTEMA_CORRER_PUXADOR`), lida primeiro no item e depois no orçamento; `filtro` = expressão sobre a descrição da
  matéria-prima que escolhe, dentro das prioridades dessa linha, a 1.ª que serve (`!` à frente = a 1.ª que não serve); `senao` =
  linha simples a usar se nenhuma servir. A linha `SISTEMA_CORRER_PUXADOR` mistura calhas puxador e puxadores de embutir (o
  Paulo pôs lá o Viefe TAP Ø60): o puxador de embutir fica com o 1.º «PUXADOR…» (senão o `FERRAGEM_PUXADOR`) e a calha puxador
  com o 1.º que não é «PUXADOR…».
- **Puxador de embutir:** vai para o custeio como a peça `PUXADOR` com a troca `FERRAGEM_PUXADOR` = a referência do desenho.
  No 3D, descrição com `TAP`, `REDOND` ou `Ø` = disco com o diâmetro da matéria-prima (`comprimento`); os outros (CUBIC, CLOS) =
  retângulo ao alto (`door.puxR`, `door.puxD`).
- **Calha puxador:** sem escolha à mão, continua a regra da barra mais curta que serve, na família da prioridade 1; com
  referência escolhida no painel, vai essa (`linha(..., forcada)`).
- **Esticadores (parâmetro `est`: `A` pela regra, `S` com, `N` sem):** pela regra entram sem calha puxador e não entram com
  ela. Quantidade e medida pela regra da ligação `ESTICADOR_PORTA` do imos: 1 por porta até 600 mm de largura, 2 acima disso;
  porta de 2390 mm ou mais = FER0211 (EVEN 2290), abaixo disso = FER0210 (EVEN 1970). As referências estão escritas no catálogo
  (`escolha`). Vão como ferragem solta. Avisos: referência que não existe nas Matérias-Primas; porta mais baixa do que o
  esticador + 100 mm. No 3D: 1 ao centro ou 2 a 200 mm de cada lado, com o comprimento da matéria-prima (`door.est`, `door.estL`).
- **Calha U de reforço (parâmetro `cu`: `A` pela regra, `N` sem, `C` em cima, `B` em baixo, `CB` cima e baixo):** pela regra
  entra em baixo quando o rodízio de baixo é o FER0056 e em cima quando o de cima é o FER0055
  (`SISTEMAS_CORRER.F2.cuInf` / `cuSup`). Vai como a peça `CALHA_PORTA_CORRER_U` (linha `SISTEMA_CORRER_CALHA_U`), ao metro:
  quantidade = n.º de portas, comprimento = largura da porta. No 3D: perfil no topo de cima e / ou de baixo da porta.
- **Amortecedores:** FLOW 2 (descrição com «FLOW») = 1 conjunto por calha de cima (2), seja qual for o n.º de portas; os outros =
  1 conjunto por porta. Com o rodízio de cima que já traz o amortecedor (FER0055), a linha não sai.
- **«MONTAGEM PORTA CORRER» (30 min por porta):** é só a montagem; o corte dos perfis de alumínio está nas operações que o
  Paulo pôs nas linhas do ValueSet.
- **Matérias-Primas (base real, por validar):** FER0210 «ESTICADOR P/ PORTA ROUPEIRO EVEN 1970 MM» (Emuca 7089662, PHC FF00741)
  e FER0211 «… EVEN 2290 MM» (Emuca 7089762, PHC FF00997); preço de tabela = última compra do PHC, margem e desperdício como
  as outras ferragens Emuca de correr.
- **Por saber:** o item RP_01 do 261290_01 tem ValueSet próprio, copiado antes das correções (17 linhas de correr contra 27 do
  orçamento; a calha de baixo P5 é a FER0042, agora inativa). O custeio das calhas, rodízios e amortecedores lê o ValueSet do
  orçamento; o puxador e a calha U leem primeiro o do item.
- **Repor se o catálogo for regenerado:** os parâmetros `est` e `cu`, as 5 `ferragens` da peça `portas_correr` e a variante
  «Guarnição Produzida[2222]» do rodapé e do rodateto foram escritos à mão no `catalogo_pecas.js`.

**Verificado:** ensaio do ecrã («OK»), com casos novos (esticadores 1 / 2 por porta, «sem» e «com» à mão, amortecedor FLOW 2,
puxador TAP redondo e CUBIC retangular, painel só com as ferragens que entram, calha U pela regra e à mão); bateria completa;
simulação fora do ecrã com as referências reais.

**Não verificado:** a janela do Martelo; o preço num orçamento real; a troca da referência e da quantidade feita à mão no
painel (só a referência do puxador tem ensaio); 3 ou mais portas com calha U.

## 3D 12.19g (31-12-2026, Claude): material por defeito das portas de correr

- **Pedido do Paulo:** o material por defeito das portas de correr é a linha «Material Portas Correr»
  (`MATERIAL_PORTAS_CORRER`) do ValueSet, e não a das portas de abrir.
- `catalogo_pecas.js`: `portas_correr` ganhou `"chave_material": "MATERIAL_PORTAS_CORRER"` (escrito à mão; repor se o
  catálogo for regenerado).
- `model.js`, `matPadrao`: um tipo com `chave_material` usa essa linha quando o ValueSet (item, depois orçamento) a tem
  com uma matéria-prima válida; sem ela fica como antes (linha das frentes). A espessura da porta (`ESPf`), de que
  dependem a profundidade do interior e o aviso da calha Wave / Style, passou a vir do material da própria porta.
- `martelo.js`, `trocasDe`: a peça `PORTA_SIMPLES` da Biblioteca lê `MATERIAL_PORTAS`, por isso a porta de correr vai
  para o custeio com a troca `*MATERIAL`.
- Ensaio: caso novo «porta de correr no Material Portas Correr (16 mm), também no custeio».
- **261290_01 montado por script** (`LE_CLAUDE\…\SIMULADOR_3D\TESTES\MONTAR_261290_20261231_v1.py`, modos `ensaio`,
  `gravar`, `verificar`): 6 artigos no rascunho 3D, ligados aos itens RP_01 a RP_05 (o RP_03, em L, são dois artigos:
  RP_03 e RP_03B). Estrutura de um roupeiro de correr largo: no artigo de fora ficam só as portas de correr (aro «G»),
  o rodapé e o rodateto (Guarnição Produzida [2222] de 70); lá dentro, um caixote sem portas por coluna, em zonas
  virtuais, com o fundo descido 100 mm (`desl: -100`) para assentar na base. Rodapé e rodateto com mais de 2800 mm
  levam `div` (`1:1`).
- **Por fazer:** os enchimentos das calhas com mais de 2800 mm só dão aviso (não têm «Dividir»); o canto do «L».

## 3D 12.19h (31-12-2026, Claude): reparos do teste do 261290_01

- **Calhas fora do sítio no 3D:** as calhas e os amortecedores eram desenhados sem a posição do artigo (`X`, `Y0`,
  `Z0`), por isso só ficavam certos com o artigo em x = 0 e no chão. Corrigido em `model.js` (função `fer`).
- **Calha maior do que todas as barras:** o custeio escolhe a barra mais curta que dá o menor número de barras
  (4460 mm com barras de 2,35 m e 3,90 m: 2 de 2,35 m por calha, ou seja 4 + 4). `martelo.js`, função `barra`.
- **Bloco de gavetas num roupeiro de correr:** o recuo da frente (`75mm:1` em profundidade) passa a `0:1`, porque o
  caixote já está recuado das portas. `Model.regraCorrer(P)` corre ao abrir o desenho (`migrate`) e em cada alteração
  (`change`); marca o bloco com `recCorrer` e não volta a mexer-lhe, para o utilizador poder escrever outro valor.
- **Page Up / Page Down:** sobem e descem a coluna lateral onde o rato está (ou a da direita). `app.js`.
- **Regras confirmadas pelo Paulo no 261290_01:** todos os lados entre paredes, sem lateral de acabamento; nas
  verticais só o remate vertical de 160; em cima e em baixo guarnição produzida «L»; «bloco» no desenho do cliente
  quer dizer bloco de gavetas (não é uma medida).

## 3D 12.19i (31-12-2026, Claude): bloco a 30 mm e 2 calhas puxador por porta

- **Bloco de gavetas num roupeiro de correr:** o recuo da frente passa a `30mm:1` (era `0:1` na 12.19h). Mesma função
  `Model.regraCorrer`; os blocos já marcados com `recCorrer` não mudam.
- **Calha puxador Wave / Style:** 2 por porta, uma em cada vertical (`qtd: "N*2"` na ferragem `calha_puxador` do
  `catalogo_pecas.js`, escrito à mão; o 3D desenha as duas). O puxador de embutir continua a 1 por porta.
- **Custeio protegido (explicação, sem alteração de código):** um item cujas linhas foram mudadas à mão no custeio
  fica «Protegido»: o configurador não o regrava. Revê-se em «Rever custeio protegido» › «Pré-visualizar atualização
  seletiva», linha a linha; as linhas manuais ficam.

## 3D 12.19j (31-12-2026, Claude): refazer custeio pelo desenho, contas nas medidas

- **«Refazer custeio pelo desenho»** (pedido do Paulo): botão no diálogo «Rever custeio protegido», só em itens
  protegidos de versões por enviar. Simula, mostra preço antigo → novo e pede confirmação; depois chama `cfg_atualizar`
  com `substituir: true`. No serviço (`ConfiguradorService.atualizar(..., substituir=True)`) saltam-se as duas
  recusas `ItemAlteradoNoCusteio`; o resto das verificações fica (revisão, preço previsto, composição, LED). As linhas
  saem todas, manuais incluídas, pelo `_Refazer` que já existia. Fica no histórico como «Custeio substituído pelo desenho».
- **Contas em Altura A / Largura L / Profund. P do artigo:** `medida()` em `app.js`. A conta fica em `m.fx = {h, w, d}`
  (texto); `m.h / m.w / m.d` levam o resultado e é isso que tudo o resto usa. Se a medida mudar por outro caminho, a
  conta apaga-se sozinha. Sem variáveis: só números e `+ - * / ( )` (`Formulas.tryEval`).
- **Largura no painel:** o limite de `setWidth` passou de 3500 para 6000 mm (já havia roupeiros de correr com 4690).
- **Portas de correr abertas:** a última porta de um número ímpar de portas abria para fora do roupeiro; agora abre
  para dentro (`view3d.js`, `tick`).
- **Enchimentos das calhas maiores do que a placa:** partem-se sozinhos em pedaços iguais (2, ou mais se for preciso),
  sem o utilizador fazer nada (`partir` no ramo do aro, `model.js`; chaves `:enB:dv0`…). Cada pedaço é uma linha de
  custeio (`martelo.js`). O rodapé e o rodateto continuam a dividir-se pelo «Dividir» da peça.
- **Erro «A ordem ou a identidade das peças mudou. Custeio mantido.»:** não é avaria. É a atualização seletiva a
  recusar um desenho que já não tem as mesmas peças do custeio gravado; nesses casos usa-se o botão novo.

## 31-12-2026 — Portas de correr ligadas também no instalador

Decisão do Paulo: `ensaios_configurador()` devolve sempre `portas_correr: True`. Onde este guia diz que as portas de
correr «continuam desligadas no Martelo instalado», isso deixou de valer a partir da versão a seguir à 1.0.44. O ramo
`correrNoCusteio === false` do `martelo.js` fica no código (e no ensaio do ecrã), mas já ninguém o liga.

## 3D 12.19k (31-12-2026, Claude): calha puxador Wave / Style leva sempre a calha U

Reparo do Paulo, já com a 1.0.45 instalada: porta de correr com puxador vertical Wave / Style e «Calha U na porta» em
«Pela regra» não levava calha U para o custeio.

- **Causa:** a regra da calha U só olhava para os rodízios (`CUS` / `CUI`: FER0055 em cima, FER0056 em baixo). Com os
  rodízios FLOW 2 (FER0197) dava zero, com ou sem calha puxador. Não se perdia nada no caminho para o custeio: a regra
  é que não gerava a ferragem.
- **Regra nova (palavras do Paulo):** «sempre que leva puxador vertical WAVE/STYLE a regra é levar calha sup & inf U».
  No `catalogo_pecas.js`, peça `portas_correr`: `calha_u_sup` = `CU_C or CU_CB or (CU_A and (CUS or PUX_C))` e o mesmo
  na `calha_u_inf` com `CUI`. O resto fica igual: ao metro, a largura da porta, uma em cima e outra em baixo por porta;
  «Sem», «Em cima», «Em baixo» e «Cima e baixo» continuam a mandar sobre a regra.
- **Itens já gravados** com Wave / Style e «Pela regra»: o desenho não muda, mas o preço sobe quando se voltar a
  calcular («Atualizar todos» pede confirmação, como em qualquer mudança de regra).
- A mesma alteração foi feita em `SIMULADOR_3D\src\catalogo_pecas.json` e a marca em `src\martelo.js`.
- Ensaio: `tests/ensaio_configurador_qt.py`, bloco «12.19k».
