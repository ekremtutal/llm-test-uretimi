"""Depo içindeki taşınabilir llama.cpp sunucusunu başlatır."""
from pathlib import Path
import subprocess

KOK = Path(__file__).resolve().parents[1]
def sunucu_komutu():
    klasor = KOK / ".yerel-model"
    arac = klasor / "bin" / "llama-server.exe"
    model = klasor / "model.gguf"
    if not arac.is_file() or not model.is_file():
        raise SystemExit("Model dosyaları bulunamadı. Önce tools/model_indir.ps1 çalıştırın.")
    return [str(arac), "-m", str(model), "--host", "127.0.0.1", "--port", "18197",
                                      "--alias", "qwen2.5-1.5b-instruct-q4_k_m", "-c", "4096",
                                      "-t", "6", "-np", "1", "--log-disable"]

if __name__ == "__main__":
    raise SystemExit(subprocess.call(sunucu_komutu()))
