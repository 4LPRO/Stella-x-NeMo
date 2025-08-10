import os
from dotenv import load_dotenv
import pvporcupine
import pyaudio
import struct

# Load API key dari .env
load_dotenv()
api_key = os.getenv("PICOVOICE_API_KEY")

if not api_key:
    raise RuntimeError("❌ API key tidak ditemukan. Pastikan sudah mengisi .env dengan PICOVOICE_API_KEY")

# Path ke file .ppn (wake word model)
MODEL_PATH = os.path.join(os.path.dirname(__file__), "model_ww.ppn")

# Inisialisasi Porcupine
porcupine = pvporcupine.create(
    access_key=api_key,
    keyword_paths=[MODEL_PATH]
)

pa = pyaudio.PyAudio()

audio_stream = pa.open(
    rate=porcupine.sample_rate,
    channels=1,
    format=pyaudio.paInt16,
    input=True,
    frames_per_buffer=porcupine.frame_length
)

print("🎙️ Menunggu wake word 'Stella'... (Ctrl+C untuk berhenti)")
try:
    while True:
        pcm = audio_stream.read(porcupine.frame_length, exception_on_overflow=False)
        pcm_unpacked = struct.unpack_from("h" * porcupine.frame_length, pcm)

        result = porcupine.process(pcm_unpacked)
        if result >= 0:
            print("✅ Wake word terdeteksi!")
            # Di sinilah nanti kita lanjut ke verifikasi atau perintah
except KeyboardInterrupt:
    print("🛑 Dihentikan oleh pengguna.")
finally:
    audio_stream.stop_stream()
    audio_stream.close()
    porcupine.delete()
    pa.terminate()
