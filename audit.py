#!/usr/bin/env python3
"""Fiscal da Constituição de Economia de Tokens: confere as regras [M].

Uso:
  python audit.py                    # confere este repositório (tabela e adaptadores)
  python audit.py CAMINHO_DO_PROJETO # confere um projeto que adotou a norma

Sai com código 1 se alguma regra falhar (serve para pre-push e CI).
"""
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
PASTAS_AGENTES = {
    "claude-code": ".claude/agents",
    "gemini-cli": ".gemini/agents",
    "grok": ".grok/agents",
    "cursor": ".cursor/agents",
}
MEMORIAS = ["CLAUDE.md", "AGENTS.md", "GEMINI.md"]
LIMITE_MEMORIA = 200
DIAS_REVISAO = 60
PALAVRAS_SENSIVEIS = re.compile(r"seguran|auth|permiss|pagament|tenant|isolament|dado-sensivel|security", re.I)

falhas, avisos, oks = [], [], []


def ok(regra, msg):
    oks.append(f"✅ {regra}  {msg}")


def falha(regra, msg):
    falhas.append(f"❌ {regra}  {msg}")


def aviso(regra, msg):
    avisos.append(f"⚠️  {regra}  {msg}")


def frontmatter(texto):
    m = re.match(r"^---\r?\n(.*?)\r?\n---", texto, re.S)
    if not m:
        return {}
    campos = {}
    for linha in m.group(1).splitlines():
        if ":" in linha:
            k, _, v = linha.partition(":")
            campos[k.strip()] = v.strip().strip('"')
    return campos


def conferir_tabela(dados):
    hoje = dt.date.today()
    revisado = dt.date.fromisoformat(dados["revisado_em"])
    idade = (hoje - revisado).days
    if idade > DIAS_REVISAO:
        aviso("GOV-TABLE-02", f"niveis.json revisado há {idade} dias (limite {DIAS_REVISAO})")
    else:
        ok("GOV-TABLE-02", f"niveis.json revisado há {idade} dias")

    for ag in dados["agentes"]:
        if PALAVRAS_SENSIVEIS.search(ag["nome"]) and ag["nivel"] != "N4":
            falha("MOD-FLOOR-01", f"agente sensível '{ag['nome']}' está em {ag['nivel']}, deveria ser N4")
    pendentes = [n for n, f in dados["ferramentas"].items() if not f.get("confirmado")]
    if pendentes:
        aviso("GOV-TABLE-01", "modelos ainda não testados em tarefa real: " + ", ".join(pendentes))
    ok("MOD-FLOOR-01", "agentes sensíveis da tabela estão em N4")


def conferir_repositorio(dados):
    conferir_tabela(dados)
    r = subprocess.run([sys.executable, str(RAIZ / "gerar.py"), "--conferir"],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode == 0:
        ok("MOD-TIER-02", r.stdout.strip())
    else:
        falha("MOD-TIER-02", r.stdout.strip() or r.stderr.strip())


def conferir_projeto(proj, dados):
    conferir_tabela(dados)
    achou_agente = False
    for ferramenta, pasta in PASTAS_AGENTES.items():
        d = proj / pasta
        if not d.is_dir():
            continue
        n4 = dados["ferramentas"][ferramenta]["modelos"]["N4"]
        conhecidos = set(dados["ferramentas"][ferramenta]["modelos"].values())
        for arq in sorted(d.glob("*.md")):
            achou_agente = True
            campos = frontmatter(arq.read_text(encoding="utf-8"))
            modelo = campos.get("model", "")
            rel = arq.relative_to(proj).as_posix()
            if not modelo or modelo == "inherit":
                falha("MOD-DECLARE-01", f"{rel} sem modelo declarado (campo model)")
                continue
            if modelo not in conhecidos:
                aviso("MOD-TIER-02", f"{rel} usa '{modelo}', que não está em niveis.json")
            sensivel = PALAVRAS_SENSIVEIS.search(arq.stem) or "[N4" in campos.get("description", "")
            if sensivel and modelo != n4:
                falha("MOD-FLOOR-01", f"{rel} é agente sensível e usa '{modelo}' (piso N4 = '{n4}')")
    codex = proj / ".codex/agents"
    if codex.is_dir():
        for arq in sorted(codex.glob("*.toml")):
            achou_agente = True
            if not re.search(r'^model\s*=\s*"[^"]+"', arq.read_text(encoding="utf-8"), re.M):
                falha("MOD-DECLARE-01", f"{arq.relative_to(proj).as_posix()} sem 'model ='")
    if achou_agente:
        ok("MOD-DECLARE-01", "agentes do projeto declaram modelo")
    else:
        aviso("MOD-DECLARE-01", "nenhum agente encontrado (rode gerar.py --projeto)")

    for nome in MEMORIAS:
        arq = proj / nome
        if arq.exists():
            linhas = len(arq.read_text(encoding="utf-8").splitlines())
            if linhas > LIMITE_MEMORIA:
                falha("TOK-CTX-02", f"{nome} tem {linhas} linhas (limite {LIMITE_MEMORIA})")
            else:
                ok("TOK-CTX-02", f"{nome} com {linhas} linhas")

    reg = proj / "docs/USO-DE-MODELOS.md"
    if reg.exists():
        ok("MED-LOG-01", "docs/USO-DE-MODELOS.md presente")
    else:
        falha("MED-LOG-01", "falta docs/USO-DE-MODELOS.md (modelo no Kit)")


def main():
    dados = json.loads((RAIZ / "niveis.json").read_text(encoding="utf-8"))
    if len(sys.argv) > 1:
        proj = Path(sys.argv[1]).resolve()
        if not proj.is_dir():
            sys.exit(f"pasta não existe: {proj}")
        print(f"Auditoria de economia de tokens — projeto {proj}\n")
        conferir_projeto(proj, dados)
    else:
        print("Auditoria de economia de tokens — este repositório\n")
        conferir_repositorio(dados)
    for linha in oks + avisos + falhas:
        print(linha)
    print(f"\n{len(oks)} ok · {len(avisos)} aviso(s) · {len(falhas)} falha(s)")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
