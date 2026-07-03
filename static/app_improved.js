/**
 * App Melhorado: Sem variáveis globais, com gerenciamento de estado centralizado
 *
 * Melhorias:
 * - ✅ Estado centralizado em objeto único
 * - ✅ Tratamento de erros em todas as requisições
 * - ✅ Logging no console para debug
 * - ✅ Separação de concerns (actions, renders, utils)
 */

// ============================================
// 1. ESTADO CENTRALIZADO
// ============================================

const AppState = {
  // Dados
  data: {
    professores: [],
    turmas: [],
    config: { dias_ativos: [], slots_por_dia: 5, dias_todos: [] },
    escala: { aulas: [], pendencias: [] },
  },

  // UI
  ui: {
    modoEscala: 'turma',
    editando: false,
    edicaoAulas: null,
  },

  // Métodos para atualizar estado
  setProfessores(profs) {
    this.data.professores = profs;
    console.log('📊 Professores atualizado:', profs.length);
  },

  setTurmas(turmas) {
    this.data.turmas = turmas;
    console.log('📊 Turmas atualizado:', turmas.length);
  },

  setConfig(config) {
    this.data.config = config;
    console.log('📊 Config atualizado');
  },

  setEscala(escala) {
    this.data.escala = escala;
    console.log('📊 Escala atualizado:', escala.aulas?.length, 'aulas');
  },

  setModoEscala(modo) {
    this.ui.modoEscala = modo;
    console.log('🔄 Modo escala:', modo);
  },

  setEditando(valor, aulas = null) {
    this.ui.editando = valor;
    this.ui.edicaoAulas = valor ? aulas : null;
    console.log('✏️ Editando:', valor);
  },
};

// ============================================
// 2. PALETA DE CORES
// ============================================

const PALETA_DISCIPLINAS = [
  { bg: "#F3E4C2", fg: "#7A5A14" }, { bg: "#DCE8E0", fg: "#2F4B3C" },
  { bg: "#F6DCD6", fg: "#A23E2D" }, { bg: "#DEE3F2", fg: "#36447A" },
  { bg: "#EAE0F2", fg: "#5C3C7A" }, { bg: "#D9EEF0", fg: "#1F6E73" },
  { bg: "#F2E9D2", fg: "#8A6A1B" }, { bg: "#E4EAD2", fg: "#4F6A1F" },
];

function corDisciplina(nome) {
  let h = 0;
  for (let i = 0; i < nome.length; i++) {
    h = (h * 31 + nome.charCodeAt(i)) % PALETA_DISCIPLINAS.length;
  }
  return PALETA_DISCIPLINAS[h];
}

// ============================================
// 3. UTILITÁRIOS
// ============================================

async function apiCall(endpoint, options = {}) {
  """
  Wrapper para fetch com tratamento de erro centralizado
  """
  try {
    const defaultOptions = {
      method: 'GET',
      headers: { 'Content-Type': 'application/json' },
    };

    const response = await fetch(endpoint, { ...defaultOptions, ...options });

    console.log(`🔗 ${options.method || 'GET'} ${endpoint} → ${response.status}`);

    if (!response.ok) {
      const error = await response.text();
      console.error('❌ Erro API:', error);
      throw new Error(`HTTP ${response.status}: ${error}`);
    }

    const data = await response.json();
    return data;
  } catch (error) {
    console.error(`❌ Erro ao chamar ${endpoint}:`, error);
    alert('Erro: ' + error.message);
    throw error;
  }
}

function showSuccess(message) {
  console.log('✅', message);
  alert('✓ ' + message);
}

function showError(message) {
  console.error('❌', message);
  alert('⚠️ ' + message);
}

// ============================================
// 4. CARREGAMENTO INICIAL
// ============================================

