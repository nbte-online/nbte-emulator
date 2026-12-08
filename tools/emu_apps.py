#!/usr/bin/env python3
"""emu_apps.py - keep the apps installed in the emulator between its restarts.

  tools/emu_apps.py save      remember the apps installed in the running emulator; from the next start on it
                              boots with exactly these (sdk/nbte/emu/appset.py)
  tools/emu_apps.py show      the saved set and where each app boots from
  tools/emu_apps.py forget    back to the default: every app of packages
  tools/emu_apps.py compose   print the folder to boot with (emulator/run.sh calls this)

Emulator only: the guest's plugin folder is a RAM disk, filled at boot from the folder `compose` prints.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "sdk"), os.path.join(ROOT, "vendor")]  # monorepo / exported repo

from nbte.emu import appset, guest                                          # noqa: E402

PACKAGES = os.environ.get("NBTE_PACKAGES") or os.path.join(ROOT, "packages")   # built apps; in nbte-emulator: set it
STORE = appset.Store(os.path.join(ROOT, "work", "emu-apps"), PACKAGES)


def guest_output(command):
    """stdout of a guest command; exits when the guest does not answer."""
    done = guest.ssh(command, capture=True)
    if done.returncode:
        sys.exit("the emulator's guest does not answer (tools/emu.py up)")
    return done.stdout


def fetch(name, folder):
    """Copies one installed app out of the guest."""
    listing = guest_output("find %s/%s -type f" % (appset.GUEST_PLUGINS, name))
    for relative in appset.relative_files(listing, name):
        target = os.path.join(folder, relative)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "wb") as out:
            if guest.ssh("cat %s/%s/%s" % (appset.GUEST_PLUGINS, name, relative), stdout=out).returncode:
                sys.exit("could not read %s/%s from the guest" % (name, relative))


def show():
    """Prints the saved app set and where each app's files come from."""
    names = STORE.names()
    if names is None:
        print("no saved set: the emulator boots with every app of %s" % STORE.catalog)
        return
    for name in names:
        print("%-12s %s" % (name, STORE.source_of(name) or "(no files: build it or install and save again)"))


def main(argv):
    if argv == ["save"]:
        names, copied = STORE.save(appset.guest_apps(guest_output("ls " + appset.GUEST_PLUGINS)), fetch)
        print("saved %d apps (%d copied from the guest): %s" % (len(names), len(copied), " ".join(names)))
    elif argv == ["show"]:
        show()
    elif argv == ["forget"]:
        STORE.forget()
        print("forgotten: the emulator boots with every app of %s" % STORE.catalog)
    elif argv == ["compose"]:
        folder, missing = STORE.compose()
        for name in missing:
            print("emu_apps: saved app %s has no files, left out" % name, file=sys.stderr)
        print(folder)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
