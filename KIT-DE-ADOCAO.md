# Kit de Adoção

Como colocar a norma num projeto, em qualquer ferramenta. Leva uns 10 minutos.

## 0. Instalação completa pelo agente (recomendado)

Cole na sessão do agente, dentro do projeto:

```text
Instale o Padrão de Economia de Tokens neste projeto:
1. Clone https://github.com/Viny-Atriaon/padrao-economia-tokens-universal-publico numa pasta
   FORA deste projeto (ex.: ~/padroes/economia-tokens). Se já existir, rode git pull nela.
2. Rode: python <clone>/instalar.py --projeto . --simular
   Mostre o que vai mudar e espere meu ok.
3. Com o ok: python <clone>/instalar.py --projeto .
4. Rode python <clone>/audit.py . e mostre as duas saídas completas (evidência).
5. Se aparecer ❌, pare e me diga o motivo; não contorne.
Não instale nenhuma ferramenta por outro caminho (cargo, npm global, pip) e não mexa no
~/.claude/settings.json: o instalador já põe tudo no escopo do projeto.
```

O instalador:
- baixa o **rtk** só da release oficial, só a edição oss (Apache-2.0), confere o SHA-256 do pacote **e do binário** contra `ferramentas.json`, usa sempre a própria cópia em `~/.local/bin` (nunca um rtk qualquer do PATH) e desliga a telemetria;
- instala o **Serena** pela versão fixada, com dependências limitadas à data de corte (`uv tool install --exclude-newer`), telemetria e painel do navegador desligados;
- instala **Context7** e **ccusage** pelo `package-lock.json` do padrão (`npm ci --ignore-scripts`), sem `npx` baixando na hora;
- registra **Serena** e **Context7** no escopo do projeto em cada IA detectada (Claude Code: `claude mcp add --scope local`; Codex: `.codex/config.toml`; Gemini: `.gemini/settings.json`; Cursor: `.cursor/mcp.json`), sempre com **caminho absoluto** do executável;
- no Claude Code, liga em `.claude/settings.local.json` (fora do git) o hook do rtk **atrás da trava de permissão**, a guarda de leitura e uma regra `ask` para `saida.py rodar`;
- copia as nossas ferramentas para `.economia/`, a skill `resposta-enxuta`, os 5 agentes e o registro de uso;
- escreve o trecho de regras no arquivo de memória **entre marcas**: rodar de novo atualiza, `--remover` tira, e o que é seu fica intacto;
- guarda uma cópia de cada arquivo que já existia em `.economia/backup/` (fora do git, porque esses arquivos costumam ter chave de API).

Proteções do próprio instalador: roda a partir de uma pasta neutra e recusa executável de dentro do projeto (no Windows, `rtk.exe` ou `npx.cmd` plantado no repositório seria executado); recusa caminho com caractere que o shell interpretaria (`"`, `$`, crase, `!`); a conferência acusa hook do rtk sem trava em qualquer `settings.json` (do projeto ou do usuário) e hook apontando para arquivo que sumiu (o Claude Code bloquearia todo Bash/Read).

Os arquivos de MCP do Gemini e do Cursor ficam com caminhos desta máquina: em equipe, rode o instalador em cada máquina em vez de versionar esses arquivos.

Requisitos: Python 3.9+, `uv` (para o Serena) e Node.js (para Context7 e medição). Para os filtros do rtk, o `ripgrep` ajuda (`winget install BurntSushi.ripgrep.MSVC` no Windows).

> ⚠️ `--rtk-global` liga o rtk também no Codex, Gemini e Cursor, mas isso o rtk só faz no escopo do usuário e **sem a nossa trava**: ele passa a aprovar sozinho comandos que não casarem com regra ask/deny. Use só depois de criar regras `ask` para `git push`, `reset`, `checkout` e `branch -D` nessas ferramentas. Por isso exige também `--aceito-rtk-sem-trava` e só roda em terminal interativo, nunca por agente.

Context7 funciona sem chave (cota gratuita pequena). Com chave: crie em context7.com e ponha em `CONTEXT7_API_KEY` no ambiente do sistema, nunca em arquivo do projeto.

## 1. Só os agentes (sem as ferramentas)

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

Uma linha por tarefa relevante, não por mensagem. Uma vez por mês, rode a medição e ajuste `niveis.json` (MED-REVIEW-01):

```bash
python <clone>/ferramentas/medir.py --gravar .          # Claude Code
python <clone>/ferramentas/medir.py --fonte codex       # ou gemini
```

Ela mostra custo por modelo e por nível e a taxa de leitura de cache, a partir dos registros que a ferramenta já grava no computador (nada sai da máquina). Sinal de alerta: N3+N4 com quase todo o custo enquanto a maior parte das tarefas é leitura e mecânica.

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
