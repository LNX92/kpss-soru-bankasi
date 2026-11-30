# KPSS Soru Bankası — Veri Reposu

Bu repo, **KPSS Soru Bankası** Android uygulamasının çektiği veriyi tutar:
ÖSYM'nin yayımladığı bütün KPSS soru kitapçıklarındaki soruların konumu, resmî cevap anahtarı,
konu etiketi, önem düzeyi ve bu projede yazılmış özgün çözümler.

> **Telif notu.** KPSS soruları ÖSYM'nin telif hakkı altındadır
> ("Bu soruların telif hakları ÖSYM'ye aittir…"). Bu repo soru metni ya da soru görseli **içermez**.
> Uygulama her soruyu ÖSYM'nin kendi sunucusundaki resmî PDF'ten (dokuman.osym.gov.tr) indirir
> ve yalnızca cihazda, kişisel çalışma amacıyla kırparak gösterir. Repodaki çözüm açıklamaları,
> konu etiketleri ve istatistikler bu projenin özgün çalışmasıdır.

## Kapsam

- Kaynak: ÖSYM › Sınav Soru ve Cevapları arşivindeki bütün KPSS kayıtları (2006–2026).
- ÖSYM 2006–2013 ve 2016 kitapçıklarının **tamamını**, 2014'ten sonraki yılların (2016 hariç) yalnızca **%10'unu** yayımlamıştır.
  Uygulama bu ayrımı her sınavda gösterir. Yayımlanmamış soruların resmî bir kaynağı yoktur ve bu repoda yer almaz.
- Oturumlar: Genel Yetenek–Genel Kültür (Lisans, Ön Lisans, Ortaöğretim), Eğitim Bilimleri, ÖABT branşları,
  A Grubu alan bilgisi testleri, DHBT, Yabancı Dil (2006–2012).
- Güncel toplamlar `manifest.json` → `totals` alanındadır.

## Dosyalar

| Yol | İçerik |
|---|---|
| `manifest.json` | Veri sürümü (`dataVersion`), sınav listesi, her dosyanın sha256 özeti |
| `topics.json` | Alan → ders → konu ağacı, konu istatistikleri ve önem düzeyleri |
| `exams/<id>.json` | Bir sınav kitapçığının soruları (konum, cevap, konu, çözüm) |
| `SCHEMA.md` | Veri sözleşmesi (uygulama bu sözleşmeye göre okur) |
| `scripts/build_manifest.py` | Manifesti yeniden üretir, `dataVersion` değerini artırır |
| `scripts/validate.py` | Şema ve telif kuralı denetimi (GitHub Actions her push'ta çalıştırır) |

## Önem düzeyleri (en çok çıkan / hiç çıkmayan)

Her konuya, tam yayımlanan sınavlardaki ortalama payına göre bir düzey verilir:

| Düzey | Etiket | Anlamı (60 soruluk testte yaklaşık) |
|---|---|---|
| 5 | Çok Sık Çıkar | her sınavda ~5 soru ve üstü |
| 4 | Sık Çıkar | ~2,5–5 soru |
| 3 | Orta | ~1–2,5 soru |
| 2 | Az Çıkar | iki sınavda bir civarı |
| 1 | Nadir Çıkar | ara sıra |
| 0 | Hiç Çıkmadı | yayımlanan sorularda hiç yok |

%10 örneklem yılları daha düşük ağırlıkla hesaba katılır. 8 yıldan uzun süredir görülmeyen konu bir düzey düşer.
Hesap: ana projedeki `pipeline/importance.py`.

## Güncelleme nasıl yapılır?

1. Yeni sınav ya da çözüm, ana projedeki boru hattıyla (`pipeline/`) üretilip `exams/` altına yazılır.
2. `python scripts/build_manifest.py` çalıştırılır. Betik `dataVersion` değerini artırır.
3. `python scripts/validate.py` hatasız bitmelidir.
4. Commit + push. Uygulama günlük denetimde yeni sürümü görür ve yalnızca değişen dosyaları indirir.

Yeni yılın kitapçığı ÖSYM'de yayımlandığında boru hattı sırası:

```bash
python pipeline/crawl.py           # ÖSYM arşivini tara
python pipeline/download.py        # yeni PDF'leri indir
python pipeline/segment.py         # soruları ve cevap anahtarını çıkar
python pipeline/assemble.py        # sınav kayıtlarını oluştur
python pipeline/prepare_batches.py # çözülmemiş sorular için iş paketleri
# … çözümler data/solutions/ altına yazılır …
python pipeline/publish.py         # repo/ altına yayımla (soru metni çıkarılır)
```
