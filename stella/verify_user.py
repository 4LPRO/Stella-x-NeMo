import os
import torch
import numpy as np
import sounddevice as sd
import scipy.io.wavfile as wav
import librosa
import logging
from nemo.collections.asr.models import EncDecSpeakerLabelModel
from sklearn.metrics.pairwise import cosine_similarity

# Konfigurasi
USER_ID = "user1"
DURATION = 5
SAMPLE_RATE = 16000
THRESHOLD = 0.4  # Semakin tinggi = makin ketat

BASE_DIR = os.path.dirname(__file__)
EMBED_DIR = os.path.join(BASE_DIR, "embeddings")
MODEL_PATH = os.path.join(BASE_DIR, "models", "titanet-s.nemo")
LOG_PATH = os.path.join(BASE_DIR, "verify_user.log")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_PATH),
        logging.StreamHandler()
    ]
)

def record_for_verification(output_path):
    try:
        logging.info("🎙️ Rekaman verifikasi selama 5 detik...")
        audio = sd.rec(int(DURATION * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=1, dtype='int16')
        sd.wait()
        wav.write(output_path, SAMPLE_RATE, audio)
        logging.info(f"✅ Rekaman disimpan: {output_path}")
    except Exception as e:
        logging.exception("❌ Gagal merekam untuk verifikasi:")
        raise e

def generate_embedding(wav_path):
    try:
        model = EncDecSpeakerLabelModel.restore_from(MODEL_PATH)
        model.eval()

        signal, sr = librosa.load(wav_path, sr=SAMPLE_RATE)
        signal = torch.tensor(signal).unsqueeze(0)

        embedding = model.forward(
            input_signal=signal,
            input_signal_length=torch.tensor([signal.shape[1]])
        )
        return embedding[0].detach().cpu().numpy().squeeze()
    except Exception as e:
        logging.exception("❌ Gagal menghasilkan embedding verifikasi:")
        raise e

def verify():
    try:
        logging.info("🚀 Memulai proses verifikasi...")
        os.makedirs(EMBED_DIR, exist_ok=True)

        verify_path = os.path.join(EMBED_DIR, "verify.wav")
        enrolled_path = os.path.join(EMBED_DIR, f"{USER_ID}.npy")

        record_for_verification(verify_path)

        if not os.path.exists(enrolled_path):
            logging.error(f"❌ Embedding user '{USER_ID}' tidak ditemukan.")
            return

        enrolled_embedding = np.load(enrolled_path).squeeze()
        new_embedding = generate_embedding(verify_path).squeeze()

        score = cosine_similarity([new_embedding], [enrolled_embedding])[0][0]
        logging.info(f"🔎 Cosine similarity: {score:.4f}")

        if score >= THRESHOLD:
            logging.info("✅ Verifikasi BERHASIL! Suara dikenali.")
            return True
        else:
            logging.warning("❌ Verifikasi GAGAL. Suara tidak dikenali.")
            return False
    except Exception as e:
        logging.exception("❌ Verifikasi gagal karena error:")
        return False


def verify_speaker_multi_user(verify_path, model, threshold=0.75):
    """
    Memverifikasi apakah suara cocok dengan salah satu user yang terdaftar.

    Args:
        verify_path (str): path ke file WAV yang ingin diverifikasi
        model (EncDecSpeakerLabelModel): model TitaNet-s yang sudah diload
        threshold (float): ambang batas cosine similarity

    Returns:
        str or None: nama user jika ditemukan, None jika tidak cocok
    """
    import glob
    logging.info("🔍 Memulai verifikasi multi-user...")

    # Load embedding suara baru
    signal, sr = librosa.load(verify_path, sr=SAMPLE_RATE)
    signal = torch.tensor(signal).unsqueeze(0)
    embedding = model.forward(
        input_signal=signal,
        input_signal_length=torch.tensor([signal.shape[1]])
    )[0].detach().cpu().numpy().squeeze()

    # Cek semua file .npy di embeddings/
    embed_files = glob.glob(os.path.join(EMBED_DIR, "*.npy"))
    logging.info(f"🧠 Mengecek {len(embed_files)} user terdaftar...")

    for path in embed_files:
        user_id = os.path.splitext(os.path.basename(path))[0]
        saved_embedding = np.load(path).squeeze()

        score = cosine_similarity([embedding], [saved_embedding])[0][0]
        logging.info(f"🧪 {user_id} → similarity: {score:.4f}")

        if score >= threshold:
            logging.info(f"✅ Suara cocok dengan user '{user_id}'")
            return user_id  # return user yang cocok

    logging.warning("❌ Tidak ada suara yang cocok.")
    return None


if __name__ == "__main__":
    verify()
