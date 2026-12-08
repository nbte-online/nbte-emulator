#!/bin/sh
# run.sh - start the NBT Evo ID6 emulator (bimmulator: head unit + 6WB cluster in QEMU) with our apps.
#
#   sh emulator/run.sh [headless|window|clean]
#     headless  no window (default; tools/emu.py up calls this): for the dev tools, reviews and tests
#     window    a visible window (macOS cocoa)
#     clean     no window, stock HMI only (no apps): to compare against
#
# Where things are (environment variables, all optional):
#   BIMMULATOR       the bimmulator checkout                    default ~/nbtevo_emu/bimmulator
#   PSDZ             psdzdata with swe/swfl: from an E-Sys / ISTA installation or your own unit's dump
#                                                               default ~/nbtevo_emu/psdzdata (setup_emu*.sh puts it)
#   EMU_BASE_CODING  coding of the virtual unit (JSON, names of the coding library)
#                                                               default work/coding/base.json, else the stock coding
#   EMU_PROFILE      HMI profile inside bimmulator              default profiles/f32-x20511i-id6-light-shadercap.json
#   EMU_USB_STICK    USB stick image                            default local/usb-stick.img when it exists
# Emulator-only coding on top of the base; none of it goes to a car:
#   EMU_CID_TOUCH=0     keep a CID without touch (it also switches off touch in the web UI and hmi_tap)
#   EMU_LANGUAGES=...   languages offered in iDrive settings > Language besides English UK, as LANGUAGE_<NAME> of
#                       the coding library (default: RUSSIAN GERMAN, so TextDB texts can be checked); "" for none
#   EMU_LANGUAGE=NAME   the language the HMI starts in (coded as master, English becomes a list entry)
#   EMU_CODING="NAME=VALUE ..."  extra parameters, e.g. "MFL=1 HUD_ENTERTAINMENTLIST=1"
#   work/coding/extra.json       extra parameters kept by the Coding tab of the emulator page
# The apps it boots with: packages/ of the monorepo, or the set kept by tools/emu_apps.py save.
MODE="${1:-headless}"
D=$(cd "$(dirname "$0")" && pwd)
if [ -f "$D/tools/emu.py" ]; then N=$D; else N=$(cd "$D/.." && pwd); fi   # nbte-emulator repo / monorepo
W=$N/work
mkdir -p "$W/coding" || exit 1
BIMMULATOR="${BIMMULATOR:-$HOME/nbtevo_emu/bimmulator}"
PSDZ="${PSDZ:-$HOME/nbtevo_emu/psdzdata}"
[ -d "$BIMMULATOR" ] || { echo "run.sh: no bimmulator in $BIMMULATOR: run setup_emu_mac.sh" >&2; exit 1; }
[ -d "$PSDZ/swe/swfl" ] || { echo "run.sh: no swe/swfl in $PSDZ: set PSDZ" >&2; exit 1; }
case "$MODE" in
  window)   DISPLAY_KIND=cocoa ;;
  headless|clean) DISPLAY_KIND=none ;;
  *) echo "run.sh: unknown mode $MODE (headless, window, clean)" >&2; exit 1 ;;
esac
CONFIG=$W/idrive6-$MODE.toml
printf 'psdzdata = "%s"\nmodules  = ["head-unit", "6wb"]\ndisplay  = "%s"\n' "$PSDZ" "$DISPLAY_KIND" > "$CONFIG"

BASE="${EMU_BASE_CODING:-$W/coding/base.json}"
CODING=$W/coding/emu.json
EMU_CODING="${EMU_CODING:-}" EMU_CID_TOUCH="${EMU_CID_TOUCH:-1}" EMU_LANGUAGES="${EMU_LANGUAGES-RUSSIAN GERMAN}" \
EMU_LANGUAGE="${EMU_LANGUAGE:-}" python3 -c '
import json, os, sys
coding = json.load(open(sys.argv[1])) if os.path.exists(sys.argv[1]) else {}
if os.path.exists(sys.argv[3]):
    coding.update(json.load(open(sys.argv[3])))
if os.environ["EMU_CID_TOUCH"] == "1":
    coding["CID_TOUCH"] = 1
for name in os.environ["EMU_LANGUAGES"].split():
    coding["LANGUAGE_" + name] = "list"
if os.environ["EMU_LANGUAGE"]:
    coding["LANGUAGE_ENGLISH_UK"] = coding["LANGUAGE_ENGLISH_US"] = "list"
    coding["LANGUAGE_" + os.environ["EMU_LANGUAGE"]] = "master"
for pair in os.environ["EMU_CODING"].split():
    name, value = pair.split("=", 1)
    coding[name] = int(value) if value.isdigit() else value
json.dump(coding, open(sys.argv[2], "w"), indent=1)' "$BASE" "$CODING" "$W/coding/extra.json" || exit 1

if [ "$MODE" = clean ]; then
  PLUGINS=$W/plugins-clean
  mkdir -p "$PLUGINS"
else
  PLUGINS=$(python3 "$N/tools/emu_apps.py" compose) || exit 1
fi
USB="${EMU_USB_STICK:-$N/local/usb-stick.img}"
[ -f "$USB" ] && export IDRIVE_USB_STICK_IMAGE="$USB"
cd "$BIMMULATOR" || exit 1
IDRIVE_HMI_PLUGINS_DIR=$PLUGINS \
IDRIVE_HMI_CODING_JSON=$CODING \
IDRIVE_HMI_PROFILE_PATH="${EMU_PROFILE:-profiles/f32-x20511i-id6-light-shadercap.json}" \
IDRIVE_GUEST_TELNET_PORT=2323 \
IDRIVE_SLOG_CONSOLE_SEVERITY=off \
exec nix run .#idrive6 -- --config "$CONFIG"
