# Настройка и запуск API

## Быстрый старт

### 1. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 2. Настройка базы данных

**Важно:** Обновите `database.py` с вашими данными подключения:

```python
DATABASE_URL = "postgresql://username:password@localhost/social_network"
```

**Создайте базу данных:**
```sql
CREATE DATABASE social_network;
```

**Создайте таблицы:**
```bash
python database.py
```

Или используйте SQL скрипт:
```bash
psql -U postgres -d social_network -f schema.sql
```

### 3. Запуск сервера

**Windows:**
```bash
start_server.bat
```

**Linux/Mac:**
```bash
chmod +x start_server.sh
./start_server.sh
```

**Или вручную:**
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Проверка работы

Откройте в браузере:
- **API документация:** http://localhost:8000/docs
- **Альтернативная документация:** http://localhost:8000/redoc
- **Health check:** http://localhost:8000/health

## Тестирование API

### Автоматический тест

```bash
python test_api.py
```

### Ручное тестирование с curl

**1. Проверка здоровья API:**
```bash
curl http://localhost:8000/health
```

**2. Регистрация пользователя:**
```bash
curl -X POST "http://localhost:8000/register" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "email": "test@example.com",
    "password": "testpass123"
  }'
```

**3. Вход:**
```bash
curl -X POST "http://localhost:8000/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username_or_email": "testuser",
    "password": "testpass123"
  }'
```

**4. Получить текущего пользователя:**
```bash
curl -X GET "http://localhost:8000/me" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

## Решение проблем

### Ошибка подключения к базе данных

**Проблема:** `OperationalError: could not connect to server`

**Решение:**
1. Убедитесь, что PostgreSQL запущен
2. Проверьте правильность DATABASE_URL в `database.py`
3. Проверьте права доступа пользователя к базе данных

### Ошибка импорта модулей

**Проблема:** `ModuleNotFoundError: No module named 'fastapi'`

**Решение:**
```bash
pip install -r requirements.txt
```

### CORS ошибки

**Проблема:** Запросы с фронтенда блокируются

**Решение:**
1. Проверьте, что URL фронтенда добавлен в `allow_origins` в `main.py`
2. Убедитесь, что сервер запущен на правильном порту
3. Проверьте, что `API_BASE_URL` в HTML файлах правильный

### Порт уже занят

**Проблема:** `Address already in use`

**Решение:**
1. Измените порт в команде запуска: `--port 8001`
2. Или остановите процесс, использующий порт 8000

### Таблицы не создаются

**Проблема:** Таблицы не создаются при запуске

**Решение:**
1. Раскомментируйте `init_db()` в функции `on_startup()` в `main.py`
2. Или запустите `python database.py` вручную
3. Проверьте права доступа к базе данных

## Переменные окружения

Создайте файл `.env` для настройки (опционально):

```env
DATABASE_URL=postgresql://user:password@localhost/social_network
SECRET_KEY=your-super-secret-key-min-32-chars
DEBUG=True
ACCESS_TOKEN_EXPIRE_MINUTES=43200
```

Для использования переменных окружения установите:
```bash
pip install python-dotenv
```

И добавьте в начало `main.py`:
```python
from dotenv import load_dotenv
load_dotenv()
```

## Структура API

### Эндпоинты

- `GET /health` - Проверка здоровья API и подключения к БД
- `POST /register` - Регистрация нового пользователя
- `POST /login` - Вход пользователя
- `GET /me` - Получить данные текущего пользователя (требует токен)

### Формат ответов

**Успешный ответ:**
```json
{
  "access_token": "eyJhbGci...",
  "token_type": "bearer",
  "user": {
    "id": "uuid",
    "username": "testuser",
    "email": "test@example.com",
    ...
  }
}
```

**Ошибка:**
```json
{
  "detail": "Error message",
  "error_code": "ERROR_CODE"
}
```

## Безопасность

### Для разработки:
- ✅ Хеширование паролей (bcrypt)
- ✅ JWT токены
- ✅ Валидация данных
- ⚠️ CORS разрешен для всех источников

### Для продакшена:
- ⚠️ Используйте переменные окружения для SECRET_KEY
- ⚠️ Ограничьте CORS конкретными доменами
- ⚠️ Используйте HTTPS
- ⚠️ Добавьте rate limiting
- ⚠️ Настройте логирование
- ⚠️ Используйте Alembic для миграций

## Мониторинг

### Логи

FastAPI автоматически логирует все запросы. Для более детального логирования добавьте:

```python
import logging
logging.basicConfig(level=logging.INFO)
```

### Метрики

Используйте `/health` эндпоинт для мониторинга состояния API.

## Дополнительные ресурсы

- [FastAPI документация](https://fastapi.tiangolo.com/)
- [SQLAlchemy документация](https://docs.sqlalchemy.org/)
- [Pydantic документация](https://docs.pydantic.dev/)
