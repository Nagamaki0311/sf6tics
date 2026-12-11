"""Export sf6tics as a static site with a same-origin browser analysis engine."""

import argparse
import json
from pathlib import Path
from shutil import copyfile
import sys
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from coaching import ANTI_AIR
from frame_data import load_catalog

RUNTIME_FILES = ("pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "pyodide-lock.json", "python_stdlib.zip")


def write_json(path, content):
    path.write_text(json.dumps(content, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def build(output):
    # Never replace files in a source checkout or in an unrelated output directory.
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise ValueError("output directory must be empty")
    source, roster = load_catalog()
    characters = output / "data/characters"
    characters.mkdir(parents=True)
    catalog = [
        {"id": item["id"], "name": item["name"], "moveCount": len(item["moves"]), "coached": item["id"] in ANTI_AIR}
        for item in roster.values()
    ]
    write_json(output / "data/catalog.json", {"source": source, "characters": catalog})
    for identifier, fighter in roster.items():
        write_json(characters / f"{identifier}.json", fighter)
    copyfile(ROOT / "data/NOTICE.md", output / "data/NOTICE.md")
    for filename in ("app.js", "styles.css", "static-analysis.js", "analysis-worker.js", "_headers"):
        copyfile(ROOT / "web" / filename, output / filename)
    html = (ROOT / "web/index.html").read_text(encoding="utf-8")
    html = html.replace("<html lang=\"ja\">", "<html lang=\"ja\" data-hosting=\"static\">", 1)
    html = html.replace('<script defer src="app.js">', '<script defer src="static-analysis.js"></script>\n  <script defer src="app.js">', 1)
    (output / "index.html").write_text(html, encoding="utf-8")
    (output / "examples").mkdir()
    copyfile(ROOT / "examples/scenes.json", output / "examples/scenes.json")
    with ZipFile(output / "analysis-engine.zip", "w", compression=ZIP_DEFLATED) as archive:
        for filename in ("sf6tics.py", "coaching.py", "frame_data.py", "data/frames.json.gz", "data/NOTICE.md"):
            archive.write(ROOT / filename, arcname=filename)
    runtime = output / "runtime"
    runtime.mkdir()
    for filename in ("PYODIDE-LICENSE.txt", "PYTHON-LICENSE.txt", "NOTICE.txt"):
        copyfile(ROOT / "licenses" / filename, runtime / filename)
    for filename in RUNTIME_FILES:
        copyfile(ROOT / "node_modules/pyodide" / filename, runtime / filename)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.output)
    print(f"Static sf6tics built in {args.output}")


if __name__ == "__main__":
    main()
