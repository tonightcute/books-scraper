"""Запуск:
python main.py
python main.py --limit 20
python main.py --min-price 20 --max-price 40
python main.py --report-only
"""

import argparse
import logging
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

from config import DATABASE_URL
from database.db import connect, save
from reports.export import export
from scraper.books import collect

log = logging.getLogger("parser")


def positive_int(value):
    """Проверяет, что число является положительным целым."""
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(
            "Нужно указать целое число"
        )

    if number <= 0:
        raise argparse.ArgumentTypeError(
            "Число должно быть больше нуля"
        )

    return number


def non_negative_decimal(value):
    """Проверяет корректность цены."""
    try:
        number = Decimal(value)
    except InvalidOperation:
        raise argparse.ArgumentTypeError(
            "Укажите корректную цену"
        )

    if not number.is_finite() or number < 0:
        raise argparse.ArgumentTypeError(
            "Цена должна быть неотрицательным числом"
        )

    return number


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Парсер каталога books.toscrape.com"
    )

    parser.add_argument(
        "--limit",
        type=positive_int,
        help="Количество книг для сбора"
    )

    parser.add_argument(
        "--min-price",
        type=non_negative_decimal,
        help="Минимальная цена"
    )

    parser.add_argument(
        "--max-price",
        type=non_negative_decimal,
        help="Максимальная цена"
    )

    parser.add_argument(
        "--report-only",
        action="store_true",
        help="Только сформировать отчёты без парсинга"
    )

    parser.add_argument(
        "--out",
        type=Path,
        default=Path("data"),
        help="Папка для сохранения отчётов"
    )

    args = parser.parse_args()

    if (
        args.min_price is not None
        and args.max_price is not None
        and args.min_price > args.max_price
    ):
        parser.error(
            "Минимальная цена не может быть больше максимальной"
        )

    return args


def setup_logging():
    """Настраивает вывод логов в терминал и файл."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(
                "parser.log",
                encoding="utf-8"
            )
        ]
    )


def main():
    args = parse_arguments()
    setup_logging()

    log.info("Запуск парсера")

    con = None

    try:
        con = connect(DATABASE_URL)

        if not args.report_only:
            log.info("Начинаем сбор книг")

            books = collect(args.limit)

            if not books:
                raise RuntimeError(
                    "Ничего не собрано. Проверьте parser.log"
                )

            save(con, books)

            if args.limit is None and len(books) != 1000:
                log.warning(
                    "Ожидалось 1000 книг, собрано %d",
                    len(books)
                )

        log.info("Формируем отчёты")

        export(
            con,
            {
                "min": args.min_price,
                "max": args.max_price
            },
            args.out
        )

        log.info("Работа завершена успешно")

    except KeyboardInterrupt:
        log.warning("Работа прервана пользователем")
        sys.exit(130)

    except Exception:
        log.exception("Критическая ошибка при выполнении программы")
        sys.exit(1)

    finally:
        if con is not None:
            con.close()
            log.info("Соединение с PostgreSQL закрыто")


if __name__ == "__main__":
    main()

