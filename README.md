# nbte-emulator

The NBT Evo (iDrive 6, ID6) head unit with the 6WB cluster, running headless on your computer, with our apps loaded:
for developing and reviewing apps without a car. Built on [bimmulator](https://github.com/agent00jackson/bimmulator)
(QEMU + Nix, by agent00jackson and andytrofimov); this repo is the setup, the launcher and the tools around it.

[Українська](README.uk.md)

## What you need

- macOS (Apple Silicon or Intel) or Linux / WSL2, with about 10 GB free.
- **psdzdata** with the head unit's software (`swe/swfl`). Either of:
  - the psdzdata folder of an **E-Sys** or **ISTA** installation (for example
    `C:\EC-Apps\ESG\E-Sys\psdzdata`): it already holds the NBT Evo SWFL files;
  - the minimal set from **your own unit's dump** (head unit `swfl_00002719 / 0000271a / 00002720` at I-level
    `007_030_001`, optionally the 6WB cluster `swfl_00003e5b / 00003e5c / 00003e5d`).

  No BMW firmware is in this repo: you bring your own. `SHA256SUMS.txt` lists the files of the tested set, so
  you can check yours: `shasum -a 256 -c SHA256SUMS.txt` inside `psdzdata/swe/swfl`.

## Set up (once)

```bash
PSDZ=/path/to/psdzdata bash setup_emu_mac.sh     # macOS: installs Nix, clones bimmulator, prepares the firmware
PSDZ=/mnt/c/EC-Apps/ESG/E-Sys/psdzdata bash setup_emu.sh   # WSL2 / Ubuntu
```

Both copy psdzdata to `~/nbtevo_emu/psdzdata` and clone bimmulator to `~/nbtevo_emu/bimmulator`.

## Run

```bash
python3 tools/emu.py up        # start headless (or adopt a running one), wait for the HMI, open SSH + the app UDP port
python3 tools/emu.py status    # running? does the guest answer? free memory
python3 tools/emu.py restart   # after hours of reviews the HMI runs low on memory: this brings it back
python3 tools/emu.py down
sh run.sh window               # with a visible window (macOS) instead of headless
sh run.sh clean                # stock HMI, no apps: to compare against
```

`run.sh` takes its settings from the environment; all are optional:

| Variable | Default | What |
|---|---|---|
| `BIMMULATOR` | `~/nbtevo_emu/bimmulator` | the bimmulator checkout |
| `PSDZ` | `~/nbtevo_emu/psdzdata` | psdzdata with `swe/swfl` (E-Sys / ISTA / own dump) |
| `NBTE_PACKAGES` | `packages/` | the built apps to boot with (each a folder with `nbtapp.ini`) |
| `EMU_BASE_CODING` | `work/coding/base.json` | coding of the virtual unit (names of the coding library) |
| `EMU_LANGUAGE` | English UK | language the HMI starts in, e.g. `GERMAN` (`emu.py up --language GERMAN`) |
| `EMU_LANGUAGES` | `RUSSIAN GERMAN` | extra languages offered in iDrive settings |
| `EMU_CODING` | | extra coding, e.g. `"MFL=1 HUD_ENTERTAINMENTLIST=1"` |
| `EMU_CID_TOUCH` | `1` | `0` keeps a CID without touch |

Coding here only codes the virtual unit; nothing goes to a car.

## Tools

| Tool | What |
|---|---|
| `tools/emu.py` | start / stop / status, described above |
| `tools/emu_apps.py` | which apps to boot with: `save`, `show`, `forget`, `compose` |
| `tools/emu_hostfwd.py` | add or list UDP/TCP forwards into the running emulator (QMP) |
| `tools/guest_serial.py` | one shell command in the guest over the serial console (when SSH is not up yet) |
| `tools/kombi_hotpatch.py` | hot-load a rebuilt cluster replay fixture into the running 6WB |
| `vendor/nbte` | the [nbte SDK](https://github.com/nbte-online/nbte-sdk) (`nbte.emu`: guest SSH, menu, tiles) |

For driving the HMI (keys, screenshots, crawling screens) use
[nbte-devtools](https://github.com/nbte-online/nbte-devtools). Apps to load:
[nbte-verified-apps](https://github.com/nbte-online/nbte-verified-apps).

## Limits

Emulator only. It runs the real HMI software, but there is no car behind it: vehicle data comes from replay
fixtures and the web UI. The GPU is emulated through ANGLE (Metal on macOS), so it is slower than the car.

Licence: [PolyForm Noncommercial 1.0.0](LICENSE.md). bimmulator and BMW software keep their own terms.
