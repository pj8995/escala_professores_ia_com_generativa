/* ======================= ESTADO (vem do backend) ======================= */
let professores = [];
let turmas = [];
let config = { dias_ativos: [], slots_por_dia: 5, dias_todos: [] };
let escala = { aulas: [], pendencias: [] };

let modoEscala = "turma";
let editando = false;
let edicaoAulas = null; // copia de trabalho usada durante a edicao

const PALETA_DISCIPLINAS = [
  {bg:"#F3E4C2", fg:"#7A5A14"}, {bg:"#DCE8E0", fg:"#2F4B3C"},
  {bg:"#F6DCD6", fg:"#A23E2D"}, {bg:"#DEE3F2", fg:"#36447A"},
  {bg:"#EAE0F2", fg:"#5C3C7A"}, {bg:"#D9EEF0", fg:"#1F6E73"},
  {bg:"#F2E9D2", fg:"#8A6A1B"}, {bg:"#E4EAD2", fg:"#4F6A1F"},
];
function corDisciplina(nome){
  let h = 0;
  for(let i=0;i<nome.length;i++) h = (h*31 + nome.charCodeAt(i)) % PALETA_DISCIPLINAS.length;
  return PALETA_DISCIPLINAS[h];
}

/* ======================= CARGA INICIAL (le o CSV via API) ======================= */
async function carregarEstado(){
  const resp = await fetch('/api/estado');
  const dados = await resp.json();
  professores = dados.professores;
  turmas = dados.turmas;
  config = dados.config;
  escala = dados.escala;

  renderTudoCadastro();

  const temEscalaSalva = escala.aulas.length > 0;
  if(temEscalaSalva){
    document.getElementById('banner-carregado').style.display = "flex";
    mudarView('escala');
    montarSelectEntidade();
    renderResumo();
    renderGrade();
    renderPendencias();
  } else {
    mudarView('cadastro');
  }
}

/* ======================= CONFIG (dias / slots) ======================= */
function renderDiasToggle(){
  const c = document.getElementById('dias-toggle');
  c.innerHTML = "";
  config.dias_todos.forEach(dia=>{
    const checked = config.dias_ativos.includes(dia);
    const label = document.createElement('label');
    label.innerHTML = '<input type="checkbox" ' + (checked?"checked":"") +
      ' onchange="toggleDiaAtivo(\'' + dia + '\', this.checked)"><span>' + dia.slice(0,3) + '</span>';
    c.appendChild(label);
  });
}
async function toggleDiaAtivo(dia, ligado){
  if(ligado && config.dias_ativos.indexOf(dia)===-1) config.dias_ativos.push(dia);
  if(!ligado) config.dias_ativos = config.dias_ativos.filter(function(d){ return d!==dia; });
  await salvarConfig();
  renderProfDiasToggle();
}
async function salvarConfig(){
  const slots = parseInt(document.getElementById('input-slots').value) || 5;
  const resp = await fetch('/api/config', {
    method: 'POST', headers: {'Content-Type':'application/json'},
    body: JSON.stringify({dias_ativos: config.dias_ativos, slots_por_dia: slots})
  });
  const dados = await resp.json();
  if(dados.erro){
    document.getElementById('status-geracao').textContent = dados.erro;
    return;
  }
  config = dados;
  renderDiasToggle();
  renderProfDiasToggle();
}
function renderProfDiasToggle(){
  const c = document.getElementById('prof-dias-toggle');
  c.innerHTML = "";
  config.dias_ativos.forEach(function(dia){
    const label = document.createElement('label');
    label.innerHTML = '<input type="checkbox" value="' + dia + '" checked><span>' + dia.slice(0,3) + '</span>';
    c.appendChild(label);
  });
}

