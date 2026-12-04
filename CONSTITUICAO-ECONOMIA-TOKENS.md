# Constituição de Economia de Tokens — v1.1

> Norma para qualquer agente de IA (Claude Code, Codex, Gemini CLI, Grok, Cursor ou outro) que trabalhe num projeto de software.
> Irmã do **Padrão de Engenharia Universal**, que continua valendo inteiro. Esta norma não repete aquela: só trata de **qual modelo faz cada tarefa** e de **como gastar menos tokens sem perder qualidade**.
>
> Regras com ID estável. `[M]` = verificada por máquina (`audit.py`). `[J]` = verificada por julgamento no checkpoint.
> Nomes de modelo **não aparecem aqui**: moram só em [`niveis.json`](niveis.json). Trocar de modelo nunca exige reescrever regra.

---

## 1. Princípio

**Cada tarefa vai para o modelo mais barato que dá conta dela.** Na dúvida, começa pelo mais barato e sobe se o resultado vier fraco. Economia nunca vale mais que correção: o barato que erra e obriga a refazer saiu caro.

## 2. Os quatro níveis (MOD)

| Nível | Nome | Para quê |
|---|---|---|
| **N1** | Econômico | pesquisa na web, leitura de página e documentação, busca no código, resumos, conferências simples, triagem e classificação |
| **N2** | Mecânico | trabalho bem especificado: tela a partir de padrão pronto, testes, traduções, documentação, consertos pequenos, revisão de padrão e de fase |
| **N3** | Construtor | construção de fase ou módulo novo, consertos com várias partes, refatoração que cruza arquivos |
| **N4** | Máximo | só o que exige o mais forte: desenho de dados, isolamento entre clientes (tenants), autenticação, permissão, pagamento, dado sensível, auditoria e correção de segurança |

- **MOD-TIER-01 [J]** Toda tarefa é classificada num nível antes de começar. O agente escolhe o nível pela tabela acima, não pelo hábito.
- **MOD-TIER-02 [M]** O mapa nível → modelo de cada ferramenta existe num único arquivo (`niveis.json`). Adaptadores, agentes e perfis são **gerados** dele (`gerar.py`); editar um adaptador à mão é deriva e o `audit.py` reprova.
- **MOD-FLOOR-01 [M]** **Piso de segurança:** tarefa que toque desenho de dados, isolamento entre clientes, autenticação, permissão, pagamento, dado sensível ou segurança roda **sempre em N4**. Nenhuma configuração local, pressa ou orçamento rebaixa esse piso. O agente de segurança gerado tem que apontar para o modelo N4.
- **MOD-FLOOR-02 [J]** Tarefa mista (ex.: tela nova que também mexe em permissão) é dividida: a parte sensível vai para N4, o resto para o nível dela. Se não der para dividir, sobe tudo para N4.

## 3. Declaração (MOD-DECLARE)

- **MOD-DECLARE-01 [M]** Todo agente/subagente declara o modelo e o nível que usa. No arquivo de definição (quando a ferramenta permite) e na primeira linha do relatório que devolve: `Modelo: <id> (N2 · mecânico)`.
- **MOD-DECLARE-02 [J]** Ao delegar, o agente principal informa ao humano qual modelo cada subagente usa.
- **MOD-DECLARE-03 [M]** Ferramenta que não permite modelo por subagente **diz isso no próprio adaptador** e aplica a regra por sessão (abrir a sessão já no modelo do nível da tarefa). Nunca fingir suporte.

## 4. Subir e descer (MOD-ESCALATE)

- **MOD-ESCALATE-01 [J]** **Sobe um nível** quando: (a) duas tentativas no nível atual falharam na verificação (teste, build, revisão), ou (b) o resultado veio raso, inventado ou fora do pedido. Não insiste três vezes no barato.
- **MOD-ESCALATE-02 [J]** A subida é registrada no relatório (`subiu N2→N3: 2 falhas no teste X`). Subida que se repete no mesmo tipo de tarefa vira ajuste da tabela no próximo checkpoint.
- **MOD-ESCALATE-03 [J]** **Desce** quando o trabalho virou mecânico (ex.: o N3 desenhou o módulo; as telas que seguem o padrão vão para N2).

## 5. Contexto enxuto (TOK)

O maior gasto de tokens não é a resposta: é o contexto relido a cada mensagem.

