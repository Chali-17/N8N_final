import os
import uuid
from decimal import Decimal, InvalidOperation

import psycopg2
from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, url_for
from psycopg2.extras import RealDictCursor


load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-change-me")


DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "visalink_payments"),
    "user": os.getenv("DB_USER", "n8n_user"),
    "password": os.getenv("DB_PASSWORD", "n8n1234"),
}


def get_db_connection():
    return psycopg2.connect(**DB_CONFIG)


def init_db():
    query = """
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
    """

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query)
        conn.commit()


def detect_card_brand(card_number: str) -> str:
    if card_number.startswith("4"):
        return "VISA"
    if card_number.startswith(("51", "52", "53", "54", "55")):
        return "Mastercard"
    if card_number.startswith(("34", "37")):
        return "American Express"
    return "Desconocida"


def parse_amount(raw_value: str) -> Decimal | None:
    try:
        amount = Decimal(raw_value)
    except (InvalidOperation, TypeError):
        return None

    if amount <= 0:
        return None
    return amount.quantize(Decimal("0.01"))


@app.route("/", methods=["GET"])
def index():
    payments = []
    try:
        with get_db_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    """
                    SELECT transaction_id, amount, currency, payer_email, card_brand,
                           card_last4, status, created_at
                    FROM payments
                    ORDER BY created_at DESC
                    LIMIT 10;
                    """
                )
                payments = cur.fetchall()
    except psycopg2.Error:
        app.logger.exception("Error al consultar pagos")
        flash("No se pudo consultar la base de datos. Revisa que PostgreSQL este corriendo.", "error")

    return render_template("index.html", payments=payments)


@app.route("/pay", methods=["POST"])
def pay():
    payer_email = request.form.get("payer_email", "").strip()
    cardholder_name = request.form.get("cardholder_name", "").strip()
    card_number = "".join(ch for ch in request.form.get("card_number", "") if ch.isdigit())
    exp_month = request.form.get("exp_month", "").strip()
    exp_year = request.form.get("exp_year", "").strip()
    amount = parse_amount(request.form.get("amount", ""))

    if not payer_email or "@" not in payer_email:
        flash("Ingresa un correo valido.", "error")
        return redirect(url_for("index"))

    if not cardholder_name:
        flash("Ingresa el nombre del titular.", "error")
        return redirect(url_for("index"))

    if len(card_number) < 13 or len(card_number) > 19:
        flash("Numero de tarjeta invalido.", "error")
        return redirect(url_for("index"))

    if len(exp_month) != 2 or not exp_month.isdigit() or not (1 <= int(exp_month) <= 12):
        flash("Mes de expiracion invalido.", "error")
        return redirect(url_for("index"))

    if len(exp_year) != 2 or not exp_year.isdigit():
        flash("Ano de expiracion invalido.", "error")
        return redirect(url_for("index"))

    if amount is None:
        flash("Monto invalido.", "error")
        return redirect(url_for("index"))

    transaction_id = uuid.uuid4()
    card_brand = detect_card_brand(card_number)
    card_last4 = card_number[-4:]

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO payments (
                        transaction_id,
                        amount,
                        currency,
                        payer_email,
                        cardholder_name,
                        card_last4,
                        card_brand,
                        exp_month,
                        exp_year,
                        status
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
                    """,
                    (
                        str(transaction_id),
                        amount,
                        "USD",
                        payer_email,
                        cardholder_name,
                        card_last4,
                        card_brand,
                        exp_month,
                        exp_year,
                        "approved",
                    ),
                )
            conn.commit()
    except psycopg2.Error:
        app.logger.exception("Error al registrar pago")
        flash("No se pudo registrar el pago en la base de datos.", "error")
        return redirect(url_for("index"))

    flash(f"Pago aprobado. ID de transaccion: {transaction_id}", "success")
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    port = int(os.getenv("APP_PORT", "8000"))
    app.run(host="0.0.0.0", port=port, debug=os.getenv("FLASK_DEBUG", "0") == "1")
