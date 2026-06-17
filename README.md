# Cydyt — Backend (Python / FastAPI)

Персональный AI Executive Assistant. Пользователь выгружает «хаос из головы»
(голосом или текстом), а система превращает его в структурированные сущности:
**цели, задачи, идеи, заметки** — с категорией, приоритетом, summary и тегами.

> **Контекст.** Исходное ТЗ описывает мобильное приложение на **Flutter +
> Firebase** (UI на Dart). На UI Flutter Python-кода не бывает, поэтому здесь
> реализовано **ядро продукта** — доменная модель, репозитории и AI-пайплайн
> «хаос → сущности» — в виде **REST-бэкенда на FastAPI**. Это самая точная
> проекция архитектуры ТЗ на серверную сторону: уникальная ценность Cydyt
> (AI-обработка + согласованная схема данных) живёт именно на бэкенде, а Flutter
> остаётся тонким клиентом поверх этого API.

Архитектурные принципы из брифа сохранены 1:1: **Clean Architecture,
Feature-Based структура, Repository Pattern, Dependency Injection, SOLID**.

---

## Почему именно так (решения «как CTO»)

Бриф прямо просит оспаривать решения, если есть лучше. Осознанные отступления:

1. **Хранилище — in-memory за интерфейсами репозиториев, а не Firestore.**
   Окружение не содержит Firebase-кредов, а домен по требованию ТЗ не должен
   знать о Firebase. In-memory реализация даёт работающее, тестируемое приложение
   с нулевой конфигурацией; чтобы переехать на Firestore/SQL, достаточно написать
   новую реализацию интерфейсов в `data/` — домен и use cases не меняются. Это и
   есть обещанный «реальный путь миграции».

2. **JWT на HS256 из стандартной библиотеки, без `cryptography`/PyJWT.**
   В окружении системный `cryptography` сломан (нет `_cffi_backend`). HS256 — это
   HMAC-SHA256, который полностью покрывается `hmac`/`hashlib`, поэтому мы убрали
   зависимость целиком. Пароли — PBKDF2-HMAC-SHA256 (stdlib).

3. **Пайплайн `processThought` синхронный.** «Оптимистичный UI» из ТЗ — это
   ответственность клиента (Flutter), а не сервера. Бэкенд честно проводит
   `status: processing → processed | failed` и поддерживает повтор (`reprocess`).

4. **Firestore Security Rules → тесты изоляции данных.** Правила бессмысленно
   писать для бэкенда без Firestore, но их **суть** (никогда не отдавать/не менять
   чужие данные, `userId == auth.uid`) проверяется набором тестов
   `tests/test_data_isolation.py` — прямой аналог emulator-тестов из §7 ТЗ.

Всё остальное следует брифу буквально.

---

## Архитектура

```
cydyt/
  core/            # config, errors→HTTP, clock, ids, security (JWT+пароли), DI-контейнер
  features/
    auth/          # email/пароль, JWT, reset пароля
    capture/       # transcribeAudio (Whisper за интерфейсом) + StorageRepository
    thoughts/      # ЯДРО: processThought, tasks/goals/ideas, аналитика
    profile/       # экспорт данных, удаление аккаунта (каскад), настройки
  shared/          # generic in-memory store, сериализация
tests/             # pytest: пайплайн, изоляция, квота, фильтры, экспорт/удаление…
```

Каждая фича разбита на три слоя:

- **domain** — сущности (dataclasses), интерфейсы репозиториев (ABC), use cases.
  Не знает ни о FastAPI, ни об OpenAI, ни о хранилище.
- **data** — конкретные реализации интерфейсов (in-memory репозитории,
  `OpenAIProvider`/`RuleBasedAIProvider`, Whisper).
- **presentation** — FastAPI-роутеры и pydantic-схемы.

`core/di.py` — единственный composition root (аналог `get_it` + `injectable`):
здесь конструируются реализации и внедряются в use cases.

### Соответствие ТЗ → код

