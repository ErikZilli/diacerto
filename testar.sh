#!/bin/sh
# Roda a suíte em partes independentes ao mesmo tempo: os testes sem banco, os de SQLite e os de PostgreSQL,
# os dois últimos divididos por arquivo. As partes juntas cobrem todos os testes.
# Uso: sh testar.sh [opções do pytest]. PARTES=1 divide só por banco, para máquina com pouca memória.
cd "$(dirname "$0")" || exit 1
PY=.venv/Scripts/python
[ -x "$PY" ] || PY=.venv/bin/python
PARTES=${PARTES:-4}
saida=$(mktemp -d)
processos=""
rodar() { # nome, filtro, arquivos e opções
  nome=$1 filtro=$2
  shift 2
  "$PY" -m pytest -p no:cacheprovider -k "$filtro" "$@" >"$saida/$nome" 2>&1 &
  processos="$processos $!"
}
rodar 0 "not sqlite and not pgsql" "$@"
n=1
while [ "$n" -le "$PARTES" ]; do
  # do maior para o menor, um para cada parte: ficam parecidas
  arquivos=$(ls -S tests/test_*.py | awk -v n="$n" -v t="$PARTES" 'NR % t == n % t')
  # shellcheck disable=SC2086  # um argumento por arquivo
  rodar "1-$n" "sqlite" $arquivos "$@"
  # shellcheck disable=SC2086
  rodar "2-$n" "pgsql and not sqlite" $arquivos "$@"
  n=$((n + 1))
done
erro=0
for processo in $processos; do wait "$processo" || erro=1; done
cat "$saida"/*
rm -r "$saida"
exit $erro