async function carregarEstado() {
  console.log('⏳ Carregando estado...');
  try {
    const dados = await apiCall('/api/estado');

    AppState.setProfessores(dados.professores);
    AppState.setTurmas(dados.turmas);
    AppState.setConfig(dados.config);
    AppState.setEscala(dados.escala);

    renderTudoCadastro();

    const temEscalaSalva = dados.escala.aulas.length > 0;
    if (temEscalaSalva) {
      document.getElementById('banner-carregado').style.display = "flex";
      mudarView('escala');
      montarSelectEntidade();
      renderResumo();
      renderGrade();
      renderPendencias();
    } else {
      mudarView('cadastro');
    }

    console.log('✅ Estado carregado com sucesso');
  } catch (error) {
    showError('Erro ao carregar estado: ' + error.message);
  }
}

// ============================================
// 5. CONFIGURAÇÃO
// ============================================

function renderDiasToggle() {
  const c = document.getElementById('dias-toggle');
  c.innerHTML = "";
  AppState.data.config.dias_todos.forEach(dia => {
    const checked = AppState.data.config.dias_ativos.includes(dia);
    const label = document.createElement('label');
    label.innerHTML = `<input type="checkbox" ${checked ? 'checked' : ''}
      onchange="toggleDiaAtivo('${dia}', this.checked)">
      <span>${dia.slice(0, 3)}</span>`;
    c.appendChild(label);
  });
}

async function toggleDiaAtivo(dia, ligado) {
  try {
    if (ligado && !AppState.data.config.dias_ativos.includes(dia)) {
      AppState.data.config.dias_ativos.push(dia);
    }
    if (!ligado) {
      AppState.data.config.dias_ativos =
        AppState.data.config.dias_ativos.filter(d => d !== dia);
    }
    await salvarConfig();
    renderProfDiasToggle();
  } catch (error) {
    showError('Erro ao alternar dia: ' + error.message);
  }
}

async function salvarConfig() {
  try {
    const slots = parseInt(document.getElementById('input-slots').value) || 5;
    const resp = await apiCall('/api/config', {
      method: 'POST',
      body: JSON.stringify({
        dias_ativos: AppState.data.config.dias_ativos,
        slots_por_dia: slots
      })
    });
    AppState.setConfig(resp);
    renderDiasToggle();
    renderProfDiasToggle();
    showSuccess('Configuração salva');
  } catch (error) {
    showError('Erro ao salvar config: ' + error.message);
  }
}

function renderProfDiasToggle() {
  const c = document.getElementById('prof-dias-toggle');
  c.innerHTML = "";
  AppState.data.config.dias_ativos.forEach(dia => {
    const label = document.createElement('label');
    label.innerHTML = `<input type="checkbox" value="${dia}" checked>
      <span>${dia.slice(0, 3)}</span>`;
    c.appendChild(label);
  });
}

// ============================================
// 6. PROFESSORES
// ============================================

async function adicionarProfessor(ev) {
  ev.preventDefault();
  try {
    const nome = document.getElementById('prof-nome').value.trim();
    const disciplinas = document.getElementById('prof-disciplinas').value
      .split(',').map(s => s.trim()).filter(Boolean);
    const carga = parseInt(document.getElementById('prof-carga').value) || 1;
    const diasMarcados = Array.from(
      document.querySelectorAll('#prof-dias-toggle input:checked')
    ).map(i => i.value);

    if (!nome || disciplinas.length === 0 || diasMarcados.length === 0) {
      showError('Preencha nome, disciplinas e dias disponíveis');
      return;
    }

    const resp = await apiCall('/api/professores', {
      method: 'POST',
      body: JSON.stringify({ nome, disciplinas, carga, dias: diasMarcados })
    });

    AppState.setProfessores(resp);
    ev.target.reset();
    document.getElementById('prof-carga').value = 20;
    renderProfDiasToggle();
    renderListaProfessores();
    showSuccess('Professor adicionado: ' + nome);
  } catch (error) {
    showError('Erro ao adicionar professor: ' + error.message);
  }
}

