import csv
import logging
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

from config import FIELDS
from database.db import query

log = logging.getLogger("parser")

# Общее условие фильтра по цене
FILTER = """
FROM books b LEFT JOIN categories c ON c.id = b.category_id
WHERE (%(min)s IS NULL OR b.price >= %(min)s)
  AND (%(max)s IS NULL OR b.price <= %(max)s)
"""


def export(con, params, out):
    rows = query(
        con,
        """SELECT b.upc, b.title, b.price, b.availability, b.rating,
        c.name, b.product_url, b.image_url, b.description """ + FILTER +
        " ORDER BY c.name, b.title",
        params
    )

    averages = query(
        con,
        "SELECT c.name, COUNT(*), ROUND(AVG(b.price), 2) " + FILTER +
        " GROUP BY c.name ORDER BY c.name",
        params
    )

    ratings = query(
        con,
        """SELECT b.rating, COUNT(*),
        ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) """ + FILTER +
        " GROUP BY b.rating ORDER BY b.rating",
        params
    )

    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    # CSV
    csv_path = out / f"books_{stamp}.csv"

    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(FIELDS)
        writer.writerows(rows)

    # Excel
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
            sheet.append(list(row))

        # Оформление заголовков
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(
                fill_type="solid",
                fgColor="366092"
            )
            cell.alignment = Alignment(
                horizontal="center",
                vertical="center"
            )

        # Автоматическая ширина столбцов
        for column in sheet.columns:
            max_length = max(
                len(str(cell.value or ""))
                for cell in column
            )

            sheet.column_dimensions[
                column[0].column_letter
            ].width = min(max_length + 2, 50)

        # Формат цен
        if name == "Книги":
            for cell in sheet["C"][1:]:
                cell.number_format = '£0.00'

        elif name == "Категории":
            for cell in sheet["C"][1:]:
                cell.number_format = '£0.00'

        # Закрепление заголовков
        sheet.freeze_panes = "A2"

        # Фильтры
        sheet.auto_filter.ref = sheet.dimensions

    xlsx_path = out / f"books_{stamp}.xlsx"
    wb.save(xlsx_path)

    log.info("Книг в отчёте: %d", len(rows))

    for rating, count, share in ratings:
        log.info(
            "Рейтинг %s: %d (%s%%)",
            rating,
            count,
            share
        )

    log.info("CSV сохранён: %s", csv_path.resolve())
    log.info("Excel сохранён: %s", xlsx_path.resolve())



