"""Bir Firefox gereksiniminden zero-shot testler üretir (Python standart kitaplığı)."""

import argparse
from datetime import datetime, timezone
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from uuid import uuid4


KOK = Path(__file__).resolve().parents[1]


def json_metni(veri):
    return json.dumps(veri, ensure_ascii=False, indent=2) + "\n"


def atomik_yaz(yol, metin):
    yol.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=yol.parent, delete=False) as dosya:
        gecici = Path(dosya.name)
        try:
            dosya.write(metin.encode("utf-8"))
        except BaseException:
            dosya.close()
            gecici.unlink(missing_ok=True)
            raise
    try:
        os.replace(gecici, yol)
    finally:
        gecici.unlink(missing_ok=True)


def istem_hazirla(kimlik, kok):
    if not re.fullmatch(r"BM-[0-9]{2,}", kimlik):
        raise ValueError("Gereksinim kimliği BM-01 biçiminde olmalıdır.")
    kayitlar = json.loads((kok / "data/gereksinimler.json").read_text(encoding="utf-8-sig"))
    eslesen = [k for k in kayitlar if k["id"] == kimlik]
    if len(eslesen) != 1:
        raise ValueError(f"{kimlik} için gereksinim dosyasında tam bir kayıt olmalıdır; bulunan: {len(eslesen)}.")
    girdi = {"id": kimlik, "metin": eslesen[0]["metin"]}
    sablon = (kok / "prompts/zero_shot.txt").read_text(encoding="utf-8").rstrip()
    return sablon.replace("{{GEREKSINIM}}", json_metni(girdi).rstrip()) + "\n"


def sonucu_dogrula(ham, kimlik):
    try:
        sonuc = json.loads(ham)
    except ValueError as hata:
        raise ValueError("Model yanıtı geçerli JSON değil.") from hata
    if not isinstance(sonuc, dict) or sonuc.get("gereksinim_id") != kimlik:
        raise ValueError("Model yanıtındaki gereksinim kimliği girişle eşleşmiyor.")
    if sonuc.get("yontem") != "zero_shot":
        raise ValueError("Yanıtın yontem alanı zero_shot olmalıdır.")
    testler = sonuc.get("testler")
    if not isinstance(testler, list) or not testler:
        raise ValueError("Yanıt en az bir test içermelidir.")
    alanlar = ("test_id", "on_kosul", "islem", "beklenen_sonuc")
    for sira, test in enumerate(testler, 1):
        if not isinstance(test, dict) or any(not isinstance(test.get(a), str) or not test[a].strip() for a in alanlar):
            raise ValueError(f"{sira}. testte zorunlu metin alanları eksik veya boş.")
        if test["test_id"] != f"{kimlik}-T{sira:02}":
            raise ValueError(f"{sira}. testin kimliği gereksinim ve sıra ile eşleşmiyor.")
    return sonuc


def ollama_yaniti(istem, model):
    baglanti = http.client.HTTPConnection("127.0.0.1", 11434, timeout=180)
    try:
        istek = {"model": model, "prompt": istem, "stream": False, "format": "json",
                 "options": {"temperature": 0}}
        baglanti.request("POST", "/api/generate", json_metni(istek).encode(), {"Content-Type": "application/json"})
        yanit = baglanti.getresponse()
        belge = json.loads(yanit.read())
        if yanit.status != 200 or not belge.get("done") or not isinstance(belge.get("response"), str):
            raise ValueError(f"Ollama yanıtı tamamlanamadı (HTTP {yanit.status}): {belge.get('error', '')}")
        return belge["response"], belge.get("model") or model
    except (OSError, http.client.HTTPException) as hata:
        raise ValueError("Yerel Ollama servisine ulaşılamadı. Ollama'yı başlatıp yeniden deneyin.") from hata
    finally:
        baglanti.close()


def codex_yaniti(istem, model):
    arac = shutil.which("codex")
    if not arac:
        raise ValueError("Codex CLI bulunamadı. dosya sağlayıcısını veya yerel Ollama'yı kullanabilirsiniz.")
    with tempfile.TemporaryDirectory(prefix="test-uretimi-") as dizin:
        sonuc_yolu = Path(dizin) / "yanit.txt"
        komut = [arac, "exec", "--ephemeral", "--sandbox", "read-only", "--skip-git-repo-check",
                 "--output-last-message", str(sonuc_yolu)]
        if model:
            komut.extend(["--model", model])
        islem = subprocess.run([*komut, "-"], cwd=dizin, input=istem.encode(), capture_output=True, timeout=240)
        hata_metni = islem.stderr.decode("utf-8", errors="replace")
        if islem.returncode or not sonuc_yolu.is_file():
            hata_satirlari = hata_metni.strip().splitlines()
            son_satir = hata_satirlari[-1][:300] if hata_satirlari else "Çıktı dosyası oluşmadı."
            raise ValueError(f"Codex çağrısı tamamlanamadı (kod {islem.returncode}). {son_satir}")
        bildirilen = re.search(r"^model:\s*([^\r\n]+)", hata_metni, re.MULTILINE)
        model_adi = model or (bildirilen.group(1).strip() if bildirilen else "Codex varsayılan modeli (kimlik bildirilmedi)")
        return sonuc_yolu.read_text(encoding="utf-8-sig"), model_adi


