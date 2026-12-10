#!/usr/bin/env python3
"""emu.py - the headless emulator, ready for the dev tools, in one command.

  tools/emu.py up [--language NAME]   start it (or adopt a running one), wait for the HMI, open the guest's SSH and
                                      the UDP forward the apps use; NAME as in the coding library (RUSSIAN, GERMAN):
                                      the language the HMI starts in, default English UK
  tools/emu.py down                   stop it
  tools/emu.py restart [--language NAME]
  tools/emu.py status                 running or not, whether the guest answers, and its free memory (a warning
                                      below LOW_MEMORY_MB: the HMI resets itself when it runs out, see below)

After `up` an app's tile is brought on screen by its own review tool (apps/weather/tools/tile_review.py bring);
tools/dev.py does that as its first review step. The emulator outlives this command and the shell; its log is
work/run-headless.log. Emulator only: the options of emulator/run.sh code the virtual head unit.

One car on nbte.online: the guest's /var/opt is a RAM disk, so App Installer would make a new box id (a new car on
the site) on every boot. `up` puts the saved id back (work/emu-deck-cloud.txt, kept out of git: it holds the
pairing key) and `down` / `restart` save the guest's one there; the first id App Installer makes is kept for good.

Memory: the guest has 2 GB, of which 512 MB is the emulator's shared frame memory (/dev/shmem/i). After hours of
reviews and HMI restarts free memory runs low and HmiMain3D ends with IntentionalResetDueTo_OutOfMemory; `restart`
brings it back.
"""
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "work")
LOG = os.path.join(WORK, "run-headless.log")
EMULATOR = os.path.join(ROOT, "emulator") if os.path.isdir(os.path.join(ROOT, "emulator")) else ROOT  # monorepo / repo
HOSTFWD = os.path.join(ROOT, "devtools", "emu_hostfwd.py")                 # monorepo
if not os.path.exists(HOSTFWD):
    HOSTFWD = os.path.join(ROOT, "tools", "emu_hostfwd.py")                 # nbte-emulator
BOOT_TIMEOUT_S = 600
BOOTED_LINE = "MOST pushed comm=OK"     # the head unit's MOST is up: the HMI starts drawing shortly after
HMI_PROCESS = "HmiMain3D"
APP_UDP_PORT = "50020"
LOW_MEMORY_MB = 300                     # below this the next screens may reset the HMI
DECK_IDS_GUEST = "/var/opt/nbtdeck/cloud.txt"     # App Installer's box id + key (deck.c cloud_ids)
DECK_IDS_HOST = os.path.join(WORK, "emu-deck-cloud.txt")
MY_VEHICLE_TILE = 4                     # main-menu tile whose list gets an entry per plugin app

sys.path[:0] = [os.path.join(ROOT, "sdk"), os.path.join(ROOT, "vendor")]  # monorepo / exported repo
from nbte.emu import guest, menu, tiles                                     # noqa: E402


def running():
    return subprocess.run(["pgrep", "-f", "qemu-system-arm"], capture_output=True).returncode == 0


def alive(launcher):
    """The emulator, or the launcher that is still building its image (minutes after a plugin changed)."""
    return running() or (launcher is not None and launcher.poll() is None)


def guest_answers():
    """True when the guest shell answers and the HMI process is in its process list."""
    try:
        done = subprocess.run(["sh", os.path.join(WORK, "emu-ssh.sh"), "pidin ar"], capture_output=True, timeout=30)
    except subprocess.TimeoutExpired:
        return False
    return HMI_PROCESS.encode() in done.stdout                              # the process list is not UTF-8


def guest_memory():
    """(free, total) guest memory in MB from `pidin info`, or None when the guest does not answer."""
    try:
        done = subprocess.run(["sh", os.path.join(WORK, "emu-ssh.sh"), "pidin info"], capture_output=True, timeout=30)
    except subprocess.TimeoutExpired:
        return None
    found = re.search(rb"FreeMem:(\d+)Mb/(\d+)Mb", done.stdout)
    return (int(found.group(1)), int(found.group(2))) if found else None


def status():
    """One line about the emulator, plus a warning when the guest is low on memory."""
    if not running():
        return "emulator: not running"
    if not guest_answers():
        return "emulator: running, guest does not answer (or the HMI is not running)"
    memory = guest_memory()
    save_deck_ids()
    line = "emulator: running, guest answers"
    if memory:
        line += ", free memory %d of %d MB" % memory
        if memory[0] < LOW_MEMORY_MB:
            line += "\nwarning: low memory, the HMI may reset itself soon; tools/emu.py restart"
    return line