/* ======================= CADASTRO: PROFESSORES ======================= */
async function adicionarProfessor(ev){
  ev.preventDefault();
  const nome = document.getElementById('prof-nome').value.trim();
  const disciplinas = document.getElementById('prof-disciplinas').value.split(',').map(function(s){return s.trim();}).filter(Boolean);
  const carga = parseInt(document.getElementById('prof-carga').value) || 1;
  const diasMarcados = Array.from(document.querySelectorAll('#prof-dias-toggle input:checked')).map(function(i){return i.value;});

  if(!nome || disciplinas.length===0 || diasMarcados.length===0){
    alert("Preencha nome, ao menos uma disciplina e ao menos um dia disponivel.");
    return;
  }
  const resp = await fetch('/api/professores', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({nome:nome, disciplinas:disciplinas, carga:carga, dias:diasMarcados})
  });
  const dados = await resp.json();
  if(dados.erro){ alert(dados.erro); return; }
  professores = dados;
  ev.target.reset();
  document.getElementById('prof-carga').value = 20;
  renderProfDiasToggle();
  renderListaProfessores();
}
async function removerProfessor(id){
  const resp = await fetch('/api/professores/' + id, {method:'DELETE'});
  professores = await resp.json();
  renderListaProfessores();
}
function renderListaProfessores(){
  const ul = document.getElementById('lista-professores');
  ul.innerHTML = "";
  if(professores.length===0){
    ul.innerHTML = '<div class="empty-state">Nenhum professor cadastrado ainda.</div>';
    return;
  }
  professores.forEach(function(p){
    const li = document.createElement('li');
    li.innerHTML = '<div><div><b>' + p.nome + '</b></div>' +
      '<div class="meta">' + p.disciplinas.join(", ") + ' &middot; ate ' + p.carga + ' aulas/sem &middot; ' +
      p.dias.map(function(d){return d.slice(0,3);}).join("/") + '</div></div>' +
      '<button class="del" onclick="removerProfessor(' + p.id + ')" title="Remover">&times;</button>';
    ul.appendChild(li);
  });
}

/* ======================= CADASTRO: TURMAS ======================= */
function addDiscRow(nome, horas){
  nome = nome || ""; horas = horas || "";
  const wrap = document.getElementById('turma-disc-rows');
  const row = document.createElement('div');
  row.className = "disc-row";

  // Obter lista de disciplinas dos professores
  const disciplinasProf = new Set();
  professores.forEach(function(p){
    p.disciplinas.forEach(function(d){
      disciplinasProf.add(d);
    });
  });

  // Criar options do select
  let optsHtml = '<option value="">-- Selecione uma disciplina --</option>';
  Array.from(disciplinasProf).sort().forEach(function(disc){
    const selected = disc === nome ? 'selected' : '';
    optsHtml += '<option value="' + disc + '" ' + selected + '>' + disc + '</option>';
  });

  // Se não houver disciplinas, mostrar mensagem
  if(disciplinasProf.size === 0){
    optsHtml = '<option value="">Nenhuma disciplina cadastrada (adicione um professor primeiro)</option>';
  }

  row.innerHTML =
    '<div class="nome-field"><select class="row-disc-nome">' + optsHtml + '</select></div>' +
    '<div class="horas-field"><input type="number" placeholder="Aulas/sem" min="1" value="' + horas + '" class="row-disc-horas"></div>' +
    '<button type="button" class="btn-remove-row" onclick="this.parentElement.remove()">&times;</button>';
  wrap.appendChild(row);
}
async function adicionarTurma(ev){
  ev.preventDefault();
  const nome = document.getElementById('turma-nome').value.trim();
  const rows = document.querySelectorAll('#turma-disc-rows .disc-row');
  const disciplinas = [];
  rows.forEach(function(r){
    const dnome = r.querySelector('.row-disc-nome').value.trim();
    const dhoras = parseInt(r.querySelector('.row-disc-horas').value);
    if(dnome && dhoras>0) disciplinas.push({nome:dnome, horas:dhoras});
  });
  if(!nome || disciplinas.length===0){
    alert("Preencha o nome da turma e ao menos uma disciplina com carga horaria.");
    return;
  }
  const resp = await fetch('/api/turmas', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({nome:nome, disciplinas:disciplinas})
  });
  const dados = await resp.json();
  if(dados.erro){ alert(dados.erro); return; }
  turmas = dados;
  ev.target.reset();
  document.getElementById('turma-disc-rows').innerHTML = "";
  addDiscRow();
  renderListaTurmas();
}
async function removerTurma(id){
  const resp = await fetch('/api/turmas/' + id, {method:'DELETE'});
  turmas = await resp.json();
  renderListaTurmas();
}
function renderListaTurmas(){
  const ul = document.getElementById('lista-turmas');
  ul.innerHTML = "";
  if(turmas.length===0){
    ul.innerHTML = '<div class="empty-state">Nenhuma turma cadastrada ainda.</div>';
    return;
  }
  turmas.forEach(function(t){
    const resumo = t.disciplinas.map(function(d){return d.nome + ' (' + d.horas + 'x)';}).join(", ");
    const li = document.createElement('li');
    li.innerHTML = '<div><div><b>' + t.nome + '</b></div><div class="meta">' + resumo + '</div></div>' +
      '<button class="del" onclick="removerTurma(' + t.id + ')" title="Remover">&times;</button>';
    ul.appendChild(li);
  });
}