def ayarlar(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("gereksinim", help="Örneğin BM-01")
    cli.add_argument("--saglayici", choices=("ollama", "codex", "dosya", "yerel"))
    cli.add_argument("--yontem", choices=("zero_shot", "ghl"), default="zero_shot")
    cli.add_argument("--model", help="Model adı; dosya ile içe aktarımda zorunlu")
    cli.add_argument("--istem-yaz", type=Path, help="Modeli çağırmadan aynı istemi dosyaya yaz")
    cli.add_argument("--yanit-dosyasi", type=Path, help="Başka bir oturumda üretilmiş ham model yanıtı")
    cli.add_argument("--kullanilan-istem", type=Path, help="Dış oturuma verilen istem dosyası")
    return cli.parse_args(argv)


def calistir(secim, kok=KOK):
    kimlik = secim.gereksinim
    istem = istem_hazirla(kimlik, kok)
    if secim.saglayici == "yerel" or secim.yontem == "ghl":
        from hafta2 import uret
        if secim.saglayici not in (None, "yerel") or any((secim.istem_yaz, secim.yanit_dosyasi, secim.kullanilan_istem, secim.model)):
            raise ValueError("GHL ve yerel deney için --saglayici yerel kullanın. Model yerel sunucuda sabittir.")
        kayitlar = json.loads((kok / "data/gereksinimler.json").read_text(encoding="utf-8-sig"))
        girdi = next(k for k in kayitlar if k["id"] == kimlik)
        uret(kok, girdi, secim.yontem)
        ana = kok / "runs" / kimlik
        return (ana / "ghl" if secim.yontem == "ghl" else ana) / "sonuc.json"
    if secim.istem_yaz:
        atomik_yaz(secim.istem_yaz, istem)
        return secim.istem_yaz

    saglayici = secim.saglayici
    if not saglayici:
        saglayici = next((ad for ad in ("ollama", "codex") if shutil.which(ad)), None)
    if saglayici is None:
        raise ValueError("Ollama veya Codex CLI bulunamadı. --istem-yaz ile istemi dışa aktarabilirsiniz.")
    if saglayici == "dosya":
        if not (secim.yanit_dosyasi and secim.model and secim.kullanilan_istem):
            raise ValueError("Dosyadan aktarım için --model, --yanit-dosyasi ve --kullanilan-istem gerekir.")
        if secim.kullanilan_istem.read_text(encoding="utf-8-sig") != istem:
            raise ValueError("Dış oturumda kullanılan istem güncel gereksinim istemiyle eşleşmiyor.")
    elif secim.yanit_dosyasi or secim.kullanilan_istem:
        raise ValueError("Dosyadan aktarım için --saglayici dosya seçin.")

    zaman = datetime.now(timezone.utc)
    ust = kok / "runs" / kimlik
    dizin = ust / "gecmis" / (zaman.strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8])
    dizin.mkdir(parents=True, exist_ok=False)
    bilgi = {"gereksinim_id": kimlik, "baslangic_utc": zaman.isoformat(), "saglayici": saglayici,
             "model": secim.model, "yontem": "zero_shot", "istem_sha256": hashlib.sha256(istem.encode()).hexdigest()}
    atomik_yaz(dizin / "istem.txt", istem)
    try:
        if saglayici == "ollama":
            bilgi["model"] = secim.model or "llama3.2:3b"
            ham, bilgi["model"] = ollama_yaniti(istem, bilgi["model"])
        elif saglayici == "codex":
            ham, bilgi["model"] = codex_yaniti(istem, secim.model)
        else:
            ham = secim.yanit_dosyasi.read_bytes().decode("utf-8-sig")
        atomik_yaz(dizin / "ham_yanit.txt", ham)
        sonuc = sonucu_dogrula(ham, kimlik)
        metin = json_metni(sonuc)
        atomik_yaz(dizin / "sonuc.json", metin)
        bilgi.update(durum="basarili", sonuc_sha256=hashlib.sha256(metin.encode()).hexdigest())
        atomik_yaz(dizin / "oturum.json", json_metni(bilgi))
        atomik_yaz(ust / "sonuc.json", metin)
    except (ValueError, OSError, subprocess.SubprocessError) as hata:
        bilgi.update(durum="hata", aciklama=str(hata))
        atomik_yaz(dizin / "oturum.json", json_metni(bilgi))
        raise ValueError(f"{hata}\nDeneme kaydı: {dizin}") from hata
    return ust / "sonuc.json"


def main():
    try:
        print(calistir(ayarlar()))
    except (ValueError, OSError) as hata:
        print(f"Hata: {hata}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
