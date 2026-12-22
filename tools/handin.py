"""Milestone 5: puts what the course page needs into the folder handin/.

    python3 tools/handin.py

The page takes at most 20 files, and none that begins with a dot. Your project has more. So this script
copies the documents, joins your code into code.txt, and packs the JSON files into data.json.
It takes only files that Git knows. Commit first. It needs nothing but Python and Git.
"""

import base64
import json
import lzma
import shutil
import subprocess
import sys
from pathlib import Path

OUT = Path("handin")
COPIES = {
    "README.md": "README.md",
    "docs/proposal.md": "proposal.md",
    "security/report.md": "security-report.md",
    "evidence/apply.txt": "apply.txt",
    "evidence/destroy.txt": "destroy.txt",
}
NEEDED = [
    "product/chunks.json", "product/replies.json", "evaluation/cases.json", "evaluation/requests.json", "evaluation/scorecard.json",
    "evaluation/thresholds.json", "security/attacks.json", "evidence/core.json", "evidence/plan.json", "evidence/traces.json",
    "evidence/cost.json", "evidence/ci.json",
]
READABLE = ["evaluation/cases.json", "evaluation/scorecard.json", "evidence/cost.json", "evidence/ci.json"]
CODE = (".py", ".tf", ".yml", ".yaml", ".toml", ".html", ".css", ".js", ".ts", ".sh", "Dockerfile", ".dockerignore", ".env.example")


def git(*words):
    done = subprocess.run(["git", "-c", "core.quotepath=off", *words], check=False, capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        sys.exit("Git says: " + done.stderr.strip())
    return done.stdout.splitlines()


def join(names):
    """Each file begins with a line that says its name."""
    return "\n".join(f"#### FILE {name}\n{Path(name).read_text(encoding='utf-8').rstrip()}\n" for name in names)


def main():
    if not Path("product/core.py").is_file():
        sys.exit("Run this in the main folder of your project, where the folder product is.")
    known = [name for name in git("ls-files") if not name.startswith("handin/") and Path(name).is_file()]
    waiting = [line for line in git("status", "--porcelain") if "handin" not in line]
    if waiting:
        print("Not committed yet, so perhaps not in the hand-in:", *waiting, sep="\n  ")
    missing = [name for name in [*COPIES, *NEEDED] if name not in known]

    texts = {"files.txt": "\n".join(known) + "\n"}
    texts |= {short: Path(name).read_text(encoding="utf-8") for name, short in COPIES.items() if name in known}
    decisions = [name for name in known if name.startswith("docs/decisions/") and name.endswith(".md")]
    texts["decisions.md"] = join(decisions)
    texts["code.txt"] = join([name for name in known if name.endswith(CODE) and not name.startswith("tools/")])
    data = [name for name in known if name.endswith(".json") and name.split("/")[0] in ("product", "evaluation", "security", "evidence")]
    packed = {name: base64.b85encode(lzma.compress(Path(name).read_bytes(), preset=9)).decode() for name in data}
    texts["data.json"] = json.dumps(packed, indent=1)
    texts |= {name.split("/")[-1]: Path(name).read_text(encoding="utf-8") for name in READABLE if name in known}

    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir()
    for name, text in texts.items():
        (OUT / name).write_text(text, encoding="utf-8")
    size = sum(len(text) for text in texts.values())
    big = [name for name, text in texts.items() if len(text.encode()) > 200_000]
    print(f"{len(texts)} files with {size:,} characters are in {OUT}/")
    if size > 300_000 or big:
        print(f"TOO MUCH for the page: 300,000 characters in all, and 200,000 bytes for one file. Too large: {', '.join(big) or 'the sum'}")
    if len(decisions) < 4:
        missing.append(f"docs/decisions: {len(decisions)} of 4 files")
    if missing:
        print("Missing, or not known to Git:", *missing, sep="\n  ")
    return bool(missing or big or size > 300_000)


if __name__ == "__main__":
    sys.exit(main())
