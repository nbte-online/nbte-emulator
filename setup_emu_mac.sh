#!/usr/bin/env bash
# NBT Evo емулятор на macOS (Apple Silicon або Intel) через Nix + bimmulator.
# Запуск:  PSDZ=/шлях/до/psdzdata bash emulator/setup_emu_mac.sh   (psdzdata з E-Sys / ISTA або власний набір)
set -euo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="$HOME/nbtevo_emu"
# psdzdata (E-Sys / ISTA database, or the minimal set from your own unit): $PSDZ, else ./psdzdata next to this script,
# else ../local/psdzdata (the monorepo). It must contain swe/swfl.
PSDZ="${PSDZ:-}"
for p in "$PSDZ" "$SRC/psdzdata" "$SRC/../local/psdzdata"; do
  [ -n "$p" ] && [ -d "$p/swe/swfl" ] && { PSDZ="$(cd "$p" && pwd)"; break; }
done
[ -n "$PSDZ" ] && [ -d "$PSDZ/swe/swfl" ] || { echo "!! не бачу psdzdata/swe/swfl: задай PSDZ=/шлях/до/psdzdata (E-Sys або ISTA)"; exit 1; }
load_nix(){ for p in /nix/var/nix/profiles/default/etc/profile.d/nix-daemon.sh \
                      "$HOME/.nix-profile/etc/profile.d/nix.sh"; do [ -e "$p" ] && . "$p" 2>/dev/null || true; done; }
load_nix
if ! command -v nix >/dev/null 2>&1; then
  echo "[*] ставлю Nix (Determinate)..."
  curl --proto '=https' --tlsv1.2 -sSf -L https://install.determinate.systems/nix | sh -s -- install --no-confirm
  load_nix
fi
command -v nix >/dev/null 2>&1 || { echo ">> Nix є, але не в PATH — відкрий НОВИЙ Terminal і запусти скрипт ще раз."; exit 1; }
echo "[*] nix: $(nix --version)"
[ -d "$DEST/psdzdata/swe/swfl" ] || { echo "[*] копіюю firmware у $DEST..."; mkdir -p "$DEST"; cp -r "$PSDZ" "$DEST/psdzdata"; }
cd "$DEST"; [ -d bimmulator ] || git clone https://github.com/agent00jackson/bimmulator
cd bimmulator
cat > idrive6.toml <<TOML
psdzdata = "$DEST/psdzdata"
modules  = ["head-unit"]
TOML
echo "[*] idrive6.toml:"; cat idrive6.toml
echo "[*] prepare..."; nix run .#idrive6 -- --prepare-only
echo; echo "[OK] Запуск:  cd \"$DEST/bimmulator\" && nix run .#idrive6   (нативне вікно, ANGLE через Metal)"
