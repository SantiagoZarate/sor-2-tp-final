#!/usr/bin/env bash
set -euo pipefail
umask 077

if [[ $# -ne 2 ]]; then
    printf 'Uso: bash %s <raíz-del-repo> <directorio-nuevo-de-evidencia>\n' "$0" >&2
    exit 2
fi

raiz=$(cd -- "$1" && pwd)
mkdir -- "$2"
out=$(cd -- "$2" && pwd)
cd -- "$raiz"
compose=(docker compose -f lab/http-con-proxy/compose.yaml)
services=(s11-apache-directo s12-nginx-proxy)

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

capture "$out" compose-config "${compose[@]}" config
capture "$out" compose-up "${compose[@]}" up -d
capture "$out" compose-ps "${compose[@]}" ps
capture "$out" nmap-version nmap --version
capture "$out" curl-version curl --version

failed=0
for i in "${!services[@]}"; do
    service=${services[$i]}
    port=$((18091 + i))
    id="S$((11 + i))"
    url="http://127.0.0.1:$port/"
    dir="$out/$id"
    mkdir -- "$dir"
    printf 'servicio=%s\norigen=%s\n' "$service" "$url" > "$dir/escenario.txt"

    if ! capture "$dir" puerto "${compose[@]}" port "$service" 80 ||
       [[ $(< "$dir/puerto.stdout.txt") != "127.0.0.1:$port" ]]; then
        printf '%s: el puerto no coincide con el alcance del laboratorio\n' "$id" >&2
        failed=1
        continue
    fi
    if (( i == 0 )); then
        cli=httpd
        inventory=(-S)
    else
        cli=nginx
        inventory=(-T)
    fi
    if ! capture "$dir" inventario "${compose[@]}" exec -T "$service" "$cli" "${inventory[@]}" ||
       ! capture "$dir" version "${compose[@]}" exec -T "$service" "$cli" -v ||
       ! capture "$dir" curl curl --noproxy '*' --fail --silent --show-error \
            --retry 3 --retry-connrefused --max-time 10 --dump-header - \
            --output "$dir/curl.cuerpo.html" "$url" ||
       ! capture "$dir" cuerpo-sha256 sha256sum "$dir/curl.cuerpo.html"; then
        printf '%s: falló el inventario o la comprobación HTTP\n' "$id" >&2
        failed=1
        continue
    fi
    # Solo identificación de servicio en estos dos puertos de loopback.
    if ! capture "$dir" nmap nmap -n -Pn -sT -sV --version-light \
            --host-timeout 45s -p "$port" -oX "$dir/nmap.xml" 127.0.0.1 ||
       [[ ! -s "$dir/nmap.xml" ]]; then
        printf '%s: no se obtuvo XML de Nmap\n' "$id" >&2
        failed=1
    fi
done

if [[ -s "$out/S11/curl.cuerpo.html" && -s "$out/S12/curl.cuerpo.html" ]]; then
    capture "$out" comparar-cuerpos cmp -- "$out/S11/curl.cuerpo.html" "$out/S12/curl.cuerpo.html" || failed=1
fi
exit "$failed"
