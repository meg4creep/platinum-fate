# Platinum Fate на QEMU

Локальный форк QEMU Screamer 9.1.0, исходная ревизия `1c47688ed6`.
Машина `platinum-fate` использует Mac99, PowerPC 7400, TCG, 128 МиБ RAM
и профиль PMU с USB-клавиатурой и мышью. По умолчанию прошивка берётся из
`pc-bios/openbios-ppc` форка. Гостевой звук обслуживает Screamer.

## Запуск

Выполните из каталога `platinum-fate-qemu`. По умолчанию загружается
`../platinum_fate/disks/macos91-20g.img` со скопированной установленной
Mac OS 9.1. Исходный диск 2 ГиБ доступен через `--disk ../platinum_fate/disks/macos91.img`.

```sh
./contrib/platinum-fate/run.py
./contrib/platinum-fate/run.py --share-disk ../platinum_fate/disks/exchange.img
```

Первый щелчок в окне SDL захватывает мышь. F12 переключает захват, F11
переключает полноэкранный режим. По умолчанию запрашивается 1920×1080.
Если гостевая настройка установила 640×480, откройте «Пульты → Мониторы»
в меню Apple и выберите 1920×1080. После штатного выключения на проверенном
диске режим сохранился при следующей загрузке. Если на существующем диске
появится ДискДоктор, дождитесь результата проверки и нажмите «Продолжить».

Стартовый WAV из старого проекта воспроизводится через `aplay`,
если он доступен. `--no-chime` отключает стартовый WAV. Для гостевого
звука предусмотрены `--audio sdl`, `--audio none` и, например,
`--audio wav,path=guest.wav`.

Для загрузки с установочного CD укажите ISO. Если указать и `--disk`,
образ HDD будет доступен установщику. Пример загрузки с CD с исправленным
OpenBIOS предыдущего Platinum Fate и CUDA/ADB:

```sh
./contrib/platinum-fate/run.py --cdrom /home/pudge/macos91_ru.iso \
  --rom ../platinum_fate/bios/openbios-hfs.bin --via cuda
```

## Ethernet

Platinum Fate 1.3.0 подключает к Mac99 эмулируемую PCI-карту **Apple
UniNorth GMAC** (модель QEMU `sungem`). SLIRP предоставляет гостю IPv4,
DHCP, DNS и NAT без настройки сетевого интерфейса Linux.

1. Соберите эмулятор с `--enable-slirp` и запустите гостя:

   ```sh
   ./contrib/platinum-fate/run.py --disk /путь/к/macos9.img --network user
   ```

   В **Platinum Fate Exchange** ту же опцию можно сохранить в **Настройки
   запуска… → Подключить Ethernet (DHCP и NAT)**.
2. Откройте **Apple → Пульты → TCP/IP**. Выберите **Ethernet** и
   **Используя сервер DHCP**, закройте окно и сохраните настройки.
3. Откройте сетевую программу, чтобы активировать TCP/IP. При повторном
   открытии панели ожидаются адрес `10.0.2.15`, маска `255.255.255.0`,
   шлюз `10.0.2.2` и DNS `10.0.2.3`. Для проверки можно открыть из гостя
   локальную страницу `http://10.0.2.2:8000/`, предварительно запустив
   на Linux `python3 -m http.server 8000 --bind 127.0.0.1 --directory /путь/к/тестовой-папке`.

Если Ethernet отсутствует в списке, проверьте, что при запуске включена
сеть и в госте активны расширения Ethernet и Open Transport. Если QEMU
отклоняет сетевой бэкенд `user`, проверьте наличие `user` в выводе
`build-pf/qemu-system-ppc -netdev help` и при необходимости пересоберите
эмулятор с libslirp.

