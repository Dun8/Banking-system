from db import get_connection, r
import bcrypt, uvicorn, redis
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, ValidationError, field_validator
import uvicorn, re
from psycopg2 import errors


conn = get_connection()
cursor = conn.cursor()

app = FastAPI()

class history(BaseModel):
    nickname: str

class perevodrequest(BaseModel):
    sum: float
    to_whom: str

class create_account(BaseModel):
    nickname: str = Field(pattern=r"^[a-zA-Z][a-zA-Z0-9_]{2,15}$")
    email: str = Field(pattern=r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
    password: str = Field(min_length=8, max_length=30)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not re.fullmatch(r"[A-Za-z\d@$!%*?&_]+", value):
            raise ValueError("Пароль содержит недопустимые символы. Разрешены: буквы, цифры, @$!%*?&_")
        if not re.search(r"[a-z]", value):
            raise ValueError("Пароль должен содержать хотя бы одну строчную букву")
        if not re.search(r"[A-Z]", value):
            raise ValueError("Пароль должен содержать хотя бы одну заглавную букву")
        if not re.search(r"\d", value):
            raise ValueError("Пароль должен содержать хотя бы одну цифру")
        if not re.search(r"[@$!%*?&_]", value):
            raise ValueError("Пароль должен содержать хотя бы один спецсимвол (@$!%*?&_)")
        return value
    
def give_nickname(nickname):
    cursor.execute('SELECT id FROM pol WHERE nickname = %s', (nickname,))
    row = cursor.fetchone()
    return row[0] if row else None

@app.get("/{nickname}/history")
def history(nickname):
    user_id = give_nickname(nickname)
    if user_id is None:
        raise HTTPException(status_code=400, detail="Пользователь отсутствует")
    cursor.execute('SELECT otprav_id, poluch_id FROM perevodi')
    row = cursor.fetchall()
    if user_id not in row:
        print(row)
        return []
    try:
        cursor.execute(
            'SELECT skiki, datetime, otprav_id, poluch_id FROM perevodi WHERE otprav_id = %s OR poluch_id = %s', (user_id, user_id, )
        )
        rows = cursor.fetchall()

        result = []
        for skiki, dt, otprav_id, poluch_id in rows:
            cursor.execute('SELECT nickname FROM pol WHERE id = %s', (otprav_id,))
            sender_row = cursor.fetchone()

            cursor.execute('SELECT nickname FROM pol WHERE id = %s', (poluch_id,))
            receiver_row = cursor.fetchone()

            result.append({
                "sender": sender_row[0] if sender_row else None,
                "receiver": receiver_row[0] if receiver_row else None,
                "sum": skiki,
                "datetime": dt,
            })
            return result
    except HTTPException:
        raise
    except Exception:
        conn.rollback()
        raise HTTPException(status_code=500, detail="Ошибка при выполнении запроса")






@app.post("/{nickname}/perevod")
def perevod(nickname: str, data: perevodrequest):
    if data.sum <= 0:
        raise HTTPException(status_code=400, detail="Сумма перевода должна быть положительной")
    if nickname == data.to_whom:
        raise HTTPException(status_code=400, detail="Нельзя переводить самому себе")

    try:
        sender_id = give_nickname(nickname)
        if sender_id is None:
            raise HTTPException(status_code=400, detail="Отправитель отсутствует")

        receiver_id = give_nickname(data.to_whom)
        if receiver_id is None:
            raise HTTPException(status_code=400, detail="Получатель отсутствует")

        cursor.execute(
            'UPDATE pol SET balance = balance - %s WHERE id = %s AND balance >= %s',
            (data.sum, sender_id, data.sum,)
        )
        if cursor.rowcount == 0:
            conn.rollback()
            raise HTTPException(status_code=400, detail="Недостаточно средств")

        cursor.execute(
            'UPDATE pol SET balance = balance + %s WHERE id = %s',
            (data.sum, receiver_id,)
        )

        cursor.execute(
            'INSERT INTO perevodi (otprav_id, poluch_id, skiki) VALUES (%s, %s, %s)',
            (sender_id, receiver_id, data.sum,)
        )

        conn.commit()
        return {"status": "ok"}

    except HTTPException:
        raise
    except Exception:
        conn.rollback()
        raise HTTPException(status_code=500, detail="Ошибка при выполнении перевода")

def information_for_perevodi():
    cursor.execute('SELECT nickname FROM pol')
    return cursor.fetchall()

@app.get("/{nickname}/balance")
def balance(nickname: str):
    user_id = give_nickname(nickname)
    if user_id is None:
        raise HTTPException(status_code=400, detail="Пользователь отсутствует")
    try:
        cursor.execute('SELECT balance FROM pol WHERE nickname = %s', (nickname, ))
    except HTTPException:
        raise
    except Exception:
        conn.rollback()
        raise HTTPException(status_code=500, detail="Ошибка при запросе")
    return cursor.fetchone()

@app.post('/create_account')
def create_account(data: create_account):
    cursor.execute('SELECT 1 FROM pol WHERE nickname = %s', (data.nickname,))
    if cursor.fetchone():
        raise HTTPException(status_code=400, detail="Такое имя уже занято")

    cursor.execute('SELECT 1 FROM pol WHERE email = %s', (data.email,))
    if cursor.fetchone():
        raise HTTPException(status_code=400, detail="Такая почта уже занята")

    hashed_password = bcrypt.hashpw(data.password.encode('utf-8'), bcrypt.gensalt())

    try:
        cursor.execute(
            'INSERT INTO pol (nickname, email, password, balance) VALUES (%s, %s, %s, 0)',
            (data.nickname, data.email, hashed_password, )
        )
        conn.commit()
    except errors.UniqueViolation:
        conn.rollback()
        raise HTTPException(status_code=400, detail="Такое имя или почта уже заняты")
    except HTTPException:
        raise
    except Exception:
        conn.rollback()
        raise HTTPException(status_code=500, detail="Ошибка при запросе")


@app.post("/login")
def login_account(nickname: str, password: str):
    ma = 5
    bs = 15 * 60
    attempts_key = f"login_attempts:{nickname}"
    block_key = f"login_blocked:{nickname}"

    if r.exists(block_key):
        ttl = r.ttl(block_key)
        raise HTTPException(
            status_code=429,
            detail=f"Слишком много попыток. Попробуйте через {ttl // 60 + 1} мин."
        )

    if give_nickname(nickname) is None:
        raise HTTPException(status_code=400, detail="Аккаунт не найден")

    try:
        cursor.execute(
            'SELECT password FROM pol WHERE nickname = %s',
            (nickname,)
        )
        row = cursor.fetchone()
    except Exception:
        raise HTTPException(status_code=500, detail="Ошибка при запросе")

    if row is None:
        raise HTTPException(status_code=400, detail="Аккаунт не найден")

    stored_hash = row[0]

    if not bcrypt.checkpw(password.encode(), stored_hash.encode()):
        attempts = r.incr(attempts_key)
        if attempts == 1:
            r.expire(attempts_key, bs)

        if attempts >= ma:
            r.setex(block_key, bs, "1")
            r.delete(attempts_key)
            raise HTTPException(
                status_code=429,
                detail=f"Слишком много попыток. Аккаунт заблокирован на {bs // 60} мин."
            )

        raise HTTPException(status_code=400, detail="Неправильный пароль")

    r.delete(attempts_key)
    r.delete(block_key)

    return True



if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)