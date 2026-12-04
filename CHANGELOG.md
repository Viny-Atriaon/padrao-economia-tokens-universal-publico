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
