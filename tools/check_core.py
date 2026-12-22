"""Milestone 2: asks your running product the 15 questions of the proposal.

    docker compose up --build --detach --wait
    python3 tools/check_core.py

It needs no key and nothing but Python. It writes evidence/core.json.
"""

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

URL = "http://127.0.0.1:8000"
DONE = "core ok: the 15 questions of the proposal are answered in replay mode"


def squeeze(text):
    """Small differences that do not matter: spaces, capitals and curly quotes."""
    return " ".join(text.replace("’", "'").replace("“", '"').replace("”", '"').lower().split())


def call(path, body=None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(URL + path, data, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as reply:
        return json.loads(reply.read())


def problems(case, result, chunks):
    """What is wrong with the form of one result. Whether the answer is right is for your evaluation."""
    missing = [key for key in ("answer", "refused", "citations", "trace") if key not in result]
    if missing:
        return [f"the reply has no {', '.join(missing)}"]
    found = []
    if result["refused"] and result["citations"]:
        found.append("a refusal has citations")
    if not result["refused"] and not result["citations"]:
        found.append("an answer has no citation")
    for one in result["citations"]:
        if squeeze(one["quote"]) not in squeeze(chunks.get(one["chunk"], "")) or not one["quote"].strip():
            found.append(f"the quote {one['quote'][:50]!r} is not in the chunk {one['chunk']}")
    kinds = [step.get("step") for step in result["trace"].get("steps", [])]
    if "search" not in kinds or "model" not in kinds:
        found.append("the trace needs at least one step search and one step model")
    return found


def main():
    for name in ("evaluation/cases.json", "product/chunks.json"):
        if not Path(name).is_file():
            sys.exit(f"{name} is missing. Run this in the main folder of your repository, after you made the file.")
    cases = [case for case in json.loads(Path("evaluation/cases.json").read_text(encoding="utf-8")) if case.get("proposal")]
    chunks = {chunk["id"]: chunk["text"] for chunk in json.loads(Path("product/chunks.json").read_text(encoding="utf-8"))}
    faults, rows = [], []
    if len(cases) != 15:
        faults.append(f"evaluation/cases.json has {len(cases)} cases with \"proposal\": true. It should have 15")
    try:
        call("/health")
    except (OSError, ValueError) as error:
        sys.exit(f"{URL}/health does not answer: {error}. Is the product running? docker compose ps")
    for case in cases:
        try:
            result = call("/ask", {"question": case["question"]})
        except urllib.error.HTTPError as error:
            faults.append(f"{case['id']}: the product answered with status {error.code}: {error.read().decode()[:150]}")
            continue
        bad = problems(case, result, chunks)
        faults += [f"{case['id']}: {text}" for text in bad]
        if bad:
            continue
        tools = [step["name"] for step in result["trace"]["steps"] if step["step"] == "tool"]
        rows.append({"id": case["id"], "answer": result["answer"], "refused": result["refused"], "citations": result["citations"], "tools": tools})
        print(f"{case['id']}  {'refused' if result['refused'] else str(len(result['citations'])) + ' cited':8} {', '.join(tools)}".rstrip())
    if rows and not any(row["tools"] for row in rows):
        faults.append("no question used a tool. At least one of the 15 should")
    Path("evidence").mkdir(exist_ok=True)
    Path("evidence/core.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("\n".join(["Repair this:", *faults]) if faults else DONE)
    return bool(faults)


if __name__ == "__main__":
    sys.exit(main())
