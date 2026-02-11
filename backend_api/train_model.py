"""
Script para entrenar un modelo de clasificación de Lenguaje de Señas
usando el dataset en training_data/
"""

import os
import cv2
import numpy as np
import pickle
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
import joblib

# Rutas
TRAINING_DATA_PATH = "../training_data"
MODEL_SAVE_PATH = "../ia_service/models/sign_language_model.pkl"
SCALER_SAVE_PATH = "../ia_service/models/sign_language_scaler.pkl"

def extract_features(image_path):
    """
    Extrae características de una imagen:
    - Histograma de grayscale
    - Momentos de Hu
    - Varianza y media
    """
    try:
        # Leer imagen
        img = cv2.imread(str(image_path))
        if img is None:
            return None
        
        # Redimensionar a tamaño fijo
        img = cv2.resize(img, (64, 64))
        
        # Convertir a escala de grises
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Detección de bordes (Canny)
        edges = cv2.Canny(gray, 50, 150)
        
        # Calcular características
        features = []
        
        # 1. Histograma de grayscale (16 bins)
        hist = cv2.calcHist([gray], [0], None, [16], [0, 256])
        features.extend(hist.flatten())
        
        # 2. Momentos de Hu
        moments = cv2.HuMoments(cv2.moments(edges))
        features.extend(moments.flatten())
        
        # 3. Varianza y media del canal gris
        features.append(np.var(gray))
        features.append(np.mean(gray))
        
        # 4. Conteo de píxeles de borde
        edge_count = cv2.countNonZero(edges)
        features.append(edge_count)
        
        # 5. Características de simetría y compacidad (NUEVAS - para mejor discriminación)
        # Simetría horizontal
        h, w = gray.shape
        left_half = np.sum(edges[:, :w//2])
        right_half = np.sum(edges[:, w//2:])
        symmetry = min(left_half, right_half) / (max(left_half, right_half) + 1)
        features.append(symmetry)
        
        # Compacidad (perímetro² / área)
        if edge_count > 0:
            perimeter = edge_count
            area = cv2.countNonZero(cv2.threshold(gray, 50, 255, cv2.THRESH_BINARY)[1])
            if area > 0:
                compactness = (perimeter ** 2) / (area + 1)
                features.append(min(compactness, 100))  # Normalizar
            else:
                features.append(0)
        else:
            features.append(0)
        
        return np.array(features, dtype=np.float32)
        
    except Exception as e:
        print(f"Error extrayendo features de {image_path}: {e}")
        return None

def train_model():
    """
    Entrena un modelo RandomForest con todas las imágenes
    """
    print("=" * 60)
    print("🚀 Iniciando entrenamiento del modelo")
    print("=" * 60)
    
    X_train = []
    y_train = []
    
    training_path = Path(TRAINING_DATA_PATH)
    
    # Recorrer todas las carpetas (A-Z)
    for letter_folder in sorted(training_path.iterdir()):
        if not letter_folder.is_dir():
            continue
        
        letter = letter_folder.name
        if letter in ['J', 'Z']:  # Omitir J y Z
            continue
        
        image_files = list(letter_folder.glob("*.jpg")) + list(letter_folder.glob("*.png"))
        print(f"📸 Procesando letra '{letter}': {len(image_files)} imágenes")
        
        for image_path in image_files:
            features = extract_features(image_path)
            if features is not None:
                X_train.append(features)
                y_train.append(letter)
    
    if not X_train:
        print("❌ No se encontraron imágenes de entrenamiento")
        return False
    
    X_train = np.array(X_train)
    y_train = np.array(y_train)
    
    print(f"\n📊 Dataset preparado:")
    print(f"   - Total de muestras: {len(X_train)}")
    print(f"   - Características por imagen: {X_train.shape[1]}")
    print(f"   - Letras a clasificar: {len(np.unique(y_train))}")
    
    # Normalizar características
    print("\n🔧 Normalizando características...")
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    
    # Entrenar modelo
    print("\n⚙️  Entrenando Random Forest...")
    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=20,
        min_samples_split=5,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
        verbose=1
    )
    
    model.fit(X_train_scaled, y_train)
    
    # Evaluar en el mismo dataset
    train_score = model.score(X_train_scaled, y_train)
    print(f"\n✅ Precisión en entrenamiento: {train_score*100:.2f}%")
    
    # Guardar modelo y scaler
    print("\n💾 Guardando modelo...")
    joblib.dump(model, MODEL_SAVE_PATH)
    joblib.dump(scaler, SCALER_SAVE_PATH)
    
    print(f"✅ Modelo guardado en: {MODEL_SAVE_PATH}")
    print(f"✅ Scaler guardado en: {SCALER_SAVE_PATH}")
    print("=" * 60)
    
    return True

if __name__ == "__main__":
    success = train_model()
    exit(0 if success else 1)
