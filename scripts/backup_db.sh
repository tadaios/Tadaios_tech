#!/bin/bash

# ========================================
# SCRIPT DE BACKUP DO BANCO DE DADOS
# ========================================

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configurações
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_DIR="./backups"
DB_CONTAINER="contratos_postgres"
DB_USER="admin"
DB_NAME="contratos_eleitorais"
RETENTION_DAYS=30

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}   BACKUP DO BANCO DE DADOS${NC}"
echo -e "${BLUE}========================================${NC}\n"

# Criar diretório de backup se não existir
mkdir -p "$BACKUP_DIR"

# Verificar se o container Docker está rodando
if ! docker ps --format '{{.Names}}' | grep -q "$DB_CONTAINER"; then
    echo -e "${RED}❌ Container $DB_CONTAINER não está rodando!${NC}"
    echo -e "${YELLOW}   Inicie o sistema com 'docker-compose up -d' primeiro.${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Container encontrado${NC}"

# Verificar conexão com o banco
if ! docker exec "$DB_CONTAINER" pg_isready -U "$DB_USER" -d "$DB_NAME" > /dev/null 2>&1; then
    echo -e "${RED}❌ Banco de dados não está respondendo!${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Banco de dados respondendo${NC}"

# Realizar backup no formato SQL
echo -e "${YELLOW}📦 Realizando backup...${NC}"
BACKUP_FILE="$BACKUP_DIR/backup_$TIMESTAMP.sql"

if docker exec "$DB_CONTAINER" pg_dump -U "$DB_USER" "$DB_NAME" > "$BACKUP_FILE"; then
    # Compactar o arquivo
    gzip -f "$BACKUP_FILE"
    echo -e "${GREEN}✅ Backup realizado com sucesso!${NC}"
    echo -e "   Arquivo: ${GREEN}$BACKUP_FILE.gz${NC}"
    
    # Exibir tamanho do arquivo
    SIZE=$(du -h "$BACKUP_FILE.gz" | cut -f1)
    echo -e "   Tamanho: ${YELLOW}$SIZE${NC}"
else
    echo -e "${RED}❌ Erro ao realizar backup!${NC}"
    exit 1
fi

# Backup em formato customizado (restauração mais rápida)
echo -e "${YELLOW}📦 Realizando backup customizado...${NC}"
CUSTOM_BACKUP="$BACKUP_DIR/backup_$TIMESTAMP.dump"

if docker exec "$DB_CONTAINER" pg_dump -U "$DB_USER" -Fc "$DB_NAME" > "$CUSTOM_BACKUP"; then
    echo -e "${GREEN}✅ Backup customizado realizado!${NC}"
else
    echo -e "${RED}⚠️ Erro no backup customizado${NC}"
fi

# Remover backups antigos
echo -e "${YELLOW}🗑️  Removendo backups com mais de $RETENTION_DAYS dias...${NC}"
DELETED=$(find "$BACKUP_DIR" -name "backup_*.sql.gz" -o -name "backup_*.dump" -type f -mtime +$RETENTION_DAYS -delete -print | wc -l)
echo -e "${GREEN}✅ $DELETED arquivo(s) removido(s)${NC}"

# Listar backups existentes
echo -e "\n${BLUE}========================================${NC}"
echo -e "${BLUE}   BACKUPS EXISTENTES${NC}"
echo -e "${BLUE}========================================${NC}\n"
ls -lh "$BACKUP_DIR" | grep -E "\.(sql\.gz|dump)" | tail -10

echo -e "\n${GREEN}✅ Backup concluído com sucesso em $(date)${NC}\n"

# Backup automático para nuvem (opcional - descomente se configurado)
# if [ -n "$DROPBOX_ACCESS_TOKEN" ]; then
#     echo -e "${YELLOW}☁️  Enviando para a nuvem...${NC}"
#     curl -X POST https://content.dropboxapi.com/2/files/upload \
#         --header "Authorization: Bearer $DROPBOX_ACCESS_TOKEN" \
#         --header "Dropbox-API-Arg: {\"path\": \"/backups/backup_$TIMESTAMP.sql.gz\"}" \
#         --header "Content-Type: application/octet-stream" \
#         --data-binary @"$BACKUP_FILE.gz"
#     echo -e "${GREEN}✅ Backup enviado para a nuvem!${NC}"
# fi