"""LAN discovery against a fake Mumble server that answers the UDP ping."""

import socket
import struct
import threading

from mambo.core import lan


def fake_server():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    s.settimeout(3)

    def serve():
        try:
            for _ in range(2000):
                data, addr = s.recvfrom(64)
                if len(data) == 12 and data[:4] == b"\0\0\0\0":
                    s.sendto(struct.pack(">I8sIII", 0x010500, data[4:12], 3, 100, 72000), addr)
        except OSError:
            pass
    threading.Thread(target=serve, daemon=True).start()
    return s


def test_finds_server_and_labels_local():
    srv = fake_server()
    port = srv.getsockname()[1]
    rows = lan.scan(timeout=1.0, port=port, extra=[("127.0.0.1", port, "Me")], local_label="This computer")
    srv.close()
    assert rows == [{"name": "Me", "host": "127.0.0.1", "port": port, "users": "3/100"}]


def test_ignores_garbage_and_wrong_ident():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    s.settimeout(3)
    port = s.getsockname()[1]

    def serve():
        try:
            _, addr = s.recvfrom(64)
            s.sendto(struct.pack(">I8sIII", 0, b"notmyid!", 1, 2, 3), addr)
            s.sendto(b"junk", addr)
        except OSError:
            pass
    threading.Thread(target=serve, daemon=True).start()
    assert lan.scan(timeout=0.8, port=port, extra=[("127.0.0.1", port, "Me")]) == []
    s.close()
