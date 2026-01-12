#!/usr/bin/env python3
import socket
import time
import csv

HOST = "127.0.0.1"
PORT = 9001
NAME = "Client1"
CSV_FILE = "../part1_encapsulation/chat_input.csv"


def main():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect((HOST, PORT))

    # send name first
    s.sendall((NAME + "\n").encode())

    # read CSV and send messages at given timestamps
    with open(CSV_FILE, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    start = time.time()
    base_ts = float(rows[0]["timestamp"]) if rows else 0.0

    for r in rows:
        ts = float(r["timestamp"]) - base_ts
        msg = r["message"]

        # wait until ts
        while True:
            now = time.time() - start
            if now >= ts:
                break
            time.sleep(0.005)

        payload = f"CHAT|{msg}"
        s.sendall((payload + "\n").encode("utf-8", errors="replace"))

    time.sleep(0.2)
    s.close()


if __name__ == "__main__":
    main()
