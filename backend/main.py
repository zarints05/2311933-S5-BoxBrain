"""
Start of the BoxBrain backend.

Vercel (and `fastapi dev`) look for the `app` object in this file.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.accounts.router import router as accounts_router
from app.admin.router import router as admin_router
from app.boxes.router import router as boxes_router
from app.config import ALLOWED_ORIGINS, BACKEND_DIR
from app.database import build_tables
from app.households.router import router as households_router

app = FastAPI(
    title="BoxBrain API",
    description="Keeps track of what is inside each box and where the box is.",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url=None,
)

# Only our own website may call the API from a browser
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(Exception)
async def hide_crashes(request: Request, error: Exception):
    """Unexpected error: log the details on the server, send only a short message to the browser."""
    logging.exception("Crash on %s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Something went wrong on the server"})


# Make the tables when the app starts (works on Vercel too, where there is no long-running server)
build_tables()

app.include_router(accounts_router)
app.include_router(boxes_router)
app.include_router(households_router)
app.include_router(admin_router)


@app.get("/api/health")
def health():
    """A quick way to check that the backend is alive."""
    return {"status": "ok"}


# After `npm run build` the React app is in frontend/dist and the backend serves it too.
# Any unknown path (like /boxes/<id>) gets index.html so React Router can show the right page.
REACT_BUILD = BACKEND_DIR.parent / "frontend" / "dist"
if REACT_BUILD.is_dir():
    app.frontend("/", directory=REACT_BUILD, fallback="index.html")
