"""
Funções auxiliares para evitar duplicação de código.
Centraliza lógica comum usada em múltiplos endpoints.
"""

import armazenamento as db
from cache_manager import cache, CACHE_KEYS
from logger import logger

def get_all_data():
    """
    Carrega todos os dados de uma única vez.
    Usa cache para melhor performance.

    Returns:
        dict: Dicionário com professores, turmas, config, escala, pendencias
    """
    logger.debug("Carregando estado completo")

    # Tentar obter do cache
    cached = cache.get(CACHE_KEYS['professores'])
    if cached is not None:
        logger.debug("Estado obtido do cache")
        return {
            'professores': cache.get(CACHE_KEYS['professores']),
            'turmas': cache.get(CACHE_KEYS['turmas']),
            'config': cache.get(CACHE_KEYS['config']),
            'escala': cache.get(CACHE_KEYS['escala']),
            'pendencias': cache.get(CACHE_KEYS['pendencias']),
        }

    # Carregar do disco
    logger.debug("Carregando estado do disco")
    data = {
        'professores': db.carregar_professores(),
        'turmas': db.carregar_turmas(),
        'config': db.carregar_config(),
        'escala': db.carregar_escala(),
        'pendencias': db.carregar_pendencias(),
    }

    # Armazenar no cache
    cache.set(CACHE_KEYS['professores'], data['professores'])
    cache.set(CACHE_KEYS['turmas'], data['turmas'])
    cache.set(CACHE_KEYS['config'], data['config'])
    cache.set(CACHE_KEYS['escala'], data['escala'])
    cache.set(CACHE_KEYS['pendencias'], data['pendencias'])

    return data

def invalidate_cache():
    """Invalida todo o cache após mudança nos dados"""
    logger.debug("Invalidando cache")
    for key in CACHE_KEYS.values():
        cache.invalidate(key)

def get_professores():
    """Obter professores com cache"""
    cached = cache.get(CACHE_KEYS['professores'])
    if cached is not None:
        return cached

    data = db.carregar_professores()
    cache.set(CACHE_KEYS['professores'], data)
    return data

def get_turmas():
    """Obter turmas com cache"""
    cached = cache.get(CACHE_KEYS['turmas'])
    if cached is not None:
        return cached

    data = db.carregar_turmas()
    cache.set(CACHE_KEYS['turmas'], data)
    return data

def get_config():
    """Obter configuração com cache"""
    cached = cache.get(CACHE_KEYS['config'])
    if cached is not None:
        return cached

    data = db.carregar_config()
    cache.set(CACHE_KEYS['config'], data)
    return data

def get_escala():
    """Obter escala com cache"""
    cached = cache.get(CACHE_KEYS['escala'])
    if cached is not None:
        return cached

    data = db.carregar_escala()
    cache.set(CACHE_KEYS['escala'], data)
    return data

def get_pendencias():
    """Obter pendências com cache"""
    cached = cache.get(CACHE_KEYS['pendencias'])
    if cached is not None:
        return cached

    data = db.carregar_pendencias()
    cache.set(CACHE_KEYS['pendencias'], data)
    return data
