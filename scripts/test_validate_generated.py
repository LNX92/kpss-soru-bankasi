"""validate.py'nin generated/ ve sunucu.json denetimleri için birim testleri (geçici dosyalarla).

Çalıştırma: python scripts/test_validate_generated.py
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location("validate", Path(__file__).resolve().parent / "validate.py")
validate = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(validate)

TOPICS = {
    "subjects": [
        {"id": "matematik", "name": "Matematik", "area": "genel-yetenek"},
        {"id": "hukuk", "name": "Hukuk", "area": "hukuk", "group": "alan-bilgisi"},
    ],
    "topics": [
        {"id": "matematik.uslu-koklu", "subject": "matematik", "name": "Üslü ve Köklü Sayılar"},
        {"id": "hukuk.anayasa", "subject": "hukuk", "name": "Anayasa Hukuku"},
    ],
}
ZAMAN = "2026-12-01T04:41:07Z"


def soru(no: int = 1, gun: str = "20261201", **ek) -> dict:
    q = {
        "id": f"g-{gun}-{no:03d}",
        "subject": "matematik", "topic": "matematik.uslu-koklu", "difficulty": 2,
        "scopes": [{"kind": "gygk", "level": lv, "area": "genel-yetenek"}
                   for lv in ("lisans", "onlisans", "ortaogretim")],
        "stem": "2³ + 2² işleminin sonucu kaçtır?",
        "options": {"A": "8", "B": "10", "C": "12", "D": "16", "E": "20"},
        "answer": "C",
        "solution": {"short": "8 + 4 = 12.", "steps": ["2³ = 8", "2² = 4", "Toplam 12."], "tip": "Üsleri aç."},
        "verify": {"blindAnswer": "C", "agree": True},
    }
    q.update(ek)
    return q


class Depo:
    """Geçici depo kökü: gün dosyaları ve index'i yazar."""

    def __init__(self, kok: Path):
        self.kok = kok
        self.gunler: dict[str, dict] = {}

    def gun(self, tarih: str, sorular: list[dict]) -> None:
        self.gunler[tarih] = {"schemaVersion": 1, "date": tarih, "generatedAt": ZAMAN, "model": "claude-opus-5-5",
                              "questions": sorular}

    def yaz(self, sha_bozuk: str | None = None, count_farki: int = 0) -> None:
        days = []
        for tarih in sorted(self.gunler):
            yol = self.kok / "generated" / tarih[:4] / f"{tarih}.json"
            yol.parent.mkdir(parents=True, exist_ok=True)
            veri = (json.dumps(self.gunler[tarih], ensure_ascii=False, indent=1) + "\n").encode("utf-8")
            yol.write_bytes(veri)
            sha = hashlib.sha256(veri).hexdigest()
            if sha_bozuk == tarih:
                sha = "0" * 64
            days.append({"date": tarih, "path": f"generated/{tarih[:4]}/{tarih}.json", "sha256": sha,
                         "count": len(self.gunler[tarih]["questions"]) + count_farki})
        (self.kok / "generated").mkdir(parents=True, exist_ok=True)
        (self.kok / "generated" / "index.json").write_text(
            json.dumps({"schemaVersion": 1, "updatedAt": ZAMAN, "days": days}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8")


class GeneratedTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.kok = Path(self._tmp.name)
        self.depo = Depo(self.kok)

    def tearDown(self):
        self._tmp.cleanup()

    def hatalar(self) -> list[str]:
        return validate.uretilen_hatalari(self.kok, TOPICS)[0]

    def test_bos_index_gecer(self):
        self.depo.yaz()
        self.assertEqual(validate.uretilen_hatalari(self.kok, TOPICS), ([], 0, 0))

    def test_iyi_gun_gecer(self):
        self.depo.gun("2026-12-01", [soru(1), soru(2, options={"A": "1", "B": "2", "C": "3", "D": "4", "E": "5"},
                                                 answer="E")])
        self.depo.gun("2026-12-02", [soru(1, gun="20261202")])
        self.depo.yaz()
        hatalar, gun, adet = validate.uretilen_hatalari(self.kok, TOPICS)
        self.assertEqual(hatalar, [])
        self.assertEqual((gun, adet), (2, 3))

    def test_kotu_sha_hata(self):
        self.depo.gun("2026-12-01", [soru(1)])
        self.depo.yaz(sha_bozuk="2026-12-01")
        self.assertTrue(any("sha256 uyuşmuyor" in h for h in self.hatalar()), self.hatalar())

    def test_yinelenen_kimlik_hata(self):
        self.depo.gun("2026-12-01", [soru(1), soru(1)])
        self.depo.yaz()
        self.assertTrue(any("yinelenen soru kimliği" in h for h in self.hatalar()), self.hatalar())

    def test_gunler_arasi_yinelenen_kimlik_hata(self):
        # ikinci günün dosyası birinci günün kimliğini taşıyor (hem tarih uyuşmazlığı hem yineleme)
        self.depo.gun("2026-12-01", [soru(1)])
        self.depo.gun("2026-12-02", [soru(1)])
        self.depo.yaz()
        h = self.hatalar()
        self.assertTrue(any("yinelenen soru kimliği" in x for x in h), h)
        self.assertTrue(any("tarihiyle uyuşmuyor" in x for x in h), h)

    def test_count_uyusmazligi_hata(self):
        self.depo.gun("2026-12-01", [soru(1)])
        self.depo.yaz(count_farki=1)
        self.assertTrue(any("count" in h for h in self.hatalar()), self.hatalar())

    def test_artan_olmayan_tarih_hata(self):
        self.depo.gun("2026-12-01", [soru(1)])
        self.depo.gun("2026-12-02", [soru(1, gun="20261202")])
        self.depo.yaz()
        ip = self.kok / "generated" / "index.json"
        idx = json.loads(ip.read_text(encoding="utf-8"))
        idx["days"].reverse()
        ip.write_text(json.dumps(idx), encoding="utf-8")
        self.assertTrue(any("artan" in h for h in self.hatalar()), self.hatalar())

    def test_indekste_olmayan_gun_dosyasi_hata(self):
        self.depo.gun("2026-12-01", [soru(1)])
        self.depo.yaz()
        ip = self.kok / "generated" / "index.json"
        idx = json.loads(ip.read_text(encoding="utf-8"))
        idx["days"] = []
        ip.write_text(json.dumps(idx), encoding="utf-8")
        self.assertTrue(any("index.json'da yok" in h for h in self.hatalar()), self.hatalar())

    def test_soru_biçimi_hatalari(self):
        kotu = {
            "tekrarli secenek": soru(options={"A": "1", "B": "1", "C": "3", "D": "4", "E": "5"}),
            "eksik secenek": soru(options={"A": "1", "B": "2", "C": "3", "D": "4"}),
            "cevap harfi": soru(answer="F"),
            "bilinmeyen konu": soru(topic="matematik.yok"),
            "konu başka derse ait": soru(topic="hukuk.anayasa"),
            "kapsam yanlış": soru(scopes=[{"kind": "gygk", "level": "lisans", "area": "genel-yetenek"}]),
            "tablo büyük": soru(table={"columns": [str(i) for i in range(9)], "rows": [[str(i) for i in range(9)]]}),
            "tablo satırı kısa": soru(table={"columns": ["a", "b"], "rows": [["1"]]}),
            "işaret": soru(stem="Bu `kod` biçimi geçersiz bir soru kökü olur."),
            "kapanmayan altı çizili": soru(stem="Aşağıdakilerden hangisi __değildir?"),
            "çözümsüz": soru(solution={"short": "x"}),
            "verify yok": {k: v for k, v in soru().items() if k != "verify"},
            "zorluk": soru(difficulty=4),
            "kimlik biçimi": soru(id="x-1"),
        }
        for ad, q in kotu.items():
            with self.subTest(ad):
                h = validate.soru_hatalari(q, "2026-12-01", {s["id"]: s for s in TOPICS["subjects"]},
                                           {t["id"]: t for t in TOPICS["topics"]})
                self.assertTrue(h, f"{ad}: hata beklenirdi")

    def test_a_grubu_kapsami(self):
        q = soru(subject="hukuk", topic="hukuk.anayasa", scopes=[{"kind": "alan", "level": "lisans", "area": "hukuk"}])
        h = validate.soru_hatalari(q, "2026-12-01", {s["id"]: s for s in TOPICS["subjects"]},
                                   {t["id"]: t for t in TOPICS["topics"]})
        self.assertEqual(h, [])

    def test_isaretler(self):
        self.assertIsNone(validate.isaret_hatasi("Aşağıdakilerden hangisi __değildir__? **Önemli**"))
        self.assertIsNotNone(validate.isaret_hatasi("a * b"))
        self.assertIsNotNone(validate.isaret_hatasi("**açık kalan"))

    def test_geri_cekilen_neden_kodlari(self):
        """retired.json: reasons değerleri yalnızca beş neden kodundan biri; serbest metin (gizlilik) reddedilir."""
        self.depo.gun("2026-12-01", [soru(1), soru(2)])
        self.depo.yaz()
        yol = self.kok / "generated" / "retired.json"

        def yaz(**ek):
            yol.write_text(json.dumps({"schemaVersion": 1, "ids": ["g-20261201-001"], **ek}), encoding="utf-8")
            return self.hatalar()
        self.assertEqual(yaz(), [])                                                      # reasons yok: geçerli
        for kod in validate.GERI_CEKME_NEDENLERI:
            self.assertEqual(yaz(reasons={"g-20261201-001": kod}), [], kod)
        self.assertEqual(sorted(validate.GERI_CEKME_NEDENLERI),
                         ["cozum-hatali", "diger", "hatali-soru", "yanlis-cevap", "yazim"])
        for kotu in ("Cevap anahtarı yanlış", "", "Diger", "yanlis cevap", "diger "):
            h = yaz(reasons={"g-20261201-001": kotu})
            self.assertTrue(any("neden kodu" in x for x in h), (kotu, h))
        self.assertTrue(yaz(reasons={"g-20261201-002": "diger"}))                        # listede olmayan kimlik
        self.assertTrue(yaz(reasons={"g-20261201-001": 5}))                              # metin değil

    def test_sunucu_json(self):
        yol = self.kok / "sunucu.json"
        self.assertEqual(validate.sunucu_hatalari(yol), [])      # dosya yok: hata yok
        iyi = {"v": 1, "url": "https://ornek-ad.trycloudflare.com/", "updated": ZAMAN}
        yol.write_text(json.dumps(iyi), encoding="utf-8")
        self.assertEqual(validate.sunucu_hatalari(yol), [])
        for ad, degisim in {
            "http": {"url": "http://ornek.trycloudflare.com/"},
            "port": {"url": "https://ornek.trycloudflare.com:8443/"},
            "kullanici": {"url": "https://u:p@ornek.trycloudflare.com/"},
            "sorgu": {"url": "https://ornek.trycloudflare.com/?x=1"},
            "yol": {"url": "https://ornek.trycloudflare.com/api"},
            "ana makine": {"url": "https://localhost/"},
            "zaman": {"updated": "dün"},
            "sürüm": {"v": 2},
        }.items():
            with self.subTest(ad):
                yol.write_text(json.dumps({**copy.deepcopy(iyi), **degisim}), encoding="utf-8")
                self.assertTrue(validate.sunucu_hatalari(yol), ad)


if __name__ == "__main__":
    unittest.main(verbosity=2)
