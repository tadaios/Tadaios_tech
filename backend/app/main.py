from fastapi import FastAPI, Request, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from app.database import engine, Base
from app.config import settings
from app.routes import candidatos, precos, admin, dashboard, relatorios, auth
from app.routes.auth import usuario_atual
from app.routes.contratos import router as contratos_router

# Criar tabelas
Base.metadata.create_all(bind=engine)

# ============================================================
# MIDDLEWARE PARA REMOVER TELA DE AVISO DO NGROK
# ============================================================
class NgrokSkipWarningMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["ngrok-skip-browser-warning"] = "true"
        return response

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Sistema de Gestão de Contratos para Campanhas Eleitorais"
)

# Adicionar middleware ANTES do CORS
app.add_middleware(NgrokSkipWarningMiddleware)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Templates e Static
templates = Jinja2Templates(directory="app/templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

# Autenticação (pública)
app.include_router(auth.router)

# ✅ ROTA PÚBLICA DO CONTRATO — sem prefixo /api
# O router já tem prefix="/contrato" internamente
app.include_router(contratos_router)

# Rotas protegidas com prefixo /api
app.include_router(candidatos.router, prefix="/api")
app.include_router(precos.router, prefix="/api")
app.include_router(admin.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(relatorios.router, prefix="/api")

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    usuario = usuario_atual(request)
    if usuario:
        return RedirectResponse(url="/api/dashboard/", status_code=303)
    return RedirectResponse(url="/auth/login", status_code=303)

@app.get("/health")
async def health_check():
    return {"status": "ok", "app": settings.APP_NAME, "version": settings.APP_VERSION}