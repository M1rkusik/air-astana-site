Air Astana — Operations Control Center (OCC) & Web Portal

Веб-система диспетчерского управления рейсами и корпоративный портал авиакомпании Air Astana. Проект объединяет многостраничный информационный сайт авиакомпании с интерактивным онлайн-табло расписания, синхронизацией реальных рейсов через внешний API и хранением данных в PostgreSQL.

Архитектура и стек технологий

Проект разделён на два независимых слоя, обменивающихся данными по протоколу HTTP в формате JSON:

Backend (Серверная часть):

Python 3.9+ и FastAPI (API.py) — REST API сервер с поддержкой CORS и автоматической документацией Swagger.

PostgreSQL 17 (database.py, драйвер psycopg2-binary) — реляционная база данных для хранения и обновления суточного расписания (UPSERT по коду рейса без дублей).

Функциональная аналитика (analytics.py) — обработка списков рейсов с использованием filter, map, reduce и lambda.

Внешняя интеграция (requests) — загрузка актуального расписания рейсов Air Astana (KC) из Aviationstack API.

Frontend (Клиентская часть):

HTML5 / CSS3 (index.html, fleets.html, Hubs.html, dispatch.html, style.css) — адаптивный интерфейс в фирменных цветах Air Astana (#00183E и #C5A059).

Vanilla JavaScript (app.js) — асинхронное взаимодействие с FastAPI через fetch(), динамическая отрисовка таблицы, фильтрация по дате и статусу Delayed.

Структура проекта

project-po/
├── API.py              # Основной сервер FastAPI и маршруты REST API
├── database.py         # Подключение к PostgreSQL и SQL-запросы (CRUD + UPSERT)
├── analitics.py        # Функции аналитики и подсчёта статистики
├── index.html          # Главная страница портала Air Astana
├── fleets.html         # Страница воздушного флота авиакомпании
├── Hubs.html           # Страница базовых аэропортов (ALA, NQZ)
├── dispatch.html       # Диспетчерское табло (OCC Live Schedule)
├── app.js              # Клиентская логика (fetch-запросы и фильтрация таблицы)
├── style.css           # Общие стили портала и диспетчерской панели
├── image/              # Графические материалы (логотип, флот, хабы, галерея)
└── README.md           # Документация проекта


Что нужно установить перед запуском

Python 3.9 или новее — python.org

PostgreSQL (версия 14–17) — postgresql.org

API-ключ Aviationstack (бесплатный тариф) — зарегистрироваться на aviationstack.com и скопировать API Access Key.

Зависимости Python (устанавливаются через терминал):

pip3 install fastapi uvicorn psycopg2-binary requests pydantic


Пошаговая инструкция по запуску

Шаг 1. Настройка базы данных PostgreSQL

Запустите локальный сервер PostgreSQL (в проекте используется порт 5433, при необходимости измените DB_PORT в database.py на свой, например 5432).

Создайте пустую базу данных с именем westwind_flights:

CREATE DATABASE westwind_flights;


Проверьте параметры подключения в начале файла database.py:

DB_HOST = "localhost"
DB_PORT = 5433
DB_NAME = "westwind_flights"
DB_USER = "postgres"
DB_PASSWORD = "ваш_пароль_от_postgres"


(Таблица flights создастся автоматически при первом запуске сервера).

Шаг 2. Указание ключа Aviationstack API

Откройте файл API.py и вставьте свой ключ в константу в верхней части файла:

AVIATIONSTACK_KEY = "ВАШ_КЛЮЧ_AVIATIONSTACK"


Шаг 3. Запуск Backend-сервера (FastAPI)

Откройте терминал, перейдите в папку с проектом и запустите сервер uvicorn:

cd "путь/к/папке/проекта"
python3 -m uvicorn API:app --reload


После запуска сервер будет доступен по адресу:

API: http://127.0.0.1:8000

Интерактивная документация (Swagger UI): http://127.0.0.1:8000/docs

Шаг 4. Запуск Frontend-части (Сайт и OCC-табло)

Откройте файл index.html в браузере (двойным кликом или через расширение Live Server в VS Code).

В верхнем навигационном меню выберите вкладку Live Schedule (откроется dispatch.html).

Нажмите кнопку «Загрузить рейсы KC (Aviationstack)», чтобы синхронизировать актуальное суточное расписание Air Astana с базой данных.

Основные возможности диспетчерской панели (Live Schedule)

Синхронизация с внешним API (POST /flights/sync): загружает свежие рейсы Air Astana из Aviationstack, очищает устаревшие записи и сохраняет актуальное расписание в PostgreSQL.

Фильтрация в реальном времени: выбор конкретной даты вылета в календаре и быстрый отбор задержанных рейсов (Delayed) с автоматическим пересчётом карточек статистики.

Управление рейсами (CRUD): ручное добавление нового рейса (POST /flights), смена статуса прямо в строке таблицы (PUT /flights/{id}/status) и удаление записи (DELETE /flights/{id}).