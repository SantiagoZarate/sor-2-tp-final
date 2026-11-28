# Inventario de procesos y sockets en escucha, leído de /proc (sin ps ni ss).
# Se ejecuta dentro del contenedor con `sh -s`.
echo "== procesos (pid, ejecutable, línea de comandos)"
for p in /proc/[0-9]*; do
    pid=${p#/proc/}
    exe=$(readlink "$p/exe" 2>/dev/null || echo '?')
    cmd=$(tr '\0' ' ' < "$p/cmdline" 2>/dev/null)
    [ -n "$cmd" ] && printf '%s\t%s\t%s\n' "$pid" "$exe" "$cmd"
done
echo "== sockets TCP en LISTEN (/proc/net/tcp y tcp6; puerto local en hex, inodo)"
for f in /proc/net/tcp /proc/net/tcp6; do
    [ -r "$f" ] && awk -v f="$f" '$4 == "0A" { print f, $2, "inodo=" $10 }' "$f"
done
echo "== inodos de socket por proceso"
for p in /proc/[0-9]*; do
    for fd in "$p"/fd/*; do
        l=$(readlink "$fd" 2>/dev/null) || continue
        case $l in socket:*) printf '%s\t%s\n' "${p#/proc/}" "$l" ;; esac
    done
done
