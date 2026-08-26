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
        return []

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


@app.post("/{nickname}/perevod")
def perevod(skiki, komy, otkogo):
    cursor.execute(
        'SELECT balance FROM pol WHERE nickname = %s',
        (otkogo, )
    )
    if cursor.fetchone()[0] < skiki:
        return False
    cursor.execute(
        'UPDATE pol SET balance = balance + %s WHERE nickname = %s',
        (skiki, komy, )
    )
    cursor.execute(
        'UPDATE pol SET balance = balance - %s WHERE nickname = %s',
        (skiki, otkogo, )
    )
    cursor.execute(
        'INSERT INTO perevodi (otprav_id, poluch_id, skiki) VALUES ((SELECT id FROM pol WHERE nickname = %s), (SELECT id FROM pol WHERE nickname = %s), %s)',
        (otkogo, komy, skiki, )
    )
    conn.commit()
    return True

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