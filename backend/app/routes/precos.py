from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from fastapi.templating import Jinja2Templates
from app.database import get_db
from app import models, schemas

router = APIRouter(prefix="/precos", tags=["Preços"])
templates = Jinja2Templates(directory="app/templates")


@router.post("/servicos", response_model=schemas.ServicoPrecoResponse)
def criar_servico(servico: schemas.ServicoPrecoCreate, db: Session = Depends(get_db)):
    """Cria um novo serviço para um candidato"""
    db_servico = models.ServicoPreco(**servico.dict())
    db.add(db_servico)
    db.commit()
    db.refresh(db_servico)
    return db_servico


@router.get("/servicos/candidato/{candidato_id}", response_model=List[schemas.ServicoPrecoResponse])
def listar_servicos(candidato_id: int, ativos_only: bool = True, db: Session = Depends(get_db)):
    """Lista todos os serviços de um candidato"""
    query = db.query(models.ServicoPreco).filter(models.ServicoPreco.candidato_id == candidato_id)
    if ativos_only:
        query = query.filter(models.ServicoPreco.ativo == True)
    return query.all()


@router.put("/servicos/{servico_id}", response_model=schemas.ServicoPrecoResponse)
def atualizar_servico(servico_id: int, servico_update: schemas.ServicoPrecoBase, db: Session = Depends(get_db)):
    """Atualiza um serviço existente"""
    servico = db.query(models.ServicoPreco).filter(models.ServicoPreco.id == servico_id).first()
    if not servico:
        raise HTTPException(status_code=404, detail="Serviço não encontrado")
    
    for key, value in servico_update.dict().items():
        setattr(servico, key, value)
    
    db.commit()
    db.refresh(servico)
    return servico


@router.delete("/servicos/{servico_id}")
def deletar_servico(servico_id: int, db: Session = Depends(get_db)):
    """Remove um serviço (soft delete)"""
    servico = db.query(models.ServicoPreco).filter(models.ServicoPreco.id == servico_id).first()
    if not servico:
        raise HTTPException(status_code=404, detail="Serviço não encontrado")
    
    servico.ativo = False
    db.commit()
    return {"message": "Serviço desativado com sucesso"}


@router.post("/servicos/batch/{candidato_id}")
def criar_servicos_em_lote(candidato_id: int, servicos: List[schemas.ServicoPrecoBase], db: Session = Depends(get_db)):
    """Cria vários serviços de uma vez para um candidato"""
    candidato = db.query(models.Candidato).filter(models.Candidato.id == candidato_id).first()
    if not candidato:
        raise HTTPException(status_code=404, detail="Candidato não encontrado")
    
    criados = []
    erros = []
    
    for servico in servicos:
        existente = db.query(models.ServicoPreco).filter(
            models.ServicoPreco.candidato_id == candidato_id,
            models.ServicoPreco.nome_servico == servico.nome_servico
        ).first()
        
        if existente:
            erros.append(f"Serviço {servico.nome_servico} já existe")
        else:
            try:
                novo = models.ServicoPreco(
                    candidato_id=candidato_id,
                    nome_servico=servico.nome_servico,
                    descricao_servico=servico.descricao_servico or '',
                    valor_unitario=float(servico.valor_unitario) if servico.valor_unitario else 0,
                    unidade=servico.unidade if servico.unidade else 'mensal',
                    ativo=servico.ativo
                )
                db.add(novo)
                db.flush()
                criados.append(servico.nome_servico)
            except Exception as e:
                erros.append(f"Erro ao criar {servico.nome_servico}: {str(e)}")
    
    db.commit()
    return {"criados": criados, "erros": erros, "total_criados": len(criados)}


