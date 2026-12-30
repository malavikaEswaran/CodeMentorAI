"""Scoring, analysis, recommendations and sandboxed code execution."""
import subprocess, uuid
import numpy as np
import pandas as pd
from sklearn.tree import DecisionTreeClassifier

LEVELS = [("Needs improvement", "Revise the notes, then retry the beginner program."),
          ("Basic understanding", "Review weak topics and do more practice questions."),
          ("Good progress", "Try the intermediate exercises."),
          ("Excellent performance", "Move on to advanced programs.")]
# The tree only reproduces fixed score bands; it is not learning from student data.
_x = (np.arange(1001) / 10).reshape(-1, 1)
_tree = DecisionTreeClassifier().fit(_x, np.digitize(_x.ravel(), [40, 60, 80]))

def recommend(pct):
    return LEVELS[int(_tree.predict([[pct]])[0])]

def stats(rows):
    if not rows:
        return {"attempts": 0, "average": 0, "highest": 0, "lowest": 0, "latest": 0, "modules": {}}
    df = pd.DataFrame(rows).sort_values("date")
    p = df["percentage"]
    return {"attempts": len(df), "average": round(float(p.mean()), 1), "highest": float(p.max()),
            "lowest": float(p.min()), "latest": float(p.iloc[-1]),
            "modules": df.groupby("module")["percentage"].mean().round(1).to_dict()}

class Unavailable(Exception):
    pass

def normalise(text):
    return "\n".join(line.rstrip() for line in str(text).strip().splitlines())

def run_python(code, stdin=""):
    """Run code in a throwaway Docker container. There is deliberately no local fallback."""
    image, name = "python:3.12-alpine", "cm-" + uuid.uuid4().hex
    try:
        subprocess.run(["docker", "image", "inspect", image], check=True, capture_output=True, timeout=10)
        p = subprocess.Popen(
            ["docker", "run", "--rm", "-i", "--name", name, "--network", "none", "--memory", "128m",
             "--cpus", "0.5", "--pids-limit", "64", "--read-only", "--cap-drop", "ALL",
             "--security-opt", "no-new-privileges", "--user", "65534", "--log-driver", "none",
             image, "timeout", "5", "python", "-I", "-c", code],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        raise Unavailable
    try:
        p.stdin.write(stdin.encode())
        p.stdin.close()
        out = p.stdout.read(10000)  # capped; the container's own timeout ends the read
        ok = len(out) < 10000 and p.wait(timeout=10) == 0
    except (OSError, subprocess.SubprocessError):
        out, ok = b"", False
    finally:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True)
        p.kill()
    return ok, out.decode(errors="replace")

def evaluate(kind, questions, answers):
    results = []
    for q, a in zip(questions, answers):
        if kind in ("coding", "debugging"):
            passed = 0
            for t in q["tests"]:
                ok, out = run_python(a, t["input"])
                passed += ok and normalise(out) == normalise(t["output"])
            results.append({"ok": passed == len(q["tests"]), "note": f"{passed} of {len(q['tests'])} tests passed"})
        else:
            ok = normalise(a) == normalise(q["answer"])
            results.append({"ok": ok, "note": "Correct" if ok else f"Expected: {q['answer']}"})
    return results