def open_guest():
    """Starts the guest's sshd and the forward to it; False while the guest is not that far yet."""
    try:
        guest.enable()
    except (subprocess.CalledProcessError, OSError, SystemExit):
        return False
    return guest_answers()


def wait_for(what, ready, deadline, launcher=None):
    """Polls ready() every 3 s; exits when the deadline passes or the launcher died."""
    while not ready():
        if time.time() > deadline:
            sys.exit("emulator: %s not reached in %d s, see %s" % (what, BOOT_TIMEOUT_S, LOG))
        if not alive(launcher):
            sys.exit("emulator: it stopped while starting, see %s" % LOG)
        time.sleep(3)


def wait_for_plugins(deadline):
    """Plugin apps join the menus one by one after the HMI is up: waits until the My Vehicle list stops growing."""
    seen = None
    with menu.Walker(scratch_root=WORK) as walk:
        while time.time() < deadline:
            walk.open("m", MY_VEHICLE_TILE)
            entries = walk.count()
            if entries == seen:
                break
            seen = entries
    tiles.drive(tiles.HOME)
    return seen


def guest_shell(command, stdin=None):
    """Runs one command in the guest; (exit code, stdout bytes)."""
    try:
        done = subprocess.run(["sh", os.path.join(WORK, "emu-ssh.sh"), command], input=stdin, capture_output=True,
                              timeout=30)
    except subprocess.TimeoutExpired:
        return 1, b""
    return done.returncode, done.stdout


def save_deck_ids():
    """Keeps App Installer's box id from the guest on the host, once: the first one made stays the emulator's car."""
    if os.path.exists(DECK_IDS_HOST) or not running():
        return
    code, text = guest_shell("cat " + DECK_IDS_GUEST)
    if code == 0 and b"box=" in text and b"key=" in text:
        fd = os.open(DECK_IDS_HOST, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as out:
            out.write(text)
        print("emulator: App Installer's box id saved in %s" % DECK_IDS_HOST)


def restore_deck_ids():
    """Puts the saved box id back before App Installer starts, so the site sees the same car after every boot."""
    if not os.path.exists(DECK_IDS_HOST):
        return
    with open(DECK_IDS_HOST, "rb") as f:
        text = f.read()
    folder = os.path.dirname(DECK_IDS_GUEST)
    code, _ = guest_shell("mkdir -p %s && cat > %s && chmod 600 %s" % (folder, DECK_IDS_GUEST, DECK_IDS_GUEST), text)
    print("emulator: App Installer's box id %s" % ("restored" if code == 0 else "NOT restored (guest refused)"))


def booted():
    with open(LOG, errors="replace") as log:
        return BOOTED_LINE in log.read()


def up(language):
    """Starts the headless emulator (or adopts a running one) and waits for boot, guest and HMI."""
    started = time.time()
    deadline = started + BOOT_TIMEOUT_S
    if running():
        print("emulator: already running, adopting it (its language stays as started)")
        wait_for("boot", booted, deadline)
    else:
        env = dict(os.environ)
        if language:
            env["EMU_LANGUAGE"] = language
        with open(LOG, "w") as log:
            launcher = subprocess.Popen(["sh", os.path.join(EMULATOR, "run.sh"), "headless"], stdout=log,
                                        stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env,
                                        start_new_session=True)
        wait_for("boot", booted, deadline, launcher)
    if not guest_answers():
        wait_for("the guest's SSH", open_guest, deadline)
    subprocess.run([sys.executable, HOSTFWD, "add", "udp",
                    APP_UDP_PORT, "--guest-port", APP_UDP_PORT], capture_output=True)
    if os.path.exists(DECK_IDS_HOST):
        restore_deck_ids()
    else:
        save_deck_ids()                                                     # adopted guest that already has one
    entries = wait_for_plugins(deadline)
    print("emulator: ready in %d s, %d entries in My Vehicle" % (time.time() - started, entries))


def down():
    save_deck_ids()
    subprocess.run(["sh", os.path.join(WORK, "stop-emu.sh")], capture_output=True)
    print("emulator: stopped")


def main(argv):
    language = None
    if "--language" in argv:
        at = argv.index("--language")
        language = argv[at + 1].upper()
        argv = argv[:at] + argv[at + 2:]
    if argv == ["up"]:
        up(language)
    elif argv == ["down"]:
        down()
    elif argv == ["restart"]:
        down()
        up(language)
    elif argv == ["status"]:
        print(status())
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
