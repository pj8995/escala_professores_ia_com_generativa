"""
Validação de dados com Pydantic.
Garante que todos os dados recebidos estejam corretos antes de processar.
"""

from pydantic import BaseModel, Field, validator
from typing import List, Optional

class ProfessorInput(BaseModel):
    """Validação para adicionar professor"""
    nome: str = Field(..., min_length=1, max_length=200)
    disciplinas: List[str] = Field(..., min_items=1)
    carga: int = Field(..., ge=1, le=100)
    dias: List[str] = Field(..., min_items=1)

    @validator('nome')
    def nome_strip(cls, v):
        return v.strip()

    @validator('disciplinas', pre=True)
    def disciplinas_strip(cls, v):
        return [d.strip() for d in v if d.strip()]

    class Config:
        schema_extra = {
            "example": {
                "nome": "João Silva",
                "disciplinas": ["Matemática", "Física"],
                "carga": 20,
                "dias": ["Segunda", "Terça", "Quarta"]
            }
        }


class DisciplinaInput(BaseModel):
    """Validação para disciplina em turma"""
    nome: str = Field(..., min_length=1, max_length=200)
    horas: int = Field(..., ge=1, le=100)

    @validator('nome')
    def nome_strip(cls, v):
        return v.strip()


class TurmaInput(BaseModel):
    """Validação para adicionar turma"""
    nome: str = Field(..., min_length=1, max_length=200)
    disciplinas: List[DisciplinaInput] = Field(..., min_items=1)

    @validator('nome')
    def nome_strip(cls, v):
        return v.strip()

    class Config:
        schema_extra = {
            "example": {
                "nome": "6º Ano A",
                "disciplinas": [
                    {"nome": "Matemática", "horas": 5},
                    {"nome": "Português", "horas": 4}
                ]
            }
        }


class ConfigInput(BaseModel):
    """Validação para configuração"""
    dias_ativos: List[str] = Field(..., min_items=1)
    slots_por_dia: int = Field(..., ge=1, le=10)

    class Config:
        schema_extra = {
            "example": {
                "dias_ativos": ["Segunda", "Terça", "Quarta", "Quinta", "Sexta"],
                "slots_por_dia": 5
            }
        }


class EscalaInput(BaseModel):
    """Validação para escala editada"""
    aulas: List[dict] = Field(..., min_items=1)

    class Config:
        schema_extra = {
            "example": {
                "aulas": [
                    {
                        "dia": "Segunda",
                        "slot": 1,
                        "turma_id": 1,
                        "turma_nome": "6º Ano A",
                        "disciplina": "Matemática",
                        "professor_id": 1,
                        "professor_nome": "João"
                    }
                ]
            }
        }


class IARequestInput(BaseModel):
    """Validação para requisição de IA"""
    mensagem: Optional[str] = None
    limpar: Optional[bool] = False
    turma: Optional[str] = None
    disciplina: Optional[str] = None

    class Config:
        schema_extra = {
            "example": {
                "mensagem": "Qual professor tem mais carga?"
            }
        }
