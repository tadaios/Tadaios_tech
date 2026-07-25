from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from typing import List, Optional
from app.database import get_db
from app import models, schemas
from app.config import settings
from app.utils import validar_cpf, validar_cnpj

router = APIRouter(prefix="/candidatos", tags=["Candidatos"])

@router.post("/", response_model=schemas.CandidatoResponse)
def criar_candidato(candidato: schemas.CandidatoCreate, db: Session = Depends(get_db)):
    """Criar novo candidato"""

    if not validar_cpf(candidato.cpf) and not validar_cnpj(candidato.cpf):
        raise HTTPException(status_code=400, detail="CPF/CNPJ inválido")

    existente = db.query(models.Candidato).filter(
        or_(
            models.Candidato.cpf == candidato.cpf,
            models.Candidato.cnpj_campanha == candidato.cnpj_campanha
        )
    ).first()

    if existente:
        raise HTTPException(status_code=400, detail="Já existe um candidato com este CPF ou CNPJ")

    db_candidato = models.Candidato(**candidato.dict())
    db.add(db_candidato)
    db.commit()
    db.refresh(db_candidato)
    return db_candidato

@router.get("/", response_model=List[schemas.CandidatoResponse])
def listar_candidatos(
    skip: int = 0,
    limit: int = 100,
    ativo: Optional[bool] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Listar todos os candidatos com filtros opcionais"""
    query = db.query(models.Candidato)

    if ativo is not None:
        query = query.filter(models.Candidato.ativo == ativo)

    if search:
        query = query.filter(
            or_(
                models.Candidato.nome_completo.ilike(f"%{search}%"),
                models.Candidato.nome_urna.ilike(f"%{search}%"),
                models.Candidato.cpf.ilike(f"%{search}%"),
                models.Candidato.cnpj_campanha.ilike(f"%{search}%")
            )
        )

    return query.order_by(models.Candidato.created_at.desc()).offset(skip).limit(limit).all()

@router.get("/{candidato_id}", response_model=schemas.CandidatoResponse)
def obter_candidato(candidato_id: int, db: Session = Depends(get_db)):
    """Obter candidato por ID"""
    candidato = db.query(models.Candidato).filter(models.Candidato.id == candidato_id).first()
    if not candidato:
        raise HTTPException(status_code=404, detail="Candidato não encontrado")
    return candidato

@router.get("/{candidato_id}/link")
def obter_link(candidato_id: int, db: Session = Depends(get_db)):
    """Obter link do candidato para compartilhar"""
    candidato = db.query(models.Candidato).filter(models.Candidato.id == candidato_id).first()
    if not candidato:
        raise HTTPException(status_code=404, detail="Candidato não encontrado")

    link = settings.link_contrato(candidato.token_unico)

    return {
        "link": link,
        "candidato": candidato.nome_urna,
        "candidato_id": candidato.id,
        "token": candidato.token_unico,
        "cargo": candidato.cargo,
        "partido": candidato.partido
    }

@router.put("/{candidato_id}", response_model=schemas.CandidatoResponse)
def atualizar_candidato(
    candidato_id: int,
    candidato_update: schemas.CandidatoCreate,
    db: Session = Depends(get_db)
):
    """Atualizar dados do candidato"""
    candidato = db.query(models.Candidato).filter(models.Candidato.id == candidato_id).first()
    if not candidato:
        raise HTTPException(status_code=404, detail="Candidato não encontrado")

    for key, value in candidato_update.dict().items():
        setattr(candidato, key, value)

    db.commit()
    db.refresh(candidato)
    return candidato

@router.delete("/{candidato_id}")
def deletar_candidato(candidato_id: int, db: Session = Depends(get_db)):
    """Deletar candidato (apenas se não tiver contratos)"""
    candidato = db.query(models.Candidato).filter(models.Candidato.id == candidato_id).first()
    if not candidato:
        raise HTTPException(status_code=404, detail="Candidato não encontrado")

    contratos_count = db.query(models.Contrato).filter(models.Contrato.candidato_id == candidato_id).count()
    if contratos_count > 0:
        raise HTTPException(status_code=400, detail="Não é possível deletar candidato com contratos associados")

    db.delete(candidato)
    db.commit()
    return {"message": "Candidato deletado com sucesso"}

@router.get("/{candidato_id}/resumo")
def resumo_candidato(candidato_id: int, db: Session = Depends(get_db)):
    """Resumo financeiro e de contratos do candidato"""
    candidato = db.query(models.Candidato).filter(models.Candidato.id == candidato_id).first()
    if not candidato:
        raise HTTPException(status_code=404, detail="Candidato não encontrado")

    contratos = db.query(models.Contrato).filter(models.Contrato.candidato_id == candidato_id).all()

    total_contratos = len(contratos)
    total_gasto = sum(c.valor_total_contrato for c in contratos)
    total_prestadores = len(set(c.pessoa_id for c in contratos))
    contratos_ativos = sum(1 for c in contratos if c.status == "ativo")

    servicos_count = {}
    for c in contratos:
        for item in c.itens:
            servico = db.query(models.ServicoPreco).filter(models.ServicoPreco.id == item.servico_preco_id).first()
            if servico:
                nome = servico.nome_servico
                servicos_count[nome] = servicos_count.get(nome, 0) + 1

    top_servicos = sorted(servicos_count.items(), key=lambda x: x[1], reverse=True)[:5]

    return {
        "candidato": {
            "id": candidato.id,
            "nome": candidato.nome_urna,
            "nome_completo": candidato.nome_completo,
            "cargo": candidato.cargo,
            "partido": candidato.partido,
            "municipio": candidato.municipio,
            "uf": candidato.uf
        },
        "estatisticas": {
            "total_contratos": total_contratos,
            "total_gasto": float(total_gasto),
            "total_prestadores": total_prestadores,
            "contratos_ativos": contratos_ativos,
            "media_por_contrato": float(total_gasto / total_contratos) if total_contratos > 0 else 0
        },
        "servicos_mais_comuns": [{"servico": s[0], "total": s[1]} for s in top_servicos]
    }
