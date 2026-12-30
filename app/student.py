from datetime import datetime, timezone
from flask import Blueprint, current_app, flash, g, redirect, render_template, request, url_for
from . import oid, role_required
from .services import Unavailable, evaluate, recommend, stats

bp = Blueprint("student", __name__)

@bp.route("/dashboard")
@role_required("student")
def dashboard():
    db = current_app.db
    modules = list(db.learning_modules.find())
    names = {m["_id"]: m["title"] for m in modules}
    rows = list(db.submissions.find({"student_id": g.user["_id"]}).sort("date", -1))
    s = stats([{**r, "module": names.get(r["module_id"], "Removed module")} for r in rows])
    done = [m for m in modules if m["_id"] in g.user["completed"]]
    taken = {r["assessment_id"] for r in rows}
    return render_template("dashboard.html", s=s, total=len(modules), done=len(done), rows=rows[:8], names=names,
        pending=[m for m in modules if m not in done],
        untaken=[a for a in db.assessments.find() if a["_id"] not in taken],
        advice=recommend(s["latest"]) if rows else None)

@bp.route("/learn")
@role_required("student")
def learn():
    return render_template("learn.html", modules=list(current_app.db.learning_modules.find().sort("language", 1)))

@bp.route("/learn/<mid>", methods=["GET", "POST"])
@role_required("student")
def module(mid):
    db = current_app.db
    m = db.learning_modules.find_one({"_id": oid(mid)})
    if not m:
        return "Module not found", 404
    if request.method == "POST":
        db.users.update_one({"_id": g.user["_id"]}, {"$addToSet": {"completed": m["_id"]}})
        flash("Module marked complete.")
        return redirect(url_for("student.module", mid=mid))
    return render_template("learn.html", m=m, tests=list(db.assessments.find({"module_id": m["_id"]})))

@bp.route("/test/<aid>", methods=["GET", "POST"])
@role_required("student")
def test(aid):
    db = current_app.db
    a = db.assessments.find_one({"_id": oid(aid)})
    if not a:
        return "Assessment not found", 404
    qs, results, pct, advice, answers = a["questions"], None, None, None, []
    if request.method == "POST":
        answers = [request.form.get(f"q{i}", "")[:10000] for i in range(len(qs))]
        try:
            results = evaluate(a["type"], qs, answers)
        except Unavailable:
            flash("Code checking needs Docker. Start Docker Desktop, pull the image (see README) and submit again. Nothing was saved.")
        else:
            score = sum(r["ok"] for r in results)
            pct = round(100 * score / len(qs), 1)
            advice = recommend(pct)
            db.submissions.insert_one({"student_id": g.user["_id"], "module_id": a["module_id"],
                "assessment_id": a["_id"], "type": a["type"], "title": a["title"], "score": score,
                "total": len(qs), "percentage": pct, "date": datetime.now(timezone.utc), "status": "completed"})
    return render_template("test.html", a=a, results=results, pct=pct, advice=advice, answers=answers)
