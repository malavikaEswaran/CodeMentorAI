import mongomock, pytest
from app import create_app, services
from scripts.seed_data import seed

@pytest.fixture
def env():
    db = mongomock.MongoClient().db
    seed(db, "admin@test.com", "adminpass1")
    return create_app(db).test_client(), db

def post(c, url, **data):
    c.get("/")
    with c.session_transaction() as s:
        data["csrf"] = s["csrf"]
    return c.post(url, data=data)

def student(c):
    post(c, "/register", name="Ravi", email="r@test.com", password="password1")
    post(c, "/login", email="r@test.com", password="password1")

def test_auth_and_roles(env):
    c, db = env
    assert c.get("/dashboard").status_code == 302
    student(c)
    assert db.users.find_one({"email": "r@test.com"})["password"] != "password1"
    assert c.get("/dashboard").status_code == 200
    assert c.get("/admin/").status_code == 403
    assert c.post("/logout").status_code == 400  # no CSRF token

def test_learning_and_assessments(env, monkeypatch):
    c, db = env
    student(c)
    for m in db.learning_modules.find():
        assert c.get(f"/learn/{m['_id']}").status_code == 200
    def fake(code, stdin=""):
        return True, {"2\n3": "5", "-1\n1": "0", "4": "16"}[stdin]
    monkeypatch.setattr(services, "run_python", fake)
    for a in db.assessments.find():
        assert c.get(f"/test/{a['_id']}").status_code == 200
        data = {f"q{i}": q.get("answer", "code") for i, q in enumerate(a["questions"])}
        assert b"Score 100.0%" in post(c, f"/test/{a['_id']}", **data).data
    assert b"Excellent performance" in c.get("/dashboard").data

def test_no_docker_saves_nothing(env, monkeypatch):
    c, db = env
    student(c)
    def down(*a):
        raise services.Unavailable
    monkeypatch.setattr(services, "run_python", down)
    a = db.assessments.find_one({"type": "coding"})
    assert b"needs Docker" in post(c, f"/test/{a['_id']}", q0="x").data
    assert db.submissions.count_documents({}) == 0

def test_admin_crud(env):
    c, db = env
    post(c, "/login", email="admin@test.com", password="adminpass1")
    assert c.get("/admin/").status_code == 200
    post(c, "/admin/learning_modules/new", json='{"language":"C","title":"Pointers","notes":"","example":"","explanation":"","output":"","practice":""}')
    m = db.learning_modules.find_one({"title": "Pointers"})
    assert c.get(f"/admin/learning_modules/{m['_id']}").status_code == 200
    post(c, f"/admin/learning_modules/{m['_id']}", delete="1")
    assert not db.learning_modules.find_one({"title": "Pointers"})

def test_analysis():
    assert [services.recommend(x)[0] for x in (39.9, 40, 60, 80)] == [l[0] for l in services.LEVELS]
    s = services.stats([{"percentage": 50.0, "date": 1, "module": "a"}, {"percentage": 100.0, "date": 2, "module": "a"}])
    assert (s["average"], s["highest"], s["lowest"], s["latest"]) == (75, 100, 50, 100)
