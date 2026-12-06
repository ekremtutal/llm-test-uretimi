"""Yerel model ve web uygulamasını birlikte başlatır."""
import http.client
import subprocess
import sys
import time
from model_baslat import KOK, sunucu_komutu

def hazir():
    bag = http.client.HTTPConnection("127.0.0.1", 18197, timeout=1)
    try:
        bag.request("GET", "/health")
        return bag.getresponse().status == 200
    except (OSError, http.client.HTTPException):
        return False
    finally:
        bag.close()

def main():
    islem = None
    try:
        if not hazir():
            islem = subprocess.Popen(sunucu_komutu())
            print("Yerel model yükleniyor…", flush=True)
            for _ in range(120):
                if islem.poll() is not None:
                    raise SystemExit("Model sunucusu başlatılamadı.")
                if hazir():
                    break
                time.sleep(0.5)
            else:
                raise SystemExit("Yerel model zamanında hazır olmadı.")
        return subprocess.call([sys.executable, str(KOK / "app/arayuz.py"), *sys.argv[1:]])
    finally:
        if islem is not None and islem.poll() is None:
            islem.terminate()
            islem.wait()

if __name__ == "__main__":
    raise SystemExit(main())