@router.post("/salvar/{candidato_id}")
def salvar_servicos(candidato_id: int, dados: Dict[str, Any], db: Session = Depends(get_db)):
    """Salva todos os serviços de um candidato (atualiza e cria novos)"""
    candidato = db.query(models.Candidato).filter(models.Candidato.id == candidato_id).first()
    if not candidato:
        raise HTTPException(status_code=404, detail="Candidato não encontrado")
    
    print(f"📝 Recebendo dados para salvar - Candidato ID: {candidato_id}")
    
    try:
        # ============================================================
        # ATUALIZAR SERVIÇOS EXISTENTES
        # ============================================================
        servicos_atualizados = 0
        for servico_data in dados.get('servicos_existentes', []):
            servico = db.query(models.ServicoPreco).filter(
                models.ServicoPreco.id == servico_data.get('id'),
                models.ServicoPreco.candidato_id == candidato_id
            ).first()
            
            if servico:
                servico.nome_servico = servico_data.get('nome', '')
                servico.descricao_servico = servico_data.get('descricao', '')
                servico.valor_unitario = float(servico_data.get('valor', 0))
                servico.unidade = servico_data.get('unidade', 'mensal')
                servico.ativo = servico_data.get('ativo', True)
                servicos_atualizados += 1
                print(f"✅ Serviço atualizado: {servico.nome_servico}")
        
        # ============================================================
        # CRIAR NOVOS SERVIÇOS (CORRIGIDO - NÃO EXIGE VALOR)
        # ============================================================
        servicos_criados = 0
        for novo_servico in dados.get('novos_servicos', []):
            nome = novo_servico.get('nome', '').strip()
            # Só verifica se tem nome (valor pode ser 0 ou vazio)
            if nome:
                # Verificar se já existe (para evitar duplicatas)
                existente = db.query(models.ServicoPreco).filter(
                    models.ServicoPreco.candidato_id == candidato_id,
                    models.ServicoPreco.nome_servico == nome
                ).first()
                
                if existente:
                    print(f"⚠️ Serviço já existe, ignorando: {nome}")
                else:
                    try:
                        valor = float(novo_servico.get('valor', 0)) if novo_servico.get('valor') else 0
                    except (ValueError, TypeError):
                        valor = 0
                    
                    novo = models.ServicoPreco(
                        candidato_id=candidato_id,
                        nome_servico=nome,
                        descricao_servico=novo_servico.get('descricao', ''),
                        valor_unitario=valor,
                        unidade=novo_servico.get('unidade', 'mensal'),
                        ativo=novo_servico.get('ativo', True)
                    )
                    db.add(novo)
                    servicos_criados += 1
                    print(f"✅ Novo serviço criado: {nome}")
        
        db.commit()
        print(f"📊 Resumo: {servicos_atualizados} atualizados, {servicos_criados} criados")
        return {"success": True, "message": f"{servicos_atualizados} serviços atualizados, {servicos_criados} serviço(s) criado(s)"}
        
    except Exception as e:
        db.rollback()
        print(f"❌ Erro ao salvar: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/servicos/remover")
def remover_servicos(dados: Dict[str, List[int]], db: Session = Depends(get_db)):
    """Remove serviços pelo ID (soft delete)"""
    try:
        servicos_ids = dados.get('servicos_ids', [])
        removidos = 0
        for servico_id in servicos_ids:
            servico = db.query(models.ServicoPreco).filter(models.ServicoPreco.id == servico_id).first()
            if servico:
                servico.ativo = False
                removidos += 1
                print(f"✅ Serviço desativado: {servico.nome_servico} (ID: {servico_id})")
        
        db.commit()
        return {"success": True, "message": f"{removidos} serviço(s) removido(s)"}
    except Exception as e:
        db.rollback()
        print(f"❌ Erro ao remover: {str(e)}")
        return {"success": False, "message": str(e)}


@router.get("/configurar/{candidato_id}")
def pagina_config_precos(request: Request, candidato_id: int, db: Session = Depends(get_db)):
    """Página de configuração de preços"""
    candidato = db.query(models.Candidato).filter(models.Candidato.id == candidato_id).first()
    if not candidato:
        raise HTTPException(status_code=404, detail="Candidato não encontrado")
    
    servicos = db.query(models.ServicoPreco).filter(
        models.ServicoPreco.candidato_id == candidato_id
    ).order_by(models.ServicoPreco.id).all()
    
    return templates.TemplateResponse("config_precos.html", {
        "request": request,
        "candidato": candidato,
        "servicos": servicos
    })