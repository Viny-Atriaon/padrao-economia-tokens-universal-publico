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
