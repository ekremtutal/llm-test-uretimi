"""Rapordaki çizim şekillerini (sistem bileşenleri ve GHL+ akışı) PNG olarak üretir.

Çalıştırma: python3 tools/rapor/sekiller.py  ->  docs/rapor/sekiller/mimari.png, akis.png
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

KLASOR = Path(__file__).resolve().parents[2] / "docs" / "rapor" / "sekiller"
plt.rcParams.update({"font.family": "Liberation Serif", "font.size": 11})

KUTU = {"ana": ("#DCE6F2", "#1F4E79"), "yeni": ("#FCE4D6", "#C55A11"), "veri": ("#F2F2F2", "#595959")}


def kutu(ax, x, y, w, h, metin, tur="ana", boyut=10.5):
    dolgu, cizgi = KUTU[tur]
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.05",
                                fc=dolgu, ec=cizgi, lw=1.3))
    ax.text(x, y, metin, ha="center", va="center", fontsize=boyut, linespacing=1.25)


def ok(ax, a, b, metin=None, kayma=(0, 0)):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=13, lw=1.2, color="#404040",
                                 shrinkA=2, shrinkB=2))
    if metin:
        ax.text((a[0] + b[0]) / 2 + kayma[0], (a[1] + b[1]) / 2 + kayma[1], metin, fontsize=9, ha="center",
                va="center", color="#404040", style="italic")


def tuval(w, h):
    fig, ax = plt.subplots(figsize=(w, h), dpi=200)
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def mimari():
    fig, ax = tuval(10, 5.6)
    kutu(ax, 1.4, 4.6, 2.3, 0.9, "Gereksinim belgesi\n(Mozilla wiki)", "veri")
    kutu(ax, 1.4, 1.2, 2.3, 0.9, "Truth senaryolar\n(Mozilla arşivi, 21)", "veri")
    kutu(ax, 4.6, 4.6, 2.7, 1.1, "Üretim bileşeni\nzero-shot · GHL · GHL-F\n(Claude Haiku)")
    kutu(ax, 4.6, 2.9, 2.7, 1.1, "Eleme bileşeni (GHL+)\n3a tekilleştirme\n3b dayanak kontrolü", "yeni")
    kutu(ax, 4.6, 1.2, 2.7, 0.9, "Embedding\n(all-mpnet-base-v2, yerel)")
    kutu(ax, 8.2, 2.9, 2.6, 1.1, "Ölçüm bileşeni\nkosinüs ≥ θ → eşleşme\nprecision · recall · F1")
    kutu(ax, 8.2, 4.6, 2.6, 0.9, "Kayıt klasörü\nistem · yanıt · süre · token", "veri")
    kutu(ax, 8.2, 1.2, 2.6, 0.9, "Sonuç dosyaları\nve web arayüzü", "veri")
    ok(ax, (2.55, 4.6), (3.25, 4.6))
    ok(ax, (4.6, 4.05), (4.6, 3.45), "GHL-F çıktısı", (0.75, 0))
    ok(ax, (5.95, 4.6), (6.9, 4.6))
    ok(ax, (4.6, 1.65), (4.6, 2.35), "vektörler", (0.6, 0))
    ok(ax, (2.55, 1.2), (3.25, 1.2))
    ok(ax, (5.95, 2.9), (6.9, 2.9))
    ok(ax, (5.95, 1.35), (6.9, 2.45))
    ok(ax, (8.2, 2.35), (8.2, 1.65))
    fig.savefig(KLASOR / "mimari.png", bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)


def akis():
    fig, ax = tuval(6.4, 8.6)
    x = 3.2
    adimlar = [
        (8.0, "Gereksinim belgesi", "veri", 0.7),
        (6.85, "Adım 1: Test tasarım tekniklerini çıkar\n(ISO/IEC/IEEE 29119-4)", "ana", 0.9),
        (5.6, "Adım 2: Her teknik için senaryo üret\n+ fonksiyon kombinasyonu senaryoları (GHL-F)", "ana", 0.9),
        (4.3, "Adım 3a: Anlamsal tekilleştirme\nkosinüs ≥ τ = 0,90 → tekrar, elenir", "yeni", 0.9),
        (3.0, "Adım 3b: Dayanak kontrolü (20'li gruplar)\nbelgede dayanağı yok → elenir\nkarar yok → korunur", "yeni", 1.05),
        (1.7, "GHL+ senaryoları", "veri", 0.7),
    ]
    for y, metin, tur, h in adimlar:
        kutu(ax, x, y, 5.6, h, metin, tur, 10.5)
    for (y1, _, _, h1), (y2, _, _, h2) in zip(adimlar, adimlar[1:]):
        ok(ax, (x, y1 - h1 / 2), (x, y2 + h2 / 2))
    fig.savefig(KLASOR / "akis.png", bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)


if __name__ == "__main__":
    KLASOR.mkdir(parents=True, exist_ok=True)
    mimari()
    akis()
    print("şekiller:", sorted(p.name for p in KLASOR.glob("*.png")))
