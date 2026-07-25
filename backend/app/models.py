from sqlalchemy import Column, Integer, String, Date, ForeignKey, Text, Boolean, DateTime, JSON, Numeric
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Usuario(Base):
    __tablename__ = "usuarios"

    id            = Column(Integer, primary_key=True, index=True)
    username      = Column(String(50), unique=True, nullable=False, index=True)
    senha_hash    = Column(String(255), nullable=False)
    nome_completo = Column(String(200), nullable=False)
    email         = Column(String(150), unique=True, nullable=False)
    is_admin      = Column(Boolean, default=False)
    ativo         = Column(Boolean, default=True)
    ultimo_login  = Column(DateTime)
    created_at    = Column(DateTime, server_default=func.now())
    updated_at    = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Candidato(Base):
    __tablename__ = "candidatos"

    id                   = Column(Integer, primary_key=True, index=True)
    nome_completo        = Column(String(200), nullable=False)
    nome_urna            = Column(String(100), nullable=False)
    cnpj_campanha        = Column(String(18), unique=True, nullable=False)
    cpf                  = Column(String(14), nullable=False)
    cargo                = Column(String(50), nullable=False)
    partido              = Column(String(50), nullable=False)
    numero_candidato     = Column(String(10))
    municipio            = Column(String(100), nullable=False)
    uf                   = Column(String(2), nullable=False)
    banco_campanha       = Column(String(50))
    agencia_campanha     = Column(String(20))
    conta_campanha       = Column(String(20))
    data_inicio_campanha = Column(Date, nullable=False)
    data_fim_campanha    = Column(Date, nullable=False)
    token_unico          = Column(String(64), unique=True)
    slug_url             = Column(String(100), unique=True)
    ativo                = Column(Boolean, default=True)
    created_at           = Column(DateTime, server_default=func.now())
    updated_at           = Column(DateTime, server_default=func.now(), onupdate=func.now())

    contratos = relationship("Contrato",    back_populates="candidato", cascade="all, delete-orphan")
    servicos  = relationship("ServicoPreco", back_populates="candidato", cascade="all, delete-orphan")


class Pessoa(Base):
    __tablename__ = "pessoas"

    id              = Column(Integer, primary_key=True, index=True)
    nome_completo   = Column(String(200), nullable=False)
    cpf             = Column(String(14), unique=True, nullable=False)
    # ── mantidos (não aparecem mais no formulário, mas ficam no DB) ──
    rg              = Column(String(20))
    email           = Column(String(150))
    # ── campos ativos ──
    data_nascimento = Column(Date)
    telefone        = Column(String(20))
    endereco        = Column(Text)
    numero_endereco = Column(String(10))
    bairro          = Column(String(100))
    cidade          = Column(String(100))
    cep             = Column(String(9))
    banco           = Column(String(50))
    agencia         = Column(String(20))
    conta           = Column(String(20))
    tipo_conta      = Column(String(20))   # mantido
    pix             = Column(String(100))  # ← NOVO: chave Pix
    created_at      = Column(DateTime, server_default=func.now())

    contratos = relationship("Contrato", back_populates="pessoa", cascade="all, delete-orphan")


class ServicoPreco(Base):
    __tablename__ = "servicos_precos"

    id               = Column(Integer, primary_key=True, index=True)
    candidato_id     = Column(Integer, ForeignKey("candidatos.id", ondelete="CASCADE"))
    nome_servico     = Column(String(100), nullable=False)
    descricao_servico= Column(Text)
    valor_unitario   = Column(Numeric(10, 2), nullable=False)
    unidade          = Column(String(20), default="unidade")
    ativo            = Column(Boolean, default=True)
    created_at       = Column(DateTime, server_default=func.now())
    updated_at       = Column(DateTime, server_default=func.now(), onupdate=func.now())

    candidato     = relationship("Candidato",    back_populates="servicos")
    itens_contrato= relationship("ContratoServico", back_populates="servico", cascade="all, delete-orphan")


class Contrato(Base):
    __tablename__ = "contratos"

    id                   = Column(Integer, primary_key=True, index=True)
    candidato_id         = Column(Integer, ForeignKey("candidatos.id", ondelete="CASCADE"))
    pessoa_id            = Column(Integer, ForeignKey("pessoas.id",    ondelete="CASCADE"))
    valor_total_contrato = Column(Numeric(10, 2), default=0)
    forma_pagamento      = Column(String(50),  default="Transferência bancária")
    data_inicio          = Column(Date, nullable=False)   # datas da campanha (geradas pelo sistema)
    data_fim             = Column(Date, nullable=False)
    carga_horaria        = Column(Text, default="Campanha eleitoral")  # mantido
    status               = Column(String(20), default="ativo")
    contrato_pdf_path    = Column(String(500))
    token_pessoa         = Column(String(64), unique=True)
    link_whatsapp_sent   = Column(Boolean, default=False)
    data_envio           = Column(DateTime)
    data_acesso          = Column(DateTime)
    ip_acesso            = Column(String(45))
    # ── NOVOS: condições de trabalho preenchidas pelo contratado ──
    data_inicio_trabalho = Column(String(20))   # DD/MM/AAAA — opcional, pode vir vazio
    data_fim_trabalho    = Column(String(20))   # DD/MM/AAAA — opcional, pode vir vazio
    local_trabalho       = Column(Text)         # sem limite
    horario_trabalho     = Column(String(500))  # suporta descrições longas
    valor_manual         = Column(String(100))  # valor digitado ou vazio p/ caneta
    created_at           = Column(DateTime, server_default=func.now())
    updated_at           = Column(DateTime, server_default=func.now(), onupdate=func.now())

    candidato = relationship("Candidato",      back_populates="contratos")
    pessoa    = relationship("Pessoa",         back_populates="contratos")
    itens     = relationship("ContratoServico", back_populates="contrato", cascade="all, delete-orphan")


class ContratoServico(Base):
    __tablename__ = "contratos_servicos"

    id               = Column(Integer, primary_key=True, index=True)
    contrato_id      = Column(Integer, ForeignKey("contratos.id",       ondelete="CASCADE"))
    servico_preco_id = Column(Integer, ForeignKey("servicos_precos.id"))
    quantidade       = Column(Numeric(10, 2), default=1)
    valor_unitario   = Column(Numeric(10, 2), nullable=False)
    valor_total      = Column(Numeric(10, 2), nullable=False)
    observacao       = Column(Text)
    created_at       = Column(DateTime, server_default=func.now())

    contrato = relationship("Contrato",    back_populates="itens")
    servico  = relationship("ServicoPreco")


class RelatorioAtividade(Base):
    __tablename__ = "relatorios_atividades"

    id                   = Column(Integer, primary_key=True, index=True)
    contrato_id          = Column(Integer, ForeignKey("contratos.id", ondelete="CASCADE"))
    data_referencia      = Column(Date, nullable=False)
    horas_trabalhadas    = Column(Numeric(5, 2))
    atividades_realizadas= Column(Text)
    anexo_path           = Column(String(500))
    created_at           = Column(DateTime, server_default=func.now())


class LogAcesso(Base):
    __tablename__ = "logs_acesso"

    id                  = Column(Integer, primary_key=True, index=True)
    usuario_telegram_id = Column(String(50))
    acao                = Column(String(100))
    detalhes            = Column(JSON)
    ip                  = Column(String(45))
    user_agent          = Column(Text)
    created_at          = Column(DateTime, server_default=func.now())