function renderTudoCadastro(){
  renderDiasToggle();
  renderProfDiasToggle();
  document.getElementById('input-slots').value = config.slots_por_dia;
  document.getElementById('turma-disc-rows').innerHTML = "";
  addDiscRow();
  renderListaProfessores();
  renderListaTurmas();
}

/* ======================= GERAR ESCALA (chama o Python) ======================= */
async function gerarEscalaUI(){
  const status = document.getElementById('status-geracao');
  if(professores.length===0 || turmas.length===0){
    status.textContent = "Cadastre ao menos 1 professor e 1 turma antes de gerar.";
    return;
  }
  status.textContent = "Gerando no backend Python...";
  const resp = await fetch('/api/gerar', {method:'POST'});
  const dados = await resp.json();
  if(dados.erro){ status.textContent = dados.erro; return; }

  escala = dados;
  status.textContent = "Pronto: " + escala.aulas.length + " aulas alocadas, " + escala.pendencias.length + " pendencia(s). Salvo em dados/escala.csv.";
  editando = false; edicaoAulas = null;
  mudarView('escala');
  montarSelectEntidade();
  renderResumo();
  renderGrade();
  renderPendencias();
}

/* ======================= VIEW: NAVEGACAO ======================= */
function mudarView(nome){
  document.getElementById('view-cadastro').classList.toggle('active', nome==='cadastro');
  document.getElementById('view-escala').classList.toggle('active', nome==='escala');
  document.getElementById('tab-btn-cadastro').classList.toggle('active', nome==='cadastro');
  document.getElementById('tab-btn-escala').classList.toggle('active', nome==='escala');

  const vazio = escala.aulas.length===0;
  document.getElementById('escala-vazia').style.display = vazio ? "block" : "none";
  document.getElementById('escala-conteudo').style.display = vazio ? "none" : "block";
}

function mudarModoEscala(modo){
  if(editando){
    alert("Finalize ou cancele a edicao antes de trocar de visao.");
    return;
  }
  modoEscala = modo;
  document.getElementById('sub-turma').classList.toggle('active', modo==='turma');
  document.getElementById('sub-prof').classList.toggle('active', modo==='professor');
  document.getElementById('btn-editar').disabled = (modo !== 'turma');
  montarSelectEntidade();
  renderGrade();
}

function montarSelectEntidade(){
  const sel = document.getElementById('select-entidade');
  sel.innerHTML = "";
  const lista = modoEscala==='turma' ? turmas : professores;
  lista.forEach(function(item){
    const opt = document.createElement('option');
    opt.value = item.id;
    opt.textContent = item.nome;
    sel.appendChild(opt);
  });
  document.getElementById('btn-editar').disabled = (modoEscala !== 'turma');
}

function renderResumo(){
  const bar = document.getElementById('resumo-bar');
  bar.innerHTML =
    '<div class="resumo-item">Aulas alocadas <br><b>' + escala.aulas.length + '</b></div>' +
    '<div class="resumo-item">Pendencias <br><b>' + escala.pendencias.length + '</b></div>' +
    '<div class="resumo-item">Professores <br><b>' + professores.length + '</b></div>' +
    '<div class="resumo-item">Turmas <br><b>' + turmas.length + '</b></div>';
}

/* ======================= GRADE (visualizacao + edicao) ======================= */
function renderGrade(){
  const sel = document.getElementById('select-entidade');
  const id = parseInt(sel.value);
  const table = document.getElementById('tabela-escala');
  if(isNaN(id)){ table.innerHTML = ""; return; }

  const fonteDados = editando ? edicaoAulas : escala.aulas;

  let aulasFiltradas;
  if(modoEscala === 'turma'){
    aulasFiltradas = fonteDados.filter(function(a){ return a.turma_id===id; });
  } else {
    aulasFiltradas = fonteDados.filter(function(a){ return a.professor_id===id; });
  }

  let thead = "<tr><th>Horario</th>" + config.dias_ativos.map(function(d){return "<th>"+d+"</th>";}).join("") + "</tr>";
  let rows = "";
  for(let slot=1; slot<=config.slots_por_dia; slot++){
    rows += '<tr><td class="slot-label">Aula ' + slot + '</td>';
    for(const dia of config.dias_ativos){
      const aula = aulasFiltradas.find(function(a){ return a.dia===dia && a.slot===slot; });
      if(editando && modoEscala==='turma'){
        rows += renderCelulaEdicao(id, dia, slot, aula);
      } else if(aula){
        const cor = corDisciplina(aula.disciplina);
        const sub = modoEscala==='turma' ? aula.professor_nome : aula.turma_nome;
        rows += '<td><div class="cell-block" style="background:' + cor.bg + '; color:' + cor.fg + ';">' +
                  '<div class="cell-disc">' + aula.disciplina + '</div>' +
                  '<div class="cell-sub">' + sub + '</div></div></td>';
      } else {
        rows += '<td></td>';
      }
    }
    rows += "</tr>";
  }
  table.innerHTML = thead + rows;
}

