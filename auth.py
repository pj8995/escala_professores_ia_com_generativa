"""
Autenticação básica com token.
Protege endpoints contra acesso não autorizado.
"""

import secrets
import os
from functools import wraps
from flask import request, jsonify
from logger import logger

# Token gerado na inicialização
# Em produção, isso deveria vir de uma variável de ambiente
AUTH_TOKEN = os.environ.get('ESCALA_AUTH_TOKEN', secrets.token_urlsafe(32))

def get_auth_token() -> str:
    """Retorna o token de autenticação atual"""
    return AUTH_TOKEN

def set_auth_token(token: str) -> None:
    """Define um novo token de autenticação"""
    global AUTH_TOKEN
    AUTH_TOKEN = token
    logger.info(f"Token de autenticação atualizado")

def verify_token(token: str) -> bool:
    """Verifica se o token é válido"""
    if not token:
        return False
    return token == AUTH_TOKEN

def require_auth(f):
    """
    Decorator para proteger endpoints.
    Valida o token no header Authorization.

    Uso:
        @app.route("/api/protected")
        @require_auth
        def protected_endpoint():
            return jsonify({"data": "protegido"})
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Header: Authorization: Bearer <token>
        auth_header = request.headers.get('Authorization', '')

        if not auth_header.startswith('Bearer '):
            logger.warning(f"Acesso negado: header Authorization inválido")
            return jsonify({"erro": "Token não fornecido"}), 401

        token = auth_header.replace('Bearer ', '', 1)

        if not verify_token(token):
            logger.warning(f"Acesso negado: token inválido")
            return jsonify({"erro": "Token inválido"}), 401

        logger.debug(f"Autenticação bem-sucedida para {request.path}")
        return f(*args, **kwargs)

    return decorated_function

def get_token_header() -> str:
    """Retorna o header de autenticação formatado"""
    return f"Bearer {AUTH_TOKEN}"

# Nota: Para desenvolvimento, autenticação é opcional.
# Para produção no Render, sempre use @require_auth
