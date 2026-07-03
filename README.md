# Escala de Professores e Turmas — Python + Tela + CSV

Aplicação web onde a **tela (HTML/JS)** e o **backend em Python (Flask)**
ficam interligados: a tela nunca calcula nada sozinha — ela só pede para
o Python (cadastrar, gerar escala, salvar edição), e o Python lê/grava
tudo em arquivos **CSV** dentro de `dados/`. Ao abrir a página, ela lê o
CSV e mostra a última escala já gerada, com opção de editar.

## Como rodar

Requer Python 3.8+ e Flask.

```bash
pip install flask
python3 app.py
```

Depois abra no navegador: **http://localhost:5000**

## Estrutura do projeto

```
escala_app/
├── app.py                 # Backend Flask: rotas da API
├── armazenamento.py        # Leitura/gravação dos CSVs (a "fonte da verdade")
├── motor/
│   ├── regras.py            # Regras/restrições unitárias (bottom-up)
│   └── alocador.py          # Algoritmo de alocação (backtracking)
├── templates/
│   └── index.html           # Estrutura da tela
├── static/
│   ├── styles.css           # Visual
│   └── app.js                # Lógica da tela: fala com a API via fetch()
└── dados/                  # CSVs (a "memória" do sistema)
    ├── professores.csv
    ├── turmas.csv
    ├── config.csv           # dias letivos / aulas por dia
    ├── escala.csv           # última escala gerada/editada
    └── pendencias.csv       # aulas que não puderam ser alocadas
```

## Como tela e Python ficam interligados

| Ação na tela | Rota chamada | Efeito no Python/CSV |
|---|---|---|
| Abrir a página | `GET /api/estado` | Lê todos os CSVs e devolve o estado completo |
| Adicionar professor | `POST /api/professores` | Grava em `professores.csv` |
| Adicionar turma | `POST /api/turmas` | Grava em `turmas.csv` |
| Mudar dias/aulas por dia | `POST /api/config` | Grava em `config.csv` |
| "Gerar escala" | `POST /api/gerar` | Roda o algoritmo (`motor/alocador.py`) e grava em `escala.csv` + `pendencias.csv` |
| "Editar escala" → "Salvar edição" | `POST /api/escala` | Sobrescreve `escala.csv` com a versão editada manualmente |
| "Baixar CSV" | `GET /download/escala` | Baixa o arquivo `escala.csv` atual |

Ou seja: **o CSV é sempre a fonte de verdade**. Se você fechar o
navegador, editar o CSV manualmente, ou reiniciar o servidor, a próxima
vez que a tela for aberta ela vai carregar exatamente o que está salvo
nos arquivos.

## Editando a escala na tela

1. Vá à aba **Escala** e fique na visão **"Por turma"**.
2. Clique em **"Editar escala"**.
3. Cada aula vira dois seletores: disciplina e professor. Escolher
   "—" na disciplina apaga aquele horário.
4. Clique em **"Salvar edição"**. O backend valida (conflitos de
   horário, carga horária, especialidade) e mostra avisos — mas salva
   mesmo assim, pois quem decide é o usuário.

## Regras aplicadas pelo algoritmo

1. Professor só leciona disciplinas para as quais está habilitado.
2. Professor só é alocado em dias nos quais está disponível.
3. Professor não pode estar em duas aulas no mesmo horário.
4. Turma não pode ter duas aulas no mesmo horário.
5. Professor não pode ultrapassar a carga horária máxima semanal.

## Sobre as metodologias (Top-Down / Bottom-Up)

- **Top-Down**: a estrutura de pastas reflete a arquitetura geral
  pensada primeiro (Cadastro → API + CSV; Regras → `motor/regras.py`;
  Geração → `motor/alocador.py`; Tela → `templates/` + `static/`).
- **Bottom-Up**: dentro de `motor/regras.py`, cada função valida uma
  única restrição. Essas funções são compostas em `validar_alocacao()`,
  usada pelo algoritmo de backtracking em `motor/alocador.py` — o
  caminho "de baixo para cima" do projeto.

## Prompts utilizados para criação do App
- **1° Prompt**: Monte o seguinte projeto: uma aplicação que monte escalas de professores e turmas utilizando as metodologias top-down e bottom-up.
- **2° Prompt**: Gere uma tela mostrando a escala gerada e permita inserir os professores, dias de aula e turmas
- **2° Prompt**: Não substitua o python pelo html, integre os dois, além dos resultados mostrados em tela, os armazene em um csv e o carregue a cada inicialização mostrando a escala gerada anteriormente permitindo a edição da escala e inclusão de novos itens
## Aplicação gerada com Claude Ai Sonnet 5 com esforço médio