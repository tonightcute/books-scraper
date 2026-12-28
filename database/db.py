import logging

import psycopg2
from psycopg2 import sql

log = logging.getLogger("parser")


def connect(dsn):
    """Подключается к заранее созданной БД и создаёт только недостающие таблицы."""
    try:
        con = psycopg2.connect(dsn, connect_timeout=5)
    except psycopg2.OperationalError as error:
        raise RuntimeError(
            "Не удалось подключиться к PostgreSQL. Проверьте DATABASE_URL, "
            "доступность сервера и существование базы данных."
        ) from error

    try:
        from pathlib import Path

        schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
        with con, con.cursor() as cur:
            cur.execute(schema)
        return con
    except Exception:
        con.close()
        raise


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

ADD_PRICE = """
INSERT INTO price_history (upc, price)
SELECT %(upc)s, CAST(%(price)s AS NUMERIC(10,2))
WHERE %(price)s IS NOT NULL
  AND CAST(%(price)s AS NUMERIC(10,2)) IS DISTINCT FROM (
      SELECT price FROM price_history WHERE upc = %(upc)s
      ORDER BY collected_at DESC, id DESC LIMIT 1)
"""


def get_category_id(cur, name):
    if not name:
        return None

    cur.execute(
        "INSERT INTO categories (name) VALUES (%s) "
        "ON CONFLICT (name) DO NOTHING RETURNING id",
        (name,),
    )
    found = cur.fetchone()
    if found:
        return found[0]

    cur.execute("SELECT id FROM categories WHERE name = %s", (name,))
    found = cur.fetchone()
    if not found:
        raise RuntimeError("Не удалось получить ID категории")
    return found[0]


def save(con, books):
    changed = prices = 0
    with con, con.cursor() as cur:
        for book in books:
            row = {**book, "category_id": get_category_id(cur, book["category"])}
            cur.execute(UPSERT_BOOK, row)
            changed += cur.rowcount
            cur.execute(ADD_PRICE, row)
            prices += cur.rowcount

    log.info(
        "Проверено: %d, добавлено или изменено: %d, записей в историю цен: %d",
        len(books),
        changed,
        prices,
    )


def query(con, statement, params):
    with con, con.cursor() as cur:
        cur.execute(statement, params)
        return cur.fetchall()
