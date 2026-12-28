import logging
from threading import local
from urllib.parse import urlsplit

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

thread_data = local()
log = logging.getLogger("parser")
ALLOWED_HOST = "books.toscrape.com"
MAX_RESPONSE_BYTES = 5 * 1024 * 1024


def validate_url(url):
    """Разрешает запросы только к HTTPS books.toscrape.com."""
    if not isinstance(url, str) or any(
        ord(char) < 0x20 or char == "\\" for char in url
    ):
        raise ValueError("Некорректный URL")

    try:
        parsed = urlsplit(url)
        port = parsed.port
    except (TypeError, ValueError):
        raise ValueError("Некорректный URL") from None

    # Проверяем не только hostname, но и исходный authority.
    # Это исключает неоднозначные варианты с userinfo, trailing dot,
    # обратными слешами и нестандартной записью порта.
    allowed_authorities = {ALLOWED_HOST, f"{ALLOWED_HOST}:443"}
    if (
        parsed.scheme.lower() != "https"
        or parsed.hostname != ALLOWED_HOST
        or port not in (None, 443)
        or parsed.username is not None
        or parsed.password is not None
        or parsed.netloc.lower() not in allowed_authorities
    ):
        raise ValueError(
            "Запрос заблокирован: разрешён только HTTPS books.toscrape.com"
        )


def get_session():
    if not hasattr(thread_data, "session"):
        session = requests.Session()
        retry = Retry(
            total=4,
            connect=4,
            read=4,
            status=4,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=frozenset(["GET"]),
            respect_retry_after_header=True,
            raise_on_status=True,
        )
        adapter = HTTPAdapter(max_retries=retry)
        session.mount("https://", adapter)
        session.headers.update({"User-Agent": "BooksParser/2.0"})
        thread_data.session = session
    return thread_data.session


def get_soup(url):
    validate_url(url)
    try:
        with get_session().get(
            url,
            timeout=(5, 20),
            allow_redirects=False,
            stream=True,
        ) as response:
            if 300 <= response.status_code < 400:
                raise requests.RequestException(
                    "Перенаправления запрещены для защиты от перехода на другой адрес"
                )
            response.raise_for_status()
            validate_url(response.url)

            content_length = response.headers.get("Content-Length")
            if content_length:
                try:
                    if int(content_length) > MAX_RESPONSE_BYTES:
                        raise requests.RequestException("Ответ сервера превышает лимит размера")
                except ValueError:
                    raise requests.RequestException("Некорректный Content-Length")

            body = bytearray()
            for chunk in response.iter_content(chunk_size=64 * 1024):
                if not chunk:
                    continue
                body.extend(chunk)
                if len(body) > MAX_RESPONSE_BYTES:
                    raise requests.RequestException("Ответ сервера превышает лимит размера")

        return BeautifulSoup(bytes(body), "html.parser")
    except requests.RequestException:
        log.exception("Ошибка HTTP-запроса: %s", url)
        raise
