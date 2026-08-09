# -*- coding: utf-8 -*-
"""
database.py
-----------
Modul database untuk chatbot customer service penjualan "TechStore".
Membuat database SQLite berisi tabel products, customers, orders, dan order_items,
lengkap dengan data contoh (seed data).
"""

import os
import sqlite3

# Lokasi file database — selalu relatif terhadap folder modul ini,
# sehingga aman dijalankan dari working directory mana pun.
DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sales.db")


def get_connection() -> sqlite3.Connection:
    """Buka koneksi baru ke database (thread-safe untuk Streamlit)."""
    return sqlite3.connect(DB_FILE)


def init_database(reset: bool = False) -> str:
    """Buat tabel dan isi data contoh. Jika reset=True, database lama dihapus dulu."""
    if reset and os.path.exists(DB_FILE):
        os.remove(DB_FILE)

    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.executescript(
            """
            CREATE TABLE IF NOT EXISTS products (
                product_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name VARCHAR(255) NOT NULL,
                category     VARCHAR(100) NOT NULL,
                price        DECIMAL(12, 2) NOT NULL,   -- harga dalam Rupiah (IDR)
                stock        INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS customers (
                customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name   VARCHAR(255) NOT NULL,
                email       VARCHAR(255) NOT NULL,
                city        VARCHAR(100) NOT NULL
            );

            CREATE TABLE IF NOT EXISTS orders (
                order_id    INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                order_date  DATE NOT NULL,
                status      VARCHAR(50) NOT NULL,        -- Diproses / Dikirim / Selesai
                FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
            );

            CREATE TABLE IF NOT EXISTS order_items (
                order_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id      INTEGER NOT NULL,
                product_id    INTEGER NOT NULL,
                quantity      INTEGER NOT NULL,
                unit_price    DECIMAL(12, 2) NOT NULL,
                FOREIGN KEY (order_id) REFERENCES orders (order_id),
                FOREIGN KEY (product_id) REFERENCES products (product_id)
            );
            """
        )

        # Hanya isi seed data kalau tabel products masih kosong
        cursor.execute("SELECT COUNT(*) FROM products")
        if cursor.fetchone()[0] == 0:
            cursor.executemany(
                "INSERT INTO products (product_name, category, price, stock) VALUES (?, ?, ?, ?)",
                [
                    ("Laptop ASUS VivoBook 14", "Laptop", 8499000, 12),
                    ("MacBook Air M3", "Laptop", 18999000, 5),
                    ("Lenovo ThinkPad X1 Carbon", "Laptop", 24500000, 3),
                    ("Mouse Logitech M185", "Aksesoris", 150000, 50),
                    ("Mouse Logitech MX Master 3S", "Aksesoris", 1550000, 15),
                    ("Keyboard Mechanical Keychron K2", "Aksesoris", 1250000, 20),
                    ("Monitor LG 24 inch IPS", "Monitor", 1799000, 10),
                    ("Monitor Samsung 27 inch Curved", "Monitor", 3250000, 7),
                    ("SSD Samsung 980 1TB", "Storage", 1150000, 25),
                    ("Headset HyperX Cloud II", "Aksesoris", 890000, 18),
                    ("Webcam Logitech C920", "Aksesoris", 1050000, 9),
                    ("Printer Epson L3250", "Printer", 2450000, 6),
                ],
            )

            cursor.executemany(
                "INSERT INTO customers (full_name, email, city) VALUES (?, ?, ?)",
                [
                    ("Budi Santoso", "budi.santoso@gmail.com", "Jakarta"),
                    ("Siti Rahayu", "siti.rahayu@gmail.com", "Bandung"),
                    ("Andi Wijaya", "andi.wijaya@gmail.com", "Surabaya"),
                    ("Dewi Lestari", "dewi.lestari@gmail.com", "Yogyakarta"),
                    ("Rizky Pratama", "rizky.pratama@gmail.com", "Medan"),
                ],
            )

            cursor.executemany(
                "INSERT INTO orders (customer_id, order_date, status) VALUES (?, ?, ?)",
                [
                    (1, "2026-08-01", "Selesai"),
                    (2, "2026-08-03", "Dikirim"),
                    (3, "2026-08-05", "Diproses"),
                    (1, "2026-08-07", "Diproses"),
                    (4, "2026-08-08", "Dikirim"),
                ],
            )

            cursor.executemany(
                "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
                [
                    (1, 1, 1, 8499000),   # Budi: Laptop ASUS
                    (1, 4, 2, 150000),    # Budi: 2x Mouse M185
                    (2, 6, 1, 1250000),   # Siti: Keyboard Keychron
                    (3, 2, 1, 18999000),  # Andi: MacBook Air
                    (4, 9, 1, 1150000),   # Budi: SSD Samsung
                    (5, 10, 1, 890000),   # Dewi: Headset HyperX
                    (5, 11, 1, 1050000),  # Dewi: Webcam C920
                ],
            )

        conn.commit()

    return f"Database siap digunakan: {DB_FILE}"


def get_database_info() -> str:
    """Kembalikan skema semua tabel beserta 3 baris data contoh per tabel."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
        tables = [row[0] for row in cursor.fetchall()]

        info_parts = []
        for table in tables:
            cursor.execute(f"PRAGMA table_info({table})")
            columns = [(col[1], col[2]) for col in cursor.fetchall()]
            col_desc = ", ".join(f"{name} ({ctype})" for name, ctype in columns)

            cursor.execute(f"SELECT * FROM {table} LIMIT 3")
            samples = cursor.fetchall()

            info_parts.append(
                f"Tabel: {table}\nKolom: {col_desc}\nContoh data: {samples}"
            )

        return "\n\n".join(info_parts)


def run_select_query(sql: str) -> str:
    """Jalankan query SELECT (read-only) dan kembalikan hasilnya sebagai teks."""
    normalized = sql.strip().lower()
    if not normalized.startswith("select"):
        return "DITOLAK: hanya query SELECT yang diizinkan lewat tool ini."

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(sql)
        columns = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()

    if not rows:
        return "Query berhasil, tetapi tidak ada data yang cocok."

    header = " | ".join(columns)
    body = "\n".join(" | ".join(str(v) for v in row) for row in rows)
    return f"{header}\n{body}"


if __name__ == "__main__":
    print(init_database(reset=True))
    print(get_database_info())
