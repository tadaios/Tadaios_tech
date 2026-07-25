from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, or_
from app.database import get_db
from app import models, schemas
from app.utils import encurtar_url
from app.config import settings
from typing import List, Optional
from datetime import datetime

router = APIRouter(prefix="/admin", tags=["Admin"])
templates = Jinja2Templates(directory="app/templates")

@router.get("/dashboard/resumo")
def resumo(db: Session = Depends(get_db)):
    """Resumo rápido para o dashboard"""
    return {
        "total_candidatos": db.query(models.Candidato).count(),
        "total_contratos": db.query(models.Contrato).count(),
        "total_pessoas": db.query(models.Pessoa).count(),
        "contratos_ativos": db.query(models.Contrato).filter(models.Contrato.status == "ativo").count(),
        "contratos_rescindidos": db.query(models.Contrato).filter(models.Contrato.status == "rescindido").count(),
        "valor_total": float(db.query(func.sum(models.Contrato.valor_total_contrato)).scalar() or 0)
    }

@router.post("/candidatos")
def criar_candidato_admin(candidato: schemas.CandidatoCreate, db: Session = Depends(get_db)):
    """Cria candidato e retorna link encurtado"""
    novo_candidato = models.Candidato(**candidato.dict())
    db.add(novo_candidato)
    db.commit()
    db.refresh(novo_candidato)

    link = settings.link_contrato(novo_candidato.token_unico)
    link_curto = encurtar_url(link)

    return {
        "candidato": {
            "id": novo_candidato.id,
            "nome": novo_candidato.nome_urna,
            "nome_completo": novo_candidato.nome_completo,
            "cargo": novo_candidato.cargo,
            "partido": novo_candidato.partido,
            "token": novo_candidato.token_unico
        },
        "link_original": link,
        "link_curto": link_curto
    }

