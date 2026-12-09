# Week 05 · Polyglot Persistence

A project board stores projects and their tasks. Its main read is a complete project with its checklist. One Flask JSON API serves independent SQLite and MongoDB implementations so the same requests can exercise both models.

## SQLite and MongoDB models

### SQLite

```mermaid
erDiagram
    PROJECTS ||--o{ TASKS : contains
    PROJECTS {
        TEXT id PK
        TEXT name
        TEXT created_at
    }
    TASKS {
        TEXT id PK
        TEXT project_id FK
        TEXT title
        INTEGER done
        TEXT created_at
    }
```

[SQL DDL](schema.sql) defines the primary keys, checked fields, foreign key, cascade rule, and index on `tasks.project_id`. Each table stores facts about its own entity. Project attributes depend on the project ID, task attributes depend on the task ID, and tasks store only the project ID for the relationship. This keeps project names out of task rows and satisfies 3NF for the stated dependencies.

A parameterized `LEFT JOIN` returns projects with their tasks, including projects with zero tasks. Parent and initial task inserts commit together in one transaction. A database constraint failure rolls back the whole write.

### MongoDB

One `projects` collection stores each project with its tasks embedded.

```json
{
  "_id": "ee054d03-3275-43b4-b958-2b76f2e4a8bd",
  "name": "Website launch",
  "created_at": "2026-12-09T18:00:00+00:00",
  "tasks": [
    {
      "id": "15537bcd-07ce-4416-aaf2-a544ec7b4a64",
      "title": "Write homepage",
      "done": false,
      "created_at": "2026-12-09T18:00:00+00:00"
    }
  ]
}
```

`find_one({"_id": project_id})` returns the project and checklist in one call via MongoDB's default `_id` index. A positional `$set` updates a matching task atomically inside the document. The API caps projects at 50 tasks and each title/name at 120 characters. Application-generated UUIDv4 strings use the same format across engines. The API presents MongoDB's `_id` as `id`.

## Local setup

Requires Python 3.10+ with pip, and Docker with Compose or an existing MongoDB 7 server.

```sh
python -m venv .venv
```

Activate with `source .venv/bin/activate` on macOS/Linux, or `.\.venv\Scripts\Activate.ps1` in Windows PowerShell. Then run:

```sh
python -m pip install -r requirements.txt
docker compose up -d
python -m flask --app app run
```

Flask listens on `http://127.0.0.1:5000`. It applies `schema.sql` to `data/projects.sqlite3` at startup. MongoDB creates the collection on the first successful write. The QA script creates and cleans up its own demo data. Set `SQLITE_PATH`, `MONGO_URI`, and `MONGO_DB` to override defaults. Use the same settings in both terminals.

## API

Replace `{engine}` with `sql` or `mongo`. All paths start with `/api/{engine}/projects`.

| Method | Suffix | JSON body | Success |
|---|---|---|---|
| POST | none | `{"name":"Website launch","tasks":[{"title":"Write homepage"}]}` | 201 |
| GET | none | | 200 |
| GET | `/{projectId}` | | 200 |
| PATCH | `/{projectId}` | `{"name":"Client website"}` | 200 |
| PATCH | `/{projectId}/tasks/{taskId}` | `{"done":true}` | 200 |
| DELETE | `/{projectId}` | | 204 |

Invalid input returns 400. Missing resources return 404. Driver failures return 503. The API has no browser frontend, so responsive UI checks are inapplicable.

## AI disclosure and audit

ChatGPT generated the implementation from the assignment supplied in ChatGPT. The assignment prompt excerpts, audited draft patterns, and corrections are in the [AI prompt log](docs/ai-prompt-log.md).

## QA results

With the server running, open a second terminal, activate the environment and run:

```sh
python qa.py all
```

| Check | Result |
|---|---|
| SQL create, list and get with JOIN, rename, and update task | Passed |
| SQL parent deletion cascades and leaves zero matching child rows | Passed |
| SQLite rejects an orphan and rolls back a parent and child on a subsequent constraint failure | Passed |
| MongoDB create, list and get using one document lookup for a project, rename, atomic task update, and delete | Passed |
| Empty and overlong input, malformed IDs, missing tasks, and deleted projects | Passed via HTTP on both engines |
| Terminal and connection handling | API logs inspected during QA. SQLite connections close per operation. MongoDB reuses one client pool and closes it on shutdown. |
| Browser DevTools | Passed in headless Chromium for both engines (400, 201, 200, 204, 404). The walkthrough includes the live DevTools steps. |
| Responsive UI | N/A for API-only demo |

See the [recording script and submission template](docs/video-walkthrough.md).
