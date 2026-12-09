import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path


class SQLiteProjects:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript(Path(__file__).with_name("schema.sql").read_text())

    @contextmanager
    def connect(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("PRAGMA foreign_keys = ON")
            db.row_factory = sqlite3.Row
            with db:
                yield db

    def create(self, project):
        with self.connect() as db:
            db.execute(
                "INSERT INTO projects VALUES (:id, :name, :created_at)", project
            )
            db.executemany(
                """INSERT INTO tasks VALUES
                   (:id, :project_id, :title, :done, :created_at)""",
                [{**task, "project_id": project["id"]} for task in project["tasks"]],
            )
        return project

    def read(self, project_id=None):
        query = """
            SELECT p.id, p.name, p.created_at, t.id AS task_id,
                   t.title, t.done, t.created_at AS task_created_at
            FROM projects AS p LEFT JOIN tasks AS t ON t.project_id = p.id
        """
        params = ()
        if project_id is not None:
            query += " WHERE p.id = ?"
            params = (project_id,)
        query += " ORDER BY p.created_at, p.id, t.created_at, t.id"
        with self.connect() as db:
            rows = db.execute(query, params).fetchall()
        projects = {}
        for row in rows:
            project = projects.setdefault(row["id"], {
                "id": row["id"],
                "name": row["name"],
                "created_at": row["created_at"],
                "tasks": [],
            })
            if row["task_id"] is not None:
                project["tasks"].append({
                    "id": row["task_id"],
                    "title": row["title"],
                    "done": bool(row["done"]),
                    "created_at": row["task_created_at"],
                })
        return projects.get(project_id) if project_id else list(projects.values())

    def rename(self, project_id, name):
        with self.connect() as db:
            return db.execute(
                "UPDATE projects SET name = ? WHERE id = ?", (name, project_id)
            ).rowcount

    def update_task(self, project_id, task_id, done):
        with self.connect() as db:
            return db.execute(
                "UPDATE tasks SET done = ? WHERE project_id = ? AND id = ?",
                (done, project_id, task_id),
            ).rowcount

    def delete(self, project_id):
        with self.connect() as db:
            return db.execute("DELETE FROM projects WHERE id = ?", (project_id,)).rowcount


class MongoProjects:
    def __init__(self, collection):
        self.collection = collection

    @staticmethod
    def to_project(document):
        if document is None:
            return None
        return {"id": document["_id"], "name": document["name"],
                "created_at": document["created_at"], "tasks": document["tasks"]}

    def create(self, project):
        document = {key: value for key, value in project.items() if key != "id"}
        self.collection.insert_one({"_id": project["id"], **document})
        return project

    def read(self, project_id=None):
        if project_id:
            return self.to_project(self.collection.find_one({"_id": project_id}))
        cursor = self.collection.find().sort([("created_at", 1), ("_id", 1)])
        with cursor:
            return [self.to_project(document) for document in cursor]

    def rename(self, project_id, name):
        return self.collection.update_one(
            {"_id": project_id}, {"$set": {"name": name}}
        ).matched_count

    def update_task(self, project_id, task_id, done):
        return self.collection.update_one(
            {"_id": project_id, "tasks.id": task_id},
            {"$set": {"tasks.$.done": done}},
        ).matched_count

    def delete(self, project_id):
        return self.collection.delete_one({"_id": project_id}).deleted_count
