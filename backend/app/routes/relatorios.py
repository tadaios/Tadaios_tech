from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse, Response
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from app.database import get_db
from app import models
from datetime import datetime, timedelta
from typing import Optional
import csv
from io import StringIO

router = APIRouter(prefix="/relatorios", tags=["Relatórios"])


def parse_valor_manual(valor) -> float:
    """
    Converte o valor manual do contrato (texto no formato 'R$ 1.500,00')
    para float. Retorna 0.0 se vazio, None ou inválido.

    valor_manual é salvo como STRING formatada em contratos.py
    (_formatar_valor_monetario), então nunca use float(c.valor_manual)
    diretamente — vai estourar ValueError em qualquer valor preenchido.
    """
    if valor is None:
        return 0.0
    if isinstance(valor, (int, float)):
        return float(valor)

    v = str(valor).strip()
    if not v:
        return 0.0

    v = v.replace("R$", "").strip()
    # Remove separador de milhar (.) e troca decimal (,) por (.)
    v = v.replace(".", "").replace(",", ".")

    try:
        return float(v)
    except (ValueError, TypeError):
        return 0.0


@router.get("/tse/{candidato_id}")
def relatorio_tse(
    candidato_id: int, 
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Gera relatório no formato exigido pelo TSE"""
    
    candidato = db.query(models.Candidato).filter(models.Candidato.id == candidato_id).first()
    if not candidato:
        raise HTTPException(status_code=404, detail="Candidato não encontrado")
    
    # Filtrar contratos por data
    query = db.query(models.Contrato).filter(
        models.Contrato.candidato_id == candidato_id,
        models.Contrato.status == "ativo"
    )
    
    if data_inicio:
        try:
            data_ini = datetime.strptime(data_inicio, "%Y-%m-%d").date()
            query = query.filter(models.Contrato.created_at >= data_ini)
        except:
            pass
    
    if data_fim:
        try:
            data_f = datetime.strptime(data_fim, "%Y-%m-%d").date()
            query = query.filter(models.Contrato.created_at <= data_f)
        except:
            pass
    
    contratos = query.all()
    
    despesas_detalhadas = []
    for c in contratos:
        pessoa = db.query(models.Pessoa).filter(models.Pessoa.id == c.pessoa_id).first()
        
        servicos_lista = []
        for item in c.itens:
            servico = db.query(models.ServicoPreco).filter(models.ServicoPreco.id == item.servico_preco_id).first()
            if servico:
                servicos_lista.append({
                    "servico": servico.nome_servico,
                    "descricao": servico.descricao_servico,
                    "quantidade": float(item.quantidade),
                    "valor_unitario": float(item.valor_unitario),
                    "valor_total": float(item.valor_total)
                })
        
        valor_contrato = parse_valor_manual(c.valor_manual)

        despesas_detalhadas.append({
            "cpf_cnpj_prestador": pessoa.cpf if pessoa else "N/A",
            "nome_prestador": pessoa.nome_completo if pessoa else "N/A",
            "endereco_prestador": pessoa.endereco if pessoa else "N/A",
            "servicos": servicos_lista,
            "data_emissao": c.created_at.strftime("%Y-%m-%d"),
            "valor_total": valor_contrato,
            "forma_pagamento": c.forma_pagamento,
            "numero_contrato": c.id
        })
    
    # Resumo por tipo de serviço
    # Obs: quantidade/valor_unitario dos itens ficam zerados (o valor é
    # digitado apenas no contrato, não por serviço), então aqui só
    # somamos a quantidade de vezes que cada serviço aparece; o valor
    # financeiro por serviço não é rastreável nesse modelo de dados.
    servicos_resumo = {}
    for d in despesas_detalhadas:
        for s in d["servicos"]:
            nome = s["servico"]
            if nome not in servicos_resumo:
                servicos_resumo[nome] = {
                    "quantidade_total": 0,
                    "valor_total": 0,
                    "numero_contratos": 0
                }
            servicos_resumo[nome]["quantidade_total"] += s["quantidade"]
            servicos_resumo[nome]["valor_total"] += s["valor_total"]
            servicos_resumo[nome]["numero_contratos"] += 1
    
    total_despesas = sum(d["valor_total"] for d in despesas_detalhadas)

    relatorio = {
        "cabecalho": {
            "data_geracao": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "sistema": "Sistema de Contratos Eleitorais",
            "versao": "2.0.0",
            "lei": "Lei Federal nº 9.504/97"
        },
        "candidato": {
            "nome_completo": candidato.nome_completo,
            "nome_urna": candidato.nome_urna,
            "cnpj_campanha": candidato.cnpj_campanha,
            "cpf": candidato.cpf,
            "cargo": candidato.cargo,
            "partido": candidato.partido,
            "numero_candidato": candidato.numero_candidato,
            "municipio": candidato.municipio,
            "uf": candidato.uf
        },
        "periodo_campanha": {
            "inicio": candidato.data_inicio_campanha.strftime("%Y-%m-%d"),
            "fim": candidato.data_fim_campanha.strftime("%Y-%m-%d")
        },
        "despesas_por_prestador": despesas_detalhadas,
        "resumo_por_servico": [
            {"servico": k, "quantidade": v["quantidade_total"], "valor": float(v["valor_total"]), "contratos": v["numero_contratos"]}
            for k, v in servicos_resumo.items()
        ],
        "resumo_financeiro": {
            "total_despesas": total_despesas,
            "total_contratos": len(contratos),
            "total_prestadores": len(set(d["cpf_cnpj_prestador"] for d in despesas_detalhadas)),
            "media_por_contrato": total_despesas / len(contratos) if contratos else 0
        }
    }
    
    return JSONResponse(content=relatorio)

@router.get("/prestadores/{candidato_id}")
def relatorio_prestadores(
    candidato_id: int,
    db: Session = Depends(get_db)
):
    """Relatório de prestadores de serviços do candidato"""
    
    candidato = db.query(models.Candidato).filter(models.Candidato.id == candidato_id).first()
    if not candidato:
        raise HTTPException(status_code=404, detail="Candidato não encontrado")
    
    contratos = db.query(models.Contrato).filter(
        models.Contrato.candidato_id == candidato_id
    ).all()
    
    prestadores = {}
    for c in contratos:
        pessoa = db.query(models.Pessoa).filter(models.Pessoa.id == c.pessoa_id).first()
        if pessoa:
            if pessoa.cpf not in prestadores:
                prestadores[pessoa.cpf] = {
                    "nome": pessoa.nome_completo,
                    "cpf": pessoa.cpf,
                    "telefone": pessoa.telefone,
                    "email": pessoa.email,
                    "endereco": pessoa.endereco,
                    "dados_bancarios": {
                        "banco": pessoa.banco,
                        "agencia": pessoa.agencia,
                        "conta": pessoa.conta
                    },
                    "total_contratos": 0,
                    "total_valor": 0,
                    "servicos": []
                }
            
            prestadores[pessoa.cpf]["total_contratos"] += 1
            prestadores[pessoa.cpf]["total_valor"] += parse_valor_manual(c.valor_manual)
            
            for item in c.itens:
                servico = db.query(models.ServicoPreco).filter(models.ServicoPreco.id == item.servico_preco_id).first()
                if servico:
                    prestadores[pessoa.cpf]["servicos"].append({
                        "contrato_id": c.id,
                        "servico": servico.nome_servico,
                        "quantidade": float(item.quantidade),
                        "valor": float(item.valor_total),
                        "data": c.created_at.strftime("%d/%m/%Y")
                    })
    
    return {
        "candidato": {
            "id": candidato.id,
            "nome": candidato.nome_urna,
            "cargo": candidato.cargo
        },
        "total_prestadores": len(prestadores),
        "prestadores": list(prestadores.values())
    }

@router.get("/csv/{candidato_id}")
def exportar_csv(
    candidato_id: int,
    db: Session = Depends(get_db)
):
    """Exporta relatório completo em CSV para prestação de contas"""
    
    candidato = db.query(models.Candidato).filter(models.Candidato.id == candidato_id).first()
    if not candidato:
        raise HTTPException(status_code=404, detail="Candidato não encontrado")
    
    contratos = db.query(models.Contrato).filter(
        models.Contrato.candidato_id == candidato_id,
        models.Contrato.status == "ativo"
    ).all()
    
    output = StringIO()
    writer = csv.writer(output, delimiter=';')
    
    # Cabeçalho
    writer.writerow([
        'Candidato', candidato.nome_urna, candidato.cargo, candidato.partido
    ])
    writer.writerow([])
    writer.writerow([
        'Número Contrato', 'Data', 'CPF Prestador', 'Nome Prestador',
        'Telefone', 'Serviço', 'Quantidade', 'Valor Unitário', 'Valor Total',
        'Forma Pagamento', 'Status'
    ])
    
    total_geral = 0.0
    for c in contratos:
        pessoa = db.query(models.Pessoa).filter(models.Pessoa.id == c.pessoa_id).first()
        valor_contrato = parse_valor_manual(c.valor_manual)
        total_geral += valor_contrato
        
        for item in c.itens:
            servico = db.query(models.ServicoPreco).filter(models.ServicoPreco.id == item.servico_preco_id).first()
            writer.writerow([
                c.id,
                c.created_at.strftime('%d/%m/%Y'),
                pessoa.cpf if pessoa else 'N/A',
                pessoa.nome_completo if pessoa else 'N/A',
                pessoa.telefone if pessoa else 'N/A',
                servico.nome_servico if servico else 'N/A',
                str(item.quantidade).replace('.', ','),
                f"R$ {float(item.valor_unitario):.2f}".replace('.', ','),
                f"R$ {valor_contrato:.2f}".replace('.', ','),
                c.forma_pagamento,
                c.status
            ])
    
    writer.writerow([])
    writer.writerow([
        'TOTAL GERAL', '', '', '', '', '', '',
        f"R$ {total_geral:.2f}".replace('.', ',')
    ])
    
    return Response(
        content=output.getvalue().encode('utf-8-sig'),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=relatorio_{candidato.nome_urna}.csv"}
    )

@router.get("/dashboard")
def relatorio_dashboard(db: Session = Depends(get_db)):
    """Relatório resumo para dashboard"""
    
    # Contratos por mês (últimos 12 meses)
    # valor_manual é texto ("R$ 1.500,00"), então não dá pra usar
    # func.sum() no banco — precisa agregar em Python.
    hoje = datetime.now().date()
    um_ano_atras = hoje - timedelta(days=365)

    contratos_recentes = db.query(models.Contrato).filter(
        models.Contrato.created_at >= um_ano_atras
    ).all()

    agregados_mes = {}
    for c in contratos_recentes:
        chave = c.created_at.strftime("%Y-%m")
        if chave not in agregados_mes:
            agregados_mes[chave] = {"total_contratos": 0, "total_valor": 0.0}
        agregados_mes[chave]["total_contratos"] += 1
        agregados_mes[chave]["total_valor"] += parse_valor_manual(c.valor_manual)

    contratos_por_mes = [
        {"mes": mes, "total_contratos": v["total_contratos"], "total_valor": v["total_valor"]}
        for mes, v in sorted(agregados_mes.items())
    ]

    # Top 5 candidatos por total gasto (também agregado em Python
    # pelo mesmo motivo — valor_manual não é numérico no banco)
    todos_contratos = db.query(models.Contrato).all()
    gasto_por_candidato = {}
    for c in todos_contratos:
        gasto_por_candidato[c.candidato_id] = gasto_por_candidato.get(c.candidato_id, 0.0) + parse_valor_manual(c.valor_manual)

    candidatos_ids = sorted(gasto_por_candidato, key=gasto_por_candidato.get, reverse=True)[:5]
    candidatos_map = {
        cand.id: cand.nome_urna
        for cand in db.query(models.Candidato).filter(models.Candidato.id.in_(candidatos_ids)).all()
    } if candidatos_ids else {}

    top_candidatos = [
        {"candidato": candidatos_map.get(cid, "N/A"), "total_gasto": gasto_por_candidato[cid]}
        for cid in candidatos_ids
    ]
    
    # Status dos contratos
    status_contratos = db.query(
        models.Contrato.status,
        func.count(models.Contrato.id).label("total")
    ).group_by(
        models.Contrato.status
    ).all()
    
    return {
        "contratos_por_mes": contratos_por_mes,
        "top_candidatos": top_candidatos,
        "status_contratos": [
            {"status": s[0] or "pendente", "total": s[1]}
            for s in status_contratos
        ]
    }
