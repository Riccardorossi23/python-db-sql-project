# 📊 SQL + Python Sales Analysis Project

![CI](https://github.com/Riccardorossi23/python-db-sql-project/actions/workflows/ci.yml/badge.svg)

## 🧠 Description
This project simulates a small e-commerce database and performs data analysis using SQL and Python.

## 🛠️ Tech Stack
- PostgreSQL
- Python
- Pandas
- Psycopg2

## 📁 Structure
- SQL scripts for database creation and queries
- Python script for analysis

## 📊 Features
- Customer analysis
- Sales analysis
- Product performance
- Ranking customers

## 🚀 How to run
1. Create PostgreSQL database: sales_analysis
2. Run SQL scripts
3. Install dependencies:
   pip install -r requirements.txt
4. Run:
   python main.py
or
URL: https://python-db-sql-project.onrender.com

## 🔌 JSON API
- `GET /api/report`: all analyses in one JSON (`{ slug: { title, rows } }`)
- `GET /api/report/<slug>`: a single analysis. Available slugs: `users-by-country`, `total-sales`, `spend-per-user`, `top-products`, `top-customer`, `monthly-sales`, `repeat-customers`, `customer-ranking`
- `GET /health`: health check

## ✅ Tests and CI
Every push runs GitHub Actions: it starts a real PostgreSQL database and checks the dashboard and the API against the sample data (`pytest`).
Run locally with a Postgres database:
```
set DATABASE_URL=postgresql://postgres:postgres@localhost:5432/sales_test
pip install -r requirements.txt pytest
pytest -v
```

## 👨‍💻 Author
Dott. Rossi Riccardo