- **TOK-CTX-01 [J]** Uma sessão por tarefa. Ao trocar de assunto, limpar o contexto (`/clear` ou sessão nova). Antes de limpar, o estado vai para o repositório (`ESTADO.md` do Padrão Universal), nunca fica só no chat.
- **TOK-CTX-02 [M]** Arquivo de memória do projeto (CLAUDE.md, AGENTS.md, GEMINI.md) **com até 200 linhas**. Instrução de fluxo específico vai para skill/arquivo carregado sob demanda.
- **TOK-CTX-03 [J]** Compactar com foco quando a sessão ficar longa (`/compact <o que manter>`), em vez de deixar a ferramenta compactar às cegas.
- **TOK-CTX-04 [J]** Exploração ampla (varrer muitos arquivos, ler logs, procurar documentação) vai para **subagente N1**: o resultado volta resumido e o contexto principal fica limpo.
- **TOK-CTX-05 [J]** Servidores MCP e plugins sem uso no projeto ficam desligados. Preferir a CLI da ferramenta (`gh`, `git`) quando ela resolve.

## 6. Leitura e escrita econômicas (TOK-IO)

- **TOK-IO-01 [J]** Buscar antes de ler: `grep`/glob para achar o ponto, depois ler só o trecho. Arquivo grande nunca é lido inteiro sem motivo.
- **TOK-IO-02 [J]** Não reler arquivo que já está no contexto e não mudou.
- **TOK-IO-03 [J]** Editar por trecho (substituição pontual), nunca reescrever arquivo inteiro para mudar poucas linhas.
- **TOK-IO-04 [J]** Saída volumosa (testes, build, logs) entra no contexto **filtrada**: só falhas e as últimas linhas. Ferramentas: o rtk (§12) compacta a saída de comandos comuns; a guarda de saída ([`ferramentas/saida.py`](ferramentas/saida.py)) guarda log grande no disco e devolve só falhas e o fim, com busca depois.
- **TOK-IO-05 [J]** Pedido específico: arquivo, função e critério de pronto. Pedido vago faz o agente varrer o repositório inteiro.

## 7. Raciocínio e saída (TOK-EFFORT)

- **TOK-EFFORT-01 [J]** O esforço de raciocínio acompanha o nível: N1 baixo, N2 baixo/médio, N3 médio/alto, N4 alto. O valor de cada ferramenta está em `niveis.json`.
- **TOK-EFFORT-02 [J]** Tamanho da resposta é pedido no prompt (ex.: "até 200 palavras"). Esforço baixo não garante resposta curta.
- **TOK-EFFORT-03 [J]** Trocar modelo ou esforço no meio de uma sessão longa quebra o cache. Preferir decidir no início ou delegar a subagente.

## 8. Cache e lote (TOK-CACHE)

- **TOK-CACHE-01 [J]** Em sistema que chama API de IA: a parte fixa do prompt (instruções, ferramentas, documentos) vem **primeiro e não muda**; o variável vem por último. Qualquer mudança no início invalida o cache de tudo que vem depois.
- **TOK-CACHE-02 [J]** Não editar mensagens antigas da conversa: anexar. Editar no meio quebra o cache.
- **TOK-CACHE-03 [J]** Trabalho que não precisa de resposta imediata (classificar lote, gerar resumos em massa, avaliações) vai pela **API em lote** do fornecedor, que custa menos.

## 9. Verificação barata (TOK-VERIFY)

- **TOK-VERIFY-01 [J]** Toda tarefa delegada leva o critério de verificação (comando de teste, saída esperada). Sem critério, o agente entra em ciclo de tentativa e erro, que é o maior desperdício.
- **TOK-VERIFY-02 [J]** Planejar antes de codar em tarefa N3/N4 (modo plano). Corrigir rumo no plano custa uma fração de corrigir no código.
- **TOK-VERIFY-03 [J]** Caminho errado é cortado cedo (interromper, voltar ao ponto de restauração), não remendado por cima.

## 10. Medição (MED)

- **MED-LOG-01 [M]** Todo projeto sob esta norma tem `docs/USO-DE-MODELOS.md`, com uma linha por tarefa relevante: data, tarefa, nível, modelo, subiu?, retrabalho?. É o que permite saber se a tabela está certa.
- **MED-REVIEW-01 [J]** Uma vez por mês: olhar o consumo da ferramenta (`/usage`, `/cost`, painel do fornecedor) e o registro. Ajustar `niveis.json` com base no que subiu e no que sobrou.
- **MED-BUDGET-01 [J]** Sistema que chama API paga de IA segue o Padrão Universal (orçamento, corta-circuito, limite) e registra o modelo por chamada.

## 11. Governança

- **GOV-TABLE-01 [J]** Modelo novo entra em `niveis.json` só depois de testado numa tarefa real do nível. Data e fonte da troca vão no `CHANGELOG.md`.
- **GOV-TABLE-02 [M]** `niveis.json` tem data de revisão. Mais de 60 dias sem revisão: o `audit.py` avisa.
- **GOV-MAINT-01 [J]** Teto de manutenção desta norma: cerca de 1 hora por mês. Se a medição de 90 dias não mostrar economia, a norma volta a ser capítulo do Padrão Universal.

