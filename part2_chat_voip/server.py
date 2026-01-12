#!/usr/bin/env python3
import socket
import threading
import time

HOST = "127.0.0.1"
PORT = 9001

clients_lock = threading.Lock()
clients = {}  # sock -> name


def safe_send(sock: socket.socket, data: bytes) -> bool:
    try:
        sock.sendall(data)
        return True
    except OSError:
        return False


def broadcast(sender_sock: socket.socket, msg: str) -> None:
    data = (msg + "\n").encode("utf-8", errors="replace")
    dead = []
    with clients_lock:
        for s in list(clients.keys()):
            if s is sender_sock:
                continue
            if not safe_send(s, data):
                dead.append(s)
        for s in dead:
            name = clients.get(s, "unknown")
            try:
                s.close()
            except OSError:
                pass
            clients.pop(s, None)
            print(f"[SERVER] Removed dead client: {name}")


def handle_client(sock: socket.socket, addr):
    sock.settimeout(1.0)

    name = f"{addr[0]}:{addr[1]}"
    try:
        # 1) simple handshake: first line is the client name
        buf = b""
        while b"\n" not in buf:
            chunk = sock.recv(1024)
            if not chunk:
                sock.close()
                return
            buf += chunk
        line, rest = buf.split(b"\n", 1)
        proposed = line.decode("utf-8", errors="replace").strip()
        if proposed:
            name = proposed

        with clients_lock:
            clients[sock] = name

        print(f"[SERVER] Client connected: {name} from {addr}")
        broadcast(sock, f"[SERVER] {name} joined")

        # 2) process incoming lines
        buffer = rest
        while True:
            try:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                buffer += chunk

                while b"\n" in buffer:
                    line, buffer = buffer.split(b"\n", 1)
                    text = line.decode("utf-8", errors="replace").rstrip()

                    # empty lines are ignored
                    if not text:
                        continue

                    timestamp = time.time()
                    print(f"[{timestamp:.3f}] {name}: {text}")

                    # broadcast to other clients
                    broadcast(sock, f"{name}: {text}")

            except socket.timeout:
                continue
            except OSError:
                break

    finally:
        with clients_lock:
            clients.pop(sock, None)
        try:
            sock.close()
        except OSError:
            pass
        print(f"[SERVER] Client disconnected: {name}")
        broadcast(sock, f"[SERVER] {name} left")


def main():
    print(f"[SERVER] Starting on {HOST}:{PORT}")
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, PORT))
    srv.listen(20)

    try:
        while True:
            client_sock, addr = srv.accept()
            t = threading.Thread(target=handle_client, args=(client_sock, addr), daemon=True)
            t.start()
    except KeyboardInterrupt:
        print("\n[SERVER] Shutting down...")
    finally:
        try:
            srv.close()
        except OSError:
            pass


if __name__ == "__main__":
    main()
