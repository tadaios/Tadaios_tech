import re
import secrets
import requests

def validar_cpf(cpf: str) -> bool:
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

def gerar_token(length: int = 32) -> str:
    return secrets.token_urlsafe(length)

def encurtar_url(url: str) -> str:
    try:
        response = requests.get(f"https://tinyurl.com/api-create.php?url={url}", timeout=5)
        if response.status_code == 200:
            return response.text
    except:
        pass
    return url