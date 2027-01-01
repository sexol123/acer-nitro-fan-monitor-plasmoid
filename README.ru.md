# Acer Nitro Fan Monitor Plasmoid

[English version → README.md](README.md)

Виджет KDE Plasma 6, который показывает **скорость вентиляторов CPU / GPU (RPM)** и **температуры** ноутбуков Acer Nitro, рисует графики истории и — с дополнительным «продвинутым» провайдером — позволяет **переключать режимы** (Factory / Smart Autofan / Turbo) и задавать **ручную скорость** вентиляторов CPU и GPU.

Все значения берутся с реальных датчиков, ничего не симулируется.

- Компактный вид в панели (иконки + RPM) и полное окно: карточки, температуры, управление, графики
- 8 тем (Acer Nitro красная, NVIDIA зелёная, графит, серебро, Utterly Sweet и *Plasma System* под палитру KDE) и 5 стилей графиков, включая *KDE System Monitor* и *Plasma System*
- Независимые переключатели подписей: карточки, названия вентиляторов, RPM — отдельно для панели, карточек и графиков
- Пороги Warning / Critical, меняющие цвет иконок, текста и точек графика
- Анимация вращения вентиляторов (включена по умолчанию), свои цвета иконки и текста для каждого вентилятора

> **Статус:** проверен автором вживую на **Acer Nitro AN515-44**; встроенный DKMS-драйвер также включает карты регистров для **AN515-46, AN515-54, AN515-55, AN515-56, AN515-57, AN515-58, AN517-55** (из апстрима `acer-nitro-ec`) и опциональный параметр `force=1` для других моделей Nitro. См. [Поддерживаемые модели](#поддерживаемые-модели).

## Превью

| Acer Nitro (Red) | NVIDIA (Green) | Plasma System (KDE) |
| :---: | :---: | :---: |
| ![Тема Acer Nitro Red](Screenshot_1.png) | ![Тема NVIDIA Green](Screenshot_2.png) | ![Нативная тема Plasma System KDE](Screenshot_3.jpg) |

---

## На базе каких проектов

| Проект | Что взято |
| --- | --- |
| [limankotovic-byte/fan-monitor-plasmoid](https://github.com/limankotovic-byte/fan-monitor-plasmoid) | Исходный виджет, от которого сделан этот форк (интерфейс, анимация, темы) |
| [OrnelasD-Rogers/acer-nitro-ec](https://github.com/OrnelasD-Rogers/acer-nitro-ec) | hwmon-драйвер ядра и карты регистров EC для Acer Nitro AN515/AN517 (`AN515-44`, `AN515-46`/`54`/`55`/`56`/`57`/`58`, `AN517-55`) |
| [Totsamuychel/acer-nitro-control](https://github.com/Totsamuychel/acer-nitro-control) | Описание карты регистров EC, режимов (Factory / Turbo / Manual) и порогов Smart Autofan |
| Linux `ec_sys`, `hwmon`, `lm-sensors` | Источники данных только для чтения |

Здесь свои небольшой root-сервис, скрипты установки и мультимодельная адаптация драйвера под Acer Nitro AN515/AN517. Функции RAM / процессов / нагрузки GPU / лаунчера из перечисленных проектов **не** включены.

Лицензия: GPL-3.0-or-later ([LICENSE](LICENSE)); драйвер ядра — GPL-2.0.

---

## Поддерживаемые модели

| Модель | Статус |
| --- | --- |
| **Acer Nitro AN515-44** | ✅ Проверена автором: RPM, температуры, все режимы, ручное управление |
| **AN515-46, AN515-54, AN515-55, AN515-56, AN515-57, AN515-58, AN517-55** | 🟡 **Встроенная поддержка в DKMS-драйвере** по карте регистров апстрима [acer-nitro-ec](https://github.com/OrnelasD-Rogers/acer-nitro-ec) (автором вживую не проверялись — см. [Другие модели](#другие-модели-на-свой-риск)) |
| Другие Acer Nitro / другие ноутбуки | ⚠️ По умолчанию общий запасной вариант через hwmon/lm-sensors (без управления), либо явный запуск DKMS-драйвера с `force=1` / `FORCE=1` на свой риск |

Почему используется таблица моделей: значения лежат во встроенном контроллере (EC), а запись не в те регистры на постороннем ноутбуке может вызвать сбои. Встроенный DKMS-драйвер по DMI выбирает нужную раскладку температур для `AN515-44` и `AN515-46`/`54`/`55`/`56`/`57`/`58`/`AN517-55`, а на неизвестных моделях не загружается без явного `force=1`.

Узнать модель: `cat /sys/class/dmi/id/product_name`

---

## Требования

| Для чего | Что нужно |
| --- | --- |
| Виджет | KDE Plasma 6, Python 3 (`kpackagetool6` нужен для `./install.sh` и `.plasmoid`; для `.deb` / `.rpm` / Arch-пакетов не требуется) |
| Температуры без доступа к EC | `lm-sensors` (необязательно, если их уже даёт hwmon) |
| **Провайдер 1** (RPM, только чтение) | systemd, OpenRC или runit; `/usr/bin/python3`; модуль ядра `ec_sys`; debugfs |
| **Провайдер 2** (режимы + ручное управление) | systemd, OpenRC или runit; `dkms`; заголовки ядра под `uname -r`; компилятор (GCC или LLVM/Clang для ядер, собранных LLVM); `sudo`. При Secure Boot может понадобиться подпись модуля |

Установка зависимостей (названия пакетов зависят от дистрибутива; автор использовал только семейство Debian/Ubuntu, остальное — ориентир, не проверено):

```sh
# Debian / Ubuntu / PikaOS
sudo apt install dkms linux-headers-$(uname -r) build-essential lm-sensors python3
# Arch / CachyOS / Manjaro
sudo pacman -S dkms linux-headers base-devel lm_sensors python
# Fedora
sudo dnf install dkms kernel-devel gcc make lm_sensors python3
```

---

## Установка

### Какой провайдер выбрать?

| | Провайдер 1 — только чтение | Провайдер 2 — продвинутый драйвер |
| --- | --- | --- |
| RPM вентиляторов | ✅ | ✅ |
| Температуры CPU / GPU / EC | через lm-sensors | ✅ из EC |
| Кнопки Factory / Smart / Turbo | ❌ | ✅ |
| Ручная скорость CPU/GPU (20–100%) | ❌ | ✅ |
| Сборка модуля ядра | нет | да (DKMS) |
| Риск | минимальный (читает EC, ничего не пишет) | запись регистров вентиляторов через проверяющий сервис |

Если сомневаетесь — начните с Провайдера 1, позже можно переключиться повторным запуском установщика.

### Быстрая установка (рекомендуется)

```sh
git clone --branch main https://github.com/sexol123/acer-nitro-fan-monitor-plasmoid.git
cd acer-nitro-fan-monitor-plasmoid
./install.sh
```

Запускайте от обычного пользователя, **без** `sudo`: пароль спросят через `sudo` (или `doas`) только для системных частей. Скрипт:

1. спрашивает: поставить Провайдер 1, Провайдер 2, удалить всё или обновиться с GitHub (либо флаги `./install.sh --service`, `--advanced-driver`, `--uninstall`, `--update`);
2. устанавливает провайдер (при сбое сборки продвинутого — откат на Провайдер 1);
3. устанавливает/обновляет виджет;
4. спрашивает, перезапустить ли Plasma сейчас (`restart-plasma.sh`).

Затем добавьте **Acer Nitro Fan Monitor Plasmoid** через «Добавить виджеты» (ПКМ по панели/рабочему столу).

> **Продвинутый провайдер, первая установка:** установщик добавляет вас в группу `acer-nitro-control`. **Один раз выйдите из сессии и войдите снова**, иначе виджет не получит доступ к сокету управления и покажет *«Fan controls unavailable»*.

Повторный запуск `./install.sh` безопасен: он обновит файлы уже установленного провайдера, дождётся появления сокета управления и проверит, что сервис отвечает.

### Обновление

Чтобы подтянуть свежую версию с GitHub и автоматически обновить установленный провайдер (Провайдер 1, Провайдер 2 или только виджет) и пакет плазмоида:

```sh
./update.sh
# или: ./install.sh --update (либо пункт 4 в меню)
```

### Только виджет (без сервисов датчиков)

```sh
kpackagetool6 -t Plasma/Applet -i acer-nitro-fan-monitor-2.6.4.plasmoid   # первая установка
kpackagetool6 -t Plasma/Applet -u acer-nitro-fan-monitor-2.6.4.plasmoid   # обновление
```

Виджет покажет то, что отдают hwmon / lm-sensors, а также выведет карточку настройки с кнопками в один клик **Install in Terminal**, **Copy Command** и **GitHub**, чтобы быстро доустановить нужный провайдер.

### Пакеты (`.deb`, `.rpm`, Arch Linux — всё в одном с DKMS)

Готовые единые пакеты `.deb`, `.rpm`, `.pkg.tar.zst` и `.plasmoid` собираются автоматически в GitHub Actions (`.github/workflows/release-packages.yml`) и прикрепляются к тегированным [GitHub Releases](https://github.com/sexol123/acer-nitro-fan-monitor-plasmoid/releases). В одном пакете `acer-nitro-fan-monitor` сразу идут виджет Plasma 6, DKMS-драйвер `acer-nitro-ec-control` для моделей Acer Nitro AN515/AN517 и сервис управления вентиляторами — установил и работает с полными возможностями.

Для режима только чтения (`ec-reader`), установки без DKMS, других init-систем или ручных сценариев используйте `./install.sh` и команды из разделов выше.

```sh
# Debian / Ubuntu / PikaOS (локальная сборка или скачанный файл из Releases)
python3 packaging/deb/build_deb.py
sudo apt install ./dist/acer-nitro-fan-monitor_2.6.4_all.deb

# Fedora / RPM
sudo dnf install ./acer-nitro-fan-monitor-2.6.4-*.noarch.rpm

# Arch Linux (локальная сборка через PKGBUILD или установка скачанного пакета из Releases)
cd packaging/arch && makepkg -si
# либо сразу скачанный .pkg.tar.zst:
sudo pacman -U ./acer-nitro-fan-monitor-2.6.4-*-any.pkg.tar.zst
```

> **Важно при установке из пакетов:**
> 1. Если раньше виджет ставился локально через `./install.sh` или `kpackagetool6`, удалите пользовательскую копию, иначе она перекроет системный пакет: `kpackagetool6 -t Plasma/Applet -r com.sexol123.acernitrofanmonitor`.
> 2. Пакеты `.deb` и `.rpm` сами останавливают старый `acer-nitro-ec-reader.service`, собирают DKMS (при наличии заголовков ядра), добавляют `$SUDO_USER` в группу `acer-nitro-control` и включают `acer-nitro-fan-control.service` — после первой установки **перезайдите в сессию**, чтобы права группы применились. На Arch дополнительно выполните `sudo usermod -aG acer-nitro-control $USER` (затем перелогиньтесь) и `sudo systemctl enable --now acer-nitro-fan-control.service`.

### Ручная установка провайдера

```sh
sudo ./system/install-readonly-ec-reader.sh        # Провайдер 1
sudo ./advanced/install-hwmon-control-driver.sh    # Провайдер 2
```

### Перезапуск Plasma

После обновления Plasma может держать старый QML в памяти. Используйте скрипт:

```sh
./restart-plasma.sh
```

Он вызывает `systemctl --user restart plasma-plasmashell.service`, а в сессиях без systemd использует `kquitapp6` + `kstart` / `setsid`.

### Дистрибутивы без systemd (OpenRC, runit, s6…)

- **OpenRC** (Gentoo, Artix OpenRC, Alpine) и **runit** (Void Linux, Artix runit, Devuan) **поддерживаются автоматически** скриптом `./install.sh` и установщиками/удалителями провайдеров (написано по стандартным путям OpenRC/runit, на реальной системе автором не проверялось):
  - Для OpenRC ставятся `/etc/init.d/acer-nitro-ec-reader` или `/etc/init.d/acer-nitro-fan-control` и добавляются в уровень запуска `default`.
  - Для runit ставятся `/etc/sv/acer-nitro-ec-reader/run` или `/etc/sv/acer-nitro-fan-control/run` и симлинк в `/var/service`, `/etc/runit/runsvdir/default` или `/etc/service`.
  - Службы сами подгружают свой модуль ядра (`ec_sys` или `acer-nitro-ec-control`) перед запуском, а сервис управления сам выставляет права группы `acer-nitro-control` на `/run/acer-nitro-fan-monitor/control.sock`.
- На **других init-системах** (s6, dinit, sysvinit) `install.sh` это определит, поставит только виджет и подскажет, что запустить вручную:

```sh
sudo python3 system/acer_nitro_ec_publisher.py          # Провайдер 1 (RPM)
# Провайдер 2: загрузите модуль, скопируйте advanced/fan_control_*.py в
# /usr/libexec/acer-nitro-fan-monitor/ и запустите от root:
sudo python3 advanced/fan_control_service.py
```

---

## Как пользоваться

- **Панель:** иконки вентиляторов с RPM, подсказка при наведении; в ручном режиме прокрутка колёсиком / тачпадом по иконке вентилятора меняет скорость (`±5%`) с системным OSD Plasma.
- **Окно:** карточки вентиляторов, температуры, панель управления, графики. Выбирается интервал (от 60 секунд до 8 часов) и какие вентиляторы показывать.
- **Режимы** (Провайдер 2): *Factory (Quiet)* — штатная кривая прошивки; *Smart Autofan* — ниже 72 °C штатная кривая, 72–82 °C линейно 20→100 %, от 82 °C Turbo; *TURBO (100%)* — максимум.
- Переключатель **Manual Fan Speed Control** включает отдельные ползунки CPU/GPU (20–100 %, колесо мыши = 5 % на ползунках, карточках вентиляторов и колонках температур). В ручном режиме кнопки режимов неактивны. При желании в настройках можно включить экспериментальный диапазон 0–19 % (выключено по умолчанию, работа не гарантирована — прошивка EC на AN515-44 аппаратно держит минимум ~2000–2400 RPM; действует автовозврат в Factory при ≥ 70 °C).

### Настройки

*ПКМ по виджету → Настроить…*

| Параметр | Что делает |
| --- | --- |
| Widget theme, Graph style | Внешний вид виджета и графиков (8 тем, 5 стилей графиков); тема *Plasma System* повторяет палитру KDE в плоском оформлении без лишних рамок |
| Show fan names in graphs, Show RPM in graphs | Включить/скрыть название вентилятора и RPM над каждым графиком |
| Show RPM next to fan icon | Скрыть или показать число RPM в компактном виде панели независимо от настроек окна |
| Mode buttons, Corner roundness | Стиль кнопок режимов (*Filled / Outline / Flat*) и скругление углов (`0–100`, по умолчанию `35`) |
| Popup Header, Header Buttons | Стиль шапки окна (*Auto (KDE Bar in Plasma System)* / *KDE Plasma Bar (all themes)* / *Classic (inline title)*) и переключатели кнопок булавки (*Keep Open* / `window-pin`), Настроек и *Show refresh icon in KDE header* (в режиме шапки KDE переносит кнопку обновления наверх и скрывает дублирующую кнопку в панели) |
| Fan animation | Анимация вращения иконок (включена по умолчанию) |
| Show fan graphs / thresholds | Показ графиков с выбором интервала и пунктирных линий порогов Warning/Critical |
| Update Interval (sec) | Интервал опроса датчиков (`1–60 sec`, по умолчанию `2 sec`) |
| Show CPU/GPU fan cards at the top | Показать или скрыть две верхние карточки в окне |
| Show Fan Speeds (popup), Show Fan Names (popup) | Показ значений RPM и названий в карточках окна, подписях температур CPU/GPU и графиках (число на панели настраивается через *Show RPM next to fan icon*) |
| Fans to Display, Separator, Icon side, Colors | Выбор вентиляторов (оба/CPU/GPU), разделитель на панели или *Hide separator*, сторона иконки и цвета иконок/RPM |
| Show Temperatures, Fan Speed Unit | Показ блока температур и строка единицы измерения (по умолчанию `RPM`) |
| Fan Thresholds, Temperature Thresholds | Пороги смены цвета и скорости анимации (по умолчанию: `3000`/`4000 RPM`, `70 °C`/`80 °C`) |
| Allow manual fan speed down to 0% (experimental) | Экспериментальный диапазон 0–19 % в ручном режиме (выключено по умолчанию, не гарантировано при аппаратном минимуме EC; защита отклоняет `< 20%` и возвращает Factory при `≥ 70 °C` или недоступных датчиках) |

---

## Безопасность

- Виджет работает от вашего пользователя и никогда не пишет в sysfs/EC напрямую.
- **Провайдер 1** открывает EC только на чтение, не запускается без `write_support=N` у `ec_sys` и публикует лишь два числа RPM в `/run/acer-nitro-fan-monitor/rpm.json`.
- **Провайдер 2** — root-сервис на Unix-сокете (`/run/acer-nitro-fan-monitor/control.sock`, группа `acer-nitro-control`, права 0660). Принимает только режимы `factory | smart | turbo | manual` и скорость 20–100 % по умолчанию (либо 0–100 % при явном включении опции в настройках, с автоматическим возвратом в Factory при ≥ 70 °C или недоступных датчиках температуры). Произвольные регистры и значения передать нельзя. При остановке сервис возвращает вентиляторы в Factory.
- Правила sudoers не создаются; Plasma никогда не запускается от root.
- Модуль ядра не загружается на моделях вне списка поддерживаемых без явного `force=1` (`FORCE=1`).

---

## Другие модели (на свой риск)

Встроенный DKMS-драйвер уже поддерживает `AN515-44`, `AN515-46`, `AN515-54`, `AN515-55`, `AN515-56`, `AN515-57`, `AN515-58` и `AN517-55` из коробки. Если у вас другая модель Acer Nitro вне этого списка и вы принимаете риск:

1. Узнайте модель: `cat /sys/class/dmi/id/product_name`.
2. Переопределите проверку DMI при установке/загрузке драйвера:
   - Через установщик: `FORCE=1 ./install.sh --advanced-driver` (пробрасывает `FORCE=1` через `sudo`/`doas`, загружает `force=1` и записывает `options acer-nitro-ec-control force=1` в `/etc/modprobe.d/acer-nitro-ec-control.conf` для сохранения после перезагрузки; при удалении файл убирается)
   - Напрямую скриптом: `sudo FORCE=1 ./advanced/install-hwmon-control-driver.sh`
   - Из системного пакета (`.deb` / `.rpm` / Arch): `sudo modprobe acer-nitro-ec-control force=1` (и добавьте `options acer-nitro-ec-control force=1` в `/etc/modprobe.d/acer-nitro-ec-control.conf` для автозагрузки после перезагрузки).
3. Сверяйте RPM и температуры с тем, что слышите; при странных значениях немедленно остановитесь.

Важно: **Провайдер 1** (чтение через debugfs) читает регистры `0x13–0x16` (общие для перечисленных моделей AN515/AN517, проверено автором на AN515-44). Пожалуйста, сообщайте результаты на других моделях в issue — таблицу обновим.

---

## Решение проблем

| Симптом | Что проверить |
| --- | --- |
| В карточках `--- RPM` | Провайдер не установлен или сервис остановлен. `./install.sh`, затем `systemctl status acer-nitro-ec-reader.service` (П1) или `acer-nitro-fan-control.service` (П2) |
| `Acer EC unavailable: Permission denied` | Установите Провайдер 1 или 2 |
| **«Fan controls unavailable … No such file or directory»** | Нет сокета управления. `ls -l /run/acer-nitro-fan-monitor/control.sock`; если нет: `sudo systemctl restart acer-nitro-fan-control.service` (один раз, подождите секунду) |
| «Fan controls unavailable … Permission denied» | В текущей сессии вы не в группе `acer-nitro-control`: проверьте `id`, выйдите и войдите заново |
| Сервис `active`, но сокета не видно | Не перезапускайте сервис дважды подряд; один раз: `sudo systemctl restart acer-nitro-fan-control.service` |
| После обновления нет кнопок режимов | Plasma держит старый QML: `./restart-plasma.sh` |
| Ошибка сборки DKMS | Заголовки/компилятор под запущенное ядро: `ls /lib/modules/$(uname -r)/build`; лог: `/var/lib/dkms/acer-nitro-ec-control/1.0.0/build/make.log` |
| Модуль не загружается | `sudo dmesg \| tail -n 80`; если `mokutil --sb-state` показывает enabled — подпишите модуль или используйте Провайдер 1 |
| Два hwmon `acer_nitro_ec` | Нормально, если загружены и читающий, и управляющий драйверы; сервис управления выбирает `acer-nitro-ec-control` |

Полезные команды:

```sh
systemctl status acer-nitro-fan-control.service --no-pager
journalctl -u acer-nitro-fan-control.service -n 40 --no-pager
python3 /usr/libexec/acer-nitro-fan-monitor/fan_control_client.py     # ожидается "ok": true
python3 package/contents/code/sensor_manager.py                        # что читает виджет
```

---

## Удаление

- **Если ставили из системного пакета (`.deb`, `.rpm` или Arch):** удаляйте через пакетный менеджер (`kpackagetool6 -r` удаляет только пользовательский виджет, но не файлы в `/usr/share/plasma/plasmoids/`):

```sh
sudo apt remove acer-nitro-fan-monitor        # Debian / Ubuntu / PikaOS
sudo dnf remove acer-nitro-fan-monitor        # Fedora / RPM
sudo pacman -R acer-nitro-fan-monitor         # Arch Linux
```

- **Если ставили через `./install.sh` или вручную:** полное удаление одной командой (удалит пользовательский виджет, оба провайдера, службы, `/etc/modprobe.d/acer-nitro-ec-control.conf` и модуль DKMS):

```sh
./install.sh --uninstall
```

Или по отдельности:

```sh
sudo ./advanced/remove-hwmon-control-driver.sh     # Провайдер 2
sudo ./system/remove-readonly-ec-reader.sh         # Провайдер 1
kpackagetool6 -t Plasma/Applet -r com.sexol123.acernitrofanmonitor
```

Удаление читающего сервиса не выгружает `ec_sys` (им может пользоваться другая программа); модуль остаётся до перезагрузки.

---

## Разработка

```sh
python3 tools/build_plasmoid.py                          # сборка .plasmoid (только stdlib)
python3 packaging/deb/build_deb.py                       # сборка .deb-пакетов в dist/
python3 -m unittest discover -s tests -v                 # тесты
python3 -m json.tool package/metadata.json >/dev/null    # проверка metadata
```

Структура: `package/` (виджет), `system/` (Провайдер 1), `advanced/` (Провайдер 2: драйвер, сервис, клиент), `packaging/` (`.deb`, `.rpm` spec, Arch `PKGBUILD`), `tools/`, `tests/`, `install.sh`, `update.sh`, `restart-plasma.sh`.

История изменений — в [CHANGELOG.md](CHANGELOG.md).
