# AI prompt log and schema audit

**Tool used** · ChatGPT

**Prompt source** · The student pasted the Week 05 assignment into ChatGPT with the target GitHub repository. This is the database-modeling instruction from that message, quoted verbatim. It was supplied as the assignment's sample, with placeholders present in the original. Projects and tasks, SQLite, and MongoDB were selected during implementation. There was no separate chat submission with a filled-in version.

```text
Act as a senior database architect. I am designing a backend feature for a [Insert Domain, e.g., Task Management System with Projects and Tasks].

I need to implement polyglot persistence to compare relational (SQL) and non-relational (NoSQL) modeling:

1. Relational Schema (PostgreSQL/MySQL/SQLite):

   - Create normalized (3NF) tables with primary keys, foreign keys, timestamps, and indexes.

   - Ensure proper referential integrity (e.g., ON DELETE CASCADE).

2. NoSQL Schema (MongoDB/Document Store):

   - Design an idiomatic document model for the exact same domain.

   - Optimize for reading a complete project with its associated tasks in a single query (denormalized or embedded array).

3. Working Application / CRUD Service (Node.js, Python, or Go):

   - Implement basic CRUD endpoints/methods for both databases:

     * Create a record/document

     * Read by ID and list all records

     * Update an attribute

     * Delete a record

4. A minimal frontend or test script to execute and verify these operations against both databases.

Provide the SQL DDL statements, NoSQL schema/JSON structure, database connection logic, and CRUD controller code.
```

## What the design got right

The design uses two tables for SQLite and one collection for MongoDB. Both represent the same project-and-task domain. The MongoDB document aligns with the read pattern of loading a complete checklist.

## Omission identified in the SQL DDL draft

The DDL declares `REFERENCES projects(id) ON DELETE CASCADE`. The DDL by itself leaves SQLite's per-connection foreign-key enforcement unspecified. A connection opened with enforcement off can accept an orphan even though the schema declares a foreign key. The finished storage layer explicitly enables `PRAGMA foreign_keys = ON` after opening every connection. QA inserts a task with a nonexistent project ID through that connection and asserts that SQLite rejects it. QA also verifies the cascade and transaction rollback.

The implementation uses bindings for SQL values, keeps project/task writes inside one transaction, and uses UUIDv4 IDs generated server-side. A direct MongoDB lookup uses the indexed project `_id`. The tasks stay embedded, and updating a task uses one positional update on its parent document.
