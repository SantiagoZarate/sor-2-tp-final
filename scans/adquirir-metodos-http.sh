#!/usr/bin/env bash
# Tanda de métodos HTTP anunciados frente a efectivos.
# Sin lista de escenarios corre S28–S31, como r01 y r02; r03 pasa S47 S48 (reservados).
# Compatible con Bash 3.2 (macOS) y con Bash 5 (Debian).
set -euo pipefail
umask 077

if [[ $# -lt 2 ]]; then
    printf 'Uso: bash %s <raíz-del-repo> <directorio-nuevo-de-evidencia> [escenario...]\n' "$0" >&2
    printf 'Escenarios: S28 S29 S30 S31 (por defecto) S47 S48\n' >&2
    exit 2
fi

# Deja en service, grupo, variante, servidor y port los datos del escenario $1.
# El grupo es el de la validación; el servidor decide qué configuración interna se captura.
escenario() {
    case $1 in
        S28) service=s28-nginx-escritura grupo=nginx variante=escritura servidor=nginx port=18128 ;;
        S29) service=s29-nginx-solo-anuncio grupo=nginx variante=solo-anuncio servidor=nginx port=18129 ;;
        S30) service=s30-apache-escritura grupo=apache variante=escritura servidor=apache port=18130 ;;
        S31) service=s31-apache-solo-anuncio grupo=apache variante=solo-anuncio servidor=apache port=18131 ;;
        S47) service=s47-apache-autenticacion grupo=apache-auth variante=autenticacion servidor=apache port=18147 ;;
        S48) service=s48-nginx-acceso-denegado grupo=nginx-limit variante=acceso-denegado servidor=nginx port=18148 ;;
        *) return 1 ;;
    esac
}
if [[ $# -gt 2 ]]; then
    ids=("${@:3}")
else
    ids=(S28 S29 S30 S31)
fi
services=()
for id in "${ids[@]}"; do
    if ! escenario "$id"; then
        printf 'Escenario desconocido: %s\n' "$id" >&2
        exit 2
    fi
    services+=("$service")
done

script_dir=$(cd -- "$(dirname -- "$0")" && pwd)
source "$script_dir/lib/evidencia.bash"

raiz=$(cd -- "$1" && pwd)
sistema=$(uname -s)

# Rutas de Nikto según el sistema; cualquiera se puede fijar por variable de entorno.
# macOS: fórmula de Homebrew. Debian: tarball de Nikto 2.6.1 en ~/.local/share (wrapper bin/nikto).
if [[ $sistema == Darwin ]]; then
    nikto_execdir_def=/opt/homebrew/Cellar/nikto/2.6.1_1
    nikto_plugins_def=$nikto_execdir_def/share/nikto/plugins
    nikto_db_def=/opt/homebrew/var/nikto/databases
    nikto_templates_def=$nikto_execdir_def/share/nikto/templates
    nikto_docs_def=$nikto_execdir_def/share/doc/nikto
else
    nikto_execdir_def=$HOME/.local/share/nikto-2.6.1/program
    nikto_plugins_def=$nikto_execdir_def/plugins
    nikto_db_def=$nikto_execdir_def/databases
    nikto_templates_def=$nikto_execdir_def/templates
    nikto_docs_def=$nikto_execdir_def/../documentation
fi
nikto_bin=${NIKTO_BIN:-$(command -v nikto)}
nikto_prefix=$(cd -- "${NIKTO_PREFIX:-$nikto_execdir_def}" && pwd)
nikto_plugins=$(cd -- "${NIKTO_PLUGINS:-$nikto_plugins_def}" && pwd)
nikto_db=$(cd -- "${NIKTO_DB:-$nikto_db_def}" && pwd)
nikto_templates=$(cd -- "${NIKTO_TEMPLATES:-$nikto_templates_def}" && pwd)
nikto_docs=$(cd -- "${NIKTO_DOCS:-$nikto_docs_def}" && pwd)

# Nmap: binario local si se indica NMAP_BIN o si el sistema no es macOS y hay nmap en PATH;
# si no, el contenedor fijado por digest (como en r01).
nmap_image=${NMAP_IMAGE:-instrumentisto/nmap@sha256:96f6ed194519b62421a1a1c57809e65a7f94d2aa1c8c25676f247e5e148c0827}
nmap_bin=${NMAP_BIN:-}
if [[ -z $nmap_bin && $sistema != Darwin ]]; then
    nmap_bin=$(command -v nmap || true)
fi

# Herramientas GNU (Debian) o BSD/Perl (macOS, sin timeout ni sha256sum).
if command -v sha256sum > /dev/null 2>&1; then
    hash_cmd=(sha256sum)
else
    hash_cmd=(shasum -a 256)
fi
if command -v timeout > /dev/null 2>&1; then
    limite_tipo=timeout
else
    limite_tipo=perl-alarm
fi
# Deja en limite_cmd el prefijo que corta el comando a los $1 segundos (la alarma sobrevive al exec).
limite() {
    if [[ $limite_tipo == timeout ]]; then
        limite_cmd=(timeout "${1}s")
    else
        limite_cmd=(perl -e '$s = shift; alarm $s; exec { $ARGV[0] } @ARGV or die "exec: $!\n"' "$1")
    fi
}

mkdir -- "$2"
out=$(cd -- "$2" && pwd)
corrida=$(basename -- "$out")
cd -- "$raiz"

runtime=$(mktemp -d)
limpiar_runtime() { rm -f -- "$runtime/nikto.conf"; rmdir -- "$runtime"; }
trap limpiar_runtime EXIT

# Configuración propia: sin actualizaciones y solo los plugins de la familia.
cat > "$runtime/nikto.conf" <<EOF
EXECDIR=$nikto_prefix
PLUGINDIR=$nikto_plugins
DBDIR=$nikto_db
TEMPLATEDIR=$nikto_templates
DOCDIR=$nikto_docs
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

if [[ -n $nmap_bin ]]; then nmap_modo="local $nmap_bin"; else nmap_modo="contenedor $nmap_image"; fi
printf 'escenarios=%s\nsistema=%s\nbash=%s\nlimite=%s\nhash=%s\nnikto_bin=%s\nnikto_execdir=%s\nnikto_plugins=%s\nnikto_db=%s\nnmap=%s\n' \
    "${ids[*]}" "$(uname -srm)" "$BASH_VERSION" "$limite_tipo" "${hash_cmd[*]}" "$nikto_bin" "$nikto_prefix" \
    "$nikto_plugins" "$nikto_db" "$nmap_modo" > "$out/entorno.txt"
capture "$out" sistema uname -a
if [[ -r /etc/os-release ]]; then
    capture "$out" os-release cat /etc/os-release
fi

capture "$out" nikto-version "$nikto_bin" -config "$runtime/nikto.conf" -nocheck -Version
capture "$out" nikto-plugins "$nikto_bin" -config "$runtime/nikto.conf" -nocheck -list-plugins
capture "$out" insumos "${hash_cmd[@]}" "$nikto_bin" "$nikto_plugins/nikto_options.plugin" \
    "$nikto_plugins/nikto_put_del_test.plugin" \
    "$nikto_plugins/nikto_core.plugin" \
    "$nikto_plugins/nikto_report_json.plugin" "$nikto_db/db_options"
capture "$out" db-options cat "$nikto_db/db_options"

compose=(docker compose -p "sor2-$corrida" -f lab/metodos-http/compose.yaml)
capture "$out" compose-version docker compose version
capture "$out" docker-version docker version
capture "$out" curl-version curl --version
capture "$out" lab-insumos "${hash_cmd[@]}" lab/metodos-http/compose.yaml lab/metodos-http/nginx/* lab/metodos-http/apache/*
capture "$out" compose-config "${compose[@]}" config
trap 'capture "$out" compose-down "${compose[@]}" down || true; limpiar_runtime' EXIT
limite 180
capture "$out" compose-up "${limite_cmd[@]}" "${compose[@]}" up -d --wait --wait-timeout 60 "${services[@]}"
capture "$out" compose-ps "${compose[@]}" ps --all
capture "$out" imagenes "${compose[@]}" config --images "${services[@]}"
imagenes=()
while IFS= read -r imagen; do
    [[ -n $imagen ]] && imagenes+=("$imagen")
done < "$out/imagenes.stdout.txt"
capture "$out" digests docker image inspect --format '{{.Id}} {{join .RepoDigests " "}} {{.Os}}/{{.Architecture}}' "${imagenes[@]}"
if [[ -n $nmap_bin ]]; then
    capture "$out" nmap-version "$nmap_bin" --version
    capture "$out" nmap-binario "${hash_cmd[@]}" "$nmap_bin"
    if command -v dpkg-query > /dev/null 2>&1; then
        capture "$out" nmap-paquete dpkg-query -W -f '${Package} ${Version} ${Architecture}\n' nmap
    fi
else
    capture "$out" nmap-digest docker image inspect --format '{{.Id}} {{join .RepoDigests " "}} {{.Os}}/{{.Architecture}}' "$nmap_image"
    capture "$out" nmap-version docker run --rm "$nmap_image" --version
fi

failed=0

for id in "${ids[@]}"; do
    escenario "$id"
    host="127.0.0.1:$port"
    scope="http://$host"
    dir="$out/$id"
    mkdir -- "$dir"
    printf 'servicio=%s\ngrupo=%s\nvariante=%s\nalcance=%s/\nplugins_nikto=%s\nnmap=http-methods sobre %s\n' \
        "$service" "$grupo" "$variante" "$scope" "$plugins" "$host" > "$dir/escenario.txt"

    if ! capture "$dir" puerto "${compose[@]}" port "$service" 80 ||
       [[ $(< "$dir/puerto.stdout.txt") != "$host" ]]; then
        printf '%s: publicación inesperada; no se consulta el puerto\n' "$id" >&2
        failed=1
        continue
    fi
    exec_service=("${compose[@]}" exec -T "$service")
    if [[ $servidor == nginx ]]; then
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
    limite 90
    if ! capture "$dir" nikto "${limite_cmd[@]}" "$nikto_bin" -config "$runtime/nikto.conf" \
        -host "$scope/" -nocheck -nointeractive -nolookup -nossl -Plugins "$plugins" \
        -useragent SOR2-Nikto-metodos -timeout 5 -Format json -output "$dir/nikto.json" ||
        [[ ! -s "$dir/nikto.json" ]] || grep -Eq '"id"[[:space:]]*:[[:space:]]*"FAIL"' "$dir/nikto.json"; then
        printf '%s: revisar el reporte de Nikto\n' "$id" >&2
        failed=1
    fi

    # Nmap http-methods: también decide por la cabecera Allow (sin http-methods.test-all).
    limite 180
    nmap_args=(-Pn -n -sT -sV --version-light -p "$port" --script http-methods
        --script-args http.useragent=SOR2-Nmap-metodos)
    if [[ -n $nmap_bin ]]; then
        nmap_cmd=("$nmap_bin" "${nmap_args[@]}" -oN "$dir/nmap.txt" -oX "$dir/nmap.xml" 127.0.0.1)
    else
        nmap_cmd=(docker run --rm --network host -v "$dir:/out" "$nmap_image"
            "${nmap_args[@]}" -oN /out/nmap.txt -oX /out/nmap.xml 127.0.0.1)
    fi
    if ! capture "$dir" nmap "${limite_cmd[@]}" "${nmap_cmd[@]}"; then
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
    capture "$dir" sha256-centinela "${hash_cmd[@]}" "$dir/centinela.txt" || failed=1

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