## 12. Ferramentas de economia (TOK-TOOL)

Instaladas pelo [`instalar.py`](instalar.py), que o próprio agente roda. Versões, hashes e licenças em [`ferramentas.json`](ferramentas.json).

- **TOK-TOOL-01 [M]** **Navegação por símbolo.** Projeto com código tem o Serena registrado como MCP. Para entender ou mudar código, o agente usa visão geral e busca de símbolo antes de ler arquivo, e edita pelo corpo do símbolo.
- **TOK-TOOL-02 [J]** **Documentação sob demanda.** Dúvida de API de biblioteca vai ao Context7 com pergunta específica, nunca colando documentação inteira. Só a busca e o nome da biblioteca saem da máquina.
- **TOK-TOOL-03 [M]** **Saída do shell compactada.** O rtk entra só na **edição oss (Apache-2.0)**, baixado do release oficial com SHA-256 conferido contra `ferramentas.json`. Nunca `cargo install rtk` (o nome no crates.io é de outro projeto) e nunca os componentes BUSL-1.1 (engine, plugin, proxy).
- **TOK-TOOL-04 [M]** **Guarda de leitura.** No Claude Code, o hook `guarda-leitura.py` barra Read inteiro de arquivo grande e aponta o caminho barato (Grep, Serena, offset/limit). Falha aberta: erro no hook nunca trava o trabalho.
- **TOK-TOOL-05 [J]** **Resposta enxuta.** A skill `resposta-enxuta` corta rodeio da resposta no chat e mantém exato código, comando, erro e número. Não vale para o que é gravado (código, commits, documentos). O ganho medido sobre "responda de forma concisa" é pequeno: é opcional.
- **SEC-HOOK-01 [M]** **Economia não aprova comando.** Nenhum hook de economia pode aprovar sozinho comando que o agente perguntaria. O rtk aprova por padrão tudo o que não casa com regra ask/deny (testado: `git push`, `git checkout -- .`, `git branch -D`); por isso, no Claude Code, ele roda sempre atrás de [`rtk-seguro.py`](ferramentas/hooks/rtk-seguro.py), que só deixa passar a aprovação de leitura pura (`git status/log/diff/show`, `ls`). Hook do rtk sem essa trava reprova no `audit.py`.
- **DEP-TOOL-01 [M]** **Quarentena.** Ferramenta entra com release de 14 dias ou mais (regra de quarentena do Padrão Universal), versão fixada e hash anotado. Atualizar é trocar em `ferramentas.json` e registrar no CHANGELOG.
- **DEP-TOOL-02 [J]** **Ideias, não pacotes.** De projeto com licença restritiva, telemetria ou execução de código no host, aproveitar a técnica e escrever a versão própria (foi o caso do context-mode e do caveman), nunca instalar o pacote inteiro.

## 13. Sistemas que chamam API de IA (TOK-API)

Para robôs de atendimento, classificadores e agentes de backend. Modelo de referência em [`exemplos/api/chamada_economica.py`](exemplos/api/chamada_economica.py).

- **TOK-API-01 [J]** Agente com muitas chamadas de ferramenta limpa os resultados antigos (context editing) e guarda o que importa em memória própria, em vez de carregar tudo a cada turno. Na avaliação da Anthropic (100 turnos), 84% menos tokens. A limpeza invalida o cache do trecho limpo: compensa em conversa longa.
- **TOK-API-02 [J]** Contar tokens antes de enviar, com o tokenizador do modelo que vai responder, e ter orçamento por chamada. Modelos novos contam cerca de 30% mais tokens para o mesmo texto.
- **TOK-API-03 [J]** `max_tokens` do tamanho da resposta esperada, com folga. Baixo demais corta a resposta e obriga a refazer a chamada.
- **TOK-API-04 [J]** Muitas ferramentas ou servidores MCP: carregar definições sob demanda (busca de ferramentas) ou chamar por código, em vez de pôr todas no contexto. A Anthropic mostrou caso de 150 mil para 2 mil tokens; teste independente mediu 78% menos.
- **TOK-API-05 [J]** Cascata: o modelo barato responde primeiro; sobe para o forte só quando um validador barato (regra fixa, formato, campos) reprova. Registrar qual modelo respondeu, para provar que a cascata se paga.
- **TOK-API-06 [J]** Cache de resposta por semelhança só para perguntas repetidas e sem dado pessoal (FAQ), com limiar medido num conjunto de perguntas reais. Nunca para resposta que depende do cliente ou de dado que muda.
- **TOK-API-07 [J]** Edição de texto longo pela API da OpenAI: considerar *predicted outputs*. Tokens previstos e recusados são cobrados: só vale quando quase todo o texto se repete.
