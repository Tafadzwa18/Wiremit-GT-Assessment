
CREATE TABLE customers (
    id          INTEGER PRIMARY KEY,
    full_name   TEXT NOT NULL CHECK (trim(full_name) <> ''),
    email       TEXT NOT NULL UNIQUE COLLATE NOCASE,
    phone       TEXT,
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE recipients (
    id           INTEGER PRIMARY KEY,
    customer_id  INTEGER NOT NULL REFERENCES customers (id) ON DELETE RESTRICT,
    full_name    TEXT NOT NULL CHECK (trim(full_name) <> ''),
    phone        TEXT,
    country_code TEXT NOT NULL DEFAULT 'ZW',
    created_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (id, customer_id)
);

CREATE TABLE transfers (
    id           INTEGER PRIMARY KEY,
    customer_id  INTEGER NOT NULL REFERENCES customers (id) ON DELETE RESTRICT,
    recipient_id INTEGER NOT NULL,
    amount       NUMERIC NOT NULL CHECK (amount BETWEEN 10 AND 1000),
    fee          NUMERIC NOT NULL CHECK (fee >= 0),
    total        NUMERIC NOT NULL CHECK (round(total, 2) = round(amount + fee, 2)),
    currency     TEXT NOT NULL DEFAULT 'USD' CHECK (currency = 'USD'),
    status       TEXT NOT NULL DEFAULT 'PENDING'
                 CHECK (status IN ('PENDING', 'PAID', 'FAILED', 'CANCELLED')),
    created_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (recipient_id, customer_id) REFERENCES recipients (id, customer_id)
);
