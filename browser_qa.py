"""Use Chromium's network events to check each local API through the browser."""
import os
import shutil

from playwright.sync_api import sync_playwright

BASE = os.environ.get("API_URL", "http://127.0.0.1:5000").rstrip("/")
EXPECTED = [400, 201, 200, 204, 404]

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=shutil.which("google-chrome"))
    for engine in ("sql", "mongo"):
        root = f"/api/{engine}/projects"
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        assert page.goto(BASE + root).status == 200
        statuses = []
        page.on("response", lambda resp: statuses.append(resp.status)
                if resp.request.resource_type == "fetch" else None)
        readback = page.evaluate("""async root => {
            const post = name => fetch(root, {
                method: "POST", headers: {"Content-Type": "application/json"},
                body: JSON.stringify({name, tasks: [{title: "Check the page"}]})
            });
            await post("");
            const created = await post("Browser demo");
            if (created.status !== 201) throw new Error("Project creation failed");
            const url = root + "/" + (await created.json()).id;
            let project;
            try { project = await (await fetch(url)).json(); }
            finally { await fetch(url, {method: "DELETE"}); }
            await fetch(url);
            return project;
        }""", root)
        assert readback["tasks"][0]["title"] == "Check the page"
        assert statuses == EXPECTED and not errors, (engine, statuses, errors)
        print(f"{engine}: browser HTTP statuses {statuses}; unhandled page errors {len(errors)}")
        page.close()
    browser.close()
