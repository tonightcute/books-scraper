import logging
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin

import requests

from config import BASE_URL
from scraper.client import get_soup

RATINGS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
log = logging.getLogger("parser")


def get_book_links(limit=None):
    url, links = BASE_URL, []
    while url and (limit is None or len(links) < limit):
        try:
            soup = get_soup(url)
        except requests.RequestException as error:
            # без страницы каталога не найти следующую: сохраняем то, что есть
            log.error("Страница каталога недоступна %s: %s", url, error)
            break
        links += [urljoin(url, a["href"]) for a in soup.select("article.product_pod h3 a")]
        next_link = soup.select_one("li.next a")
        url = urljoin(url, next_link["href"]) if next_link else None
        log.info("Найдено ссылок: %d", len(links))
    return list(dict.fromkeys(links))[:limit]


def parse_book(url):
    """Отсутствующее значение превращается в None, а не в ошибку."""
    soup = get_soup(url)
    table = {row.th.get_text(strip=True): row.td.get_text(strip=True)
             for row in soup.select("table.table-striped tr") if row.th and row.td}

    def text(selector):
        tag = soup.select_one(selector)
        return tag.get_text(strip=True) if tag else None

    price = re.search(r"\d+(\.\d+)?",
                      table.get("Price (incl. tax)") or text("p.price_color") or "")
    rating = soup.select_one("div.product_main p.star-rating")
    crumbs = soup.select("ul.breadcrumb li a")
    image = soup.select_one("#product_gallery img")
    return {
        "upc": table.get("UPC"),
        "title": text("div.product_main h1"),
        "price": float(price.group()) if price else None,
        "availability": table.get("Availability"),
        "rating": next((RATINGS[c] for c in rating["class"] if c in RATINGS), None)
                  if rating else None,
        "category": crumbs[2].get_text(strip=True) if len(crumbs) > 2 else None,
        "product_url": url,
        "image_url": urljoin(url, image["src"]) if image and image.get("src") else None,
        "description": text("#product_description + p"),
    }


def collect(limit):
    links = get_book_links(limit)
    books, errors = {}, 0  # ключ словаря UPC, поэтому дубликатов нет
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
