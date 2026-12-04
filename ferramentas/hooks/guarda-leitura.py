#!/usr/bin/env python3
"""Hook PreToolUse do Claude Code (TOK-IO-01): barra a leitura inteira de arquivo grande.

Ler um arquivo de 2 mil linhas para mudar uma função põe o arquivo todo no contexto, e ele
é relido em toda mensagem seguinte. Este hook recusa o Read de arquivo acima do limite
quando não vem com offset/limit, e diz ao agente o caminho barato: achar o trecho com
busca (Grep) ou pelo símbolo (Serena) e ler só aquele intervalo.

Ideia tirada da análise do context-mode (a parte que teve ganho real medido), escrita do zero.
Falha aberta: qualquer erro aqui deixa a leitura passar, nunca trava o trabalho.

Limite: variável GUARDA_LEITURA_BYTES (padrão 40000, cerca de 10 mil tokens).
Exceções: GUARDA_LEITURA_LIVRE com extensões separadas por vírgula (padrão: .md,.json de até 2x o limite).
"""
import json
import os
import sys

LIMITE = int(os.environ.get("GUARDA_LEITURA_BYTES", "40000"))
SEMPRE_LIVRE = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf", ".ipynb"}  # o Read trata à parte


def main():
    try:
        evento = json.load(sys.stdin)
        if evento.get("tool_name") != "Read":
            return
        entrada = evento.get("tool_input", {})
        if entrada.get("offset") or entrada.get("limit"):
            return
        caminho = entrada.get("file_path", "")
        ext = os.path.splitext(caminho)[1].lower()
        if ext in SEMPRE_LIVRE or not os.path.isfile(caminho):
            return
        tamanho = os.path.getsize(caminho)
        if tamanho <= LIMITE:
            return
        with open(caminho, "rb") as f:
            linhas = sum(1 for _ in f)
        motivo = (
            f"Arquivo grande ({tamanho // 1024} KB, {linhas} linhas): leitura inteira barrada para "
            "economizar contexto (TOK-IO-01). Ache o trecho primeiro, com Grep (padrão e -n) "
            "ou pelo símbolo (Serena: get_symbols_overview / find_symbol), e leia só o "
            "intervalo com offset e limit. Se precisar mesmo do arquivo inteiro, leia em partes."
        )
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": motivo,
        }}, ensure_ascii=True))  # ASCII: o console do Windows não estraga acento
    except Exception:
        return  # falha aberta


if __name__ == "__main__":
    main()
