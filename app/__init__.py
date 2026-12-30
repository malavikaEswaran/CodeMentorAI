import os, secrets
from functools import wraps
from bson import ObjectId
from dotenv import load_dotenv
from flask import Flask, abort, g, redirect, request, session, url_for
from pymongo import MongoClient

def oid(value):
    if not ObjectId.is_valid(value):
        abort(404)
    return ObjectId(value)

def role_required(role):
    def wrap(view):
        @wraps(view)
        def inner(*a, **kw):
            if not g.user:
                return redirect(url_for("auth.login"))
            if g.user["role"] != role:
                abort(403)
            return view(*a, **kw)
        return inner
    return wrap

def create_app(db=None):
    load_dotenv()
    app = Flask(__name__)
    key = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    app.config.update(SECRET_KEY=key, SESSION_COOKIE_SAMESITE="Lax", MAX_CONTENT_LENGTH=200_000)
    if db is None:
        db = MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=8000)[os.getenv("DB_NAME", "codementor")]
        db.users.create_index("email", unique=True)
    app.db = db

    @app.before_request
    def guard():
        uid = session.get("uid")
        g.user = db.users.find_one({"_id": ObjectId(uid)}) if uid else None
        session.setdefault("csrf", secrets.token_hex(16))
        if request.method == "POST" and request.form.get("csrf") != session["csrf"]:
            abort(400, "Your form expired. Reload the page and try again.")

    from .auth import bp as auth
    from .student import bp as student
    from .admin import bp as admin
    for bp in (auth, student, admin):
        app.register_blueprint(bp)
    return app
