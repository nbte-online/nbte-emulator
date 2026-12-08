#!/usr/bin/env bash
# Підняти емулятор NBT Evo у WSL2/Ubuntu з мінімального firmware-набору.
# Запуск із WSL:  PSDZ="/mnt/c/EC-Apps/ESG/E-Sys/psdzdata" bash emulator/setup_emu.sh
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
echo "[*] firmware джерело: $PSDZ"

# підхопити вже встановлений Nix (пробуємо всі відомі профілі)
load_nix(){ for p in /nix/var/nix/profiles/default/etc/profile.d/nix-daemon.sh \
                      /nix/var/nix/profile/etc/profile.d/nix-daemon.sh \
                      "$HOME/.nix-profile/etc/profile.d/nix.sh"; do
              [ -e "$p" ] && . "$p" 2>/dev/null || true; done; }
load_nix
if ! command -v nix >/dev/null 2>&1; then
  echo "[*] ставлю Nix (Determinate, flakes одразу)..."
  curl --proto '=https' --tlsv1.2 -sSf -L https://install.determinate.systems/nix | sh -s -- install --no-confirm
  load_nix
fi
command -v nix >/dev/null 2>&1 || { echo ">> Nix є, але не в PATH. Відкрий НОВИЙ WSL-термінал і запусти скрипт ще раз."; exit 1; }
echo "[*] nix: $(nix --version)"

# firmware на Linux-ФС
if [ ! -d "$DEST/psdzdata/swe/swfl" ]; then
  echo "[*] копіюю firmware у $DEST (2.1 ГБ)..."; mkdir -p "$DEST"; cp -r "$PSDZ" "$DEST/psdzdata"
else echo "[*] firmware уже в $DEST"; fi

# емулятор
cd "$DEST"
[ -d bimmulator ] || git clone https://github.com/agent00jackson/bimmulator
cd bimmulator
cat > idrive6.toml <<TOML
psdzdata = "$DEST/psdzdata"
modules  = ["head-unit"]
TOML
echo "[*] idrive6.toml:"; cat idrive6.toml

echo "[*] prepare (перший раз кілька хвилин, багато build-логу — норм)..."
nix run .#idrive6 -- --prepare-only

cat <<DONE

[OK] Готово. Запуск UI:
  cd "$DEST/bimmulator"
  nix run .#idrive6 -- --web      # браузер: http://127.0.0.1:8090
DONE
