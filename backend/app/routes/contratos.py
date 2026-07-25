from fastapi import APIRouter, Depends, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app import models
from app.pdf_generator import gerar_pdf_contrato
from app.utils import validar_cpf
from datetime import datetime
import json, os

router = APIRouter(prefix="/contrato", tags=["Contratos"])
templates = Jinja2Templates(directory="app/templates")


def _parse_date(value: str):
    """DD/MM/AAAA ou YYYY-MM-DD → date. Retorna None se vazio/inválido."""
    if not value or not value.strip():
        return None
    v = value.strip()
    try:
        if '/' in v:
            d, m, a = v.split('/')
            return datetime.strptime(f"{a.zfill(4)}-{m.zfill(2)}-{d.zfill(2)}", "%Y-%m-%d").date()
        return datetime.strptime(v, "%Y-%m-%d").date()
    except Exception:
        return None


def _formatar_valor_monetario(valor: str) -> str:
    """Formata valor para exibição com R$ e separadores"""
    if not valor or not valor.strip():
        return None
    
    valor = valor.strip()
    
    # Se já tem R$, mantém como está
    if valor.startswith('R$'):
        return valor
    
    # Remove pontos de milhar e substitui vírgula por ponto
    valor_limpo = valor.replace('.', '').replace(',', '.')
    
    try:
        numero = float(valor_limpo)
        # Formata como moeda brasileira
        return f"R$ {numero:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
    except (ValueError, TypeError):
        return valor


# ─────────────────────────────────────────────────────────────────────────────
@router.get("/{token}", response_class=HTMLResponse)
async def formulario_contrato(request: Request, token: str, db: Session = Depends(get_db)):
    candidato = db.query(models.Candidato).filter(
        models.Candidato.token_unico == token,
        models.Candidato.ativo == True
    ).first()

    if not candidato:
        return templates.TemplateResponse("campanha_encerrada.html", {
            "request": request,
            "erro": "Link inválido ou campanha não encontrada"
        })

    hoje = datetime.now().date()
    # Permite preenchimento antecipado (antes da campanha começar)
    if hoje > candidato.data_fim_campanha:
        return templates.TemplateResponse("campanha_encerrada.html", {
            "request": request,
            "candidato": candidato,
            "erro": (f"Campanha encerrada em {candidato.data_fim_campanha.strftime('%d/%m/%Y')}")
        })

    servicos = db.query(models.ServicoPreco).filter(
        models.ServicoPreco.candidato_id == candidato.id,
        models.ServicoPreco.ativo == True
    ).all()

    return templates.TemplateResponse("form_contrato.html", {
        "request": request,
        "candidato": candidato,
        "servicos_disponiveis": servicos,
        "token": token
    })


