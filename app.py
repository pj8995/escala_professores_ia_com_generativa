"""
Backend Flask: interliga a tela (HTML/JS) ao motor de alocação em Python
e à persistência em CSV.

Rodar com:  python3 app.py
Acessar em: http://localhost:5000
"""

from flask import Flask, jsonify, request, render_template, send_file

import armazenamento as db
from motor.alocador import gerar_escala
from motor.regras import validar_escala_completa
from motor import ia

app = Flask(__name__)

DIAS_TODOS = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado"]

# Histórico de chat em memória (por sessão simples — reinicia com o servidor)
_chat_historico = []


# ------------------------------------------------------------------
# Página principal
# ------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


# ------------------------------------------------------------------
# Estado completo (carregado quando a tela abre)
# ------------------------------------------------------------------

@app.route("/api/estado")
def api_estado():
    professores = db.carregar_professores()
    turmas = db.carregar_turmas()
    config = db.carregar_config()
    aulas = db.carregar_escala()
    pendencias = db.carregar_pendencias()
    return jsonify({
        "professores": professores,
        "turmas": turmas,
        "config": {**config, "dias_todos": DIAS_TODOS},
        "escala": {"aulas": aulas, "pendencias": pendencias},
    })


# ------------------------------------------------------------------
# Professores
# ------------------------------------------------------------------

@app.route("/api/professores", methods=["POST"])
def api_add_professor():
    dados = request.get_json()
    professores = db.carregar_professores()
    turmas = db.carregar_turmas()
    novo_id = db.proximo_id(professores, turmas)

    professor = {
        "id": novo_id,
        "nome": dados["nome"].strip(),
        "disciplinas": [d.strip() for d in dados["disciplinas"] if d.strip()],
        "carga": int(dados["carga"]),
        "dias": dados["dias"],
    }
    if not professor["nome"] or not professor["disciplinas"] or not professor["dias"]:
        return jsonify({"erro": "Dados incompletos."}), 400

    professores.append(professor)
    db.salvar_professores(professores)
    return jsonify(professores)


@app.route("/api/professores/<int:prof_id>", methods=["DELETE"])
def api_del_professor(prof_id):
    professores = [p for p in db.carregar_professores() if p["id"] != prof_id]
    db.salvar_professores(professores)
    return jsonify(professores)


# ------------------------------------------------------------------
# Turmas
# ------------------------------------------------------------------

@app.route("/api/turmas", methods=["POST"])
def api_add_turma():
    dados = request.get_json()
    professores = db.carregar_professores()
    turmas = db.carregar_turmas()
    novo_id = db.proximo_id(professores, turmas)

    disciplinas = [{"nome": d["nome"].strip(), "horas": int(d["horas"])}
                    for d in dados["disciplinas"] if d["nome"].strip() and int(d["horas"]) > 0]

    turma = {"id": novo_id, "nome": dados["nome"].strip(), "disciplinas": disciplinas}
    if not turma["nome"] or not disciplinas:
        return jsonify({"erro": "Dados incompletos."}), 400

    turmas.append(turma)
    db.salvar_turmas(turmas)
    return jsonify(turmas)


@app.route("/api/turmas/<int:turma_id>", methods=["DELETE"])
def api_del_turma(turma_id):
    turmas = [t for t in db.carregar_turmas() if t["id"] != turma_id]
    db.salvar_turmas(turmas)
    return jsonify(turmas)


# ------------------------------------------------------------------
# Configuração (dias letivos / aulas por dia)
# ------------------------------------------------------------------

@app.route("/api/config", methods=["POST"])
def api_config():
    dados = request.get_json()
    dias_ativos = [d for d in dados["dias_ativos"] if d in DIAS_TODOS]
    slots_por_dia = max(1, int(dados["slots_por_dia"]))
    if not dias_ativos:
        return jsonify({"erro": "Selecione ao menos um dia."}), 400
    db.salvar_config(dias_ativos, slots_por_dia)
    return jsonify({"dias_ativos": dias_ativos, "slots_por_dia": slots_por_dia,
                     "dias_todos": DIAS_TODOS})


# ------------------------------------------------------------------
# Geração automática da escala (algoritmo)
# ------------------------------------------------------------------

@app.route("/api/gerar", methods=["POST"])
def api_gerar():
    professores = db.carregar_professores()
    turmas = db.carregar_turmas()
    config = db.carregar_config()

    if not professores or not turmas:
        return jsonify({"erro": "Cadastre ao menos um professor e uma turma."}), 400

    aulas, pendencias = gerar_escala(professores, turmas,
                                      config["dias_ativos"], config["slots_por_dia"])
    db.salvar_escala(aulas)
    db.salvar_pendencias(pendencias)
    return jsonify({"aulas": aulas, "pendencias": pendencias})


# ------------------------------------------------------------------
# Edição manual da escala
# ------------------------------------------------------------------

