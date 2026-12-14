# Air Astana — OCC Dispatch, Ticketing & Showcase Portal

Полноценное веб-приложение для управления суточным расписанием авиакомпании **Air Astana (KC)**, бронирования авиабилетов, проверки посадочных чеков и администрирования операционного центра (OCC).

Проект построен по архитектуре **модульного монолита** с разделением на слои (`Router` → `Service` → `Repository` → `Database`), ролевой моделью доступа (RBAC) и реляционной базой данных PostgreSQL 17.

---

## Основной функционал

* **Диспетчерский пульт (OCC Live Schedule):**
  * Динамическая фильтрация рейсов по ID, коду рейса, маршруту, типу воздушного судна, дате вылета, статусу и количеству пассажиров.
  * Сортировка расписания, расчёт KPI-метрик в реальном времени (количество рейсов, суммарный пассажиропоток, задержанные рейсы, средний коэффициент загрузки *Load Factor*).
  * Экспорт отфильтрованного расписания в CSV и синхронизация рейсов `KC` с внешним API **Aviationstack**.
* **Авторизация и ролевая модель (RBAC):**
  * Регистрация пассажиров и вход по логину и паролю.
  * Хеширование паролей с помощью `PBKDF2-HMAC-SHA256` и выдача подписанных токенов доступа (`Bearer Token`).
  * Разделение прав между ролями **`passenger`** (покупка билетов, просмотр своих бронирований) и **`admin`** (управление расписанием, смена статусов, добавление/удаление рейсов, управление ролями пользователей, реестр всех билетов).
* **Покупка билетов и чек рейса (PNR):**
  * Атомарное оформление билета с проверкой вместимости борта (`FOR UPDATE` + транзакционный `commit`/`rollback`) и автоматическим обновлением загрузки рейса.
  * Генерация уникального кода бронирования формата **`KC-XXXXXX`** и электронного посадочного чека.
  * Публичная проверка подлинности билета и актуального статуса рейса по коду брони.
* **Витрина авиакомпании и журнал аудита:**
  * Страницы о компании, авиапарке (загружается из PostgreSQL) и базовых хабах (`ALA`, `NQZ`).
  * Автоматическое логирование навигационных событий пользователя через `navigator.sendBeacon` в таблицу `navigation_logs`.

---

## Технологический стек

* **Backend:** Python 3.9+, FastAPI, Uvicorn, Pydantic
* **Database:** PostgreSQL 17 (`psycopg2-binary`, `RealDictCursor`)
* **Security:** `hashlib` (`pbkdf2_hmac`), `hmac`, подписанные JSON-токены доступа
* **Frontend:** HTML5, CSS3, Vanilla JavaScript (Fetch API, LocalStorage, Beacon API)
* **External API:** Aviationstack REST API (`requests`)

---

## Структура проекта

```text
air_astana_site/
├── app/
│   ├── __init__.py
│   ├── main.py                  # Точка входа FastAPI, CORS, инициализация БД при старте
│   ├── config.py                # Параметры подключения к PostgreSQL (порт 5433) и ключи
│   ├── database.py              # Подключение к БД и автоматическое создание 5 таблиц
│   ├── security.py              # Хеширование паролей, генерация и проверка токенов, RBAC
│   ├── models.py                # Pydantic-схемы валидации входящих и исходящих данных
│   ├── repositories/
│   │   ├── __init__.py
│   │   ├── user_repo.py         # CRUD-операции с пользователями и ролями
│   │   ├── flight_repo.py       # Динамические SQL-запросы, UPSERT рейсов, логи навигации
│   │   └── ticket_repo.py       # Транзакционная покупка билетов и поиск чека по PNR
│   ├── services/
│   │   ├── __init__.py
│   │   ├── analytics_service.py # Функциональная аналитика (filter, map, reduce)
│   │   └── aviation_sync.py     # Синхронизация расписания с Aviationstack API
│   └── routers/
│       ├── __init__.py
│       ├── auth.py              # /auth/register, /auth/login, /auth/me
│       ├── flights.py           # /flights, /flights/export, /flights/sync, /fleet
│       ├── tickets.py           # /tickets/buy, /tickets/check/{code}, /tickets/my
│       └── admin.py             # /admin/users, /admin/tickets, /admin/logs
├── image/                       # Графические материалы, логотипы и фото флота
├── index.html                   # Главная страница Air Astana
├── fleets.html                  # Страница воздушного флота (из PostgreSQL)
├── Hubs.html                    # Страница хабов Алматы (ALA) и Астаны (NQZ)
├── dispatch.html                # Диспетчерский пульт OCC
├── cabinet.html                 # Личный кабинет, покупка билетов, чек PNR и админ-панель
├── style.css                    # Единые стили портала
├── app.js                       # Клиентская логика, работа с токенами и REST API
└── requirements.txt             # Зависимости Python
Схема базы данных (PostgreSQL 17)
При первом запуске сервера автоматически создаются 5 реляционных таблиц:
users — учётные записи пользователей (id, username, full_name, password_hash, role, created_at).
flights — суточное расписание рейсов (id, flight_code, aircraft, route, departure_time, status, passengers).
tickets — оформленные авиабилеты, связанные внешними ключами с users и flights (id, booking_code, user_id, flight_id, passenger_name, seat_number, ticket_class, price_kzt, status, purchased_at).
fleet — справочник воздушных судов авиакомпании.
navigation_logs — журнал событий навигации и выгрузки отчётов.
Установка и запуск (macOS)
1. Установка зависимостей
Bash
python3 -m pip install -r requirements.txt
2. Запуск PostgreSQL 17 (порт 5433)
Bash
sudo -u postgres /Library/PostgreSQL/17/bin/pg_ctl -D /Library/PostgreSQL/17/data start
3. Запуск бэкенда FastAPI
Bash
python3 -m uvicorn app.main:app --reload
Интерактивная документация Swagger UI: http://127.0.0.1:8000/docs
4. Запуск фронтенда
Откройте index.html или cabinet.html через Live Server в VS Code либо запустите локальный HTTP-сервер:
Bash
python3 -m http.server 5500
После этого портал будет доступен по адресу http://127.0.0.1:5500/index.html.
Учётные данные по умолчанию
При инициализации базы данных автоматически создаётся учётная запись администратора OCC:
Логин: admin
Пароль: admin123

После сохранения `README.md` не забудь отправить обновления в свой репозиторий на GitHub:
```bash
git add README.md
git commit -m "Update README with modular architecture, RBAC and ticketing docs"
git push