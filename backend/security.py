import secrets
from fastapi import Depends, HTTPException, Request, Header
from fastapi.security import HTTPBasic, HTTPBasicCredentials

basic = HTTPBasic(auto_error=False)


def require_admin(request: Request, credentials: HTTPBasicCredentials | None = Depends(basic)):
    settings = request.app.state.settings
    if not settings.admin_password:
        raise HTTPException(503, "Administrator credentials are not configured. Run scripts/setup.py.")
    username = credentials.username if credentials else ""
    password = credentials.password if credentials else ""
    valid_user = secrets.compare_digest(username.encode(), settings.admin_username.encode())
    valid_pass = secrets.compare_digest(password.encode(), settings.admin_password.encode())
    if not (valid_user and valid_pass):
        raise HTTPException(401, "Administrator credentials are required.", headers={"WWW-Authenticate": "Basic"})
    return username


async def require_device_token(request: Request, x_device_token: str = Header(default=""), x_simulation_token: str = Header(default="")):
    if x_simulation_token:
        from .services.simulation_service import verify_browser_token
        verify_browser_token(request.app.state.db, await request.json(), x_simulation_token)
        return
    token = request.app.state.settings.device_api_token
    if token and not secrets.compare_digest(token.encode(), x_device_token.encode()):
        raise HTTPException(401, "Invalid device ingest token.")

