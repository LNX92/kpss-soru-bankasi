# KPSS Soru Bankası — Veri Sözleşmesi (schemaVersion 1)

Bu repo, Android uygulamasının çektiği **veri reposudur**. Uygulama yalnızca bu dosyaları okur.

Temel ilke: Soru metni ve soru görselleri ÖSYM'nin telif hakkı altındadır ve bu repoda **bulunmaz**.
Repo yalnızca şunları tutar:

- ÖSYM'nin resmî PDF adresleri (dokuman.osym.gov.tr),
- her sorunun PDF içindeki konumu (sayfa + dikdörtgen),
- resmî cevap anahtarı,
- konu etiketi, önem düzeyi,
- bu projede yazılan özgün çözüm açıklamaları.

Uygulama soruyu ÖSYM'nin kendi sunucusundan indirdiği PDF'ten kırparak gösterir.

Ham dosya adresi (varsayılan):
`https://raw.githubusercontent.com/LNX92/kpss-soru-bankasi/main/<yol>`
Yedek CDN: `https://cdn.jsdelivr.net/gh/LNX92/kpss-soru-bankasi@main/<yol>`

---

## 1. `manifest.json`

```json
{
  "schemaVersion": 1,
  "dataVersion": 2026113001,
  "generatedAt": "2026-11-30T12:00:00Z",
  "topics": { "path": "topics.json", "sha256": "…" },
  "exams": [
    {
      "id": "2024-23b07744996c",
      "year": 2024,
      "title": "2024 KPSS Lisans — Genel Yetenek",
      "level": "lisans",
      "kind": "gygk",
      "publication": "partial",
      "questionCount": 12,
      "solvedCount": 12,
      "areas": ["genel-yetenek", "genel-kultur"],
      "path": "exams/2024-23b07744996c.json",
      "sha256": "…",
      "bytes": 18234
    }
  ]
}
```

| Alan | Anlam |
|---|---|
| `dataVersion` | Tam sayı, her yayında artar. Uygulama kendi sürümünden büyükse günceller. |
| `level` | `lisans`, `onlisans`, `ortaogretim`, `karma` |
| `kind` | `gygk` (Genel Yetenek–Genel Kültür), `eb` (Eğitim Bilimleri), `oabt`, `alan` (A Grubu alan bilgisi), `dhbt`, `yabanci-dil`, `diger` |
| `publication` | `full`: ÖSYM kitapçığın tamamını yayımladı. `partial`: ÖSYM yalnızca %10'unu yayımladı. |
| `sha256` | Sınav dosyasının özeti. Değiştiyse uygulama dosyayı yeniden indirir. |

## 2. `exams/<id>.json`

```json
{
  "schemaVersion": 1,
  "id": "2024-23b07744996c",
  "year": 2024,
  "title": "2024 KPSS Lisans — Genel Yetenek-Genel Kültür",
  "level": "lisans",
  "kind": "gygk",
  "publication": "partial",
  "source": { "page": "https://www.osym.gov.tr/2024kpss-…", "name": "ÖSYM" },
  "docs": [
    { "id": "23b07744996c", "url": "https://dokuman.osym.gov.tr/pdfdokuman/2024/KPSS/LISANS/GYGK14072024.pdf",
      "sha1": "…", "bytes": 1234567, "pages": 32, "pageSize": [595.28, 864.57] }
  ],
  "tests": [
    { "index": 0, "name": "Genel Yetenek", "area": "genel-yetenek" },
    { "index": 1, "name": "Genel Kültür", "area": "genel-kultur" }
  ],
  "questions": [
    {
      "id": "2024-23b07744996c-0-001",
      "test": 0,
      "no": 1,
      "answer": "E",
      "cancelled": false,
      "crops": [ { "doc": "23b07744996c", "page": 2, "rect": [42.0, 118.0, 296.0, 290.0] } ],
      "subject": "turkce",
      "topic": "turkce.sozcukte-anlam",
      "difficulty": 1,
      "solution": {
        "short": "Boşluklara 'ara verir - önceliğini' uyar.",
        "steps": ["…", "…"],
        "tip": "Boşluk doldurmada önce cümlenin yargısını bul."
      }
    }
  ]
}
```

