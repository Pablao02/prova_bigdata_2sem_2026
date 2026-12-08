#!/usr/bin/env bash
# Interface de execução do pipeline e dos estágios individuais.
set -euo pipefail

erro() {
    echo "run.sh: $1" >&2
    echo "uso: run.sh pipeline --input <caminho> --output <caminho>" >&2
    echo "     run.sh api --input <caminho> [--port <porta>]" >&2
    echo "     run.sh <estagio> [parametros...]" >&2
    exit 2
}

# Raiz do projeto, independentemente do diretório atual.
# Caminhos relativos nos parâmetros são resolvidos a partir dela.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

[[ $# -ge 1 ]] || erro "informe o estágio"
STAGE="$1"
shift

# Só aceita os 11 estágios oficiais (charts.py é auxiliar)
case "$STAGE" in
    wordcount|stream|nosql|rdd|sql|ml|nlp|dw|viz|pipeline|api) ;;
    *) erro "estágio inexistente: $STAGE" ;;
esac
[[ -f "src/$STAGE.py" ]] || erro "script não encontrado: src/$STAGE.py"

# --output é sempre um arquivo, nunca uma pasta
anterior=""
for arg in "$@"; do
    if [[ "$anterior" == "--output" && ( -d "$arg" || "$arg" == */ ) ]]; then
        erro "--output deve ser um arquivo, não uma pasta: $arg"
    fi
    anterior="$arg"
done

# pipeline e api: valida os parâmetros
if [[ "$STAGE" == "pipeline" || "$STAGE" == "api" ]]; then
    input=""
    output=""
    port="8000"
    while [[ $# -gt 0 ]]; do
        case "$STAGE:$1" in
            pipeline:--input|pipeline:--output|api:--input|api:--port) ;;
            *) erro "parâmetro desconhecido para $STAGE: $1" ;;
        esac
        [[ $# -ge 2 && -n "$2" && "$2" != --* ]] || erro "falta o valor de $1"
        case "$1" in
            --input)  input="$2" ;;
            --output) output="$2" ;;
            --port)   port="$2" ;;
        esac
        shift 2
    done
    [[ -n "$input" ]] || erro "$STAGE exige --input"
    [[ -e "$input" ]] || erro "entrada não encontrada: $input"
    [[ "$STAGE" != "pipeline" || -d "$input" ]] || erro "--input do pipeline deve ser uma pasta: $input"
    if [[ "$STAGE" == "pipeline" ]]; then
        [[ -n "$output" ]] || erro "pipeline exige --output"
        set -- --input "$input" --output "$output"
    else
        [[ "$port" =~ ^[0-9]{1,5}$ ]] && (( 10#$port >= 1 && 10#$port <= 65535 )) \
            || erro "porta inválida: $port"
        set -- --input "$input" --port "$port"
    fi
fi

case "$STAGE" in
    rdd|stream|sql) runner="spark-submit" ;;
    *)              runner="python3" ;;
esac

# exec repassa o código de saída e os sinais do processo
exec "$runner" "src/$STAGE.py" "$@"
