#!/usr/bin/env python3
"""Medição mensal (MED-REVIEW-01): quanto cada modelo e cada nível custou, a partir dos registros locais.

Usa o ccusage (versão fixada em ferramentas.json), que lê os registros que o Claude Code,
o Codex e o Gemini CLI já gravam no computador. Nada é enviado: roda com --offline
(preços em cache) e DO_NOT_TRACK=1.

Uso:
  python medir.py                         mês atual e anterior, Claude Code
  python medir.py --fonte codex           claude | codex | gemini
  python medir.py --desde 20261101        a partir de uma data (AAAAMMDD)
  python medir.py --gravar PROJETO        acrescenta a tabela em PROJETO/docs/USO-DE-MODELOS.md

O que olhar: (1) a fatia do N4/N3 no custo — se o forte faz quase tudo, a tabela de níveis não
está sendo usada; (2) a taxa de leitura de cache — baixa indica sessões trocando de assunto
ou de modelo no meio.
"""
import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FER = json.loads((RAIZ / "ferramentas.json").read_text(encoding="utf-8"))
NIVEIS = json.loads((RAIZ / "niveis.json").read_text(encoding="utf-8"))
MAPA_FONTE = {"claude": "claude-code", "codex": "codex", "gemini": "gemini-cli"}


def nivel_do_modelo(nome, fonte):
    modelos = NIVEIS["ferramentas"][MAPA_FONTE[fonte]]["modelos"]
    achados = [n for n, m in modelos.items() if m.lower() in nome.lower()]
    return max(achados) if achados else "?"  # mesmo modelo em dois níveis: conta no mais alto


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--fonte", default="claude", choices=list(MAPA_FONTE))
    p.add_argument("--desde", default=(dt.date.today().replace(day=1) - dt.timedelta(days=1)).replace(day=1).strftime("%Y%m%d"))
    p.add_argument("--gravar")
    a = p.parse_args()
    # ccusage instalado pelo lock do padrão (instalar.py faz o npm ci); nada de npx baixando na hora
    pj = RAIZ / "ferramentas" / "node" / "node_modules" / "ccusage" / "package.json"
    node = shutil.which("node")
    if not pj.exists() or not node:
        sys.exit("ccusage não instalado: rode python instalar.py --projeto <projeto> (faz o npm ci pelo lock)")
    b = json.loads(pj.read_text(encoding="utf-8")).get("bin")
    entrada = pj.parent / (b if isinstance(b, str) else next(iter(b.values())))
    cmd = [str(Path(node).resolve()), str(entrada), a.fonte, "monthly",
           "--json", "--offline", "--breakdown", "--since", a.desde]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**os.environ, "DO_NOT_TRACK": "1"}, timeout=600, cwd=str(RAIZ))
    try:
        dados = json.loads(r.stdout)
    except json.JSONDecodeError:
        sys.exit("ccusage não devolveu JSON:\n" + (r.stderr or r.stdout)[-500:])

    linhas = [f"### Medição {dt.date.today().isoformat()} ({a.fonte}, desde {a.desde}, ccusage {FER['ccusage']['versao']})", ""]
    for mes in dados.get("monthly", []):
        total = mes.get("totalCost", 0) or 0
        lido = mes.get("cacheReadTokens", 0) or 0
        entrada = lido + (mes.get("cacheCreationTokens", 0) or 0) + (mes.get("inputTokens", 0) or 0)
        linhas += [f"**{mes.get('month')}** — custo estimado US$ {total:,.2f} · leitura de cache {100 * lido / entrada if entrada else 0:.1f}% da entrada", "",
                   "| Modelo | Nível | Custo (US$) | Fatia | Saída (tokens) |", "|---|---|---|---|---|"]
        por_nivel = {}
        for b in sorted(mes.get("modelBreakdowns", []), key=lambda x: -(x.get("cost") or 0)):
            custo = b.get("cost") or 0
            n = nivel_do_modelo(b.get("modelName", ""), a.fonte)
            por_nivel[n] = por_nivel.get(n, 0) + custo
            linhas.append(f"| {b.get('modelName')} | {n} | {custo:,.2f} | {100 * custo / total if total else 0:.1f}% | {b.get('outputTokens', 0):,} |")
        resumo = " · ".join(f"{n}: {100 * c / total:.0f}%" for n, c in sorted(por_nivel.items()) if total)
        linhas += ["", f"Por nível: {resumo}", ""]
    texto = "\n".join(linhas)
    print(texto)
    if a.gravar:
        reg = Path(a.gravar) / "docs" / "USO-DE-MODELOS.md"
        reg.parent.mkdir(parents=True, exist_ok=True)
        antigo = reg.read_text(encoding="utf-8") if reg.exists() else "# Uso de modelos (MED-LOG-01)\n"
        reg.write_text(antigo.rstrip() + "\n\n" + texto + "\n", encoding="utf-8", newline="\n")
        print(f"\ngravado em {reg}")


if __name__ == "__main__":
    main()