В режиме NAT соединения инициирует гость. Доступ с физической сети к
гостю и AppleTalk через NAT не предусмотрены. Совместимость с современными
HTTPS-сайтами зависит от TLS и сертификатов браузера Mac OS 9.
`--network none` отключает адаптер и действует по умолчанию.
[Сетевая документация QEMU](https://www.qemu.org/docs/master/system/devices/net.html).

## Том EXCHANGE

Рабочий `exchange.img` содержит FAT32/APM и имеет размер 5 ГиБ.
Прежний том FAT16 на 64 МиБ сохранён как `exchange-64m.img`.

### Оконный конвертер для Linux

```sh
sudo apt install ./build-pf/platinum-fate-exchange_1.3.0_all.deb
```

Откройте **Platinum Fate Exchange** из меню приложений. Пока эмулятор
выключен, выберите файл или папку и нажмите **Упаковать и записать**.
Кнопка **Запустить Mac OS 9** загружает локальный эмулятор и подключает
выбранный образ EXCHANGE. После загрузки гостя перетащите
ZIP с EXCHANGE на значок StuffIt Expander. В установленной системе он лежит
в «Программы (Mac OS 9) → Утилиты Интернет → Aladdin Folder → StuffIt Expander 5.5».
Упаковка использует обычный
ZIP без ZIP64. Для существующих классических приложений Mac используйте
заранее подготовленный архив с сохранёнными ветвями ресурсов.

[Пошаговое руководство по Exchange](EXCHANGE.md).
Сборка пакета: `./contrib/platinum-fate/desktop/build-deb.sh`.

### Командная строка

```sh
./contrib/platinum-fate/exchange.py list ../platinum_fate/disks/exchange.img
./contrib/platinum-fate/exchange.py put ../platinum_fate/disks/exchange.img ./FILE.TXT
./contrib/platinum-fate/exchange.py get ../platinum_fate/disks/exchange.img FILE.TXT ./copy.txt
```

Запуск блокирует образ EXCHANGE на время работы гостя. Выключите Mac OS
через Finder перед переносом файлов. Команда `create` создаёт том на 5 ГиБ,
а `create --size-mib 64` — прежний том FAT16. Утилите требуется `mtools`.
Запускайте EXCHANGE с установленной Mac OS 9.1.

## Сборка

Готовый локальный бинарник находится в `build-pf/qemu-system-ppc`.
Исходники QEMU 9.1 требуют пути конфигурации без пробелов. Символьная
ссылка позволяет собрать их в текущем рабочем каталоге с пробелами.
При первой сборке с чистого клона конфигуратор загружает зависимости Meson.
Для локальной копии с подготовленными зависимостями можно добавить
`--disable-download`. На Debian нужны `build-essential`, `ninja-build`,
`pkg-config`, `python3-venv`, `libglib2.0-dev`, `libsdl2-dev`,
`libslirp-dev` и `git`.

```sh
qemu_src=$PWD
qemu_work=$(mktemp -d)
ln -s "$qemu_src" "$qemu_work/src"
mkdir "$qemu_work/build"
(
  cd "$qemu_work/build"
  "$qemu_work/src/configure" --target-list=ppc-softmmu --enable-sdl --enable-slirp \
    --disable-docs --disable-werror --disable-pixman -Dfdt=internal
  ninja qemu-system-ppc
)
mkdir -p build-pf
install -m 755 "$qemu_work/build/qemu-system-ppc" build-pf/qemu-system-ppc
```

## Что перенесено

| Наработка | Реализация в форке |
| --- | --- |
| Загрузка с ATA и CD, гостевые I/O и прерывания | Mac99, MacIO ATA/ATAPI, DBDMA, OpenPIC, OHCI и PMU или CUDA из QEMU |
| PowerPC G4, AltiVec, FPU, BAT и страничная MMU | PowerPC TCG и MMU QEMU. Оригинальные C++ реализации и диагностические тесты остались в соседнем проекте |
| Исправление HFS OpenBIOS | [Исходный патч](firmware/openbios-hfs-open.patch) и запуск проверенного ROM через `--rom`. Патч рассчитан на OpenBIOS `af97fd7af5e7`. Комплектный Screamer ROM представляет отдельную сборку |
| Том обмена и защита от параллельной записи | FAT32/APM на 5 ГиБ, поддержка старого FAT16, оконный ZIP-конвертер и блокировка на время жизни QEMU |
| SDL, захват мыши, F11/F12 и стартовый WAV | Окно QEMU SDL2 и настройки запуска Platinum Fate |
| Ethernet | Apple UniNorth GMAC в Mac99 и IPv4 DHCP/NAT через libslirp |
| Кадры и диагностика гостя | QMP `screendump` в PPM даже в сборке без pixman, команды QMP для ввода, блоков, устройств и трассировки |

Для автоматизированных прогонов используйте копии дисков и параметры
`--display none --qmp stdio --no-chime`. Событие гостевого выключения
приходит через QMP как `SHUTDOWN` с `guest: true`.

## Проверки миграции

| Прогон | Первый зафиксированный результат |
| --- | --- |
| Чистый диск ATA 2 ГиБ | Меню Finder к 31 с |
| Чистый диск после выбора 1920×1080 и выключения через Finder | Рабочий стол 1920×1080 к 33 с |
| Копия текущего `disks/macos91.img` | Меню Finder к 42 с после «Продолжить» в ДискДокторе |
| Установочный CD с исправленным HFS ROM и CUDA | Рабочий стол к 22 с |

Времена — верхние границы по периодическим снимкам QMP. На установленной
системе проверены Command+W, движение мыши, монтирование EXCHANGE,
блокировка активного тома и побайтный цикл `put → get`. Горячие клавиши
проверены через события SDL. Гостевой «Колокол2» записан Screamer в WAV.
Локальные журналы и кадры лежат в `build-pf/`.

На расширенной копии установленной системы проверены HFS+, холодная
загрузка до Finder и одновременное подключение тома EXCHANGE на 5 ГиБ.
Finder показал `PFTEST.ZIP` из конвертера и 4,99 ГБ свободного места на EXCHANGE.
StuffIt Expander 5.5 распаковал тестовый архив прямо на EXCHANGE.
