-- Criar extensões necessárias
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Tabela: usuarios
CREATE TABLE usuarios (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    senha_hash VARCHAR(255) NOT NULL,
    nome_completo VARCHAR(200) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    is_admin BOOLEAN DEFAULT false,
    ativo BOOLEAN DEFAULT true,
    ultimo_login TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela: candidatos
CREATE TABLE candidatos (
    id SERIAL PRIMARY KEY,
    nome_completo VARCHAR(200) NOT NULL,
    nome_urna VARCHAR(100) NOT NULL,
    cnpj_campanha VARCHAR(18) UNIQUE NOT NULL,
    cpf VARCHAR(14) NOT NULL,
    cargo VARCHAR(50) NOT NULL,
    partido VARCHAR(50) NOT NULL,
    numero_candidato VARCHAR(10),
    municipio VARCHAR(100) NOT NULL,
    uf CHAR(2) NOT NULL,
    banco_campanha VARCHAR(50),
    agencia_campanha VARCHAR(20),
    conta_campanha VARCHAR(20),
    data_inicio_campanha DATE NOT NULL,
    data_fim_campanha DATE NOT NULL,
    token_unico VARCHAR(64) UNIQUE,
    slug_url VARCHAR(100) UNIQUE,
    ativo BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela: pessoas (COM CAMPO PIX - TAMANHO CORRIGIDO)
CREATE TABLE pessoas (
    id SERIAL PRIMARY KEY,
    nome_completo VARCHAR(200) NOT NULL,
    cpf VARCHAR(14) UNIQUE NOT NULL,
    rg VARCHAR(20),
    data_nascimento DATE,
    email VARCHAR(150),
    telefone VARCHAR(20),
    endereco TEXT,
    numero_endereco VARCHAR(10),
    bairro VARCHAR(100),
    cidade VARCHAR(100),
    cep VARCHAR(9),
    banco VARCHAR(50),
    agencia VARCHAR(20),
    conta VARCHAR(20),
    tipo_conta VARCHAR(20),
    pix VARCHAR(255),  -- ✅ CORRIGIDO: VARCHAR(255) para emails longos
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela: servicos_precos
CREATE TABLE servicos_precos (
    id SERIAL PRIMARY KEY,
    candidato_id INTEGER REFERENCES candidatos(id) ON DELETE CASCADE,
    nome_servico VARCHAR(100) NOT NULL,
    descricao_servico TEXT,
    valor_unitario DECIMAL(10,2) NOT NULL,
    unidade VARCHAR(20) DEFAULT 'unidade',
    ativo BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ✅ ÍNDICE PARCIAL para permitir nomes repetidos quando inativos
CREATE UNIQUE INDEX idx_servico_unique_active 
ON servicos_precos (candidato_id, nome_servico) 
WHERE ativo = true;

-- Tabela: contratos (COM CAMPOS ESPECÍFICOS CORRIGIDOS)
CREATE TABLE contratos (
    id SERIAL PRIMARY KEY,
    candidato_id INTEGER REFERENCES candidatos(id) ON DELETE CASCADE,
    pessoa_id INTEGER REFERENCES pessoas(id) ON DELETE CASCADE,
    valor_total_contrato DECIMAL(10,2) DEFAULT 0,
    forma_pagamento VARCHAR(50) DEFAULT 'Transferência bancária',
    data_inicio DATE NOT NULL,
    data_fim DATE NOT NULL,
    carga_horaria TEXT DEFAULT 'Campanha eleitoral',
    status VARCHAR(20) DEFAULT 'ativo',
    contrato_pdf_path VARCHAR(500),
    token_pessoa VARCHAR(64) UNIQUE,
    link_whatsapp_sent BOOLEAN DEFAULT false,
    data_envio TIMESTAMP,
    data_acesso TIMESTAMP,
    ip_acesso VARCHAR(45),
    -- ✅ CAMPOS ESPECÍFICOS PARA CONDIÇÕES DE TRABALHO
    data_inicio_trabalho VARCHAR(20),   -- DD/MM/AAAA
    data_fim_trabalho VARCHAR(20),       -- DD/MM/AAAA
    local_trabalho TEXT,                 -- Sem limite
    horario_trabalho TEXT,               -- ✅ CORRIGIDO: TEXT (sem limites)
    valor_manual VARCHAR(100),           -- ✅ ADICIONADO: valor digitado ou vazio p/ caneta
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela: contratos_servicos
CREATE TABLE contratos_servicos (
    id SERIAL PRIMARY KEY,
    contrato_id INTEGER REFERENCES contratos(id) ON DELETE CASCADE,
    servico_preco_id INTEGER REFERENCES servicos_precos(id),
    quantidade DECIMAL(10,2) DEFAULT 1,
    valor_unitario DECIMAL(10,2) NOT NULL,
    valor_total DECIMAL(10,2) NOT NULL,
    observacao TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela: relatorios_atividades
CREATE TABLE relatorios_atividades (
    id SERIAL PRIMARY KEY,
    contrato_id INTEGER REFERENCES contratos(id) ON DELETE CASCADE,
    data_referencia DATE NOT NULL,
    horas_trabalhadas DECIMAL(5,2),
    atividades_realizadas TEXT,
    anexo_path VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela: logs_acesso
CREATE TABLE logs_acesso (
    id SERIAL PRIMARY KEY,
    usuario_telegram_id VARCHAR(50),
    acao VARCHAR(100),
    detalhes JSONB,
    ip VARCHAR(45),
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- ÍNDICES
-- ============================================================
CREATE INDEX idx_contratos_candidato ON contratos(candidato_id);
CREATE INDEX idx_contratos_pessoa ON contratos(pessoa_id);
CREATE INDEX idx_contratos_status ON contratos(status);
CREATE INDEX idx_pessoas_cpf ON pessoas(cpf);
CREATE INDEX idx_candidatos_cnpj ON candidatos(cnpj_campanha);
CREATE INDEX idx_candidatos_token ON candidatos(token_unico);
CREATE INDEX idx_contratos_token_pessoa ON contratos(token_pessoa);
CREATE INDEX idx_servicos_candidato ON servicos_precos(candidato_id);
CREATE INDEX idx_contratos_servicos_contrato ON contratos_servicos(contrato_id);
CREATE INDEX idx_usuarios_username ON usuarios(username);

-- ============================================================
-- FUNÇÕES E TRIGGERS
-- ============================================================

-- Função para gerar token automaticamente
CREATE OR REPLACE FUNCTION gerar_token_candidato()
RETURNS TRIGGER AS $$
BEGIN
    NEW.token_unico = encode(gen_random_bytes(24), 'hex');
    NEW.slug_url = lower(regexp_replace(NEW.nome_completo, '[^a-zA-Z0-9]+', '-', 'g')) 
                   || '-' || substr(NEW.token_unico, 1, 8);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_gerar_token_candidato
BEFORE INSERT ON candidatos
FOR EACH ROW
EXECUTE FUNCTION gerar_token_candidato();

-- Função para gerar token de pessoa
CREATE OR REPLACE FUNCTION gerar_token_pessoa()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.token_pessoa IS NULL THEN
        NEW.token_pessoa = encode(gen_random_bytes(32), 'hex');
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_gerar_token_pessoa
BEFORE INSERT ON contratos
FOR EACH ROW
EXECUTE FUNCTION gerar_token_pessoa();

-- Atualizar updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_candidatos_updated_at
BEFORE UPDATE ON candidatos
FOR EACH ROW
EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_servicos_updated_at
BEFORE UPDATE ON servicos_precos
FOR EACH ROW
EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_contratos_updated_at
BEFORE UPDATE ON contratos
FOR EACH ROW
EXECUTE FUNCTION update_updated_at_column();