@router.get("/candidatos/{candidato_id}/contratos")
def listar_contratos_candidato(
    candidato_id: int,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Lista todos os contratos de um candidato com filtro opcional por status"""
    query = db.query(models.Contrato).filter(models.Contrato.candidato_id == candidato_id)

    if status:
        query = query.filter(models.Contrato.status == status)

    contratos = query.order_by(desc(models.Contrato.created_at)).all()

    resultado = []
    for c in contratos:
        pessoa = db.query(models.Pessoa).filter(models.Pessoa.id == c.pessoa_id).first()
        itens = db.query(models.ContratoServico).filter(
            models.ContratoServico.contrato_id == c.id
        ).all()

        servicos_lista = []
        for item in itens:
            servico = db.query(models.ServicoPreco).filter(models.ServicoPreco.id == item.servico_preco_id).first()
            servicos_lista.append({
                "id": item.id,
                "servico": servico.nome_servico if servico else "Não informado",
                "quantidade": float(item.quantidade),
                "valor_unitario": float(item.valor_unitario),
                "valor_total": float(item.valor_total)
            })

        resultado.append({
            "id": c.id,
            "pessoa": {
                "id": pessoa.id if pessoa else None,
                "nome": pessoa.nome_completo if pessoa else "N/A",
                "cpf": pessoa.cpf if pessoa else "N/A",
                "telefone": pessoa.telefone if pessoa else None,
                "email": pessoa.email if pessoa else None
            },
            "servicos": servicos_lista,
            "valor_total": float(c.valor_total_contrato),
            "status": c.status,
            "data_inicio": c.data_inicio.strftime("%d/%m/%Y"),
            "data_fim": c.data_fim.strftime("%d/%m/%Y"),
            "data_cadastro": c.created_at.strftime("%d/%m/%Y %H:%M"),
            "pdf_gerado": bool(c.contrato_pdf_path)
        })

    return {
        "candidato_id": candidato_id,
        "total_contratos": len(resultado),
        "contratos": resultado
    }

@router.get("/candidatos/{candidato_id}/estatisticas")
def estatisticas_candidato(candidato_id: int, db: Session = Depends(get_db)):
    """Estatísticas detalhadas de um candidato"""
    candidato = db.query(models.Candidato).filter(models.Candidato.id == candidato_id).first()
    if not candidato:
        raise HTTPException(status_code=404, detail="Candidato não encontrado")

    contratos = db.query(models.Contrato).filter(models.Contrato.candidato_id == candidato_id).all()

    total_contratos = len(contratos)
    total_valor = sum(c.valor_total_contrato for c in contratos)
    contratos_ativos = sum(1 for c in contratos if c.status == "ativo")
    contratos_rescindidos = sum(1 for c in contratos if c.status == "rescindido")

    servicos_agrupados = {}
    for c in contratos:
        for item in c.itens:
            servico = db.query(models.ServicoPreco).filter(models.ServicoPreco.id == item.servico_preco_id).first()
            if servico:
                nome = servico.nome_servico
                if nome not in servicos_agrupados:
                    servicos_agrupados[nome] = {"quantidade": 0, "valor_total": 0, "contratos": 0}
                servicos_agrupados[nome]["quantidade"] += float(item.quantidade)
                servicos_agrupados[nome]["valor_total"] += float(item.valor_total)
                servicos_agrupados[nome]["contratos"] += 1

    prestadores = {}
    for c in contratos:
        pessoa = db.query(models.Pessoa).filter(models.Pessoa.id == c.pessoa_id).first()
        if pessoa:
            if pessoa.cpf not in prestadores:
                prestadores[pessoa.cpf] = {
                    "nome": pessoa.nome_completo,
                    "total_contratos": 0,
                    "total_valor": 0
                }
            prestadores[pessoa.cpf]["total_contratos"] += 1
            prestadores[pessoa.cpf]["total_valor"] += float(c.valor_total_contrato)

    top_prestadores = sorted(prestadores.values(), key=lambda x: x["total_valor"], reverse=True)[:10]

    return {
        "candidato": {
            "id": candidato.id,
            "nome": candidato.nome_urna,
            "nome_completo": candidato.nome_completo,
            "cargo": candidato.cargo,
            "partido": candidato.partido,
            "municipio": candidato.municipio,
            "uf": candidato.uf,
            "periodo_campanha": {
                "inicio": candidato.data_inicio_campanha.strftime("%d/%m/%Y"),
                "fim": candidato.data_fim_campanha.strftime("%d/%m/%Y")
            }
        },
        "resumo": {
            "total_contratos": total_contratos,
            "total_valor": float(total_valor),
            "contratos_ativos": contratos_ativos,
            "contratos_rescindidos": contratos_rescindidos,
            "media_valor": float(total_valor / total_contratos) if total_contratos > 0 else 0
        },
        "servicos_mais_contratados": [
            {"nome": k, "valor_total": float(v["valor_total"]), "contratos": v["contratos"]}
            for k, v in sorted(servicos_agrupados.items(), key=lambda x: x[1]["valor_total"], reverse=True)[:10]
        ],
        "top_prestadores": top_prestadores
    }

@router.put("/candidatos/{candidato_id}/status")
def alterar_status_candidato(candidato_id: int, ativo: bool, db: Session = Depends(get_db)):
    """Ativa ou desativa um candidato"""
    candidato = db.query(models.Candidato).filter(models.Candidato.id == candidato_id).first()
    if not candidato:
        raise HTTPException(status_code=404, detail="Candidato não encontrado")

    candidato.ativo = ativo
    db.commit()

    return {
        "message": f"Candidato {'ativado' if ativo else 'desativado'} com sucesso",
        "id": candidato_id,
        "ativo": ativo
    }

@router.delete("/candidatos/{candidato_id}")
def deletar_candidato(candidato_id: int, db: Session = Depends(get_db)):
    """Remove um candidato (apenas se não tiver contratos)"""
    candidato = db.query(models.Candidato).filter(models.Candidato.id == candidato_id).first()
    if not candidato:
        raise HTTPException(status_code=404, detail="Candidato não encontrado")

    contratos_count = db.query(models.Contrato).filter(models.Contrato.candidato_id == candidato_id).count()
    if contratos_count > 0:
        raise HTTPException(status_code=400, detail="Não é possível deletar candidato com contratos associados")

    db.delete(candidato)
    db.commit()

    return {"message": "Candidato removido com sucesso"}

# ============================================================
# GERENCIAMENTO DE PRESTADORES (PESSOAS)
# ============================================================

@router.get("/prestadores", response_class=HTMLResponse)
def pagina_prestadores(request: Request, db: Session = Depends(get_db)):
    """Página de gerenciamento de prestadores"""
    from app.routes.auth import usuario_atual
    if not usuario_atual(request):
        return RedirectResponse(url="/auth/login", status_code=303)
    
    return templates.TemplateResponse("lista_prestadores.html", {
        "request": request
    })

@router.get("/pessoas")
def listar_prestadores(
    busca: Optional[str] = None,
    tem_contratos: Optional[bool] = None,
    limit: int = 200,
    db: Session = Depends(get_db)
):
    """Lista todos os prestadores (pessoas) com opções de filtro."""
    query = db.query(models.Pessoa)
    
    # Filtrar por busca (nome, CPF ou telefone)
    if busca:
        query = query.filter(
            or_(
                models.Pessoa.nome_completo.ilike(f"%{busca}%"),
                models.Pessoa.cpf.ilike(f"%{busca}%"),
                models.Pessoa.telefone.ilike(f"%{busca}%")
            )
        )
    
    # Filtrar por quem tem/sem contratos
    if tem_contratos is not None:
        if tem_contratos:
            query = query.filter(models.Pessoa.contratos.any())
        else:
            query = query.filter(~models.Pessoa.contratos.any())
    
    pessoas = query.order_by(models.Pessoa.id.desc()).limit(limit).all()
    
    resultado = []
    for p in pessoas:
        total_contratos = len(p.contratos)
        contratos_ativos = sum(1 for c in p.contratos if c.status == "ativo")
        
        resultado.append({
            "id": p.id,
            "nome": p.nome_completo,
            "cpf": p.cpf,
            "telefone": p.telefone,
            "email": p.email,
            "cidade": p.cidade,
            "total_contratos": total_contratos,
            "contratos_ativos": contratos_ativos,
            "pode_excluir": total_contratos == 0 or (contratos_ativos == 0),
            "created_at": p.created_at.strftime("%d/%m/%Y") if p.created_at else None
        })
    
    return {
        "total": len(resultado),
        "prestadores": resultado
    }

@router.get("/pessoas/{pessoa_id}/contratos")
def listar_contratos_do_prestador(pessoa_id: int, db: Session = Depends(get_db)):
    """Lista todos os contratos de um prestador específico"""
    pessoa = db.query(models.Pessoa).filter(models.Pessoa.id == pessoa_id).first()
    if not pessoa:
        raise HTTPException(status_code=404, detail="Prestador não encontrado")
    
    contratos = []
    for c in pessoa.contratos:
        candidato = db.query(models.Candidato).filter(models.Candidato.id == c.candidato_id).first()
        contratos.append({
            "id": c.id,
            "candidato": candidato.nome_urna if candidato else "N/A",
            "candidato_cargo": candidato.cargo if candidato else "N/A",
            "valor": float(c.valor_total_contrato),
            "status": c.status,
            "data_inicio": c.data_inicio.strftime("%d/%m/%Y"),
            "data_fim": c.data_fim.strftime("%d/%m/%Y"),
            "created_at": c.created_at.strftime("%d/%m/%Y %H:%M")
        })
    
    return {
        "prestador": {
            "id": pessoa.id,
            "nome": pessoa.nome_completo,
            "cpf": pessoa.cpf,
            "telefone": pessoa.telefone
        },
        "total_contratos": len(contratos),
        "contratos": contratos
    }

@router.delete("/pessoas/{pessoa_id}")
def deletar_prestador(
    pessoa_id: int, 
    force: bool = False,
    db: Session = Depends(get_db)
):
    """
    Remove um prestador de serviço (pessoa) do banco de dados.
    
    Args:
        pessoa_id: ID da pessoa a ser removida
        force: Se True, exclui mesmo se tiver contratos (cuidado!)
    """
    # Buscar a pessoa
    pessoa = db.query(models.Pessoa).filter(models.Pessoa.id == pessoa_id).first()
    if not pessoa:
        raise HTTPException(status_code=404, detail="Prestador não encontrado")
    
    # Verificar se tem contratos ativos
    contratos_ativos = db.query(models.Contrato).filter(
        models.Contrato.pessoa_id == pessoa_id,
        models.Contrato.status == "ativo"
    ).count()
    
    contratos_rescindidos = db.query(models.Contrato).filter(
        models.Contrato.pessoa_id == pessoa_id,
        models.Contrato.status == "rescindido"
    ).count()
    
    total_contratos = contratos_ativos + contratos_rescindidos
    
    # Regras de negócio
    if contratos_ativos > 0:
        raise HTTPException(
            status_code=400, 
            detail=f"Não é possível excluir prestador com {contratos_ativos} contrato(s) ativo(s). Rescinda os contratos primeiro."
        )
    
    if total_contratos > 0 and not force:
        return {
            "error": "Prestador possui contratos rescindidos",
            "detalhes": {
                "contratos_ativos": contratos_ativos,
                "contratos_rescindidos": contratos_rescindidos,
                "total_contratos": total_contratos
            },
            "sugestao": "Use force=true para excluir mesmo assim (apenas contratos rescindidos)"
        }
    
    # Remover referências nos contratos (opcional: apenas log)
    if total_contratos > 0:
        # Atualizar contratos para não referenciar pessoa excluída (null)
        db.query(models.Contrato).filter(
            models.Contrato.pessoa_id == pessoa_id
        ).update({"pessoa_id": None})
    
    # Registrar log de exclusão
    log = models.LogAcesso(
        acao="excluir_prestador",
        detalhes={
            "pessoa_id": pessoa_id,
            "nome": pessoa.nome_completo,
            "cpf": pessoa.cpf,
            "contratos_afetados": total_contratos
        }
    )
    db.add(log)
    
    # Excluir a pessoa
    db.delete(pessoa)
    db.commit()
    
    return {
        "message": "Prestador excluído com sucesso",
        "id": pessoa_id,
        "nome": pessoa.nome_completo,
        "cpf": pessoa.cpf,
        "contratos_afetados": total_contratos
    }

# ============================================================
# LOGS
# ============================================================

@router.get("/logs")
def logs_acesso(limit: int = 100, db: Session = Depends(get_db)):
    """Retorna os logs de acesso do sistema"""
    logs = db.query(models.LogAcesso).order_by(desc(models.LogAcesso.created_at)).limit(limit).all()

    return {
        "total": len(logs),
        "logs": [
            {
                "id": log.id,
                "acao": log.acao,
                "detalhes": log.detalhes,
                "ip": log.ip,
                "user_agent": log.user_agent,
                "created_at": log.created_at.strftime("%d/%m/%Y %H:%M:%S") if log.created_at else None
            }
            for log in logs
        ]
    }

@router.post("/logs/registrar")
def registrar_log(
    acao: str,
    detalhes: dict = None,
    request: Request = None,
    db: Session = Depends(get_db)
):
    """Registra um log de acesso"""
    log = models.LogAcesso(
        acao=acao,
        detalhes=detalhes or {},
        ip=request.client.host if request else None,
        user_agent=request.headers.get("user-agent") if request else None
    )
    db.add(log)
    db.commit()
    return {"message": "Log registrado com sucesso"}