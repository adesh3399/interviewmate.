"""Builds problems.json from the problems_*.txt source files.

Each source line:  Title @@ Difficulty @@ Topic @@ Description @@ signature @@ reference solution @@ tests
 - solution: a Python expression (wrapped into a function) or a full 'def' using \\n for newlines
 - tests: a Python list; each item is either one argument or a tuple of arguments
Expected outputs are computed by running the reference solution, so they are always correct.

Usage:  python coding/data/build_problems.py
"""
import ast, bisect, collections, functools, itertools, json, math, re, signal, sys
from pathlib import Path

HERE = Path(__file__).parent
TOPIC_FILES = sorted(HERE.glob("problems_*.txt"))
LEVELS = {"E", "M", "H"}


class Timeout(Exception):
    pass


def _alarm(signum, frame):
    raise Timeout()


def slugify(title):
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def build():
    problems, titles, funcs = [], set(), set()
    signal.signal(signal.SIGALRM, _alarm)
    for path in TOPIC_FILES:
        for lineno, line in enumerate(path.read_text().splitlines(), 1):
            if not line.strip():
                continue
            parts = line.split(" @@ ")
            where = f"{path.name}:{lineno}"
            assert len(parts) == 7, f"{where}: expected 7 fields, got {len(parts)}"
            title, level, topic, desc, sig, code, tests_src = [p.strip() for p in parts]
            assert level in LEVELS, f"{where}: bad level {level}"
            assert title not in titles, f"{where}: duplicate title {title}"
            titles.add(title)
            fname = re.match(r"(\w+)\(", sig).group(1)
            assert fname not in funcs, f"{where}: duplicate function name {fname}"
            funcs.add(fname)

            src = code.replace("\\n", "\n")
            if not src.startswith("def "):
                src = f"def {sig}:\n    return {src}"
            ns = dict(math=math, itertools=itertools, functools=functools, collections=collections,
                      re=re, bisect=bisect, Counter=collections.Counter)
            exec(src, ns)
            fn = ns[fname]

            raw_tests = ast.literal_eval(tests_src)
            assert len(raw_tests) >= 4, f"{where}: need at least 4 tests"
            cases = []
            for i, t in enumerate(raw_tests):
                args = list(t) if isinstance(t, tuple) else [t]
                import copy
                signal.alarm(3)
                try:
                    out = fn(*copy.deepcopy(args))
                except Timeout:
                    raise AssertionError(f"{where}: reference timed out on {args}")
                except Exception as e:
                    raise AssertionError(f"{where}: reference failed on {args}: {e!r}")
                finally:
                    signal.alarm(0)
                cases.append({
                    "args": json.dumps(args), "expected": json.dumps(out),
                    "hidden": i == len(raw_tests) - 1,
                })
            starter = f"def {sig}:\n    # Write your code here\n    pass\n"
            problems.append(dict(title=title, slug=slugify(title), difficulty=level, topic=topic,
                                 description=desc, function_name=fname, starter=starter, cases=cases))
    (HERE / "problems.json").write_text(json.dumps(problems, indent=1))
    from collections import Counter as C
    print(f"Built {len(problems)} problems.")
    print("By level:", dict(C(p["difficulty"] for p in problems)))
    print("By topic:", dict(C(p["topic"] for p in problems)))


if __name__ == "__main__":
    build()
