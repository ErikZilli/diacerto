#!/bin/sh
# Roda a suíte em três partes independentes ao mesmo tempo: sem banco, SQLite e PostgreSQL.
# As três juntas cobrem todos os testes. Uso: sh testar.sh [opções do pytest]
cd "$(dirname "$0")" || exit 1
PY=.venv/Scripts/python
[ -x "$PY" ] || PY=.venv/bin/python
saida=$(mktemp -d)
"$PY" -m pytest -p no:cacheprovider -k "not sqlite and not pgsql" "$@" >"$saida/1" 2>&1 & a=$!
"$PY" -m pytest -p no:cacheprovider -k "sqlite" "$@" >"$saida/2" 2>&1 & b=$!
"$PY" -m pytest -p no:cacheprovider -k "pgsql and not sqlite" "$@" >"$saida/3" 2>&1 & c=$!
erro=0
wait $a || erro=1
wait $b || erro=1
wait $c || erro=1
cat "$saida/1" "$saida/2" "$saida/3"
rm -r "$saida"
exit $erro