Kurallar:

- `page` 0 tabanlıdır. `rect` = `[x0, y0, x1, y1]`, PDF punto biriminde, sol üst köşe orijin, y aşağı doğru artar (PyMuPDF düzeni). Koordinatlar sayfanın CropBox'una göredir; Android `PdfRenderer` aynı kutuyu çizer.
- `crops` birden fazla parça içerebilir. İlk parça çoğu zaman ortak okuma parçasıdır ("23-25. soruları aşağıdaki metne göre cevaplayınız"). Parçalar yukarıdan aşağı sırayla alt alta çizilir.
- `crops` boşsa uygulama soru numarasını ve ilgili sayfayı tam sayfa gösterir.
- `answer` = `A`–`E` ya da `null`. ÖSYM'nin iptal ettiği soruda `cancelled: true` ve `answer: null` olur.
- `answerSource` (isteğe bağlı): `osym` = resmî cevap anahtarı; `solver` = ÖSYM anahtarı yayımlamamış (ör. 2016), cevap iki bağımsız çözümün uyuşmasıyla belirlendi. Uygulama `solver` cevaplarında "Resmî anahtar yok" notu gösterir.
- `solution` henüz yazılmadıysa `null` olur. Uygulama bu durumda "Çözüm hazırlanıyor" gösterir, cevap anahtarı yine çalışır.
- `difficulty`: 1 kolay, 2 orta, 3 zor (isteğe bağlı).
- `subject` ve `topic`, `topics.json` içindeki kimliklere başvurur. Bilinmiyorsa `null`.

## 3. `topics.json`

```json
{
  "schemaVersion": 1,
  "importanceLevels": [
    { "level": 5, "label": "Çok Sık Çıkar", "color": "#C62828" },
    { "level": 4, "label": "Sık Çıkar",     "color": "#EF6C00" },
    { "level": 3, "label": "Orta",          "color": "#F9A825" },
    { "level": 2, "label": "Az Çıkar",      "color": "#558B2F" },
    { "level": 1, "label": "Nadir Çıkar",   "color": "#1565C0" },
    { "level": 0, "label": "Hiç Çıkmadı",   "color": "#757575" }
  ],
  "areas":    [ { "id": "genel-yetenek", "name": "Genel Yetenek" } ],
  "subjects": [ { "id": "turkce", "name": "Türkçe", "area": "genel-yetenek" } ],
  "topics": [
    {
      "id": "turkce.paragraf",
      "subject": "turkce",
      "name": "Paragrafta Anlam",
      "stats": { "total": 312, "examsSeen": 21, "avgPerFullExam": 8.3, "firstSeen": 2006, "lastSeen": 2026, "share": 0.41 },
      "importance": { "level": 5, "label": "Çok Sık Çıkar", "note": "Tam yayımlanan her sınavda ortalama 8,3 soru." }
    }
  ]
}
```

Önem düzeyi konu bazında hesaplanır. Bir sorunun önem rozeti kendi konusunun düzeyidir.
Hesap `pipeline/importance.py` içindedir. Konunun tam yayımlanan sınavlardaki ortalama soru sayısı ve son yıllarda görülme sıklığı kullanılır.

## 4. Güncelleme akışı

1. Yeni sınav ya da yeni çözüm `exams/` altına eklenir veya güncellenir.
2. `python scripts/build_manifest.py` çalışır. Betik özetleri yeniden hesaplar ve `dataVersion` değerini artırır.
3. `python scripts/validate.py` şemayı doğrular. GitHub Actions bunu her push'ta da çalıştırır.
4. Uygulama günlük arka plan denetiminde yeni `dataVersion` değerini görür. Yalnızca `sha256` değeri değişen dosyaları indirir.