@app.route("/api/escala", methods=["POST"])
def api_salvar_escala():
    """Sobrescreve a escala com uma versão editada manualmente na tela.
    Valida e retorna avisos, mas salva mesmo assim (o usuário decide)."""
    dados = request.get_json()
    aulas = dados.get("aulas", [])

    if not aulas:
        return jsonify({"erro": "Nenhuma aula para salvar."}), 400

    professores = db.carregar_professores()
    professores_por_id = {p["id"]: p for p in professores}

    avisos = validar_escala_completa(aulas, professores_por_id)

    db.salvar_escala(aulas)
    db.salvar_pendencias([])  # edição manual: zera pendências automáticas

    return jsonify({
        "salvo": True,
        "avisos": avisos,
        "aulas": aulas,
        "pendencias": []
    })


@app.route("/download/escala")
def download_escala():
    """Download da escala em CSV com encoding UTF-8 correto."""
    import io

    if not __import__("os").path.exists(db.ARQ_ESCALA):
        return jsonify({"erro": "Nenhuma escala salva ainda."}), 404

    # Ler o arquivo e reescrever com BOM para Excel reconhecer UTF-8
    aulas = db.carregar_escala()

    # Criar string CSV em memória
    output = io.StringIO()
    # Adicionar BOM para Excel (especialmente importante no Windows)
    output.write('﻿')  # UTF-8 BOM

    import csv
    writer = csv.writer(output)
    writer.writerow(["dia", "slot", "turma_id", "turma_nome", "disciplina",
                     "professor_id", "professor_nome"])
    for a in aulas:
        writer.writerow([a["dia"], a["slot"], a["turma_id"], a["turma_nome"],
                         a["disciplina"], a["professor_id"], a["professor_nome"]])

    # Converter para bytes com UTF-8
    csv_string = output.getvalue()
    bytes_output = io.BytesIO(csv_string.encode('utf-8'))
    bytes_output.seek(0)

    return send_file(
        bytes_output,
        as_attachment=True,
        download_name="escala.csv",
        mimetype="text/csv; charset=utf-8"
    )


# ------------------------------------------------------------------
# IA GENERATIVA — novos endpoints
# ------------------------------------------------------------------

def _carregar_estado():
    """Carrega todos os dados necessários para os endpoints de IA."""
    return (
        db.carregar_professores(),
        db.carregar_turmas(),
        db.carregar_escala(),
        db.carregar_pendencias(),
        db.carregar_config(),
    )


@app.route("/api/ia/analisar", methods=["POST"])
def api_ia_analisar():
    """Analisa a escala atual e retorna diagnóstico com sugestões."""
    professores, turmas, escala, pendencias, config = _carregar_estado()
    resposta = ia.analisar_escala(professores, turmas, escala, pendencias, config)
    return jsonify({"resposta": resposta})


@app.route("/api/ia/pendencias", methods=["POST"])
def api_ia_pendencias():
    """Explica em linguagem natural as pendências e como resolvê-las."""
    professores, turmas, escala, pendencias, config = _carregar_estado()
    resposta = ia.explicar_pendencias(professores, turmas, pendencias, config)
    return jsonify({"resposta": resposta})


@app.route("/api/ia/sugerir-professor", methods=["POST"])
def api_ia_sugerir_professor():
    """Sugere o perfil de professor para resolver uma pendência específica."""
    dados = request.get_json()
    turma_nome = dados.get("turma", "")
    disciplina = dados.get("disciplina", "")
    professores, _, _, _, config = _carregar_estado()
    resposta = ia.sugerir_professor(turma_nome, disciplina, professores, config)
    return jsonify({"resposta": resposta})


@app.route("/api/ia/relatorio", methods=["POST"])
def api_ia_relatorio():
    """Gera relatório executivo completo da escala."""
    professores, turmas, escala, pendencias, config = _carregar_estado()
    resposta = ia.gerar_relatorio(professores, turmas, escala, pendencias, config)
    return jsonify({"resposta": resposta})


@app.route("/api/ia/chat", methods=["POST"])
def api_ia_chat():
    """Chat livre com IA sobre a escala. Mantém histórico da sessão."""
    global _chat_historico
    dados = request.get_json()
    pergunta = dados.get("mensagem", "").strip()
    if dados.get("limpar"):
        _chat_historico = []
        return jsonify({"resposta": "Conversa reiniciada.", "historico": []})
    if not pergunta:
        return jsonify({"erro": "Mensagem vazia."}), 400

    professores, turmas, escala, pendencias, config = _carregar_estado()
    resposta = ia.chat_escala(pergunta, _chat_historico, professores, turmas, escala, pendencias, config)

    # Atualiza histórico (sem o contexto para não sobrecarregar)
    _chat_historico.append({"role": "user", "content": pergunta})
    _chat_historico.append({"role": "assistant", "content": resposta})

    # Mantém no máximo 20 turnos (40 mensagens)
    if len(_chat_historico) > 40:
        _chat_historico = _chat_historico[-40:]

    return jsonify({"resposta": resposta})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
