# nbte-emulator

Головний блок NBT Evo (iDrive 6, ID6) з приладовою панеллю 6WB, що працює без вікна на твоєму комп'ютері з
нашими апками: щоб розробляти й перевіряти апки без авто. Побудовано на
[bimmulator](https://github.com/agent00jackson/bimmulator) (QEMU + Nix, автори agent00jackson і andytrofimov);
цей репозиторій — встановлення, запуск і інструменти навколо нього.

[English](README.md)

## Що потрібно

- macOS (Apple Silicon або Intel) або Linux / WSL2, приблизно 10 ГБ вільного місця.
- **psdzdata** з програмами головного блоку (`swe/swfl`). Будь-що з:
  - тека psdzdata зі встановленого **E-Sys** або **ISTA** (наприклад `C:\EC-Apps\ESG\E-Sys\psdzdata`):
    у ній уже є SWFL-файли NBT Evo;
  - мінімальний набір із **дампу власного блоку** (головний блок `swfl_00002719 / 0000271a / 00002720`
    на I-level `007_030_001`, за бажанням 6WB `swfl_00003e5b / 00003e5c / 00003e5d`).

  Прошивок BMW у цьому репозиторії немає: їх приносиш ти. `SHA256SUMS.txt` перелічує файли перевіреного набору,
  щоб звірити свої: `shasum -a 256 -c SHA256SUMS.txt` усередині `psdzdata/swe/swfl`.

## Встановлення (один раз)

```bash
PSDZ=/шлях/до/psdzdata bash setup_emu_mac.sh     # macOS: ставить Nix, клонує bimmulator, готує прошивку
PSDZ=/mnt/c/EC-Apps/ESG/E-Sys/psdzdata bash setup_emu.sh   # WSL2 / Ubuntu
```

Обидва копіюють psdzdata у `~/nbtevo_emu/psdzdata` і клонують bimmulator у `~/nbtevo_emu/bimmulator`.

## Запуск

```bash
python3 tools/emu.py up        # запустити без вікна (або підхопити запущений), дочекатись HMI, відкрити SSH і UDP-порт апок
python3 tools/emu.py status    # чи працює, чи відповідає гість, скільки вільної пам'яті
python3 tools/emu.py restart   # після годин перевірок HMI бракує пам'яті: це повертає його
python3 tools/emu.py down
sh run.sh window               # з видимим вікном (macOS) замість безвіконного
sh run.sh clean                # стоковий HMI без апок: для порівняння
```

`run.sh` бере налаштування з оточення; усі необов'язкові:

| Змінна | Типово | Що це |
|---|---|---|
| `BIMMULATOR` | `~/nbtevo_emu/bimmulator` | тека bimmulator |
| `PSDZ` | `~/nbtevo_emu/psdzdata` | psdzdata з `swe/swfl` (E-Sys / ISTA / власний дамп) |
| `NBTE_PACKAGES` | `packages/` | зібрані апки для завантаження (кожна — тека з `nbtapp.ini`) |
| `EMU_BASE_CODING` | `work/coding/base.json` | кодування віртуального блоку (імена з бібліотеки кодування) |
| `EMU_LANGUAGE` | English UK | мова, з якою стартує HMI, напр. `GERMAN` (`emu.py up --language GERMAN`) |
| `EMU_LANGUAGES` | `RUSSIAN GERMAN` | додаткові мови в налаштуваннях iDrive |
| `EMU_CODING` | | додаткове кодування, напр. `"MFL=1 HUD_ENTERTAINMENTLIST=1"` |
| `EMU_CID_TOUCH` | `1` | `0` лишає CID без сенсора |

Кодування тут стосується лише віртуального блоку; в авто нічого не йде.

## Інструменти

| Інструмент | Що робить |
|---|---|
| `tools/emu.py` | запуск / зупинка / стан, описано вище |
| `tools/emu_apps.py` | з якими апками стартувати: `save`, `show`, `forget`, `compose` |
| `tools/emu_hostfwd.py` | додати або показати UDP/TCP-переадресації в запущений емулятор (QMP) |
| `tools/guest_serial.py` | одна shell-команда в гості через серійну консоль (коли SSH ще не піднявся) |
| `tools/kombi_hotpatch.py` | на ходу завантажити перезібраний replay-фікстур приладки в запущений 6WB |
| `vendor/nbte` | [nbte SDK](https://github.com/nbte-online/nbte-sdk) (`nbte.emu`: SSH до гостя, меню, плитки) |

Для керування HMI (клавіші, скриншоти, обхід екранів) —
[nbte-devtools](https://github.com/nbte-online/nbte-devtools). Апки для завантаження —
[nbte-verified-apps](https://github.com/nbte-online/nbte-verified-apps).

## Обмеження

Лише емулятор. Він крутить справжню програму HMI, але за ним немає авто: дані автомобіля йдуть із
replay-фікстурів і веб-інтерфейсу. GPU емулюється через ANGLE (Metal на macOS), тож повільніше, ніж в авто.

Ліцензія: [PolyForm Noncommercial 1.0.0](LICENSE.md). bimmulator і програми BMW — на своїх умовах.
