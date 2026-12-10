DROP TABLE IF EXISTS transfers;
DROP TABLE IF EXISTS recipients;
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name   VARCHAR(120) NOT NULL,
    email       VARCHAR(254) NOT NULL,
    phone       VARCHAR(20),
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),

    CONSTRAINT customers_full_name_not_blank CHECK (btrim(full_name) <> ''),
    CONSTRAINT customers_email_format        CHECK (email ~* '^[^@\s]+@[^@\s]+\.[^@\s]+$')
);

CREATE UNIQUE INDEX customers_email_unique ON customers (lower(email));

CREATE TABLE recipients (
    id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id  BIGINT       NOT NULL REFERENCES customers (id) ON DELETE RESTRICT,
    full_name    VARCHAR(120) NOT NULL,
    phone        VARCHAR(20),
    country_code CHAR(2)      NOT NULL DEFAULT 'ZW',
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT now(),

    CONSTRAINT recipients_full_name_not_blank CHECK (btrim(full_name) <> ''),
    CONSTRAINT recipients_country_code_format CHECK (country_code ~ '^[A-Z]{2}$'),
    CONSTRAINT recipients_id_customer_unique  UNIQUE (id, customer_id)
);

CREATE INDEX recipients_customer_id_idx ON recipients (customer_id);

CREATE TABLE transfers (
    id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id  BIGINT        NOT NULL REFERENCES customers (id) ON DELETE RESTRICT,
    recipient_id BIGINT        NOT NULL,
    amount       NUMERIC(12,2) NOT NULL,
    fee          NUMERIC(12,2) NOT NULL,
    total        NUMERIC(12,2) NOT NULL,
    currency     CHAR(3)       NOT NULL DEFAULT 'USD',
    status       VARCHAR(10)   NOT NULL DEFAULT 'PENDING',
    created_at   TIMESTAMPTZ   NOT NULL DEFAULT now(),
    updated_at   TIMESTAMPTZ   NOT NULL DEFAULT now(),

    CONSTRAINT transfers_recipient_belongs_to_customer
        FOREIGN KEY (recipient_id, customer_id)
        REFERENCES recipients (id, customer_id) ON DELETE RESTRICT,
    CONSTRAINT transfers_status_valid
        CHECK (status IN ('PENDING', 'PAID', 'FAILED', 'CANCELLED')),
    CONSTRAINT transfers_amount_range
        CHECK (amount BETWEEN 10.00 AND 1000.00),
    CONSTRAINT transfers_fee_non_negative
        CHECK (fee >= 0),
    CONSTRAINT transfers_total_is_amount_plus_fee
        CHECK (total = amount + fee),
    CONSTRAINT transfers_currency_usd
        CHECK (currency = 'USD'),
    CONSTRAINT transfers_updated_after_created
        CHECK (updated_at >= created_at)
);

CREATE INDEX transfers_customer_created_idx ON transfers (customer_id, created_at DESC);
CREATE INDEX transfers_pending_created_idx  ON transfers (created_at) WHERE status = 'PENDING';
CREATE INDEX transfers_recipient_id_idx     ON transfers (recipient_id);