async function removerProfessor(id) {
  if (!confirm('Tem certeza?')) return;
  try {
    const resp = await apiCall(`/api/professores/${id}`, { method: 'DELETE' });
    AppState.setProfessores(resp);
    renderListaProfessores();
    showSuccess('Professor removido');
  } catch (error) {
    showError('Erro ao remover: ' + error.message);
  }
}

function renderListaProfessores() {
  const ul = document.getElementById('lista-professores');
  ul.innerHTML = "";

  if (AppState.data.professores.length === 0) {
    ul.innerHTML = '<div class="empty-state">Nenhum professor cadastrado</div>';
    return;
  }

  AppState.data.professores.forEach(p => {
    const li = document.createElement('li');
    li.innerHTML = `
      <div>
        <div><b>${p.nome}</b></div>
        <div class="meta">
          ${p.disciplinas.join(", ")} &middot;
          até ${p.carga} aulas/sem &middot;
          ${p.dias.map(d => d.slice(0, 3)).join("/")}
        </div>
      </div>
      <button class="del" onclick="removerProfessor(${p.id})">×</button>
    `;
    ul.appendChild(li);
  });
}

// ============================================
// 7. TURMAS
// ============================================

function addDiscRow(nome = "", horas = "") {
  const wrap = document.getElementById('turma-disc-rows');
  const row = document.createElement('div');
  row.className = "disc-row";

  // Obter disciplinas dos professores
  const disciplinasProf = new Set();
  AppState.data.professores.forEach(p => {
    p.disciplinas.forEach(d => disciplinasProf.add(d));
  });

  let optsHtml = '<option value="">-- Selecione uma disciplina --</option>';
  Array.from(disciplinasProf).sort().forEach(disc => {
    const selected = disc === nome ? 'selected' : '';
    optsHtml += `<option value="${disc}" ${selected}>${disc}</option>`;
  });

  if (disciplinasProf.size === 0) {
    optsHtml = '<option value="">Nenhuma disciplina (adicione professor)</option>';
  }

  row.innerHTML = `
    <div class="nome-field">
      <select class="row-disc-nome">${optsHtml}</select>
    </div>
    <div class="horas-field">
      <input type="number" placeholder="Aulas/sem" min="1" value="${horas}">
    </div>
    <button type="button" class="btn-remove-row" onclick="this.parentElement.remove()">×</button>
  `;
  wrap.appendChild(row);
}

async function adicionarTurma(ev) {
  ev.preventDefault();
  try {
    const nome = document.getElementById('turma-nome').value.trim();
    const rows = document.querySelectorAll('#turma-disc-rows .disc-row');
    const disciplinas = [];

    rows.forEach(r => {
      const dnome = r.querySelector('.row-disc-nome').value.trim();
      const dhoras = parseInt(r.querySelector('.row-disc-horas').value);
      if (dnome && dhoras > 0) disciplinas.push({ nome: dnome, horas: dhoras });
    });

    if (!nome || disciplinas.length === 0) {
      showError('Preencha nome e disciplinas');
      return;
    }

    const resp = await apiCall('/api/turmas', {
      method: 'POST',
      body: JSON.stringify({ nome, disciplinas })
    });

    AppState.setTurmas(resp);
    ev.target.reset();
    document.getElementById('turma-disc-rows').innerHTML = "";
    addDiscRow();
    renderListaTurmas();
    showSuccess('Turma adicionada: ' + nome);
  } catch (error) {
    showError('Erro ao adicionar turma: ' + error.message);
  }
}

async function removerTurma(id) {
  if (!confirm('Tem certeza?')) return;
  try {
    const resp = await apiCall(`/api/turmas/${id}`, { method: 'DELETE' });
    AppState.setTurmas(resp);
    renderListaTurmas();
    showSuccess('Turma removida');
  } catch (error) {
    showError('Erro ao remover: ' + error.message);
  }
}

