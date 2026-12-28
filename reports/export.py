import csv
import logging
import re
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from config import FIELDS
from database.db import query

log = logging.getLogger("parser")

FILTER = """
FROM books b LEFT JOIN categories c ON c.id = b.category_id
WHERE (%(min)s IS NULL OR b.price >= %(min)s)
  AND (%(max)s IS NULL OR b.price <= %(max)s)
"""

FORMULA_PREFIX = re.compile(r"^[\s\x00-\x1f]*[=+@-]")


def safe_spreadsheet_value(value):
    """Не позволяет недоверенному тексту стать формулой в Excel/CSV."""
    if isinstance(value, str) and FORMULA_PREFIX.match(value):
        return "'" + value
    return value


def safe_row(row):
    return [safe_spreadsheet_value(value) for value in row]


def export(con, params, out):
    rows = query(
        con,
        """SELECT b.upc, b.title, b.price, b.availability, b.rating,
        c.name, b.product_url, b.image_url, b.description """ + FILTER +
        " ORDER BY c.name, b.title",
        params,
    )
    averages = query(
        con,
        "SELECT c.name, COUNT(*), ROUND(AVG(b.price), 2) " + FILTER +
        " GROUP BY c.name ORDER BY c.name",
        params,
    )
    ratings = query(
        con,
        """SELECT b.rating, COUNT(*),
        ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) """ + FILTER +
        " GROUP BY b.rating ORDER BY b.rating",
        params,
    )

    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    csv_path = out / f"books_{stamp}.csv"
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file, delimiter=";")
        writer.writerow(FIELDS)
        writer.writerows(safe_row(row) for row in rows)

    wb = Workbook()
    wb.remove(wb.active)
    sheets = [
        ("Книги", FIELDS, rows),
        ("Категории", ["Категория", "Книг", "Средняя цена, £"], averages),
        ("Рейтинги", ["Рейтинг", "Книг", "Доля, %"], ratings),
        ("Итого", ["Показатель", "Значение"], [("Всего книг", len(rows))]),
    ]

    for name, header, data in sheets:
        sheet = wb.create_sheet(name)
        sheet.append(header)
        for row in data:
            sheet.append(safe_row(row))

        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(fill_type="solid", fgColor="366092")
            cell.alignment = Alignment(horizontal="center", vertical="center")

        for column in sheet.columns:
            max_length = max(len(str(cell.value or "")) for cell in column)
            sheet.column_dimensions[column[0].column_letter].width = min(
                max_length + 2, 50
            )

        if name == "Книги":
            for cell in sheet["C"][1:]:
                cell.number_format = "£0.00"
        elif name == "Категории":
            for cell in sheet["C"][1:]:
                cell.number_format = "£0.00"

        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions

    xlsx_path = out / f"books_{stamp}.xlsx"
    wb.save(xlsx_path)

    log.info("Книг в отчёте: %d", len(rows))
    for rating, count, share in ratings:
        log.info("Рейтинг %s: %d (%s%%)", rating, count, share)
    log.info("CSV сохранён: %s", csv_path.resolve())
    log.info("Excel сохранён: %s", xlsx_path.resolve())
