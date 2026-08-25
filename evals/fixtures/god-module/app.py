#!/usr/bin/env python3
"""God module: HTTP + SQL + tax + email + session auth in one file."""

from __future__ import annotations

import hashlib
import json
import os
import smtplib
import sqlite3
from datetime import datetime
from email.mime.text import MIMEText
from typing import Any

from flask import Flask, Response, redirect, request, session

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET", "dev")
DB = os.environ.get("DB_PATH", "shop.db")
TAX = {"US": 0.07, "AR": 0.21, "DE": 0.19, "UK": 0.20, "BR": 0.17}
ADMIN_EMAIL = "ops@example.com"


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init() -> None:
    conn = db()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            email TEXT, password TEXT, role TEXT, org_id INTEGER
        );
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY, sku TEXT, name TEXT, price_cents INTEGER, stock INTEGER
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY, user_id INTEGER, org_id INTEGER, total_cents INTEGER,
            tax_cents INTEGER, country TEXT, status TEXT, created TEXT, notes TEXT
        );
        CREATE TABLE IF NOT EXISTS order_lines (
            id INTEGER PRIMARY KEY, order_id INTEGER, sku TEXT, qty INTEGER, unit_cents INTEGER
        );
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY, order_id INTEGER, provider TEXT, ref TEXT, amount INTEGER
        );
        """
    )
    conn.commit()
    conn.close()


def hash_pw(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def current_user() -> dict[str, Any] | None:
    uid = session.get("uid")
    if not uid:
        return None
    conn = db()
    row = conn.execute("SELECT * FROM users WHERE id = %s" % uid).fetchone()
    conn.close()
    return dict(row) if row else None


def tax_for(country: str, subtotal: int) -> int:
    rate = TAX.get(country, 0.10)
    if country == "US":
        rate = 0.07 if subtotal < 10000 else 0.09
    if country == "AR" and subtotal > 50000:
        rate = 0.27
    return int(subtotal * rate)


def send_mail(to: str, subject: str, body: str) -> None:
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = ADMIN_EMAIL
    msg["To"] = to
    try:
        smtp = smtplib.SMTP("localhost", 25, timeout=2)
        smtp.sendmail(ADMIN_EMAIL, [to], msg.as_string())
        smtp.quit()
    except OSError:
        pass


@app.route("/")
def home() -> str:
    user = current_user()
    conn = db()
    products = conn.execute("SELECT * FROM products").fetchall()
    conn.close()
    items = "".join(
        f"<li>{p['sku']} {p['name']} ${p['price_cents'] / 100:.2f} "
        f"<form method='post' action='/cart'><input type='hidden' name='sku' value='{p['sku']}'/>"
        f"<button>add</button></form></li>"
        for p in products
    )
    who = user["email"] if user else "guest"
    return f"<html><body><p>hi {who}</p><ul>{items}</ul></body></html>"


@app.route("/login", methods=["GET", "POST"])
def login() -> Any:
    if request.method == "GET":
        return "<form method='post'><input name='email'/><input name='password' type='password'/><button>go</button></form>"
    email = request.form.get("email", "")
    password = request.form.get("password", "")
    conn = db()
    row = conn.execute(
        f"SELECT * FROM users WHERE email = '{email}' AND password = '{hash_pw(password)}'"
    ).fetchone()
    conn.close()
    if not row:
        return "bad login", 401
    session["uid"] = row["id"]
    return redirect("/")


@app.route("/cart", methods=["POST"])
def cart() -> Any:
    sku = request.form.get("sku") or request.json.get("sku")  # type: ignore[union-attr]
    cart = session.get("cart") or {}
    cart[sku] = cart.get(sku, 0) + 1
    session["cart"] = cart
    return redirect("/")


@app.route("/checkout", methods=["POST"])
def checkout() -> Any:
    user = current_user()
    if not user:
        return "login", 401
    country = request.form.get("country") or "US"
    cart = session.get("cart") or {}
    conn = db()
    subtotal = 0
    lines = []
    for sku, qty in cart.items():
        product = conn.execute("SELECT * FROM products WHERE sku = ?", (sku,)).fetchone()
        if not product:
            continue
        if product["stock"] < qty:
            return f"no stock for {sku}", 409
        unit = product["price_cents"]
        if qty >= 10:
            unit = int(unit * 0.9)
        if user.get("role") == "vip":
            unit = int(unit * 0.95)
        subtotal += unit * qty
        lines.append((sku, qty, unit))
        conn.execute(
            "UPDATE products SET stock = stock - ? WHERE sku = ?",
            (qty, sku),
        )
    tax = tax_for(country, subtotal)
    total = subtotal + tax
    now = datetime.utcnow().isoformat()
    cur = conn.execute(
        "INSERT INTO orders (user_id, org_id, total_cents, tax_cents, country, status, created, notes) "
        "VALUES (?, ?, ?, ?, ?, 'paid', ?, ?)",
        (user["id"], user.get("org_id"), total, tax, country, now, request.form.get("notes", "")),
    )
    order_id = cur.lastrowid
    for sku, qty, unit in lines:
        conn.execute(
            "INSERT INTO order_lines (order_id, sku, qty, unit_cents) VALUES (?, ?, ?, ?)",
            (order_id, sku, qty, unit),
        )
    conn.execute(
        "INSERT INTO payments (order_id, provider, ref, amount) VALUES (?, 'stripe', ?, ?)",
        (order_id, request.form.get("stripe_token", "tok_demo"), total),
    )
    conn.commit()
    conn.close()
    session["cart"] = {}
    send_mail(
        user["email"],
        f"Order {order_id}",
        f"Thanks. Subtotal {subtotal} tax {tax} total {total} country {country}.",
    )
    send_mail(ADMIN_EMAIL, f"New order {order_id}", json.dumps({"id": order_id, "total": total}))
    return f"ok {order_id} {total}"


@app.route("/orders/<int:oid>")
def get_order(oid: int) -> Any:
    conn = db()
    order = conn.execute("SELECT * FROM orders WHERE id = ?", (oid,)).fetchone()
    if not order:
        conn.close()
        return "missing", 404
    lines = conn.execute("SELECT * FROM order_lines WHERE order_id = ?", (oid,)).fetchall()
    conn.close()
    payload = {
        "id": order["id"],
        "total": order["total_cents"],
        "tax": order["tax_cents"],
        "status": order["status"],
        "lines": [dict(x) for x in lines],
    }
    return Response(json.dumps(payload), mimetype="application/json")


@app.route("/orders/<int:oid>/void", methods=["POST"])
def void_order(oid: int) -> Any:
    user = current_user()
    if not user:
        return "login", 401
    conn = db()
    order = conn.execute("SELECT * FROM orders WHERE id = ?", (oid,)).fetchone()
    if not order:
        conn.close()
        return "missing", 404
    if order["status"] == "void":
        conn.close()
        return "already void", 400
    if order["created"][:10] != datetime.utcnow().date().isoformat() and user.get("role") != "admin":
        conn.close()
        return "too late", 403
    lines = conn.execute("SELECT * FROM order_lines WHERE order_id = ?", (oid,)).fetchall()
    for line in lines:
        conn.execute(
            "UPDATE products SET stock = stock + ? WHERE sku = ?",
            (line["qty"], line["sku"]),
        )
    conn.execute("UPDATE orders SET status = 'void' WHERE id = ?", (oid,))
    conn.commit()
    conn.close()
    send_mail(user["email"], f"Void {oid}", "voided")
    return "voided"


@app.route("/admin/users")
def admin_users() -> Any:
    conn = db()
    rows = conn.execute("SELECT id, email, role, org_id FROM users").fetchall()
    conn.close()
    return json.dumps([dict(r) for r in rows])


@app.route("/admin/reprice", methods=["POST"])
def reprice() -> Any:
    sku = request.form["sku"]
    price = int(request.form["price_cents"])
    conn = db()
    conn.execute("UPDATE products SET price_cents = ? WHERE sku = ?", (price, sku))
    conn.commit()
    conn.close()
    return "ok"


@app.route("/report.csv")
def report_csv() -> Response:
    country = request.args.get("country", "")
    conn = db()
    if country:
        rows = conn.execute(
            f"SELECT * FROM orders WHERE country = '{country}'"
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM orders").fetchall()
    conn.close()
    lines = ["id,total,tax,status,country"]
    for row in rows:
        lines.append(
            f"{row['id']},{row['total_cents']},{row['tax_cents']},{row['status']},{row['country']}"
        )
    return Response("\n".join(lines), mimetype="text/csv")


@app.route("/health")
def health() -> str:
    conn = db()
    conn.execute("SELECT 1")
    conn.close()
    return "ok"


if __name__ == "__main__":
    init()
    app.run(debug=True)
