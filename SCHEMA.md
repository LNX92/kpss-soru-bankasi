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

---

## 5. `generated/` — günlük üretilen sorular

ÖSYM sorularından farklı olarak bu sorular **özgündür** ve metinleriyle birlikte bu repoda tutulur. Ev sunucusundaki Claude Code CLI her gün yeni sorular üretir, bağımsız bir ikinci çağrıyla çözdürüp doğrular ve buraya yazar. Tek ortak havuzdur; uygulama oradan çeker ve kullanıcının hedefine / zayıf konularına göre seçer.

### `generated/index.json`

```json
{
  "schemaVersion": 1,
  "updatedAt": "2026-12-01T04:41:07Z",
  "days": [
    { "date": "2026-12-01", "path": "generated/2026/2026-12-01.json", "sha256": "…64 hex…", "count": 40 }
  ]
}
```

- `days` tarihe göre **artan** sıralıdır; her tarih bir kez geçer. `path` depo köküne görecedir.
- `sha256` gün dosyasının baytlarının özetidir; değişince uygulama o günü yeniden indirir. `count` gün dosyasındaki soru sayısıdır.
- Hiç üretim yapılmadıysa `days` boş listedir.

### `generated/YYYY/YYYY-MM-DD.json`

```json
{
  "schemaVersion": 1,
  "date": "2026-12-01",
  "generatedAt": "2026-12-01T04:41:07Z",
  "model": "claude-opus-5-5",
  "questions": [
    {
      "id": "g-20261201-001",
      "subject": "matematik",
      "topic": "matematik.uslu-koklu",
      "difficulty": 2,
      "scopes": [
        { "kind": "gygk", "level": "lisans", "area": "genel-yetenek" },
        { "kind": "gygk", "level": "onlisans", "area": "genel-yetenek" },
        { "kind": "gygk", "level": "ortaogretim", "area": "genel-yetenek" }
      ],
      "passage": "İsteğe bağlı ortak metin.\n\nParagraflar arasında boş satır.",
      "items": ["I. …", "II. …", "III. …"],
      "table": { "columns": ["Yıl", "Satış"], "rows": [["2023", "120"], ["2024", "150"]] },
      "stem": "Soru kökü; vurgulu olumsuzluk __değildir__, kalın **önemli**.",
      "options": { "A": "…", "B": "…", "C": "…", "D": "…", "E": "…" },
      "answer": "C",
      "solution": { "short": "Kısa çözüm.", "steps": ["Adım 1", "Adım 2"], "tip": "İpucu." },
      "verify": { "blindAnswer": "C", "agree": true }
    }
  ]
}
```

