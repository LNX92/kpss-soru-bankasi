"""exams/*.json ve topics.json dosyalarından manifest.json üretir.

Kullanım:  python scripts/build_manifest.py
- Her sınav dosyasının sha256 özeti ve boyutu yazılır.
- İçerik değiştiyse dataVersion artırılır (YYYYMMDDnn biçimi). Değişmediyse aynı kalır.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    exams = []
    for f in sorted((REPO / "exams").glob("*.json")):
        e = json.loads(f.read_text(encoding="utf-8"))
        qs = e["questions"]
        areas = sorted({t["area"] for t in e["tests"]})
        exams.append({
            "id": e["id"], "year": e["year"], "title": e["title"], "level": e["level"], "kind": e["kind"],
            "publication": e["publication"], "questionCount": len(qs),
            "solvedCount": sum(1 for q in qs if q.get("solution")), "areas": areas,
            "path": f"exams/{f.name}", "sha256": sha256(f), "bytes": f.stat().st_size,
        })
    exams.sort(key=lambda x: (-x["year"], x["kind"], x["title"]))
    topics = REPO / "topics.json"
    body = {"topics": {"path": "topics.json", "sha256": sha256(topics)}, "exams": exams}

    mpath = REPO / "manifest.json"
    old = json.loads(mpath.read_text(encoding="utf-8")) if mpath.exists() else {}
    old_body = {"topics": old.get("topics"), "exams": old.get("exams")}
    now = dt.datetime.now(dt.timezone.utc)
    if old_body == body and old.get("dataVersion"):
        version = old["dataVersion"]
        generated = old.get("generatedAt")
    else:
        base = int(now.strftime("%Y%m%d")) * 100
        prev = int(old.get("dataVersion", 0))
        version = max(base + 1, prev + 1)
        generated = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest = {"schemaVersion": 1, "dataVersion": version, "generatedAt": generated,
                "totals": {"exams": len(exams), "questions": sum(e["questionCount"] for e in exams),
                           "solved": sum(e["solvedCount"] for e in exams)},
                **body}
    # Satır sonu her platformda LF: depodaki baytlar yerel baytlarla aynı kalsın (bkz. .gitattributes).
    mpath.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"manifest: dataVersion={version}, {len(exams)} sınav, "
          f"{manifest['totals']['questions']} soru, {manifest['totals']['solved']} çözümlü")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
