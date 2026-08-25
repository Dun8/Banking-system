import psycopg2

try:
    conn = psycopg2.connect(
        host="localhost",
        port=5432,
        dbname="postgres",
        user="postgres",
        password="super"
    )
    print("Connected!")
except Exception as e:
    print(type(e))
    print(repr(e))