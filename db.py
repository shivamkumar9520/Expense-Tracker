"""All database and CSV logic."""
import sqlite3
from contextlib import closing

import pandas as pd

DB = "expenses.db"
CATEGORIES = ["Food", "Travel", "Bills", "Shopping", "Other"]
COLUMNS = ["date", "category", "amount", "note"]


def query(sql, params=()):
    with closing(sqlite3.connect(DB)) as con, con:
        return con.execute(sql, params).fetchall()


def init_db():
    query("CREATE TABLE IF NOT EXISTS expenses ("
          "id INTEGER PRIMARY KEY, date TEXT, category TEXT, amount REAL, note TEXT)")
    query("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value REAL)")


def add(day, category, amount, note):
    query("INSERT INTO expenses (date, category, amount, note) VALUES (?, ?, ?, ?)",
          (day, category, amount, note))


def update(expense_id, day, category, amount, note):
    query("UPDATE expenses SET date=?, category=?, amount=?, note=? WHERE id=?",
          (day, category, amount, note, expense_id))


def delete(expense_id):
    query("DELETE FROM expenses WHERE id=?", (expense_id,))


def load():
    with closing(sqlite3.connect(DB)) as con:
        return pd.read_sql("SELECT * FROM expenses ORDER BY date DESC, id DESC", con)


def get_budget():
    rows = query("SELECT value FROM settings WHERE key='budget'")
    return rows[0][0] if rows else 0.0


def set_budget(value):
    query("INSERT OR REPLACE INTO settings VALUES ('budget', ?)", (value,))


def import_csv(file):
    """Check every row first, then add them all. Returns the number added."""
    data = pd.read_csv(file)
    missing = [c for c in COLUMNS if c not in data.columns]
    if missing:
        raise ValueError(f"missing columns: {', '.join(missing)}")
    data = data[COLUMNS].copy()
    data["date"] = pd.to_datetime(data["date"], format="%Y-%m-%d").dt.strftime("%Y-%m-%d")
    data["amount"] = pd.to_numeric(data["amount"])
    data["note"] = data["note"].fillna("")
    if data["date"].isna().any() or not (data["amount"] > 0).all():
        raise ValueError("every row needs a date and an amount above 0")
    if not data["category"].isin(CATEGORIES).all():
        raise ValueError(f"category must be one of: {', '.join(CATEGORIES)}")
    with closing(sqlite3.connect(DB)) as con, con:
        con.executemany(
            "INSERT INTO expenses (date, category, amount, note) VALUES (?, ?, ?, ?)",
            data.values.tolist())
    return len(data)
