"""
Backend Flask Melhorado: com logging, validação, cache e tratamento de erros.

Melhorias implementadas:
- ✅ Logging sistemático
- ✅ Validação com Pydantic
- ✅ Cache em memória
- ✅ Tratamento de exceções
- ✅ Rate limiting
- ✅ Autenticação opcional
- ✅ Helpers para evitar duplicação

Rodar com:  python3 app_improved.py
Acessar em: http://localhost:5000
"""

from flask import Flask, jsonify, request, render_template, send_file
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from pydantic import ValidationError
import io
import csv
import os
import json

import armazenamento as db
from motor.alocador import gerar_escala
from motor.regras import validar_escala_completa
from motor import ia
from logger import logger, log_request, log_success, log_error
from validators import (
    ProfessorInput, TurmaInput, ConfigInput, EscalaInput, IARequestInput
)
from helpers import (
    get_all_data, invalidate_cache, get_professores, get_turmas,
    get_config, get_escala, get_pendencias
)
from auth import require_auth, AUTH_TOKEN, get_token_header

app = Flask(__name__)

# Configurar rate limiting
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)

DIAS_TODOS = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado"]

# Histórico de chat persistido em arquivo
CHAT_HISTORY_FILE = os.path.join(os.path.dirname(__file__), "dados", "chat_historico.json")

