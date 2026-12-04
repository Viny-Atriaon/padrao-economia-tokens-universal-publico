# Kit de Adoção

Como colocar a norma num projeto, em qualquer ferramenta. Leva uns 10 minutos.

## 1. Instalar os agentes

Com o Python 3.8+ (sem dependências):

```bash
git clone <este repositório> padrao-economia-tokens
python padrao-economia-tokens/gerar.py --projeto /caminho/do/projeto
# só algumas ferramentas:
python padrao-economia-tokens/gerar.py --projeto /caminho/do/projeto --ferramentas claude-code,codex
```

Isso grava no projeto os cinco agentes de cada ferramenta escolhida, já presos ao modelo do nível:

| Agente | Nível | Uso |
|---|---|---|
| `pesquisa-web` | N1 | pesquisa na web, leitura de página e documentação |
| `levantamento` | N1 | busca e leitura no código, sem alterar nada |
| `mecanico` | N2 | trabalho bem especificado, testes, docs, revisão |
| `construtor` | N3 | fase ou módulo novo, consertos com várias partes |
| `seguranca` | N4 | dados, tenants, auth, permissão, pagamento, segurança |

Onde cada ferramenta lê:

| Ferramenta | Agentes | Configuração extra | Trecho para a memória |
|---|---|---|---|
| Claude Code | `.claude/agents/*.md` | — | `adaptadores/claude-code/TRECHO-CLAUDE.md` → `CLAUDE.md` |
| OpenAI Codex | `.codex/agents/*.toml` | `.codex/config.toml` (bloco `[agents]`) | `adaptadores/codex/TRECHO-AGENTS.md` → `AGENTS.md` |
| Gemini CLI | `.gemini/agents/*.md` | — | `adaptadores/gemini-cli/TRECHO-GEMINI.md` → `GEMINI.md` |
| Grok Build | `.grok/agents/*.md` | — | `adaptadores/grok/TRECHO-AGENTS.md` → `AGENTS.md` |
| Cursor | `.cursor/agents/*.md` | regras não fixam modelo | `adaptadores/cursor/TRECHO-REGRAS.md` → `.cursor/rules/` |
| Qualquer outra | — | abrir a sessão no modelo do nível | §3 abaixo |

> ⚠️ Pasta `.claude/` costuma ficar fora do git. Se o time precisa dos agentes, versione `.claude/agents/` explicitamente ou rode o `gerar.py --projeto` em cada máquina.

> ⚠️ Codex, Gemini CLI, Grok e Cursor estão com `confirmado: false` em `niveis.json`: os nomes vieram da documentação oficial em 04/12/2026, mas ainda não foram testados numa tarefa real. Teste uma tarefa de cada nível, marque `confirmado: true` e registre no `CHANGELOG.md`.

## 2. Registro de uso

Crie `docs/USO-DE-MODELOS.md` no projeto (o `audit.py` exige — MED-LOG-01):

```markdown
# Uso de modelos

| Data | Tarefa | Nível | Modelo | Subiu? | Retrabalho? |
|---|---|---|---|---|---|
| 2026-12-04 | levantar rotas de auth | N1 | haiku | não | não |
| 2026-12-04 | consertar isolamento do relatório | N4 | fable | — | não |
```

Uma linha por tarefa relevante, não por mensagem. Uma vez por mês: compare com `/usage` (ou o painel do fornecedor) e ajuste `niveis.json` (MED-REVIEW-01).

## 3. Prompt de sessão (qualquer IA)

Para ferramenta sem agentes, ou para colar no início de uma sessão:

```text
Regra deste projeto: cada tarefa vai para o modelo mais barato que dá conta dela.
Níveis: N1 econômico (pesquisa, leitura, busca, resumo) · N2 mecânico (trabalho
bem especificado, testes, docs, revisão) · N3 construtor (fase/módulo novo,
consertos com várias partes) · N4 máximo (dados, isolamento entre clientes, auth,
permissão, pagamento, dado sensível, segurança — nunca rebaixar).
Antes de começar, diga o nível da tarefa e o modelo. Se for subagente, declare
"Modelo: <id> (Nx)" na primeira linha. Duas falhas na verificação: pare e diga
que precisa subir de nível. Busque antes de ler, leia só o trecho, edite por
trecho, filtre saída de teste. Resposta curta, com evidência.
```

## 4. Conferir por máquina

```bash
python padrao-economia-tokens/audit.py /caminho/do/projeto
```

Para rodar a cada push no projeto, acrescente ao `.githooks/pre-push` (o mesmo do Padrão Universal):

```bash
python "$CAMINHO_PADRAO_ECONOMIA/audit.py" . || exit 1
```

## 5. Atualizar quando sair modelo novo

1. Edite só `niveis.json` (modelo, `confirmado`, `revisado_em`).
2. `python gerar.py` para regerar `adaptadores/`.
3. `python audit.py` tem que passar.
4. Entrada no `CHANGELOG.md` com data e fonte.
5. Nos projetos: `python gerar.py --projeto ...` de novo.
