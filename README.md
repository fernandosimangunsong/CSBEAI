# CSBEAI — Customer Service BE AI

🛒 **TechBot** — Customer Service Bot Penjualan berbasis **Gemini + LangGraph**

Tugas: **LLM-Based Tools and Gemini API Integration for Data Scientists** (Hacktiv8)

Chatbot AI customer service untuk toko komputer online **"TechStore"** yang mampu
menangani penjualan: menjawab pertanyaan produk, cek stok & harga, cek status pesanan,
**membuat pesanan baru**, dan konversi harga ke mata uang asing.

## ✅ Pemenuhan Requirement Tugas

| Requirement | Implementasi |
|---|---|
| Model AI (NLP/LLM) | Google **Gemini** (default `gemini-3-flash`) via `langchain-google-genai`, dengan **ReAct agent** (LangGraph) yang memproses bahasa alami dan memilih tool yang tepat. Daftar model di sidebar diambil **dinamis dari Gemini API**, jadi selalu berisi model yang masih aktif |
| Use case: CS bot penjualan | TechBot melayani tanya produk, stok, harga, status pesanan, dan pembuatan pesanan (dengan konfirmasi) |
| Parameter Kreatif: gaya bahasa | Pilihan **Formal** (Bapak/Ibu, profesional) vs **Santai** (Kak, emoji) di sidebar + slider **temperature** dan pilihan model |
| Integrasi API eksternal | **Frankfurter API** (kurs mata uang ECB, gratis tanpa API key) — tool `convert_currency` untuk konversi harga IDR → USD/EUR/SGD/dll. |
| Membaca data ke database | **SQLite** (`sales.db`) berisi tabel `products`, `customers`, `orders`, `order_items` — agent membaca lewat tools SQL dan menulis pesanan baru lewat `create_order` |

## 📁 Struktur Project

```
sales_chatbot/
├── app.py           # Aplikasi Streamlit (UI chat utama)
├── cli.py           # Versi terminal untuk uji cepat
├── agent.py         # Pembuatan ReAct agent + system prompt per gaya bahasa
├── tools.py         # 6 tools: SQL, stok, status order, buat order, kurs valas
├── database.py      # Setup SQLite + seed data toko komputer
├── requirements.txt
├── .env.example     # Template API key
└── README.md
```

## 🚀 Cara Menjalankan

1. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

2. **Siapkan API key** — dapatkan gratis di [Google AI Studio](https://aistudio.google.com/apikey),
   lalu salin `.env.example` menjadi `.env` dan isi:

   ```
   GOOGLE_API_KEY=your-api-key
   ```

   (Atau langsung tempel API key di sidebar aplikasi.)

3. **Jalankan aplikasi Streamlit**

   ```bash
   streamlit run app.py
   ```

   Atau versi terminal:

   ```bash
   python cli.py --style Santai --temperature 0.5
   ```

## 💬 Contoh Percakapan

- "Laptop apa saja yang tersedia dan berapa harganya?"
- "Berapa harga MacBook Air kalau dalam USD?" → agent memanggil API kurs eksternal
- "Status pesanan atas nama Budi gimana ya?"
- "Produk apa yang paling laris bulan ini?" → agent menulis SQL JOIN + agregasi sendiri
- "Saya mau beli 2 Mouse Logitech M185, nama saya Fernando" → agent konfirmasi dulu, lalu menyimpan pesanan ke database

## 🧠 Cara Kerja (Arsitektur ReAct Agent)

```
User ──► Streamlit UI ──► LangGraph ReAct Agent (Gemini 2.5 Flash)
                               │
              ┌────────────────┼─────────────────────┐
              ▼                ▼                     ▼
        Tools SQL         create_order        convert_currency
     (SELECT-only ke      (tulis pesanan       (Frankfurter API
        sales.db)           ke sales.db)          — eksternal)
```

1. Agent **selalu** membaca skema database dulu (`get_schema_info`) sebelum menulis SQL.
2. Query analitis dijalankan lewat `execute_sql` yang **dibatasi SELECT-only** (keamanan).
3. Pembuatan pesanan wajib melalui **konfirmasi pelanggan** sebelum `create_order` dipanggil.
4. Gaya bahasa (formal/santai) diterapkan lewat **system prompt dinamis**, dan
   temperature dikontrol dari sidebar.

## 📝 Catatan Perbaikan dari Draft Awal

- `gemini-pro` sudah deprecated → diganti **`gemini-2.5-flash`**.
- `google.colab.userdata` tidak jalan di lokal → diganti **`python-dotenv`** / input sidebar.
- `list_tables()` di draft dipanggil sebelum didefinisikan → struktur modul dirapikan.
- Database in-memory (list `customer_order`) → diganti **SQLite persisten** dengan relasi antar tabel.
