#!/bin/bash
#
# Junta os resultados dos engines formais e decide, por prova, se o
# repositório passa. Roda de qualquer pasta:
#
#   bash formal/aggregate.sh <pasta com os arquivos result-<engine>.tsv>
#
# Cada engine grava result-<engine>.tsv (veja formal/run.py): uma linha
# por prova, com o id, o veredito esperado (pass ou fail), o veredito do
# engine (pass, fail, error ou skip), o código de saída do sby, os
# milissegundos e o rótulo. Um error (sem veredito: tempo esgotado,
# queda) e um skip (prova que o engine não faz) não são respostas. Para
# cada prova:
#
#   nenhum engine respondeu                -> FAIL (ninguém decidiu)
#   um engine disse pass e outro fail      -> FAIL (os engines discordam)
#   os engines concordam e diferem do esperado -> FAIL
#   caso contrário                         -> ok
#
# A tabela de provas por engines vai para a saída padrão e, quando
# definida, para $GITHUB_STEP_SUMMARY. O código de saída é 0 quando toda
# prova está ok e 1 caso contrário, também quando não há arquivo de
# resultado.
set -euo pipefail

# Uma passada do awk sobre todos os arquivos: o engine é o nome do
# arquivo entre "result-" e ".tsv". Escreve a tabela na saída padrão e
# sai com 1 quando alguma prova falha.
AWK_PROGRAM="$(
  cat <<'AWK'
  FNR == 1 {
    engine = FILENAME
    sub(/^.*result-/, "", engine); sub(/\.tsv$/, "", engine)
    engines[++n_engines] = engine
  }
  {
    id = $1
    if (!(id in seen)) {
      seen[id] = 1; order[++n_ids] = id; label[id] = $6
    }
    wanted[id] = $2
    verdict[id, engine] = $3
    ms[id, engine] = $5
  }
  END {
    failed = 0
    printf "| proof |"
    for (e = 1; e <= n_engines; e++) printf " %s |", engines[e]
    printf " wanted | result |\n|:---|"
    for (e = 1; e <= n_engines; e++) printf ":---:|"
    printf ":---:|:---|\n"
    for (i = 1; i <= n_ids; i++) {
      id = order[i]; pass = 0; fail = 0
      printf "| %s |", id
      for (e = 1; e <= n_engines; e++) {
        v = ((id, engines[e]) in verdict) ? verdict[id, engines[e]] : "error"
        if (v == "pass") pass++
        else if (v == "fail") fail++
        printf " %s |", v
      }
      if (pass + fail == 0) result = "FAIL: no engine answered"
      else if (pass > 0 && fail > 0) result = "FAIL: the engines disagree"
      else if ((pass > 0 ? "pass" : "fail") != wanted[id])
        result = "FAIL: wanted " wanted[id]
      else result = "ok"
      if (result != "ok") failed++
      printf " %s | %s |\n", wanted[id], result
    }
    printf "\n%d proofs, %d engines, %d failed\n", n_ids, n_engines, failed
    exit(failed > 0 ? 1 : 0)
  }
AWK
)"
readonly AWK_PROGRAM

# Arquivo temporário do relatório, global para o trap de saída enxergá-lo.
report=""

#######################################
# Decide, a partir dos resultados dos engines, se as provas passam.
# Globals:
#   GITHUB_STEP_SUMMARY
# Arguments:
#   Pasta com os arquivos result-<engine>.tsv.
# Outputs:
#   Tabela de provas na saída padrão e, se definido, no resumo do passo.
# Returns:
#   0 se toda prova está ok, 1 caso contrário.
#######################################
main() {
  local dir="${1:?usage: aggregate.sh <directory>}"
  local -a files
  mapfile -t files < <(find "$dir" -type f -name 'result-*.tsv' | sort)
  if ((${#files[@]} == 0)); then
    echo "formal: no result-<engine>.tsv in $dir, so no engine ran" >&2
    return 1
  fi

  local status=0
  report="$(mktemp)"
  trap 'rm -f "$report"' EXIT

  awk -F'\t' "$AWK_PROGRAM" "${files[@]}" >"$report" || status=$?

  cat "$report"
  if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
    {
      echo "### formal"
      echo
      cat "$report"
    } >>"$GITHUB_STEP_SUMMARY"
  fi
  if ((status != 0)); then
    echo "formal: FAILED (some proof has no answer, or the engines" \
      "disagree, or they differ from the wanted verdict)" >&2
    return 1
  fi
  echo "formal: every proof was decided and agrees with what is wanted"
}

main "$@"
