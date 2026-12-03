"""
Runner script to launch the FastAPI backend server from workspace root.
Run: python run_backend.py
"""
import sys
import os
from pathlib import Path

backend_dir = str(Path(__file__).resolve().parent / "backend")
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

if __name__ == "__main__":
    import uvicorn
    from app.config import settings
    print(f"Starting Upwork Proposal Studio backend on http://{settings.HOST}:{settings.PORT}")
    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=True)