| Alan | Anlam |
|---|---|
| `id` | `g-YYYYMMDD-NNN` (gün içinde 001'den artar). ÖSYM kimlikleriyle (`2024-23b07744996c-0-001`) çakışmaz. Depo genelinde tekildir. |
| `subject`, `topic` | `topics.json` kimlikleri; konu o dersin konusu olmalıdır. |
| `difficulty` | 1 kolay, 2 orta, 3 zor. |
| `scopes` | Uygulamanın `TargetFilter.questionMatches(level, kind, testArea, selection)` ile süzdüğü `{kind, level, area}` üçlüleri (aşağıya bakın). |
| `passage`, `items`, `table` | İsteğe bağlı; yoksa alan hiç yazılmaz. Tablo en çok 8 sütun × 12 satırdır, her satır sütun sayısı kadar hücre taşır. |
| `stem` | Soru kökü. |
| `options` | Tam olarak `A`–`E`, boş olmayan ve birbirinden farklı beş seçenek. |
| `answer` | `A`–`E`. |
| `solution` | `short` (kısa çözüm), `steps` (adımlar, boş olmayan liste), `tip` (isteğe bağlı ipucu). |
| `verify` | Bağımsız çözümün sonucu: `blindAnswer` (çözücünün bulduğu harf), `agree` (anahtarla aynı mı). Yalnızca uyuşan sorular yayımlanır. |

Metin işaretleri: `__altı çizili__` ve `**kalın**`. Başka işaret (markdown, HTML, LaTeX) yoktur. Matematik düz Unicode yazılır (x², √2, 3/4, ≤, π).

Ders → `scopes` eşlemesi (`topics.json` `subjects[].area` / `group`):

| Ders | `kind` | `level` | `area` |
|---|---|---|---|
| `area` = `genel-yetenek` / `genel-kultur` | `gygk` | `lisans`, `onlisans`, `ortaogretim` (üçü de) | dersin `area` değeri |
| `area` = `egitim-bilimleri` | `eb` | `lisans` | `egitim-bilimleri` |
| `group` = `alan-bilgisi` (ör. `hukuk`) | `alan` | `lisans` | ders kimliği |
| `group` = `oabt` (ör. `oabt-fizik`) | `oabt` | `lisans` | ders kimliği |
| `dhbt` | `dhbt` | `lisans`, `onlisans`, `ortaogretim` | `dhbt` |
| `yabanci-dil` | `yabanci-dil` | `lisans` | `yabanci-dil` |

Kurallar:

- Bir gün dosyası yalnızca **büyür**: aynı güne sonradan yapılan üretimler soru ekler. Yayımlanmış bir soru kimliği asla silinmez, değiştirilmez ya da yeniden kullanılmaz.
- Yeni gün dosyası eklenince `generated/index.json` aynı commit'te güncellenir (`sha256`, `count`, `updatedAt`).
- `python scripts/validate.py` bunları denetler: index ve gün dosyası özetleri/sayıları, artan tarih, depo genelinde tekil kimlik, kimlik biçimi ve gün uyumu, ders/konu kimlikleri, `scopes` eşlemesi, 5 farklı seçenek, cevap harfi, çözüm biçimi, tablo sınırları, metin işaretleri; index'te olmayan gün dosyası da hatadır.
- Telif denetimi üreticide yapılır: üretilen sorunun ÖSYM metinleriyle 8 sözcüklük diziler üzerinden örtüşmesi (ve son 60 günde yayımlanmış sorularla yakın kopya) engellenir. Sorunun kendisi ÖSYM'den kopya değildir.
- Geri çekme: sonradan hatalı çıkan soru silinmez; kimliği `generated/retired.json` dosyasına eklenir:
  `{"schemaVersion": 1, "ids": ["g-20261201-007"], "reasons": {"g-20261201-007": "yanlis-cevap"}}`.
  `reasons` değeri yalnızca sabit bir kategori kodudur: `yanlis-cevap`, `hatali-soru`, `yazim`, `cozum-hatali`, `diger`
  (serbest metin yok; `scripts/validate.py` denetler).
  Uygulama bu kimlikleri hiçbir listede göstermez (cevaplanmışsa istatistikte kalır). Dosya yoksa liste boştur;
  yalnızca yayımlanmış kimlikler yazılabilir (`validate.py` denetler).

## 6. `sunucu.json` — ev sunucusunun güncel adresi

Ev sunucusundaki adres yayıncısı (Cloudflare hızlı tünelinin adı her başlatmada değişir) güncel adresi buraya yazar. Uygulama hesaplı özellikler (giriş, hedef/cevap eşitleme) için sunucuya buradan ulaşır; dosya yoksa ya da sunucu yanıt vermiyorsa uygulama hesapsız (yalnızca çevrimdışı) çalışmaya devam eder.

```json
{ "v": 1, "url": "https://<ad>.trycloudflare.com/", "updated": "2026-12-01T04:00:00Z" }
```

- `v` = 1; `url` `https://` ile başlar, geçerli bir ana makine adı taşır; kullanıcı/şifre/port/yol/sorgu/parça içermez; kullanılırken her zaman `https://<ad>/` biçimine getirilir. `updated` UTC zaman damgasıdır.
- Okuma sırası: önce `https://api.github.com/repos/LNX92/kpss-soru-bankasi/contents/sunucu.json?ref=main` (`Accept: application/vnd.github.raw+json`), olmazsa `https://raw.githubusercontent.com/LNX92/kpss-soru-bankasi/main/sunucu.json`.
- Dosya yoksa doğrulama hata vermez; varsa biçimi `validate.py` ile denetlenir.

## 7. Sahiplik: kim neyi yazar

İki yazar asla aynı dosyaya dokunmaz; böylece iki taraf da çakışma çözmeden push edebilir.

| Yol | Yazan |
|---|---|
| `manifest.json`, `topics.json`, `exams/**`, `scripts/**`, `SCHEMA.md`, `README.md`, `.github/**` | geliştirme bilgisayarı (`pipeline/publish.py`) |
| `generated/**`, `sunucu.json` | ev sunucusu (günlük soru üreticisi, adres yayıncısı) |

Üretici yalnızca `generated/` altına `git add` yapar (`git add generated/`); `sunucu.json`'u adres yayıncısı ayrı bir commit'le yazar.