function renderCelulaEdicao(turmaId, dia, slot, aulaAtual){
  const turma = turmas.find(function(t){ return t.id===turmaId; });
  if(!turma) return '<td></td>';

  let optsDisc = '<option value="">&mdash;</option>';
  turma.disciplinas.forEach(function(d){
    const sel = (aulaAtual && aulaAtual.disciplina===d.nome) ? "selected" : "";
    optsDisc += '<option value="' + d.nome + '" ' + sel + '>' + d.nome + '</option>';
  });

  const discAtual = aulaAtual ? aulaAtual.disciplina : "";
  const candidatos = discAtual ? professores.filter(function(p){ return p.disciplinas.indexOf(discAtual) !== -1; }) : [];
  let optsProf = '';
  candidatos.forEach(function(p){
    const sel = (aulaAtual && aulaAtual.professor_id===p.id) ? "selected" : "";
    optsProf += '<option value="' + p.id + '" ' + sel + '>' + p.nome + '</option>';
  });
  if(candidatos.length===0) optsProf = '<option value="">(sem prof. apto)</option>';

  const onDisc = "editarCelulaDisciplina(" + turmaId + ",'" + dia + "'," + slot + ",this.value)";
  const onProf = "editarCelulaProfessor(" + turmaId + ",'" + dia + "'," + slot + ",this.value)";

  return '<td><div class="cell-edit">' +
    '<select onchange="' + onDisc + '">' + optsDisc + '</select>' +
    (discAtual ? '<select onchange="' + onProf + '">' + optsProf + '</select>' : '') +
    '</div></td>';
}

/* ======================= EDICAO DA ESCALA ======================= */
function alternarEdicao(){
  if(modoEscala !== 'turma'){
    alert('A edicao esta disponivel apenas na visao "Por turma".');
    return;
  }
  editando = !editando;
  if(editando){
    edicaoAulas = JSON.parse(JSON.stringify(escala.aulas));
  }
  document.getElementById('btn-editar').classList.toggle('is-active', editando);
  document.getElementById('btn-editar').textContent = editando ? "Editando..." : "Editar escala";
  document.getElementById('edicao-bar').style.display = editando ? "flex" : "none";
  document.getElementById('sub-prof').disabled = editando;
  renderGrade();
}

function cancelarEdicao(){
  editando = false;
  edicaoAulas = null;
  document.getElementById('btn-editar').classList.remove('is-active');
  document.getElementById('btn-editar').textContent = "Editar escala";
  document.getElementById('edicao-bar').style.display = "none";
  document.getElementById('sub-prof').disabled = false;
  renderGrade();
}

function editarCelulaDisciplina(turmaId, dia, slot, novaDisciplina){
  const turma = turmas.find(function(t){ return t.id===turmaId; });
  edicaoAulas = edicaoAulas.filter(function(a){
    return !(a.turma_id===turmaId && a.dia===dia && a.slot===slot);
  });
  if(novaDisciplina){
    const candidatos = professores.filter(function(p){ return p.disciplinas.indexOf(novaDisciplina) !== -1; });
    if(candidatos.length===0){
      alert('Nenhum professor cadastrado leciona "' + novaDisciplina + '". Cadastre um professor apto primeiro.');
    } else {
      const prof = candidatos[0];
      edicaoAulas.push({
        dia:dia, slot:slot, turma_id:turmaId, turma_nome:turma.nome,
        disciplina:novaDisciplina, professor_id:prof.id, professor_nome:prof.nome
      });
    }
  }
  renderGrade();
}

function editarCelulaProfessor(turmaId, dia, slot, novoProfessorId){
  const aula = edicaoAulas.find(function(a){
    return a.turma_id===turmaId && a.dia===dia && a.slot===slot;
  });
  if(!aula) return;
  const prof = professores.find(function(p){ return p.id===parseInt(novoProfessorId); });
  if(!prof) return;
  aula.professor_id = prof.id;
  aula.professor_nome = prof.nome;
}

