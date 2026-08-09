# -*- coding: utf-8 -*-
"""
app.py
------
Aplikasi Streamlit: TechBot — Customer Service Bot Penjualan (Gemini + LangGraph).

Jalankan dengan:
    streamlit run app.py
"""

import os

import streamlit as st
from langchain_core.messages import AIMessage, HumanMessage

from agent import build_agent
from database import init_database
from dotenv import load_dotenv

load_dotenv()

# --- 1. Konfigurasi Halaman ---

st.set_page_config(page_title="TechBot - CS Penjualan", page_icon="🛒")
st.title("🛒 TechBot — Customer Service TechStore")
st.caption(
    "Chatbot penjualan berbasis Gemini + LangGraph: cek produk, stok, status pesanan, "
    "buat pesanan, dan konversi harga ke mata uang asing."
)

# Pastikan database siap sejak awal
init_database()

# --- 2. Sidebar: Konfigurasi Parameter Kreatif ---

with st.sidebar:
    st.subheader("⚙️ Pengaturan")

    google_api_key = st.text_input(
        "Google AI API Key",
        type="password",
        value=os.getenv("GOOGLE_API_KEY", ""),
        help="Ambil dari https://aistudio.google.com/apikey — atau isi lewat file .env",
    )

    st.subheader("🎨 Parameter Kreatif")

    style = st.selectbox(
        "Gaya Bahasa",
        options=["Formal", "Santai"],
        index=0,
        help="Formal: sopan & profesional (Bapak/Ibu). Santai: akrab & ramah (Kak + emoji).",
    )

    temperature = st.slider(
        "Temperature (kreativitas)",
        min_value=0.0,
        max_value=1.0,
        value=0.3,
        step=0.1,
        help="Semakin tinggi, jawaban semakin bervariasi/kreatif.",
    )

    model_name = st.selectbox(
        "Model Gemini",
        options=["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"],
        index=0,
    )

    st.divider()
    reset_button = st.button("🔄 Reset Percakapan")
    reset_db_button = st.button(
        "🗄️ Reset Database", help="Hapus semua pesanan dan kembalikan data contoh awal"
    )

    if reset_db_button:
        with st.spinner("Mereset database..."):
            st.success(init_database(reset=True))

    st.divider()
    st.markdown(
        "**Contoh pertanyaan:**\n"
        "- Laptop apa saja yang tersedia?\n"
        "- Berapa harga MacBook dalam USD?\n"
        "- Status pesanan atas nama Budi?\n"
        "- Produk apa yang paling laris?\n"
        "- Saya mau beli 1 SSD Samsung."
    )

# --- 3. Validasi API Key & Inisialisasi Agent ---

if not google_api_key:
    st.info("Masukkan Google AI API Key di sidebar untuk mulai chat.", icon="🗝️")
    st.stop()

# Agent dibuat ulang hanya jika konfigurasi berubah (API key, gaya, temperature, model)
config_signature = (google_api_key, style, temperature, model_name)
if ("agent" not in st.session_state) or (
    st.session_state.get("_config_signature") != config_signature
):
    try:
        st.session_state.agent = build_agent(
            google_api_key=google_api_key,
            style=style,
            temperature=temperature,
            model_name=model_name,
        )
        st.session_state._config_signature = config_signature
    except Exception as e:
        st.error(f"Gagal menginisialisasi agent: {e}")
        st.stop()

# --- 4. Riwayat Percakapan ---

if "messages" not in st.session_state:
    st.session_state.messages = []

if reset_button:
    st.session_state.pop("messages", None)
    st.rerun()

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# --- 5. Input Pengguna & Respons Agent ---

prompt = st.chat_input("Tanya produk, stok, harga, atau status pesanan...")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    try:
        # Ubah riwayat chat ke format pesan LangChain
        history = []
        for msg in st.session_state.messages:
            if msg["role"] == "user":
                history.append(HumanMessage(content=msg["content"]))
            else:
                history.append(AIMessage(content=msg["content"]))

        with st.spinner("TechBot sedang mengetik..."):
            response = st.session_state.agent.invoke({"messages": history})

        if response.get("messages"):
            answer = response["messages"][-1].content
        else:
            answer = "Maaf, saya tidak bisa memberikan jawaban saat ini."

        # Tampilkan tools yang dipakai agent (transparansi proses ReAct)
        tools_used = []
        for msg in response.get("messages", []):
            if getattr(msg, "tool_calls", None):
                tools_used.extend(tc["name"] for tc in msg.tool_calls)

    except Exception as e:
        answer = f"Terjadi kesalahan: {e}"
        tools_used = []

    with st.chat_message("assistant"):
        if tools_used:
            st.caption(f"🔧 Tools dipanggil: {', '.join(tools_used)}")
        st.markdown(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})
