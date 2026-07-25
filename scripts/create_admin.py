#!/usr/bin/env python3
"""
Script para criar o primeiro administrador do sistema
"""

import requests
import sys

API_URL = "http://localhost:8000"

def main():
    print("=" * 50)
    print("   CRIAR ADMINISTRADOR")
    print("=" * 50)
    print()
    
    try:
        response = requests.get(f"{API_URL}/auth/criar-admin", timeout=5)
        
        if response.status_code == 200:
            resultado = response.json()
            if "erro" in resultado:
                print(f"⚠️ {resultado['erro']}")
            else:
                print("✅ Administrador criado com sucesso!")
                print(f"   Usuário: {resultado['usuario']}")
                print(f"   Senha: {resultado['senha']}")
                print()
                print("⚠️ Salve estas credenciais em um local seguro!")
        else:
            print(f"❌ Erro: {response.status_code}")
            print(response.text)
            
    except requests.exceptions.ConnectionError:
        print("❌ Não foi possível conectar ao sistema!")
        print("   Certifique-se que o sistema está rodando:")
        print("   docker-compose up -d")
        sys.exit(1)

if __name__ == "__main__":
    main()