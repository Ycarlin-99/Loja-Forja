"""Validacao de CPF.

O Mercado Pago costuma exigir a identificacao do pagador em cobrancas no
Brasil, e um CPF digitado errado so aparece la na frente, quando o pagamento
falha. Validar no cadastro evita isso.
"""
import re

from rest_framework import serializers

SO_DIGITOS = re.compile(r'\D')


def limpar_cpf(valor):
    return SO_DIGITOS.sub('', valor or '')


def cpf_valido(digitos):
    """Confere os dois digitos verificadores do CPF."""
    if len(digitos) != 11 or digitos == digitos[0] * 11:
        return False

    for tamanho in (9, 10):
        soma = sum(
            int(digitos[i]) * (tamanho + 1 - i) for i in range(tamanho)
        )
        resto = (soma * 10) % 11
        esperado = 0 if resto == 10 else resto
        if esperado != int(digitos[tamanho]):
            return False
    return True


def validar_cpf(valor):
    """Validador de campo do DRF: devolve o CPF so com digitos."""
    if not valor:
        return ''
    digitos = limpar_cpf(valor)
    if not cpf_valido(digitos):
        raise serializers.ValidationError('CPF inválido. Confira os números digitados.')
    return digitos


def formatar_cpf(digitos):
    """000.000.000-00, para exibir."""
    d = limpar_cpf(digitos)
    if len(d) != 11:
        return digitos or ''
    return f'{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}'
