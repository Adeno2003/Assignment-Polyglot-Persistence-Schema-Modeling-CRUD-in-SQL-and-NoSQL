import atexit
import os
import sqlite3
from datetime import datetime, timezone
from uuid import UUID, uuid4

from flask import Flask, abort, jsonify, request
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from werkzeug.exceptions import HTTPException

from storage import MongoProjects, SQLiteProjects


def create_app():
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
    mongo = MongoClient(os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017"),
                        serverSelectionTimeoutMS=3000)
    atexit.register(mongo.close)
    stores = {
        "sql": SQLiteProjects(os.getenv("SQLITE_PATH", "data/projects.sqlite3")),
        "mongo": MongoProjects(mongo[os.getenv("MONGO_DB", "polyglot")].projects),
    }

    def store(engine):
        if engine not in stores:
            abort(404, "Unknown database engine")
        return stores[engine]

    def body():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            abort(400, "Expected a JSON object")
        return payload

    def required_text(payload, key):
        value = payload.get(key)
        if not isinstance(value, str) or not 1 <= len(value.strip()) <= 120 or "\x00" in value:
            abort(400, f"{key} must contain 1 to 120 characters")
        return value.strip()

    def checked_id(value):
        try:
            return str(UUID(value))
        except ValueError:
            abort(400, "Expected a UUID")

    def done_value(payload, default=None):
        done = payload.get("done", default)
        if not isinstance(done, bool):
            abort(400, "done must be a boolean")
        return done

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(error=error.description), error.code

    @app.errorhandler(PyMongoError)
    @app.errorhandler(sqlite3.Error)
    def database_error(error):
        app.logger.error("Database operation failed (%s)", type(error).__name__)
        return jsonify(error="Database operation failed"), 503

    @app.route("/api/<engine>/projects", methods=["GET", "POST"])
    def projects(engine):
        db = store(engine)
        if request.method == "GET":
            return jsonify(db.read())
        payload = body()
        name = required_text(payload, "name")
        tasks = payload.get("tasks", [])
        if not isinstance(tasks, list) or len(tasks) > 50:
            abort(400, "tasks must be an array containing at most 50 items")
        now = datetime.now(timezone.utc).isoformat()
        new_tasks = []
        for task in tasks:
            if not isinstance(task, dict):
                abort(400, "Each task must be a JSON object")
            new_tasks.append({
                "id": str(uuid4()),
                "title": required_text(task, "title"),
                "done": done_value(task, False),
                "created_at": now,
            })
        new_tasks.sort(key=lambda task: task["id"])
        project = {"id": str(uuid4()), "name": name, "created_at": now, "tasks": new_tasks}
        return jsonify(db.create(project)), 201

    @app.route("/api/<engine>/projects/<project_id>", methods=["GET", "PATCH", "DELETE"])
    def project(engine, project_id):
        db = store(engine)
        project_id = checked_id(project_id)
        if request.method == "GET":
            result = db.read(project_id)
            if result is None:
                abort(404, "Project not found")
            return jsonify(result)
        if request.method == "PATCH":
            name = required_text(body(), "name")
            if not db.rename(project_id, name):
                abort(404, "Project not found")
            return jsonify(id=project_id, name=name)
        if not db.delete(project_id):
            abort(404, "Project not found")
        return "", 204

    @app.patch("/api/<engine>/projects/<project_id>/tasks/<task_id>")
    def task(engine, project_id, task_id):
        db = store(engine)
        task_id = checked_id(task_id)
        done = done_value(body())
        if not db.update_task(checked_id(project_id), task_id, done):
            abort(404, "Task not found in this project")
        return jsonify(id=task_id, done=done)

    return app
