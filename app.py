"""
app.py
------------------------------------------------------------
Dashboard web per il progetto "SQL + Python Sales Analysis".

Espone via Flask le stesse query che main.py stampava a
terminale, mostrandole come tabelle HTML in una pagina unica —
così chi visita il link vede subito i risultati, senza dover
installare nulla né lanciare comandi.

Alla partenza crea le tabelle e inserisce i dati di esempio se
non esistono già (idempotente: si può riavviare quante volte si
vuole senza duplicare nulla).

Variabili d'ambiente attese:
  DATABASE_URL   stringa di connessione Postgres completa
                 (es. postgres://user:pass@host:5432/dbname)
                 Railway la fornisce già pronta quando aggiungi
                 il plugin Postgres.
------------------------------------------------------------
"""
import json
import os

import pandas as pd
import psycopg2
from flask import Flask, abort, jsonify

app = Flask(__name__)

DATABASE_URL = os.environ.get("DATABASE_URL")

QUERIES = [
    ("users-by-country", "Utenti per paese", """
        SELECT country, COUNT(*) AS total_users
        FROM users
        GROUP BY country
        ORDER BY total_users DESC;
    """),
    ("total-sales", "Vendite totali", """
        SELECT SUM(total_amount) AS total_sales
        FROM orders;
    """),
    ("spend-per-user", "Spesa per utente", """
        SELECT u.name, SUM(o.total_amount) AS total_spent
        FROM users u
        JOIN orders o ON u.user_id = o.user_id
        GROUP BY u.name
        ORDER BY total_spent DESC;
    """),
    ("top-products", "Prodotti più venduti", """
        SELECT p.product_name, SUM(oi.quantity) AS total_sold
        FROM order_items oi
        JOIN products p ON oi.product_id = p.product_id
        GROUP BY p.product_name
        ORDER BY total_sold DESC;
    """),
    ("top-customer", "Top cliente", """
        SELECT u.name, SUM(o.total_amount) AS total_spent
        FROM users u
        JOIN orders o ON u.user_id = o.user_id
        GROUP BY u.name
        ORDER BY total_spent DESC
        LIMIT 1;
    """),
    ("monthly-sales", "Vendite mensili", """
        SELECT DATE_TRUNC('month', order_date) AS month,
               SUM(total_amount) AS revenue
        FROM orders
        GROUP BY month
        ORDER BY month;
    """),
    ("repeat-customers", "Clienti ricorrenti (più di 1 ordine)", """
        SELECT user_id, COUNT(order_id) AS num_orders
        FROM orders
        GROUP BY user_id
        HAVING COUNT(order_id) > 1;
    """),
    ("customer-ranking", "Ranking clienti per spesa", """
        SELECT u.name,
               SUM(o.total_amount) AS total_spent,
               RANK() OVER (ORDER BY SUM(o.total_amount) DESC) AS ranking
        FROM users u
        JOIN orders o ON u.user_id = o.user_id
        GROUP BY u.name;
    """),
]


def get_connection():
    return psycopg2.connect(DATABASE_URL)


def ensure_schema_and_data():
    """Crea le tabelle e inserisce i dati demo, solo se non esistono già."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT to_regclass('public.users');")
    already_exists = cur.fetchone()[0] is not None

    if not already_exists:
        with open(os.path.join(os.path.dirname(__file__), "sql", "create_tables.sql"), encoding="utf-8") as f:
            cur.execute(f.read())
        with open(os.path.join(os.path.dirname(__file__), "sql", "insert_data.sql"), encoding="utf-8") as f:
            cur.execute(f.read())
        conn.commit()

    cur.close()
    conn.close()


PAGE_TEMPLATE = """
<!DOCTYPE html>
<html lang="it">
<head>
<meta charset="UTF-8">
<title>SQL + Python Sales Analysis</title>
<style>
  body {{ font-family: -apple-system, Segoe UI, Arial, sans-serif; background:#0f172a; color:#e2e8f0; margin:0; padding:2rem; }}
  h1 {{ font-size: 1.6rem; margin-bottom:0.2rem; }}
  p.subtitle {{ color:#94a3b8; margin-top:0; margin-bottom:2rem; }}
  .card {{ background:#1e293b; border-radius:10px; padding:1.2rem 1.5rem; margin-bottom:1.5rem; box-shadow:0 2px 8px rgba(0,0,0,0.3); }}
  .card h2 {{ font-size:1rem; text-transform:uppercase; letter-spacing:0.04em; color:#38bdf8; margin-top:0; }}
  table {{ border-collapse: collapse; width:100%; }}
  th, td {{ text-align:left; padding:0.4rem 0.8rem; border-bottom:1px solid #334155; font-size:0.9rem; }}
  th {{ color:#94a3b8; font-weight:600; }}
  footer {{ color:#64748b; font-size:0.8rem; margin-top:2rem; }}
</style>
</head>
<body>
  <h1>📊 SQL + Python Sales Analysis</h1>
  <p class="subtitle">Dashboard generata dal vivo dalle query eseguite su PostgreSQL — nessun dato è statico.</p>
  {cards}
  <footer>Progetto di Rossi Riccardo — sorgente delle query in sql/ · vedi il repository su GitHub.</footer>
</body>
</html>
"""

CARD_TEMPLATE = """
<div class="card">
  <h2>{title}</h2>
  {table}
</div>
"""


@app.route("/")
def dashboard():
    ensure_schema_and_data()
    conn = get_connection()

    cards_html = []
    for _slug, title, sql_query in QUERIES:
        df = pd.read_sql(sql_query, conn)
        table_html = df.to_html(index=False, border=0, na_rep="-")
        cards_html.append(CARD_TEMPLATE.format(title=title, table=table_html))

    conn.close()
    return PAGE_TEMPLATE.format(cards="\n".join(cards_html))


def query_to_records(conn, sql_query):
    """Esegue una query e restituisce le righe come lista di dizionari
    pronti per il JSON (date in formato ISO, numeri come float/int)."""
    df = pd.read_sql(sql_query, conn)
    return json.loads(df.to_json(orient="records", date_format="iso"))


@app.route("/api/report")
def api_report():
    """Tutte le analisi in un unico JSON: { slug: {title, rows} }."""
    ensure_schema_and_data()
    conn = get_connection()
    try:
        return jsonify({
            slug: {"title": title, "rows": query_to_records(conn, sql_query)}
            for slug, title, sql_query in QUERIES
        })
    finally:
        conn.close()


@app.route("/api/report/<slug>")
def api_report_single(slug):
    """Una singola analisi, es. /api/report/top-products."""
    match = next((q for q in QUERIES if q[0] == slug), None)
    if match is None:
        abort(404, description=f"Analisi '{slug}' non trovata. Disponibili: {[q[0] for q in QUERIES]}")
    ensure_schema_and_data()
    conn = get_connection()
    try:
        return jsonify({"title": match[1], "rows": query_to_records(conn, match[2])})
    finally:
        conn.close()


@app.route("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
