#!/usr/bin/env bash
# Tanda de métodos HTTP anunciados frente a efectivos: S28–S31.
# Compatible con Bash 3.2 (macOS) y con Bash 5 (Debian).
set -euo pipefail
umask 077

if [[ $# -ne 2 ]]; then
    printf 'Uso: bash %s <raíz-del-repo> <directorio-nuevo-de-evidencia>\n' "$0" >&2
    exit 2
fi

script_dir=$(cd -- "$(dirname -- "$0")" && pwd)
source "$script_dir/lib/evidencia.bash"

raiz=$(cd -- "$1" && pwd)
nikto_bin=${NIKTO_BIN:-$(command -v nikto)}
nikto_prefix=$(cd -- "${NIKTO_PREFIX:-/opt/homebrew/Cellar/nikto/2.6.1_1}" && pwd)
nikto_db=$(cd -- "${NIKTO_DB:-/opt/homebrew/var/nikto/databases}" && pwd)
nmap_image=${NMAP_IMAGE:-instrumentisto/nmap@sha256:96f6ed194519b62421a1a1c57809e65a7f94d2aa1c8c25676f247e5e148c0827}
mkdir -- "$2"
out=$(cd -- "$2" && pwd)
corrida=$(basename -- "$out")
cd -- "$raiz"

# Límite de tiempo portable (macOS no trae timeout): la alarma sobrevive al exec.
con_limite() {
    local segundos=$1
    shift
    perl -e '$s = shift; alarm $s; exec { $ARGV[0] } @ARGV or die "exec: $!\n"' "$segundos" "$@"
}

runtime=$(mktemp -d)
limpiar_runtime() { rm -f -- "$runtime/nikto.conf"; rmdir -- "$runtime"; }
trap limpiar_runtime EXIT

# Configuración propia: sin actualizaciones y solo los plugins de la familia.
cat > "$runtime/nikto.conf" <<EOF
EXECDIR=$nikto_prefix
PLUGINDIR=$nikto_prefix/share/nikto/plugins
DBDIR=$nikto_db
TEMPLATEDIR=$nikto_prefix/share/nikto/templates
DOCDIR=$nikto_prefix/share/doc/nikto
NIKTODTD=templates/nikto.dtd
DEFAULTHTTPVER=1.1
UPDATES=no
CHECKMETHODS=GET
FAILURES=20
LW_SSL_ENGINE=auto
@@DEFAULT=httpoptions;put_del_test;report_json
EOF
cp -- "$runtime/nikto.conf" "$out/nikto.conf.txt"
plugins='httpoptions;put_del_test;report_json'

capture "$out" nikto-version "$nikto_bin" -config "$runtime/nikto.conf" -nocheck -Version
capture "$out" nikto-plugins "$nikto_bin" -config "$runtime/nikto.conf" -nocheck -list-plugins
capture "$out" insumos shasum -a 256 "$nikto_bin" "$nikto_prefix/share/nikto/plugins/nikto_options.plugin" \
    "$nikto_prefix/share/nikto/plugins/nikto_put_del_test.plugin" \
    "$nikto_prefix/share/nikto/plugins/nikto_core.plugin" \
    "$nikto_prefix/share/nikto/plugins/nikto_report_json.plugin" "$nikto_db/db_options"
capture "$out" db-options cat "$nikto_db/db_options"

compose=(docker compose -p "sor2-$corrida" -f lab/metodos-http/compose.yaml)
capture "$out" compose-version docker compose version
capture "$out" docker-version docker version
capture "$out" curl-version curl --version
capture "$out" lab-insumos shasum -a 256 lab/metodos-http/compose.yaml lab/metodos-http/nginx/* lab/metodos-http/apache/*
capture "$out" compose-config "${compose[@]}" config
trap 'capture "$out" compose-down "${compose[@]}" down || true; limpiar_runtime' EXIT
capture "$out" compose-up con_limite 180 "${compose[@]}" up -d --wait --wait-timeout 60
capture "$out" compose-ps "${compose[@]}" ps --all
capture "$out" imagenes "${compose[@]}" config --images
imagenes=()
while IFS= read -r imagen; do
    [[ -n $imagen ]] && imagenes+=("$imagen")
done < "$out/imagenes.stdout.txt"
capture "$out" digests docker image inspect --format '{{.Id}} {{join .RepoDigests " "}} {{.Os}}/{{.Architecture}}' "${imagenes[@]}"
capture "$out" nmap-digest docker image inspect --format '{{.Id}} {{join .RepoDigests " "}} {{.Os}}/{{.Architecture}}' "$nmap_image"
capture "$out" nmap-version docker run --rm "$nmap_image" --version

services=(s28-nginx-escritura s29-nginx-solo-anuncio s30-apache-escritura s31-apache-solo-anuncio)
variantes=(escritura solo-anuncio escritura solo-anuncio)
failed=0

for i in 0 1 2 3; do
    service=${services[$i]}
    id="S$((28 + i))"
    port=$((18128 + i))
    host="127.0.0.1:$port"
    scope="http://$host"
    dir="$out/$id"
    mkdir -- "$dir"
    if (( i < 2 )); then grupo=nginx; else grupo=apache; fi
    printf 'servicio=%s\ngrupo=%s\nvariante=%s\nalcance=%s/\nplugins_nikto=%s\nnmap=http-methods sobre %s\n' \
        "$service" "$grupo" "${variantes[$i]}" "$scope" "$plugins" "$host" > "$dir/escenario.txt"

    if ! capture "$dir" puerto "${compose[@]}" port "$service" 80 ||
       [[ $(< "$dir/puerto.stdout.txt") != "$host" ]]; then
        printf '%s: publicación inesperada; no se consulta el puerto\n' "$id" >&2
        failed=1
        continue
    fi
    exec_service=("${compose[@]}" exec -T "$service")
    if [[ $grupo == nginx ]]; then
        capture "$dir" nginx-config "${exec_service[@]}" nginx -T || failed=1
        root=/usr/share/nginx/html
    else
        incluir=(-c 'Include conf/extra/sor2-registro.conf' -c 'Include conf/extra/sor2-metodos.conf')
        capture "$dir" apache-vhosts "${exec_service[@]}" httpd "${incluir[@]}" -S || failed=1
        capture "$dir" apache-modulos "${exec_service[@]}" httpd "${incluir[@]}" -M || failed=1
        capture "$dir" apache-registro "${exec_service[@]}" cat /usr/local/apache2/conf/extra/sor2-registro.conf || failed=1
        capture "$dir" apache-variante "${exec_service[@]}" cat /usr/local/apache2/conf/extra/sor2-metodos.conf || failed=1
        root=/usr/local/apache2/htdocs
    fi
    capture "$dir" montajes "${exec_service[@]}" sh -c "grep -E ' ($root|/var/cache/nginx|/usr/local/apache2/var) ' /proc/mounts" || failed=1
    capture "$dir" arbol-inicial "${exec_service[@]}" ls -lan "$root" || failed=1

    http() {
        local nombre=$1
        shift
        capture "$dir" "$nombre" curl --noproxy '*' --silent --show-error --retry 2 --retry-connrefused \
            --max-time 10 --user-agent SOR2-Control-metodos --dump-header - --output "$dir/$nombre.cuerpo" "$@"
    }

    # Observación previa común a B0/B1: lo que anuncia el servidor.
    http curl-options --request OPTIONS "$scope/" || failed=1

    # Nikto limitado a la familia (anuncio por OPTIONS y prueba activa PUT/DELETE).
    if ! capture "$dir" nikto con_limite 90 "$nikto_bin" -config "$runtime/nikto.conf" \
        -host "$scope/" -nocheck -nointeractive -nolookup -nossl -Plugins "$plugins" \
        -useragent SOR2-Nikto-metodos -timeout 5 -Format json -output "$dir/nikto.json" ||
        [[ ! -s "$dir/nikto.json" ]] || grep -Eq '"id"[[:space:]]*:[[:space:]]*"FAIL"' "$dir/nikto.json"; then
        printf '%s: revisar el reporte de Nikto\n' "$id" >&2
        failed=1
    fi

    # Nmap http-methods: también decide por la cabecera Allow (sin http-methods.test-all).
    if ! capture "$dir" nmap con_limite 180 docker run --rm --network host -v "$dir:/out" "$nmap_image" \
        -Pn -n -sT -sV --version-light -p "$port" --script http-methods \
        --script-args http.useragent=SOR2-Nmap-metodos -oN /out/nmap.txt -oX /out/nmap.xml 127.0.0.1; then
        printf '%s: revisar Nmap\n' "$id" >&2
        failed=1
    fi
    capture "$dir" arbol-tras-escaneo "${exec_service[@]}" ls -lan "$root" || failed=1

    # Control independiente: escritura y borrado efectivos con un centinela propio.
    centinela="/sor2-centinela-$id.txt"
    printf 'SOR2 centinela de métodos HTTP · %s · %s\n' "$corrida" "$id" > "$dir/centinela.txt"
    http control-put --request PUT --data-binary "@$dir/centinela.txt" \
        --header 'Content-Type: text/plain' "$scope$centinela" || failed=1
    http control-get-tras-put "$scope$centinela" || failed=1
    capture "$dir" control-archivo-tras-put "${exec_service[@]}" sh -c '
        if [ -f "$1" ]; then ls -lan "$1"; sha256sum "$1"; else printf "AUSENTE %s\n" "$1"; fi
    ' sh "$root$centinela" || failed=1
    http control-delete --request DELETE "$scope$centinela" || failed=1
    http control-get-tras-delete "$scope$centinela" || failed=1

    # Control de los métodos WebDAV anunciados (PROPFIND y MOVE).
    http control-propfind --request PROPFIND --header 'Depth: 0' "$scope/" || failed=1
    origen="/sor2-mover-$id.txt"
    destino="/sor2-movido-$id.txt"
    http control-put-mover --request PUT --data-binary "@$dir/centinela.txt" \
        --header 'Content-Type: text/plain' "$scope$origen" || failed=1
    http control-move --request MOVE --header "Destination: $scope$destino" "$scope$origen" || failed=1
    http control-get-movido "$scope$destino" || failed=1
    http control-limpieza-origen --request DELETE "$scope$origen" || failed=1
    http control-limpieza-destino --request DELETE "$scope$destino" || failed=1
    capture "$dir" arbol-final "${exec_service[@]}" ls -lan "$root" || failed=1
    capture "$dir" sha256-centinela shasum -a 256 "$dir/centinela.txt" || failed=1

    capture "$dir" acceso "${compose[@]}" logs --no-color --timestamps "$service" || failed=1
    if ! capture "$dir" cobertura awk '
        index($0, "\"OPTIONS / HTTP/1.1\"") && index($0, "agente=\"SOR2-Nikto-metodos\"") { print; o++ }
        index($0, "\"PUT /nikto-test-") && index($0, "agente=\"SOR2-Nikto-metodos\"") { print; p++ }
        index($0, "\"OPTIONS / HTTP/1.1\"") && index($0, "agente=\"SOR2-Nmap-metodos\"") { print; n++ }
        END { if (!o || !p || !n) exit 1 }
    ' "$dir/acceso.stdout.txt"; then
        printf '%s: no se acreditó cobertura de OPTIONS/PUT de Nikto o de OPTIONS de Nmap\n' "$id" >&2
        failed=1
    fi
    printf '%s: evidencia guardada\n' "$id"
done

# Inventario de avisos de toda la corrida, extraído de los JSON nativos.
capture "$out" avisos python3 -I -c '
import json, sys
print("escenario\tid\tmethod\turl\tmsg")
for ruta in sys.argv[1:]:
    esc = ruta.split("/")[-2]
    for host in json.load(open(ruta, encoding="utf-8")):
        for v in host.get("vulnerabilities", []):
            print("\t".join(str(x) for x in [esc, v["id"], v["method"], v["url"], v["msg"]]))
' "$out"/S*/nikto.json || failed=1

capture "$out" compose-down "${compose[@]}" down || failed=1
trap limpiar_runtime EXIT
exit "$failed"
