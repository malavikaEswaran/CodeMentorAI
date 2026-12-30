from flask import Blueprint, current_app, flash, g, redirect, render_template, request, session, url_for
from pymongo.errors import DuplicateKeyError
from werkzeug.security import check_password_hash, generate_password_hash

bp = Blueprint("auth", __name__)

@bp.route("/")
def home():
    if g.user:
        return redirect(url_for("admin.home" if g.user["role"] == "admin" else "student.dashboard"))
    return render_template("auth.html", mode="home")

@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        f, users = request.form, current_app.db.users
        name, email, pw = f.get("name", "").strip(), f.get("email", "").strip().lower(), f.get("password", "")
        if not name or "@" not in email or len(pw) < 8:
            flash("Enter your name, a valid email and a password of 8 or more characters.")
        elif users.find_one({"email": email}):
            flash("That email is already registered. Log in instead.")
        else:
            try:
                users.insert_one({"name": name, "email": email, "password": generate_password_hash(pw),
                                  "role": "student", "completed": []})
                flash("Account created. Log in to start.")
                return redirect(url_for("auth.login"))
            except DuplicateKeyError:
                flash("That email is already registered.")
    return render_template("auth.html", mode="register")

@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = current_app.db.users.find_one({"email": request.form.get("email", "").strip().lower()})
        if user and check_password_hash(user["password"], request.form.get("password", "")):
            session.clear()
            session["uid"] = str(user["_id"])
            return redirect(url_for("auth.home"))
        flash("Email or password is incorrect.")
    return render_template("auth.html", mode="login")

@bp.route("/admin/login")
def admin_login():
    return render_template("auth.html", mode="login", admin=True)

@bp.route("/profile", methods=["POST"])
def profile():
    name = request.form.get("name", "").strip()
    if g.user and name:
        current_app.db.users.update_one({"_id": g.user["_id"]}, {"$set": {"name": name}})
        flash("Profile saved.")
    return redirect(url_for("auth.home"))

@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("auth.home"))
