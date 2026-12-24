# Ekler

## Ek-1. Truth Senaryo Kümesi

Bu ekte, deneyde doğru cevap olarak kullanılan insan yazımı senaryolar ve ayıklama sırasında dışlanan satırlar verilmektedir. Senaryolar Mozilla arşivindeki test matrisinden özgün İngilizce metinleriyle alınmıştır.

[[TABLO:ek_truth]]

[[TABLO:ek_dislanan]]

## Ek-2. Uygulamanın Kaynak Kodu ve Deney Kayıtları

Uygulamanın kaynak kodu, istem metinleri, veri ve bütün deney kayıtları proje deposunda bulunmaktadır. Başlıca klasörler şunlardır:

- `src/`: model istemcileri (`claude_istemci.py`, `gemini.py`, `yerel_gomucu.py`), yöntemler (`yontemler.py`), GHL+ eleme adımı (`eleme.py`) ve ölçüm (`olcum.py`).
- `tools/deney.py`: deneyi çalıştıran komut; `tools/mozilla_veri.py`: veriyi indirip ayıklayan komut; `tools/rapor/`: bu raporun tablolarını, grafiklerini ve Word dosyasını üreten betikler.
- `prompts/makale/`: deneyde kullanılan istem metinleri.
- `data/mozilla/bookmarks/`: gereksinim belgesi, truth senaryolar ve ayıklama notu.
- `deney/claude/`: her koşunun istemleri, ham model yanıtları, çağrı süreleri ve token kullanımları, üretilen senaryolar, eleme kararları ve özet sonuç dosyaları.
- `deney/gemini/`: Gemini ile yapılan ve kota sınırı nedeniyle yarım kalan ilk denemenin kayıtları.
- `tests/`: birim testleri (`python3 -m unittest discover -s tests`).

Deney, kurulum adımları `README.md` dosyasında anlatıldıktan sonra `python3 tools/deney.py --uretici claude --kosu 3` komutuyla yeniden çalıştırılabilir. Kayıtlı yanıtlar bulunduğu sürece model yeniden çağrılmaz; bu sayede raporlanan sayılar aynı kayıtlardan tekrar üretilebilir.
