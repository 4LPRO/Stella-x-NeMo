import os
import torch
import numpy as np
import logging
import wave
from collections import deque
from dotenv import load_dotenv
from pvporcupine import create
from pvrecorder import PvRecorder
from sklearn.metrics.pairwise import cosine_similarity
from nemo.collections.asr.models import EncDecSpeakerLabelModel
from add_new_user import add_new_user


SAMPLE_RATE = 16000
CHANNELS = 1
BUFFER_SECONDS = 3
FRAME_SIZE = 512
EMBED_DIR = os.path.join(os.path.dirname(__file__), "embeddings")
MODEL_PATH = os.path.join(os.path.dirname(__file__), "models", "titanet-s.nemo")

logging.basicConfig(
    level=logging.INFO, 
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)
logging.getLogger().handlers[0].setFormatter(
    logging.Formatter('%(asctime)s [%(levelname)s] %(message)s', "%Y-%m-%d %H:%M:%S")
)

load_dotenv()
porcupine_key = os.getenv("PICOVOICE_API_KEY")
wakeword_path = os.path.join(os.path.dirname(__file__), "model_ww.ppn")

def listen_and_record_triggered(save_path):
    logging.info("🎧 Merekam sambil mendeteksi wake word 'Stella'...")
    porcupine = create(access_key=porcupine_key, keyword_paths=[wakeword_path])
    recorder = PvRecorder(device_index=-1, frame_length=porcupine.frame_length)
    recorder.start()

    max_buffer_size = BUFFER_SECONDS * SAMPLE_RATE
    buffer = deque(maxlen=max_buffer_size)

    try:
        while True:
            pcm = recorder.read()
            buffer.extend(pcm)
            result = porcupine.process(pcm)
            if result >= 0:
                logging.info("🟢 Wake word 'Stella' terdeteksi!")
                break
    finally:
        recorder.stop()
        porcupine.delete()
        recorder.delete()

    # Simpan hanya buffer belakang setelah wakeword terdeteksi
    audio_array = np.array(buffer, dtype=np.int16)
    with wave.open(save_path, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(audio_array.tobytes())
    logging.info(f"💾 Audio disimpan: {save_path}")

def verify_speaker(wav_path, model, threshold=0.55):
    import glob
    import librosa

    signal, _ = librosa.load(wav_path, sr=SAMPLE_RATE)
    signal = torch.tensor(signal).unsqueeze(0)
    new_embedding = model.forward(
        input_signal=signal,
        input_signal_length=torch.tensor([signal.shape[1]])
    )[0].detach().cpu().numpy().squeeze()

    for path in glob.glob(os.path.join(EMBED_DIR, "*.npy")):
        user_id = os.path.splitext(os.path.basename(path))[0]
        enrolled_embedding = np.load(path).squeeze()
        score = cosine_similarity([new_embedding], [enrolled_embedding])[0][0]
        logging.info(f"🔍 {user_id} similarity: {score:.4f}")
        if score >= threshold:
            return user_id
    return None

def get_command_input():
    print("\n📋 Pilih perintah:")
    print("0. Verifikasi ulang (debug)")
    print("1. Tambah pengguna baru")
    print("2. Keluar")
    return input(">>> ").strip()

def run_verification_system():
    while True:
        verify_path = os.path.join(EMBED_DIR, "verify.wav")
        listen_and_record_triggered(verify_path)

        model = EncDecSpeakerLabelModel.restore_from(MODEL_PATH)
        model.eval()

        user = verify_speaker(verify_path, model)

        if user:
            print(f"\n✅ Verifikasi berhasil! Halo, {user}.")
            pilihan = get_command_input()

            if pilihan == "0":
                continue  # langsung verifikasi ulang
            elif pilihan == "1":
                nama_baru = input("🆕 Masukkan ID user baru: ").strip()
                if add_new_user(nama_baru):
                    print(f"✅ User '{nama_baru}' berhasil ditambahkan!")
                else:
                    print("❌ Gagal menambahkan user baru.")
            elif pilihan == "2":
                print("👋 Keluar dari sistem.")
                break
            else:
                print("❌ Pilihan tidak dikenali.")
        else:
            print("❌ Akses ditolak. Suara tidak dikenali.")

if __name__ == "__main__":
    run_verification_system()
