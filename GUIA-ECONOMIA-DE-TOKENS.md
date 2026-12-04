# Guia de Economia de Tokens: o porquê de cada regra

> Consulta humana. A norma está na [Constituição](CONSTITUICAO-ECONOMIA-TOKENS.md). Este guia explica de onde vem o gasto e o que comprovadamente reduz.
> Números só com fonte oficial, conferida em 04/12/2026. Onde a fonte não confirmou, está escrito.

## 1. Onde os tokens vão

Em agente de código, **a cada mensagem o modelo relê o contexto inteiro**: instruções, arquivo de memória, definições de ferramentas, tudo o que foi lido e respondido até ali. Uma sessão longa que leu dez arquivos grandes paga esses arquivos de novo em toda mensagem seguinte. Por isso as maiores economias vêm de **contexto menor** e **modelo certo**, não de respostas mais curtas.

Ordem de impacto, da maior para a menor:

1. **Modelo pela tarefa.** O mesmo trabalho de leitura num modelo econômico custa uma fração do modelo máximo.
2. **Contexto enxuto.** Sessão por tarefa, memória curta, exploração em subagente.
3. **Cache.** Prefixo estável é relido com desconto grande.
4. **Leitura e saída econômicas.** Buscar antes de ler, filtrar logs, editar por trecho.
5. **Esforço de raciocínio** ajustado ao nível.
6. **Lote** para trabalho sem pressa.

## 2. Modelo pela tarefa (MOD)

Os quatro níveis (N1 econômico, N2 mecânico, N3 construtor, N4 máximo) e os modelos de cada ferramenta estão em [`niveis.json`](niveis.json). Três ideias sustentam a regra:

- **Começar barato e subir com motivo.** Duas falhas na verificação sobem um nível. Insistir no barato é o que transforma economia em retrabalho.
- **Piso de segurança.** Dados, isolamento entre clientes, auth, permissão, pagamento e dado sensível nunca descem de N4. Um erro nessas áreas custa mais que qualquer economia de tokens.
- **Declarar o modelo.** Sem declaração não há como medir, e sem medição a tabela nunca melhora.

No Claude Code, o subagente aceita `model` no próprio arquivo (`haiku`, `sonnet`, `opus`, `fable`, ID completo ou `inherit`). A ordem de precedência é: modelo passado na chamada → campo `model` do arquivo → variável `CLAUDE_CODE_SUBAGENT_MODEL` → modelo da conversa. Fonte: https://code.claude.com/docs/en/sub-agents

A própria documentação de custos recomenda `model: haiku` para subagentes de tarefa simples. Fonte: https://code.claude.com/docs/en/costs

## 3. Contexto enxuto (TOK-CTX)

