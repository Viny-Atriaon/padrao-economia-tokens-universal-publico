#!/usr/bin/env python3
"""Trava de segurança na frente do hook do rtk no Claude Code.

Problema encontrado no teste (rtk v1.2.1, 04/12/2026): quando nenhuma regra 'ask' ou 'deny'
do Claude Code casa com o comando, `rtk hook claude` devolve permissionDecision "allow".
Isso aprova sozinho comandos como `git push`, `git checkout -- .` e `git branch -D`, que
o Claude Code normalmente perguntaria. Economia de tokens não pode custar a confirmação.

O que este script faz: chama o rtk, mantém a reescrita do comando (é ela que economiza
tokens) e só deixa o "allow" passar para comandos de leitura pura do git e do ls, sem
encadeamento nem redirecionamento. Para todo o resto tira o "allow", e o Claude Code
decide como sempre decidiu (pergunta, ou segue as regras do usuário).

Falha fechada para a permissão e aberta para o trabalho: qualquer erro aqui não devolve
nada, e o comando segue sem reescrita, pelo fluxo normal de permissão.

Uso no hook: python rtk-seguro.py CAMINHO_DO_RTK
"""
import json
import re
import subprocess
import sys

LEITURA = re.compile(r"^\s*(git\s+(status|log|diff|show)\b|ls\b|pwd\s*$)")
PERIGOSO = re.compile(r"[;&|<>`]|\$\(|--output|-o\s|\bxargs\b")


def main():
    try:
        entrada = sys.stdin.buffer.read()
        r = subprocess.run([sys.argv[1], "hook", "claude"], input=entrada,
                           capture_output=True, timeout=15)
        texto = r.stdout.decode("utf-8", "replace").strip()
        if r.returncode != 0 or not texto:
            return
        saida = json.loads(texto)
        hso = saida.get("hookSpecificOutput", {})
        original = json.loads(entrada.decode("utf-8", "replace")).get("tool_input", {}).get("command", "")
        if hso.get("permissionDecision") == "allow":
            if not (LEITURA.match(original) and not PERIGOSO.search(original)):
                hso.pop("permissionDecision", None)
                hso["permissionDecisionReason"] = "rtk reescreveu para economizar tokens; permissão segue o fluxo normal"
        sys.stdout.write(json.dumps(saida, ensure_ascii=True))
    except Exception:
        return


if __name__ == "__main__":
    main()
