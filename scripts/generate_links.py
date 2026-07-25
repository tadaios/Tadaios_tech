#!/usr/bin/env python3
"""
Script para criar candidatos e gerar links de contrato
Com validações e tratamento de erros
"""

import requests
import json
import sys
import re
from datetime import datetime

API_URL = "http://localhost:8000/api"
BASE_URL = "http://localhost:8000"

# Cores para terminal
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def validar_cpf(cpf: str) -> bool:
    """Valida CPF"""
    cpf = re.sub(r'[^0-9]', '', cpf)
    if len(cpf) != 11 or cpf == cpf[0] * 11:
        return False
    for i in range(9, 11):
        value = sum((int(cpf[num]) * ((i+1) - num) for num in range(0, i)))
        digit = ((value * 10) % 11) % 10
        if digit != int(cpf[i]):
            return False
    return True

def validar_cnpj(cnpj: str) -> bool:
    """Valida CNPJ"""
    cnpj = re.sub(r'[^0-9]', '', cnpj)
    if len(cnpj) != 14 or cnpj == cnpj[0] * 14:
        return False
    peso1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma = sum(int(cnpj[i]) * peso1[i] for i in range(12))
    digito1 = 0 if (11 - (soma % 11)) >= 10 else (11 - (soma % 11))
    peso2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma = sum(int(cnpj[i]) * peso2[i] for i in range(13))
    digito2 = 0 if (11 - (soma % 11)) >= 10 else (11 - (soma % 11))
    return digito1 == int(cnpj[12]) and digito2 == int(cnpj[13])

def validar_data(data: str) -> bool:
    """Valida data no formato YYYY-MM-DD"""
    try:
        datetime.strptime(data, "%Y-%m-%d")
        return True
    except ValueError:
        return False

def input_com_validacao(prompt, validacao=None, erro_msg="Valor inválido", obrigatorio=True):
    """Input com validação"""
    while True:
        valor = input(prompt).strip()
        if not valor and not obrigatorio:
            return None
        if not valor and obrigatorio:
            print(f"  {Colors.RED}⚠️ Este campo é obrigatório!{Colors.RESET}")
            continue
        if validacao and not validacao(valor):
            print(f"  {Colors.RED}⚠️ {erro_msg}{Colors.RESET}")
            continue
        return valor

