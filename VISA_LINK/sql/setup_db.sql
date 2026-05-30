-- Ejecutar con un usuario administrador de PostgreSQL (por ejemplo postgres)
-- psql -U postgres -f sql/setup_db.sql

DO
$$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'n8n_user') THEN
        CREATE ROLE n8n_user WITH LOGIN PASSWORD 'n8n1234';
    END IF;
END
$$;

CREATE DATABASE visalink_payments OWNER n8n_user;

\connect visalink_payments

CREATE TABLE IF NOT EXISTS payments (
    id SERIAL PRIMARY KEY,
    transaction_id UUID UNIQUE NOT NULL,
    amount NUMERIC(10, 2) NOT NULL CHECK (amount > 0),
    currency VARCHAR(3) NOT NULL DEFAULT 'USD',
    payer_email VARCHAR(120) NOT NULL,
    cardholder_name VARCHAR(120) NOT NULL,
    card_last4 CHAR(4) NOT NULL,
    card_brand VARCHAR(20) NOT NULL,
    exp_month CHAR(2) NOT NULL,
    exp_year CHAR(2) NOT NULL,
    status VARCHAR(20) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
