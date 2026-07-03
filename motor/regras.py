"""
Regras/restrições do problema de alocação.
Cada função valida UMA regra unitária (abordagem bottom-up).
Trabalha com dicionários simples (mesmo formato trafegado pela API/CSV).
"""


def professor_apto(professor: dict, disciplina: str) -> bool:
    return disciplina in professor["disciplinas"]


def professor_disponivel_no_dia(professor: dict, dia: str) -> bool:
    return dia in professor["dias"]


def sem_conflito_professor(professor_id, dia, slot, aulas: list) -> bool:
    return not any(a["professor_id"] == professor_id and a["dia"] == dia and a["slot"] == slot
                   for a in aulas)


def sem_conflito_turma(turma_id, dia, slot, aulas: list) -> bool:
    return not any(a["turma_id"] == turma_id and a["dia"] == dia and a["slot"] == slot
                   for a in aulas)


def dentro_carga_horaria_max(professor: dict, aulas: list) -> bool:
    total = sum(1 for a in aulas if a["professor_id"] == professor["id"])
    return total < professor["carga"]


def validar_alocacao(professor: dict, turma_id, disciplina, dia, slot, aulas: list) -> bool:
    return (
        professor_apto(professor, disciplina)
        and professor_disponivel_no_dia(professor, dia)
        and sem_conflito_professor(professor["id"], dia, slot, aulas)
        and sem_conflito_turma(turma_id, dia, slot, aulas)
        and dentro_carga_horaria_max(professor, aulas)
    )


def validar_escala_completa(aulas: list, professores_por_id: dict) -> list:
    """Confere uma escala (gerada ou editada manualmente) e retorna uma
    lista de mensagens de violação, se houver. Usada para AVISAR o
    usuário ao salvar uma edição manual, sem necessariamente bloquear."""
    erros = []

    vistos_prof = {}
    vistos_turma = {}
    carga_usada = {}

    for a in aulas:
        chave_prof = (a["professor_id"], a["dia"], a["slot"])
        if chave_prof in vistos_prof:
            erros.append(f"Conflito: professor {a['professor_nome']} tem duas aulas em "
                         f"{a['dia']} (aula {a['slot']}).")
        vistos_prof[chave_prof] = True

        chave_turma = (a["turma_id"], a["dia"], a["slot"])
        if chave_turma in vistos_turma:
            erros.append(f"Conflito: turma {a['turma_nome']} tem duas aulas em "
                         f"{a['dia']} (aula {a['slot']}).")
        vistos_turma[chave_turma] = True

        carga_usada[a["professor_id"]] = carga_usada.get(a["professor_id"], 0) + 1

        prof = professores_por_id.get(a["professor_id"])
        if prof and a["disciplina"] not in prof["disciplinas"]:
            erros.append(f"{a['professor_nome']} não está habilitado para lecionar "
                         f"{a['disciplina']} (turma {a['turma_nome']}).")
        if prof and a["dia"] not in prof["dias"]:
            erros.append(f"{a['professor_nome']} foi alocado em {a['dia']}, mas não está "
                         f"disponível nesse dia.")

    for prof_id, total in carga_usada.items():
        prof = professores_por_id.get(prof_id)
        if prof and total > prof["carga"]:
            erros.append(f"{prof['nome']} excede a carga horária máxima "
                         f"({total} > {prof['carga']}).")

    return erros
