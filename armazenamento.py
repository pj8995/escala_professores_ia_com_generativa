"""
Camada de persistência em CSV.

Cada cadastro/recurso tem seu próprio arquivo CSV dentro de /dados:
  - professores.csv
  - turmas.csv
  - config.csv
  - escala.csv
  - pendencias.csv

Esta é a "fonte da verdade" do sistema: tanto a tela quanto o motor de
alocação leem e gravam por aqui, garantindo que tela e Python fiquem
sempre sincronizados.
"""

import csv
import os

PASTA_DADOS = os.path.join(os.path.dirname(__file__), "dados")

ARQ_PROFESSORES = os.path.join(PASTA_DADOS, "professores.csv")
ARQ_TURMAS = os.path.join(PASTA_DADOS, "turmas.csv")
ARQ_CONFIG = os.path.join(PASTA_DADOS, "config.csv")
ARQ_ESCALA = os.path.join(PASTA_DADOS, "escala.csv")
ARQ_PENDENCIAS = os.path.join(PASTA_DADOS, "pendencias.csv")

SEP_LISTA = ";"


def _garantir_pasta():
    os.makedirs(PASTA_DADOS, exist_ok=True)


# ------------------------- PROFESSORES -------------------------

def carregar_professores() -> list:
    if not os.path.exists(ARQ_PROFESSORES):
        return []
    with open(ARQ_PROFESSORES, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        professores = []
        for row in reader:
            professores.append({
                "id": int(row["id"]),
                "nome": row["nome"],
                "disciplinas": [d for d in row["disciplinas"].split(SEP_LISTA) if d],
                "carga": int(row["carga"]),
                "dias": [d for d in row["dias"].split(SEP_LISTA) if d],
            })
        return professores


def salvar_professores(professores: list):
    _garantir_pasta()
    with open(ARQ_PROFESSORES, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "nome", "disciplinas", "carga", "dias"])
        for p in professores:
            writer.writerow([
                p["id"], p["nome"],
                SEP_LISTA.join(p["disciplinas"]),
                p["carga"],
                SEP_LISTA.join(p["dias"]),
            ])


# ------------------------- TURMAS -------------------------

def carregar_turmas() -> list:
    if not os.path.exists(ARQ_TURMAS):
        return []
    with open(ARQ_TURMAS, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        turmas = []
        for row in reader:
            disciplinas = []
            if row["disciplinas"]:
                for par in row["disciplinas"].split(SEP_LISTA):
                    nome, horas = par.split(":")
                    disciplinas.append({"nome": nome, "horas": int(horas)})
            turmas.append({"id": int(row["id"]), "nome": row["nome"], "disciplinas": disciplinas})
        return turmas


def salvar_turmas(turmas: list):
    _garantir_pasta()
    with open(ARQ_TURMAS, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "nome", "disciplinas"])
        for t in turmas:
            disc_str = SEP_LISTA.join(f"{d['nome']}:{d['horas']}" for d in t["disciplinas"])
            writer.writerow([t["id"], t["nome"], disc_str])


# ------------------------- CONFIG -------------------------

DIAS_PADRAO = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta"]

def carregar_config() -> dict:
    if not os.path.exists(ARQ_CONFIG):
        return {"dias_ativos": DIAS_PADRAO, "slots_por_dia": 5}
    with open(ARQ_CONFIG, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        row = next(reader, None)
        if not row:
            return {"dias_ativos": DIAS_PADRAO, "slots_por_dia": 5}
        return {
            "dias_ativos": [d for d in row["dias_ativos"].split(SEP_LISTA) if d],
            "slots_por_dia": int(row["slots_por_dia"]),
        }


def salvar_config(dias_ativos: list, slots_por_dia: int):
    _garantir_pasta()
    with open(ARQ_CONFIG, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["dias_ativos", "slots_por_dia"])
        writer.writerow([SEP_LISTA.join(dias_ativos), slots_por_dia])


# ------------------------- ESCALA -------------------------

def carregar_escala() -> list:
    if not os.path.exists(ARQ_ESCALA):
        return []
    with open(ARQ_ESCALA, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        aulas = []
        for row in reader:
            aulas.append({
                "dia": row["dia"], "slot": int(row["slot"]),
                "turma_id": int(row["turma_id"]), "turma_nome": row["turma_nome"],
                "disciplina": row["disciplina"],
                "professor_id": int(row["professor_id"]), "professor_nome": row["professor_nome"],
            })
        return aulas


def salvar_escala(aulas: list):
    _garantir_pasta()
    with open(ARQ_ESCALA, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["dia", "slot", "turma_id", "turma_nome", "disciplina",
                          "professor_id", "professor_nome"])
        for a in aulas:
            writer.writerow([a["dia"], a["slot"], a["turma_id"], a["turma_nome"],
                              a["disciplina"], a["professor_id"], a["professor_nome"]])


def carregar_pendencias() -> list:
    if not os.path.exists(ARQ_PENDENCIAS):
        return []
    with open(ARQ_PENDENCIAS, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return [{"turma": row["turma"], "disciplina": row["disciplina"], "motivo": row["motivo"]}
                for row in reader]


def salvar_pendencias(pendencias: list):
    _garantir_pasta()
    with open(ARQ_PENDENCIAS, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["turma", "disciplina", "motivo"])
        for p in pendencias:
            writer.writerow([p["turma"], p["disciplina"], p["motivo"]])


# ------------------------- PRÓXIMO ID -------------------------

def proximo_id(professores: list, turmas: list) -> int:
    ids = [p["id"] for p in professores] + [t["id"] for t in turmas]
    return (max(ids) + 1) if ids else 1
