#!/usr/bin/env python3
"""Publish the JSON textbook and the original referenced figures, no TeX build."""
import json
from pathlib import Path
import shutil

root = Path(__file__).resolve().parents[1]
source = root / "json_js"
dest = root / "docs_out"
if not (source / "toc.json").exists():
    raise SystemExit("Run yarn json first")
dest.mkdir(exist_ok=True)
shutil.copytree(source, dest / "json", dirs_exist_ok=True)
import hashlib

translations = json.loads((root / "ko/korean.json").read_text())
titles = translations["titles"]
def entries(value):
    if isinstance(value, dict):
        yield value
        for item in value.values():
            yield from entries(item)
    elif isinstance(value, list):
        for item in value:
            yield from entries(item)

def label(key, sep=" "):
    return (key + sep if key[0].isdigit() else "") + titles[key]

def write_page(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")))

toc_path = dest / "json/toc.json"
toc = json.loads(toc_path.read_text())
for entry in entries(toc):
    if "nodeData" in entry:
        entry["label"] = label(entry["nodeData"])
write_page(toc_path, toc)
for key in titles:
    page_path = dest / "json" / (key + ".json")
    if not page_path.exists():
        print("No separate page:", key)
        continue
    page = json.loads(page_path.read_text())
    for entry in page:
        if entry.get("tag") == "TITLE":
            entry["body"] = label(key, "\u00a0\u00a0")
            break
    if key == "4.4.4":
        headings = [
            "구동 루프", "평가기", "패턴 맞추기로 단언 찾기", "규칙과 단일화",
            "데이터베이스 관리", "스트림 연산", "질의 구문 함수와 구체화", "프레임과 바인딩"
        ]
        nested = [e for e in entries(page) if e.get("tag") == "TITLE" and e.get("id", "").startswith("#sec4.4.4.")]
        for index, (entry, title) in enumerate(zip(nested, headings, strict=True), 1):
            number = f"4.4.4.{index}"
            if entry["id"] != "#sec" + number:
                raise ValueError("Review query system headings")
            entry["body"] = number + "   " + title
    if key in translations["pages"]:
        digest, lines = translations["pages"][key]
        nodes = [e for e in entries(page) if e.get("tag") == "#text" and e["body"].strip()]
        original = [e["body"] for e in nodes]
        if hashlib.sha256(json.dumps(original).encode()).hexdigest() != digest:
            raise ValueError(f"Review changed source for {key}")
        for node, line in zip(nodes, lines, strict=True):
            node["body"] = line
    write_page(page_path, page)

refs = set()
def visit(obj):
    if isinstance(obj, dict):
        if isinstance(obj.get("src"), str):
            refs.add(obj["src"])
        for value in obj.values():
            visit(value)
    elif isinstance(obj, list):
        for value in obj:
            visit(value)
for path in source.glob("*.json"):
    if path.name != "searchData.json":
        visit(json.loads(path.read_text()))
for ref in refs:
    asset = (root / "static" / ref).resolve()
    if not asset.is_relative_to(root / "static") or not asset.is_file():
        raise SystemExit(f"Missing or unsafe image: {ref}")
    target = dest / ref
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(asset, target)
shutil.copy2(root / "LICENSE", dest / "LICENSE")
shutil.copy2(root / "README.ko.md", dest / "README.ko.md")
(dest / "index.html").write_text("""<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>SICP JS 한국어 학습용 데이터</title><h1>SICP JS 한국어 학습용 데이터</h1><p>비공식 번역 프로젝트입니다. 개인 학습용으로 번역한 교재이며 예제 코드와 수식은 원문을 유지했습니다.</p><p>이 사이트는 Source Academy 프론트엔드가 불러오는 교재 데이터입니다.</p><ul><li><a href="json/toc.json">목차 JSON</a></li><li><a href="json/1.1.json">1.1절 한국어 샘플 JSON</a></li><li><a href="https://github.com/source-academy/sicp">원본 저장소</a></li><li><a href="LICENSE">라이선스</a></li></ul></html>""")
(dest / ".nojekyll").touch()
print(f"Packaged {len(list(source.glob('*.json')))} JSON files and {len(refs)} referenced images.")
