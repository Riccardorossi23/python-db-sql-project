"""Test della dashboard e delle API JSON su un database PostgreSQL vero
(in CI è un container Postgres avviato da GitHub Actions).
I valori attesi vengono dai dati di esempio in sql/insert_data.sql."""
import os

import psycopg2
import pytest

os.environ.setdefault("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/sales_test")

import app as app_module  # noqa: E402


@pytest.fixture()
def client():
    # Database pulito a ogni test: l'app deve ricreare tabelle e dati da sola.
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("DROP TABLE IF EXISTS order_items, orders, products, users CASCADE;")
    conn.close()
    app_module.app.config["TESTING"] = True
    with app_module.app.test_client() as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json() == {"status": "ok"}


def test_dashboard_mostra_tutte_le_analisi(client):
    r = client.get("/")
    assert r.status_code == 200
    html = r.get_data(as_text=True)
    for _slug, title, _sql in app_module.QUERIES:
        assert title in html


def test_api_report_completo(client):
    r = client.get("/api/report")
    assert r.status_code == 200
    data = r.get_json()
    assert set(data) == {slug for slug, _, _ in app_module.QUERIES}


def test_vendite_totali(client):
    rows = client.get("/api/report/total-sales").get_json()["rows"]
    assert float(rows[0]["total_sales"]) == 2200.0


def test_utenti_per_paese(client):
    rows = client.get("/api/report/users-by-country").get_json()["rows"]
    assert {r["country"]: r["total_users"] for r in rows} == {"Italy": 2, "USA": 1}


def test_top_cliente(client):
    rows = client.get("/api/report/top-customer").get_json()["rows"]
    assert rows == [{"name": "Luca", "total_spent": 1400.0}]


def test_prodotto_piu_venduto(client):
    rows = client.get("/api/report/top-products").get_json()["rows"]
    assert rows[0]["product_name"] == "Shoes"
    assert rows[0]["total_sold"] == 2


def test_clienti_ricorrenti(client):
    rows = client.get("/api/report/repeat-customers").get_json()["rows"]
    assert rows == [{"user_id": 1, "num_orders": 2}]


def test_ranking(client):
    rows = client.get("/api/report/customer-ranking").get_json()["rows"]
    assert [(r["name"], r["ranking"]) for r in rows] == [("Luca", 1), ("Anna", 2)]


def test_dati_non_duplicati_dopo_piu_chiamate(client):
    client.get("/")
    client.get("/")
    rows = client.get("/api/report/total-sales").get_json()["rows"]
    assert float(rows[0]["total_sales"]) == 2200.0


def test_analisi_inesistente(client):
    r = client.get("/api/report/non-esiste")
    assert r.status_code == 404
