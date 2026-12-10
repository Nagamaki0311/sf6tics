#!/usr/bin/env python3
"""Check project001's local configuration and documentation references."""

import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
SETTINGS = ROOT / ".claude/settings.json"
DOCS = ("README.md", "AGENTS.md", "CLAUDE.md")
PROJECT_FILE = re.compile(r'\$(?:CLAUDE_PROJECT_DIR|\{CLAUDE_PROJECT_DIR\})/([^"\s;]+)')
INLINE_LINK = re.compile(r'\]\(\s*(?:<([^>]+)>|([^\s)]+))')


def check_settings(errors):
    try:
        settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        errors.append(f".claude/settings.json: {error}")
        return

    try:
        if not isinstance(settings, dict):
            raise TypeError("expected a JSON object")
        hooks = settings.get("hooks", {})
        commands = [
            hook["command"]
            for groups in hooks.values()
            for group in groups
            for hook in group["hooks"]
            if hook.get("type") == "command"
        ]
        if "subagentStatusLine" in settings:
            commands.append(settings["subagentStatusLine"]["command"])
        for command in commands:
            for filename in PROJECT_FILE.findall(command):
                if not (ROOT / filename).is_file():
                    errors.append(f".claude/settings.json: missing local file {filename}")
    except (AttributeError, KeyError, TypeError) as error:
        errors.append(f".claude/settings.json: invalid hook or status line configuration ({error})")


def check_docs(errors):
    for filename in DOCS:
        source = ROOT / filename
        try:
            lines = source.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError) as error:
            errors.append(f"{filename}: {error}")
            continue
        fence = None
        for number, line in enumerate(lines, start=1):
            marker = re.match(r" {0,3}(`{3,}|~{3,})(.*)", line)
            if marker:
                if fence is None:
                    fence = marker[1]
                elif marker[1].startswith(fence) and not marker[2].strip():
                    fence = None
                continue
            if fence:
                continue
            targets = [angle or bare for angle, bare in INLINE_LINK.findall(line)]
            if filename == "CLAUDE.md" and re.fullmatch(r"@[^\s]+\.md", line):
                targets.append(line[1:])
            for target in targets:
                url = urlsplit(target)
                if not url.scheme and not url.netloc and url.path:
                    path = source.parent / unquote(url.path)
                    if not path.exists():
                        errors.append(f"{filename}:{number}: missing local target {target}")


def main():
    errors = []
    check_settings(errors)
    check_docs(errors)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("Template configuration and local references passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
