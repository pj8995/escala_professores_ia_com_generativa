"""
Motor de Geração de Escala (backtracking).
Ponto de junção Top-Down (módulo previsto na arquitetura) e
Bottom-Up (composição das regras unitárias + dados elementares).
"""

from .regras import validar_alocacao


def gerar_escala(professores: list, turmas: list, dias_ativos: list,
                  slots_por_dia: int, limite_tentativas: int = 150000):
    """Retorna (aulas, pendencias).

    aulas: lista de dicts {dia, slot, turma_id, turma_nome, disciplina,
                            professor_id, professor_nome}
    pendencias: lista de dicts {turma, disciplina, motivo}
    """
    unidades = []
    for turma in turmas:
        for disc in turma["disciplinas"]:
            for _ in range(disc["horas"]):
                unidades.append((turma, disc["nome"]))

    aulas = []
    pendencias = []
    tentativas = {"n": 0}

    def candidatos_para(disciplina):
        return [p for p in professores if disciplina in p["disciplinas"]]

    def backtrack(indice):
        if indice >= len(unidades):
            return True
        if tentativas["n"] > limite_tentativas:
            return False
        tentativas["n"] += 1

        turma, disciplina = unidades[indice]
        for professor in candidatos_para(disciplina):
            for dia in dias_ativos:
                for slot in range(1, slots_por_dia + 1):
                    if validar_alocacao(professor, turma["id"], disciplina, dia, slot, aulas):
                        aula = {
                            "dia": dia, "slot": slot,
                            "turma_id": turma["id"], "turma_nome": turma["nome"],
                            "disciplina": disciplina,
                            "professor_id": professor["id"], "professor_nome": professor["nome"],
                        }
                        aulas.append(aula)
                        if backtrack(indice + 1):
                            return True
                        aulas.pop()

        pendencias.append({
            "turma": turma["nome"], "disciplina": disciplina,
            "motivo": "Sem combinação válida de professor/horário disponível",
        })
        return backtrack(indice + 1)

    backtrack(0)
    return aulas, pendencias
