"""Yerel embedding: Sentence-BERT ailesinden all-mpnet-base-v2 (ONNX), internet ve kota gerektirmez.

Gemini embedding'in ücretsiz katmanı günde 1000 metinle sınırlı olduğu için deneyde
benzerlik ölçümü bu modelle yapılır. Model dosyaları depoya girmez (modeller/ klasörü
.gitignore'da); indirme adımı README'de.

Hesap Sentence-Transformers ile aynıdır: belirteç vektörlerinin maskeli ortalaması,
sonra birim uzunluğa normalleştirme.
"""
from pathlib import Path

MODEL_ADI = "all-mpnet-base-v2"
EN_UZUN_BELIRTEC = 384  # modelin eğitimde kullandığı üst sınır


def ortalama_havuzla(cikti, maske):
    """[parti, belirteç, boyut] çıktıdan maskeli ortalama alır ve her satırı birim uzunluğa getirir."""
    import numpy as np
    maske = np.asarray(maske, dtype=np.float32)[..., None]
    toplam = (np.asarray(cikti, dtype=np.float32) * maske).sum(axis=1)
    ortalama = toplam / np.clip(maske.sum(axis=1), 1e-9, None)
    return ortalama / np.clip(np.linalg.norm(ortalama, axis=1, keepdims=True), 1e-12, None)


class YerelGomucu:
    model_adi = MODEL_ADI

    def __init__(self, klasor: Path, parti: int = 32):
        import onnxruntime
        from tokenizers import Tokenizer
        klasor = Path(klasor)
        self._oturum = onnxruntime.InferenceSession(str(klasor / "model.onnx"),
                                                    providers=["CPUExecutionProvider"])
        self._girdiler = {g.name for g in self._oturum.get_inputs()}
        self._belirtecleyici = Tokenizer.from_file(str(klasor / "tokenizer.json"))
        self._belirtecleyici.enable_truncation(EN_UZUN_BELIRTEC)
        self._belirtecleyici.enable_padding()
        self._parti = parti

    def gom(self, metinler: list[str]) -> list[list[float]]:
        import numpy as np
        sonuc = []
        for bas in range(0, len(metinler), self._parti):
            kodlar = self._belirtecleyici.encode_batch(metinler[bas:bas + self._parti])
            kimlik = np.array([k.ids for k in kodlar], dtype=np.int64)
            maske = np.array([k.attention_mask for k in kodlar], dtype=np.int64)
            girdi = {"input_ids": kimlik, "attention_mask": maske}
            if "token_type_ids" in self._girdiler:
                girdi["token_type_ids"] = np.zeros_like(kimlik)
            cikti = self._oturum.run(None, {k: v for k, v in girdi.items() if k in self._girdiler})[0]
            sonuc += ortalama_havuzla(cikti, maske).tolist()
        return sonuc
