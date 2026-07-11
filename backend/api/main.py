"""
main.py

FastAPI application exposing the CodeScope backend APIs.
Only contains POST /scan, POST /index, POST /chat, POST /explain, POST /diff, and GET /status.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.config.config import EMBEDDING_MODEL_NAME
from backend.vector_search.chroma_client import VectorDB
from backend.embeddings.embeddings import EmbeddingGenerator
from backend.search.search import Retriever
from backend.llm.llm import LLMClient
from backend.diff.diff import DiffGenerator

from backend.services.indexing_service import IndexingService
from backend.services.chat_service import ChatService
from backend.services.explanation_service import ExplanationService
from backend.services.watcher_service import WatcherService

# Setup logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("codescope.api")

# Initialize shared components
db = VectorDB()
embeddings = EmbeddingGenerator()
retriever = Retriever(embeddings, db)
llm = LLMClient()
diff_gen = DiffGenerator()

indexing_service = IndexingService(db, embeddings)
chat_service = ChatService(retriever, llm)
explanation_service = ExplanationService(llm)
watcher_service = WatcherService(db, embeddings)

app = FastAPI(title="CodeScope API", version="1.0.0")

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
def shutdown_event() -> None:
    """Clean up background watchdogs on API shutdown."""
    logger.info("Shutting down API. Stopping watchers...")
    watcher_service.stop_all()


# Request/Response Pydantic Models
class ProjectPathRequest(BaseModel):
    project_path: str = Field(..., description="Absolute path to the project directory.")


class ChatRequest(BaseModel):
    project_path: str = Field(..., description="Absolute path to the project directory.")
    query: str = Field(..., description="Natural language question about the codebase.")


class ExplainRequest(BaseModel):
    file_path: str = Field(..., description="Absolute path to the file to explain.")
    project_path: str | None = Field(
        None, description="Optional project path to calculate relative paths."
    )


class DiffRequest(BaseModel):
    file_path: str = Field(..., description="Absolute path to the file to modify.")
    instruction: str = Field(
        ..., description="User instruction detailing what changes to make."
    )
    project_path: str | None = Field(
        None, description="Optional project path for reference."
    )


# Endpoints
@app.post("/scan")
async def scan_project(request: ProjectPathRequest) -> dict[str, Any]:
    """
    Scan a project folder and return the metadata of files inside it.
    Does not parse or store anything in the database.
    """
    project_path = Path(request.project_path)
    if not project_path.is_dir():
        raise HTTPException(
            status_code=400,
            detail=f"Invalid project path: '{request.project_path}' is not a directory.",
        )

    try:
        from backend.scanner.scanner import Scanner

        scanner = Scanner()
        scan_result = scanner.scan(project_path)

        # Convert ScanResult to serializable dict
        return {
            "project_root": str(scan_result.project_root),
            "scanned_at": scan_result.scanned_at.isoformat(),
            "total_files": scan_result.total_files,
            "files": [
                {
                    "name": f.name,
                    "extension": f.extension,
                    "language": f.language,
                    "relative_path": str(f.relative_path),
                    "size": f.size,
                    "sha256": f.sha256,
                }
                for f in scan_result.files
            ],
        }
    except Exception as e:
        logger.error(f"Scan failed: {e}")
        raise HTTPException(status_code=500, detail=f"Scanning failed: {str(e)}")


@app.post("/index")
async def index_project(request: ProjectPathRequest) -> dict[str, Any]:
    """
    Scan a project, parse files, generate chunks, embed them, store in ChromaDB,
    and start a directory file watcher for incremental indexing.
    """
    project_path = Path(request.project_path)
    if not project_path.is_dir():
        raise HTTPException(
            status_code=400,
            detail=f"Invalid project path: '{request.project_path}' is not a directory.",
        )

    try:
        # Index the project
        stats = indexing_service.index_project(project_path)

        # Start watcher for incremental updates
        watcher_service.start_watcher(project_path)

        return stats
    except Exception as e:
        logger.error(f"Indexing failed: {e}")
        raise HTTPException(status_code=500, detail=f"Indexing failed: {str(e)}")


@app.post("/chat")
async def chat_with_codebase(request: ChatRequest) -> dict[str, Any]:
    """
    Perform a semantic search query on ChromaDB and answer via LLM.
    """
    project_path = Path(request.project_path)
    if not project_path.is_dir():
        raise HTTPException(
            status_code=400,
            detail=f"Invalid project path: '{request.project_path}' is not a directory.",
        )

    try:
        res = chat_service.chat(project_path, request.query)
        return res
    except Exception as e:
        logger.error(f"Chat failed: {e}")
        raise HTTPException(status_code=500, detail=f"Chat QA failed: {str(e)}")


@app.post("/explain")
async def explain_file(request: ExplainRequest) -> dict[str, Any]:
    """
    Parse a file and return structural details along with an LLM summary.
    """
    file_path = Path(request.file_path)
    if not file_path.is_file():
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file path: '{request.file_path}' does not exist or is not a file.",
        )

    try:
        res = explanation_service.explain_file(file_path, request.project_path)
        return res
    except Exception as e:
        logger.error(f"Explain file failed: {e}")
        raise HTTPException(
            status_code=500, detail=f"Explaining file failed: {str(e)}"
        )


@app.post("/diff")
async def generate_diff(request: DiffRequest) -> dict[str, Any]:
    """
    Generate unified diff suggestions for a file based on instructions.
    """
    file_path = Path(request.file_path)
    if not file_path.is_file():
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file path: '{request.file_path}' does not exist or is not a file.",
        )

    try:
        diff_text = diff_gen.generate_diff(file_path, request.instruction, llm)
        return {"diff": diff_text}
    except Exception as e:
        logger.error(f"Diff generation failed: {e}")
        raise HTTPException(
            status_code=500, detail=f"Generating diff failed: {str(e)}"
        )


@app.get("/status")
async def get_index_status(project_path: str = Query(...)) -> dict[str, Any]:
    """
    Return statistics and status for the indexed project.
    """
    path = Path(project_path).resolve()
    # Query database statistics
    db_stats = db.get_statistics()

    # Find number of unique files in db for this project root
    try:
        db_res = db.get(where={"project_root": str(path)})
        unique_files = set()
        if db_res and db_res.get("metadatas"):
            for meta in db_res["metadatas"]:
                unique_files.add(meta.get("file_path"))
        indexed_files_count = len(unique_files)
    except Exception:
        indexed_files_count = 0

    last_index = indexing_service.last_index_time
    last_index_str = last_index.isoformat() if last_index else "Never"

    return {
        "indexed_files_count": indexed_files_count,
        "last_indexing_time": last_index_str,
        "embedding_model_used": EMBEDDING_MODEL_NAME,
        "db_statistics": db_stats,
    }
