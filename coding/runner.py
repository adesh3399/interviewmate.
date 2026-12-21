"""Runs student Python code against test cases in a separate process.

IMPORTANT: this is NOT a secure sandbox. A subprocess with a timeout stops
infinite loops, but malicious code could still read files or use the network.
For production, run code in Docker/gVisor or use a service such as Judge0.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from django.conf import settings

HARNESS = '''
import json, sys
__cases = json.loads(sys.stdin.read())
__out = []
for __args in __cases:
    try:
        __out.append({{"ok": True, "value": {func}(*__args)}})
    except Exception as __e:
        __out.append({{"ok": False, "error": type(__e).__name__ + ": " + str(__e)}})
print("__RESULT__" + json.dumps(__out, default=str))
'''


def run_tests(code, function_name, test_cases):
    """Return (passed, total, error_message, per_case_results)."""
    cases = [json.loads(tc.args_json) for tc in test_cases]
    total = len(cases)
    script = code + "\n" + HARNESS.format(func=function_name)

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "solution.py"
        path.write_text(script)
        try:
            proc = subprocess.run(
                [sys.executable, "-I", str(path)],
                input=json.dumps(cases), capture_output=True, text=True,
                timeout=settings.CODE_RUN_TIMEOUT_SECONDS, cwd=tmp,
            )
        except subprocess.TimeoutExpired:
            return 0, total, "Time limit exceeded (possible infinite loop).", []

    if proc.returncode != 0:
        lines = proc.stderr.strip().splitlines()
        return 0, total, lines[-1] if lines else "Your code crashed.", []

    marker = next((l for l in proc.stdout.splitlines() if l.startswith("__RESULT__")), None)
    if marker is None:
        return 0, total, "No result produced. Did you define the required function?", []

    outputs = json.loads(marker[len("__RESULT__"):])
    results, passed = [], 0
    for tc, out in zip(test_cases, outputs):
        expected = json.loads(tc.expected_json)
        ok = out["ok"] and out["value"] == expected
        passed += ok
        results.append({
            "ok": ok, "hidden": tc.is_hidden,
            "args": tc.args_json, "expected": tc.expected_json,
            "got": json.dumps(out.get("value")) if out["ok"] else out["error"],
        })
    return passed, total, "", results