function renderListaTurmas() {
  const ul = document.getElementById('lista-turmas');
  ul.innerHTML = "";

  if (AppState.data.turmas.length === 0) {
    ul.innerHTML = '<div class="empty-state">Nenhuma turma cadastrada</div>';
    return;
  }

  AppState.data.turmas.forEach(t => {
    const resumo = t.disciplinas.map(d => `${d.nome} (${d.horas}x)`).join(", ");
    const li = document.createElement('li');
    li.innerHTML = `
      <div>
        <div><b>${t.nome}</b></div>
        <div class="meta">${resumo}</div>
      </div>
      <button class="del" onclick="removerTurma(${t.id})">×</button>
    `;
    ul.appendChild(li);
  });
}

function renderTudoCadastro() {
  renderDiasToggle();
  renderProfDiasToggle();
  document.getElementById('input-slots').value = AppState.data.config.slots_por_dia;
  document.getElementById('turma-disc-rows').innerHTML = "";
  addDiscRow();
  renderListaProfessores();
  renderListaTurmas();
}

// ============================================
// 8. GERAÇÃO
// ============================================

async function gerarEscalaUI() {
  const status = document.getElementById('status-geracao');
  try {
    if (!AppState.data.professores.length || !AppState.data.turmas.length) {
      showError('Cadastre ao menos 1 professor e 1 turma');
      return;
    }

    status.textContent = "⏳ Gerando...";
    const resp = await apiCall('/api/gerar', { method: 'POST' });

    AppState.setEscala(resp);
    AppState.setEditando(false);

    status.textContent = `✓ ${resp.aulas.length} aulas, ${resp.pendencias.length} pendências`;

    mudarView('escala');
    montarSelectEntidade();
    renderResumo();
    renderGrade();
    renderPendencias();

    showSuccess('Escala gerada com sucesso!');
  } catch (error) {
    status.textContent = 'Erro ao gerar';
    showError('Erro ao gerar: ' + error.message);
  }
}

// ============================================
// 9. VISUALIZAÇÃO
// ============================================

function mudarView(nome) {
  const ativas = ['cadastro', 'escala', 'ia'];
  ativas.forEach(v => {
    document.getElementById(`view-${v}`).classList.toggle('active', v === nome);
    document.getElementById(`tab-btn-${v}`).classList.toggle('active', v === nome);
  });

  const vazio = AppState.data.escala.aulas.length === 0;
  document.getElementById('escala-vazia').style.display = vazio ? "block" : "none";
  document.getElementById('escala-conteudo').style.display = vazio ? "none" : "block";
}

function mudarModoEscala(modo) {
  if (AppState.ui.editando) {
    showError('Finalize ou cancele a edição');
    return;
  }
  AppState.setModoEscala(modo);
  document.getElementById('sub-turma').classList.toggle('active', modo === 'turma');
  document.getElementById('sub-prof').classList.toggle('active', modo === 'professor');
  document.getElementById('btn-editar').disabled = (modo !== 'turma');
  montarSelectEntidade();
  renderGrade();
}

function montarSelectEntidade() {
  const sel = document.getElementById('select-entidade');
  sel.innerHTML = "";
  const lista = AppState.ui.modoEscala === 'turma' ?
    AppState.data.turmas : AppState.data.professores;

  lista.forEach(item => {
    const opt = document.createElement('option');
    opt.value = item.id;
    opt.textContent = item.nome;
    sel.appendChild(opt);
  });
  document.getElementById('btn-editar').disabled = (AppState.ui.modoEscala !== 'turma');
}

function renderResumo() {
  const bar = document.getElementById('resumo-bar');
  bar.innerHTML = `
    <div class="resumo-item">Aulas alocadas <br><b>${AppState.data.escala.aulas.length}</b></div>
    <div class="resumo-item">Pendências <br><b>${AppState.data.escala.pendencias.length}</b></div>
    <div class="resumo-item">Professores <br><b>${AppState.data.professores.length}</b></div>
    <div class="resumo-item">Turmas <br><b>${AppState.data.turmas.length}</b></div>
  `;
}

