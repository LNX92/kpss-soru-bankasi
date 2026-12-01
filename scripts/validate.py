"""Veri reposunu SCHEMA.md sözleşmesine göre doğrular. Hata varsa çıkış kodu 1 olur.

Denetimler:
- manifest.json alanları, her sınav dosyasının varlığı ve sha256 eşleşmesi
- sınav dosyası alanları, soru kimliklerinin tekilliği, cevap harfleri
- crops: geçerli belge kimliği, sayfa aralığı, dikdörtgen sayfa içinde ve pozitif boyutlu
- konu/ders kimlikleri topics.json içinde tanımlı
- telif kuralı: sınav dosyalarında soru metni alanı ("text") bulunmamalı
- generated/index.json ve gün dosyaları (sha256, sayı, artan tarih, tekil kimlik, soru biçimi, kapsam) — SCHEMA.md §5
- sunucu.json varsa biçimi — SCHEMA.md §6

Yalnızca üretilen soruları denetlemek için (üretici, --dry-run):
    python scripts/validate.py --uretilen KÖK_DİZİN [--topics topics.json]
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

REPO = Path(__file__).resolve().parent.parent
LEVELS = {"lisans", "onlisans", "ortaogretim", "karma"}
KINDS = {"gygk", "eb", "oabt", "alan", "dhbt", "yabanci-dil", "diger"}
GUN_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
ZAMAN_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
URETILEN_ID_RE = re.compile(r"g-(\d{8})-(\d{3,})")
SHA_RE = re.compile(r"[0-9a-f]{64}")
HOST_RE = re.compile(r"[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+")
LISANS3 = ("lisans", "onlisans", "ortaogretim")
SORU_ALANLARI = {"id", "subject", "topic", "difficulty", "scopes", "passage", "items", "table", "stem", "options",
                 "answer", "solution", "verify"}


def beklenen_kapsam(s: dict) -> set[tuple[str, str, str]]:
    """SCHEMA.md §5: ders -> (kind, level, area) üçlüleri (docs/sozlesme.md C1 ile aynı eşleme)."""
    area, group, sid = s.get("area"), s.get("group"), s["id"]
    if sid == "yabanci-dil":
        return {("yabanci-dil", "lisans", "yabanci-dil")}
    if sid == "dhbt":
        return {("dhbt", lv, "dhbt") for lv in LISANS3}
    if area in ("genel-yetenek", "genel-kultur"):
        return {("gygk", lv, area) for lv in LISANS3}
    if area == "egitim-bilimleri":
        return {("eb", "lisans", "egitim-bilimleri")}
    if group == "alan-bilgisi":
        return {("alan", "lisans", sid)}
    if group == "oabt":
        return {("oabt", "lisans", sid)}
    return set()


def isaret_hatasi(metin: str) -> str | None:
    """Yalnızca __altı çizili__ ve **kalın** işaretine izin verilir."""
    kalan = re.sub(r"__[^_\n][^\n]*?__", "", metin)
    kalan = re.sub(r"\*\*[^*\n][^\n]*?\*\*", "", kalan)
    if "__" in kalan or "**" in kalan:
        return "eşleşmeyen __ / ** işareti"
    if "`" in kalan or "~~" in kalan or "*" in kalan:
        return "izin verilmeyen işaret"
    if re.search(r"<\s*/?\s*[a-zA-Z][^>]*>", kalan) or re.search(r"(?m)^\s{0,3}#{1,6}\s", kalan):
        return "HTML/markdown işareti"
    return None


def soru_hatalari(q: dict, gun: str, subjects: dict, topics: dict) -> list[str]:
    """Üretilen tek sorunun C1 biçimine uygunluğu. `subjects`: id -> ders, `topics`: id -> konu."""
    h: list[str] = []
    qid = q.get("id")
    m = URETILEN_ID_RE.fullmatch(qid) if isinstance(qid, str) else None
    if not m:
        h.append(f"kimlik biçimi geçersiz {qid!r} (g-YYYYMMDD-NNN)")
    elif m.group(1) != gun.replace("-", ""):
        h.append(f"kimlik gün dosyasının tarihiyle uyuşmuyor {qid}")
    for k in q:
        if k not in SORU_ALANLARI:
            h.append(f"bilinmeyen alan {k!r}")
    sub, top = q.get("subject"), q.get("topic")
    if sub not in subjects:
        h.append(f"bilinmeyen ders {sub!r}")
    if top not in topics:
        h.append(f"bilinmeyen konu {top!r}")
    elif topics[top]["subject"] != sub:
        h.append(f"konu {top} derse ({sub}) ait değil")
    if q.get("difficulty") not in (1, 2, 3) or isinstance(q.get("difficulty"), bool):
        h.append(f"zorluk geçersiz {q.get('difficulty')!r}")

    sc = q.get("scopes")
    if not isinstance(sc, list) or not sc or not all(
            isinstance(x, dict) and set(x) == {"kind", "level", "area"} for x in sc):
        h.append("scopes {kind, level, area} öğeli boş olmayan liste olmalı")
    else:
        for x in sc:
            if x["kind"] not in KINDS or x["level"] not in LEVELS - {"karma"}:
                h.append(f"scope değeri geçersiz {x}")
        if sub in subjects:
            bek = beklenen_kapsam(subjects[sub])
            if bek and {(x["kind"], x["level"], x["area"]) for x in sc} != bek:
                h.append(f"scopes ders eşlemesiyle ({sub}) uyuşmuyor")

    metinler: list[str] = []
    if not isinstance(q.get("stem"), str) or not q["stem"].strip():
        h.append("stem boş")
    else:
        metinler.append(q["stem"])
    if "passage" in q:
        if not isinstance(q["passage"], str) or not q["passage"].strip():
            h.append("passage boş")
        else:
            metinler.append(q["passage"])
    if "items" in q:
        it = q["items"]
        if not isinstance(it, list) or not it or not all(isinstance(x, str) and x.strip() for x in it):
            h.append("items boş olmayan metin listesi olmalı")
        else:
            metinler.extend(it)
    if "table" in q:
        t = q["table"]
        if not isinstance(t, dict) or not isinstance(t.get("columns"), list) or not isinstance(t.get("rows"), list):
            h.append("table {columns, rows} olmalı")
        else:
            nc = len(t["columns"])
            if not 1 <= nc <= 8 or not 1 <= len(t["rows"]) <= 12:
                h.append(f"tablo sınırı aşıldı ({nc} sütun x {len(t['rows'])} satır; en çok 8x12)")
            if not all(isinstance(c, str) for c in t["columns"]):
                h.append("tablo sütun başlıkları metin olmalı")
            for r in t["rows"]:
                if not isinstance(r, list) or len(r) != nc or not all(isinstance(c, str) for c in r):
                    h.append("tablo satırı sütun sayısına uymuyor ya da hücre metin değil")
                    break
            metinler.extend(c for c in t["columns"] if isinstance(c, str))
            metinler.extend(c for r in t["rows"] if isinstance(r, list) for c in r if isinstance(c, str))

    o = q.get("options")
    if not isinstance(o, dict) or sorted(o) != list("ABCDE"):
        h.append("options tam olarak A-E anahtarlarını içermeli")
    elif not all(isinstance(v, str) and v.strip() for v in o.values()):
        h.append("seçenek boş ya da metin değil")
    else:
        metinler.extend(o.values())
        if len({v.strip().casefold() for v in o.values()}) != 5:
            h.append("seçenekler birbirinden farklı değil")
    if q.get("answer") not in tuple("ABCDE"):
        h.append(f"cevap geçersiz {q.get('answer')!r}")

    sol = q.get("solution")
    if (not isinstance(sol, dict) or not isinstance(sol.get("short"), str) or not sol["short"].strip()
            or not isinstance(sol.get("steps"), list) or not sol["steps"]
            or not all(isinstance(x, str) and x.strip() for x in sol["steps"])
            or ("tip" in sol and not isinstance(sol["tip"], str))):
        h.append("çözüm biçimi geçersiz (short metin, steps boş olmayan liste, tip metin)")
    else:
        metinler.append(sol["short"])
        metinler.extend(sol["steps"])
        if sol.get("tip"):
            metinler.append(sol["tip"])

    v = q.get("verify")
    if not isinstance(v, dict) or v.get("blindAnswer") not in tuple("ABCDE") or not isinstance(v.get("agree"), bool):
        h.append("verify {blindAnswer: A-E, agree: bool} olmalı")
    for t in metinler:
        msg = isaret_hatasi(t)
        if msg:
            h.append(f"metin işareti: {msg}")
            break
    return h


def sunucu_hatalari(yol: Path) -> list[str]:
    """sunucu.json (SCHEMA.md §6): {"v": 1, "url": "https://<ad>/", "updated": "...Z"}; dosya yoksa hata yok."""
    if not yol.is_file():
        return []
    try:
        d = json.loads(yol.read_text(encoding="utf-8"))
    except ValueError as e:
        return [f"sunucu.json JSON değil: {e}"]
    h: list[str] = []
    if not isinstance(d, dict) or d.get("v") != 1:
        return ["sunucu.json: v == 1 olmalı"]
    if not isinstance(d.get("updated"), str) or not ZAMAN_RE.fullmatch(d["updated"]):
        h.append("sunucu.json: updated YYYY-MM-DDTHH:MM:SSZ olmalı")
    url = d.get("url")
    if not isinstance(url, str):
        return h + ["sunucu.json: url metin olmalı"]
    try:
        u = urlsplit(url)
        port = u.port
    except ValueError:
        return h + ["sunucu.json: url ayrıştırılamadı"]
    host = u.hostname or ""
    if u.scheme != "https" or not host or not HOST_RE.fullmatch(host):
        h.append("sunucu.json: url https://<geçerli ana makine adı>/ olmalı")
    if u.username or u.password or port is not None or u.query or u.fragment or u.path not in ("", "/"):
        h.append("sunucu.json: url kullanıcı/şifre/port/yol/sorgu/parça içermemeli")
    return h


def uretilen_hatalari(kok: Path, topics: dict) -> tuple[list[str], int, int]:
    """generated/index.json + gün dosyalarını denetler. Dönüş: (hatalar, gün sayısı, soru sayısı)."""
    err: list[str] = []
    gen = kok / "generated"
    subjects = {s["id"]: s for s in topics["subjects"]}
    konular = {t["id"]: t for t in topics["topics"]}
    ip = gen / "index.json"
    if not ip.is_file():
        if gen.is_dir() and any(gen.glob("*/*.json")):
            err.append("generated/index.json yok ama gün dosyaları var")
        return err, 0, 0
    try:
        idx = json.loads(ip.read_text(encoding="utf-8"))
    except ValueError as e:
        return [f"generated/index.json JSON değil: {e}"], 0, 0
    if idx.get("schemaVersion") != 1:
        err.append("index: schemaVersion 1 olmalı")
    if not isinstance(idx.get("updatedAt"), str) or not ZAMAN_RE.fullmatch(idx["updatedAt"]):
        err.append("index: updatedAt YYYY-MM-DDTHH:MM:SSZ olmalı")
    days = idx.get("days")
    if not isinstance(days, list):
        return err + ["index: days liste olmalı"], 0, 0
    ids: dict[str, str] = {}
    toplam = 0
    onceki = ""
    listelenen: set[str] = set()
    for d in days:
        tarih = d.get("date") if isinstance(d, dict) else None
        if not isinstance(tarih, str) or not GUN_RE.fullmatch(tarih):
            err.append(f"index: gün tarihi geçersiz {tarih!r}")
            continue
        if tarih <= onceki:
            err.append(f"index: günler tarihe göre artan olmalı ({tarih} <= {onceki})")
        onceki = max(onceki, tarih)
        listelenen.add(tarih)
        yol = f"generated/{tarih[:4]}/{tarih}.json"
        if d.get("path") != yol:
            err.append(f"index {tarih}: path {d.get('path')!r}, beklenen {yol!r}")
        if not isinstance(d.get("sha256"), str) or not SHA_RE.fullmatch(d["sha256"]):
            err.append(f"index {tarih}: sha256 geçersiz")
        p = kok / yol
        if not p.is_file():
            err.append(f"index {tarih}: gün dosyası yok {yol}")
            continue
        if SHA_RE.fullmatch(str(d.get("sha256"))) and hashlib.sha256(p.read_bytes()).hexdigest() != d["sha256"]:
            err.append(f"index {tarih}: sha256 uyuşmuyor")
        try:
            gun = json.loads(p.read_text(encoding="utf-8"))
        except ValueError as e:
            err.append(f"{yol}: JSON değil: {e}")
            continue
        if gun.get("schemaVersion") != 1 or gun.get("date") != tarih:
            err.append(f"{yol}: schemaVersion/date hatalı")
        if not isinstance(gun.get("generatedAt"), str) or not ZAMAN_RE.fullmatch(gun["generatedAt"]):
            err.append(f"{yol}: generatedAt geçersiz")
        if not isinstance(gun.get("model"), str) or not gun["model"]:
            err.append(f"{yol}: model eksik")
        qs = gun.get("questions")
        if not isinstance(qs, list):
            err.append(f"{yol}: questions liste olmalı")
            continue
        if d.get("count") != len(qs):
            err.append(f"index {tarih}: count {d.get('count')} ama gün dosyasında {len(qs)} soru var")
        for q in qs:
            where = f"{yol}/{q.get('id') if isinstance(q, dict) else '?'}"
            if not isinstance(q, dict):
                err.append(f"{where}: soru nesne değil")
                continue
            if q.get("id") in ids:
                err.append(f"{where}: yinelenen soru kimliği ({ids[q['id']]} ile)")
            ids[str(q.get("id"))] = yol
            for m in soru_hatalari(q, tarih, subjects, konular):
                err.append(f"{where}: {m}")
        toplam += len(qs)
    for p in sorted(gen.glob("*/*.json")):
        if GUN_RE.fullmatch(p.stem) and p.stem not in listelenen:
            err.append(f"generated/{p.parent.name}/{p.name}: index.json'da yok")
    err.extend(geri_cekilen_hatalari(gen / "retired.json", ids))
    return err, len(days), toplam


GERI_CEKME_NEDENLERI = ("yanlis-cevap", "hatali-soru", "yazim", "cozum-hatali", "diger")


def geri_cekilen_hatalari(yol: Path, ids: dict) -> list[str]:
    """generated/retired.json (SCHEMA.md §5): {"schemaVersion": 1, "ids": [...], "reasons": {id: neden kodu}}.
    Gizlilik: herkese açık depoya serbest metin gerekçe girmez; `reasons` değerleri yalnızca GERI_CEKME_NEDENLERI
    kodlarından biridir. Yalnızca yayımlanmış kimlikler geri çekilebilir; dosya yoksa liste boştur."""
    if not yol.is_file():
        return []
    try:
        r = json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return [f"generated/retired.json JSON değil: {e}"]
    if not isinstance(r, dict) or r.get("schemaVersion") != 1 or not isinstance(r.get("ids"), list):
        return ["generated/retired.json: {schemaVersion: 1, ids: [...]} olmalı"]
    h = []
    gorulen = set()
    for i in r["ids"]:
        if not isinstance(i, str) or i not in ids:
            h.append(f"generated/retired.json: yayımlanmamış kimlik {i!r}")
        elif i in gorulen:
            h.append(f"generated/retired.json: yinelenen kimlik {i}")
        gorulen.add(i)
    nedenler = r.get("reasons", {})
    if not isinstance(nedenler, dict) or any(k not in gorulen or not isinstance(v, str) for k, v in nedenler.items()):
        h.append("generated/retired.json: reasons yalnızca listedeki kimlikler için metin olmalı")
    else:
        for k, v in nedenler.items():
            if v not in GERI_CEKME_NEDENLERI:
                h.append(f"generated/retired.json: reasons[{k}] bir neden kodu olmalı "
                         f"({', '.join(GERI_CEKME_NEDENLERI)}); serbest metin yayımlanmaz")
    return h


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
    gen_errors, gun_sayisi, uretilen = uretilen_hatalari(REPO, topics)
    errors.extend(gen_errors)
    errors.extend(sunucu_hatalari(REPO / "sunucu.json"))
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"{len(man['exams'])} sınav, {len(qids)} soru denetlendi; {gun_sayisi} üretilen gün, {uretilen} üretilen soru; "
          f"{len(errors)} hata, {len(warn)} uyarı")
    for m in errors[:200]:
        print("HATA:", m)
    for m in warn[:20]:
        print("uyarı:", m)
    return 1 if errors else 0


def uretilen_main(argv: list[str]) -> int:
    """--uretilen KÖK [--topics DOSYA]: yalnızca generated/ ve sunucu.json (üretici dry-run çıktısı için)."""
    kok = Path(argv[argv.index("--uretilen") + 1])
    tp = Path(argv[argv.index("--topics") + 1]) if "--topics" in argv else (
        kok / "topics.json" if (kok / "topics.json").is_file() else REPO / "topics.json")
    topics = json.loads(tp.read_text(encoding="utf-8"))
    errors, gun_sayisi, soru = uretilen_hatalari(kok, topics)
    errors.extend(sunucu_hatalari(kok / "sunucu.json"))
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"{gun_sayisi} üretilen gün, {soru} üretilen soru denetlendi; {len(errors)} hata")
    for m in errors[:200]:
        print("HATA:", m)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(uretilen_main(sys.argv) if "--uretilen" in sys.argv else main())
