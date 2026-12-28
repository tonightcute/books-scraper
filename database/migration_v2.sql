
BEGIN;

-- Добавляем дату создания книги.
ALTER TABLE books
ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT now();

-- Добавляем ограничения для цены книги.
ALTER TABLE books
ADD CONSTRAINT books_price_nonnegative
CHECK (price >= 0);

-- Добавляем ограничения для истории цен.
ALTER TABLE price_history
ALTER COLUMN upc SET NOT NULL;

ALTER TABLE price_history
ALTER COLUMN price SET NOT NULL;

ALTER TABLE price_history
ADD COLUMN IF NOT EXISTS id BIGSERIAL;

-- Делаем id первичным ключом.
ALTER TABLE price_history
ADD CONSTRAINT price_history_pkey PRIMARY KEY (id);

-- Обновляем внешний ключ.
ALTER TABLE price_history
DROP CONSTRAINT price_history_upc_fkey;

ALTER TABLE price_history
ADD CONSTRAINT price_history_upc_fkey
FOREIGN KEY (upc) REFERENCES books(upc) ON DELETE CASCADE;

COMMIT;
