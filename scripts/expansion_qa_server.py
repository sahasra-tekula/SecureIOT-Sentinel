"""Isolated expansion verification. Contains only local, explicitly test credentials."""
import sys
from pathlib import Path
import uvicorn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.config import Settings
from backend.main import create_app

if __name__ == '__main__':
    settings = Settings(database_path=str(ROOT/'artifacts'/'expansion-qa.db'), openai_api_key='',
                        admin_username='qa-operator',admin_password='local-verification-only',
                        command_token='qa-command-token', device_api_token='',
                        cors_origins=('http://127.0.0.1:5175','http://localhost:5175'),
                        environment_label='Isolated software QA')
    uvicorn.run(create_app(settings), host='127.0.0.1',port=8001,access_log=False)
