from threading import local

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

thread_data = local()


def get_soup(url):
    """GET с повторами при сетевых сбоях, 429 и 5xx. 4xx сразу даёт ошибку."""
    if not hasattr(thread_data, "session"):
        session = requests.Session()
        retry = Retry(total=4, backoff_factor=1,
                      status_forcelist=[429, 500, 502, 503, 504])
        session.mount("https://", HTTPAdapter(max_retries=retry))
        session.headers["User-Agent"] = "BooksParser/2.0"
        thread_data.session = session
    response = thread_data.session.get(url, timeout=20)
    response.raise_for_status()
    return BeautifulSoup(response.content, "html.parser")
