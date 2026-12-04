# Padrão de Economia de Tokens Universal

Regra para qualquer agente de IA (Claude Code, OpenAI Codex, Gemini CLI, Grok, Cursor ou outro): **cada tarefa vai para o modelo mais barato que dá conta dela**, todo agente diz qual modelo usa, e o contexto fica enxuto. Menos gasto, mesmo resultado.

Irmão do **Padrão de Engenharia Universal**, que continua valendo inteiro. Este aqui só cuida de modelo e de tokens.

## Os quatro níveis

| Nível | Para quê | Claude Code |
|---|---|---|
| **N1** econômico | pesquisa na web, leitura de documentação, busca no código, resumos, conferências simples | Haiku |
| **N2** mecânico | trabalho bem especificado: tela a partir de padrão, testes, traduções, docs, consertos pequenos, revisão | Sonnet |
| **N3** construtor | fase ou módulo novo, consertos com várias partes | Opus |
| **N4** máximo | desenho de dados, isolamento entre clientes, auth, permissão, pagamento, dado sensível, segurança | Fable |

Na dúvida, começa pelo mais barato e sobe se o resultado vier fraco. **N4 é piso: nunca se rebaixa.** Os modelos das outras ferramentas estão em [`niveis.json`](niveis.json).

## Os arquivos

| Arquivo | Papel |
|---|---|
| [CONSTITUICAO-ECONOMIA-TOKENS.md](CONSTITUICAO-ECONOMIA-TOKENS.md) | **A norma.** Regras com ID estável (`MOD-*`, `TOK-*`, `MED-*`, `GOV-*`), marcadas `[M]` (máquina) ou `[J]` (julgamento). Sem nome de modelo. |
| [niveis.json](niveis.json) | **A única fonte dos nomes de modelo**, por ferramenta, com fonte e se já foi testado. |
| [gerar.py](gerar.py) | Gera os agentes e trechos de cada ferramenta a partir da tabela, e instala num projeto. |
| [adaptadores/](adaptadores/) | O que o `gerar.py` produz: cinco agentes por ferramenta + trecho para o arquivo de memória. Não editar à mão. |
| [audit.py](audit.py) | **O fiscal.** Confere as regras `[M]` aqui e em qualquer projeto. Roda no pre-push e no CI. |
| [KIT-DE-ADOCAO.md](KIT-DE-ADOCAO.md) | Como adotar em 10 minutos, por ferramenta, mais o prompt de sessão para qualquer IA. |
| [GUIA-ECONOMIA-DE-TOKENS.md](GUIA-ECONOMIA-DE-TOKENS.md) | **O porquê.** Onde os tokens vão e o que reduz, com fonte oficial em cada número. |
| [instalar.py](instalar.py) | **O instalador, feito para o agente rodar.** Põe no projeto as ferramentas abaixo, os agentes e o trecho de memória, confere tudo e desfaz com `--remover`. |
| [ferramentas.json](ferramentas.json) | Versões fixadas (14+ dias de release), licenças, fontes e SHA-256 de cada ferramenta externa. |
| [ferramentas/](ferramentas/) | As nossas: guarda de saída (`saida.py`), guarda de leitura e trava do rtk (`hooks/`), skill `resposta-enxuta`, medição mensal (`medir.py`). |
| [exemplos/api/](exemplos/api/) | Modelo de chamada econômica para sistemas que usam a API (cache, contagem, cascata, limpeza de contexto). |
| [CHANGELOG.md](CHANGELOG.md) | O que mudou, quando e por quê. |

## O que o instalador põe no projeto

| Ferramenta | Economia | Origem |
|---|---|---|
| **Serena** | lê e edita por símbolo (função, classe) em vez do arquivo inteiro | externa, GPL-3.0, local |
| **Context7** | documentação atual de biblioteca, só o trecho da pergunta | externa, MIT; sai só a busca |
| **rtk** (edição oss) | compacta a saída de git, testes e ls antes de chegar ao modelo | externa, Apache-2.0, hash conferido |
| **trava do rtk** | impede o rtk de aprovar sozinho `git push`, `reset`, `checkout` etc. | nossa |
| **guarda de leitura** | barra Read inteiro de arquivo grande e aponta Grep/Serena | nossa (ideia do context-mode) |
| **guarda de saída** | log grande fica no disco com busca; o agente recebe só falhas e o fim | nossa (ideia do context-mode) |
| **resposta enxuta** | skill de resposta curta sem perder exatidão | nossa (ideia do caveman) |
| **5 agentes por nível** | cada tarefa no modelo mais barato que dá conta | nossa |
| **medição** | custo por modelo e por nível, mês a mês, dos registros locais (ccusage) | nossa sobre externa MIT |

## Uso: peça ao seu agente

```text
Clone https://github.com/Viny-Atriaon/padrao-economia-tokens-universal-publico numa pasta fora do projeto.
Rode: python <clone>/instalar.py --projeto . --simular   e me mostre o que vai mudar.
Se estiver ok, rode sem --simular, depois python <clone>/audit.py . e me mostre as duas saídas.
```

Ou à mão: `python instalar.py --projeto CAMINHO` · conferir: `--conferir` · desfazer: `--remover` · só algumas IAs: `--ferramentas claude-code,codex` · pular uma ferramenta: `--pular rtk`.

## Estado

v1.1 (04/12/2026). Claude Code testado em uso real; instalador testado no Windows (instalar, reinstalar sem mudança, remover devolvendo o arquivo do dono intacto). Codex, Gemini CLI, Grok e Cursor com nomes tirados da documentação oficial e marcados `confirmado: false` até o primeiro teste. Revisão da tabela a cada 60 dias no máximo; teto de manutenção de ~1 h por mês. Se em 90 dias a medição não mostrar economia, esta norma volta a ser capítulo do Padrão Universal.

## Licença e contribuição

[CC BY-ND 4.0](LICENSE): uso livre, inclusive comercial, com atribuição; adaptar para uso interno é permitido; não redistribuir versão modificada como se fosse a original. Sugestões e correções via Issues, principalmente o resultado de testes dos modelos de Codex, Gemini, Grok e Cursor numa tarefa real. Mudanças aceitas entram na próxima versão com tag nova (atual: `v1.1`).
