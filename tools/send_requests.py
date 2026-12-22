"""Milestone 4: sends the 50 questions of evaluation/requests.json to the deployed function.

    python3 tools/send_requests.py NAME-OF-THE-FUNCTION

It uses the AWS CLI with the settings of your terminal, and writes the 50 traces to evidence/traces.json.
"""

import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def send(name, question, file):
    done = subprocess.run(["aws", "lambda", "invoke", "--function-name", name, "--cli-binary-format", "raw-in-base64-out",
                           "--payload", json.dumps({"question": question}), str(file)], check=False, capture_output=True, text=True)
    if done.returncode:
        sys.exit(done.stderr.strip())
    reply = json.loads(file.read_text(encoding="utf-8"))
    if "trace" not in reply:
        sys.exit(f"No trace came back for {question!r}: {json.dumps(reply)[:300]}")
    return reply["trace"]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    for name in ("evaluation/requests.json",):
        if not Path(name).is_file():
            sys.exit(f"{name} is missing. Run this in the main folder of your repository, after you made the file.")
    questions = json.loads(Path("evaluation/requests.json").read_text(encoding="utf-8"))
    if len(questions) != 50:
        sys.exit(f"evaluation/requests.json has {len(questions)} questions. It should be a list of 50.")
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(2) as pool:
        first = send(sys.argv[1], questions[0], Path(folder, "0"))
        rest = pool.map(lambda pair: send(sys.argv[1], pair[1], Path(folder, str(pair[0]))), enumerate(questions[1:], start=1))
        traces = [first, *rest]
    Path("evidence").mkdir(exist_ok=True)
    Path("evidence/traces.json").write_text(json.dumps(traces, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(traces)} requests sent, {len(traces)} traces saved in evidence/traces.json")


if __name__ == "__main__":
    main()
