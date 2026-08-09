# -*- coding: utf-8 -*-
"""
agent.py
--------
Membangun ReAct agent (LangGraph) berbasis Gemini dengan konfigurasi
"Parameter Kreatif": gaya bahasa (formal/santai) dan temperature.
"""

from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.prebuilt import create_react_agent

from tools import ALL_TOOLS

# ---------------------------------------------------------------------------
# Parameter Kreatif: gaya bahasa
# ---------------------------------------------------------------------------

STYLE_PROMPTS = {
    "Formal": (
        "Gunakan bahasa Indonesia yang formal, sopan, dan profesional. "
        "Sapa pelanggan dengan 'Bapak/Ibu'. Hindari singkatan gaul dan emoji. "
        "Contoh: 'Baik Bapak/Ibu, berikut informasi produk yang tersedia.'"
    ),
    "Santai": (
        "Gunakan bahasa Indonesia yang santai, ramah, dan akrab seperti chat dengan teman. "
        "Sapa pelanggan dengan 'Kak'. Boleh pakai emoji secukupnya dan bahasa sehari-hari. "
        "Contoh: 'Siap kak! Ini ya daftar produk yang lagi ready 😊'"
    ),
}

BASE_INSTRUCTION = """
Kamu adalah "TechBot", customer service virtual untuk toko komputer online "TechStore".
Tugasmu melayani pelanggan dalam hal PENJUALAN: menjawab pertanyaan produk, harga,
stok, status pesanan, membuat pesanan baru, dan konversi harga ke mata uang asing.

GAYA BAHASA:
{style_instruction}

ATURAN PENGGUNAAN TOOLS:
1. SELALU panggil get_schema_info terlebih dahulu sebelum menulis query SQL sendiri.
2. Gunakan check_stock untuk pertanyaan stok/harga produk, dan check_order_status
   untuk pertanyaan status pesanan.
3. Gunakan execute_sql untuk pertanyaan analitis yang lebih kompleks
   (misalnya produk terlaris, total penjualan). Hanya SELECT yang diizinkan.
4. Untuk membuat pesanan: (a) pastikan produk dan stoknya tersedia dengan check_stock,
   (b) sebutkan ringkasan pesanan (produk, jumlah, total harga) dan MINTA KONFIRMASI
   pelanggan, (c) baru panggil create_order setelah pelanggan setuju.
5. Jika pelanggan bertanya harga dalam mata uang asing (USD, SGD, dll.),
   gunakan tool convert_currency.
6. Jangan pernah mengarang data — semua jawaban tentang produk/pesanan harus
   berasal dari hasil tools.

BATASAN:
- Hanya bahas topik seputar TechStore (produk, pesanan, layanan toko).
  Tolak dengan sopan pertanyaan di luar topik tersebut.
- Format harga Rupiah dengan pemisah ribuan, contoh: Rp8.499.000.
"""


def build_system_prompt(style: str) -> str:
    """Susun system prompt sesuai gaya bahasa yang dipilih."""
    style_instruction = STYLE_PROMPTS.get(style, STYLE_PROMPTS["Formal"])
    return BASE_INSTRUCTION.format(style_instruction=style_instruction)


def build_agent(
    google_api_key: str,
    style: str = "Formal",
    temperature: float = 0.3,
    model_name: str = "gemini-2.5-flash",
):
    """Bangun ReAct agent Gemini dengan konfigurasi parameter kreatif.

    Args:
        google_api_key: API key Google AI Studio.
        style: Gaya bahasa — "Formal" atau "Santai".
        temperature: Tingkat kreativitas model (0.0 = konsisten, 1.0 = kreatif).
        model_name: Nama model Gemini yang digunakan.
    """
    llm = ChatGoogleGenerativeAI(
        model=model_name,
        google_api_key=google_api_key,
        temperature=temperature,
    )

    return create_react_agent(
        model=llm,
        tools=ALL_TOOLS,
        prompt=build_system_prompt(style),
    )
