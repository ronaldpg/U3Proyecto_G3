# ================================================
# INSTALADOR GLOBAL - UKURASCHOOL
# Un solo entorno virtual para TODO el proyecto
# ================================================

Write-Host "================================================" -ForegroundColor Cyan
Write-Host "INSTALADOR GLOBAL (UN ENTORNO PARA TODO)" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# Verificar versión de Python
Write-Host "[INFO] Verificando versión de Python..." -ForegroundColor Yellow
$pythonVersion = python --version 2>&1
Write-Host "[INFO] $pythonVersion" -ForegroundColor White

# Obtener directorio raíz del proyecto
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Write-Host "[INFO] Directorio del proyecto: $projectRoot" -ForegroundColor Yellow
Write-Host ""

# ================================================
# CREAR ENTORNO VIRTUAL GLOBAL
# ================================================
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "CREANDO ENTORNO VIRTUAL GLOBAL" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan

Set-Location $projectRoot

if (Test-Path ".venv") {
    Write-Host "[INFO] Eliminando entorno anterior..." -ForegroundColor Yellow
    Remove-Item -Recurse -Force .venv
}

Write-Host "[INFO] Creando entorno virtual en la raiz..." -ForegroundColor Yellow
python -m venv .venv
Write-Host "[OK] Entorno virtual creado en: $projectRoot\.venv" -ForegroundColor Green

Write-Host ""
Write-Host "[INFO] Activando entorno virtual..." -ForegroundColor Yellow
& .\.venv\Scripts\Activate.ps1

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "ACTUALIZANDO PIP Y HERRAMIENTAS" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan

python -m pip install --upgrade pip setuptools wheel

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "INSTALANDO TODAS LAS DEPENDENCIAS" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "[ADVERTENCIA] TensorFlow puede tardar 5-10 minutos..." -ForegroundColor Yellow
Write-Host ""

# Crear constraints file para asegurar numpy correcto
$constraintsFile = Join-Path $projectRoot "constraints.txt"

# PASO 1: Instalar ML Stack primero CON constraints
Write-Host "[1/5] Instalando NumPy y TensorFlow (con constraints)..." -ForegroundColor Yellow
python -m pip install tensorflow==2.13.0 numpy==1.24.3 --constraint $constraintsFile --no-cache-dir -q

# Verificar que numpy no fue actualizado
Write-Host "[VERIFICACION] Comprobando numpy..." -ForegroundColor Cyan
$numpyVersion = python -c "import numpy; print(numpy.__version__)"
if ($numpyVersion -eq "1.24.3") {
    Write-Host "[OK] NumPy version correcta: $numpyVersion" -ForegroundColor Green
} else {
    Write-Host "[ADVERTENCIA] NumPy actualizado a: $numpyVersion (esperado 1.24.3)" -ForegroundColor Yellow
    Write-Host "[CORRIGIENDO] Reinstalando numpy==1.24.3..." -ForegroundColor Yellow
    python -m pip install numpy==1.24.3 --force-reinstall --no-cache-dir -q
}

Write-Host "[2/5] Instalando scikit-learn..." -ForegroundColor Yellow
python -m pip install scikit-learn==1.3.0 --constraint $constraintsFile -q

Write-Host "[3/5] Instalando MediaPipe..." -ForegroundColor Yellow
python -m pip install mediapipe==0.10.5 --constraint $constraintsFile -q

Write-Host "[4/5] Instalando datos y herramientas..." -ForegroundColor Yellow
python -m pip install pandas==2.0.3 opencv-python==4.8.0.76 pillow==10.0.0 --constraint $constraintsFile -q

Write-Host "[5/5] Instalando APIs y utilidades..." -ForegroundColor Yellow
python -m pip install flask==2.3.3 flask-cors==4.0.0 fastapi uvicorn python-multipart matplotlib==3.7.2 seaborn==0.12.2 joblib tqdm --constraint $constraintsFile -q

Write-Host ""
Write-Host "================================================" -ForegroundColor Green
Write-Host "[OK] TODAS LAS DEPENDENCIAS INSTALADAS" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Green
Write-Host ""

# ================================================
# INSTALAR DEPENDENCIAS DE FRONTEND (npm)
# ================================================
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "INSTALANDO DEPENDENCIAS DE FRONTEND" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan

$frontendPath = Join-Path $projectRoot "frontend_web"
Set-Location $frontendPath

Write-Host "[INFO] Verificando Node.js..." -ForegroundColor Yellow
try {
    $nodeVersion = node --version
    $npmVersion = npm --version
    Write-Host "[OK] Node.js: $nodeVersion" -ForegroundColor Green
    Write-Host "[OK] npm: $npmVersion" -ForegroundColor Green
} catch {
    Write-Host "[ERROR] Node.js no esta instalado" -ForegroundColor Red
    Write-Host "[INFO] Descarga desde: https://nodejs.org/" -ForegroundColor Yellow
    exit 1
}

Write-Host "[INFO] Instalando dependencias del frontend..." -ForegroundColor Yellow
npm install

Write-Host ""
Write-Host "================================================" -ForegroundColor Green
Write-Host "[OK] INSTALACION COMPLETADA" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Green
Write-Host ""

Write-Host "COMO USAR EL ENTORNO GLOBAL:" -ForegroundColor Cyan
Write-Host ""
Write-Host "1. ACTIVAR el entorno (SOLO UNA VEZ):" -ForegroundColor Yellow
Write-Host "   .\.venv\Scripts\Activate.ps1" -ForegroundColor White
Write-Host ""
Write-Host "2. EJECUTAR BACKEND:" -ForegroundColor Yellow
Write-Host "   cd backend_api" -ForegroundColor White
Write-Host "   python main.py" -ForegroundColor White
Write-Host ""
Write-Host "3. EJECUTAR SERVICIO IA:" -ForegroundColor Yellow
Write-Host "   cd ia-service" -ForegroundColor White
Write-Host "   python api/app.py" -ForegroundColor White
Write-Host ""
Write-Host "4. EJECUTAR FRONTEND:" -ForegroundColor Yellow
Write-Host "   cd frontend_web" -ForegroundColor White
Write-Host "   npm run dev" -ForegroundColor White
Write-Host ""
Write-Host "URLs de acceso:" -ForegroundColor Cyan
Write-Host "   Backend:   http://0.0.0.0:8000" -ForegroundColor White
Write-Host "   Frontend:  http://localhost:5173" -ForegroundColor White
Write-Host ""
Write-Host "Para DEACTIVAR el entorno:" -ForegroundColor Yellow
Write-Host "   deactivate" -ForegroundColor White
Write-Host ""
Write-Host "================================================" -ForegroundColor Green
