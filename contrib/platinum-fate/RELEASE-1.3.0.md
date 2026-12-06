# Platinum Fate 1.3.0

В Mac OS 9.1 появилась поддержка Ethernet. Профиль Power Mac G4
подключает эмулируемую PCI-карту Apple UniNorth GMAC. SLIRP выдаёт
гостю IPv4-адрес по DHCP, предоставляет DNS и передаёт исходящие
соединения через NAT. Для запуска сетевого режима права root не нужны.

```sh
./contrib/platinum-fate/run.py --disk /путь/к/macos9.img --network user
```

В Platinum Fate Exchange 1.3.0 тот же режим включается в настройках запуска
и запоминается между запусками. По умолчанию Ethernet выключен.
В Mac OS 9.1 выберите **Ethernet** и **Используя сервер DHCP** в панели
**TCP/IP**. Для самостоятельной сборки нужны libslirp и флаг
`--enable-slirp`.

На копии рабочей Mac OS 9.1 подтверждены обнаружение карты Apple
`106b:0021`, получение адреса `10.0.2.15` по DHCP, загрузка страницы
с Linux-хоста в Internet Explorer 5 (HTTP 200) и монтирование EXCHANGE.
Сетевой режим этого выпуска рассчитан на IPv4 и исходящие соединения.

Исходники форка, лаунчера и утилиты EXCHANGE доступны по GPL. Для
загрузки гостя потребуется собственный образ Mac OS 9. Документация
по настройке сети, сборке и лицензиям находится в
[`contrib/platinum-fate/`](https://github.com/meg4creep/platinum-fate/tree/v1.3.0/contrib/platinum-fate).