function renderGrade() {
  const sel = document.getElementById('select-entidade');
  const id = parseInt(sel.value);
  const table = document.getElementById('tabela-escala');

  if (isNaN(id)) {
    table.innerHTML = "";
    return;
  }

  const fonteDados = AppState.ui.editando ?
    AppState.ui.edicaoAulas : AppState.data.escala.aulas;

  let aulasFiltradas;
  if (AppState.ui.modoEscala === 'turma') {
    aulasFiltradas = fonteDados.filter(a => a.turma_id === id);
  } else {
    aulasFiltradas = fonteDados.filter(a => a.professor_id === id);
  }

  let thead = "<tr><th>Horário</th>" +
    AppState.data.config.dias_ativos.map(d => `<th>${d}</th>`).join("") +
    "</tr>";

  let rows = "";
  for (let slot = 1; slot <= AppState.data.config.slots_por_dia; slot++) {
    rows += `<tr><td class="slot-label">Aula ${slot}</td>`;

    for (const dia of AppState.data.config.dias_ativos) {
      const aula = aulasFiltradas.find(a => a.dia === dia && a.slot === slot);

      if (AppState.ui.editando && AppState.ui.modoEscala === 'turma') {
        rows += renderCelulaEdicao(id, dia, slot, aula);
      } else if (aula) {
        const cor = corDisciplina(aula.disciplina);
        const sub = AppState.ui.modoEscala === 'turma' ?
          aula.professor_nome : aula.turma_nome;
        rows += `<td><div class="cell-block" style="background:${cor.bg}; color:${cor.fg};">
                  <div class="cell-disc">${aula.disciplina}</div>
                  <div class="cell-sub">${sub}</div></div></td>`;
      } else {
        rows += '<td></td>';
      }
    }
    rows += "</tr>";
  }

  table.innerHTML = thead + rows;
}

function renderCelulaEdicao(turmaId, dia, slot, aulaAtual) {
  const turma = AppState.data.turmas.find(t => t.id === turmaId);
  if (!turma) return '<td></td>';

  let optsDisc = '<option value="">—</option>';
  turma.disciplinas.forEach(d => {
    const sel = (aulaAtual && aulaAtual.disciplina === d.nome) ? "selected" : "";
    optsDisc += `<option value="${d.nome}" ${sel}>${d.nome}</option>`;
  });

  const discAtual = aulaAtual ? aulaAtual.disciplina : "";
  const candidatos = discAtual ?
    AppState.data.professores.filter(p => p.disciplinas.includes(discAtual)) : [];

  let optsProf = '';
  candidatos.forEach(p => {
    const sel = (aulaAtual && aulaAtual.professor_id === p.id) ? "selected" : "";
    optsProf += `<option value="${p.id}" ${sel}>${p.nome}</option>`;
  });
  if (candidatos.length === 0) optsProf = '<option value="">(sem prof.)</option>';

  const onDisc = `editarCelulaDisciplina(${turmaId},'${dia}',${slot},this.value)`;
  const onProf = `editarCelulaProfessor(${turmaId},'${dia}',${slot},this.value)`;

  return `<td><div class="cell-edit">
    <select onchange="${onDisc}">${optsDisc}</select>
    ${discAtual ? `<select onchange="${onProf}">${optsProf}</select>` : ''}
  </div></td>`;
}

// ============================================
// 10. EDIÇÃO
// ============================================

