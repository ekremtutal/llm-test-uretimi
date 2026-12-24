"""Claude ile test üretimi: Claude Code komut satırı (`claude -p`) üzerinden.

API anahtarı gerekmez; komut, oturumun açık olduğu Claude hesabının
(abonelik) kullanım hakkını kullanır. Claude'un embedding modeli olmadığı için
gom() çağrıları verilen embedding istemcisine (Gemini) devredilir.

Not: Claude Code komut satırında sıcaklık (temperature) ayarlanamaz; koşular
arasındaki fark bu yüzden 3 koşunun ortalama ± sapmasıyla raporlanır.
"""
import json
import subprocess
import tempfile

MODEL = "haiku"
SISTEM_ISTEMI = "Follow the user's instructions exactly and answer in the requested JSON format."
ZAMAN_ASIMI = 600  # sn; uzun gereksinim metninde bile tek çağrı birkaç dakikayı geçmez


class ClaudeIstemci:
    model_adi = f"claude-{MODEL}"

    def __init__(self, gomucu, calistir=subprocess.run):
        self._gomucu = gomucu
        self.gom_modeli = getattr(gomucu, "model_adi", None) or getattr(gomucu, "gom_modeli", "bilinmiyor")
        self._calistir = calistir
        # Boş bir klasörde çalışılır: depodaki CLAUDE.md gibi dosyalar isteme karışmaz.
        self._klasor = tempfile.mkdtemp(prefix="claude-uretim-")

    def _komut(self, sema: dict | None) -> list[str]:
        komut = ["claude", "-p", "--model", MODEL, "--output-format", "json", "--tools", "",
                 "--system-prompt", SISTEM_ISTEMI, "--no-session-persistence",
                 "--strict-mcp-config", "--setting-sources", ""]
        if sema is not None:
            komut += ["--json-schema", json.dumps(sema, ensure_ascii=False)]
        return komut

    def uret(self, istem: str, sema: dict | None = None) -> tuple[str, dict]:
        """Gemini istemcisiyle aynı arayüz: (metin, kullanım) döner."""
        try:
            sonuc = self._calistir(self._komut(sema), input=istem, capture_output=True, text=True,
                                   timeout=ZAMAN_ASIMI, cwd=self._klasor)
        except subprocess.TimeoutExpired as hata:
            raise RuntimeError(f"Claude çağrısı {ZAMAN_ASIMI} sn içinde bitmedi.") from hata
        try:
            govde = json.loads(sonuc.stdout)
        except ValueError:
            govde = None
        if sonuc.returncode != 0 or not isinstance(govde, dict) or govde.get("is_error"):
            neden = (govde or {}).get("result") if isinstance(govde, dict) else None
            raise RuntimeError(f"Claude çağrısı başarısız: {(neden or sonuc.stderr or sonuc.stdout)[:300]}")
        if govde.get("structured_output") is not None:
            metin = json.dumps(govde["structured_output"], ensure_ascii=False)
        else:
            metin = govde.get("result") or ""
        kullanim = dict(govde.get("usage") or {})
        kullanim["modelVersion"] = ",".join(govde.get("modelUsage") or {}) or self.model_adi
        kullanim["finishReason"] = govde.get("stop_reason")
        return metin, kullanim

    def gom(self, metinler: list[str]) -> list[list[float]]:
        return self._gomucu.gom(metinler)
