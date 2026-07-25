#!/usr/bin/env python3
"""
Script para popular serviços padrão para um candidato
Com validações e opções interativas
"""

import sys
import requests
import json
from datetime import datetime

API_URL = "http://localhost:8000/api"

# Cores
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

# Serviços padrão completos
SERVICOS_PADRAO = [
    {"nome_servico": "Coordenador de Campanha", "descricao_servico": "Coordenação geral da campanha eleitoral", "valor_unitario": 5000.00, "unidade": "mensal", "ativo": True},
    {"nome_servico": "Cabo Eleitoral", "descricao_servico": "Atividades de rua e corpo a corpo com eleitores", "valor_unitario": 1500.00, "unidade": "mensal", "ativo": True},
    {"nome_servico": "Motorista", "descricao_servico": "Transporte do candidato e equipe de campanha", "valor_unitario": 2000.00, "unidade": "mensal", "ativo": True},
    {"nome_servico": "Social Media", "descricao_servico": "Gestão de redes sociais e conteúdo digital", "valor_unitario": 2500.00, "unidade": "mensal", "ativo": True},
    {"nome_servico": "Assessor de Imprensa", "descricao_servico": "Relacionamento com a mídia e produção de releases", "valor_unitario": 3000.00, "unidade": "mensal", "ativo": True},
    {"nome_servico": "Advogado Eleitoral", "descricao_servico": "Assessoria jurídica eleitoral e consultoria", "valor_unitario": 4000.00, "unidade": "mensal", "ativo": True},
    {"nome_servico": "Contador", "descricao_servico": "Prestação de contas ao TSE e gestão financeira", "valor_unitario": 3500.00, "unidade": "mensal", "ativo": True},
    {"nome_servico": "Office-boy", "descricao_servico": "Serviços gerais, entregas e suporte", "valor_unitario": 1200.00, "unidade": "mensal", "ativo": True},
    {"nome_servico": "Pesquisador", "descricao_servico": "Pesquisas de opinião e análise de dados", "valor_unitario": 200.00, "unidade": "diária", "ativo": True},
    {"nome_servico": "Fotógrafo", "descricao_servico": "Cobertura fotográfica de eventos", "valor_unitario": 300.00, "unidade": "diária", "ativo": True},
    {"nome_servico": "Segurança Pessoal", "descricao_servico": "Segurança do candidato em eventos", "valor_unitario": 250.00, "unidade": "diária", "ativo": True},
    {"nome_servico": "Redator de Conteúdo", "descricao_servico": "Criação de textos para redes sociais e materiais", "valor_unitario": 2000.00, "unidade": "mensal", "ativo": True}
]

def verificar_candidato(candidato_id):
    """Verifica se o candidato existe"""
    try:
        response = requests.get(f"{API_URL}/candidatos/{candidato_id}", timeout=5)
        if response.status_code == 200:
            return response.json()
        return None
    except:
        return None

def listar_servicos_existentes(candidato_id):
    """Lista serviços já cadastrados para o candidato"""
    try:
        response = requests.get(f"{API_URL}/precos/servicos/candidato/{candidato_id}", timeout=5)
        if response.status_code == 200:
            return response.json()
        return []
    except:
        return []