async function salvarEdicao(){
  try {
    // Desabilita o botão para evitar cliques múltiplos
    const btnSalvar = document.querySelector('#edicao-bar .btn-primary');
    if(btnSalvar) btnSalvar.disabled = true;

    console.log('🔍 DEBUG: Iniciando salvarEdicao()');
    console.log('🔍 DEBUG: edicaoAulas =', edicaoAulas);
    console.log('🔍 DEBUG: Número de aulas:', edicaoAulas ? edicaoAulas.length : 0);

    if(!edicaoAulas || edicaoAulas.length === 0){
      alert('⚠️ Nenhuma aula para salvar!');
      if(btnSalvar) btnSalvar.disabled = false;
      return;
    }

    const payload = {aulas: edicaoAulas};
    console.log('🔍 DEBUG: Enviando payload:', JSON.stringify(payload).substring(0, 200) + '...');

    const resp = await fetch('/api/escala', {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify(payload)
    });

    console.log('🔍 DEBUG: Status da resposta:', resp.status);

    if (!resp.ok) {
      const errorText = await resp.text();
      console.error('🔍 DEBUG: Erro do servidor:', errorText);
      throw new Error('Erro ao salvar (HTTP ' + resp.status + '): ' + errorText);
    }

    const dados = await resp.json();
    console.log('🔍 DEBUG: Resposta do servidor:', dados);

    if(dados.erro){
      alert('❌ Erro ao salvar edição: ' + dados.erro);
      if(btnSalvar) btnSalvar.disabled = false;
      return;
    }

    // Atualiza escala com as mudanças
    escala.aulas = edicaoAulas;
    escala.pendencias = dados.pendencias || [];

    console.log('✅ DEBUG: Escala atualizada com sucesso');

    // Sai do modo de edição
    editando = false;
    edicaoAulas = null;
    document.getElementById('btn-editar').classList.remove('is-active');
    document.getElementById('btn-editar').textContent = "Editar escala";
    document.getElementById('edicao-bar').style.display = "none";
    document.getElementById('sub-prof').disabled = false;

    // Renderiza tudo atualizado
    renderResumo();
    renderGrade();
    renderAvisos(dados.avisos || []);
    renderPendencias();

    alert('✓ Edição salva com sucesso! (' + escala.aulas.length + ' aulas alocadas)');
  } catch(e) {
    console.error('❌ ERRO:', e);
    alert('⚠️ Erro ao salvar: ' + e.message + '\n\nVerifique o console do navegador (F12) para mais detalhes.');
    const btnSalvar = document.querySelector('#edicao-bar .btn-primary');
    if(btnSalvar) btnSalvar.disabled = false;
  }
}

function renderAvisos(avisos){
  const cont = document.getElementById('avisos-container');
  if(!avisos || avisos.length===0){ cont.innerHTML = ""; return; }
  const itens = avisos.map(function(a){ return '<li>' + a + '</li>'; }).join("");
  cont.innerHTML = '<div class="pend-box aviso"><h3>Edicao salva, mas com avisos</h3><ul>' + itens + '</ul></div>';
}

function renderPendencias(){
  const cont = document.getElementById('pend-container');
  if(!escala.pendencias || escala.pendencias.length===0){ cont.innerHTML = ""; return; }
  const itens = escala.pendencias.map(function(p){
    return '<li><b>' + p.turma + '</b> &middot; ' + p.disciplina + ' &mdash; ' + p.motivo + '</li>';
  }).join("");
  cont.innerHTML = '<div class="pend-box"><h3>Nao foi possivel alocar todas as aulas</h3><ul>' + itens + '</ul></div>';
}

/* ======================= INIT ======================= */
carregarEstado();

/* =====================================================================
   IA GENERATIVA — funções do painel ✦ IA
   ===================================================================== */

// ── Helpers de UI ────────────────────────────────────────────────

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

function iaExibirErro(msg) {
  iaExibirResultado('Erro', msg);
}

function copiarResultado() {
  const texto = document.getElementById('ia-resultado-corpo').textContent;
  navigator.clipboard.writeText(texto).then(function() {
    const btn = document.querySelector('.ia-copy-btn');
    const orig = btn.textContent;
    btn.textContent = '✓ Copiado';
    setTimeout(function() { btn.textContent = orig; }, 2000);
  });
}

