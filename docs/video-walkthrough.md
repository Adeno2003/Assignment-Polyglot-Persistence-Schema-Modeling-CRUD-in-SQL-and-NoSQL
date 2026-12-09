# Recording script and submission template

Start MongoDB and Flask using the README. Open a second terminal at the repository root. In your recording app, show your screen and turn on the webcam overlay. Keep both visible for the whole recording.

## 0:00–1:30 · Architecture and AI audit

**Show** the README's SQL ER diagram and sample MongoDB document. Open `schema.sql` and point to the foreign key, then show `PRAGMA foreign_keys = ON` in `storage.py`.

**Say** “My app is a project checklist. A project can have many tasks. In SQLite, I store the project in one table and the tasks in another. Each task has a project ID that tells us where it belongs. I use a join when I need to show the full checklist. In MongoDB, I put the tasks inside the project document. The app can read a project and its checklist in one lookup.

“One issue I checked in the AI-assisted schema was foreign-key enforcement. The SQL file says a task must point to a real project, but SQLite connections also need foreign keys turned on. I added that setting every time the app connects. I'll show what happens when I try to save a task under a project that doesn't exist.”

## 1:30–3:30 · SQL CRUD and constraints

**Run** `python qa.py sql`. Pause on the terminal lines showing the joined rows, the zero child rows, and the constraint failure.

**Say** “The script starts by checking that bad inputs get a 400. Then it creates a project and a task. The 201 tells me they were created. The GET requests list the projects and read one by ID. The PATCH requests change the project name and mark the task done. Here the terminal queries SQLite directly. The joined row shows the new name and the task's done value.

“Now the script deletes the project. The next GET returns 404. The direct count in the tasks table is zero because the delete cascaded. Here is the orphan test. The database says ‘FOREIGN KEY constraint failed’ because that project ID doesn't exist. The last test starts a write with a valid project and task, then adds an invalid task. SQLite rolls back the earlier inserts in that same transaction.”

## 3:30–5:15 · MongoDB CRUD and document structure

**Run** `python qa.py mongo`. Pause on the embedded JSON and the cleanup confirmation.

**Say** “I'm running the same CRUD steps against MongoDB. I create a project, read it, rename it, and mark a task done. Look at this document in the terminal. The project and the task are together. The script uses one `find_one` call to get everything for that project. The app uses one update to change the done field inside the task. After I delete the project document, both the project and the embedded task are gone. A follow-up GET returns 404.”

## 5:15–6:30 · Network and takeaway

**Show** the README QA table. Open `http://127.0.0.1:5000/api/sql/projects` in a browser. Open DevTools, select **Network**, then open the Console drawer with Esc. Execute the following to create and clean up a temporary project:

```js
const root = "/api/sql/projects";
const post = name => fetch(root, {
  method: "POST",
  headers: {"Content-Type": "application/json"},
  body: JSON.stringify({name})
});
await post("");
const created = await post("Network demo");
const {id} = await created.json();
await fetch(root + "/" + id);
await fetch(root + "/" + id, {method: "DELETE"});
await fetch(root + "/" + id);
```

**Say** “Here I can see 400 for invalid input, 201 for creating the project, 200 for reading it, 204 for deleting it, and 404 when I try to read it again. For a project board, I'd use SQL when tasks are queried independently a lot or when the database needs to enforce relationships. I'd use embedded documents when people normally open the whole project checklist together and the checklist has a predictable size.”

## LMS submission

### Week 05 Hands-On Assignment Submission

- **Live Demo URL** · N/A - Local Polyglot Backend
- **GitHub Repository** · https://github.com/Adeno2003/Assignment-Polyglot-Persistence-Schema-Modeling-CRUD-in-SQL-and-NoSQL
- **Video Demonstration** · [Paste the uploaded video URL]

#### Video timestamps

- 0:00 · Schema Architecture & AI Audit
- 1:30 · Relational CRUD & Foreign Key Constraint Demo
- 3:30 · NoSQL CRUD & Document Structure Demo
- 5:15 · QA Checklist & Architectural Heuristics
