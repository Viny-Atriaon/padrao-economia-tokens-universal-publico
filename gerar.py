#!/usr/bin/env python3
"""Gera os adaptadores de cada ferramenta a partir de niveis.json (MOD-TIER-02).

Uso:
  python gerar.py                      # (re)gera adaptadores/ dentro deste repositório
  python gerar.py --projeto CAMINHO    # instala os arquivos de agente direto num projeto
  python gerar.py --conferir           # não grava; sai com erro se adaptadores/ divergir (usado pelo audit)

Sem dependências: só a biblioteca padrão do Python 3.8+.
"""
import argparse
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
CABECALHO = "Gerado por gerar.py a partir de niveis.json — não edite à mão (MOD-TIER-02)."


def carregar():
    dados = json.loads((RAIZ / "niveis.json").read_text(encoding="utf-8"))
    for chave in ("niveis", "agentes", "ferramentas"):
        if chave not in dados:
            sys.exit(f"niveis.json sem a chave obrigatória '{chave}'")
    for nome, f in dados["ferramentas"].items():
        for n in dados["niveis"]:
            if n not in f.get("modelos", {}):
                sys.exit(f"niveis.json: ferramenta '{nome}' sem modelo para {n}")
    return dados


def corpo_agente(ag, nivel, modelo):
    leitura = ("Você só lê: não altere arquivos, não rode comandos que mudem estado.\n\n"
               if ag["somente_leitura"] else "")
    piso = ("Piso de segurança (MOD-FLOOR-01): este agente roda sempre no nível máximo. "
            "Nunca aceite rebaixar o modelo para economizar.\n\n" if ag["nivel"] == "N4" else "")
    return (
        f"{ag['descricao']}\n\n"
        f"{leitura}{piso}"
        f"Primeira linha de todo relatório: `Modelo: {modelo} ({ag['nivel']} · {nivel['nome']})` (MOD-DECLARE-01).\n\n"
        "Regras de economia (Constituição de Economia de Tokens):\n"
        "- Buscar antes de ler; ler só o trecho necessário; não reler o que já leu.\n"
        "- Editar por trecho, nunca reescrever o arquivo inteiro.\n"
        "- Saída de teste/build/log: só falhas e últimas linhas.\n"
        "- Se falhar duas vezes na verificação, pare e diga que precisa subir de nível (MOD-ESCALATE-01).\n"
        "- Resposta curta e direta, com evidência (comando e saída) para toda verificação.\n"
    )


def md_agente(ag, dados, ferramenta, campos_extra=""):
    f = dados["ferramentas"][ferramenta]
    nivel = dados["niveis"][ag["nivel"]]
    modelo = f["modelos"][ag["nivel"]]
    fm = [
        "---",
        f"name: {ag['nome']}",
        f"description: \"[{ag['nivel']} · {nivel['nome']}] {ag['descricao']}\"",
        f"model: {modelo}",
    ]
    if campos_extra:
        fm.append(campos_extra.format(esforco=f["esforco"][ag["nivel"]],
                                      leitura="true" if ag["somente_leitura"] else "false"))
    fm.append("---")
    return "\n".join(fm) + f"\n\n<!-- {CABECALHO} -->\n\n" + corpo_agente(ag, nivel, modelo)


def toml_agente(ag, dados):
    f = dados["ferramentas"]["codex"]
    return (
        f"# {CABECALHO}\n"
        f"# {ag['nivel']} · {dados['niveis'][ag['nivel']]['nome']}\n"
        f"model = \"{f['modelos'][ag['nivel']]}\"\n"
        f"model_reasoning_effort = \"{f['esforco'][ag['nivel']]}\"\n"
        f"developer_instructions = \"\"\"\n{corpo_agente(ag, dados['niveis'][ag['nivel']], f['modelos'][ag['nivel']])}\"\"\"\n"
    )


def config_codex(dados):
    f = dados["ferramentas"]["codex"]
    linhas = [f"# {CABECALHO}",
              "# Cole em .codex/config.toml do projeto (ou ~/.codex/config.toml).",
              f"# {f.get('obs', '')}",
              "",
              "[agents]",
              "enabled = true",
              f"default_subagent_model = \"{f['modelos']['N1']}\"   # na dúvida, o mais barato",
              f"default_subagent_reasoning_effort = \"{f['esforco']['N1']}\"",
              ""]
    for ag in dados["agentes"]:
        linhas += [f"[agents.{ag['nome'].replace('-', '_')}]",
                   f"description = \"[{ag['nivel']}] {ag['descricao']}\"",
                   f"config_file = \".codex/agents/{ag['nome']}.toml\"",
                   ""]
    return "\n".join(linhas)


