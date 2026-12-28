# Books Scraper — Python Web Scraping Project

A Python web scraper for collecting book catalog data from [books.toscrape.com](https://books.toscrape.com/).

The project collects product information, stores it in PostgreSQL, tracks price changes, and generates CSV and Excel reports.

## Features

- Scraping book catalogs using Requests and BeautifulSoup.
- Multithreaded product page processing with ThreadPoolExecutor.
- HTTP retries and timeout handling.
- Extraction of product information:
  - UPC
  - Title
  - Price
  - Availability
  - Rating
  - Category
  - Product URL
  - Image URL
  - Description
- PostgreSQL database integration.
- Duplicate detection using UPC.
- Automatic database and table initialization.
- Price history tracking.
- CSV and Excel report generation.
- Excel formatting and automatic column sizing.
- Filtering reports by minimum and maximum price.
- Logging and command-line argument validation.

## Technologies

- Python
- Requests
- BeautifulSoup4
- PostgreSQL
- psycopg2
- SQL
- Pandas-compatible CSV data
- OpenPyXL
- ThreadPoolExecutor

## Project Structure

```text
books_project/
│
├── main.py
├── config.py
├── requirements.txt
├── README.md
│
├── scraper/
│   ├── __init__.py
│   ├── client.py
│   └── books.py
│
├── database/
│   ├── schema.sql
│   ├── migration_v2.sql
│   └── db.py
│
├── reports/
│   └── export.py
│
├── data/
└── parser.log
```

## Installation

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd books_project
```

### 2. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 3. Configure PostgreSQL

Install PostgreSQL and make sure its service is running.

The project uses the following default connection string:

```text
postgresql://postgres:postgres@localhost:5432/books
```

Set your actual PostgreSQL password in PowerShell:

```powershell
$env:DATABASE_URL="postgresql://postgres:YOUR_PASSWORD@localhost:5432/books"
```

If your password contains special characters, URL-encode them.

The application initializes the database schema when connecting. The PostgreSQL user must have sufficient permissions to create the database if it does not exist.

## Usage

### Scrape 20 books

```bash
python main.py --limit 20
```

### Scrape the entire catalog

```bash
python main.py
```

### Generate reports without scraping

```bash
python main.py --report-only
```

### Filter books by price

```bash
python main.py --report-only --min-price 20 --max-price 40
```

### Save reports to a custom directory

```bash
python main.py --report-only --out reports_output
```

## Database

The project uses three main tables:

| Table | Description |
|---|---|
| books | Product information |
| categories | Book categories |
| price_history | Historical price records |

Book records are identified by UPC.

Price history is updated when a new price differs from the latest recorded price.

## Output

Generated reports are saved in the `data/` directory by default.

- CSV file — collected book data.
- Excel file — books, categories, ratings and summary statistics.

The application also writes execution logs to `parser.log`.

## Example

A typical full catalog run collects up to 1,000 books and stores the results in PostgreSQL.

The generated Excel report contains four worksheets:

1. Books
2. Categories
3. Ratings
4. Summary

## Author

Python Web Scraping Portfolio Project

**Skills demonstrated:** Web Scraping, Python, PostgreSQL, SQL, Data Processing, Automation, CSV/Excel Reporting.
