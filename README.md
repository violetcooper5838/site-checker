# Site Checker

Локальное приложение на Django для проверки доменов. Для разработки используется Python 3.13.

## Запуск

В корне репозитория выполните команды для Linux или macOS.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py check
python manage.py runserver 127.0.0.1:8000
```

Откройте [localhost:8000](http://127.0.0.1:8000/). База данных не требуется.

Настройки рассчитаны на локальную разработку. В режиме отладки временный ключ
создаётся при запуске. При `DJANGO_DEBUG=0` задайте `DJANGO_SECRET_KEY` через окружение.
