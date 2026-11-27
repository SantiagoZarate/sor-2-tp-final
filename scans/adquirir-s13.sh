#!/usr/bin/env bash
set -euo pipefail
umask 077

if [[ $# -ne 3 ]]; then
    printf 'Uso: bash %s <preparar|externa|inventario> <raíz-del-repo> <dir-de-corrida>\n' "$0" >&2
    exit 2
fi

fase=$1
raiz=$(cd -- "$2" && pwd)
if [[ "$fase" == preparar ]]; then
    mkdir -- "$3"
fi
out=$(cd -- "$3" && pwd)
cd -- "$raiz"
compose=(docker compose -f lab/http-evidencia-limitada/compose.yaml)
evidencia="$out/S13"
externa="$evidencia/externa"
inventario="$evidencia/inventario"

capture() {
    local dir=$1 name=$2 status=0
    shift 2
    {
        printf 'utc=%s\ncwd=%q\ncomando:' "$(date -u +%FT%TZ)" "$PWD"
        printf ' %q' "$@"
        printf '\n'
    } > "$dir/$name.comando.txt"
    "$@" > "$dir/$name.stdout.txt" 2> "$dir/$name.stderr.txt" || status=$?
    printf '%s\n' "$status" > "$dir/$name.exit.txt"
    return "$status"
}

case "$fase" in
preparar)
    mkdir -- "$evidencia" "$evidencia/preparacion"
    capture "$evidencia/preparacion" compose-config "${compose[@]}" config --quiet
    capture "$evidencia/preparacion" compose-up "${compose[@]}" up -d
    ;;
externa)
    mkdir -- "$externa"
    # Solo el endpoint HTTP expuesto, sin comandos de Docker ni datos de topología.
    capture "$externa" nmap-version nmap --version
    capture "$externa" curl curl --noproxy '*' --fail --silent --show-error \
        --retry 3 --retry-all-errors --max-time 10 --dump-header - \
        --output "$externa/curl.cuerpo.html" http://127.0.0.1:18093/
    capture "$externa" nmap nmap -n -Pn -sT -sV --version-light \
        --host-timeout 45s -p 18093 -oX "$externa/nmap.xml" 127.0.0.1
    capture "$externa" revision python3 verification/revisar-frontal-s13.py "$externa"
    ;;
inventario)
    if [[ ! -s "$externa/revision.stdout.txt" || $(< "$externa/revision.exit.txt") != 0 ]]; then
        printf 'Primero registrá la revisión externa de esta corrida.\n' >&2
        exit 2
    fi
    mkdir -- "$inventario"
    capture "$inventario" compose-ps "${compose[@]}" ps
    capture "$inventario" puerto-frontal "${compose[@]}" port s13-frontal 80
    [[ $(< "$inventario/puerto-frontal.stdout.txt") == '127.0.0.1:18093' ]]
    capture "$inventario" frontal-config "${compose[@]}" exec -T s13-frontal nginx -T
    capture "$inventario" frontal-version "${compose[@]}" exec -T s13-frontal nginx -v
    capture "$inventario" origen-version "${compose[@]}" exec -T s13-origen httpd -v
    ;;
*)
    printf 'Fase desconocida: %s\n' "$fase" >&2
    exit 2
    ;;
esac