function alternarEdicao() {
  if (AppState.ui.modoEscala !== 'turma') {
    showError('Edição apenas na visão "Por turma"');
    return;
  }

  if (AppState.ui.editando) {
    AppState.setEditando(false);
  } else {
    AppState.setEditando(true, JSON.parse(JSON.stringify(AppState.data.escala.aulas)));
  }

  document.getElementById('btn-editar').classList.toggle('is-active', AppState.ui.editando);
  document.getElementById('btn-editar').textContent = AppState.ui.editando ?
    "Editando..." : "Editar escala";
  document.getElementById('edicao-bar').style.display = AppState.ui.editando ? "flex" : "none";
  document.getElementById('sub-prof').disabled = AppState.ui.editando;

  renderGrade();
}

function cancelarEdicao() {
  AppState.setEditando(false);
  document.getElementById('btn-editar').classList.remove('is-active');
  document.getElementById('btn-editar').textContent = "Editar escala";
  document.getElementById('edicao-bar').style.display = "none";
  document.getElementById('sub-prof').disabled = false;
  renderGrade();
}

function editarCelulaDisciplina(turmaId, dia, slot, novaDisciplina) {
  const turma = AppState.data.turmas.find(t => t.id === turmaId);

  AppState.ui.edicaoAulas = AppState.ui.edicaoAulas.filter(a =>
    !(a.turma_id === turmaId && a.dia === dia && a.slot === slot)
  );

  if (novaDisciplina) {
    const candidatos = AppState.data.professores.filter(
      p => p.disciplinas.includes(novaDisciplina)
    );

    if (candidatos.length === 0) {
      showError(`Nenhum professor leciona "${novaDisciplina}"`);
    } else {
      const prof = candidatos[0];
      AppState.ui.edicaoAulas.push({
        dia, slot, turma_id: turmaId, turma_nome: turma.nome,
        disciplina: novaDisciplina, professor_id: prof.id,
        professor_nome: prof.nome
      });
    }
  }

  renderGrade();
}

function editarCelulaProfessor(turmaId, dia, slot, novoProfessorId) {
  const aula = AppState.ui.edicaoAulas.find(a =>
    a.turma_id === turmaId && a.dia === dia && a.slot === slot
  );

  if (!aula) return;

  const prof = AppState.data.professores.find(
    p => p.id === parseInt(novoProfessorId)
  );

  if (!prof) return;

  aula.professor_id = prof.id;
  aula.professor_nome = prof.nome;
}

async function salvarEdicao() {
  try {
    const btnSalvar = document.querySelector('#edicao-bar .btn-primary');
    if (btnSalvar) btnSalvar.disabled = true;

    console.log('💾 Salvando edição...');

    if (!AppState.ui.edicaoAulas || AppState.ui.edicaoAulas.length === 0) {
      showError('Nenhuma aula para salvar!');
      if (btnSalvar) btnSalvar.disabled = false;
      return;
    }

    const resp = await apiCall('/api/escala', {
      method: 'POST',
      body: JSON.stringify({ aulas: AppState.ui.edicaoAulas })
    });

    AppState.data.escala.aulas = AppState.ui.edicaoAulas;
    AppState.data.escala.pendencias = resp.pendencias || [];
    AppState.setEditando(false);

    document.getElementById('btn-editar').classList.remove('is-active');
    document.getElementById('btn-editar').textContent = "Editar escala";
    document.getElementById('edicao-bar').style.display = "none";
    document.getElementById('sub-prof').disabled = false;

    renderResumo();
    renderGrade();
    renderAvisos(resp.avisos || []);
    renderPendencias();

    showSuccess(`Escala salva! (${AppState.data.escala.aulas.length} aulas)`);
  } catch (error) {
    showError('Erro ao salvar: ' + error.message);
    const btnSalvar = document.querySelector('#edicao-bar .btn-primary');
    if (btnSalvar) btnSalvar.disabled = false;
  }
}

function renderAvisos(avisos) {
  const cont = document.getElementById('avisos-container');
  if (!avisos || avisos.length === 0) {
    cont.innerHTML = "";
    return;
  }
  const itens = avisos.map(a => `<li>${a}</li>`).join("");
  cont.innerHTML = `<div class="pend-box aviso">
    <h3>Edição com avisos</h3><ul>${itens}</ul></div>`;
}

