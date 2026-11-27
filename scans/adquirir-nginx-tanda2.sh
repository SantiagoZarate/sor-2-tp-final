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

capture() {
    local dir=$1 name=$2 status=0
    shift 2
    {
        printf 'utc=%s\n' "$(date -u +%FT%TZ)"
        printf 'cwd=%q\n' "$PWD"
        printf 'comando:'
        printf ' %q' "$@"
        printf '\n'
    } > "$dir/$name.comando.txt"
    "$@" > "$dir/$name.stdout.txt" 2> "$dir/$name.stderr.txt" || status=$?
    printf '%s\n' "$status" > "$dir/$name.exit.txt"
    return "$status"
}

# Los endpoints del laboratorio son fijos; no se aceptan destinos externos.
tls_cert=lab/nginx-tls/certs/localhost.crt
http=(docker compose -f lab/nginx-identificacion/compose.yaml)
tls=(docker compose -f lab/nginx-tls/compose.yaml)
capture "$out" nmap-version nmap --version
capture "$out" openssl-version openssl version
capture "$out" curl-version curl --version
capture "$out" compose-version docker compose version
capture "$out" sitio stat -c '%a %n' lab/nginx-escenarios/sitio lab/nginx-escenarios/sitio/index.html
capture "$out" certificado bash lab/nginx-tls/generar-certificado.sh
capture "$out" certificado-inventario openssl x509 -in "$tls_cert" -noout \
    -subject -dates -ext subjectAltName -fingerprint -sha256
cp -- "$tls_cert" "$out/localhost.crt"
capture "$out" compose-http-up "${http[@]}" up -d
capture "$out" compose-tls-up "${tls[@]}" up -d
capture "$out" compose-http-ps "${http[@]}" ps
capture "$out" compose-tls-ps "${tls[@]}" ps
capture "$out" imagen docker image inspect nginx:1.30.7-alpine \
    --format '{{.Id}} {{join .RepoDigests " "}} {{.Os}}/{{.Architecture}}'

services=(s07-banner-completo s08-banner-sin-version s09-tls12-y-13 s10-tls13)
failed=0
for i in "${!services[@]}"; do
    service=${services[$i]}
    printf -v id 'S%02d' "$((7 + i))"
    port=$((18087 + i))
    dir="$out/$id"
    mkdir -- "$dir"
    if (( i < 2 )); then
        compose=("${http[@]}")
        internal=80
        url="http://127.0.0.1:$port/"
        curl_tls=()
    else
        compose=("${tls[@]}")
        internal=443
        url="https://localhost:$port/"
        curl_tls=(--cacert "$tls_cert" --resolve "localhost:$port:127.0.0.1")
    fi
    printf 'servicio=%s\norigen=%s\n' "$service" "$url" > "$dir/escenario.txt"

    if ! capture "$dir" puerto "${compose[@]}" port "$service" "$internal" ||
       [[ $(< "$dir/puerto.stdout.txt") != "127.0.0.1:$port" ]] ||
       ! capture "$dir" nginx-config "${compose[@]}" exec -T "$service" nginx -T ||
       ! capture "$dir" nginx-version "${compose[@]}" exec -T "$service" nginx -v; then
        printf '%s: falló el inventario del servicio; revisar la evidencia\n' "$id" >&2
        failed=1
        continue
    fi
    if ! capture "$dir" curl curl --noproxy '*' --fail --silent --show-error \
        --retry 2 --retry-connrefused --max-time 10 --dump-header - --output /dev/null \
        "${curl_tls[@]}" "$url"; then
        printf '%s: falló el control HTTP(S); revisar la evidencia\n' "$id" >&2
        failed=1
    fi
    if (( i < 2 )); then
        if ! capture "$dir" nmap nmap -n -Pn -sT -sV --version-light \
            --host-timeout 45s -p "$port" -oX "$dir/nmap.xml" 127.0.0.1 ||
           [[ ! -s "$dir/nmap.xml" ]]; then
            printf '%s: no se obtuvo XML de Nmap; revisar la evidencia\n' "$id" >&2
            failed=1
        fi
    else
        # Un fallo TLS es un resultado por interpretar, no se descarta su salida.
        for prot in tls1_2 tls1_3; do
            capture "$dir" "$prot" timeout 10s openssl s_client -brief "-$prot" \
                -connect "127.0.0.1:$port" -servername localhost \
                -verify_hostname localhost -verify_return_error -CAfile "$tls_cert" \
                < /dev/null || true
        done
    fi
    printf '%s: evidencia guardada\n' "$id"
done
exit "$failed"
