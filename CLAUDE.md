# ID6-емулятор (`emulator/`) — вказівник

> Підхоплюється автоматично, коли працюєш у `emulator/`. Деталь кореневого [../CLAUDE.md](../CLAUDE.md)
> (карта монорепо й етична межа — там). Для людей: [README.md](README.md) / [README.uk.md](README.uk.md).

Головний блок NBT Evo (ID6) з 6WB-приборкою, headless на комп'ютері, з нашими апками — щоб розробляти й оглядати
застосунки без авто. Збудований на `bimmulator` (QEMU + Nix); цей репо — налаштування, лаунчер і тули навколо.
BMW-прошивки тут немає: psdzdata користувач приносить свою (див. [README.md](README.md), `SHA256SUMS.txt`).

Рушій живе поза репо: `~/nbtevo_emu/bimmulator` (+ `~/nbtevo_emu/psdzdata`), готується `setup_emu*.sh` один раз.

```bash
python3 ../tools/emu.py up        # підняти headless (або підхопити запущений), дочекатись HMI, відкрити SSH + UDP апок
python3 ../tools/emu.py status    # працює? гість відповідає? вільна пам'ять
python3 ../tools/emu.py restart   # після годин оглядів HMI впирається в пам'ять — це піднімає назад
python3 ../tools/emu.py down
sh run.sh window                  # з видимим вікном (macOS) замість headless
sh run.sh clean                   # стокова HMI без апок — для порівняння
```

Деталі й інші тули емулятора: [../docs/sdk-tools.md](../docs/sdk-tools.md). Чому Docker-мок, а не повна QEMU-ОС
для *asset-tool* (інша задача) — [../docs/decisions.md](../docs/decisions.md) (D5). Роутер усіх доків:
[../docs/README.md](../docs/README.md).
