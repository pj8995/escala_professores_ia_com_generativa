"""
Sistema de cache em memória para dados CSV.
Melhora performance ao evitar ler arquivo a cada requisição.
"""

import time
from typing import Any, Dict, List, Optional

class CacheManager:
    """Gerenciador de cache com expiração por tempo"""

    def __init__(self, ttl_seconds: int = 30):
        """
        Args:
            ttl_seconds: Tempo de vida do cache em segundos (padrão: 30s)
        """
        self.ttl = ttl_seconds
        self._cache: Dict[str, Dict[str, Any]] = {}

    def get(self, key: str) -> Optional[Any]:
        """
        Obter valor do cache se ainda for válido

        Args:
            key: Chave do cache

        Returns:
            Valor do cache ou None se expirado/não existe
        """
        if key not in self._cache:
            return None

        entry = self._cache[key]
        if time.time() - entry['timestamp'] > self.ttl:
            del self._cache[key]
            return None

        return entry['value']

    def set(self, key: str, value: Any) -> None:
        """
        Salvar valor no cache

        Args:
            key: Chave do cache
            value: Valor a ser armazenado
        """
        self._cache[key] = {
            'value': value,
            'timestamp': time.time()
        }

    def invalidate(self, key: str) -> None:
        """
        Remover entrada do cache

        Args:
            key: Chave a remover
        """
        if key in self._cache:
            del self._cache[key]

    def clear(self) -> None:
        """Limpar todo o cache"""
        self._cache.clear()

    def get_stats(self) -> Dict[str, int]:
        """Retornar estatísticas do cache"""
        return {
            'entries': len(self._cache),
            'ttl': self.ttl
        }


# Instância global do cache
cache = CacheManager(ttl_seconds=30)

# Chaves do cache
CACHE_KEYS = {
    'professores': 'professores',
    'turmas': 'turmas',
    'config': 'config',
    'escala': 'escala',
    'pendencias': 'pendencias',
}
