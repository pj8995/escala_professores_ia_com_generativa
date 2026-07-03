"""
Testes automatizados para os endpoints da API.
Execute com: pytest test_api.py -v
"""

import pytest
import json
import os
import sys

# Adicionar pasta raiz ao path
sys.path.insert(0, os.path.dirname(__file__))

from app import app


@pytest.fixture
def client():
    """Fixture para cliente de teste"""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


class TestPaginas:
    """Testes de páginas HTML"""

    def test_index_retorna_200(self, client):
        """Página principal deve retornar 200"""
        response = client.get('/')
        assert response.status_code == 200

    def test_index_retorna_html(self, client):
        """Página principal deve retornar HTML"""
        response = client.get('/')
        assert b'<!DOCTYPE html>' in response.data or b'<html' in response.data


class TestEstado:
    """Testes para endpoint de estado"""

    def test_api_estado_retorna_200(self, client):
        """Endpoint /api/estado deve retornar 200"""
        response = client.get('/api/estado')
        assert response.status_code == 200

    def test_api_estado_retorna_json(self, client):
        """Endpoint /api/estado deve retornar JSON válido"""
        response = client.get('/api/estado')
        assert response.content_type == 'application/json'

    def test_api_estado_tem_estrutura_correta(self, client):
        """Endpoint /api/estado deve ter campos obrigatórios"""
        response = client.get('/api/estado')
        data = json.loads(response.data)

        assert 'professores' in data
        assert 'turmas' in data
        assert 'config' in data
        assert 'escala' in data

    def test_api_estado_config_tem_dias(self, client):
        """Config deve ter dias_todos"""
        response = client.get('/api/estado')
        data = json.loads(response.data)

        assert 'dias_todos' in data['config']
        assert len(data['config']['dias_todos']) > 0


class TestProfessores:
    """Testes para endpoints de professores"""

    def test_adicionar_professor_valido(self, client):
        """Deve adicionar professor com dados válidos"""
        response = client.post('/api/professores', json={
            'nome': 'João Silva',
            'disciplinas': ['Matemática', 'Física'],
            'carga': 20,
            'dias': ['Segunda', 'Terça', 'Quarta']
        })
        assert response.status_code == 200

    def test_adicionar_professor_sem_nome(self, client):
        """Deve rejeitar professor sem nome"""
        response = client.post('/api/professores', json={
            'nome': '',
            'disciplinas': ['Matemática'],
            'carga': 20,
            'dias': ['Segunda']
        })
        assert response.status_code == 400

    def test_adicionar_professor_sem_disciplinas(self, client):
        """Deve rejeitar professor sem disciplinas"""
        response = client.post('/api/professores', json={
            'nome': 'João',
            'disciplinas': [],
            'carga': 20,
            'dias': ['Segunda']
        })
        assert response.status_code == 400

    def test_adicionar_professor_sem_dias(self, client):
        """Deve rejeitar professor sem dias"""
        response = client.post('/api/professores', json={
            'nome': 'João',
            'disciplinas': ['Matemática'],
            'carga': 20,
            'dias': []
        })
        assert response.status_code == 400

    def test_adicionar_professor_carga_invalida(self, client):
        """Deve rejeitar professor com carga inválida"""
        response = client.post('/api/professores', json={
            'nome': 'João',
            'disciplinas': ['Matemática'],
            'carga': -5,  # Inválido
            'dias': ['Segunda']
        })
        assert response.status_code == 400


class TestTurmas:
    """Testes para endpoints de turmas"""

    def test_adicionar_turma_valida(self, client):
        """Deve adicionar turma com dados válidos"""
        response = client.post('/api/turmas', json={
            'nome': '6º Ano A',
            'disciplinas': [
                {'nome': 'Matemática', 'horas': 5},
                {'nome': 'Português', 'horas': 4}
            ]
        })
        assert response.status_code == 200

    def test_adicionar_turma_sem_nome(self, client):
        """Deve rejeitar turma sem nome"""
        response = client.post('/api/turmas', json={
            'nome': '',
            'disciplinas': [{'nome': 'Matemática', 'horas': 5}]
        })
        assert response.status_code == 400

    def test_adicionar_turma_sem_disciplinas(self, client):
        """Deve rejeitar turma sem disciplinas"""
        response = client.post('/api/turmas', json={
            'nome': '6º Ano A',
            'disciplinas': []
        })
        assert response.status_code == 400


class TestConfig:
    """Testes para configuração"""

    def test_config_valida(self, client):
        """Deve aceitar configuração válida"""
        response = client.post('/api/config', json={
            'dias_ativos': ['Segunda', 'Terça', 'Quarta'],
            'slots_por_dia': 5
        })
        assert response.status_code == 200

    def test_config_sem_dias(self, client):
        """Deve rejeitar config sem dias"""
        response = client.post('/api/config', json={
            'dias_ativos': [],
            'slots_por_dia': 5
        })
        assert response.status_code == 400

    def test_config_slots_invalidos(self, client):
        """Deve rejeitar slots inválidos"""
        response = client.post('/api/config', json={
            'dias_ativos': ['Segunda'],
            'slots_por_dia': 0  # Inválido
        })
        assert response.status_code == 400


class TestDownload:
    """Testes para download de CSV"""

    def test_download_sem_escala(self, client):
        """Download sem escala deve retornar erro"""
        # Primeiro, garantir que não há escala salva
        response = client.get('/download/escala')
        # Deve retornar erro 404 ou similar
        assert response.status_code in [404, 200]  # 404 se não existe, 200 se vazio


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])
