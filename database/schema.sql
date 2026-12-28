CREATE TABLE IF NOT EXISTS categories (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS books (
    upc TEXT PRIMARY KEY,
    title TEXT,
    price NUMERIC(10,2),
    availability TEXT,
    rating SMALLINT CHECK (rating BETWEEN 1 AND 5),
    category_id INTEGER REFERENCES categories(id),
    product_url TEXT NOT NULL,
    image_url TEXT,
    description TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS price_history (
    upc TEXT REFERENCES books(upc),
    price NUMERIC(10,2),
    collected_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS price_history_upc_date
    ON price_history (upc, collected_at DESC);

-- Убирает повторы из прошлых запусков: цена та же, что в предыдущей записи
DELETE FROM price_history WHERE ctid IN (
    SELECT row_id FROM (
        SELECT ctid AS row_id, price,
               LAG(price) OVER w AS previous,
               ROW_NUMBER() OVER w AS number
        FROM price_history
        WINDOW w AS (PARTITION BY upc ORDER BY collected_at)
    ) AS h
    WHERE number > 1 AND price IS NOT DISTINCT FROM previous
);
