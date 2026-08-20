from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from backend.config import settings
from backend.services.auth import get_current_user

router = APIRouter(tags=["pages"])
templates = Jinja2Templates(directory=settings.TEMPLATES_DIR)

@router.get("/login", response_class=HTMLResponse)
async def serve_login(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@router.get("/", response_class=HTMLResponse)
async def serve_root(request: Request, user: dict = Depends(get_current_user)):
    return templates.TemplateResponse("dashboard.html", {"request": request})

@router.get("/dashboard", response_class=HTMLResponse)
async def serve_dashboard(request: Request, user: dict = Depends(get_current_user)):
    return templates.TemplateResponse("dashboard.html", {"request": request})

@router.get("/workflows", response_class=HTMLResponse)
async def serve_workflows(request: Request, user: dict = Depends(get_current_user)):
    return templates.TemplateResponse("workflows.html", {"request": request})

@router.get("/monitoring", response_class=HTMLResponse)
async def serve_monitoring(request: Request, user: dict = Depends(get_current_user)):
    return templates.TemplateResponse("monitoring.html", {"request": request})

@router.get("/ai-insights", response_class=HTMLResponse)
async def serve_xai(request: Request, user: dict = Depends(get_current_user)):
    return templates.TemplateResponse("xai.html", {"request": request})

@router.get("/sustainability", response_class=HTMLResponse)
async def serve_sustainability(request: Request, user: dict = Depends(get_current_user)):
    return templates.TemplateResponse("sustainability.html", {"request": request})

@router.get("/privacy", response_class=HTMLResponse)
async def serve_privacy(request: Request):
    return templates.TemplateResponse("privacy.html", {"request": request})

@router.get("/terms", response_class=HTMLResponse)
async def serve_terms(request: Request):
    return templates.TemplateResponse("terms.html", {"request": request})

@router.get("/settings", response_class=HTMLResponse)
async def serve_settings(request: Request, user: dict = Depends(get_current_user)):
    return templates.TemplateResponse("settings.html", {"request": request})

@router.get("/support", response_class=HTMLResponse)
async def serve_support(request: Request, user: dict = Depends(get_current_user)):
    return templates.TemplateResponse("support.html", {"request": request})

@router.get("/reports-page", response_class=HTMLResponse)
async def serve_reports(request: Request, user: dict = Depends(get_current_user)):
    return templates.TemplateResponse("reports.html", {"request": request})
