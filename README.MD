# Wallet API

Небольшой учебный REST API на FastAPI: регистрация, вход, переводы денег между пользователями, баланс и история операций.

## Стек

- **FastAPI** + Uvicorn
- **PostgreSQL** (psycopg2)
- **Redis** — защита логина от брутфорса
- **bcrypt** — хеширование паролей
- **Pydantic** — валидация входных данных

## Эндпоинты

| Метод | Путь                    | Описание                                  |
|-------|-------------------------|--------------------------------------------|
| POST  | `/create_account`       | Регистрация (nickname, email, password)   |
| POST  | `/login`                | Вход. Блок на 15 мин после 5 неудач       |
| GET   | `/{nickname}/balance`   | Баланс пользователя                        |
| POST  | `/{nickname}/perevod`   | Перевод денег другому пользователю        |
| GET   | `/{nickname}/history`   | История переводов                          |

## Правила для пароля

Минимум 8 символов, максимум 30, обязательны: строчная буква, заглавная буква, цифра, спецсимвол из `@$!%*?&_`.

## Запуск

1. Установить зависимости:
   ```bash
   pip install fastapi uvicorn psycopg2-binary bcrypt redis pydantic
   ```

2. Создать `db.py` рядом с `main.py`:
   ```python
   import psycopg2
   import redis

   def get_connection():
       return psycopg2.connect(
           dbname="...", user="...", password="...", host="...", port=5432
       )

   r = redis.Redis(host="localhost", port=6379, decode_responses=True)
   ```

3. Создать таблицы в БД:
   ```sql
   CREATE TABLE pol (
       id SERIAL PRIMARY KEY,
       nickname TEXT UNIQUE NOT NULL,
       email TEXT UNIQUE NOT NULL,
       password TEXT NOT NULL,
       balance NUMERIC NOT NULL DEFAULT 0
   );

   CREATE TABLE perevodi (
       id SERIAL PRIMARY KEY,
       otprav_id INTEGER REFERENCES pol(id),
       poluch_id INTEGER REFERENCES pol(id),
       skiki NUMERIC NOT NULL,
       datetime TIMESTAMP NOT NULL DEFAULT now()
   );
   ```

4. Запустить сервис:
   ```bash
   python main.py
   ```
   Доступен на `http://localhost:8000`, документация Swagger — `http://localhost:8000/docs`.

## Известные ограничения / TODO

- Нет проверки токена/сессии — эндпоинты `perevod`, `balance`, `history` не проверяют, что запрос делает владелец аккаунта, а не кто угодно, знающий nickname.
- `login` принимает `password` как query-параметр — лучше вынести в тело запроса (Pydantic-модель), чтобы пароль не попадал в логи сервера.
- В `history` есть баг: `return result` стоит внутри цикла `for`, поэтому функция всегда возвращает только первую найденную операцию.
- Данные для подключения к БД/Redis сейчас захардкожены в `db.py` — стоит вынести в `.env`.