# -*- coding: utf-8 -*-
"""
tools.py
--------
Kumpulan tools yang bisa dipanggil oleh AI agent:
1. Tools database  : get_schema_info, execute_sql, check_stock, check_order_status, create_order
2. Tool API eksternal : convert_currency (Frankfurter API — kurs mata uang, gratis tanpa API key)
"""

from datetime import date

import requests
from langchain_core.tools import tool

from database import get_connection, get_database_info, run_select_query


# ---------------------------------------------------------------------------
# Tools database (membaca data)
# ---------------------------------------------------------------------------

@tool
def get_schema_info() -> str:
    """Lihat skema database (daftar tabel, kolom, dan contoh data).
    SELALU panggil tool ini terlebih dahulu sebelum menulis query SQL apa pun."""
    print(" - TOOL CALL: get_schema_info")
    return get_database_info()


@tool
def execute_sql(sql_query: str) -> str:
    """Jalankan query SELECT terhadap database penjualan (SQLite).
    Hanya query SELECT yang diizinkan — INSERT/UPDATE/DELETE akan ditolak.

    Args:
        sql_query: Query SQL SELECT yang valid, misalnya
            "SELECT product_name, price FROM products WHERE stock > 0".
    """
    print(f" - TOOL CALL: execute_sql -> {sql_query}")
    return run_select_query(sql_query)


@tool
def check_stock(product_keyword: str) -> str:
    """Cek stok dan harga produk berdasarkan kata kunci nama produk.

    Args:
        product_keyword: Kata kunci nama produk, misalnya "laptop" atau "mouse".
    """
    print(f" - TOOL CALL: check_stock -> {product_keyword}")
    return run_select_query(
        "SELECT product_id, product_name, category, price, stock "
        f"FROM products WHERE product_name LIKE '%{product_keyword}%'"
    )


@tool
def check_order_status(customer_name: str) -> str:
    """Cek status pesanan milik seorang pelanggan berdasarkan namanya.

    Args:
        customer_name: Nama pelanggan (boleh sebagian), misalnya "Budi".
    """
    print(f" - TOOL CALL: check_order_status -> {customer_name}")
    return run_select_query(
        "SELECT o.order_id, c.full_name, o.order_date, o.status, "
        "p.product_name, oi.quantity, oi.unit_price "
        "FROM orders o "
        "JOIN customers c ON c.customer_id = o.customer_id "
        "JOIN order_items oi ON oi.order_id = o.order_id "
        "JOIN products p ON p.product_id = oi.product_id "
        f"WHERE c.full_name LIKE '%{customer_name}%' "
        "ORDER BY o.order_date DESC"
    )


# ---------------------------------------------------------------------------
# Tool database (menulis data) — untuk menangani penjualan
# ---------------------------------------------------------------------------

@tool
def create_order(customer_name: str, product_name: str, quantity: int) -> str:
    """Buat pesanan baru untuk pelanggan. Panggil tool ini HANYA setelah
    pelanggan mengonfirmasi pesanannya secara eksplisit.

    Args:
        customer_name: Nama lengkap pelanggan.
        product_name: Nama produk persis seperti di tabel products.
        quantity: Jumlah unit yang dibeli (harus > 0).
    """
    print(f" - TOOL CALL: create_order -> {customer_name}, {product_name} x{quantity}")

    if quantity <= 0:
        return "GAGAL: jumlah pembelian harus lebih dari 0."

    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute(
            "SELECT product_id, price, stock FROM products WHERE product_name LIKE ?",
            (f"%{product_name}%",),
        )
        product = cursor.fetchone()
        if product is None:
            return f"GAGAL: produk '{product_name}' tidak ditemukan di katalog."

        product_id, price, stock = product
        if stock < quantity:
            return f"GAGAL: stok tidak cukup. Stok tersedia hanya {stock} unit."

        # Cari pelanggan; kalau belum terdaftar, daftarkan sebagai pelanggan baru
        cursor.execute(
            "SELECT customer_id FROM customers WHERE full_name LIKE ?",
            (f"%{customer_name}%",),
        )
        row = cursor.fetchone()
        if row:
            customer_id = row[0]
        else:
            cursor.execute(
                "INSERT INTO customers (full_name, email, city) VALUES (?, ?, ?)",
                (customer_name, "-", "-"),
            )
            customer_id = cursor.lastrowid

        cursor.execute(
            "INSERT INTO orders (customer_id, order_date, status) VALUES (?, ?, ?)",
            (customer_id, date.today().isoformat(), "Diproses"),
        )
        order_id = cursor.lastrowid

        cursor.execute(
            "INSERT INTO order_items (order_id, product_id, quantity, unit_price) "
            "VALUES (?, ?, ?, ?)",
            (order_id, product_id, quantity, price),
        )
        cursor.execute(
            "UPDATE products SET stock = stock - ? WHERE product_id = ?",
            (quantity, product_id),
        )
        conn.commit()

    total = price * quantity
    return (
        f"BERHASIL: Pesanan #{order_id} dibuat untuk {customer_name} — "
        f"{quantity}x produk id {product_id} @ Rp{price:,.0f}, total Rp{total:,.0f}. "
        f"Status: Diproses."
    )


# ---------------------------------------------------------------------------
# Tool API eksternal — Frankfurter (kurs mata uang, gratis, tanpa API key)
# ---------------------------------------------------------------------------

@tool
def convert_currency(amount_idr: float, target_currency: str) -> str:
    """Konversi harga dari Rupiah (IDR) ke mata uang lain memakai kurs terkini
    dari Frankfurter API (data resmi European Central Bank).

    Args:
        amount_idr: Nominal dalam Rupiah, misalnya 8499000.
        target_currency: Kode mata uang tujuan, misalnya "USD", "EUR", "SGD", "JPY".
    """
    print(f" - TOOL CALL: convert_currency -> Rp{amount_idr:,.0f} ke {target_currency}")

    target = target_currency.strip().upper()
    try:
        response = requests.get(
            "https://api.frankfurter.dev/v1/latest",
            params={"base": "IDR", "symbols": target},
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as exc:
        return f"GAGAL memanggil API kurs: {exc}"

    rate = data.get("rates", {}).get(target)
    if rate is None:
        return f"GAGAL: mata uang '{target}' tidak didukung oleh Frankfurter API."

    converted = amount_idr * rate
    return (
        f"Rp{amount_idr:,.0f} = {converted:,.2f} {target} "
        f"(kurs per {data.get('date')}, sumber: Frankfurter/ECB)"
    )


# Daftar semua tools yang diberikan ke agent
ALL_TOOLS = [
    get_schema_info,
    execute_sql,
    check_stock,
    check_order_status,
    create_order,
    convert_currency,
]