# ─────────────────────────────────────────────────────────────────────────────
@router.post("/gerar/{token}")
async def gerar_pdf_endpoint(
    token: str,
    # Dados pessoais
    pessoa_nome:             str = Form(...),
    pessoa_cpf:              str = Form(...),
    pessoa_data_nascimento:  str = Form(...),
    pessoa_telefone:         str = Form(None),
    pessoa_chave_pix:        str = Form(None),
    # Endereço
    pessoa_endereco:         str = Form(None),
    pessoa_numero:           str = Form(None),
    pessoa_bairro:           str = Form(None),
    pessoa_cidade:           str = Form(None),
    pessoa_cep:              str = Form(None),
    # Bancários
    pessoa_banco:            str = Form(None),
    pessoa_agencia:          str = Form(None),
    pessoa_conta:            str = Form(None),
    # Condições de trabalho (todos opcionais)
    contrato_data_inicio:    str = Form(None),
    contrato_data_fim:       str = Form(None),
    contrato_local:          str = Form(None),
    contrato_horario:        str = Form(None),
    contrato_valor:          str = Form(None),
    contrato_horario_preset: str = Form(None),
    # Serviços
    itens_selecionados:      str = Form(...),
    db: Session = Depends(get_db)
):
    candidato = db.query(models.Candidato).filter(
        models.Candidato.token_unico == token,
        models.Candidato.ativo == True
    ).first()
    
    if not candidato:
        raise HTTPException(status_code=404, detail="Candidato não encontrado")

    # Validar CPF
    cpf_limpo = pessoa_cpf.replace('.', '').replace('-', '').strip()
    if not validar_cpf(cpf_limpo):
        raise HTTPException(status_code=400, detail="CPF inválido")

    # Data de nascimento obrigatória
    data_nasc = _parse_date(pessoa_data_nascimento)
    if not data_nasc:
        raise HTTPException(
            status_code=400,
            detail=f"Data de nascimento inválida: '{pessoa_data_nascimento}'. Use DD/MM/AAAA."
        )

    # Itens selecionados
    try:
        itens = json.loads(itens_selecionados)
        if not itens:
            raise ValueError
    except Exception:
        raise HTTPException(status_code=400, detail="Selecione pelo menos uma função.")

    # Verificar se os serviços existem
    for item in itens:
        servico_id = item.get('servico_preco_id')
        if not servico_id:
            raise HTTPException(status_code=400, detail="ID do serviço não informado")
        
        servico = db.query(models.ServicoPreco).filter(
            models.ServicoPreco.id == servico_id,
            models.ServicoPreco.candidato_id == candidato.id,
            models.ServicoPreco.ativo == True
        ).first()
        
        if not servico:
            raise HTTPException(status_code=400, detail=f"Serviço ID {servico_id} não encontrado")

    try:
        # ── Criar / atualizar Pessoa ──────────────────────────────
        pessoa = db.query(models.Pessoa).filter(
            models.Pessoa.cpf == cpf_limpo
        ).first()

        # ✅ REMOVIDO: Bloco que impedia múltiplos contratos
        # Agora a mesma pessoa pode ter vários contratos com o mesmo candidato

        if not pessoa:
            pessoa = models.Pessoa(
                nome_completo=pessoa_nome,
                cpf=cpf_limpo,
                data_nascimento=data_nasc,
                telefone=pessoa_telefone,
                pix=pessoa_chave_pix or None,
                endereco=pessoa_endereco,
                numero_endereco=pessoa_numero,
                bairro=pessoa_bairro,
                cidade=pessoa_cidade or candidato.municipio,
                cep=pessoa_cep,
                banco=pessoa_banco,
                agencia=pessoa_agencia,
                conta=pessoa_conta,
            )
            db.add(pessoa)
            db.flush()
        else:
            # Atualiza apenas campos fornecidos
            if pessoa_telefone:  pessoa.telefone = pessoa_telefone
            if pessoa_chave_pix: pessoa.pix      = pessoa_chave_pix
            if pessoa_banco:     pessoa.banco    = pessoa_banco
            if pessoa_agencia:   pessoa.agencia  = pessoa_agencia
            if pessoa_conta:     pessoa.conta    = pessoa_conta
            if pessoa_endereco:  pessoa.endereco = pessoa_endereco
            if pessoa_numero:    pessoa.numero_endereco = pessoa_numero
            if pessoa_bairro:    pessoa.bairro   = pessoa_bairro
            if pessoa_cidade:    pessoa.cidade   = pessoa_cidade
            if pessoa_cep:       pessoa.cep      = pessoa_cep
            db.flush()

        # Processar horário (prioriza o campo personalizado, depois o preset)
        horario_final = contrato_horario
        if not horario_final and contrato_horario_preset:
            horario_final = contrato_horario_preset

        # Processar valor (formatar como moeda)
        valor_formatado = _formatar_valor_monetario(contrato_valor)

        # ── Criar Contrato com campos reais ───────────────────────
        contrato = models.Contrato(
            candidato_id=candidato.id,
            pessoa_id=pessoa.id,
            valor_total_contrato=0,
            forma_pagamento="Transferência bancária / Pix",
            data_inicio=candidato.data_inicio_campanha,
            data_fim=candidato.data_fim_campanha,
            status="ativo",
            data_inicio_trabalho=contrato_data_inicio.strip() if contrato_data_inicio else None,
            data_fim_trabalho=contrato_data_fim.strip() if contrato_data_fim else None,
            local_trabalho=contrato_local.strip() if contrato_local else None,
            horario_trabalho=horario_final.strip() if horario_final else None,
            valor_manual=valor_formatado,
        )
        db.add(contrato)
        db.flush()

        # ── Criar itens ───────────────────────────────────────────
        for item in itens:
            srv = db.query(models.ServicoPreco).filter(
                models.ServicoPreco.id == item.get('servico_preco_id')
            ).first()
            if srv:
                db.add(models.ContratoServico(
                    contrato_id=contrato.id,
                    servico_preco_id=srv.id,
                    quantidade=1,
                    valor_unitario=0,
                    valor_total=0,
                    observacao=srv.nome_servico,
                ))

        db.commit()
        db.refresh(contrato)

        # ── Gerar PDF ─────────────────────────────────────────────
        pdf_path, _ = gerar_pdf_contrato(contrato.id, db)
        if not pdf_path:
            raise HTTPException(status_code=500, detail="Erro ao gerar o PDF. Tente novamente.")

        contrato.contrato_pdf_path = pdf_path
        db.commit()

        media_type = "application/pdf"
        download_name = f"contrato_{candidato.slug_url}_{cpf_limpo}.pdf"

        return FileResponse(
            pdf_path, 
            media_type=media_type, 
            filename=download_name,
            headers={"Content-Disposition": f"attachment; filename={download_name}"}
        )

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"❌ Erro ao gerar contrato: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Erro interno: {str(e)}")


