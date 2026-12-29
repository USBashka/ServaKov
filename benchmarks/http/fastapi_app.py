"""Run in the temporary copy of dist/ with the port as an argument."""
import fcntl
import os
import sys
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Query, Request
from fastapi.staticfiles import StaticFiles

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


@app.api_route("/api/views", methods=["GET", "POST"])
def counter(request: Request, id: int = Query(ge=0, le=999)):
    # FastAPI dispatches this blocking endpoint to its thread pool.
    path = Path(f"data/views/{id}.txt")
    with open(f"{path}.lock", "ab") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            views = int(path.read_bytes())
        except FileNotFoundError:
            views = 0
        if request.method == "POST":
            views += 1
            draft = f"{path}.tmp"
            with open(draft, "xb") as file:
                file.write(str(views).encode())
                file.flush()
                os.fsync(file.fileno())
            os.replace(draft, path)
            directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        return {"views": views}


app.mount("/", StaticFiles(directory="public", html=True))

if __name__ == "__main__":
    os.umask(0o077)
    uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[1]), workers=1,
                loop="uvloop", http="httptools", access_log=False,
                log_level="warning")
