import logging
from getpass import getpass
from pathlib import Path

import psycopg2
from psycopg2 import sql
from psycopg2.extensions import parse_dsn

log = logging.getLogger("parser")


def open_connection(params):
    """Возвращает (подключение, None) или (None, читаемый текст ошибки)."""
    try:
        return psycopg2.connect(**params), None
    except UnicodeDecodeError as error:
        # русская Windows: PostgreSQL присылает сообщение в cp1251
        return None, error.object.decode("cp1251", errors="replace")
    except psycopg2.OperationalError as error:
        return None, str(error)


def create_database(params):
    con, message = open_connection({**params, "dbname": "postgres"})
    if con is None:
        raise SystemExit("Не удалось создать базу: " + message)
    con.autocommit = True
    cur = con.cursor()
    cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(params["dbname"])))
    con.close()
    log.info("Создана база %s", params["dbname"])


def connect(dsn):
    params = parse_dsn(dsn)
    attempts = 0
    created = False
    while True:
        con, message = open_connection(params)
        if con is not None:
            break
        low = message.lower()
        wrong_password = "password" in low or "парол" in low or "подлинност" in low
        no_database = "does not exist" in low or "не существует" in low
        if wrong_password and attempts < 3:
            attempts += 1
            print("Пароль PostgreSQL не подошёл.")
            params["password"] = getpass(
                "Введите пароль (символы не отображаются) и нажмите Enter: ")
        elif no_database and not created:
            create_database(params)
            created = True
        else:
            raise SystemExit("Ошибка подключения к PostgreSQL: " + message)

    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
    with con, con.cursor() as cur:
        cur.execute(schema)
    return con


UPSERT_BOOK = """
INSERT INTO books AS b (upc, title, price, availability, rating,
    category_id, product_url, image_url, description)
VALUES (%(upc)s, %(title)s, %(price)s, %(availability)s, %(rating)s,
    %(category_id)s, %(product_url)s, %(image_url)s, %(description)s)
ON CONFLICT (upc) DO UPDATE SET
    title = EXCLUDED.title, price = EXCLUDED.price,
    availability = EXCLUDED.availability, rating = EXCLUDED.rating,
    category_id = EXCLUDED.category_id, product_url = EXCLUDED.product_url,
    image_url = EXCLUDED.image_url, description = EXCLUDED.description,
    updated_at = now()
WHERE (b.title, b.price, b.availability, b.rating, b.category_id,
       b.product_url, b.image_url, b.description)
  IS DISTINCT FROM
      (EXCLUDED.title, EXCLUDED.price, EXCLUDED.availability, EXCLUDED.rating,
       EXCLUDED.category_id, EXCLUDED.product_url, EXCLUDED.image_url,
       EXCLUDED.description)
"""

# Новая запись только для нового товара или если цена отличается от последней
ADD_PRICE = """
INSERT INTO price_history (upc, price)
SELECT %(upc)s, CAST(%(price)s AS NUMERIC(10,2))
WHERE %(price)s IS NOT NULL
  AND CAST(%(price)s AS NUMERIC(10,2)) IS DISTINCT FROM (
      SELECT price FROM price_history WHERE upc = %(upc)s
      ORDER BY collected_at DESC LIMIT 1)
"""


def get_category_id(cur, name):
    if not name:
        return None
    cur.execute("SELECT id FROM categories WHERE name = %s", (name,))
    found = cur.fetchone()
    if found:
        return found[0]
    cur.execute("INSERT INTO categories (name) VALUES (%s) RETURNING id", (name,))
    return cur.fetchone()[0]


def save(con, books):
    changed = prices = 0
    with con, con.cursor() as cur:
        for book in books:
            row = {**book, "category_id": get_category_id(cur, book["category"])}
            cur.execute(UPSERT_BOOK, row)
            changed += cur.rowcount
            cur.execute(ADD_PRICE, row)
            prices += cur.rowcount
    log.info("Проверено: %d, добавлено или изменено: %d, записей в историю цен: %d",
             len(books), changed, prices)


def query(con, sql, params):
    with con, con.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()
