"""Sonda de protocolo: conecta por TCP, espera un saludo del servidor y,
opcionalmente, envía una línea y espera respuesta. Imprime los bytes en repr.

Uso: python3 -I sonda-saludo.py <host> <puerto> [espera_s] [linea-a-enviar]
Solo destinos de loopback.
"""
import socket
import sys
import time

host, puerto = sys.argv[1], int(sys.argv[2])
espera = float(sys.argv[3]) if len(sys.argv) > 3 else 5.0
linea = sys.argv[4] if len(sys.argv) > 4 else None
if host not in ("127.0.0.1", "localhost"):
    sys.exit("destino no permitido: " + host)


def leer(s, segundos):
    s.settimeout(segundos)
    datos = b""
    inicio = time.monotonic()
    try:
        while True:
            parte = s.recv(4096)
            if not parte:
                return datos, "cierre del servidor", time.monotonic() - inicio
            datos += parte
            s.settimeout(1.0)
    except socket.timeout:
        return datos, "sin más datos (timeout)", time.monotonic() - inicio


with socket.create_connection((host, puerto), timeout=5) as s:
    print(f"conectado={host}:{puerto}")
    datos, fin, t = leer(s, espera)
    print(f"saludo_bytes={len(datos)} fin={fin} segundos={t:.1f}")
    print(f"saludo={datos[:512]!r}")
    if linea is not None:
        s.sendall(linea.encode().decode("unicode_escape").encode("latin-1"))
        datos, fin, t = leer(s, espera)
        print(f"enviado={linea!r}")
        print(f"respuesta_bytes={len(datos)} fin={fin} segundos={t:.1f}")
        print(f"respuesta={datos[:512]!r}")