- **`/clear` entre tarefas sem relação.** Antes, o estado vai para o `ESTADO.md` do projeto. Fonte: https://code.claude.com/docs/en/costs
- **`/compact` com foco**, por exemplo `/compact manter só as decisões de API e os testes que falham`. As instruções de compactação também podem ficar fixas no arquivo de memória. Fonte: mesma página.
- **Arquivo de memória com até 200 linhas.** Fluxo específico vai para skill, que só carrega quando usada. Fonte: mesma página. Há discussão aberta sobre o quanto da descrição das skills entra logo no início (https://github.com/anthropics/claude-code/issues/43816): manter descrições curtas.
- **Subagente para exploração.** Cada subagente tem janela própria e devolve só o resultado; logs, testes e busca de documentação ficam fora do contexto principal. O consumo do subagente ainda conta na conta, por isso ele roda em N1. Fonte: https://code.claude.com/docs/en/sub-agents e /costs
- **Descrições de subagentes também ocupam contexto.** Acima de ~15 mil tokens somadas, o Claude Code avisa. Por isso o padrão tem só cinco agentes. Fonte: https://code.claude.com/docs/en/sub-agents
- **MCP e plugins sem uso, desligados** (`/mcp`). Preferir a CLI (`gh`, `git`) quando resolve. Fonte: https://code.claude.com/docs/en/costs

## 4. Cache de prompt (TOK-CACHE)

Vale para sistemas que chamam API de IA e explica por que mexer no início da sessão sai caro.

- O cache funciona **por prefixo**, na ordem ferramentas → system → mensagens. Mudar um nível invalida ele e tudo depois. Fonte: https://platform.claude.com/docs/en/build-with-claude/prompt-caching
- **Anthropic:** validade padrão de 5 minutos, renovada a cada uso; opção de 1 hora. Escrita custa 1,25× (5 min) ou 2× (1 h) o preço de entrada; leitura custa 0,1×, e menos em alguns modelos (0,05× no Opus 5.5 e no Sonnet 5.5). Tamanho mínimo cacheável varia por modelo. Até 4 marcadores por requisição. Fonte: mesma página.
- **OpenAI:** cache automático a partir de 1.024 tokens; **editar mensagem anterior em vez de anexar quebra o cache**. Fonte: https://developers.openai.com/api/docs/guides/prompt-caching
- **Gemini:** cache implícito ativo nos modelos recentes; o desconto exato na API Gemini não foi confirmado na fonte oficial.
- No Claude Code, `/usage` mostra quanto veio do cache e quantas falhas de cache houve. Fonte: https://code.claude.com/docs/en/costs

Na prática: instrução fixa primeiro e imutável, variável por último; não trocar modelo nem esforço no meio de sessão longa; anexar em vez de editar.

## 5. Leitura e saída (TOK-IO)

- **Pedido específico** (arquivo, função, critério de pronto) evita que o agente varra o repositório. Fonte: https://code.claude.com/docs/en/costs
- **Saída de teste filtrada por hook ou script.** A documentação oficial traz exemplo de hook que deixa só as últimas linhas. Script pronto aqui: [`ferramentas/filtrar-saida.sh`](ferramentas/filtrar-saida.sh). Fonte: https://code.claude.com/docs/en/costs
- **Navegação por símbolo (LSP)** reduz leitura de arquivo inteiro. Fonte: mesma página.
- Buscar antes de ler, ler só o trecho, não reler e editar por trecho são práticas de bom senso sem número oficial de economia: entram como `[J]`.

## 6. Esforço de raciocínio (TOK-EFFORT)

- Na API da Anthropic, `effort` (low, medium, high, xhigh, max) controla todos os tokens da resposta, inclusive pensamento e chamadas de ferramenta. Recomendação oficial: `low` para subagentes e tarefas simples; `medium` para trabalho agêntico equilibrado. Fonte: https://platform.claude.com/docs/en/build-with-claude/effort
- **Esforço baixo não encurta a resposta de forma confiável**: o tamanho tem que ser pedido no prompt. Fonte: mesma página.
- Trocar o esforço no meio da conversa pode invalidar o cache. Fonte: mesma página.
- No Claude Code, `/effort` ajusta; no subagente, o campo `effort` no arquivo. No Codex, `model_reasoning_effort`. Fonte Codex: https://learn.chatgpt.com/docs/config-file/config-reference

## 7. Lote (TOK-CACHE-03)

- **API em lote da Anthropic: 50% de desconto**, normalmente pronto em menos de 1 hora (janela de 24 h). Serve para classificar, resumir ou avaliar em massa. Fonte: https://platform.claude.com/docs/en/build-with-claude/batch-processing
- Se o desconto do lote soma com o do cache: não confirmado na documentação oficial.

## 8. Verificação barata (TOK-VERIFY)

O maior desperdício não é token de leitura: é o ciclo "tenta, erra, tenta de novo" sem critério. A documentação oficial recomenda dar ao agente um critério de verificação (teste, saída esperada), usar modo plano em tarefa complexa e cortar caminho errado cedo (`Esc`, `/rewind`). Fonte: https://code.claude.com/docs/en/costs

## 9. Medição (MED)

- `/usage` (sessão, custo estimado, uso por modelo, cache, atribuição por skill/subagente/MCP) e `/context` (o que ocupa a janela). Fonte: https://code.claude.com/docs/en/costs
- `ccusage` (terceiros, MIT) lê os registros locais do Claude Code e estima custo por dia e por modelo: https://github.com/ryoppippi/ccusage
- Referência da Anthropic: média de cerca de US$ 13 por desenvolvedor por dia ativo, com 90% abaixo de US$ 30. Fonte: https://code.claude.com/docs/en/costs
- O registro `docs/USO-DE-MODELOS.md` junta o que o painel não mostra: qual tarefa, qual nível, se subiu, se houve retrabalho.

## 10. O que ficou de fora (e por quê)

- **`.claudeignore`:** não achado na documentação oficial consultada. Não entra como regra.
- **Percentual de economia de cada prática de contexto:** nenhuma fonte oficial publica. A medição do próprio projeto é que vai dizer.
- **Mecânicas de economia próprias de Codex, Gemini CLI e Cursor** além do cache e do modelo por subagente: não confirmadas. Entram na próxima revisão da tabela, se a medição justificar.

## 11. Ferramentas (v1.1): o que entrou, o que ficou de fora e por quê

Critério: roda local ou manda só o mínimo para fora, licença que permite uso, release com 14 dias ou mais, e economia com alguma medição. Pesquisa de 04/12/2026 nos repositórios oficiais.

| Ferramenta | Decisão | Motivo |
|---|---|---|
| **Serena** (oraios/serena, GPL-3.0) | entra | Ferramentas por símbolo (`get_symbols_overview`, `find_symbol`, `replace_symbol_body`) evitam ler arquivo inteiro. Local. Telemetria anônima desligada com `SERENA_USAGE_REPORTING=false`; painel que abre o navegador desligado com `--open-web-dashboard false`. O autor não publica número de economia. |
| **Context7** (upstash/context7, MIT) | entra | Documentação atual sob demanda. Segundo a política de dados, sai só a busca formulada pelo agente e o nome da biblioteca; código e conversa não saem. |
| **rtk** (rtk-ai/rtk) | entra, edição oss e atrás da trava | Compacta a saída de comandos do shell. O autor diz 60–90% (medição própria, bytes/4). O CLI é Apache-2.0, mas `rtk-engine`, `rtk-plugin` e `rtk-proxy` são BUSL-1.1: a edição oss não os inclui. O crate `rtk` do crates.io é outro projeto. **Achado do teste:** o hook aprova sozinho todo comando que não casa com regra ask/deny (inclusive `git push`, `git checkout -- .`, `git branch -D`); por isso a trava `rtk-seguro.py`. |
| **ccusage** (MIT) | entra, como medição | Lê os registros locais; rodado com `--offline` e `DO_NOT_TRACK=1`. |
| **caveman** (Apache-2.0) | só a ideia | O próprio repositório mede 3% de saída a menos que um simples "responda de forma concisa", contra ~1.160 tokens de entrada por sessão da skill. Viraram a nossa `resposta-enxuta`: curta, sem hook, sem reinjeção a cada prompt. |
| **context-mode** (Elastic License 2.0) | só a ideia | Licença não é open source; `ctx_execute` roda código no host; o "99%" é de bytes, e no replay do próprio autor só o bloqueio de Read grande teve ganho real (21%). Viraram a nossa guarda de leitura e a guarda de saída, sem executar código. |
| claude-context | fora | Manda o código para serviço de embeddings (LGPD em código de cliente). |
| claude-code-router | fora | Manda o código para provedores de terceiros. |
| RouteLLM | fora | Sem atualização desde 08/2024. |
| LLMLingua | fora para código | Compressão pode remover trecho essencial; serve para texto longo, não para código. |

## 12. Sistemas que chamam a API

Os números da §13 da Constituição, com fonte:

- Context editing + memória: 84% menos tokens em avaliação de 100 turnos (Anthropic). https://claude.com/blog/context-management · https://platform.claude.com/docs/en/build-with-claude/context-editing
- Ferramentas por código em vez de definições no contexto: exemplo de 150 mil → 2 mil tokens (Anthropic) e 78,5% medidos por terceiro. https://www.anthropic.com/engineering/code-execution-with-mcp · https://aimultiple.com/code-execution-with-mcp
- Contagem de tokens: gratuita, com limite por minuto; modelos novos contam cerca de 30% mais tokens. https://platform.claude.com/docs/en/build-with-claude/token-counting
- Cascata: FrugalGPT relata de 59% a 98% de economia conforme o conjunto; RouteLLM, mais de 2x. Os números dependem do par de modelos: meça no seu caso. https://arxiv.org/abs/2305.05176 · https://lmsys.org/blog/2024-07-01-routellm/
- Cache por semelhança: até 86% de custo a menos num teste da AWS, com risco de resposta errada para pergunta parecida. https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/semantic-caching-benchmarks.html
- Predicted outputs (OpenAI): sem número oficial; tokens recusados são cobrados. https://developers.openai.com/api/docs/guides/predicted-outputs

## 13. Primeira medição real

Para mostrar o que a medição revela: num ambiente real de um só desenvolvedor, o custo de novembro/2026 ficou **74% em N3 e 21% em N4**, 5% em N2 e N1 quase zero, e 98% da entrada vinda de cache. Ou seja: o cache já estava bem aproveitado; o que faltava era mandar leitura e trabalho mecânico para os níveis baratos. É exatamente o que esta norma corrige, e a próxima medição mensal mostra se corrigiu.
