#!/usr/bin/env python3
"""Guarda de saída (TOK-IO-04): saída grande fica no disco, o agente recebe só o que importa.

Ideia: o log inteiro de um teste ou build não deve entrar no contexto do modelo, porque
ele é relido em toda mensagem seguinte. Este script roda o comando, guarda a saída completa
em .saida/ (com índice de busca local), e devolve um resumo curto. Depois o agente busca
só o trecho de que precisa.

Tudo local: nada é enviado para fora e nenhum código é executado além do comando pedido.

Uso:
  python saida.py rodar -- npm test             roda, guarda e resume
  python saida.py buscar "TypeError"            busca em todas as saídas guardadas
  python saida.py buscar "timeout" --id 3       busca só na saída 3
  python saida.py ver 3 120 160                 mostra as linhas 120 a 160 da saída 3
  python saida.py lista                         lista as saídas guardadas
  python saida.py limpar --dias 7               apaga saídas com mais de 7 dias

Variáveis: SAIDA_ULTIMAS (padrão 25 linhas finais), SAIDA_ERROS (padrão 30 linhas de erro).
"""
import argparse
import datetime as dt
import os
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

PASTA = Path(os.environ.get("SAIDA_PASTA", ".saida"))
BLOCO = 20  # linhas por trecho indexado
PADRAO_ERRO = re.compile(
    r"error|erro|fail|falh|exception|traceback|panic|fatal|assert|✗|✕|×|not ok|denied|refused",
    re.I)


def banco():
    PASTA.mkdir(exist_ok=True)
    gi = PASTA / ".gitignore"
    if not gi.exists():
        gi.write_text("*\n", encoding="utf-8")  # a pasta inteira fica fora do git
    con = sqlite3.connect(PASTA / "indice.db")
    con.execute("CREATE TABLE IF NOT EXISTS saidas (id INTEGER PRIMARY KEY, quando TEXT, comando TEXT, codigo INTEGER, linhas INTEGER)")
    try:
        con.execute("CREATE VIRTUAL TABLE IF NOT EXISTS trechos USING fts5(saida_id UNINDEXED, linha_ini UNINDEXED, texto)")
        fts = True
    except sqlite3.OperationalError:  # SQLite sem FTS5: cai para busca simples
        con.execute("CREATE TABLE IF NOT EXISTS trechos (saida_id INTEGER, linha_ini INTEGER, texto TEXT)")
        fts = False
    return con, fts