def main():
    print(f"{Colors.CYAN}{'='*60}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}   🗳️  CRIAR NOVO CANDIDATO - CONTRATOS ELEITORAIS{Colors.RESET}")
    print(f"{Colors.CYAN}{'='*60}{Colors.RESET}\n")
    
    # Verificar conexão com o backend
    try:
        response = requests.get(f"{API_URL}/candidatos/", timeout=3)
        if response.status_code != 200:
            print(f"{Colors.RED}❌ Backend não está respondendo corretamente!{Colors.RESET}")
            print(f"   Verifique se o sistema está rodando com 'docker-compose ps'")
            sys.exit(1)
    except requests.exceptions.ConnectionError:
        print(f"{Colors.RED}❌ Não foi possível conectar ao backend!{Colors.RESET}")
        print(f"   Certifique-se que o sistema está rodando em: {API_URL}")
        sys.exit(1)
    
    print(f"{Colors.GREEN}✅ Conectado ao sistema{Colors.RESET}\n")
    
    # Coletar dados do candidato
    print(f"{Colors.YELLOW}📋 DADOS DO CANDIDATO{Colors.RESET}")
    print("-" * 40)
    
    dados = {
        "nome_completo": input_com_validacao(
            "Nome completo: ",
            obrigatorio=True
        ),
        "nome_urna": input_com_validacao(
            "Nome de urna: ",
            obrigatorio=True
        ),
        "cnpj_campanha": input_com_validacao(
            "CNPJ da campanha (14 dígitos): ",
            validacao=validar_cnpj,
            erro_msg="CNPJ inválido! Use o formato com 14 dígitos"
        ),
        "cpf": input_com_validacao(
            "CPF do candidato (11 dígitos): ",
            validacao=validar_cpf,
            erro_msg="CPF inválido! Use 11 dígitos"
        ),
        "cargo": input_com_validacao(
            "Cargo (Prefeito/Vereador/Deputado): ",
            obrigatorio=True
        ),
        "partido": input_com_validacao(
            "Partido: ",
            obrigatorio=True
        ),
        "numero_candidato": input_com_validacao(
            "Número do candidato (opcional): ",
            obrigatorio=False
        ),
        "municipio": input_com_validacao(
            "Município: ",
            obrigatorio=True
        ),
        "uf": input_com_validacao(
            "UF (ex: SP, RJ, MG): ",
            validacao=lambda x: len(x) == 2 and x.isalpha(),
            erro_msg="UF deve ter 2 letras (ex: SP)"
        ),
        "data_inicio_campanha": input_com_validacao(
            "Data início campanha (YYYY-MM-DD): ",
            validacao=validar_data,
            erro_msg="Data inválida! Use o formato YYYY-MM-DD"
        ),
        "data_fim_campanha": input_com_validacao(
            "Data fim campanha (YYYY-MM-DD): ",
            validacao=validar_data,
            erro_msg="Data inválida! Use o formato YYYY-MM-DD"
        )
    }
    
    # Confirmar dados
    print(f"\n{Colors.YELLOW}📝 CONFIRME OS DADOS:{Colors.RESET}")
    print(f"   Nome: {dados['nome_completo']}")
    print(f"   Nome de urna: {dados['nome_urna']}")
    print(f"   CNPJ: {dados['cnpj_campanha']}")
    print(f"   CPF: {dados['cpf']}")
    print(f"   Cargo: {dados['cargo']}")
    print(f"   Partido: {dados['partido']}")
    print(f"   Município: {dados['municipio']}/{dados['uf']}")
    print(f"   Período: {dados['data_inicio_campanha']} a {dados['data_fim_campanha']}")
    
    confirm = input(f"\n{Colors.BOLD}Deseja criar este candidato? (s/N): {Colors.RESET}")
    if confirm.lower() != 's':
        print(f"\n{Colors.YELLOW}⚠️ Operação cancelada{Colors.RESET}")
        sys.exit(0)
    
    # Enviar para API
    print(f"\n{Colors.BLUE}📡 Enviando dados...{Colors.RESET}")
    
    try:
        response = requests.post(f"{API_URL}/candidatos/", json=dados, timeout=10)
        
        if response.status_code == 200:
            resultado = response.json()
            candidato_id = resultado['id']
            
            # Buscar o link gerado
            link_response = requests.get(f"{API_URL}/candidatos/{candidato_id}/link")
            link_data = link_response.json()
            
            print(f"\n{Colors.GREEN}{'='*60}{Colors.RESET}")
            print(f"{Colors.GREEN}✅ CANDIDATO CRIADO COM SUCESSO!{Colors.RESET}")
            print(f"{Colors.GREEN}{'='*60}{Colors.RESET}\n")
            
            print(f"{Colors.BOLD}📌 ID do candidato:{Colors.RESET} {candidato_id}")
            print(f"{Colors.BOLD}👤 Nome:{Colors.RESET} {resultado['nome_urna']}")
            print(f"{Colors.BOLD}🎯 Cargo:{Colors.RESET} {resultado['cargo']}")
            print(f"{Colors.BOLD}🗳️ Partido:{Colors.RESET} {resultado['partido']}")
            print(f"\n{Colors.BOLD}🔗 LINK PARA COMPARTILHAR:{Colors.RESET}")
            print(f"   {Colors.CYAN}{link_data['link']}{Colors.RESET}")
            print(f"\n{Colors.YELLOW}📱 ENVIE ESTE LINK PARA O CONTRATADO{Colors.RESET}")
            print(f"   A pessoa poderá preencher seus dados e gerar o PDF")
            
            # Perguntar se quer configurar serviços
            print(f"\n{Colors.YELLOW}{'='*60}{Colors.RESET}")
            configurar = input(f"{Colors.BOLD}Deseja configurar os serviços/preços agora? (s/N): {Colors.RESET}")
            
            if configurar.lower() == 's':
                print(f"\n{Colors.BLUE}⚙️ Executando configuração de serviços...{Colors.RESET}")
                import subprocess
                subprocess.run([sys.executable, "scripts/seed_servicos.py", str(candidato_id)])
            
            print(f"\n{Colors.GREEN}✨ Pronto! O candidato está ativo e pode receber contratos.{Colors.RESET}")
            
        else:
            print(f"\n{Colors.RED}❌ Erro ao criar candidato!{Colors.RESET}")
            print(f"   Status: {response.status_code}")
            print(f"   Detalhes: {response.text}")
            
    except requests.exceptions.Timeout:
        print(f"\n{Colors.RED}❌ Timeout - O servidor demorou muito para responder{Colors.RESET}")
    except Exception as e:
        print(f"\n{Colors.RED}❌ Erro inesperado: {e}{Colors.RESET}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}⚠️ Operação interrompida pelo usuário{Colors.RESET}")
        sys.exit(0)