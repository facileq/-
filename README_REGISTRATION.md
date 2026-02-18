# Система регистрации и аутентификации SeaNet

Полная реализация регистрации и входа для мини-социальной сети с использованием FastAPI, SQLAlchemy, PostgreSQL и JWT токенов.

## Структура проекта

```
диплои/
├── models.py          # SQLAlchemy модели (уже существует)
├── schemas.py         # Pydantic схемы для валидации
├── auth.py           # Утилиты для хеширования паролей и JWT
├── database.py        # Настройка подключения к БД
├── main.py            # FastAPI приложение с эндпоинтами
├── register.html      # HTML форма регистрации
├── requirements.txt   # Зависимости Python
└── README_REGISTRATION.md  # Этот файл
```

## Установка и настройка

### 1. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 2. Настройка базы данных

1. Создайте базу данных PostgreSQL:
```sql
CREATE DATABASE social_network;
```

2. Обновите `database.py` с вашими данными подключения:
```python
DATABASE_URL = "postgresql://username:password@localhost/social_network"
```

3. Создайте таблицы (выберите один из способов):

**Способ 1: Автоматическое создание (для разработки)**
```python
# В main.py раскомментируйте строку:
init_db()  # в функции on_startup()
```

**Способ 2: Через скрипт**
```bash
python database.py
```

**Способ 3: Используя schema.sql**
```bash
psql -U postgres -d social_network -f schema.sql
```

### 3. Настройка секретного ключа

**ВАЖНО:** В продакшене используйте переменную окружения для секретного ключа!

Создайте файл `.env`:
```
SECRET_KEY=your-super-secret-key-change-this-in-production-min-32-chars
```

И обновите `auth.py`:
```python
import os
from dotenv import load_dotenv

load_dotenv()
SECRET_KEY = os.getenv("SECRET_KEY", "fallback-key-for-development")
```

### 4. Запуск сервера

```bash
# Разработка с автоперезагрузкой
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Или через Python
python main.py
```

Сервер будет доступен по адресу: `http://localhost:8000`

### 5. Открытие формы регистрации

Откройте файл `register.html` в браузере или разместите его на веб-сервере.

**Для разработки можно использовать:**
```bash
# Python простой HTTP сервер
python -m http.server 3000

# Или используйте Live Server в VS Code
```

## API Эндпоинты

### POST /register

Регистрация нового пользователя.

**Request:**
```json
{
  "username": "johndoe",
  "email": "john@example.com",
  "password": "securepassword123"
}
```

**Response (201 Created):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": "123e4567-e89b-12d3-a456-426614174000",
    "username": "johndoe",
    "email": "john@example.com",
    "bio": null,
    "avatar_url": null,
    "is_active": true,
    "is_verified": false,
    "created_at": "2024-01-01T00:00:00Z",
    "updated_at": "2024-01-01T00:00:00Z"
  }
}
```

**Ошибки:**
- `400 Bad Request`: Username или email уже существуют
- `422 Unprocessable Entity`: Ошибка валидации данных

### POST /login

Вход существующего пользователя.

**Request:**
```json
{
  "username_or_email": "johndoe",
  "password": "securepassword123"
}
```

**Response (200 OK):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": "123e4567-e89b-12d3-a456-426614174000",
    "username": "johndoe",
    "email": "john@example.com",
    ...
  }
}
```

**Ошибки:**
- `401 Unauthorized`: Неверные учетные данные
- `403 Forbidden`: Аккаунт неактивен

### GET /me

Получить данные текущего пользователя (требует токен).

**Headers:**
```
Authorization: Bearer <access_token>
```

**Response (200 OK):**
```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "username": "johndoe",
  "email": "john@example.com",
  ...
}
```

## Использование токенов

### Сохранение токена

После успешной регистрации/входа токен сохраняется в `localStorage`:

```javascript
localStorage.setItem('access_token', data.access_token);
localStorage.setItem('user', JSON.stringify(data.user));
```

### Использование токена в запросах

```javascript
const token = localStorage.getItem('access_token');

fetch('http://localhost:8000/me', {
  headers: {
    'Authorization': `Bearer ${token}`
  }
})
.then(response => response.json())
.then(data => console.log(data));
```

