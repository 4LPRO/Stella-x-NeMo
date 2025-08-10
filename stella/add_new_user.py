import os
import torch
import numpy as np
import sounddevice as sd
import scipy.io.wavfile as wav
import librosa
import logging
from nemo.collections.asr.models import EncDecSpeakerLabelModel

# Konfigurasi
DURATION = 5
SAMPLE_RATE = 16000

BASE_DIR = os.path.dirname(__file__)
EMBED_DIR = os.path.join(BASE_DIR, "embeddings")
MODEL_PATH = os.path.join(BASE_DIR, "models", "titanet-s.nemo")
LOG_PATH = os.path.join(BASE_DIR, "add_user.log")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_PATH),
        logging.StreamHandler()
    ]
)

def add_new_user(user_id: str):
    try:
        os.makedirs(EMBED_DIR, exist_ok=True)
        wav_path = os.path.join(EMBED_DIR, f"{user_id}.wav")
        emb_path = os.path.join(EMBED_DIR, f"{user_id}.npy")

        logging.info(f"🎙️ Merekam suara untuk user '{user_id}' selama {DURATION} detik...")
        audio = sd.rec(int(DURATION * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=1, dtype='int16')
        sd.wait()
        wav.write(wav_path, SAMPLE_RATE, audio)
        logging.info(f"✅ Rekaman disimpan: {wav_path}")

        logging.info("🔎 Memuat model TitaNet-s...")
        model = EncDecSpeakerLabelModel.restore_from(MODEL_PATH)
        model.eval()

        signal, sr = librosa.load(wav_path, sr=SAMPLE_RATE)
        signal = torch.tensor(signal).unsqueeze(0)

        embedding = model.forward(
            input_signal=signal,
            input_signal_length=torch.tensor([signal.shape[1]])
        )[0].detach().cpu().numpy().squeeze()

        np.save(emb_path, embedding)
        logging.info(f"✅ Embedding user '{user_id}' disimpan: {emb_path}")
        return True

    except Exception as e:
        logging.exception("❌ Gagal menambahkan user:")
        return False

# Mode standalone (bisa dijalankan langsung)
if __name__ == "__main__":
    uid = input("Masukkan nama user baru: ").strip()
    add_new_user(uid)
