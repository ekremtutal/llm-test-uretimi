"""Makaledeki değerlendirme: embedding kosinüs benzerliği ve eşikle eşleşme.

A = truth sayısı, B = üretilen sayı, C = en az bir üretilen testle eşleşen truth sayısı,
D = en az bir truth ile eşleşen üretilen test sayısı. precision = D/B, recall = C/A.
"""
import math

try:  # numpy varsa binlerce testte hesap saniyeler sürer; yoksa saf Python yolu çalışır
    import numpy as _np
except ImportError:
    _np = None


def kosinus(a: list[float], b: list[float]) -> float:
    pay = sum(x * y for x, y in zip(a, b))
    payda = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return pay / payda if payda else 0.0


def birim_matris(vektorler: list):
    """numpy dizisi: her satır birim uzunlukta (sıfır vektör sıfır kalır)."""
    m = _np.asarray(vektorler, dtype=_np.float64)
    norm = _np.linalg.norm(m, axis=1, keepdims=True)
    return _np.divide(m, norm, out=_np.zeros_like(m), where=norm > 0)


def benzerlik_matrisi(uretilen_vek: list, truth_vek: list) -> list[list[float]]:
    """Satır: üretilen test, sütun: truth testi."""
    if _np is not None and len(uretilen_vek) and len(truth_vek):
        return (birim_matris(uretilen_vek) @ birim_matris(truth_vek).T).tolist()
    return [[kosinus(u, t) for t in truth_vek] for u in uretilen_vek]


def matristen_degerlendir(matris: list[list[float]], truth_sayisi: int, esik: float) -> dict:
    # Kayan nokta yuvarlaması tam eşikteki çifti kaçırmasın diye çok küçük tolerans kullanılır.
    sinir = esik - 1e-9
    A, B = truth_sayisi, len(matris)
    C = sum(1 for j in range(A) if any(satir[j] >= sinir for satir in matris))
    D = sum(1 for satir in matris if any(s >= sinir for s in satir))
    precision = D / B if B else 0.0
    recall = C / A if A else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"A": A, "B": B, "C": C, "D": D, "precision": precision, "recall": recall, "f1": f1,
            "bos_cikti": B == 0}


def degerlendir(uretilen_vek: list, truth_vek: list, esik: float) -> dict:
    return matristen_degerlendir(benzerlik_matrisi(uretilen_vek, truth_vek), len(truth_vek), esik)