### Проверка токена на бэкенде

В `main.py` есть пример эндпоинта `/me`. Для полноценной защиты эндпоинтов используйте dependency:

```python
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

@app.get("/protected")
def protected_route(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    user_id = get_user_id_from_token(token)
    # ... ваш код
```

## Валидация данных

### Username
- Минимум 3 символа
- Максимум 50 символов
- Только буквы, цифры и подчеркивания
- Не может начинаться/заканчиваться подчеркиванием
- Автоматически преобразуется в нижний регистр

### Email
- Должен быть валидным email адресом
- Проверяется уникальность в БД

### Password
- Минимум 6 символов
- Хешируется с помощью bcrypt перед сохранением

## Безопасность

### Реализовано

✅ Хеширование паролей (bcrypt)
✅ JWT токены для аутентификации
✅ Валидация входных данных
✅ Проверка уникальности username/email
✅ CORS настройка
✅ Защита от SQL инъекций (SQLAlchemy)

### Рекомендации для продакшена

⚠️ **Обязательно:**

1. Используйте HTTPS (не HTTP)
2. Храните SECRET_KEY в переменных окружения
3. Используйте сильный секретный ключ (минимум 32 символа)
4. Настройте CORS для конкретных доменов (не "*")
5. Добавьте rate limiting для защиты от брутфорса
6. Используйте Alembic для миграций БД
7. Настройте логирование и мониторинг
8. Регулярно обновляйте зависимости

### Rate Limiting пример

```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.post("/register")
@limiter.limit("5/minute")  # Максимум 5 запросов в минуту
def register(request: Request, ...):
    ...
```

## Тестирование

### С помощью curl

```bash
# Регистрация
curl -X POST "http://localhost:8000/register" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "email": "test@example.com",
    "password": "testpass123"
  }'

# Вход
curl -X POST "http://localhost:8000/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username_or_email": "testuser",
    "password": "testpass123"
  }'

# Получить текущего пользователя
curl -X GET "http://localhost:8000/me" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

### С помощью Python

```python
import requests

# Регистрация
response = requests.post(
    "http://localhost:8000/register",
    json={
        "username": "testuser",
        "email": "test@example.com",
        "password": "testpass123"
    }
)
print(response.json())

# Вход
response = requests.post(
    "http://localhost:8000/login",
    json={
        "username_or_email": "testuser",
        "password": "testpass123"
    }
)
token = response.json()["access_token"]
print(f"Token: {token}")

# Получить текущего пользователя
response = requests.get(
    "http://localhost:8000/me",
    headers={"Authorization": f"Bearer {token}"}
)
print(response.json())
```

## Интеграция с существующим проектом

Если у вас уже есть `models.py` с моделью User:

1. Убедитесь, что модель User соответствует требованиям (см. `models.py`)
2. Импортируйте модель в `main.py`
3. Используйте существующую сессию БД

## Troubleshooting

### Ошибка подключения к БД

```
sqlalchemy.exc.OperationalError: could not connect to server
```

**Решение:** Проверьте:
- Запущен ли PostgreSQL
- Правильность DATABASE_URL в `database.py`
- Доступность базы данных

### Ошибка "Username already exists"

Пользователь с таким username уже существует. Выберите другое имя.

### Ошибка CORS

Если фронтенд не может отправить запрос:

1. Проверьте URL в `register.html` (переменная `API_BASE_URL`)
2. Убедитесь, что домен добавлен в `allow_origins` в `main.py`
3. Проверьте, что сервер запущен на правильном порту

### Токен не работает

- Проверьте, что токен сохранен в localStorage
- Убедитесь, что токен отправляется в заголовке Authorization
- Проверьте срок действия токена (по умолчанию 30 дней)

## Дальнейшее развитие

1. **Email верификация** - отправка подтверждающего email
2. **Восстановление пароля** - через email
3. **Refresh токены** - для обновления access токенов
4. **2FA** - двухфакторная аутентификация
5. **OAuth** - вход через Google, GitHub и т.д.
6. **Роли пользователей** - admin, moderator, user
7. **Блокировка аккаунтов** - после нескольких неудачных попыток входа

## Лицензия

Код предоставлен как есть для образовательных целей.
