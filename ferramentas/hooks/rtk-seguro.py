#!/usr/bin/env python3
"""Trava de segurança na frente do hook do rtk no Claude Code.

Problema encontrado no teste (rtk v1.2.1, 04/12/2026): quando nenhuma regra 'ask' ou 'deny'
do Claude Code casa com o comando, `rtk hook claude` devolve permissionDecision "allow".
Isso aprova sozinho comandos como `git push`, `git checkout -- .` e `git branch -D`, que
o Claude Code normalmente perguntaria. Economia de tokens não pode custar a confirmação.

O que este script faz: chama o rtk, mantém a reescrita do comando (é ela que economiza
tokens) e só deixa o "allow" passar para leitura pura dentro do projeto (git status/log/
diff/show, ls, pwd), conferida por lista branca de caracteres e de opções. Para todo o resto tira o "allow", e o Claude Code
decide como sempre decidiu (pergunta, ou segue as regras do usuário).

Falha fechada para a permissão e aberta para o trabalho: qualquer erro aqui não devolve
nada, e o comando segue sem reescrita, pelo fluxo normal de permissão.

Uso no hook: python rtk-seguro.py CAMINHO_DO_RTK
"""
import json
import re
import subprocess
import sys

# Lista BRANCA, não negra (achado da revisão de segurança: quebra de linha, $VAR e aspas
# passavam pela lista negra). O comando inteiro só pode ter estes caracteres: nada de
# quebra de linha, ; & | < > $ ` aspas, chaves ou parênteses.
CARACTERES = re.compile(r"[A-Za-z0-9 _.,=:@^~/+-]+")
INICIOS = (("git", "status"), ("git", "log"), ("git", "diff"), ("git", "show"), ("ls",), ("pwd",))
# opções que leem fora do projeto, rodam programa externo ou gravam arquivo
PROIBIDAS = ("--no-index", "--ext-diff", "--textconv", "--output", "-o", "--exec", "-c")


def leitura_pura(cmd):
    if not CARACTERES.fullmatch(cmd):
        return False
    partes = cmd.split()
    inicio = next((i for i in INICIOS if tuple(partes[:len(i)]) == i), None)
    if not inicio:  # casa a palavra inteira: "git show-ref" e "ls-x" não passam
        return False
    for arg in partes[len(inicio):]:
        if arg.split("=")[0] in PROIBIDAS or arg.startswith(("/", "~")) or ".." in arg \
                or re.match(r"[A-Za-z]:", arg):  # caminho absoluto, home, subir pasta, letra de unidade
            return False
    return True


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
            if not leitura_pura(original):
                hso.pop("permissionDecision", None)
                hso["permissionDecisionReason"] = "rtk reescreveu para economizar tokens; permissão segue o fluxo normal"
        sys.stdout.write(json.dumps(saida, ensure_ascii=True))
    except Exception:
        return


if __name__ == "__main__":
    main()
