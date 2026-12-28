import os

BASE_URL = "https://books.toscrape.com/"

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError(
        "Не задан DATABASE_URL. "
        "Укажите строку подключения к PostgreSQL в переменной окружения."
    )

FIELDS = [
    "upc",
    "title",
    "price",
    "availability",
    "rating",
    "category",
    "product_url",
    "image_url",
    "description",
]
