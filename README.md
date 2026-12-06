# Platinum Fate 1.3.0

Локальная машина для классической Mac OS на Linux на основе QEMU Screamer.
Профиль Power Mac G4 включает гостевой звук Screamer, окно SDL, горячие
клавиши и виртуальный Ethernet Apple UniNorth GMAC. Лаунчер Platinum Fate
Exchange запускает Mac OS 9 и переносит файлы через отдельный диск.

- [Настройка Ethernet и проверка связи](contrib/platinum-fate/README.md#ethernet)
- [Установка и пошаговый урок по Exchange](contrib/platinum-fate/EXCHANGE.md)
- [Сборка, параметры запуска и результаты проверок](contrib/platinum-fate/README.md)
- [Лицензии, происхождение исходников и публикация](contrib/platinum-fate/PUBLICATION.md)
- [Исходная документация QEMU](README.rst)

Linux-пакет содержит лаунчер и утилиту переноса. Для запуска нужны отдельно
собранный эмулятор и собственный загрузочный RAW-образ Mac OS 9.

```sh
./contrib/platinum-fate/run.py --disk /путь/к/macos9.img --network user
```

Для сети соберите эмулятор с `--enable-slirp`. В Mac OS 9.1 выберите
Ethernet и DHCP в панели **TCP/IP**. По умолчанию запуск остаётся автономным.

Для отчёта об ошибке укажите версию Platinum Fate и Mac OS, дистрибутив
Linux, параметры запуска и шаги для воспроизведения. Приложите вывод
эмулятора, убрав из него личные данные и пути.
