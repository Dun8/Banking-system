from db import get_connection
import bcrypt

conn = get_connection()
cursor = conn.cursor()




def history(nickname):
    cursor.execute('SELECT skiki, datetime FROM perevodi WHERE otprav_id = (SELECT id FROM pol WHERE nickname = %s)', (nickname))
    skikidate = cursor.fetchall()
    cursor.execute('SELECT id FROM pol WHERE nickname = %s', (nickname))
    id = cursor.fetchone()
    cursor.execute('SELECT poluch_id FROM perevodi WHERE otprav_id = (%s)', (id[0],))
    poluch_id = cursor.fetchall()
    poluch_nick = []
    for i in poluch_id:
        cursor.execute('SELECT nickname FROM pol WHERE id = %s', (i[0],))
        poluch_nick.append(cursor.fetchone())
    return skikidate, poluch_nick

def perevod(skiki, komy, otkogo):
    #вычитание из баланса отправителя
    cursor.execute(
        'SELECT balance FROM pol WHERE nickname = %s',
        (otkogo)
    )
    if cursor.fetchone()[0] < skiki:
        return False
    cursor.execute(
        'UPDATE pol SET balance = balance + %s WHERE nickname = %s',
        (skiki, komy)
    )
    cursor.execute(
        'UPDATE pol SET balance = balance - %s WHERE nickname = %s',
        (skiki, otkogo))
    cursor.execute(
        'INSERT INTO perevodi (otprav_id, poluch_id, skiki) VALUES ((SELECT id FROM pol WHERE nickname = %s), (SELECT id FROM pol WHERE nickname = %s), %s)',
        (otkogo, komy, skiki)
    )
    conn.commit()

def information_for_perevodi():
    cursor.execute('SELECT nickname FROM pol')
    return cursor.fetchall()

def balance(nickname):
    cursor.execute('SELECT balance FROM pol WHERE nickname = %s', (nickname,))
    return cursor.fetchone()

def create_account(nickname, email, password):
    cursor.execute(
        'INSERT INTO pol (nickname, email, password, balance) VALUES (%s, %s, %s, 0)',
        (nickname, email, password)
    )

    conn.commit()

def login_account(nickname, password):
    cursor.execute(
        'SELECT password FROM pol WHERE nickname = %s',
        (nickname, )
    )

    return bcrypt.checkpw(password.encode(), cursor.fetchone()[0].encode())

