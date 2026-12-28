BEGIN;

-- Проверяем данные заранее: миграция не удаляет и не исправляет строки автоматически.
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM price_history WHERE upc IS NULL OR price IS NULL) THEN
        RAISE EXCEPTION 'Migration stopped: price_history contains NULL upc/price values';
    END IF;
    IF EXISTS (
        SELECT 1 FROM price_history ph
        LEFT JOIN books b ON b.upc = ph.upc
        WHERE b.upc IS NULL
    ) THEN
        RAISE EXCEPTION 'Migration stopped: price_history contains orphaned book references';
    END IF;
    IF EXISTS (SELECT 1 FROM books WHERE price < 0) THEN
        RAISE EXCEPTION 'Migration stopped: books contains negative prices';
    END IF;
    IF EXISTS (SELECT 1 FROM price_history WHERE price < 0) THEN
        RAISE EXCEPTION 'Migration stopped: price_history contains negative prices';
    END IF;
END $$;

ALTER TABLE books
    ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT now();

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'books'::regclass
          AND conname = 'books_price_nonnegative'
    ) THEN
        ALTER TABLE books
            ADD CONSTRAINT books_price_nonnegative CHECK (price >= 0);
    END IF;
END $$;

ALTER TABLE price_history
    ALTER COLUMN upc SET NOT NULL,
    ALTER COLUMN price SET NOT NULL;

ALTER TABLE price_history
    ADD COLUMN IF NOT EXISTS id BIGSERIAL;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'price_history'::regclass
          AND contype = 'p'
    ) THEN
        ALTER TABLE price_history
            ADD CONSTRAINT price_history_pkey PRIMARY KEY (id);
    END IF;
END $$;

ALTER TABLE price_history
    DROP CONSTRAINT IF EXISTS price_history_upc_fkey;

ALTER TABLE price_history
    ADD CONSTRAINT price_history_upc_fkey
    FOREIGN KEY (upc) REFERENCES books(upc) ON DELETE CASCADE;

COMMIT;
