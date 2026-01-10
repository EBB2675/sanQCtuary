from __future__ import annotations

from pathlib import Path
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import router
from app.storage.db import DatabaseConfig, init_db


def create_app() -> FastAPI:
    repo_root = Path(__file__).resolve().parents[3]
    src_root = repo_root / "src"
    for path in (repo_root, src_root):
        if str(path) not in sys.path:
            sys.path.append(str(path))
    data_dir = repo_root / "data"
    db_path = data_dir / "db.sqlite"
    config = DatabaseConfig(db_path=db_path)
    init_db(config)
    router.db_config = config  # type: ignore[attr-defined]

    app = FastAPI(title="Active Space Studio API")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"] ,
    )
    app.include_router(router)
    return app


app = create_app()