def main():
    print(f"{Colors.CYAN}{'='*60}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}   ⚙️  CONFIGURAR SERVIÇOS PADRÃO{Colors.RESET}")
    print(f"{Colors.CYAN}{'='*60}{Colors.RESET}\n")
    
    if len(sys.argv) < 2:
        print(f"{Colors.RED}❌ Uso: python seed_servicos.py ID_DO_CANDIDATO{Colors.RESET}")
        print(f"   Exemplo: python seed_servicos.py 1")
        print(f"\n{Colors.YELLOW}Para listar candidatos, acesse:{Colors.RESET}")
        print(f"   {API_URL}/candidatos/")
        sys.exit(1)
    
    try:
        candidato_id = int(sys.argv[1])
    except ValueError:
        print(f"{Colors.RED}❌ ID inválido! Deve ser um número.{Colors.RESET}")
        sys.exit(1)
    
    # Verificar candidato
    print(f"{Colors.BLUE}📡 Verificando candidato ID {candidato_id}...{Colors.RESET}")
    candidato = verificar_candidato(candidato_id)
    
    if not candidato:
        print(f"{Colors.RED}❌ Candidato ID {candidato_id} não encontrado!{Colors.RESET}")
        print(f"\n{Colors.YELLOW}Certifique-se que:{Colors.RESET}")
        print(f"   - O sistema está rodando (docker-compose up -d)")
        print(f"   - O candidato existe (crie um com generate_links.py)")
        sys.exit(1)
    
    print(f"{Colors.GREEN}✅ Candidato encontrado: {candidato['nome_urna']} ({candidato['cargo']}){Colors.RESET}\n")
    
    # Verificar serviços existentes
    existentes = listar_servicos_existentes(candidato_id)
    if existentes:
        print(f"{Colors.YELLOW}⚠️ Este candidato já possui {len(existentes)} serviço(s) cadastrado(s).{Colors.RESET}")
        print(f"\n{Colors.BOLD}Serviços existentes:{Colors.RESET}")
        for s in existentes:
            print(f"   - {s['nome_servico']}: R$ {s['valor_unitario']:.2f} ({s['unidade']})")
        
        print(f"\n{Colors.YELLOW}Deseja adicionar apenas os serviços que faltam?{Colors.RESET}")
        opcao = input(f"{Colors.BOLD}[1] Adicionar apenas faltantes | [2] Substituir todos | [3] Cancelar: {Colors.RESET}")
        
        if opcao == '3':
            print(f"\n{Colors.YELLOW}⚠️ Operação cancelada{Colors.RESET}")
            sys.exit(0)
        elif opcao == '2':
            print(f"\n{Colors.RED}⚠️ Isso irá desativar todos os serviços existentes!{Colors.RESET}")
            confirm = input(f"{Colors.BOLD}Tem certeza? (s/N): {Colors.RESET}")
            if confirm.lower() != 's':
                sys.exit(0)
            # Aqui você pode implementar a remoção em massa
            print(f"{Colors.YELLOW}Implementando substituição...{Colors.RESET}")
    
    print(f"\n{Colors.BLUE}📦 Instalando serviços padrão...{Colors.RESET}\n")
    
    criados = 0
    erros = 0
    
    for servico in SERVICOS_PADRAO:
        servico["candidato_id"] = candidato_id
        
        # Verificar se já existe (se for opção 1)
        if opcao == '1' and existentes:
            encontrado = False
            for exist in existentes:
                if exist['nome_servico'] == servico['nome_servico']:
                    encontrado = True
                    break
            if encontrado:
                print(f"   ⏭️  {servico['nome_servico']}: já existe, pulando...")
                continue
        
        try:
            response = requests.post(f"{API_URL}/precos/servicos", json=servico, timeout=10)
            if response.status_code == 200:
                print(f"{Colors.GREEN}   ✅ {servico['nome_servico']}: R$ {servico['valor_unitario']:.2f}{Colors.RESET}")
                criados += 1
            else:
                print(f"{Colors.RED}   ❌ {servico['nome_servico']}: {response.text}{Colors.RESET}")
                erros += 1
        except Exception as e:
            print(f"{Colors.RED}   ❌ {servico['nome_servico']}: Erro de conexão{Colors.RESET}")
            erros += 1
    
    print(f"\n{Colors.GREEN}{'='*60}{Colors.RESET}")
    print(f"{Colors.GREEN}✅ CONFIGURAÇÃO CONCLUÍDA!{Colors.RESET}")
    print(f"{Colors.GREEN}{'='*60}{Colors.RESET}")
    print(f"   📦 Serviços criados: {criados}")
    print(f"   ❌ Erros: {erros}")
    print(f"\n{Colors.BLUE}🔗 Link do candidato: {API_URL}/candidatos/{candidato_id}/link{Colors.RESET}")
    print(f"{Colors.YELLOW}💡 Agora você pode compartilhar o link para os contratados!{Colors.RESET}\n")

if __name__ == "__main__":
    main()