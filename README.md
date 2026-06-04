# Лабораторная работа №7: Хранение файлов с использованием MinIO Object Storage

Проект является продолжением ЛР №6 на Flask + MongoDB + Redis. В ЛР №7 добавлено объектное хранилище MinIO, модуль `Storage` для загрузки и скачивания файлов потоками, хранение метаданных файлов в MongoDB, кеширование метаданных в Redis и обновление профиля пользователя с аватаром.

## Стек

- Python 3.11
- Flask 3
- MongoDB 6 + MongoEngine
- Redis 7
- MinIO latest, S3-compatible Object Storage
- Marshmallow DTO/валидация
- PyJWT auth + cookie/Bearer token
- Swagger/OpenAPI
- Docker / Docker Compose

## Что добавлено относительно ЛР №6

1. В `docker-compose.yml` добавлен сервис `minio` с API на `9000` и Console на `9001`.
2. В `.env` и `.env.example` добавлены переменные `MINIO_*`, `MAX_FILE_SIZE`, `ALLOWED_FILE_MIME_TYPES`, `CACHE_TTL_FILES`.
3. Добавлена модель `FileMetadata` (`app/models/file_metadata.py`) для хранения метаданных файлов:
   - `id` UUID;
   - `user_id` владелец;
   - `original_name` оригинальное имя;
   - `object_key` ключ объекта в MinIO;
   - `size`, `mimetype`, `bucket`;
   - `created_at`, `updated_at`, `deleted_at`;
   - `is_avatar` для пометки использования файла как аватара.
4. Добавлен сервис `StorageService` (`app/services/storage_service.py`):
   - `upload_file(...)` — потоковая загрузка в MinIO;
   - `get_file_stream(...)` / `iter_file_stream(...)` — потоковое скачивание;
   - `delete_file(...)` — удаление объекта;
   - `file_exists(...)` — проверка объекта;
   - `soft_delete_file_for_user(...)` — Soft Delete метаданных + удаление объекта.
5. Добавлены маршруты:
   - `POST /files` — загрузка файла через multipart/form-data;
   - `GET /files/{fileId}` — скачивание файла только владельцем;
   - `DELETE /files/{fileId}` — Soft Delete + удаление объекта;
   - `GET /profile` — профиль текущего пользователя;
   - `POST /profile` — обновление `displayName`, `bio`, `avatarFileId`.
6. Добавлена проверка владения файлом при скачивании, удалении и установке аватара.
7. Добавлено кеширование метаданных файлов в Redis:
   - ключ: `wp:files:{fileId}:meta`;
   - TTL: `CACHE_TTL_FILES=300` секунд;
   - инвалидация при удалении файла и изменении avatar-статуса.
8. Swagger/OpenAPI обновлён для `multipart/form-data`, binary upload и новых эндпоинтов.

## Переменные окружения

Создайте `.env` на основе `.env.example`.

```env
DB_USER=student
DB_PASSWORD=student_secure_password
DB_NAME=wp_labs
DB_HOST=mongo
DB_PORT=27017
MONGO_URI=mongodb://student:student_secure_password@mongo:27017/wp_labs?authSource=admin

SECRET_KEY=super-secret-key-change-me-in-production
APP_ENV=development
FLASK_ENV=development
NODE_ENV=development
SWAGGER_ENABLED=true

JWT_ACCESS_SECRET=super_secret_access_key_change_in_prod
JWT_REFRESH_SECRET=super_secret_refresh_key_change_in_prod
JWT_ACCESS_EXPIRATION=15m
ACCESS_TOKEN_TTL_SECONDS=900
JWT_REFRESH_EXPIRATION=7d
JWT_COOKIE_SECURE=false
JWT_COOKIE_SAMESITE=Lax

REDIS_HOST=redis
REDIS_PORT=6379
REDIS_PASSWORD=redis_secure_password_change_in_prod
REDIS_DB=0
CACHE_TTL_DEFAULT=300
CACHE_TTL_ITEMS=300
CACHE_TTL_PROFILE=300
CACHE_TTL_FILES=300

MINIO_ENDPOINT=minio:9000
MINIO_ACCESS_KEY=minio_admin
MINIO_SECRET_KEY=minio_secure_password_change_in_prod
MINIO_BUCKET=wp-labs-files
MINIO_USE_SSL=false
MAX_FILE_SIZE=10485760
ALLOWED_FILE_MIME_TYPES=image/png,image/jpeg,image/jpg
```

## Запуск

```bash
docker compose up --build
```

Сервисы:

```text
API:        http://127.0.0.1:4200
Swagger UI: http://127.0.0.1:4200/api/docs/
MinIO API:  http://127.0.0.1:9000
MinIO UI:   http://127.0.0.1:9001
```

Данные для входа в MinIO Console берутся из `.env`:

```text
login:    minio_admin
password: minio_secure_password_change_in_prod
```

Бакет `wp-labs-files` создаётся приложением автоматически при первой загрузке файла.

## API