def trecho_regras(dados, ferramenta):
    f = dados["ferramentas"][ferramenta]
    linhas = ["## Modelo pela tarefa (Constituição de Economia de Tokens)", "",
              f"<!-- {CABECALHO} -->", "",
              "Cada tarefa vai para o modelo mais barato que dá conta dela. Na dúvida, começa pelo mais barato e sobe se o resultado vier fraco. Todo agente diz qual modelo usa.", "",
              "| Nível | Modelo | Para quê |", "|---|---|---|"]
    for n, info in dados["niveis"].items():
        linhas.append(f"| {n} · {info['nome']} | `{f['modelos'][n]}` | {info['para']} |")
    linhas += ["",
               "- Piso: dados, isolamento entre clientes, auth, permissão, pagamento, dado sensível e segurança rodam sempre em N4.",
               "- Duas falhas na verificação: sobe um nível e registra o motivo.",
               "- Agentes prontos: " + ", ".join(f"`{a['nome']}` ({a['nivel']})" for a in dados["agentes"]) + ".",
               "- Uma sessão por tarefa; buscar antes de ler; editar por trecho; saída de teste filtrada.",
               "- Registrar tarefas relevantes em `docs/USO-DE-MODELOS.md`.", ""]
    if not f["suporta_modelo_por_agente"]:
        linhas.append("- Esta ferramenta não fixa modelo por subagente: abra a sessão já no modelo do nível da tarefa (MOD-DECLARE-03).")
    return "\n".join(linhas) + "\n"


def montar(dados):
    """Devolve {caminho relativo dentro de adaptadores/: conteúdo}."""
    saida = {}
    for ag in dados["agentes"]:
        saida[f"claude-code/.claude/agents/{ag['nome']}.md"] = md_agente(ag, dados, "claude-code", "effort: {esforco}")
        saida[f"gemini-cli/.gemini/agents/{ag['nome']}.md"] = md_agente(ag, dados, "gemini-cli")
        saida[f"grok/.grok/agents/{ag['nome']}.md"] = md_agente(ag, dados, "grok")
        saida[f"cursor/.cursor/agents/{ag['nome']}.md"] = md_agente(ag, dados, "cursor", "readonly: {leitura}")
        saida[f"codex/.codex/agents/{ag['nome']}.toml"] = toml_agente(ag, dados)
    saida["codex/.codex/config.toml"] = config_codex(dados)
    saida["claude-code/TRECHO-CLAUDE.md"] = trecho_regras(dados, "claude-code")
    saida["codex/TRECHO-AGENTS.md"] = trecho_regras(dados, "codex")
    saida["gemini-cli/TRECHO-GEMINI.md"] = trecho_regras(dados, "gemini-cli")
    saida["grok/TRECHO-AGENTS.md"] = trecho_regras(dados, "grok")
    saida["cursor/TRECHO-REGRAS.md"] = trecho_regras(dados, "cursor")
    return saida


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--projeto", help="instala agentes e config neste projeto")
    p.add_argument("--ferramentas", default="claude-code,codex,gemini-cli,grok,cursor")
    p.add_argument("--conferir", action="store_true")
    a = p.parse_args()
    dados = carregar()
    arquivos = montar(dados)

    if a.conferir:
        divergentes = []
        for rel, conteudo in arquivos.items():
            alvo = RAIZ / "adaptadores" / rel
            # checkout no Windows pode trazer CRLF: compara sem quebra de linha
            if not alvo.exists() or alvo.read_text(encoding="utf-8").replace("\r\n", "\n") != conteudo:
                divergentes.append(rel)
        if divergentes:
            print("Adaptadores divergem de niveis.json (rode python gerar.py):")
            for d in divergentes:
                print("  -", d)
            sys.exit(1)
        print(f"OK: {len(arquivos)} arquivos de adaptador batem com niveis.json")
        return

    if a.projeto:
        destino = Path(a.projeto).resolve()
        if not destino.is_dir():
            sys.exit(f"pasta do projeto não existe: {destino}")
        escolhidas = set(a.ferramentas.split(","))
        n = 0
        for rel, conteudo in arquivos.items():
            ferramenta, _, resto = rel.partition("/")
            if ferramenta not in escolhidas or resto.startswith("TRECHO"):
                continue
            alvo = destino / resto
            alvo.parent.mkdir(parents=True, exist_ok=True)
            alvo.write_text(conteudo, encoding="utf-8", newline="\n")
            n += 1
        reg = destino / "docs" / "USO-DE-MODELOS.md"
        if not reg.exists():
            reg.parent.mkdir(parents=True, exist_ok=True)
            reg.write_text("# Uso de modelos (MED-LOG-01)\n\n"
                           "| Data | Tarefa | Nível | Modelo | Subiu? | Retrabalho? |\n"
                           "|---|---|---|---|---|---|\n", encoding="utf-8", newline="\n")
            n += 1
        print(f"Instalados {n} arquivos em {destino}. Cole o TRECHO da ferramenta no arquivo de memória do projeto.")
        return

    for rel, conteudo in arquivos.items():
        alvo = RAIZ / "adaptadores" / rel
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_text(conteudo, encoding="utf-8", newline="\n")
    print(f"Gerados {len(arquivos)} arquivos em adaptadores/")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