def rodar(cmd):
    if not cmd:
        sys.exit("informe o comando depois de --")
    con, _ = banco()
    usar_shell = len(cmd) == 1  # um texto só ("npm test && npm run lint") vai pelo shell
    try:
        r = subprocess.run(cmd[0] if usar_shell else cmd, shell=usar_shell,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        texto, codigo = r.stdout.decode("utf-8", "replace"), r.returncode
    except FileNotFoundError as e:
        texto, codigo = f"comando não encontrado: {e}", 127
    linhas = texto.splitlines()
    cur = con.execute("INSERT INTO saidas (quando, comando, codigo, linhas) VALUES (?,?,?,?)",
                      (dt.datetime.now().isoformat(timespec="seconds"), " ".join(cmd), codigo, len(linhas)))
    sid = cur.lastrowid
    (PASTA / f"{sid}.log").write_text("\n".join(linhas) + "\n", encoding="utf-8", newline="\n")
    for i in range(0, len(linhas), BLOCO):
        con.execute("INSERT INTO trechos (saida_id, linha_ini, texto) VALUES (?,?,?)",
                    (sid, i + 1, "\n".join(linhas[i:i + BLOCO])))
    con.commit()

    ultimas = int(os.environ.get("SAIDA_ULTIMAS", "25"))
    max_erros = int(os.environ.get("SAIDA_ERROS", "30"))
    print(f"== saída {sid}: código {codigo}, {len(linhas)} linhas (completa em {PASTA}/{sid}.log) ==")
    if len(linhas) <= ultimas + 10:
        print(texto.rstrip())
    else:
        erros = [(n, l) for n, l in enumerate(linhas, 1) if PADRAO_ERRO.search(l)]
        if erros:
            print(f"-- {len(erros)} linha(s) com erro/falha (mostrando até {max_erros}) --")
            for n, l in erros[:max_erros]:
                print(f"{n}: {l[:300]}")
        print(f"-- últimas {ultimas} linhas --")
        print("\n".join(l[:300] for l in linhas[-ultimas:]))
        print(f"-- mais: python {Path(__file__).name} buscar \"termo\" --id {sid}  |  ver {sid} INI FIM --")
    sys.exit(codigo)


def buscar(termo, sid, limite):
    con, fts = banco()
    if fts:
        consulta = '"' + termo.replace('"', '""') + '"'  # frase literal, sem sintaxe FTS
        sql = "SELECT saida_id, linha_ini, texto FROM trechos WHERE trechos MATCH ?"
        args = [consulta]
        if sid:
            sql += " AND saida_id = ?"
            args.append(sid)
        sql += " ORDER BY bm25(trechos) LIMIT ?"
    else:
        sql = "SELECT saida_id, linha_ini, texto FROM trechos WHERE texto LIKE ?"
        args = [f"%{termo}%"]
        if sid:
            sql += " AND saida_id = ?"
            args.append(sid)
        sql += " ORDER BY saida_id DESC LIMIT ?"
    args.append(limite)
    achou = False
    for s, ini, texto in con.execute(sql, args):
        achou = True
        # só as linhas do trecho que contêm o termo, com 2 de contexto
        partes = texto.splitlines()
        alvo = [i for i, l in enumerate(partes) if termo.lower() in l.lower()] or [0]
        vistas = sorted({j for i in alvo for j in range(max(0, i - 2), min(len(partes), i + 3))})
        print(f"-- saída {s}, linhas {ini}–{ini + len(partes) - 1} --")
        for j in vistas:
            print(f"{ini + j}: {partes[j][:300]}")
    if not achou:
        print("nada encontrado")


def ver(sid, ini, fim):
    arq = PASTA / f"{sid}.log"
    if not arq.exists():
        sys.exit(f"saída {sid} não existe")
    linhas = arq.read_text(encoding="utf-8").splitlines()
    fim = min(fim, ini + 200, len(linhas))  # teto de 200 linhas por leitura
    for n in range(ini, fim + 1):
        print(f"{n}: {linhas[n - 1][:300]}")


def lista():
    for s, quando, cmd, cod, n in banco()[0].execute("SELECT * FROM saidas ORDER BY id DESC LIMIT 20"):
        print(f"{s:>4}  {quando}  código {cod:<4} {n:>6} linhas  {cmd[:80]}")


def limpar(dias):
    con, _ = banco()
    corte = (dt.datetime.now() - dt.timedelta(days=dias)).isoformat()
    ids = [r[0] for r in con.execute("SELECT id FROM saidas WHERE quando < ?", (corte,))]
    for s in ids:
        (PASTA / f"{s}.log").unlink(missing_ok=True)
        con.execute("DELETE FROM trechos WHERE saida_id = ?", (s,))
        con.execute("DELETE FROM saidas WHERE id = ?", (s,))
    con.commit()
    print(f"{len(ids)} saída(s) apagada(s)")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    argv = sys.argv[1:]
    if argv[:1] == ["rodar"]:
        resto = argv[1:]
        if resto[:1] == ["--"]:
            resto = resto[1:]
        return rodar(resto)
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="acao", required=True)
    b = sub.add_parser("buscar"); b.add_argument("termo"); b.add_argument("--id", type=int); b.add_argument("--limite", type=int, default=5)
    v = sub.add_parser("ver"); v.add_argument("id", type=int); v.add_argument("ini", type=int); v.add_argument("fim", type=int)
    sub.add_parser("lista")
    lp = sub.add_parser("limpar"); lp.add_argument("--dias", type=int, default=7)
    a = p.parse_args(argv)
    if a.acao == "buscar":
        buscar(a.termo, a.id, a.limite)
    elif a.acao == "ver":
        ver(a.id, a.ini, a.fim)
    elif a.acao == "lista":
        lista()
    else:
        limpar(a.dias)


if __name__ == "__main__":
    main()
