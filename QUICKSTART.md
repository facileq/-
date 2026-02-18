# Быстрый старт - Регистрация и аутентификация

## Шаг 1: Установка зависимостей

```bash
pip install -r requirements.txt
```

## Шаг 2: Настройка базы данных

1. Создайте базу данных:
```sql
CREATE DATABASE social_network;
```

2. Обновите `database.py`:
```python
DATABASE_URL = "postgresql://ваш_пользователь:ваш_пароль@localhost/social_network"
```

3. Создайте таблицы:
```bash
python database.py
```

## Шаг 3: Запуск сервера

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Сервер будет доступен на: `http://localhost:8000`

## Шаг 4: Открытие формы регистрации

Откройте файл `register.html` в браузере.

Или используйте простой HTTP сервер:
```bash
python -m http.server 3000
```
Затем откройте: `http://localhost:3000/register.html`

## Шаг 5: Тестирование

### Регистрация через форму
1. Откройте `register.html`
2. Заполните форму (username, email, password)
3. Нажмите "Зарегистрироваться"
4. Токен будет сохранен в localStorage

### Тестирование API напрямую

```bash
# Регистрация
curl -X POST "http://localhost:8000/register" \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","email":"test@example.com","password":"test123"}'

# Вход
curl -X POST "http://localhost:8000/login" \
  -H "Content-Type: application/json" \
  -d '{"username_or_email":"testuser","password":"test123"}'

# Получить текущего пользователя (замените YOUR_TOKEN)
curl -X GET "http://localhost:8000/me" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Проверка работы

1. Откройте `http://localhost:8000/docs` - Swagger UI с документацией API
2. Проверьте, что регистрация работает через форму
3. Проверьте, что токен сохраняется в localStorage браузера

## Следующие шаги

- Создайте страницу входа (`login.html`)
- Добавьте защищенные эндпоинты используя `get_current_user_dep`
- Настройте переменные окружения для продакшена
- Добавьте email верификацию

## Troubleshooting

**Ошибка подключения к БД:**
- Проверьте, что PostgreSQL запущен
- Проверьте DATABASE_URL в `database.py`

**CORS ошибки:**
- Убедитесь, что `API_BASE_URL` в `register.html` правильный
- Проверьте настройки CORS в `main.py`

**Токен не работает:**
- Проверьте, что токен сохранен в localStorage
- Убедитесь, что токен отправляется в заголовке Authorization