| Метод | URI | Описание | Успех | Доступ |
|---|---|---|---|---|
| `POST` | `/auth/register` | Регистрация | `201` | публичный |
| `POST` | `/auth/login` | Логин | `200` | публичный |
| `GET` | `/auth/whoami` | Текущий пользователь | `200` | авторизованный |
| `POST` | `/files` | Загрузка файла в MinIO | `201` | авторизованный |
| `GET` | `/files/{fileId}` | Скачивание файла | `200` | только владелец |
| `DELETE` | `/files/{fileId}` | Soft Delete + удаление из MinIO | `204` | только владелец |
| `GET` | `/profile` | Получение профиля | `200` | авторизованный |
| `POST` | `/profile` | Обновление профиля и аватара | `200` | авторизованный |
| `GET` | `/items` | CRUD из прошлых ЛР | `200` | авторизованный |
| `GET` | `/holidays` | CRUD из прошлых ЛР | `200` | авторизованный |

## Проверка через cURL

### 1. Регистрация

```bash
curl -i -c cookies.txt -X POST "http://127.0.0.1:4200/auth/register" \
  -H "Content-Type: application/json" \
  -d '{"email":"student@example.com","password":"Qwerty123!","phone":"+79990001122"}'
```

### 2. Логин

```bash
curl -i -c cookies.txt -X POST "http://127.0.0.1:4200/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"student@example.com","password":"Qwerty123!"}'
```

### 3. Загрузка аватара

```bash
curl -i -b cookies.txt -X POST "http://127.0.0.1:4200/files" \
  -F "file=@./avatar.png;type=image/png"
```

Пример ответа:

```json
{
  "id": "b20d1b3c-0d23-4b20-9e8a-9b49c8443c49",
  "ownerId": "6638f1f35c3ecfbe1c2a0000",
  "originalName": "avatar.png",
  "size": 204800,
  "mimetype": "image/png",
  "isAvatar": false,
  "downloadUrl": "/files/b20d1b3c-0d23-4b20-9e8a-9b49c8443c49"
}
```

### 4. Установка аватара в профиль

```bash
curl -i -b cookies.txt -X POST "http://127.0.0.1:4200/profile" \
  -H "Content-Type: application/json" \
  -d '{"displayName":"Brandon Turner","bio":"Student of web programming","avatarFileId":"b20d1b3c-0d23-4b20-9e8a-9b49c8443c49"}'
```

### 5. Получение профиля

```bash
curl -i -b cookies.txt "http://127.0.0.1:4200/profile"
```

### 6. Скачивание файла

```bash
curl -L -b cookies.txt "http://127.0.0.1:4200/files/b20d1b3c-0d23-4b20-9e8a-9b49c8443c49" -o downloaded-avatar.png
```

Ответ содержит заголовки:

```text
Content-Type: image/png
Content-Disposition: attachment; filename*=UTF-8''avatar.png
Content-Length: 204800
```

### 7. Удаление файла

```bash
curl -i -b cookies.txt -X DELETE "http://127.0.0.1:4200/files/b20d1b3c-0d23-4b20-9e8a-9b49c8443c49"
```

## Проверка MongoDB

```bash
docker exec -it wp_labs_mongo mongosh -u student -p student_secure_password --authenticationDatabase admin wp_labs
```

```javascript
show collections
db.files.find().pretty()
db.users.find().pretty()
```

В коллекции `files` должны храниться только метаданные. Сам файл хранится в MinIO, а не в MongoDB и не в файловой системе приложения.

## Проверка Redis

```bash
docker exec -it wp_labs_redis redis-cli --pass redis_secure_password_change_in_prod
SCAN 0 MATCH wp:files:* COUNT 100
GET wp:files:b20d1b3c-0d23-4b20-9e8a-9b49c8443c49:meta
```

## Проверка MinIO

1. Откройте `http://127.0.0.1:9001`.
2. Войдите с логином и паролем из `.env`.
3. Откройте бакет `wp-labs-files`.
4. Проверьте, что объект лежит по ключу вида `users/{userId}/{uuid}.png`.

## Валидация и безопасность

- Загружаются только MIME-типы из `ALLOWED_FILE_MIME_TYPES`.
- Максимальный размер файла — `MAX_FILE_SIZE`, по умолчанию 10 MB.
- Бинарные файлы не пишутся в MongoDB.
- Бинарные файлы не сохраняются в директории приложения.
- Скачивание и удаление доступны только владельцу файла.
- В публичных ответах не возвращаются `bucket` и `object_key`.
- Секреты MinIO, Redis, JWT и MongoDB находятся в `.env`.
- Загрузка и скачивание работают через потоки.

## Структура добавленного кода

```text
app/models/file_metadata.py      # модель метаданных файла
app/services/storage_service.py  # MinIO-клиент, streaming upload/download, cache invalidation
app/routes/files.py              # POST/GET/DELETE /files
app/routes/profile.py            # GET/POST /profile
app/schemas/file.py              # DTO публичного ответа файла и multipart upload
app/schemas/profile.py           # DTO обновления профиля
```

## Вывод

В ЛР №7 приложение расширено объектным хранилищем MinIO. Файлы передаются в MinIO потоками, метаданные сохраняются в MongoDB, часто запрашиваемые метаданные кешируются в Redis, а профиль пользователя теперь поддерживает аватар через `avatarFileId`. Архитектура ЛР №6 сохранена: контроллеры, сервисы, модели и схемы разделены по ответственности.
