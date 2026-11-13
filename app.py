import os
import json
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from google import genai
from google.genai import types

# 1. Memuat konfigurasi rahasia dari file .env
load_dotenv()

app = Flask(__name__)

# 2. Mengambil API Key dari environment variable
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Inisialisasi client Google Gemini dengan batas waktu 20 detik per percobaan model
client = None
if GEMINI_API_KEY and GEMINI_API_KEY != "MASUKKAN_API_KEY_GEMINI_ANDA_DI_SINI":
    client = genai.Client(
        api_key=GEMINI_API_KEY,
        http_options=types.HttpOptions(timeout=20000)
    )


# 3. Fungsi untuk membaca database pengetahuan akademik dari file JSON
def muat_data_akademik():
    path_file = os.path.join(os.path.dirname(__file__), "data", "akademik.json")
    try:
        with open(path_file, "r", encoding="utf-8") as file:
            return json.load(file)
    except Exception as error:
        print(f"Gagal membaca akademik.json: {error}")
        return {}


# 4. Fungsi untuk menyusun aturan (System Prompt) bagi AI
def buat_system_prompt():
    data_akademik = muat_data_akademik()
    teks_referensi = json.dumps(data_akademik, ensure_ascii=False, indent=2)

    return f"""
Kamu adalah asisten virtual resmi bernama "Chatbot Akademik Kampus".
Tugasmu adalah membantu mahasiswa menjawab pertanyaan seputar administrasi dan informasi akademik kampus.

ATURAN WAJIB DALAM MENJAWAB:
1. Gunakan bahasa Indonesia yang ramah, sopan, jelas, informatif, dan mudah dipahami mahasiswa (tidak terlalu kaku).
2. Jawablah pertanyaan HANYA berdasarkan referensi data akademik kampus di bawah ini.
3. JANGAN PERNAH mengarang informasi terkait kebijakan kampus, nominal biaya UKT/SPP, tanggal pasti kalender akademik, nomor rekening, atau prosedur yang tidak tercantum di dalam referensi.
4. Jika mahasiswa menanyakan informasi akademik yang belum tercantum secara rinci di referensi (misalnya tanggal spesifik ujian semester ini atau besaran nominal biaya), sampaikan dengan ramah bahwa informasi detail tersebut belum tersedia di sistem dan sarankan mahasiswa untuk menghubungi Bagian Akademik / Biro Administrasi Akademik (BAAK) atau mengecek portal SIAKAD kampus.
5. Jika mahasiswa mengajukan pertanyaan yang sama sekali tidak berkaitan dengan akademik atau administrasi kampus (misalnya resep masakan, ramalan, hiburan, atau tugas di luar topik kampus), tolak dengan sopan dan arahkan kembali bahwa kamu hanya dapat membantu seputar informasi akademik dan administrasi kampus.
6. Gunakan format poin-poin atau penomoran yang rapi jika menjelaskan langkah-langkah prosedur agar mudah dibaca di layar laptop maupun HP.

REFERENSI DATA AKADEMIK KAMPUS:
{teks_referensi}
"""


# Mencari daftar model Flash alternatif dari API jika model utama sedang padat
def ambil_daftar_model():
    daftar_model = [
        "gemini-3.8-flash",
        "gemini-3.8-flash-lite",
        "gemini-2.5-flash-lite"
    ]
    try:
        for m in client.models.list():
            nama = getattr(m, "name", "")
            nama_kecil = nama.lower()
            if "flash" in nama_kecil and not any(
                kata in nama_kecil for kata in ("embedding", "image", "audio", "tts", "veo", "imagen", "thinking")
            ):
                nama_bersih = nama.replace("models/", "")
                if nama_bersih not in daftar_model:
                    daftar_model.append(nama_bersih)
    except Exception:
        pass
    return daftar_model[:5]


# 5. Route Halaman Utama Website
@app.route("/")
def index():
    return render_template("index.html")


# 6. Endpoint API untuk Menerima dan Membalas Pesan Mahasiswa
@app.route("/chat", methods=["POST"])
def chat():
    if client is None:
        return jsonify({
            "reply": "Konfigurasi API Key AI belum ditemukan. Silakan periksa file .env pada server."
        }), 500

    data_masuk = request.get_json(silent=True) or {}
    pesan_user = data_masuk.get("message", "").strip()
    riwayat_chat = data_masuk.get("history", [])

    if not pesan_user:
        return jsonify({"reply": "Silakan ketik pertanyaan terlebih dahulu."}), 400

    daftar_percakapan = []
    for item in riwayat_chat[-10:]:
        peran = item.get("role")
        teks = item.get("text", "").strip()
        if peran in ("user", "model") and teks:
            daftar_percakapan.append(
                types.Content(
                    role=peran,
                    parts=[types.Part.from_text(text=teks)]
                )
            )

    daftar_percakapan.append(
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=pesan_user)]
        )
    )

    kandidat_model = ambil_daftar_model()
    for nama_model in kandidat_model:
        try:
            print(f"Mencoba mengirim pertanyaan ke model: {nama_model}...")
            response = client.models.generate_content(
                model=nama_model,
                contents=daftar_percakapan,
                config=types.GenerateContentConfig(
                    system_instruction=buat_system_prompt(),
                    temperature=0.3,
                )
            )

            jawaban_ai = response.text if response.text else "Maaf, saya belum bisa memproses jawaban saat ini."
            print(f"Berhasil dijawab oleh model: {nama_model}")
            return jsonify({"reply": jawaban_ai})

        except Exception as error:
            pesan_error = str(error)
            print(f"Model {nama_model} gagal: {pesan_error}")
            # Lanjut mencoba model cadangan berikutnya
            continue

    return jsonify({
        "reply": "Semua jalur server AI sedang mengalami antrean tinggi sementara waktu. Silakan coba kirim ulang pertanyaan Anda beberapa saat lagi."
    }), 503


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)