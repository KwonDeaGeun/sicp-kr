#!/usr/bin/env python3
"""Translate prose in existing SICP XML without exposing code or markup to mutation."""
import argparse
import html
import json
import os
from pathlib import Path
import re
import subprocess
import urllib.request
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
XML = ROOT / "xml"
BASE = "50d0179a24846bb8c7d0e85935bcf5afb745725a"
PROTECTED = {
    "SNIPPET", "SCHEMEINLINE", "JAVASCRIPTINLINE", "JAVASCRIPT_RUN",
    "JAVASCRIPT_TEST", "JAVASCRIPT_OUTPUT", "JAVASCRIPT_PROMPT", "LATEX",
    "LATEXINLINE", "REF", "LABEL", "HISTORY", "INDEX", "CODEINDEX",
    "AUTHOR", "DATE", "CITATION", "BIBITEM", "COMMENT", "EDIT", "EXCLUDE"
}
TOKEN = re.compile(r'(<!--.*?-->|<!\[CDATA\[.*?\]\]>|<(?:"[^"]*"|\'[^\']*\'|[^\'">])*?>|&(?:amp;)?(?:#[xX]?[0-9a-fA-F]+|[\w.:-]+);)', re.S)
TAG = re.compile(r'^<(/?)([\w:-]+)')
LETTER = re.compile(r'[A-Za-z]')
KOREAN = re.compile(r'[가-힣]')
GLOSSARY = "computational process=계산 프로세스, abstraction=추상화, function=함수, procedure=프로시저, expression=표현식, evaluation=평가, environment=환경, combination=결합, primitive=기본, compound=복합, predicate=술어, recursion=재귀, iterative process=반복적 프로세스, substitution model=치환 모델, assignment=할당, closure=클로저, stream=스트림"

def parts(source):
    # Split into immutable XML syntax, protected payloads and translatable text.
    stack = []
    result = []
    for token in TOKEN.split(source):
        if not token:
            continue
        is_syntax = TOKEN.fullmatch(token)
        if is_syntax:
            match = TAG.match(token)
            if match:
                closing, name = match.groups()
                if closing:
                    if not stack or stack.pop() != name:
                        raise ValueError(f"Tag mismatch: {token}")
                elif not token.endswith("/>"):
                    stack.append(name)
            result.append((False, token))
        else:
            protected = any(name.upper() in PROTECTED for name in stack)
            result.append((not protected and bool(LETTER.search(token)), token))
    if stack:
        raise ValueError(f"Unclosed tags: {stack}")
    return result

def validate(before, after):
    ET.fromstring("<ROOT>" + before + "</ROOT>")
    ET.fromstring("<ROOT>" + after + "</ROOT>")
    # Compare syntax and protected payloads independently of the language of prose.
    def skeleton(s):
        stack = []
        fixed = []
        for token in TOKEN.split(s):
            if not token:
                continue
            if TOKEN.fullmatch(token):
                fixed.append(token)
                m = TAG.match(token)
                if m:
                    close, name = m.groups()
                    if close:
                        stack.pop()
                    elif not token.endswith("/>"):
                        stack.append(name)
            elif any(x.upper() in PROTECTED for x in stack):
                fixed.append(token.strip())
        return fixed
    if skeleton(before) != skeleton(after):
        raise ValueError("Protected XML, code, reference, index or math was changed")

def source_at_base(path):
    return subprocess.check_output(
        ["git", "show", f"{BASE}:{path.relative_to(ROOT).as_posix()}"], cwd=ROOT
    ).decode()

def request(items, context, model):
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise SystemExit("OPENAI_API_KEY is required. No request was made.")
    prompt = (
        "Translate the editable English prose of the freely licensed SICP JS textbook into natural Korean. "
        "Keep segment order and ids exactly; use contextual adjacent segments to choose particles and terminology. "
        "Do not add, omit, summarize, or change technical claims. Do not emit XML, Markdown or added entities. "
        "Return a JSON object with translations: an array of objects with exact id and translated text. "
        "Glossary: " + GLOSSARY
    )
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": json.dumps({"context": context, "segments": items}, ensure_ascii=False)}
        ],
        "response_format": {"type": "json_object"}
    }
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        answer = json.load(resp)["choices"][0]["message"]["content"]
    result = json.loads(answer)["translations"]
    if [x.get("id") for x in result] != [x["id"] for x in items]:
        raise ValueError("Translation IDs differ; file was not written")
    if any(not isinstance(x.get("text"), str) or not x["text"].strip() for x in result):
        raise ValueError("Empty or invalid translation")
    return result

def translate(path, model):
    original = path.read_text()
    tokens = parts(original)
    todo = [(i, token) for i, (edit, token) in enumerate(tokens) if edit and not KOREAN.search(token)]
    if not todo:
        return False
    # Bound both context and output; commit each entire XML file only after validation.
    pending = list(todo)
    while pending:
        batch = []
        length = 0
        while pending and (not batch or length + len(pending[0][1]) < 5500):
            i, token = pending.pop(0)
            batch.append({"id": i, "text": token.strip()})
            length += len(token)
        start, end = batch[0]["id"], batch[-1]["id"]
        context = "".join(
            f"[{i}]{t}" if edit else (t if TOKEN.fullmatch(t) else "[preserved]")
            for i, (edit, t) in enumerate(tokens) if start <= i <= end
        )[:12000]
        for item in request(batch, context, model):
            i = item["id"]
            old = tokens[i][1]
            lead = old[:len(old) - len(old.lstrip())]
            tail = old[len(old.rstrip()):]
            tokens[i] = (True, lead + html.escape(item["text"].strip(), quote=False) + tail)
        print(f"  {len(todo)-len(pending)}/{len(todo)} segments", flush=True)
    translated = "".join(token for _, token in tokens)
    validate(original, translated)
    temp = path.with_suffix(".xml.tmp")
    temp.write_text(translated)
    temp.replace(path)
    return True

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", action="append", help="Path relative to xml/, e.g. chapter1/section1/subsection1.xml")
    parser.add_argument("--all", action="store_true", help="Translate all eligible XML files; incurs API charges")
    parser.add_argument("--check", action="store_true", help="Validate changed files against the pinned upstream commit; no API calls")
    parser.add_argument("--model", default=os.environ.get("OPENAI_TRANSLATION_MODEL", "gpt-4.1-mini"))
    parser.add_argument("--force", action="store_true", help="Process remaining English in files that already contain Korean")
    a = parser.parse_args()
    paths = sorted(XML.rglob("*.xml")) if a.all or a.check else [(XML / p).resolve() for p in a.file or []]
    if not paths:
        parser.error("Use --file, --all or --check")
    for path in paths:
        if not path.is_relative_to(XML) or not path.is_file():
            parser.error(f"Invalid XML path: {path}")
    if a.check:
        n = 0
        for path in paths:
            before = source_at_base(path)
            after = path.read_text()
            if before != after:
                validate(before, after)
                n += 1
                print("OK", path.relative_to(XML))
        print(f"{n} changed XML files validated.")
        return
    if not os.environ.get("OPENAI_API_KEY"):
        raise SystemExit("OPENAI_API_KEY is required. No request was made.")
    for path in paths:
        print(path.relative_to(XML), flush=True)
        if KOREAN.search(path.read_text()) and not a.force:
            print("  skip existing Korean file")
            continue
        translate(path, a.model)

if __name__ == "__main__":
    main()