# ─────────────────────────────────────────────────────────────────────────────
@router.get("/download/{contrato_id}")
async def download_pdf(contrato_id: int, db: Session = Depends(get_db)):
    contrato = db.query(models.Contrato).filter(models.Contrato.id == contrato_id).first()
    if not contrato or not contrato.contrato_pdf_path or \
       not os.path.exists(contrato.contrato_pdf_path):
        raise HTTPException(status_code=404, detail="PDF não encontrado")
    media = "application/pdf" if contrato.contrato_pdf_path.endswith('.pdf') else "text/html"
    return FileResponse(contrato.contrato_pdf_path, media_type=media)


@router.get("/detalhes/{contrato_id}")
def detalhes_contrato(contrato_id: int, db: Session = Depends(get_db)):
    contrato = db.query(models.Contrato).filter(models.Contrato.id == contrato_id).first()
    if not contrato:
        raise HTTPException(status_code=404, detail="Contrato não encontrado")
    pessoa = db.query(models.Pessoa).filter(models.Pessoa.id == contrato.pessoa_id).first()
    candidato = db.query(models.Candidato).filter(models.Candidato.id == contrato.candidato_id).first()

    servicos = []
    for item in contrato.itens:
        srv = db.query(models.ServicoPreco).filter(
            models.ServicoPreco.id == item.servico_preco_id
        ).first()
        servicos.append({
            "nome": srv.nome_servico if srv else "Serviço",
            "quantidade": float(item.quantidade),
            "valor_unitario": float(item.valor_unitario),
            "valor_total": float(item.valor_total),
        })

    return {
        "pessoa": {
            "nome": pessoa.nome_completo,
            "cpf": pessoa.cpf,
            "telefone": pessoa.telefone,
            "pix": pessoa.pix,
            "endereco": pessoa.endereco,
        },
        "candidato": {
            "nome": candidato.nome_urna,
            "nome_completo": candidato.nome_completo,
            "cnpj": candidato.cnpj_campanha,
            "cargo": candidato.cargo,
            "partido": candidato.partido,
            "municipio": candidato.municipio,
            "uf": candidato.uf,
        },
        "servicos": servicos,
        "valor_total": float(contrato.valor_total_contrato),
        "data_inicio": contrato.data_inicio.strftime("%d/%m/%Y"),
        "data_fim": contrato.data_fim.strftime("%d/%m/%Y"),
        "status": contrato.status,
        "created_at": contrato.created_at.strftime("%d/%m/%Y %H:%M"),
        "pdf_path": contrato.contrato_pdf_path,
    }


