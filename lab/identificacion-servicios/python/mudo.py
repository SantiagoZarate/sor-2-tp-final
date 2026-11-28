"""S43: acepta conexiones TCP en el puerto 3306 y nunca responde.

Lee y descarta lo que recibe hasta que el cliente cierra o pasan 60 s.
"""
import socket
import threading


def atender(conexion):
    conexion.settimeout(60)
    try:
        while conexion.recv(4096):
            pass
    except OSError:
        pass
    finally:
        conexion.close()


if __name__ == "__main__":
    servidor = socket.create_server(("0.0.0.0", 3306), reuse_port=False)
    while True:
        conexion, _ = servidor.accept()
        threading.Thread(target=atender, args=(conexion,), daemon=True).start()
