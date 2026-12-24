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
(dest / "index.html").write_text("""<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>SICP JS 한국어 학습용 데이터</title><h1>SICP JS 한국어 학습용 데이터</h1><p>비공식 번역 프로젝트입니다. 번역이 완료되지 않은 절은 영어로 제공됩니다.</p><p>이 사이트는 Source Academy 프론트엔드가 불러오는 교재 데이터입니다.</p><ul><li><a href="json/toc.json">목차 JSON</a></li><li><a href="json/1.1.json">1.1절 한국어 샘플 JSON</a></li><li><a href="https://github.com/source-academy/sicp">원본 저장소</a></li><li><a href="LICENSE">라이선스</a></li></ul></html>""")
(dest / ".nojekyll").touch()
print(f"Packaged {len(list(source.glob('*.json')))} JSON files and {len(refs)} referenced images.")