@router.get("/servicos/{contrato_id}")
def servicos_contrato(contrato_id: int, db: Session = Depends(get_db)):
    itens = db.query(models.ContratoServico).filter(
        models.ContratoServico.contrato_id == contrato_id
    ).all()
    resultado = []
    for item in itens:
        srv = db.query(models.ServicoPreco).filter(
            models.ServicoPreco.id == item.servico_preco_id
        ).first()
        resultado.append({
            "id": item.id,
            "nome": srv.nome_servico if srv else "Serviço",
            "quantidade": float(item.quantidade),
            "valor_unitario": float(item.valor_unitario),
            "valor_total": float(item.valor_total),
            "observacao": item.observacao,
        })
    return resultado


@router.put("/{contrato_id}/rescindir")
def rescindir_contrato(contrato_id: int, db: Session = Depends(get_db)):
    contrato = db.query(models.Contrato).filter(models.Contrato.id == contrato_id).first()
    if not contrato:
        raise HTTPException(status_code=404, detail="Contrato não encontrado")
    contrato.status = "rescindido"
    db.commit()
    return {"message": "Contrato rescindido com sucesso", "status": "rescindido"}


@router.put("/{contrato_id}/reativar")
def reativar_contrato(contrato_id: int, db: Session = Depends(get_db)):
    contrato = db.query(models.Contrato).filter(models.Contrato.id == contrato_id).first()
    if not contrato:
        raise HTTPException(status_code=404, detail="Contrato não encontrado")
    contrato.status = "ativo"
    db.commit()
    return {"message": "Contrato reativado com sucesso", "status": "ativo"}


@router.delete("/{contrato_id}/excluir")
def excluir_contrato(contrato_id: int, db: Session = Depends(get_db)):
    contrato = db.query(models.Contrato).filter(models.Contrato.id == contrato_id).first()
    if not contrato:
        raise HTTPException(status_code=404, detail="Contrato não encontrado")
    if contrato.contrato_pdf_path and os.path.exists(contrato.contrato_pdf_path):
        try:
            os.remove(contrato.contrato_pdf_path)
        except Exception:
            pass
    db.delete(contrato)
    db.commit()
    return {"message": "Contrato excluído permanentemente"}


@router.get("/relatorio/exportar/{candidato_id}")
def exportar_contratos_csv(candidato_id: int, db: Session = Depends(get_db)):
    import csv
    from io import StringIO
    from fastapi.responses import Response

    candidato = db.query(models.Candidato).filter(models.Candidato.id == candidato_id).first()
    if not candidato:
        raise HTTPException(status_code=404, detail="Candidato não encontrado")

    contratos = db.query(models.Contrato).filter(
        models.Contrato.candidato_id == candidato_id
    ).all()

    output = StringIO()
    writer = csv.writer(output, delimiter=';')
    writer.writerow(['ID', 'Contratado', 'CPF', 'Funções', 'Local', 'Horário', 'Valor', 'Data Contrato', 'Status'])

    for c in contratos:
        pessoa = db.query(models.Pessoa).filter(models.Pessoa.id == c.pessoa_id).first()
        nomes = []
        for item in c.itens:
            srv = db.query(models.ServicoPreco).filter(
                models.ServicoPreco.id == item.servico_preco_id
            ).first()
            if srv:
                nomes.append(srv.nome_servico)
        writer.writerow([
            c.id,
            pessoa.nome_completo if pessoa else 'N/A',
            pessoa.cpf if pessoa else 'N/A',
            ', '.join(nomes),
            c.local_trabalho or 'A definir',
            c.horario_trabalho or 'A definir',
            c.valor_manual or 'A combinar',
            c.created_at.strftime('%d/%m/%Y'),
            c.status,
        ])

    return Response(
        content=output.getvalue().encode('utf-8-sig'),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=contratos_{candidato.nome_urna}.csv"}
    )