// Atualiza o select de pendências toda vez que a view de IA abre
function atualizarSelectPendencias() {
  const sel = document.getElementById('ia-pend-select');
  const form = document.getElementById('ia-suggest-form');
  if (!escala.pendencias || escala.pendencias.length === 0) {
    form.style.display = 'none';
    return;
  }
  form.style.display = 'block';
  sel.innerHTML = '<option value="">Selecione uma pendência...</option>';
  escala.pendencias.forEach(function(p) {
    const opt = document.createElement('option');
    opt.value = p.turma + '||' + p.disciplina;
    opt.textContent = p.turma + ' — ' + p.disciplina;
    sel.appendChild(opt);
  });
}

// Sobrescreve mudarView para chamar atualizarSelectPendencias ao entrar na aba IA
const _mudarViewOriginal = mudarView;
mudarView = function(view) {
  _mudarViewOriginal(view);
  if (view === 'ia') atualizarSelectPendencias();
};

// ── Ações principais ─────────────────────────────────────────────

async function iaAnalisar() {
  iaIniciarLoading('Analisando escala…');
  try {
    const resp = await fetch('/api/ia/analisar', { method: 'POST' });
    const dados = await resp.json();
    iaExibirResultado('✦ Análise da Escala', dados.resposta || dados.erro);
  } catch(e) {
    iaExibirErro('Falha de conexão: ' + e.message);
  }
}

async function iaExplicarPendencias() {
  iaIniciarLoading('Explicando pendências…');
  try {
    const resp = await fetch('/api/ia/pendencias', { method: 'POST' });
    const dados = await resp.json();
    iaExibirResultado('⚠️ Explicação das Pendências', dados.resposta || dados.erro);
  } catch(e) {
    iaExibirErro('Falha de conexão: ' + e.message);
  }
}

async function iaRelatorio() {
  iaIniciarLoading('Gerando relatório executivo…');
  try {
    const resp = await fetch('/api/ia/relatorio', { method: 'POST' });
    const dados = await resp.json();
    iaExibirResultado('📋 Relatório Executivo', dados.resposta || dados.erro);
  } catch(e) {
    iaExibirErro('Falha de conexão: ' + e.message);
  }
}

async function iaSugerirProfessor() {
  const val = document.getElementById('ia-pend-select').value;
  if (!val) { alert('Selecione uma pendência primeiro.'); return; }
  const partes = val.split('||');
  iaIniciarLoading('Elaborando sugestão…');
  try {
    const resp = await fetch('/api/ia/sugerir-professor', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ turma: partes[0], disciplina: partes[1] })
    });
    const dados = await resp.json();
    iaExibirResultado('👤 Sugestão de Professor', dados.resposta || dados.erro);
  } catch(e) {
    iaExibirErro('Falha de conexão: ' + e.message);
  }
}

// ── Chat ─────────────────────────────────────────────────────────

function _iaAdicionarMsg(texto, tipo) {
  const msgs = document.getElementById('ia-chat-msgs');
  const div = document.createElement('div');
  div.className = 'ia-msg ia-msg-' + tipo;
  const bubble = document.createElement('div');
  bubble.className = 'ia-msg-bubble';
  bubble.textContent = texto;
  div.appendChild(bubble);
  msgs.appendChild(div);
  msgs.scrollTop = msgs.scrollHeight;
  return div;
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

async function iaChat() {
  const input = document.getElementById('ia-chat-input');
  const pergunta = input.value.trim();
  if (!pergunta) return;

  input.value = '';
  input.disabled = true;
  _iaAdicionarMsg(pergunta, 'user');
  _iaAdicionarTyping();

  try {
    const resp = await fetch('/api/ia/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mensagem: pergunta })
    });
    const dados = await resp.json();
    _iaRemoverTyping();
    _iaAdicionarMsg(dados.resposta || dados.erro, 'bot');
  } catch(e) {
    _iaRemoverTyping();
    _iaAdicionarMsg('⚠️ Falha de conexão: ' + e.message, 'bot');
  } finally {
    input.disabled = false;
    input.focus();
  }
}

async function iaLimparChat() {
  await fetch('/api/ia/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ limpar: true, mensagem: '' })
  });
  const msgs = document.getElementById('ia-chat-msgs');
  msgs.innerHTML = '<div class="ia-msg ia-msg-bot"><div class="ia-msg-bubble">Conversa reiniciada! Como posso ajudar?</div></div>';
}