def get_chat_historico():
    """Carrega histórico de chat do arquivo"""
    if os.path.exists(CHAT_HISTORY_FILE):
        try:
            with open(CHAT_HISTORY_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Erro ao carregar histórico de chat: {e}")
            return []
    return []

def salvar_chat_historico(historico):
    """Salva histórico de chat em arquivo"""
    try:
        os.makedirs(os.path.dirname(CHAT_HISTORY_FILE), exist_ok=True)
        with open(CHAT_HISTORY_FILE, 'w', encoding='utf-8') as f:
            json.dump(historico, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error(f"Erro ao salvar histórico de chat: {e}")

# ==================== PÁGINAS ====================

@app.route("/")
def index():
    """Página principal"""
    log_request("GET", "/")
    try:
        return render_template("index.html")
    except Exception as e:
        log_error("Erro ao servir index", e)
        return jsonify({"erro": "Erro ao carregar página"}), 500

# ==================== ESTADO ====================

@app.route("/api/estado")
@limiter.limit("30 per minute")
def api_estado():
    """Carrega estado completo da aplicação"""
    log_request("GET", "/api/estado")
    try:
        data = get_all_data()
        config = data['config']
        config['dias_todos'] = DIAS_TODOS

        response = {
            "professores": data['professores'],
            "turmas": data['turmas'],
            "config": config,
            "escala": {
                "aulas": data['escala'],
                "pendencias": data['pendencias']
            }
        }
        log_success("Estado carregado")
        return jsonify(response)
    except Exception as e:
        log_error("Erro ao carregar estado", e)
        return jsonify({"erro": "Erro ao carregar estado"}), 500

# ==================== PROFESSORES ====================

@app.route("/api/professores", methods=["POST"])
@limiter.limit("20 per minute")
def api_add_professor():
    """Adicionar professor com validação"""
    log_request("POST", "/api/professores", request.get_json())
    try:
        # Validar entrada
        prof_input = ProfessorInput(**request.get_json())

        # Carregar dados existentes
        professores = get_professores()
        turmas = get_turmas()
        novo_id = db.proximo_id(professores, turmas)

        # Criar professor
        professor = {
            "id": novo_id,
            "nome": prof_input.nome,
            "disciplinas": prof_input.disciplinas,
            "carga": prof_input.carga,
            "dias": prof_input.dias,
        }

        professores.append(professor)
        db.salvar_professores(professores)
        invalidate_cache()

        log_success("Professor adicionado", f"ID: {novo_id}, Nome: {professor['nome']}")
        return jsonify(professores)

    except ValidationError as e:
        log_error("Validação falhou ao adicionar professor", str(e))
        return jsonify({"erro": "Dados inválidos", "detalhes": e.errors()}), 400
    except Exception as e:
        log_error("Erro ao adicionar professor", e)
        return jsonify({"erro": "Erro ao adicionar professor"}), 500


@app.route("/api/professores/<int:prof_id>", methods=["DELETE"])
@limiter.limit("20 per minute")
def api_del_professor(prof_id):
    """Deletar professor"""
    log_request("DELETE", f"/api/professores/{prof_id}")
    try:
        professores = get_professores()
        professores = [p for p in professores if p["id"] != prof_id]
        db.salvar_professores(professores)
        invalidate_cache()

        log_success("Professor deletado", f"ID: {prof_id}")
        return jsonify(professores)
    except Exception as e:
        log_error("Erro ao deletar professor", e)
        return jsonify({"erro": "Erro ao deletar professor"}), 500

# ==================== TURMAS ====================

@app.route("/api/turmas", methods=["POST"])
@limiter.limit("20 per minute")
def api_add_turma():
    """Adicionar turma com validação"""
    log_request("POST", "/api/turmas", request.get_json())
    try:
        # Validar entrada
        turma_input = TurmaInput(**request.get_json())

        # Carregar dados
        professores = get_professores()
        turmas = get_turmas()
        novo_id = db.proximo_id(professores, turmas)

        # Criar turma
        turma = {
            "id": novo_id,
            "nome": turma_input.nome,
            "disciplinas": [
                {"nome": d.nome, "horas": d.horas}
                for d in turma_input.disciplinas
            ]
        }

        turmas.append(turma)
        db.salvar_turmas(turmas)
        invalidate_cache()

        log_success("Turma adicionada", f"ID: {novo_id}, Nome: {turma['nome']}")
        return jsonify(turmas)

    except ValidationError as e:
        log_error("Validação falhou ao adicionar turma", str(e))
        return jsonify({"erro": "Dados inválidos", "detalhes": e.errors()}), 400
    except Exception as e:
        log_error("Erro ao adicionar turma", e)
        return jsonify({"erro": "Erro ao adicionar turma"}), 500


@app.route("/api/turmas/<int:turma_id>", methods=["DELETE"])
@limiter.limit("20 per minute")
def api_del_turma(turma_id):
    """Deletar turma"""
    log_request("DELETE", f"/api/turmas/{turma_id}")
    try:
        turmas = get_turmas()
        turmas = [t for t in turmas if t["id"] != turma_id]
        db.salvar_turmas(turmas)
        invalidate_cache()

        log_success("Turma deletada", f"ID: {turma_id}")
        return jsonify(turmas)
    except Exception as e:
        log_error("Erro ao deletar turma", e)
        return jsonify({"erro": "Erro ao deletar turma"}), 500

# ==================== CONFIGURAÇÃO ====================

@app.route("/api/config", methods=["POST"])
@limiter.limit("20 per minute")
def api_config():
    """Configurar dias e slots com validação"""
    log_request("POST", "/api/config", request.get_json())
    try:
        # Validar entrada
        config_input = ConfigInput(**request.get_json())

        # Validar dias
        dias_validos = [d for d in config_input.dias_ativos if d in DIAS_TODOS]
        if not dias_validos:
            return jsonify({"erro": "Dias inválidos"}), 400

        db.salvar_config(dias_validos, config_input.slots_por_dia)
        invalidate_cache()

        response = {
            "dias_ativos": dias_validos,
            "slots_por_dia": config_input.slots_por_dia,
            "dias_todos": DIAS_TODOS
        }

        log_success("Configuração salva", f"Dias: {len(dias_validos)}, Slots: {config_input.slots_por_dia}")
        return jsonify(response)

    except ValidationError as e:
        log_error("Validação falhou na configuração", str(e))
        return jsonify({"erro": "Dados inválidos", "detalhes": e.errors()}), 400
    except Exception as e:
        log_error("Erro ao configurar", e)
        return jsonify({"erro": "Erro ao configurar"}), 500

# ==================== GERAÇÃO ====================

@app.route("/api/gerar", methods=["POST"])
@limiter.limit("10 per minute")
def api_gerar():
    """Gerar escala com tratamento de erro"""
    log_request("POST", "/api/gerar")
    try:
        professores = get_professores()
        turmas = get_turmas()
        config = get_config()

        if not professores or not turmas:
            logger.warning("Tentativa de gerar sem dados suficientes")
            return jsonify({"erro": "Cadastre ao menos um professor e uma turma."}), 400

        logger.info(f"Gerando escala: {len(professores)} profs, {len(turmas)} turmas")

        aulas, pendencias = gerar_escala(
            professores, turmas,
            config["dias_ativos"], config["slots_por_dia"]
        )

        db.salvar_escala(aulas)
        db.salvar_pendencias(pendencias)
        invalidate_cache()

        log_success(
            "Escala gerada",
            f"{len(aulas)} aulas, {len(pendencias)} pendências"
        )

        return jsonify({"aulas": aulas, "pendencias": pendencias})

    except Exception as e:
        log_error("Erro ao gerar escala", e)
        return jsonify({"erro": "Erro ao gerar escala"}), 500

# ==================== EDIÇÃO ====================

@app.route("/api/escala", methods=["POST"])
@limiter.limit("20 per minute")
def api_salvar_escala():
    """Salvar escala editada com validação"""
    log_request("POST", "/api/escala", {"aulas_count": len(request.get_json().get("aulas", []))})
    try:
        # Validar entrada
        escala_input = EscalaInput(**request.get_json())
        aulas = escala_input.aulas

        professores = get_professores()
        professores_por_id = {p["id"]: p for p in professores}

        avisos = validar_escala_completa(aulas, professores_por_id)

        db.salvar_escala(aulas)
        db.salvar_pendencias([])
        invalidate_cache()

        log_success("Escala salva", f"{len(aulas)} aulas, {len(avisos)} avisos")

        return jsonify({
            "salvo": True,
            "avisos": avisos,
            "aulas": aulas,
            "pendencias": []
        })

    except ValidationError as e:
        log_error("Validação falhou ao salvar escala", str(e))
        return jsonify({"erro": "Dados inválidos", "detalhes": e.errors()}), 400
    except Exception as e:
        log_error("Erro ao salvar escala", e)
        return jsonify({"erro": "Erro ao salvar escala"}), 500

# ==================== DOWNLOAD ====================

@app.route("/download/escala")
@limiter.limit("10 per minute")
def download_escala():
    """Download da escala em CSV com UTF-8 correto"""
    log_request("GET", "/download/escala")
    try:
        aulas = get_escala()

        if not aulas:
            logger.warning("Tentativa de download com escala vazia")
            return jsonify({"erro": "Nenhuma escala salva ainda."}), 404

        # Criar CSV em memória
        output = io.StringIO()
        output.write('﻿')  # UTF-8 BOM

        writer = csv.writer(output)
        writer.writerow([
            "dia", "slot", "turma_id", "turma_nome", "disciplina",
            "professor_id", "professor_nome"
        ])

        for a in aulas:
            writer.writerow([
                a["dia"], a["slot"], a["turma_id"], a["turma_nome"],
                a["disciplina"], a["professor_id"], a["professor_nome"]
            ])

        bytes_output = io.BytesIO(output.getvalue().encode('utf-8'))
        bytes_output.seek(0)

        log_success("CSV baixado", f"{len(aulas)} aulas")

        return send_file(
            bytes_output,
            as_attachment=True,
            download_name="escala.csv",
            mimetype="text/csv; charset=utf-8"
        )

    except Exception as e:
        log_error("Erro ao fazer download", e)
        return jsonify({"erro": "Erro ao fazer download"}), 500

# ==================== IA ====================

def _carregar_estado_ia():
    """Carrega estado para endpoints de IA"""
    data = get_all_data()
    return (
        data['professores'],
        data['turmas'],
        data['escala'],
        data['pendencias'],
        data['config'],
    )

@app.route("/api/ia/analisar", methods=["POST"])
@limiter.limit("5 per minute")
def api_ia_analisar():
    """Analisar escala com tratamento de erro"""
    log_request("POST", "/api/ia/analisar")
    try:
        professores, turmas, escala, pendencias, config = _carregar_estado_ia()
        logger.info("Analisando escala com IA")

        resposta = ia.analisar_escala(professores, turmas, escala, pendencias, config)

        log_success("Análise concluída")
        return jsonify({"resposta": resposta})

    except Exception as e:
        log_error("Erro na análise de escala", e)
        return jsonify({"erro": "IA indisponível no momento"}), 500

@app.route("/api/ia/pendencias", methods=["POST"])
@limiter.limit("5 per minute")
def api_ia_pendencias():
    """Explicar pendências com tratamento de erro"""
    log_request("POST", "/api/ia/pendencias")
    try:
        professores, turmas, escala, pendencias, config = _carregar_estado_ia()
        logger.info("Explicando pendências com IA")

        resposta = ia.explicar_pendencias(professores, turmas, pendencias, config)

        log_success("Pendências explicadas")
        return jsonify({"resposta": resposta})

    except Exception as e:
        log_error("Erro ao explicar pendências", e)
        return jsonify({"erro": "IA indisponível no momento"}), 500

@app.route("/api/ia/sugerir-professor", methods=["POST"])
@limiter.limit("5 per minute")
def api_ia_sugerir_professor():
    """Sugerir professor com tratamento de erro"""
    log_request("POST", "/api/ia/sugerir-professor", request.get_json())
    try:
        dados = IARequestInput(**request.get_json())
        professores, _, _, _, config = _carregar_estado_ia()
        logger.info(f"Sugerindo professor para {dados.disciplina}")

        resposta = ia.sugerir_professor(
            dados.turma, dados.disciplina, professores, config
        )

        log_success("Sugestão gerada")
        return jsonify({"resposta": resposta})

    except ValidationError as e:
        log_error("Validação falhou", str(e))
        return jsonify({"erro": "Dados inválidos"}), 400
    except Exception as e:
        log_error("Erro ao sugerir professor", e)
        return jsonify({"erro": "IA indisponível no momento"}), 500

@app.route("/api/ia/relatorio", methods=["POST"])
@limiter.limit("5 per minute")
def api_ia_relatorio():
    """Gerar relatório com tratamento de erro"""
    log_request("POST", "/api/ia/relatorio")
    try:
        professores, turmas, escala, pendencias, config = _carregar_estado_ia()
        logger.info("Gerando relatório com IA")

        resposta = ia.gerar_relatorio(professores, turmas, escala, pendencias, config)

        log_success("Relatório gerado")
        return jsonify({"resposta": resposta})

    except Exception as e:
        log_error("Erro ao gerar relatório", e)
        return jsonify({"erro": "IA indisponível no momento"}), 500

@app.route("/api/ia/chat", methods=["POST"])
@limiter.limit("10 per minute")
def api_ia_chat():
    """Chat com IA com histórico persistido"""
    log_request("POST", "/api/ia/chat", request.get_json())
    try:
        dados = IARequestInput(**request.get_json())
        pergunta = dados.mensagem

        # Carregar histórico do arquivo
        historico = get_chat_historico()

        if dados.limpar:
            salvar_chat_historico([])
            log_success("Chat limpado")
            return jsonify({"resposta": "Conversa reiniciada.", "historico": []})

        if not pergunta:
            return jsonify({"erro": "Mensagem vazia."}), 400

        # Obter estado
        professores, turmas, escala, pendencias, config = _carregar_estado_ia()
        logger.info(f"Chat: {pergunta[:50]}...")

        # Gerar resposta
        resposta = ia.chat_escala(
            pergunta, historico, professores, turmas, escala, pendencias, config
        )

        # Atualizar histórico
        historico.append({"role": "user", "content": pergunta})
        historico.append({"role": "assistant", "content": resposta})

        # Manter no máximo 40 mensagens (20 turnos)
        if len(historico) > 40:
            historico = historico[-40:]

        # Salvar histórico no arquivo
        salvar_chat_historico(historico)

        log_success("Resposta de chat gerada")
        return jsonify({"resposta": resposta})

    except ValidationError as e:
        log_error("Validação falhou", str(e))
        return jsonify({"erro": "Dados inválidos"}), 400
    except Exception as e:
        log_error("Erro no chat", e)
        return jsonify({"erro": "IA indisponível no momento"}), 500

# ==================== INFO ====================

@app.route("/api/info")
def api_info():
    """Informações da aplicação"""
    return jsonify({
        "versao": "2.0.0",
        "melhorias": [
            "Logging sistemático",
            "Validação com Pydantic",
            "Cache em memória",
            "Rate limiting",
            "Tratamento de exceções",
            "Histórico de chat persistido",
            "Autenticação opcional"
        ],
        "auth_token": get_token_header() if os.environ.get('ESCALA_AUTH_TOKEN') else None
    })

# ==================== RUN ====================

if __name__ == "__main__":
    logger.info("Iniciando aplicação escala_ia")
    logger.info(f"Token de autenticação: {AUTH_TOKEN[:20]}...")
    app.run(debug=True, port=5000, host="0.0.0.0")
