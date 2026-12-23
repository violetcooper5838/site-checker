# Site Checker

[English](#english) · [Русский](#русский)

## English

Site Checker is a local Django app that looks up domain registration details, IPv4 and IPv6 addresses, and network operators. It queries DNS and RDAP without opening the website.

### Run locally

The project uses Python 3.13 for development. Run these commands from the project root on Linux or macOS.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py check
python manage.py runserver 127.0.0.1:8000
```

Open [localhost:8000](http://127.0.0.1:8000/). The interface is in English. No application database is required.

The default settings are for local development. In debug mode, Django uses a temporary secret key unless you supply one. If you set `DJANGO_DEBUG=0`, also set `DJANGO_SECRET_KEY` in the environment.

### Check a domain

Enter a domain or an HTTP(S) URL. For example, try `https://shop.example.co.uk:443/about?lang=en`.

| Check | Input | Result |
| --- | --- | --- |
| Address format | Full URL | Unicode and ASCII (IDNA) forms of the hostname |
| DNS | `shop.example.co.uk` | IPv4 (A) and IPv6 (AAAA) records |
| RDAP | `example.co.uk` | Registrar, registration date, age in days and expiration date |
| Local IP lookup | Public IP addresses from DNS | Country, network operator and autonomous system number (ASN) |

The app rejects IP literals and URLs containing credentials. It strips the port, path, query string and fragment before sending lookups.

**DNS.** The system resolver has two seconds per record type. The report distinguishes missing records from timeouts and other errors. NXDOMAIN ends the DNS lookup. An IP address alone cannot establish whether a site is online.

**Registration.** The app uses the Public Suffix List bundled with `tldextract` to identify the registrable domain. Update the package to refresh the list. The app loads IANA’s HTTPS RDAP server directory once per process and caches it until restart. The report shows how many calendar days remain until the reported expiry date, whether it falls today, or how many days have passed since then. All calculations use UTC. A domain can be older than the website. DNS results remain available if a registry is unreachable or lacks RDAP support.

### Optional IP databases

Download the MMDB files, decompress them and place them in the project’s `data/` directory. Create the directory if needed.

| Download | Local file |
| --- | --- |
| [DB-IP Country Lite](https://db-ip.com/db/download/ip-to-country-lite) | `data/country.mmdb` |
| [DB-IP ASN Lite](https://db-ip.com/db/download/ip-to-asn-lite) | `data/asn.mmdb` |

Both files are optional and work independently. Replace them to update the data. IP lookups run locally. Country estimates are approximate, and a CDN may appear as the network operator instead of the hosting provider.

[DB-IP](https://db-ip.com/) licenses the data under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The repository excludes both files.

### Tests

Run the test suite inside the activated virtual environment.

```sh
python manage.py test
```

[Русский ↓](#русский)

---

## Русский

Site Checker — локальное приложение на Django. Оно показывает регистрационные данные домена, адреса IPv4 и IPv6 и операторов сетей. Приложение обращается к DNS и RDAP, не открывая сам сайт.

### Локальный запуск

Для разработки используется Python 3.13. На Linux или macOS выполните команды из корня проекта.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py check
python manage.py runserver 127.0.0.1:8000
```

Откройте [localhost:8000](http://127.0.0.1:8000/). Интерфейс на английском языке. База данных для приложения не требуется.

Настройки рассчитаны на локальную разработку. В режиме отладки Django использует временный секретный ключ, если вы не указали свой. При `DJANGO_DEBUG=0` задайте переменную окружения `DJANGO_SECRET_KEY`.

### Проверка домена

Введите домен или ссылку HTTP(S). Для примера возьмём `https://shop.example.co.uk:443/about?lang=en`.

| Проверка | Входные данные | Результат |
| --- | --- | --- |
| Формат адреса | Полная ссылка | Имя хоста в Unicode и ASCII (IDNA) |
| DNS | `shop.example.co.uk` | Записи IPv4 (A) и IPv6 (AAAA) |
| RDAP | `example.co.uk` | Регистратор, дата регистрации, возраст в днях и дата окончания регистрации |
| Локальная проверка IP | Публичные IP-адреса из DNS | Страна, оператор сети и номер автономной системы (ASN) |

Приложение отклоняет IP-адреса и ссылки с логином или паролем. Перед отправкой запросов оно удаляет порт, путь, параметры и фрагмент ссылки.

**DNS.** Системному резолверу отводится две секунды на каждый тип записи. Отсутствие записи, тайм-аут и другие ошибки отображаются отдельно. Ответ NXDOMAIN завершает проверку DNS. Наличие IP-адреса само по себе не подтверждает доступность сайта.

**Регистрация.** Приложение определяет регистрируемый домен по списку Public Suffix List из пакета `tldextract`. Для обновления списка обновите пакет. Приложение загружает справочник HTTPS-серверов RDAP с IANA и хранит его в памяти до перезапуска процесса. Рядом с датой окончания регистрации указано, сколько дней осталось или прошло. Если дата совпадает с текущей, появится отметка «Today». Расчёт ведётся по календарным дням UTC. Домен может быть старше сайта. Если реестр недоступен или не поддерживает RDAP, результаты DNS остаются в отчёте.

### Дополнительные базы IP-адресов

Скачайте файлы MMDB, распакуйте их и поместите в каталог `data/` в корне проекта. При необходимости создайте каталог.

| Скачать | Локальный файл |
| --- | --- |
| [DB-IP Country Lite](https://db-ip.com/db/download/ip-to-country-lite) | `data/country.mmdb` |
| [DB-IP ASN Lite](https://db-ip.com/db/download/ip-to-asn-lite) | `data/asn.mmdb` |

Обе базы работают независимо. Приложение можно запустить без них. Для обновления данных замените файлы. Проверка IP выполняется локально. Страна определяется приблизительно. Если сайт использует CDN, в отчёте может отображаться оператор сети CDN вместо хостинг-провайдера.

Данные [DB-IP](https://db-ip.com/) распространяются по лицензии [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Файлы баз в репозиторий не входят.

### Тесты

Запустите тесты в активированном виртуальном окружении.

```sh
python manage.py test
```

[English ↑](#english)
