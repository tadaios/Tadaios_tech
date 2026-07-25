from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import secrets
import hashlib
import hmac

from app.database import get_db
from app import models
from app.config import settings

router = APIRouter(prefix="/auth", tags=["Autenticação"])
templates = Jinja2Templates(directory="app/templates")

# Armazenamento de sessões (em produção use Redis)
sessions = {}

def hash_password(password: str) -> str:
    """Gera hash da senha"""
    salt = secrets.token_hex(16)
    hash_obj = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
    return f"{salt}${hash_obj.hex()}"

def verify_password(password: str, hashed: str) -> bool:
    """Verifica senha com hash"""
    try:
        salt, hash_value = hashed.split('$')
        hash_obj = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
        return hmac.compare_digest(hash_obj.hex(), hash_value)
    except:
        return False

def criar_sessao(usuario_id: int) -> str:
    """Cria uma nova sessão para o usuário"""
    token = secrets.token_urlsafe(32)
    sessions[token] = {
        "usuario_id": usuario_id,
        "criado_em": datetime.now(),
        "expira_em": datetime.now() + timedelta(hours=8)
    }
    return token

def validar_sessao(token: str):
    """Valida se a sessão é válida"""
    if token not in sessions:
        return None
    
    sessao = sessions[token]
    if datetime.now() > sessao["expira_em"]:
        del sessions[token]
        return None
    
    return sessao

def usuario_atual(request: Request):
    """Obtém usuário atual pela sessão"""
    token = request.cookies.get("session_token")
    if not token:
        return None
    
    sessao = validar_sessao(token)
    if not sessao:
        return None
    
    return sessao

@router.get("/login", response_class=HTMLResponse)
def pagina_login(request: Request, erro: str = None):
    """Página de login"""
    # Se já estiver logado, redireciona para dashboard
    if usuario_atual(request):
        return RedirectResponse(url="/api/dashboard/", status_code=303)
    
    return templates.TemplateResponse("login.html", {
        "request": request,
        "erro": erro
    })

@router.post("/login")
async def fazer_login(
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):
    """Processa o login"""
    
    form = await request.form()
    username = form.get("username")
    password = form.get("password")
    
    if not username or not password:
        return templates.TemplateResponse("login.html", {
            "request": request,
            "erro": "Preencha usuário e senha"
        })
    
    # Buscar usuário no banco
    usuario = db.query(models.Usuario).filter(
        models.Usuario.username == username,
        models.Usuario.ativo == True
    ).first()
    
    if not usuario or not verify_password(password, usuario.senha_hash):
        return templates.TemplateResponse("login.html", {
            "request": request,
            "erro": "Usuário ou senha inválidos"
        })
    
    # Criar sessão
    token = criar_sessao(usuario.id)
    
    # Atualizar último login
    usuario.ultimo_login = datetime.now()
    db.commit()
    
    # Redirecionar com cookie
    response = RedirectResponse(url="/api/dashboard/", status_code=303)
    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        max_age=28800,  # 8 horas
        samesite="lax"
    )
    
    return response

@router.get("/logout")
def logout(response: Response):
    """Faz logout removendo a sessão"""
    response = RedirectResponse(url="/auth/login", status_code=303)
    response.delete_cookie("session_token")
    return response

@router.get("/criar-admin")
def criar_admin(db: Session = Depends(get_db)):
    """Endpoint para criar o primeiro administrador (APENAS PARA CONFIGURAÇÃO INICIAL)"""
    
    # Verificar se já existe admin
    admin_existe = db.query(models.Usuario).filter(
        models.Usuario.is_admin == True
    ).first()
    
    if admin_existe:
        return {"erro": "Já existe um administrador cadastrado"}
    
    # Criar admin padrão
    novo_admin = models.Usuario(
        username=settings.ADMIN_USER,
        senha_hash=hash_password(settings.ADMIN_PASSWORD),
        nome_completo="Administrador do Sistema",
        email="admin@sistema.com",
        is_admin=True,
        ativo=True
    )
    
    db.add(novo_admin)
    db.commit()
    
    return {
        "mensagem": "Administrador criado com sucesso",
        "usuario": settings.ADMIN_USER,
        "senha": settings.ADMIN_PASSWORD
    }

@router.get("/perfil")
def perfil(request: Request, db: Session = Depends(get_db)):
    """Retorna dados do usuário logado"""
    usuario_sessao = usuario_atual(request)
    if not usuario_sessao:
        return {"erro": "Não autenticado"}
    
    usuario = db.query(models.Usuario).filter(
        models.Usuario.id == usuario_sessao["usuario_id"]
    ).first()
    
    if not usuario:
        return {"erro": "Usuário não encontrado"}
    
    return {
        "id": usuario.id,
        "username": usuario.username,
        "nome_completo": usuario.nome_completo,
        "email": usuario.email,
        "is_admin": usuario.is_admin,
        "ultimo_login": usuario.ultimo_login.strftime("%d/%m/%Y %H:%M") if usuario.ultimo_login else None
    }