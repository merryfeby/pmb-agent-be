"""
generate_testset_answer.py
==================
Generate jawaban + contexts untuk testset RAGAS, MANUAL (tanpa ADK Runner).

Alurnya per pertanyaan:
  1. Panggil search_knowledge_base() ASLI dari app/services/agent_tools.py langsung
     (pakai tool_context tiruan sederhana, karena fungsi itu cuma butuh .state sbg dict).
  2. Parse hasilnya jadi list contexts (dipisah "\n\n---\n\n", sesuai implementasi aslinya).
  3. Susun prompt = pmb_agent.instruction + contexts + pertanyaan user.
  4. Panggil Gemini langsung (genai.Client) pakai pmb_agent.model & pmb_agent.generate_content_config
     apa adanya -- jadi kalau kamu ganti parameter (Variasi 1/2/3) manual di agent.py,
     script ini otomatis ikut tanpa perlu diubah di sini.
  5. Simpan answer + contexts ke file output.

CARA PAKAI:
  - Copy file ini ke root project (sejajar folder `app/`) atau ke eval/testset/,
    yang penting `app.services.agent` & `app.services.agent_tools` bisa di-import
    (artinya dijalankan dari environment yang sama dengan project, dengan DB/env var sudah ke-set).
  - Ganti INPUT_PATH / OUTPUT_PATH sesuai variasi yang lagi aktif di agent.py.
  - Run: python generate_testset_answer.py
"""

import asyncio
import json
import copy
from pathlib import Path

from google import genai

from app.services.agent_tools import search_knowledge_base

# Import agent-nya langsung. Instruction & parameter (temperature/top_p/top_k)
# diambil dari pmb_agent apa adanya -- jadi kalau kamu ganti manual di agent.py
# (misal ganti ke Variasi 1/2/3), script ini otomatis ikut, gak perlu diubah di sini.
from app.services.agent import pmb_agent

# =========================================================
# KONFIGURASI
# =========================================================
# =========================================================
# KONFIGURASI
# =========================================================
# Path dihitung relatif ke lokasi file script ini sendiri (bukan cwd),
# jadi mau dijalankan dari folder mana pun hasilnya tetap sama.
# Asumsi: script ini ditaruh di dalam eval/testset/, sejajar sama testset_v2.json.
BASE_DIR = Path(__file__).resolve().parent

INPUT_PATH = BASE_DIR / "testset" / "testset_v2.json"
OUTPUT_PATH = BASE_DIR / "testset" / "testset_with_answer3.json"

NOT_FOUND_MSG = "Tidak ditemukan informasi relevan di basis pengetahuan internal kampus."

client = genai.Client()


class _FakeToolContext:
    """Pengganti ToolContext ADK asli. search_knowledge_base() cuma pakai
    tool_context.state sebagai dict biasa, jadi ini cukup."""

    def __init__(self):
        self.state = {}


def split_contexts(raw_result: str) -> list[str]:
    """search_knowledge_base asli return string chunk digabung '\\n\\n---\\n\\n',
    atau pesan 'tidak ditemukan'. Pecah jadi list[str] di sini."""
    if not raw_result or raw_result.strip() == NOT_FOUND_MSG:
        return []
    return [c.strip() for c in raw_result.split("\n\n---\n\n") if c.strip()]


def build_prompt(question: str, contexts: list[str]) -> str:
    context_block = (
        "\n\n".join(f"- {c}" for c in contexts)
        if contexts
        else "(tidak ada informasi ditemukan di knowledge base)"
    )
    return f"""{pmb_agent.instruction}

CATATAN TAMBAHAN UNTUK MODE EVALUASI INI:
Pencarian ke basis pengetahuan (`search_knowledge_base`) SUDAH dijalankan otomatis
oleh sistem untuk pertanyaan ini -- kamu TIDAK perlu (dan tidak bisa) memanggil tool
apapun lagi. Hasil pencariannya ada di bagian "HASIL PENCARIAN KNOWLEDGE BASE" di bawah.
- Kalau bagian itu BERISI informasi, WAJIB gunakan isinya untuk menjawab -- JANGAN
  membalas "belum tersedia di basis pengetahuan kami" kalau informasinya sebenarnya ADA di bawah.
- Kalimat fallback "Maaf, informasi... belum tersedia..." HANYA boleh dipakai kalau
  bagian di bawah literally kosong / tertulis "(tidak ada informasi ditemukan di knowledge base)".

=== HASIL PENCARIAN KNOWLEDGE BASE ===
{context_block}

=== PERTANYAAN USER ===
{question}

Jawab pertanyaan user di atas berdasarkan hasil pencarian tersebut, ikuti seluruh instruksi & larangan di atas.
"""


async def generate_one(question: str) -> tuple[str, list[str]]:
    ctx = _FakeToolContext()

    # search_knowledge_base asli menerima list of queries, kita kirim pertanyaan
    # user apa adanya sebagai satu query.
    raw_result = await search_knowledge_base(ctx, [question])
    contexts = split_contexts(raw_result)

    prompt = build_prompt(question, contexts)

    loop = asyncio.get_event_loop()
    response = await loop.run_in_executor(
        None,
        lambda: client.models.generate_content(
            model=pmb_agent.model,
            contents=prompt,
            # Config apa adanya dari pmb_agent (temperature/top_p/top_k/safety_settings)
            # -- ini yang bikin hasil eval selalu match sama variasi yang lagi aktif
            # di agent.py, tanpa perlu didefinisikan ulang di sini.
            config=pmb_agent.generate_content_config,
        ),
    )
    answer = (response.text or "").strip()
    return answer, contexts


async def main():
    with open(INPUT_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    output_data = copy.deepcopy(data)
    cases = output_data["test_cases"]
    total = len(cases)

    for i, case in enumerate(cases, start=1):
        question = case["question"]
        print(f"[{i}/{total}] Q: {question}")

        try:
            answer, contexts = await generate_one(question)
        except Exception as e:
            print(f"  !! ERROR untuk {case['id']}: {e}")
            answer, contexts = "", []

        case["answer"] = answer
        case["contexts"] = contexts

        print(f"  -> contexts : {len(contexts)} chunk(s)")
        print(f"  -> answer   : {answer[:80]}{'...' if len(answer) > 80 else ''}")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)

    print(f"\nSelesai. Hasil disimpan di: {OUTPUT_PATH}")


if __name__ == "__main__":
    asyncio.run(main())