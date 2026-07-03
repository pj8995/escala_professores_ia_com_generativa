"""
Módulo de Inteligência Artificial Generativa para o sistema de escala.

Usa a API da Anthropic (Claude) para:
  1. Analisar a escala gerada e sugerir melhorias
  2. Explicar pendências e conflitos em linguagem natural
  3. Sugerir novos professores para resolver gargalos
  4. Responder perguntas livres sobre a escala (chat)
  5. Gerar relatório executivo da escala
"""

import json
import urllib.request
import urllib.error
import os

MODEL = "claude-sonnet-4-6"
API_URL = "https://api.anthropic.com/v1/messages"

# Lê a chave da variável de ambiente ou do arquivo .env na raiz do projeto
def _get_api_key() -> str:
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
        if os.path.exists(env_path):
            with open(env_path) as f:
                for line in f:
                    if line.startswith("ANTHROPIC_API_KEY="):
                        key = line.split("=", 1)[1].strip().strip('"').strip("'")
                        break
    return key


def _chamar_claude(mensagens: list, system: str, max_tokens: int = 1000) -> str:
    """Faz uma chamada à API da Anthropic e retorna o texto da resposta."""
    api_key = _get_api_key()
    if not api_key:
        return "⚠️ Chave da API Anthropic não configurada. Defina ANTHROPIC_API_KEY no arquivo .env ou como variável de ambiente."

    payload = json.dumps({
        "model": MODEL,
        "max_tokens": max_tokens,
        "system": system,
        "messages": mensagens,
    }).encode("utf-8")

    req = urllib.request.Request(
        API_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["content"][0]["text"]
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            err = json.loads(body)
            return f"⚠️ Erro da API: {err.get('error', {}).get('message', body)}"
        except Exception:
            return f"⚠️ Erro HTTP {e.code}: {body[:200]}"
    except Exception as e:
        return f"⚠️ Erro de conexão: {str(e)}"


# ─────────────────────────────────────────────────────────
# CONTEXTO COMPARTILHADO
# ─────────────────────────────────────────────────────────

SYSTEM_ESCALA = """Você é um assistente especialista em administração escolar e montagem de grades horárias.
Você analisa dados de professores, turmas e escalas de aulas geradas por um sistema de backtracking.
Responda SEMPRE em português do Brasil, de forma direta e prática.
Quando houver pendências ou conflitos, explique as causas e sugira soluções concretas.
Seja conciso: use listas e bullets quando ajudar a clareza. Máximo 400 palavras por resposta."""


def _resumo_contexto(professores: list, turmas: list, escala: list, pendencias: list, config: dict) -> str:
    """Monta um resumo estruturado do estado atual para enviar à IA."""
    linhas = []

    linhas.append(f"=== CONFIGURAÇÃO ===")
    linhas.append(f"Dias letivos: {', '.join(config.get('dias_ativos', []))}")
    linhas.append(f"Aulas por dia: {config.get('slots_por_dia', 5)}")

    linhas.append(f"\n=== PROFESSORES ({len(professores)}) ===")
    for p in professores:
        linhas.append(f"- {p['nome']} | Disciplinas: {', '.join(p['disciplinas'])} | "
                      f"Carga max: {p['carga']}h/sem | Dias: {', '.join(p['dias'])}")

    linhas.append(f"\n=== TURMAS ({len(turmas)}) ===")
    for t in turmas:
        discs = ", ".join(f"{d['nome']}({d['horas']}h)" for d in t["disciplinas"])
        linhas.append(f"- {t['nome']}: {discs}")

    linhas.append(f"\n=== ESCALA GERADA ({len(escala)} aulas) ===")
    if escala:
        # Agrupa por turma para resumo
        por_turma = {}
        for a in escala:
            por_turma.setdefault(a["turma_nome"], []).append(a)
        for turma_nome, aulas in por_turma.items():
            linhas.append(f"  {turma_nome}: {len(aulas)} aulas alocadas")
    else:
        linhas.append("  Nenhuma aula alocada ainda.")

    if pendencias:
        linhas.append(f"\n=== PENDÊNCIAS ({len(pendencias)}) ===")
        for p in pendencias:
            linhas.append(f"- {p['turma']} | {p['disciplina']}: {p['motivo']}")
    else:
        linhas.append("\n=== SEM PENDÊNCIAS ===")

    return "\n".join(linhas)


# ─────────────────────────────────────────────────────────
# FUNÇÕES PÚBLICAS
# ─────────────────────────────────────────────────────────

def analisar_escala(professores, turmas, escala, pendencias, config) -> str:
    """
    Analisa a escala completa e retorna um diagnóstico com pontos fortes,
    problemas e sugestões de melhoria.
    """
    contexto = _resumo_contexto(professores, turmas, escala, pendencias, config)
    mensagens = [{
        "role": "user",
        "content": (
            f"Analise a escala abaixo e me dê:\n"
            f"1. Diagnóstico geral (2-3 linhas)\n"
            f"2. Pontos de atenção ou problemas encontrados\n"
            f"3. Sugestões práticas para melhorar a alocação\n\n"
            f"{contexto}"
        )
    }]
    return _chamar_claude(mensagens, SYSTEM_ESCALA, max_tokens=800)


def explicar_pendencias(professores, turmas, pendencias, config) -> str:
    """
    Explica em linguagem natural por que ocorreram as pendências
    e o que precisa ser feito para resolvê-las.
    """
    if not pendencias:
        return "✅ Nenhuma pendência! Todas as aulas foram alocadas com sucesso."

    contexto = _resumo_contexto(professores, turmas, [], pendencias, config)
    mensagens = [{
        "role": "user",
        "content": (
            f"As seguintes pendências ocorreram na geração da escala. "
            f"Explique por que cada uma aconteceu e o que o gestor pode fazer para resolver:\n\n"
            f"{contexto}"
        )
    }]
    return _chamar_claude(mensagens, SYSTEM_ESCALA, max_tokens=700)


def sugerir_professor(turma_nome: str, disciplina: str, professores: list, config: dict) -> str:
    """
    Sugere o perfil ideal de professor a ser contratado para resolver
    uma pendência específica de turma/disciplina.
    """
    dias = ", ".join(config.get("dias_ativos", []))
    profs_atuais = ", ".join(
        f"{p['nome']} ({', '.join(p['disciplinas'])})" for p in professores
    ) or "nenhum"
    mensagens = [{
        "role": "user",
        "content": (
            f"A turma '{turma_nome}' precisa de aulas de '{disciplina}' mas não há professor disponível.\n"
            f"Professores atuais: {profs_atuais}\n"
            f"Dias letivos: {dias}\n\n"
            f"Descreva o perfil ideal do professor a contratar (formação, disponibilidade mínima, "
            f"carga horária sugerida) e dê 2 dicas para otimizar a alocação sem contratar ninguém novo."
        )
    }]
    return _chamar_claude(mensagens, SYSTEM_ESCALA, max_tokens=500)


def gerar_relatorio(professores, turmas, escala, pendencias, config) -> str:
    """
    Gera um relatório executivo completo da escala para ser apresentado
    à direção escolar.
    """
    contexto = _resumo_contexto(professores, turmas, escala, pendencias, config)
    mensagens = [{
        "role": "user",
        "content": (
            f"Gere um relatório executivo da escala no formato abaixo:\n\n"
            f"**RELATÓRIO DE ESCALA — [DATA ATUAL]**\n\n"
            f"Inclua: resumo geral, índice de aproveitamento (% aulas alocadas), "
            f"distribuição de carga por professor, turmas com pendências, e recomendações.\n\n"
            f"{contexto}"
        )
    }]
    return _chamar_claude(mensagens, SYSTEM_ESCALA, max_tokens=1000)


def chat_escala(pergunta: str, historico: list, professores, turmas, escala, pendencias, config) -> str:
    """
    Responde perguntas livres sobre a escala em modo de chat.
    Mantém histórico da conversa para contexto.

    historico: lista de {'role': 'user'|'assistant', 'content': str}
    """
    contexto = _resumo_contexto(professores, turmas, escala, pendencias, config)

    # Primeira mensagem sempre inclui o contexto completo
    mensagens = []
    if not historico:
        mensagens.append({
            "role": "user",
            "content": f"Contexto do sistema de escala:\n\n{contexto}\n\nPrimeira pergunta: {pergunta}"
        })
    else:
        # Inclui contexto só na primeira mensagem do histórico
        primeiro = historico[0].copy()
        if "Contexto do sistema" not in primeiro.get("content", ""):
            primeiro["content"] = f"Contexto:\n\n{contexto}\n\n{primeiro['content']}"
        mensagens = [primeiro] + historico[1:] + [{"role": "user", "content": pergunta}]

    return _chamar_claude(mensagens, SYSTEM_ESCALA, max_tokens=600)
