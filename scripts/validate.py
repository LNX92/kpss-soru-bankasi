"""Veri reposunu SCHEMA.md sözleşmesine göre doğrular. Hata varsa çıkış kodu 1 olur.

Denetimler:
- manifest.json alanları, her sınav dosyasının varlığı ve sha256 eşleşmesi
- sınav dosyası alanları, soru kimliklerinin tekilliği, cevap harfleri
- crops: geçerli belge kimliği, sayfa aralığı, dikdörtgen sayfa içinde ve pozitif boyutlu
- konu/ders kimlikleri topics.json içinde tanımlı
- telif kuralı: sınav dosyalarında soru metni alanı ("text") bulunmamalı
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LEVELS = {"lisans", "onlisans", "ortaogretim", "karma"}
KINDS = {"gygk", "eb", "oabt", "alan", "dhbt", "yabanci-dil", "diger"}


def main() -> int:
    errors: list[str] = []
    warn: list[str] = []

    def err(msg: str) -> None:
        errors.append(msg)

    man = json.loads((REPO / "manifest.json").read_text(encoding="utf-8"))
    for k in ("schemaVersion", "dataVersion", "topics", "exams"):
        if k not in man:
            err(f"manifest: '{k}' eksik")
    topics = json.loads((REPO / "topics.json").read_text(encoding="utf-8"))
    if hashlib.sha256((REPO / "topics.json").read_bytes()).hexdigest() != man["topics"]["sha256"]:
        err("manifest: topics.json sha256 uyuşmuyor (build_manifest.py çalıştırın)")
    topic_ids = {t["id"] for t in topics["topics"]}
    subject_ids = {s["id"] for s in topics["subjects"]}
    levels = {l["level"] for l in topics["importanceLevels"]}
    for t in topics["topics"]:
        if t["subject"] not in subject_ids:
            err(f"topics: {t['id']} bilinmeyen ders {t['subject']}")
        imp = t.get("importance")
        if not imp or imp.get("level") not in levels:
            err(f"topics: {t['id']} önem düzeyi eksik/geçersiz")

    qids: set[str] = set()
    for me in man["exams"]:
        p = REPO / me["path"]
        if not p.exists():
            err(f"{me['id']}: dosya yok {me['path']}")
            continue
        if hashlib.sha256(p.read_bytes()).hexdigest() != me["sha256"]:
            err(f"{me['id']}: sha256 uyuşmuyor")
        e = json.loads(p.read_text(encoding="utf-8"))
        if e["id"] != me["id"]:
            err(f"{p.name}: id manifest ile farklı")
        if e["level"] not in LEVELS:
            err(f"{e['id']}: level geçersiz {e['level']}")
        if e["kind"] not in KINDS:
            err(f"{e['id']}: kind geçersiz {e['kind']}")
        if e["publication"] not in ("full", "partial"):
            err(f"{e['id']}: publication geçersiz")
        docs = {d["id"]: d for d in e["docs"]}
        for d in e["docs"]:
            if not d["url"].startswith("https://dokuman.osym.gov.tr/"):
                err(f"{e['id']}: belge adresi ÖSYM dışında {d['url']}")
        tests = {t["index"] for t in e["tests"]}
        for q in e["questions"]:
            where = f"{e['id']}/{q.get('id')}"
            if "text" in q:
                err(f"{where}: soru metni repoya konmamalı (telif)")
            if q["id"] in qids:
                err(f"{where}: yinelenen soru kimliği")
            qids.add(q["id"])
            if q["test"] not in tests:
                err(f"{where}: test indeksi yok")
            if q["answer"] is not None and q["answer"] not in "ABCDE":
                err(f"{where}: cevap geçersiz {q['answer']}")
            if q["answer"] is None and not q.get("cancelled"):
                warn.append(f"{where}: cevap yok")
            for c in q["crops"]:
                d = docs.get(c["doc"])
                if not d:
                    err(f"{where}: crop belge kimliği yok {c['doc']}")
                    continue
                if not 0 <= c["page"] < d["pages"]:
                    err(f"{where}: sayfa aralık dışı {c['page']}")
                x0, y0, x1, y1 = c["rect"]
                w, h = d["pageSize"]
                if not (0 <= x0 < x1 <= w + 1 and 0 <= y0 < y1 <= h + 1):
                    err(f"{where}: dikdörtgen geçersiz {c['rect']}")
            if q.get("topic") and q["topic"] not in topic_ids:
                err(f"{where}: bilinmeyen konu {q['topic']}")
            if q.get("subject") and q["subject"] not in subject_ids:
                err(f"{where}: bilinmeyen ders {q['subject']}")
            sol = q.get("solution")
            if sol is not None and (not isinstance(sol.get("short"), str) or not isinstance(sol.get("steps"), list)):
                err(f"{where}: çözüm biçimi geçersiz")
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"{len(man['exams'])} sınav, {len(qids)} soru denetlendi; {len(errors)} hata, {len(warn)} uyarı")
    for m in errors[:200]:
        print("HATA:", m)
    for m in warn[:20]:
        print("uyarı:", m)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
