#!/usr/bin/env bash
set -euo pipefail
set +x
umask 077

if [[ $# -lt 2 || $# -gt 3 || ( $# -eq 3 && $3 != --con-nmap ) ]]; then
    printf 'Uso: bash %s <raíz-del-repo> <directorio-nuevo-de-evidencia> [--con-nmap]\n' "$0" >&2
    exit 2
fi

adquirir_nmap=0
if [[ ${3:-} == --con-nmap ]]; then
    if ! command -v nmap >/dev/null; then
        printf 'Se necesita Nmap para --con-nmap.\n' >&2
        exit 1
    fi
    adquirir_nmap=1
fi

script_dir=$(cd -- "$(dirname -- "$0")" && pwd)
source "$script_dir/lib/evidencia.bash"
raiz=$(cd -- "$1" && pwd)
mkdir -- "$2"
out=$(cd -- "$2" && pwd)
cd -- "$raiz"

compose=(docker compose -p "sor2-$(basename -- "$out")" -f lab/acceso-recursos/compose.yaml)
secreto=$(mktemp -d)
iniciado=0
export SOR2_ACCESO_HTPASSWD="$secreto/usuarios.htpasswd"
trap '
    if (( iniciado )); then
        capture "$out" compose-down "${compose[@]}" down || true
    fi
    rm -f -- "$SOR2_ACCESO_HTPASSWD"
    rmdir -- "$secreto"
' EXIT

# La clave vive en una variable no exportada; el verificador queda en un directorio privado.
clave=$(openssl rand -hex 24)
{
    printf 'laboratorio:'
    printf '%s\n' "$clave" | openssl passwd -apr1 -stdin
} > "$SOR2_ACCESO_HTPASSWD"
chmod 0644 -- "$SOR2_ACCESO_HTPASSWD"

capture "$out" compose-version docker compose version
capture "$out" curl-version curl --version
if (( adquirir_nmap )); then
    capture "$out" nmap-version nmap --version
fi
capture "$out" compose-config "${compose[@]}" config
iniciado=1
capture "$out" compose-up timeout 180s "${compose[@]}" up -d --wait --wait-timeout 40
capture "$out" compose-ps "${compose[@]}" ps --all
capture "$out" imagen docker image inspect nginx:1.30.7-alpine \
    --format '{{.Id}} {{join .RepoDigests " "}} {{.Os}}/{{.Architecture}}'

services=(s26-recurso-publico s27-recurso-protegido)
estados=(200 401)
fallo=0
documento=lab/acceso-recursos/sitio/README.md
for i in "${!services[@]}"; do
    service=${services[$i]}
    id="S$((26 + i))"
    port=$((18106 + i))
    host="127.0.0.1:$port"
    url="http://$host/README.md"
    dir="$out/$id"
    mkdir -- "$dir"
    printf 'servicio=%s\npeticion=GET %s\n' "$service" "$url" > "$dir/escenario.txt"

    capture "$dir" puerto "${compose[@]}" port "$service" 80
    if [[ $(< "$dir/puerto.stdout.txt") != "$host" ]]; then
        printf '%s: publicación inesperada; no se consulta el puerto\n' "$id" >&2
        fallo=1
        continue
    fi
    capture "$dir" nginx-config "${compose[@]}" exec -T "$service" nginx -T
    capture "$dir" archivo "${compose[@]}" exec -T "$service" sha256sum /srv/recursos/README.md
    curl_control=(curl --disable --noproxy '*' --silent --show-error --max-time 10 --dump-header -)
    capture "$dir" curl-anonimo "${curl_control[@]}" --user-agent SOR2-Control-anonimo \
        --output "$dir/curl-anonimo.cuerpo" "$url"
    if [[ $(awk 'NR == 1 { print $2 }' "$dir/curl-anonimo.stdout.txt") != "${estados[$i]}" ]]; then
        printf '%s: el control anónimo no obtuvo el estado esperado\n' "$id" >&2
        fallo=1
    fi

    if (( i == 0 )); then
        capture "$dir" coincide-documento cmp -s "$dir/curl-anonimo.cuerpo" "$documento" || fallo=1
    else
        capture "$dir" desafio grep -Eiq '^WWW-Authenticate: Basic[[:space:]]' \
            "$dir/curl-anonimo.stdout.txt" || fallo=1
        # curl lee la credencial de stdin. capture guarda el comando, no su entrada.
        printf 'user = "laboratorio:%s"\n' "$clave" |
            capture "$dir" curl-autenticado "${curl_control[@]}" --config - \
                --user-agent SOR2-Control-autenticado --output "$dir/curl-autenticado.cuerpo" "$url"
        unset clave
        if [[ $(awk 'NR == 1 { print $2 }' "$dir/curl-autenticado.stdout.txt") != 200 ]]; then
            printf '%s: el control autenticado no obtuvo HTTP 200\n' "$id" >&2
            fallo=1
        fi
        capture "$dir" coincide-documento cmp -s "$dir/curl-autenticado.cuerpo" "$documento" || fallo=1
    fi
    if (( adquirir_nmap )); then
        capture "$dir" nmap nmap -n -Pn -sT -p "$port" --script '+http-auth' \
            --script-args 'http-auth.path=/README.md' --script-timeout 15s --host-timeout 30s \
            -oX "$dir/nmap.xml" 127.0.0.1 || fallo=1
    fi
    capture "$dir" acceso "${compose[@]}" logs --no-color --timestamps "$service"
done

capture "$out" compose-down "${compose[@]}" down || fallo=1
iniciado=0
exit "$fallo"
