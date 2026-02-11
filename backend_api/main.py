from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
import cv2
import numpy as np
import sys
import os
import sqlite3
import hashlib

DB_NAME = "users.db"

# --- 1. Database Setup ---
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (username TEXT PRIMARY KEY, password TEXT)''')
    conn.commit()
    conn.close()

init_db()

def hash_password(password: str):
    return hashlib.sha256(password.encode()).hexdigest()

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

# --- 2. Model Loading ---
from models.landmark_predictor_v2 import LandmarkPredictorV2

from models.gesture_detector import GestureDetector

class UserAuth(BaseModel):
    username: str
    password: str

class Frame(BaseModel):
    landmarks: List[List[float]]

class GesturePayload(BaseModel):
    frames: List[Frame]

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 3. Auth Endpoints ---
@app.post("/register")
async def register(user: UserAuth):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        hashed = hash_password(user.password)
        c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (user.username, hashed))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=400, detail="Usuario ya existe")
    
    conn.close()
    return {"message": "Usuario creado exitosamente"}

@app.post("/login")
async def login(user: UserAuth):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    hashed = hash_password(user.password)
    c.execute("SELECT * FROM users WHERE username=? AND password=?", (user.username, hashed))
    result = c.fetchone()
    conn.close()
    
    if result:
        return {"message": "Login exitoso", "username": user.username}
    else:
        raise HTTPException(status_code=401, detail="Credenciales incorrectas")

# --- 4. Initialize AI Models ---
try:
    predictor = LandmarkPredictorV2()
    print("=" * 60)
    print("Backend Sign Language API iniciando...")
    print(f"Usando modelo de landmarks v2: {predictor.version}")
    print(f"   Clases detectadas (estáticas): {', '.join(predictor.obtener_clases())}")
except Exception as e:
    print(f"FATAL: No se pudo inicializar el predictor de landmarks: {e}")
    predictor = None

try:
    gesture_detector = GestureDetector()
    print(f"Usando detector de gestos para J y Z.")
    print("=" * 60)
except Exception as e:
    print(f"ERROR: No se pudo inicializar el detector de gestos: {e}")
    gesture_detector = None


@app.get("/")
def root():
    return {
        "message": "Backend FastAPI funcionando",
        "status": "ready" if predictor and gesture_detector else "error"
    }

@app.post("/predict")
async def predict(image: UploadFile = File(None), target: str = Form(None)):
    """
    Endpoint para predecir signos de lenguaje usando el modelo de landmarks.
    Acepta multipart/form-data con:
    - image: Imagen capturada
    - target: Letra esperada (A-Z) - se usa para comparación
    """
    if not predictor:
        raise HTTPException(status_code=500, detail="El modelo no está cargado.")

    try:
        if not image or not target:
            return {
                "prediction": None,
                "confidence": 0,
                "result": "error",
                "message": "Faltan parámetros: image y target",
                "top_predictions": []
            }
        
        # Leer la imagen
        contents = await image.read()
        if not contents:
            return {
                "prediction": None,
                "confidence": 0,
                "result": "no-detection",
                "message": "Imagen vacía",
                "top_predictions": []
            }
        
        nparr = np.frombuffer(contents, np.uint8)
        imagen = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if imagen is None:
            return {
                "prediction": None,
                "confidence": 0,
                "result": "no-detection",
                "message": "No se pudo decodificar la imagen",
                "top_predictions": []
            }
        
        # ✅ PREDECIR USANDO EL MODELO DE LANDMARKS
        letra_predicha, confianza, _ = predictor.predecir(imagen, umbral_confianza=0.3)
        top_predicciones = predictor.obtener_top_predicciones(imagen, top_n=3)

        if letra_predicha is None:
            print(f"⚠️ Sin detección clara (Confianza < 30%)")
            return {
                "prediction": None,
                "confidence": float(confianza),
                "result": "no-detection",
                "message": "No se detectó una seña con suficiente confianza.",
                "top_predictions": top_predicciones
            }
        
        # Determinar si la predicción coincide con el objetivo
        es_correcto = letra_predicha.upper() == target.upper()
        resultado_final = "ok" if es_correcto else "no"
        
        print(f"🎯 Target: {target} | 🤖 Predicción: {letra_predicha} ({confianza:.1%}) -> {resultado_final.upper()}")
        
        return {
            "prediction": letra_predicha,
            "confidence": float(confianza),
            "result": resultado_final,
            "message": f"Predicción: {letra_predicha} con {confianza:.1%} de confianza.",
            "top_predictions": top_predicciones
        }
        
    except Exception as e:
        print(f"❌ Error en predicción: {e}")
        return {
            "prediction": None,
            "confidence": 0,
            "result": "error",
            "message": f"Error: {str(e)}",
            "top_predictions": []
        }

@app.post("/predict_gesture")
async def predict_gesture(payload: GesturePayload):
    """
    Endpoint para predecir gestos dinámicos (J, Z).
    Recibe un payload JSON con una lista de frames.
    """
    if not gesture_detector:
        raise HTTPException(status_code=500, detail="El detector de gestos no está cargado.")

    frames = payload.frames
    if not frames or len(frames) < 10:
        raise HTTPException(status_code=400, detail="Se requieren al menos 10 frames para la predicción.")

    # Limpiar y preparar el detector para una nueva secuencia
    gesture_detector.reset()

    # Simular la actualización en tiempo real
    for frame_data in frames:
        # Reconstruir un objeto compatible para el método update
        class MockHandLandmarks:
            class MockLandmark:
                def __init__(self, x, y, z):
                    self.x = x
                    self.y = y
                    self.z = z
            
            def __init__(self, landmarks_list):
                self.landmark = [self.MockLandmark(lm[0], lm[1], lm[2]) for lm in landmarks_list]

        mock_landmarks = MockHandLandmarks(frame_data.landmarks)
        gesture_detector.update(mock_landmarks)

    # Realizar la predicción final con la secuencia completa
    prediction, confidence = gesture_detector.detect_from_buffer()

    if prediction:
        return {
            "prediction": prediction,
            "confidence": float(confidence),
            "result": "ok"
        }
    else:
        return {
            "prediction": None,
            "confidence": 0,
            "result": "no-detection",
            "message": "No se reconoció un gesto de J o Z."
        }

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8000)
