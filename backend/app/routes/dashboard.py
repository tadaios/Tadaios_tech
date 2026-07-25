from fastapi import APIRouter, Depends, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from app.database import get_db
from app import models
from app.routes.auth import usuario_atual

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])
templates = Jinja2Templates(directory="app/templates")

def verificar_login(request: Request):
    """Verifica se o usuário está logado"""
    usuario = usuario_atual(request)
    if not usuario:
        return RedirectResponse(url="/auth/login", status_code=303)
    return usuario

@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, db: Session = Depends(get_db)):
    """Dashboard principal - requer login"""
    usuario = verificar_login(request)
    if isinstance(usuario, RedirectResponse):
        return usuario
    
    # Buscar dados do usuário logado
    user_db = db.query(models.Usuario).filter(models.Usuario.id == usuario["usuario_id"]).first()
    
    stats = {
        "total_candidatos": db.query(models.Candidato).count(),
        "total_contratos": db.query(models.Contrato).count(),
        "total_pessoas": db.query(models.Pessoa).count(),
        "valor_total": float(db.query(func.sum(models.Contrato.valor_total_contrato)).scalar() or 0)
    }
    
    # Contratos por status
    ativos = db.query(models.Contrato).filter(models.Contrato.status == "ativo").count()
    rescindidos = db.query(models.Contrato).filter(models.Contrato.status == "rescindido").count()
    stats["contratos_ativos"] = ativos
    stats["contratos_rescindidos"] = rescindidos
    
    # Últimos contratos
    ultimos = db.query(
        models.Contrato,
        models.Candidato.nome_urna,
        models.Pessoa.nome_completo,
        models.Pessoa.cpf
    ).join(
        models.Candidato, models.Contrato.candidato_id == models.Candidato.id
    ).join(
        models.Pessoa, models.Contrato.pessoa_id == models.Pessoa.id
    ).order_by(
        desc(models.Contrato.created_at)
    ).limit(10).all()
    
    # Top candidatos por gastos
    top_candidatos = db.query(
        models.Candidato.nome_urna,
        models.Candidato.cargo,
        func.sum(models.Contrato.valor_total_contrato).label("total_gasto"),
        func.count(models.Contrato.id).label("total_contratos")
    ).join(
        models.Contrato, models.Candidato.id == models.Contrato.candidato_id
    ).group_by(
        models.Candidato.id
    ).order_by(
        desc("total_gasto")
    ).limit(5).all()
    
    # Lista de candidatos para o select
    candidatos = db.query(models.Candidato).filter(models.Candidato.ativo == True).all()
    
    return templates.TemplateResponse("dashboard_admin.html", {
        "request": request,
        **stats,
        "ultimos_contratos": ultimos,
        "top_candidatos": top_candidatos,
        "candidatos": candidatos,
        "usuario": user_db
    })

@router.get("/lista-contratos", response_class=HTMLResponse)
def lista_contratos(
    request: Request,
    page: int = 1,
    per_page: int = 20,
    db: Session = Depends(get_db)
):
    """Lista paginada de contratos - requer login"""
    if not usuario_atual(request):
        return RedirectResponse(url="/auth/login", status_code=303)
    
    query = db.query(
        models.Contrato,
        models.Pessoa.nome_completo.label("pessoa_nome"),
        models.Pessoa.cpf.label("pessoa_cpf"),
        models.Pessoa.telefone.label("pessoa_telefone"),
        models.Candidato.nome_urna.label("candidato_nome"),
        models.Candidato.cargo.label("candidato_cargo"),
        models.Candidato.partido.label("candidato_partido"),
        func.count(models.ContratoServico.id).label("servicos_count")
    ).join(
        models.Pessoa, models.Contrato.pessoa_id == models.Pessoa.id
    ).join(
        models.Candidato, models.Contrato.candidato_id == models.Candidato.id
    ).outerjoin(
        models.ContratoServico, models.Contrato.id == models.ContratoServico.contrato_id
    ).group_by(
        models.Contrato.id, models.Pessoa.id, models.Candidato.id
    ).order_by(
        desc(models.Contrato.created_at)
    )
    
    total = query.count()
    total_pages = (total + per_page - 1) // per_page
    offset = (page - 1) * per_page
    contratos = query.offset(offset).limit(per_page).all()
    
    result = []
    for c in contratos:
        result.append({
            "id": c[0].id,
            "pessoa_nome": c[1],
            "pessoa_cpf": c[2],
            "pessoa_telefone": c[3],
            "candidato_nome": c[4],
            "candidato_cargo": c[5],
            "candidato_partido": c[6],
            "servicos_count": c[7] if c[7] else 0,
            "valor_total": float(c[0].valor_total_contrato),
            "data_inicio": c[0].data_inicio,
            "data_fim": c[0].data_fim,
            "status": c[0].status,
            "created_at": c[0].created_at,
            "pdf_path": c[0].contrato_pdf_path
        })
    
    return templates.TemplateResponse("lista_contratos.html", {
        "request": request,
        "contratos": result,
        "page": page,
        "total_pages": total_pages,
        "per_page": per_page
    })

@router.get("/relatorio-tse", response_class=HTMLResponse)
def relatorio_tse_page(request: Request, db: Session = Depends(get_db)):
    """Página de relatório para TSE - requer login"""
    if not usuario_atual(request):
        return RedirectResponse(url="/auth/login", status_code=303)
    
    candidatos = db.query(models.Candidato).filter(models.Candidato.ativo == True).all()
    return templates.TemplateResponse("relatorio_tse.html", {
        "request": request,
        "candidatos": candidatos
    })

@router.get("/resumo")
def resumo_dashboard(request: Request, db: Session = Depends(get_db)):
    """API de resumo para o dashboard (JSON) - requer login"""
    if not usuario_atual(request):
        return {"erro": "Não autenticado"}
    
    # Contratos por mês
    contratos_por_mes = db.query(
        func.date_trunc('month', models.Contrato.created_at).label("mes"),
        func.count(models.Contrato.id).label("total"),
        func.sum(models.Contrato.valor_total_contrato).label("valor")
    ).group_by(
        func.date_trunc('month', models.Contrato.created_at)
    ).order_by(
        "mes"
    ).all()
    
    return {
        "total_candidatos": db.query(models.Candidato).count(),
        "total_contratos": db.query(models.Contrato).count(),
        "total_pessoas": db.query(models.Pessoa).count(),
        "valor_total": float(db.query(func.sum(models.Contrato.valor_total_contrato)).scalar() or 0),
        "contratos_ativos": db.query(models.Contrato).filter(models.Contrato.status == "ativo").count(),
        "contratos_por_mes": [
            {"mes": m[0].strftime("%Y-%m") if m[0] else None, "total": m[1], "valor": float(m[2] or 0)}
            for m in contratos_por_mes
        ]
    }