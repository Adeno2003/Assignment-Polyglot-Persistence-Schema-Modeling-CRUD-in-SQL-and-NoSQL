"""Run against the local API with the same SQLite and Mongo settings."""
import json
import os
import sqlite3
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

from pymongo import MongoClient

from storage import SQLiteProjects

BASE = os.getenv("API_URL", "http://127.0.0.1:5000")


def call(method, path, expected, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    request = Request(BASE + path, data=data, method=method,
                      headers={"Content-Type": "application/json"})
    try:
        response = urlopen(request, timeout=10)
    except HTTPError as error:
        response = error
    with response:
        raw = response.read()
        assert response.code == expected, (method, path, response.code, raw)
        print(f"{method:6} {path} → {expected}")
        return json.loads(raw) if raw else None


def sql_constraints(db):
    invalid_task = (str(uuid4()), str(uuid4()), "Orphan", 0, "2026-01-01")
    try:
        with db.connect() as connection:
            connection.execute("INSERT INTO tasks VALUES (?, ?, ?, ?, ?)", invalid_task)
    except sqlite3.IntegrityError as error:
        print(f"Orphan rejected by SQLite: {error}")
    else:
        raise AssertionError("SQLite accepted an orphan")

    parent_id = str(uuid4())
    task_id = str(uuid4())
    try:
        with db.connect() as connection:
            connection.execute("INSERT INTO projects VALUES (?, ?, ?)",
                               (parent_id, "Rollback demo", "2026-01-01"))
            connection.execute("INSERT INTO tasks VALUES (?, ?, ?, ?, ?)",
                               (task_id, parent_id, "Valid task", 0, "2026-01-01"))
            connection.execute("INSERT INTO tasks VALUES (?, ?, ?, ?, ?)",
                               (str(uuid4()), parent_id, "", 0, "2026-01-01"))
    except sqlite3.IntegrityError:
        with db.connect() as connection:
            assert db.read(parent_id) is None
            assert connection.execute(
                "SELECT COUNT(*) FROM tasks WHERE id = ?", (task_id,)
            ).fetchone()[0] == 0
        print("SQLite rolled back both the project and its first task")
    else:
        raise AssertionError("Invalid title was accepted")


def demo(engine, inspect, cleanup):
    root = f"/api/{engine}/projects"
    call("POST", root, 400, {"name": " "})
    call("POST", root, 400, {"name": "x" * 121})
    call("POST", root, 400, {"name": "Demo", "tasks": [{"title": " "}]})
    call("GET", root + "/bad-id", 400)
    empty = call("POST", root, 201, {"name": "Empty project"})
    empty_path = f"{root}/{empty['id']}"
    try:
        assert call("GET", empty_path, 200)["tasks"] == []
    finally:
        call("DELETE", empty_path, 204)

    project = call("POST", root, 201, {"name": "Website launch",
                                     "tasks": [{"title": "Write homepage"}]})
    path = f"{root}/{project['id']}"
    task = project["tasks"][0]
    try:
        assert project in call("GET", root, 200)
        assert call("GET", path, 200) == project
        title = "Client's website"
        assert call("PATCH", path, 200, {"name": title})["name"] == title
        task_path = f"{path}/tasks/{task['id']}"
        call("PATCH", task_path, 400, {"done": "yes"})
        call("PATCH", f"{path}/tasks/{uuid4()}", 404, {"done": True})
        call("PATCH", task_path, 200, {"done": True})
        updated = call("GET", path, 200)
        assert updated["name"] == title and updated["tasks"][0]["done"] is True
        inspect(project["id"])
    finally:
        call("DELETE", path, 204)
    call("GET", path, 404)
    assert all(item["id"] != project["id"] for item in call("GET", root, 200))
    cleanup(project["id"])


def main():
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("engine", choices=["sql", "mongo", "all"], default="all", nargs="?")
    args = parser.parse_args()

    if args.engine in ("sql", "all"):
        db = SQLiteProjects(os.getenv("SQLITE_PATH", "data/projects.sqlite3"))

        def show_sql(project_id):
            with db.connect() as connection:
                rows = connection.execute(
                    """SELECT p.name, t.title, t.done FROM projects p
                       JOIN tasks t ON t.project_id = p.id WHERE p.id = ?""",
                    (project_id,),
                ).fetchall()
                print("SQLite CLI joined rows:", [dict(row) for row in rows])
                assert len(rows) == 1 and rows[0]["done"] == 1

        def verify_cascade(project_id):
            with db.connect() as connection:
                count = connection.execute(
                    "SELECT COUNT(*) FROM tasks WHERE project_id = ?", (project_id,)
                ).fetchone()[0]
                assert count == 0
                print("SQLite child rows after cascade:", count)

        demo("sql", show_sql, verify_cascade)
        sql_constraints(db)

    if args.engine in ("mongo", "all"):
        uri = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017")
        with MongoClient(uri, serverSelectionTimeoutMS=3000) as client:
            projects = client[os.getenv("MONGO_DB", "polyglot")].projects

            def show_mongo(project_id):
                document = projects.find_one({"_id": project_id})
                assert document["tasks"][0]["done"] is True
                print("MongoDB CLI document from one find_one:")
                print(json.dumps(document, indent=2))

            def verify_delete(project_id):
                assert projects.find_one({"_id": project_id}) is None
                print("MongoDB document is gone")

            demo("mongo", show_mongo, verify_delete)
    print("All selected QA checks passed")


if __name__ == "__main__":
    main()
