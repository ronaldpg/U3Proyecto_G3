# UkuraSchool - Sistema de Aprendizaje de Lenguaje de Señas

UkuraSchool es una plataforma interactiva que utiliza Inteligencia Artificial (MediaPipe) para enseñar el alfabeto de señas en tiempo real. Este documento detalla paso a paso cómo preparar el entorno, instalar las dependencias y ejecutar el sistema correctamente.

---

## 1. Instalación de Herramientas Previas (Requisitos)

Antes de instalar el proyecto, asegúrate de tener instaladas las siguientes herramientas base en tu sistema operativo:

### A. Python (Para el Backend y la IA)
El sistema requiere Python para ejecutar los modelos de Inteligencia Artificial.
1. **Descargar**: Ve a [python.org/downloads](https://www.python.org/downloads/) y descarga la versión **3.10.x** o **3.11.x**.
   > **Importante**: No uses versiones muy antiguas (2.x) ni excesivamente nuevas (3.13+) si causan conflictos con TensorFlow. La 3.10 es la más estable para este proyecto.
2. **Instalar**: Ejecuta el instalador.
   > **CRÍTICO**: En la primera pantalla de instalación, asegúrate de marcar la casilla **"Add Python to PATH"**. Esto permitirá usar el comando `python` desde la terminal.

### B. Node.js (Para el Frontend Web)
La interfaz web está construida en React y requiere Node.js.
1. **Descargar**: Ve a [nodejs.org](https://nodejs.org/) y descarga la versión **LTS (Long Term Support)** (actualmente la v18 o v20).
2. **Instalar**: Sigue los pasos predeterminados del instalador (Siguiente, Siguiente...).

### C. Visual Studio Code (Opcional pero recomendado)
Es el editor de código recomendado y tiene una terminal integrada muy útil.
1. Descárgalo en [code.visualstudio.com](https://code.visualstudio.com/).

---

## 2. Instalación del Sistema (Dependencias)

Una vez instaladas las herramientas base, procede a configurar el proyecto. Hemos incluido un script automatizado para facilitar esto.

### Paso 1: Abrir el Proyecto
Abre la carpeta `U3Proyecto_G3` en Visual Studio Code o abre una terminal de PowerShell en esa ubicación.

### Paso 2: Ejecutar el Instalador Global
Este script creará un entorno virtual aislado (para no mezclar librerías con tu sistema) e instalará todo lo necesario tanto para el Backend como para el Frontend.

En la terminal de PowerShell, ejecuta:

```powershell
.\install-global.ps1
```

**¿Qué hace este script?**
1. Crea una carpeta `.venv` (Entorno Virtual de Python).
2. Actualiza `pip` (el gestor de paquetes de Python).
3. Instala las librerías de IA: `tensorflow`, `mediapipe`, `numpy`, `opencv-python`, `scikit-learn`, `fastapi`, entre otras.
4. Entra a la carpeta `frontend_web` y ejecuta `npm install` para descargar las librerías de React.

*Este proceso puede tardar entre 5 y 10 minutos dependiendo de tu conexión a internet.*

---

## 3. Ejecución Correcta del Sistema

Para usar UkuraSchool, necesitas mantener dos procesos ejecutándose simultáneamente: el **Servidor Backend** (que procesa la IA) y el **Servidor Frontend** (que muestra la página web).

Te recomendamos usar **dos terminales separadas**.

### Terminal 1: Backend (API de Inteligencia Artificial)

1. **Asegúrate de estar en la raíz del proyecto**.
2. **Activa el entorno virtual** (si acabas de abrir la terminal):
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
   *(Verás que aparece `(.venv)` al principio de la línea de comandos)*.

3. **Inicia el servidor**:
   ```powershell
   cd backend_api
   python main.py
   ```
   
   **Si todo es correcto, verás mensajes como:**
   ```
   Backend Sign Language API iniciando...
   Usando modelo de landmarks v2...
   INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
   ```
   *Deja esta terminal abierta.*

### Terminal 2: Frontend (Aplicación Web)

1. Abre una **nueva terminal** (En VS Code: Terminal -> New Terminal).
2. **Navega a la carpeta del frontend**:
   ```powershell
   cd frontend_web
   ```
3. **Inicia la aplicación**:
   ```powershell
   npm run dev
   ```

   **Verás un mensaje como:**
   ```
     VITE v4.4.9  ready in 521 ms

     ➜  Local:   http://localhost:5173/
     ➜  Network: use --host to expose
   ```

### Paso Final: Usar la Aplicación
Abre tu navegador web (Chrome, Edge, Firefox) e ingresa a:
👉 **http://localhost:5173**

---

## Solución de Problemas Comunes

- **Error "La ejecución de scripts está deshabilitada..." en PowerShell**:
  Abre PowerShell como Administrador y ejecuta: `Set-ExecutionPolicy RemoteSigned`. Luego intenta activar el entorno de nuevo.

- **Error "Module not found" en Python**:
  Asegúrate de haber activado el entorno virtual (`.\.venv\Scripts\Activate.ps1`) antes de ejecutar `main.py`.

- **La cámara no enciende**:
  Asegúrate de que tu navegador tenga permisos para acceder a la cámara y que ninguna otra aplicación (como Zoom o Teams) la esté usando.
