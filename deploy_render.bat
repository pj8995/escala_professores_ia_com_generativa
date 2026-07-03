@echo off
REM Script para fazer deploy no Render via GitHub
REM Execute este arquivo na raiz do projeto

echo.
echo ================================
echo  DEPLOY ESCALA IA - RENDER.COM
echo ================================
echo.

REM Verificar se Git está instalado
git --version >nul 2>&1
if errorlevel 1 (
    echo Erro: Git não instalado. Baixe em https://git-scm.com
    pause
    exit /b 1
)

REM Inicializar Git (se necessário)
if not exist .git (
    echo Inicializando Git...
    git init
    git add .
    git commit -m "Initial commit: escala de professores com IA"
    git branch -M main
)

REM Pedir URL do repositório GitHub
echo.
echo Digite a URL do seu repositório GitHub:
echo (exemplo: https://github.com/seu_usuario/escala-ia-com-generativa.git)
set /p REPO_URL=URL:

REM Adicionar remote (se não existir)
git remote get-url origin >nul 2>&1
if errorlevel 1 (
    echo Adicionando repositório remoto...
    git remote add origin %REPO_URL%
)

REM Fazer push
echo.
echo Enviando código para GitHub...
git add .
git commit -m "Update: deploy configuration" || echo Nada novo para enviar
git push -u origin main

echo.
echo ================================
echo PRÓXIMAS ETAPAS:
echo ================================
echo.
echo 1. Acesse https://render.com
echo 2. Faça login com sua conta do GitHub
echo 3. Clique em "New +" → "Web Service"
echo 4. Selecione este repositório
echo 5. Configure conforme GUIA_RENDER.md
echo.
echo Deploy iniciado! Verifique em render.com
echo.
pause
