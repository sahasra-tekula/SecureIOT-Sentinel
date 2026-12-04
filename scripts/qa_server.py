"""Isolated verification server: never seed or modify the operational database."""
import sys
from pathlib import Path
import uvicorn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.config import Settings
from backend.main import create_app

if __name__ == "__main__":
    settings = Settings(database_path=str(ROOT / "artifacts" / "integration.db"), openai_api_key="",
                        admin_username="qa-operator", admin_password="local-verification-only")
    uvicorn.run(create_app(settings), host="127.0.0.1", port=8001)

