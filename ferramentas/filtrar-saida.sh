#!/usr/bin/env bash
# TOK-IO-04: roda um comando e devolve só o que interessa ao agente.
# Uso: bash ferramentas/filtrar-saida.sh npm test
#      LINHAS=60 bash ferramentas/filtrar-saida.sh pytest -q
# Mostra: linhas com erro/falha (até 40) + as últimas $LINHAS linhas + o código de saída.
# A saída completa fica em .saida-completa.log para quem precisar abrir.
set -u
LINHAS="${LINHAS:-30}"
LOG=".saida-completa.log"
"$@" >"$LOG" 2>&1
codigo=$?
total=$(wc -l <"$LOG")
echo "== $* (código $codigo, $total linhas; completa em $LOG) =="
if [ "$codigo" -ne 0 ]; then
  echo "-- linhas com erro --"
  grep -n -i -E "error|erro|fail|falh|exception|traceback|✗|✕" "$LOG" | head -40
fi
echo "-- últimas $LINHAS linhas --"
tail -n "$LINHAS" "$LOG"
exit "$codigo"
