"""Servers on the local network, found with the Mumble UDP ping.

Every Mumble/Murmur server answers a ping datagram (0, 8-byte ident) with its user counts, no login needed.
We send it to the broadcast address and to every host of the /24 around each of our IPv4 addresses
(broadcasts are often dropped by routers / Wi-Fi isolation, unicast pings are not).
The ping carries no server name, so the name is the host name from reverse DNS (or the IP).
"""

import concurrent.futures as cf
import logging
import os
import select
import socket
import struct
import time

logger = logging.getLogger(__name__)
DEFAULT_PORT = 64738


def local_ips() -> list[str]:
    ips = []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:     # no packet is sent: just asks the OS for the route
            s.connect(("10.255.255.255", 1))
            ips.append(s.getsockname()[0])
    except OSError:
        pass
    try:
        ips += [i[4][0] for i in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)]
    except OSError:
        pass
    return [ip for ip in dict.fromkeys(ips) if not ip.startswith(("127.", "169.254.", "0."))]


def _name(ip: str) -> str:
    try:
        host = socket.gethostbyaddr(ip)[0].split(".")[0]
        return host if host and host != ip else ip
    except OSError:
        return ip


def scan(timeout: float = 1.5, port: int = DEFAULT_PORT, extra=(), local_label: str = "This computer") -> list[dict]:
    """extra: [(host, port, label)] probed in addition (e.g. our own server on a custom port)."""
    ident = os.urandom(8)
    ping = struct.pack(">I", 0) + ident
    mine = local_ips()
    labels = {(h, p): label for h, p, label in extra}
    targets = {("255.255.255.255", port), *labels, *((ip, port) for ip in mine)}
    for ip in mine[:4]:
        net = ip.rsplit(".", 1)[0]
        targets.add((net + ".255", port))
        targets.update((f"{net}.{i}", port) for i in range(1, 255))

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        if hasattr(socket, "SIO_UDP_CONNRESET"):                         # Windows: ICMP "port closed" must not break recv
            sock.ioctl(socket.SIO_UDP_CONNRESET, False)
        for t in targets:
            try:
                sock.sendto(ping, t)
            except OSError:
                pass
        found = {}
        end = time.monotonic() + timeout
        while (left := end - time.monotonic()) > 0:
            if not select.select([sock], [], [], left)[0]:
                break
            try:
                data, (ip, p) = sock.recvfrom(256)
            except OSError:
                continue
            if len(data) >= 24 and data[4:12] == ident:
                _, _, users, maxusers, _ = struct.unpack(">I8sIII", data[:24])
                found[(ip, p)] = f"{users}/{maxusers}"
    finally:
        sock.close()

    own = set(mine) | {"127.0.0.1"}
    rows, have_local = [], False
    for (ip, p), users in sorted(found.items(), key=lambda kv: (kv[0][0] not in own, socket.inet_aton(kv[0][0]), kv[0][1])):
        if ip in own:
            if have_local and (ip, p) not in labels:                    # the same server seen via its LAN address
                continue
            have_local = True
            rows.append({"name": labels.get((ip, p), local_label), "host": ip, "port": p, "users": users})
        else:
            rows.append({"name": ip, "host": ip, "port": p, "users": users})
    remote = [r for r in rows if r["name"] == r["host"]]
    if remote:                                                          # one slow reverse lookup must not stall the list
        pool = cf.ThreadPoolExecutor(max_workers=16)
        futs = {pool.submit(_name, r["host"]): r for r in remote}
        done, _ = cf.wait(futs, timeout=1.2)
        for f in done:
            futs[f]["name"] = f.result()
        pool.shutdown(wait=False, cancel_futures=True)
    return rows
