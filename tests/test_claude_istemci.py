import json
from pathlib import Path
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from claude_istemci import ClaudeIstemci


class Sonuc:
    def __init__(self, stdout="", returncode=0, stderr=""):
        self.stdout, self.returncode, self.stderr = stdout, returncode, stderr


def cli_yaniti(result, structured=None, hata=False, model="claude-haiku-5-5"):
    govde = {"type": "result", "is_error": hata, "result": result, "stop_reason": "end_turn",
             "usage": {"input_tokens": 5, "output_tokens": 9},
             "modelUsage": {model: {"inputTokens": 5, "outputTokens": 9}}}
    if structured is not None:
        govde["structured_output"] = structured
    return Sonuc(json.dumps(govde))


class Kaydedici:
    def __init__(self, *sonuclar):
        self.sonuclar, self.cagrilar = list(sonuclar), []

    def __call__(self, komut, **kw):
        self.cagrilar.append((komut, kw))
        sonuc = self.sonuclar.pop(0)
        if isinstance(sonuc, BaseException):
            raise sonuc
        return sonuc


class SahteGomucu:
    def __init__(self):
        self.gelen = None

    def gom(self, metinler):
        self.gelen = metinler
        return [[1.0, 0.0] for _ in metinler]


SEMA = {"type": "object", "properties": {"testler": {"type": "array"}}, "required": ["testler"]}


class ClaudeIstemciTesti(unittest.TestCase):
    def test_semali_uretim_komutu_ve_yaniti(self):
        calistir = Kaydedici(cli_yaniti("yok sayılır", structured={"testler": [{"aciklama": "a"}]}))
        metin, kullanim = ClaudeIstemci(SahteGomucu(), calistir=calistir).uret("istem metni", SEMA)
        komut, kw = calistir.cagrilar[0]
        self.assertEqual(komut[:2], ["claude", "-p"])
        self.assertEqual(komut[komut.index("--model") + 1], "haiku")
        self.assertEqual(komut[komut.index("--tools") + 1], "")
        self.assertEqual(json.loads(komut[komut.index("--json-schema") + 1]), SEMA)
        self.assertIn("--system-prompt", komut)
        self.assertEqual(kw["input"], "istem metni")
        self.assertEqual(json.loads(metin), {"testler": [{"aciklama": "a"}]})
        self.assertEqual(kullanim["modelVersion"], "claude-haiku-5-5")
        self.assertEqual(kullanim["finishReason"], "end_turn")
        self.assertEqual(kullanim["output_tokens"], 9)

    def test_semasiz_uretimde_sema_gonderilmez(self):
        calistir = Kaydedici(cli_yaniti("düz metin"))
        metin, _ = ClaudeIstemci(SahteGomucu(), calistir=calistir).uret("x")
        self.assertNotIn("--json-schema", calistir.cagrilar[0][0])
        self.assertEqual(metin, "düz metin")

    def test_cli_hata_bildirirse_acik_hata(self):
        calistir = Kaydedici(cli_yaniti("usage limit reached", hata=True))
        with self.assertRaises(RuntimeError) as hata:
            ClaudeIstemci(SahteGomucu(), calistir=calistir).uret("x")
        self.assertIn("usage limit reached", str(hata.exception))

    def test_cikis_kodu_sifir_degilse_acik_hata(self):
        calistir = Kaydedici(Sonuc("", returncode=1, stderr="giriş yapılmamış"))
        with self.assertRaises(RuntimeError) as hata:
            ClaudeIstemci(SahteGomucu(), calistir=calistir).uret("x")
        self.assertIn("giriş yapılmamış", str(hata.exception))

    def test_zaman_asimi_acik_hata(self):
        calistir = Kaydedici(subprocess.TimeoutExpired("claude", 600))
        with self.assertRaises(RuntimeError):
            ClaudeIstemci(SahteGomucu(), calistir=calistir).uret("x")

    def test_gom_embedding_istemcisine_devredilir(self):
        gomucu = SahteGomucu()
        self.assertEqual(ClaudeIstemci(gomucu, calistir=Kaydedici()).gom(["a", "b"]), [[1.0, 0.0]] * 2)
        self.assertEqual(gomucu.gelen, ["a", "b"])

    def test_sistem_istemi_sema_aracini_yasaklamaz(self):
        # 2026-12-23: "Do not use any tools" yazınca Haiku şemalı yanıt aracını reddetti
        # (ghl-adim2-14/21/27). Araçlar zaten --tools "" ile kapalı; istem yasak koymamalı.
        calistir = Kaydedici(cli_yaniti("x"))
        ClaudeIstemci(SahteGomucu(), calistir=calistir).uret("x", SEMA)
        komut = calistir.cagrilar[0][0]
        self.assertNotIn("tool", komut[komut.index("--system-prompt") + 1].lower())

    def test_model_adi(self):
        self.assertEqual(ClaudeIstemci(SahteGomucu(), calistir=Kaydedici()).model_adi, "claude-haiku")


if __name__ == "__main__":
    unittest.main()
