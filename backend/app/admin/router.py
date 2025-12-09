from fastapi import APIRouter, Request, Form, HTTPException, status, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
import os
from app.admin.auth import (
    verify_superadmin_credentials,
    create_session_token,
    get_current_admin,
    SESSION_COOKIE_NAME,
)
from app.config import settings

router = APIRouter()

# Templates
template_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "templates")
templates = Jinja2Templates(directory=template_path)


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """Display login form."""
    # Check if request is from admin host
    if request.headers.get("host") != settings.ADMIN_HOST:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin panel not available on this host"
        )
    
    return templates.TemplateResponse(
        "admin/login.html",
        {"request": request}
    )


@router.post("/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...)):
    """Process login form."""
    # Check if request is from admin host
    if request.headers.get("host") != settings.ADMIN_HOST:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin panel not available on this host"
        )
    
    # Verify credentials against env superadmin
    if not verify_superadmin_credentials(username, password):
        return templates.TemplateResponse(
            "admin/login.html",
            {"request": request, "error": "Invalid username or password"},
            status_code=status.HTTP_401_UNAUTHORIZED
        )
    
    # Create session token
    token = create_session_token(username, role="superadmin")
    
    # Redirect to admin panel with session cookie
    response = RedirectResponse(url="/admin", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=False,  # Set to True in production with HTTPS
        samesite="lax",
        max_age=86400  # 24 hours
    )
    
    return response


@router.get("/logout")
async def logout():
    """Logout and clear session."""
    response = RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie(SESSION_COOKIE_NAME)
    return response


@router.get("/admin", response_class=HTMLResponse)
async def admin_panel(request: Request, current_admin: dict = Depends(get_current_admin)):
    """Admin panel home page (requires authentication)."""
    return templates.TemplateResponse(
        "admin/panel.html",
        {"request": request, "admin": current_admin}
    )
