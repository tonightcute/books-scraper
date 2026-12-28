import logging
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from decimal import Decimal, InvalidOperation
from urllib.parse import urljoin

import requests

from config import BASE_URL
from scraper.client import get_soup

RATINGS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
log = logging.getLogger("parser")


def get_book_links(limit=None):
    if limit is not None and limit <= 0:
        raise ValueError("limit должен быть положительным числом")

    url = BASE_URL
    links = []
    seen = set()

    while url:
        try:
            soup = get_soup(url)
        except requests.RequestException:
            log.exception("Страница каталога недоступна: %s", url)
            break

        for tag in soup.select("article.product_pod h3 a"):
            href = tag.get("href")
            if not href:
                continue
            book_url = urljoin(url, href)
            if book_url not in seen:
                seen.add(book_url)
                links.append(book_url)
                if limit is not None and len(links) >= limit:
                    return links

        next_link = soup.select_one("li.next a")
        href = next_link.get("href") if next_link else None
        url = urljoin(url, href) if href else None
        log.info("Найдено ссылок: %d", len(links))

    return links


def parse_book(url):
    soup = get_soup(url)
    table = {
        row.th.get_text(strip=True): row.td.get_text(strip=True)
        for row in soup.select("table.table-striped tr")
        if row.th and row.td
    }

    def text(selector):
        tag = soup.select_one(selector)
        return tag.get_text(strip=True) if tag else None

    raw_price = table.get("Price (incl. tax)") or text("p.price_color")
    price_match = re.search(r"\d+(?:\.\d{1,2})?", raw_price or "")
    try:
        price = Decimal(price_match.group()) if price_match else None
    except InvalidOperation:
        price = None

    rating_tag = soup.select_one("div.product_main p.star-rating")
    rating = (
        next(
            (RATINGS[name] for name in rating_tag.get("class", []) if name in RATINGS),
            None,
        )
        if rating_tag
        else None
    )

    crumbs = soup.select("ul.breadcrumb li a")
    image = soup.select_one("#product_gallery img")
    image_url = (
        urljoin(url, image["src"])
        if image and image.get("src")
        else None
    )

    return {
        "upc": table.get("UPC"),
        "title": text("div.product_main h1"),
        "price": price,
        "availability": table.get("Availability"),
        "rating": rating,
        "category": crumbs[2].get_text(strip=True) if len(crumbs) > 2 else None,
        "product_url": url,
        "image_url": image_url,
        "description": text("#product_description + p"),
    }


def collect(limit):
    links = get_book_links(limit)
    books = {}
    errors = 0

    with ThreadPoolExecutor(max_workers=8) as pool:
        tasks = {pool.submit(parse_book, url): url for url in links}
        for i, task in enumerate(as_completed(tasks), 1):
            url = tasks[task]
            try:
                book = task.result()
                if not book["upc"]:
                    log.warning("Нет UPC, пропущено: %s", url)
                    errors += 1
                elif book["upc"] in books:
                    log.warning("Дубликат UPC %s: %s", book["upc"], url)
                else:
                    books[book["upc"]] = book
            except Exception:
                log.exception("Ошибка карточки %s", url)
                errors += 1

            if i % 100 == 0:
                log.info("Обработано %d из %d", i, len(links))

    log.info("Собрано: %d, ошибок: %d", len(books), errors)
    return list(books.values())