| Требование ТЗ | Где реализовано |
|---|---|
| `AIProvider` (интерфейс) → OpenAI/смена провайдера без правки домена | `thoughts/domain/ai_provider.py`, impl: `data/ai_openai.py`, `data/ai_rule_based.py` |
| Репозитории как интерфейсы в domain | `*/domain/repository*.py` (Auth, Thoughts, Tasks, Goals, Ideas, Storage) |
| `tasks/goals/ideas` — отдельные коллекции, ссылающиеся на `thoughtId` | `thoughts/domain/entities.py`, отдельные репозитории |
| `processThought`: ack → AI → batch write → status | `thoughts/domain/usecases/process.py` |
| AI вернул невалидный JSON → `status="failed"`, без частичной записи | `process.py` (`_Enricher.run`) + серверная валидация в `ai_openai.py` |
| Дневная квота с первого дня | `thoughts/domain/quota.py`, `data/memory_quota.py` |
| `transcribeAudio` (Whisper только на сервере, ключи не на клиенте) | `capture/` |
| `exportUserData`, `deleteAccount` (явный каскад по коллекциям) | `profile/domain/usecases.py` |
| Изоляция данных по `userId` (§7) | скоупинг в репозиториях + `tests/test_data_isolation.py` |
| Композитные индексы (createdAt DESC и т.п.) | сортировка в `data/memory_repositories.py` |
| Подготовка платежей без внедрения | `User.plan` (`free`/`pro`), оплата не активна |

---

## Быстрый старт

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

# запуск API (http://127.0.0.1:8000, Swagger UI на /docs)
uvicorn cydyt.main:app --reload
```

Конфигурация — через переменные окружения с префиксом `CYDYT_` (см. `.env.example`).
Без ключей приложение работает на офлайн-провайдерах (`RuleBasedAIProvider`,
заглушка транскрипции). С `CYDYT_OPENAI_API_KEY` автоматически включается OpenAI.

### Пример сценария

```bash
# 1) регистрация → получаем access_token
curl -s localhost:8000/auth/signup -H 'Content-Type: application/json' \
  -d '{"email":"me@example.com","password":"supersecret","display_name":"Me"}'

TOKEN=...  # access_token из ответа

# 2) выгрузить хаос → AI вернёт структуру
curl -s localhost:8000/thoughts -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"raw_text":"Нужно снять видео про Rust, позвонить клиенту и придумать контент для TikTok","source":"text"}'
# → thought(category=Business, priority, tags) + task "Позвонить клиенту" + ideas про Rust/TikTok

# 3) все открытые задачи across thoughts
curl -s "localhost:8000/tasks?status=open" -H "Authorization: Bearer $TOKEN"
```

---

## API

| Метод | Путь | Назначение |
|---|---|---|
| POST | `/auth/signup`, `/auth/signin` | регистрация / вход → JWT |
| POST | `/auth/password-reset`, `/auth/password-reset/confirm` | сброс пароля |
| GET | `/auth/me` | текущий пользователь |
| POST | `/thoughts` | **processThought**: захват + AI-обработка |
| POST | `/thoughts/{id}/reprocess` | повтор обработки (для `failed`) |
| GET | `/thoughts` | список с фильтрами `category/priority/status/favorite/archived` и `q` |
| GET/PATCH/DELETE | `/thoughts/{id}` | детально / редактирование / удаление (каскад) |
| GET/PATCH/DELETE | `/tasks`, `/goals`, `/ideas` | CRUD по извлечённым сущностям |
| POST | `/capture/transcribe` | **transcribeAudio** (base64 → текст) |
| GET | `/analytics` | счётчики + активность за 7 дней |
| GET | `/profile`, PATCH `/profile` | настройки профиля |
| GET | `/profile/export` | **exportUserData** (JSON-дамп) |
| DELETE | `/profile` | **deleteAccount** (каскад + storage + user) |
| GET | `/health` | статус и активные провайдеры |

Полная интерактивная схема — на `/docs`.

---

## Тесты и CI

```bash
pytest            # 36 тестов
ruff check .      # линт
ruff format .     # форматирование
```

Покрыто: AI-пайплайн и путь сбоя (без частичной записи), повтор обработки,
изоляция данных между пользователями, дневная квота (включая сброс на след. день
и независимость по пользователям), фильтры/поиск, экспорт/удаление аккаунта,
транскрипция, аналитика, офлайн-провайдер.

CI (`.github/workflows/ci.yml`): ruff lint + format check + pytest на Python 3.11.

---

## Путь миграции на Firebase (когда понадобится)

1. Реализовать интерфейсы репозиториев поверх Firestore SDK в новых классах
   `data/firestore_*`.
2. Реализовать `StorageRepository` поверх Firebase Storage.
3. Заменить кастомный JWT на проверку Firebase Auth ID-token в `core/security.py`
   / `auth dependency`.
4. Перенести `processThought`/`transcribeAudio` в Cloud Functions (логика
   use cases переносится как есть — она не зависит от транспорта).
5. Поменять провязку в `core/di.py`.

Домен и use cases при этом не меняются — ради этого и выбрана Clean Architecture.
