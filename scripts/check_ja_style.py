#!/usr/bin/env python3
import argparse
import json
import re
import sys
from pathlib import Path

RULES_PATH = Path(__file__).resolve().parent / "ja-style-rules.json"
SENTENCE_END_RE = re.compile(r"(ます|ました|です|でした)[。！？]")
REPEAT_THRESHOLD = 3


def load_rules():
    return json.loads(RULES_PATH.read_text(encoding="utf-8"))


def check_line_rules(text, rules):
    hits = []
    for rule in rules:
        for m in re.finditer(rule["pattern"], text):
            hits.append((m.group(0), rule["note"], rule["good"]))
    return hits


def check_sentence_ending_repetition(text):
    hits = []
    run_val, run_len = None, 0
    for ending in SENTENCE_END_RE.findall(text):
        run_len = run_len + 1 if ending == run_val else 1
        run_val = ending
        if run_len == REPEAT_THRESHOLD:
            hits.append(ending)
    return hits


def check_file(path, rules):
    text = path.read_text(encoding="utf-8")
    messages = [
        f"「{matched}」: {note}。例: {' / '.join(good)}"
        for matched, note, good in check_line_rules(text, rules)
    ]
    for ending in check_sentence_ending_repetition(text):
        messages.append(f"文末「{ending}」が{REPEAT_THRESHOLD}文以上連続しています。")
    for message in messages:
        print(f"{path}: {message}", file=sys.stderr)
    return bool(messages)


def main():
    parser = argparse.ArgumentParser(description="指定したMarkdownの日本語表現を確認します。")
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args()
    for path in args.paths:
        if path.suffix.lower() != ".md" or not path.is_file():
            parser.error(f"Markdownファイルを指定してください: {path}")
    rules = load_rules()
    results = [check_file(path, rules) for path in args.paths]
    return int(any(results))


if __name__ == "__main__":
    sys.exit(main())
