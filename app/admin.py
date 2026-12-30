from bson import json_util
from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from . import oid, role_required
from .services import stats

bp = Blueprint("admin", __name__, url_prefix="/admin")
KINDS = {
    "learning_modules": {"language": "Python", "title": "New module", "notes": "", "example": "", "explanation": "", "output": "", "practice": ""},
    "assessments": {"module_id": "paste a module id", "title": "New quiz", "type": "mcq",
                    "questions": [{"prompt": "2 + 2?", "options": ["1", "2", "3", "4"], "answer": "4"}]},
}

def validate(kind, doc):
    if not isinstance(doc, dict) or not set(KINDS[kind]) <= set(doc):
        raise ValueError("Keep every field from the template.")
    if kind == "assessments":
        if doc["type"] not in ("mcq", "output", "coding", "debugging") or not doc["questions"]:
            raise ValueError("Use type mcq, output, coding or debugging, with at least one question.")
        need = "tests" if doc["type"] in ("coding", "debugging") else "answer"
        for q in doc["questions"]:
            if "prompt" not in q or not q.get(need):
                raise ValueError(f"Each question needs prompt and {need}.")
            if need == "tests" and not all("input" in t and "output" in t for t in q["tests"]):
                raise ValueError("Each test needs input and output.")
            if doc["type"] == "mcq" and (len(q.get("options", [])) != 4 or q["answer"] not in q["options"]):
                raise ValueError("MCQs need four options, one matching the answer.")
        doc["module_id"] = oid(str(doc["module_id"]))

@bp.route("/")
@role_required("admin")
def home():
    db = current_app.db
    students = list(db.users.find({"role": "student"}))
    names = {u["_id"]: u["name"] for u in students}
    rows = list(db.submissions.find().sort("date", -1))
    s = stats([{**r, "module": names.get(r["student_id"], "?")} for r in rows])
    return render_template("admin.html", students=students, rows=rows[:50], names=names, s=s,
        data={k: list(db[k].find()) for k in KINDS})

@bp.route("/<kind>/<key>", methods=["GET", "POST"])
@role_required("admin")
def edit(kind, key):
    if kind not in KINDS:
        return "Not found", 404
    col = current_app.db[kind]
    doc = KINDS[kind] if key == "new" else col.find_one({"_id": oid(key)}, {"_id": 0})
    if doc is None:
        return "Not found", 404
    text = json_util.dumps(doc, indent=2) if key == "new" else \
        json_util.dumps({k: str(v) if k == "module_id" else v for k, v in doc.items()}, indent=2)
    if request.method == "POST":
        if "delete" in request.form and key != "new":
            col.delete_one({"_id": oid(key)})
            if kind == "learning_modules":
                current_app.db.assessments.delete_many({"module_id": oid(key)})
            return redirect(url_for("admin.home"))
        text = request.form.get("json", "")
        try:
            new = json_util.loads(text)
            validate(kind, new)
            new.pop("_id", None)
            if key == "new":
                col.insert_one(new)
            else:
                col.replace_one({"_id": oid(key)}, new)
            flash("Saved.")
            return redirect(url_for("admin.home"))
        except (ValueError, TypeError, KeyError) as e:
            flash(f"Not saved: {e}")
    return render_template("admin.html", edit=text, kind=kind, key=key)
