"""Plants a fault for milestone 3: the second half of every chunk is lost, as after a mistake in the chunker.

    python3 tools/plant.py        changes product/chunks.json

Do this on a branch of its own. To take the fault out again:

    git restore product/chunks.json
"""

import json
import sys
from pathlib import Path

PATH = Path("product/chunks.json")


def cut(chunks):
    return [{**chunk, "text": chunk["text"][: len(chunk["text"]) // 2]} for chunk in chunks]


if __name__ == "__main__":
    if not PATH.is_file():
        sys.exit(f"{PATH} is missing. Run this in the main folder of your repository.")
    chunks = json.loads(PATH.read_text(encoding="utf-8"))
    PATH.write_text(json.dumps(cut(chunks), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"planted: {len(chunks)} chunks lost their second half")
