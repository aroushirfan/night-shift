"""The small local web server behind the control room."""
import json
import os
import threading
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import feed, fleet, orbit
from .config import DEMO, MAX_FLEET, ROOT

PORT = 4330
OURS = {f"{h}:{PORT}" for h in ("localhost", "127.0.0.1")} | {"testserver"}


class Choice(BaseModel):
    choice: Literal["wake", "watch", "let go"]


class Switch(BaseModel):
    id: int
    on: bool


def create(store=None, demo=False, run_night=None):
    app = FastAPI(title="Night Shift", docs_url=None, redoc_url=None, openapi_url=None)
    job = {"busy": False, "line": "", "error": None}
    lock = threading.Lock()

    @app.middleware("http")
    async def only_this_laptop(request: Request, call_next):
        # Stops other websites open in the browser from talking to this app.
        origin = request.headers.get("origin")
        if request.headers.get("host") not in OURS or (
                origin and origin.split("://")[-1] not in OURS):
            return JSONResponse({"detail": "Not allowed."}, 403)
        r = await call_next(request)
        r.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'")
        r.headers["Cache-Control"] = "no-cache"
        return r

    @app.get("/api/night")
    def get_night():
        found = None if demo else store.latest()
        saved = found is None
        if saved:
            if not DEMO.exists():
                raise HTTPException(404, "No night yet. Start one first.")
            found = json.loads(DEMO.read_text(encoding="utf-8"))
        return {**found, "saved_example": saved, "can_run": not demo}

    @app.post("/api/cases/{case_id}/decision")
    def decide(case_id: int, body: Choice):
        if demo or store.latest() is None:
            return {"saved": False}
        if not store.decide(case_id, body.choice):
            raise HTTPException(404, "No such case.")
        return {"saved": True}

    @app.get("/api/fleet")
    def satellites():
        return {"satellites": [{"id": i, "name": a[0], "country": a[1], "about": a[2], "on": on}
                               for i, (a, on) in fleet.everything().items()], "can_change": not demo, "most": MAX_FLEET}

    @app.get("/api/find")
    def look_for(q: str = Query(min_length=2, max_length=40)):
        return {"found": feed.find(q)}

    @app.post("/api/fleet")
    def change_fleet(body: Switch):
        if demo:
            raise HTTPException(409, "This is the saved example, so it cannot be changed.")
        raw = feed.saved_names().get(body.id)
        try:
            fleet.switch(body.id, body.on, feed.split_status(raw)[0] if raw else None)
        except ValueError as e:
            raise HTTPException(400, str(e)) from None
        return {"saved": True}

    @app.get("/api/sky")
    def sky():
        """Where the fleet is during the next 100 minutes, from orbits we already have."""
        now, out = orbit.now_utc(), []
        for i, about in fleet.current().items():
            saved = feed.saved_orbit(i)
            try:
                if saved:
                    out.append({"id": i, "name": about[0], "track": orbit.track(saved, now, 0, 100)})
            except ValueError:
                pass
        return {"start": now.isoformat(), "sun": orbit.sun_spot(now), "satellites": out}

    @app.post("/api/run", status_code=202)
    def start():
        if demo:
            raise HTTPException(409, "This is the saved example, so it cannot start a new night.")
        with lock:
            if job["busy"]:
                raise HTTPException(409, "The crew is already working.")
            job.update(busy=True, line="Getting the newest list", error=None)

        def work():
            try:
                run_night(lambda text: job.update(line=text))
            except Exception as e:
                print("night failed:", repr(e))
                job["error"] = "The night could not finish. The older night is still here."
            finally:
                job["busy"] = False
        threading.Thread(target=work, daemon=True).start()
        return job

    @app.get("/api/run")
    def progress():
        return job

    @app.get("/")
    def home():
        return FileResponse(ROOT / "web" / "index.html")

    app.mount("/", StaticFiles(directory=ROOT / "web"))
    return app


def main():
    import uvicorn
    demo = os.environ.get("NIGHTSHIFT_DEMO") == "1"
    store = None
    if not demo:
        from .store import Store
        store = Store()

    def run_night(say):
        from .llm import Brain
        from .night import run
        run(store, Brain(), say=say)

    print(f"Night Shift is open at http://localhost:{PORT}" + (" (saved example)" if demo else ""))
    uvicorn.run(create(store, demo, run_night), host="127.0.0.1", port=PORT, log_level="warning")


if __name__ == "__main__":
    main()
