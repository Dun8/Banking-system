from db import get_connection
import bcrypt
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn

conn = get_connection()
cursor = conn.cursor()

app = FastAPI()

class history(BaseModel):
    nickname: str

class perevodrequest(BaseModel):
    skiki: float
    komy: str

def give_nickname(nickname):
    cursor.execute('SELECT id FROM pol WHERE nickname = %s', (nickname,))
    row = cursor.fetchone()
    return row[0] if row else None


@app.get("/{nickname}/history")
def history(nickname):
    user_id = give_nickname(nickname)
    if user_id is None:
        raise HTTPException(status_code=400, detail="Пользователь отсутствует")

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
    except HTTPException:
        raise
    except Exception:
        conn.rollback()
        raise HTTPException(status_code=500, detail="Ошибка при выполнении запроса")




@app.post("/{nickname}/perevod")
def perevod(nickname: str, data: perevodrequest):
    if data.skiki <= 0:
        raise HTTPException(status_code=400, detail="Сумма перевода должна быть положительной")
    if nickname == data.komy:
        raise HTTPException(status_code=400, detail="Нельзя переводить самому себе")

    try:
        sender_id = give_nickname(nickname)
        if sender_id is None:
            raise HTTPException(status_code=400, detail="Отправитель отсутствует")
        receiver_id = give_nickname(data.komy)
        if receiver_id is None:
            raise HTTPException(status_code=400, detail="Получатель отсутствует")

        if sender_id is None or receiver_id is None:
            raise HTTPException(status_code=404, detail="Пользователь не найден")

        cursor.execute(
            'UPDATE pol SET balance = balance - %s WHERE id = %s AND balance >= %s',
            (data.skiki, sender_id, data.skiki, )
        )
        if cursor.rowcount == 0:
            conn.rollback()
            raise HTTPException(status_code=400, detail="Недостаточно средств")

        cursor.execute(
            'UPDATE pol SET balance = balance + %s WHERE id = %s',
            (data.skiki, receiver_id, )
        )

        cursor.execute(
            'INSERT INTO perevodi (otprav_id, poluch_id, skiki) VALUES (%s, %s, %s)',
            (sender_id, receiver_id, data.skiki, )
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

def balance(nickname):
    cursor.execute('SELECT balance FROM pol WHERE nickname = %s', (nickname, ))
    return cursor.fetchone()

def create_account(nickname, email, password):
    cursor.execute(
        'INSERT INTO pol (nickname, email, password, balance) VALUES (%s, %s, %s, 0)',
        (nickname, email, password, )
    )

    conn.commit()

def login_account(nickname, password):
    cursor.execute(
        'SELECT password FROM pol WHERE nickname = %s',
        (nickname, )
    )

    return bcrypt.checkpw(password.encode(), cursor.fetchone()[0].encode())



if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)