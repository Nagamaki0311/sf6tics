"""Build the offline frame-data snapshot from a checked-out sf6-sensei revision."""

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[1]
GENERATED = "packages/data/src/generated"
UPSTREAM = "https://github.com/RyoSogawa/sf6-sensei"
FIELDS = (
    "category", "startup", "active", "recovery", "onHit", "onBlock",
    "damage", "damageText", "invuln", "armor", "attackRange", "cancel",
    "properties", "driveGauge", "superGauge", "totalFrames",
)


def build_snapshot(checkout):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(checkout), *args], text=True)

    revision = git("rev-parse", "HEAD").strip()
    index = git("show", f"{revision}:{GENERATED}/index.ts")
    generated_at = re.search(r"export const generatedAt = '([^']+)'", index)
    files = sorted(set(re.findall(r"from '\./([a-z_]+\.json)'", index)))
    if not generated_at or not files:
        raise ValueError("sf6-sensei generated index has an unexpected format")

    roster = []
    for filename in files:
        fighter = json.loads(git("show", f"{revision}:{GENERATED}/{filename}"))
        repeated = Counter(move["id"] for move in fighter["moves"])
        occurrences = Counter()
        moves = []
        for raw in fighter["moves"]:
            source_id = raw["id"]
            occurrences[source_id] += 1
            move_id = source_id
            if repeated[source_id] > 1:
                move_id = f"{source_id}#{occurrences[source_id]}"
            move = {field: raw[field] for field in FIELDS}
            move.update(
                id=move_id, name=raw["name"], input=raw["input"],
                aliases=raw["aliases"], source=raw["source"],
            )
            moves.append(move)
        if not moves or len({move["id"] for move in moves}) != len(moves):
            raise ValueError(f"invalid move list for {fighter['id']}")
        roster.append({**{k: fighter[k] for k in ("id", "name", "hp", "movement")}, "moves": moves})
    return {
        "schema": 1,
        "source": {
            "name": "SuperCombo Wiki / SF6 Sensei",
            "url": UPSTREAM,
            "revision": revision,
            "generatedAt": generated_at[1],
            "license": "CC-BY-SA-4.0",
            "licenseUrl": "https://creativecommons.org/licenses/by-sa/4.0/",
        },
        "characters": roster,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    args = parser.parse_args()
    snapshot = build_snapshot(args.checkout)
    data = json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")).encode()
    target = ROOT / "data" / "frames.json.gz"
    temporary = target.with_suffix(".tmp")
    temporary.write_bytes(gzip.compress(data, mtime=0))
    temporary.replace(target)
    characters = snapshot["characters"]
    print(f"{len(characters)} characters, {sum(len(c['moves']) for c in characters)} moves")


if __name__ == "__main__":
    main()
