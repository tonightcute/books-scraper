# Books Scraper

[![Security checks](https://github.com/tonightcute/books-scraper/actions/workflows/security.yml/badge.svg?branch=main)](https://github.com/tonightcute/books-scraper/actions/workflows/security.yml)
[English](README.md) · [Русский](README.ru.md)

A Python scraper that collects book listings from the public practice website [Books to Scrape](https://books.toscrape.com/), stores structured records in PostgreSQL, tracks price changes, and exports analysis-ready CSV and Excel reports.

> **Portfolio project:** demonstrates an end-to-end web data extraction workflow. Books to Scrape is a demo website, not a production e-commerce source.

## What it demonstrates

- **Web scraping:** Requests, BeautifulSoup, pagination, product detail pages, and concurrent collection.
- **Data handling:** parsing prices as `Decimal`, extracting product attributes, and deduplicating records by UPC.
- **PostgreSQL:** relational tables, parameterized queries, category mapping, and UPSERT-based updates.
- **Price tracking:** a new history record is written only when a book's price differs from its latest recorded price.
- **Data delivery:** timestamped CSV and multi-sheet Excel reports.
- **Reliability and security:** request timeouts, retries, response-size limits, HTTPS host allowlisting, redirect rejection, and spreadsheet formula-injection mitigation.
- **Automation:** GitHub Actions runs dependency auditing, Python compilation, and regression tests.

## Data collected

Each book record contains:

| Field | Description |
|---|---|
| `upc` | Product identifier |
| `title` | Book title |
| `price` | Price, stored as a decimal value |
| `availability` | Availability text from the product page |
| `rating` | Star rating (1–5) |
| `category` | Product category |
| `product_url` | Product page URL |
| `image_url` | Product image URL |
| `description` | Product description, when available |

The PostgreSQL database contains three tables: `books`, `categories`, and `price_history`.

## Reports

The application creates timestamped files in the `data/` directory:

- **CSV:** semicolon-delimited, UTF-8 with BOM, suitable for Excel and further processing.
- **Excel:** a workbook with four sheets:
  - `Книги` — book-level records;
  - `Категории` — number of books and average price per category;
  - `Рейтинги` — counts and percentage distribution by rating;
  - `Итого` — total number of books in the filtered report.

Generated reports and logs are intentionally excluded from Git. To create your own real output files, follow the run instructions below. Do not commit database credentials, database backups, or private data.

## Tech stack

- Python 3.10+
- Requests
- BeautifulSoup 4
- PostgreSQL
- psycopg2
- pandas-free CSV export and openpyxl for Excel
- unittest
- GitHub Actions and pip-audit

## Project structure

```text
books-scraper/
├── database/
│   ├── db.py
│   ├── schema.sql
│   └── migration_v2.sql
├── reports/
│   └── export.py
├── scraper/
│   ├── books.py
│   └── client.py
├── tests/
│   └── test_security.py
├── .github/workflows/
│   └── security.yml
├── config.py
├── main.py
└── requirements.txt
```

## Setup (Windows PowerShell)

### 1. Clone the repository

```powershell
git clone https://github.com/tonightcute/books-scraper.git
cd books-scraper
```

### 2. Create a virtual environment and install dependencies

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 3. Create a PostgreSQL database

Install and start PostgreSQL, then create an empty database named `books` using pgAdmin or your preferred PostgreSQL administration tool. The application creates its tables and index inside that existing database; it does not create or drop databases.

### 4. Set the database connection

In the same PowerShell window:

```powershell
$env:DATABASE_URL="postgresql://postgres:YOUR_PASSWORD@localhost:5432/books"
```

Replace `YOUR_PASSWORD` locally. Never commit credentials or paste them into issues, screenshots, or chat. URL-encode special characters in the password.

## Run

Collect up to 20 books:

```powershell
python main.py --limit 20
```

Collect the full catalogue:

```powershell
python main.py
```

Generate reports from records already stored in PostgreSQL, without making scraping requests:

```powershell
python main.py --report-only
```

Filter the report by price and choose an output directory:

```powershell
python main.py --report-only --min-price 20 --max-price 40 --out reports_output
```

See all command-line options:

```powershell
python main.py --help
```

The `DATABASE_URL` environment variable must be set before running the application, including `--help`.

## Tests and automated checks

Run the test suite locally:

```powershell
python -m unittest discover -s tests -v
python -m compileall -q .
```

GitHub Actions runs the same test and compilation checks, plus `pip-audit` for known dependency vulnerabilities. These checks are useful safeguards; they are not a penetration test or a guarantee of absolute security.

## Database safety

- Connects only to a database that already exists.
- Does not truncate or delete existing book records during normal runs.
- Uses parameterized SQL statements.
- Uses a transaction when saving a batch.
- The migration in `database/migration_v2.sql` is for legacy schemas only. Back up the database and review the migration before applying it; do not run it on a current database without checking its schema first.

## Scope and limitations

- The scraper is tailored to the HTML structure of Books to Scrape and may need adaptation for other websites.
- Only the explicitly allowlisted HTTPS host is requested; redirects are rejected.
- The project is a portfolio demonstration, not a hosted scraping service or a promise to bypass CAPTCHAs, logins, paywalls, or anti-bot controls.
- Always check a target website's terms, robots policy, and applicable law before collecting data.

## Русская версия

See [README на русском](README.ru.md).
