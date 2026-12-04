# Changelog

## v1.0 — 2026-12-04

Primeira versão. Nasce da regra "modelo pela tarefa", tornada imutável num projeto real em 04/12/2026 (substituiu o "modelo forte por padrão"), e generalizada para qualquer ferramenta de IA.

- Constituição com quatro níveis (N1–N4), piso de segurança N4, declaração obrigatória do modelo, subida após duas falhas, regras de contexto, leitura, esforço, cache, lote, verificação e medição.
- `niveis.json` como única fonte dos nomes de modelo; `gerar.py` gera adaptadores para Claude Code, Codex, Gemini CLI, Grok e Cursor; `audit.py` confere as regras `[M]`.
- Conselho de cinco pareceres: GO condicional. Condições adotadas: repositório próprio sem duplicar o Padrão Universal; nomes de modelo só na tabela; piso não rebaixável conferido por máquina; escalonamento e registro de uso; medição em 90 dias. O conselho sugeria publicar só depois da medição; o dono decidiu publicar já, e a primeira medição entra numa versão seguinte.
- Fontes dos modelos (consultadas em 04/12/2026): code.claude.com/docs/en/sub-agents; learn.chatgpt.com/docs/models e /config-file/config-reference; geminicli.com/docs/core/subagents; docs.grok.com/developers/models e /build/agents-window/subagents.
- Pendente: testar Codex, Gemini CLI, Grok e Cursor numa tarefa real de cada nível e marcar `confirmado: true`.

## v1.0.1 — 2026-12-04

Publicação. Cópia pública aberta em `padrao-economia-tokens-universal-publico`; README ganha a seção de contribuição. Nenhuma regra muda.

## v1.1 — 2026-12-04

Ferramentas instaladas pelo próprio agente, e regras para sistemas que chamam a API.

- **`instalar.py`**: instala e confere Serena, Context7 e rtk (edição oss) no escopo do projeto, para Claude Code, Codex, Gemini CLI e Cursor; `--simular`, `--conferir`, `--remover`; idempotente; mexe só entre marcas nos arquivos do dono e guarda cópia `.antes-economia`.
- **`ferramentas.json`**: versões com 14+ dias de release (rtk v1.2.1, Serena 2.1.0, Context7 4.7.3, ccusage 20.0.51) e SHA-256 do rtk copiados do `checksums.txt` oficial.
- **Ferramentas próprias**: `saida.py` (guarda de saída com busca local), `hooks/guarda-leitura.py` (barra Read inteiro de arquivo grande), `hooks/rtk-seguro.py` (trava de permissão), skill `resposta-enxuta`, `medir.py` (custo por modelo e por nível via ccusage). `filtrar-saida.sh` saiu, substituído por `saida.py`.
- **Achado de segurança**: o hook do rtk aprova sozinho comandos sem regra ask/deny (testado: `git push`, `git checkout -- .`, `git branch -D`). Regra nova SEC-HOOK-01 e trava obrigatória; o `audit.py` reprova hook do rtk sem ela.
- **Constituição**: §12 (TOK-TOOL-01 a 05, SEC-HOOK-01, DEP-TOOL-01/02) e §13 (TOK-API-01 a 07). `audit.py` confere DEP-TOOL-01, TOK-TOOL-03, TOK-TOOL-04 e SEC-HOOK-01.
- **Exemplo de API**: `exemplos/api/chamada_economica.py` (cache de prefixo, contagem, max_tokens, cascata com validador, limpeza de contexto).
- Do caveman e do context-mode entraram só as ideias, reescritas (licença Elastic no context-mode, execução de código no host, ganho medido pequeno no caveman).
- Não verificado: o hook dentro de uma sessão real do Claude Code em modo não interativo (login do CLI expirado na máquina de teste); o formato do hook foi conferido chamando os scripts diretamente.
- **Revisão de segurança (Fable) antes de publicar**: 11 achados, todos corrigidos.
  - Trava do rtk passou de lista negra para **lista branca** (quebra de linha, `$VAR`, aspas, `--no-index`, `--ext-diff`, caminho absoluto, `..` e subcomandos parecidos não recebem mais aprovação); `testes/test_trava.py` com 32 casos roda no pre-push e no CI.
  - Instalador roda de pasta neutra e recusa executável de dentro do projeto (Windows procura primeiro na pasta atual); MCPs gravados com caminho absoluto.
  - rtk conferido pelo SHA-256 do **binário** (não pela versão que ele imprime); sempre a própria cópia em `~/.local/bin`.
  - Dependências transitivas na quarentena: Serena com `uv --exclude-newer`, Context7 e ccusage por `package-lock.json` gerado com `npm --before` e instalado com `npm ci --ignore-scripts`.
  - Cópias de segurança em `.economia/backup/` (fora do git), não mais ao lado do arquivo original, onde podiam levar chave de API para o repositório.
  - Regra `ask` para `saida.py rodar` (o comando real fica escondido atrás do python).
  - `--rtk-global` exige `--aceito-rtk-sem-trava` e terminal interativo.
  - Caminho com `"`, `$`, crase ou `!` é recusado antes de virar comando de hook.
  - Conferência acusa hook do rtk sem trava em qualquer `settings.json` e hook que aponta para arquivo inexistente; `eh_nosso` só reconhece os nossos hooks (hook alheio não é apagado).
