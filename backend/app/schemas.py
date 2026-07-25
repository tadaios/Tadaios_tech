from pydantic import BaseModel, EmailStr
from datetime import date, datetime
from decimal import Decimal
from typing import Optional, List

class CandidatoBase(BaseModel):
    nome_completo: str
    nome_urna: str
    cnpj_campanha: str
    cpf: str
    cargo: str
    partido: str
    numero_candidato: Optional[str] = None
    municipio: str
    uf: str
    banco_campanha: Optional[str] = None
    agencia_campanha: Optional[str] = None
    conta_campanha: Optional[str] = None
    data_inicio_campanha: date
    data_fim_campanha: date
    ativo: bool = True

class CandidatoCreate(CandidatoBase):
    pass

class CandidatoResponse(CandidatoBase):
    id: int
    token_unico: Optional[str] = None
    slug_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class PessoaBase(BaseModel):
    nome_completo: str
    cpf: str
    rg: Optional[str] = None
    data_nascimento: Optional[date] = None
    email: Optional[EmailStr] = None
    telefone: Optional[str] = None
    endereco: Optional[str] = None
    numero_endereco: Optional[str] = None
    bairro: Optional[str] = None
    cidade: Optional[str] = None
    cep: Optional[str] = None
    banco: Optional[str] = None
    agencia: Optional[str] = None
    conta: Optional[str] = None
    tipo_conta: Optional[str] = None

class PessoaCreate(PessoaBase):
    pass

class PessoaResponse(PessoaBase):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True

class ServicoPrecoBase(BaseModel):
    nome_servico: str
    descricao_servico: Optional[str] = None
    valor_unitario: Decimal
    unidade: str = "unidade"
    ativo: bool = True

class ServicoPrecoCreate(ServicoPrecoBase):
    candidato_id: int

class ServicoPrecoResponse(ServicoPrecoBase):
    id: int
    candidato_id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class ContratoServicoBase(BaseModel):
    servico_preco_id: int
    quantidade: Decimal = 1
    observacao: Optional[str] = None

class ContratoServicoCreate(ContratoServicoBase):
    pass

class ContratoServicoResponse(ContratoServicoBase):
    id: int
    contrato_id: int
    valor_unitario: Decimal
    valor_total: Decimal
    
    class Config:
        from_attributes = True

class ContratoBase(BaseModel):
    forma_pagamento: str = "Transferência bancária"
    data_inicio: date
    data_fim: date
    carga_horaria: str = "Campanha eleitoral"

class ContratoCreate(ContratoBase):
    candidato_id: int
    pessoa_id: int
    itens: List[ContratoServicoCreate]

class ContratoResponse(ContratoBase):
    id: int
    candidato_id: int
    pessoa_id: int
    valor_total_contrato: Decimal
    status: str
    contrato_pdf_path: Optional[str] = None
    token_pessoa: Optional[str] = None
    itens: List[ContratoServicoResponse] = []
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True