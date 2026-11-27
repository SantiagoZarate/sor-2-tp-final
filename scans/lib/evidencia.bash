# Cargado por los scripts Bash de adquisición.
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
