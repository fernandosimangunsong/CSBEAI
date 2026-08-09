# -*- coding: utf-8 -*-
"""
cli.py
------
Versi terminal (tanpa Streamlit) untuk menguji TechBot dengan cepat.

Contoh:
    python cli.py --style Santai --temperature 0.5
"""

import argparse
import os

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage

from agent import build_agent
from database import init_database


def main():
    parser = argparse.ArgumentParser(description="TechBot CLI — CS Penjualan TechStore")
    parser.add_argument("--style", choices=["Formal", "Santai"], default="Formal",
                        help="Gaya bahasa chatbot")
    parser.add_argument("--temperature", type=float, default=0.3,
                        help="Tingkat kreativitas model (0.0 - 1.0)")
    parser.add_argument("--model", default="gemini-2.5-flash",
                        help="Nama model Gemini")
    args = parser.parse_args()

    load_dotenv()
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise SystemExit(
            "GOOGLE_API_KEY belum di-set. Buat file .env berisi:\n"
            "GOOGLE_API_KEY=your-api-key"
        )

    print(init_database())
    agent = build_agent(
        google_api_key=api_key,
        style=args.style,
        temperature=args.temperature,
        model_name=args.model,
    )

    print(f"\n=== TechBot ({args.style}, temp={args.temperature}) — ketik 'q' untuk keluar ===\n")

    history = []
    while True:
        user_input = input("Anda   : ").strip()
        if user_input.lower() in ("q", "quit", "exit"):
            print("TechBot: Terima kasih sudah menghubungi TechStore!")
            break
        if not user_input:
            continue

        history.append(HumanMessage(content=user_input))
        response = agent.invoke({"messages": history})
        answer = response["messages"][-1].content
        history.append(AIMessage(content=answer))
        print(f"TechBot: {answer}\n")


if __name__ == "__main__":
    main()
