"""
Sistema de logging centralizado para a aplicação.
Registra eventos importantes para facilitar debugging em produção.
"""

import logging
import os
from datetime import datetime

# Criar diretório de logs se não existir
LOG_DIR = os.path.join(os.path.dirname(__file__), "logs")
os.makedirs(LOG_DIR, exist_ok=True)

# Configurar logger
LOG_FILE = os.path.join(LOG_DIR, f"escala_{datetime.now().strftime('%Y%m%d')}.log")

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()  # Também print no console
    ]
)

logger = logging.getLogger("escala_ia")

def log_request(method, endpoint, data=None):
    """Log de requisições HTTP"""
    logger.info(f"{method} {endpoint}")
    if data:
        logger.debug(f"  Dados: {data}")

def log_success(action, details=""):
    """Log de sucesso"""
    logger.info(f"✓ {action}" + (f" - {details}" if details else ""))

def log_error(action, error, details=""):
    """Log de erro"""
    logger.error(f"✗ {action}: {error}" + (f" - {details}" if details else ""), exc_info=True)

def log_warning(action, details=""):
    """Log de aviso"""
    logger.warning(f"⚠ {action}" + (f" - {details}" if details else ""))
