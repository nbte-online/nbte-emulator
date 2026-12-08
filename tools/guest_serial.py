#!/usr/bin/env python3
"""guest_serial - one shell command in the emulator guest over its serial console. Emulator only.

The fallback for when the guest's sshd is not up yet; with SSH use `python3 -m nbte.emu.guest run "<cmd>"`.

  guest_serial.py "<command>" [SECONDS]              prints the console output; waits SECONDS (30) at most
  guest_serial.py --upload LOCAL REMOTE              writes a small file through the console, 70 bytes a line

The socket is the one the emulator opens for serial port 0 (nbte.emu.runs.SERIAL_SOCKET, IDRIVE_SERIAL0_SOCKET).
"""
import os
import random
import socket
import sys
import time

sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), d)
                for d in ("sdk", "vendor")]           # monorepo: sdk/nbte; exported repo: vendor/nbte

from nbte.emu import runs                                                   # noqa: E402

SOCKET = str(runs.SERIAL_SOCKET)
NOISE = "CONTROLLER_SUBMIT"              # kernel chatter that lands on the same console
CHUNK = 70                               # bytes per console line; longer lines get cut by the shell
TAIL = 4000


def drain(console):
    """Throws away what the console printed before our command."""
    try:
        while console.recv(65536):
            pass
    except socket.timeout:
        pass


def run(command, wait_s=30.0):
    """(output, finished): console text of the command and whether its end mark was seen."""
    mark = "END_%06d_" % random.randint(0, 999999)
    with socket.socket(socket.AF_UNIX) as console:
        console.connect(SOCKET)
        console.settimeout(0.5)
        time.sleep(0.2)
        drain(console)
        console.sendall(("%s; echo %s$?\n" % (command, mark)).encode())
        seen, started = b"", time.time()
        while time.time() - started < wait_s:
            try:
                seen += console.recv(65536)
            except socket.timeout:
                pass
            # The console echoes the typed line, so the mark appears once there and once as the real output.
            marks = seen.count(mark.encode())
            if marks >= 2 or (marks == 1 and b"echo " + mark.encode() not in seen):
                return clean(seen), True
    return clean(seen), False


def clean(raw):
    lines = [line for line in raw.decode("latin1").splitlines() if NOISE not in line]
    return "\n".join(lines)[-TAIL:]


def upload(local, remote):
    """Writes the file with `print -n` of octal escapes, a chunk per command; False when a chunk was not confirmed."""
    with open(local, "rb") as source:
        data = source.read()
    run(": > %s" % remote, 10)
    for start in range(0, len(data), CHUNK):
        escaped = "".join("\\0%03o" % byte for byte in data[start:start + CHUNK])
        output, finished = run("print -n '%s' >> %s" % (escaped, remote), 15)
        if not finished:
            print("chunk at byte %d was not confirmed:\n%s" % (start, output[-300:]))
            return False
    print(run("ls -l %s" % remote, 10)[0][-400:])
    return True


def main(argv):
    if not argv:
        sys.exit(__doc__)
    if argv[0] == "--upload":
        return 0 if upload(argv[1], argv[2]) else 1
    output, finished = run(argv[0], float(argv[1]) if len(argv) > 1 else 30.0)
    print(output)
    return 0 if finished else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