function renderPendencias() {
  const cont = document.getElementById('pend-container');
  if (!AppState.data.escala.pendencias || AppState.data.escala.pendencias.length === 0) {
    cont.innerHTML = "";
    return;
  }
  const itens = AppState.data.escala.pendencias.map(p =>
    `<li><b>${p.turma}</b> • ${p.disciplina} — ${p.motivo}</li>`
  ).join("");
  cont.innerHTML = `<div class="pend-box">
    <h3>Aulas não alocadas</h3><ul>${itens}</ul></div>`;
}

// ============================================
// 11. IA
// ============================================

function iaIniciarLoading(titulo) {
  document.getElementById('ia-loading').style.display = 'flex';
  document.getElementById('ia-resultado').style.display = 'none';
}

function iaExibirResultado(titulo, texto) {
  document.getElementById('ia-loading').style.display = 'none';
  const res = document.getElementById('ia-resultado');
  res.style.display = 'block';
  document.getElementById('ia-resultado-titulo').textContent = titulo;
  document.getElementById('ia-resultado-corpo').textContent = texto;
}

function copiarResultado() {
  const texto = document.getElementById('ia-resultado-corpo').textContent;
  navigator.clipboard.writeText(texto).then(() => {
    const btn = document.querySelector('.ia-copy-btn');
    const orig = btn.textContent;
    btn.textContent = '✓ Copiado';
    setTimeout(() => { btn.textContent = orig; }, 2000);
  });
}

async function iaAnalisar() {
  iaIniciarLoading('Analisando escala…');
  try {
    const resp = await apiCall('/api/ia/analisar', { method: 'POST' });
    iaExibirResultado('✦ Análise da Escala', resp.resposta);
  } catch (e) {
    iaExibirResultado('Erro', 'IA indisponível');
  }
}

async function iaChat() {
  const input = document.getElementById('ia-chat-input');
  const pergunta = input.value.trim();
  if (!pergunta) return;

  input.value = '';
  input.disabled = true;

  _iaAdicionarMsg(pergunta, 'user');
  _iaAdicionarTyping();

  try {
    const resp = await apiCall('/api/ia/chat', {
      method: 'POST',
      body: JSON.stringify({ mensagem: pergunta })
    });
    _iaRemoverTyping();
    _iaAdicionarMsg(resp.resposta, 'bot');
  } catch (e) {
    _iaRemoverTyping();
    _iaAdicionarMsg('⚠️ Erro na IA', 'bot');
  } finally {
    input.disabled = false;
    input.focus();
  }
}

function _iaAdicionarMsg(texto, tipo) {
  const msgs = document.getElementById('ia-chat-msgs');
  const div = document.createElement('div');
  div.className = `ia-msg ia-msg-${tipo}`;
  const bubble = document.createElement('div');
  bubble.className = 'ia-msg-bubble';
  bubble.textContent = texto;
  div.appendChild(bubble);
  msgs.appendChild(div);
  msgs.scrollTop = msgs.scrollHeight;
}

function _iaAdicionarTyping() {
  const msgs = document.getElementById('ia-chat-msgs');
  const div = document.createElement('div');
  div.className = 'ia-msg ia-msg-bot';
  div.id = 'ia-typing-indicator';
  div.innerHTML = '<div class="ia-chat-typing"><span></span><span></span><span></span></div>';
  msgs.appendChild(div);
  msgs.scrollTop = msgs.scrollHeight;
}

function _iaRemoverTyping() {
  const el = document.getElementById('ia-typing-indicator');
  if (el) el.remove();
}

// ============================================
// 12. INICIALIZAÇÃO
// ============================================

carregarEstado();

console.log('✅ App Melhorado carregado com sucesso');
console.log('📊 Estado centralizado:', AppState);
