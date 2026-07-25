#!/usr/bin/env python3
"""
Script interativo para criar candidatos com validação de dados
"""

import sys
import subprocess
import os

def main():
    print("=" * 60)
    print("   🗳️  SISTEMA DE CRIAÇÃO DE CANDIDATOS")
    print("=" * 60)
    print()
    
    # Verificar se o backend está rodando
    import requests
    try:
        response = requests.get("http://localhost:8000/health", timeout=3)
        if response.status_code != 200:
            print("❌ Backend não está respondendo corretamente!")
            print("   Execute 'docker-compose up -d' primeiro")
            sys.exit(1)
    except requests.exceptions.ConnectionError:
        print("❌ Não foi possível conectar ao backend!")
        print("   Verifique se o sistema está rodando: docker-compose ps")
        print("\n   Opções:")
        print("   1. Execute 'docker-compose up -d' para iniciar")
        print("   2. Verifique se a porta 8000 está disponível")
        sys.exit(1)
    
    print("✅ Sistema detectado! Iniciando criação...\n")
    
    # Executar o script de criação interativo
    script_path = os.path.join(os.path.dirname(__file__), "generate_links.py")
    
    try:
        subprocess.run([sys.executable, script_path], check=True)
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Erro ao executar criação: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n⚠️  Operação cancelada pelo usuário")
        sys.exit(0)

if __name__ == "__main__":
    main()