#!/usr/bin/env python3
"""Hot-load a rebuilt kombi-kss-replay fixture into a running 6WB QEMU.

Starts QEMU's gdbstub through the 6WB QMP socket, halts the vCPU, writes the
payload at 0x81000200 with RSP 'M' packets (debug writes invalidate TCG blocks,
unlike writes to the shared RAM file), then detaches so the guest resumes.

usage: kombi_hotpatch.py <qmp.sock> <kss-replay.bin> [port]
"""
import os
import socket
import sys

sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), d)
                for d in ("sdk", "vendor")]           # monorepo: sdk/nbte; exported repo: vendor/nbte

from nbte.emu import qmp                                                    # noqa: E402

BASE = 0xFFFFFFFF81000200


class Rsp:
    def __init__(self, port):
        self.s = socket.create_connection(("127.0.0.1", port), timeout=10)
        self.buf = b""

    def _read_packet(self):
        while True:
            while b"#" not in self.buf or len(self.buf) < self.buf.index(b"#") + 3:
                self.buf += self.s.recv(4096)
            start = self.buf.find(b"$")
            end = self.buf.index(b"#", start)
            body = self.buf[start + 1:end]
            self.buf = self.buf[end + 3:]
            self.s.sendall(b"+")
            return body.decode()

    def cmd(self, body, reply=True):
        data = body.encode()
        pkt = b"$" + data + b"#%02x" % (sum(data) & 0xFF)
        self.s.sendall(pkt)
        while True:
            c = self.s.recv(1)
            if c == b"+":
                break
        return self._read_packet() if reply else None


def main():
    sock, payload = sys.argv[1], open(sys.argv[2], "rb").read()
    port = int(sys.argv[3]) if len(sys.argv) > 3 else 12346
    print("gdbserver:", qmp.hmp(sock, f"gdbserver tcp:127.0.0.1:{port}"))
    r = Rsp(port)
    print("halt:", r.cmd("?"))
    for off in range(0, len(payload), 256):
        chunk = payload[off:off + 256]
        res = r.cmd(f"M{BASE + off:x},{len(chunk):x}:{chunk.hex()}")
        if res != "OK":
            raise SystemExit(f"write at {off:#x} failed: {res}")
    back = r.cmd(f"m{BASE:x},{min(len(payload), 256):x}")
    print("verify first 256:", bytes.fromhex(back) == payload[:256])
    r.cmd("D")
    print("detached, wrote", len(payload), "bytes")


if __name__ == "__main__":
    main()
