"""
Entrenamiento de modelo para gestos dinámicos (J y Z)
=====================================================
Entrena un modelo LSTM/RNN para reconocer secuencias
de movimiento que representan las letras J y Z.
"""

import os
import json
import numpy as np
import pickle
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report
import warnings
warnings.filterwarnings('ignore')

# Configuración
# Se asume que la carpeta 'ia-service' está al mismo nivel que 'backend_api'
DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'ia-service', 'datasets', 'training_data_gestures'))
MODEL_PATH = os.path.join(os.path.dirname(__file__), 'models', 'gesture_model.p')
SEQUENCE_LENGTH = 30


def cargar_secuencias():
    """Carga todas las secuencias de gestos"""
    data = []
    labels = []
    
    letras = ['J', 'Z']
    
    for idx, letra in enumerate(letras):
        letra_dir = os.path.join(DATA_DIR, letra)
        if not os.path.exists(letra_dir):
            print(f"⚠️ No hay datos para '{letra}'")
            continue
        
        archivos = [f for f in os.listdir(letra_dir) if f.endswith('.json')]
        print(f"   {letra}: {len(archivos)} secuencias")
        
        for archivo in archivos:
            filepath = os.path.join(letra_dir, archivo)
            with open(filepath, 'r') as f:
                secuencia = json.load(f)
            
            # Extraer características de la secuencia
            features = extraer_features_secuencia(secuencia['frames'])
            if features is not None:
                data.append(features)
                labels.append(idx)
    
    return np.array(data), np.array(labels), {0: 'J', 1: 'Z'}


def extraer_features_secuencia(frames):
    """
    Extrae características de una secuencia de frames.
    Características:
    - Trayectoria del dedo índice (x, y)
    - Velocidades
    - Direcciones de movimiento
    - Ángulos de cambio
    """
    if len(frames) < 10:
        return None
    
    features = []
    
    # Extraer posición del dedo índice (landmark 8) en cada frame
    trayectoria = []
    for frame in frames:
        landmarks = frame['landmarks']
        # Índice tip es landmark 8
        index_tip = landmarks[8]
        trayectoria.append([index_tip[0], index_tip[1]])
    
    trayectoria = np.array(trayectoria)
    
    # === 1. ESTADÍSTICAS DE POSICIÓN ===
    # Rango de movimiento
    x_range = np.max(trayectoria[:, 0]) - np.min(trayectoria[:, 0])
    y_range = np.max(trayectoria[:, 1]) - np.min(trayectoria[:, 1])
    features.extend([x_range, y_range])
    
    # Posición inicial y final
    features.extend(trayectoria[0].tolist())  # Inicio
    features.extend(trayectoria[-1].tolist())  # Final
    
    # Desplazamiento total
    desp_x = trayectoria[-1, 0] - trayectoria[0, 0]
    desp_y = trayectoria[-1, 1] - trayectoria[0, 1]
    features.extend([desp_x, desp_y])
    
    # === 2. VELOCIDADES ===
    velocidades = np.diff(trayectoria, axis=0)
    vel_magnitud = np.sqrt(np.sum(velocidades**2, axis=1))
    
    features.extend([
        np.mean(vel_magnitud),
        np.max(vel_magnitud),
        np.std(vel_magnitud)
    ])
    
    # === 3. DIRECCIONES DE MOVIMIENTO ===
    # Dividir en segmentos
    n_segments = 5
    segment_size = len(trayectoria) // n_segments
    
    for i in range(n_segments):
        start = i * segment_size
        end = min((i + 1) * segment_size, len(trayectoria) - 1)
        
        if end > start:
            dx = trayectoria[end, 0] - trayectoria[start, 0]
            dy = trayectoria[end, 1] - trayectoria[start, 1]
            features.extend([dx, dy])
    
    # === 4. ÁNGULOS DE CAMBIO DE DIRECCIÓN ===
    if len(velocidades) > 1:
        angulos = []
        for i in range(1, len(velocidades)):
            v1 = velocidades[i-1]
            v2 = velocidades[i]
            
            norm1 = np.linalg.norm(v1)
            norm2 = np.linalg.norm(v2)
            
            if norm1 > 0.001 and norm2 > 0.001:
                cos_ang = np.dot(v1, v2) / (norm1 * norm2)
                cos_ang = np.clip(cos_ang, -1, 1)
                angulo = np.arccos(cos_ang)
                angulos.append(angulo)
        
        if angulos:
            features.extend([
                np.mean(angulos),
                np.max(angulos),
                np.sum(angulos)  # Cambio total de dirección
            ])
        else:
            features.extend([0, 0, 0])
    else:
        features.extend([0, 0, 0])
    
    # === 5. FORMA DE LA TRAYECTORIA ===
    # Curvatura: qué tan "recto" vs "curvo" es el movimiento
    dist_directa = np.sqrt(desp_x**2 + desp_y**2)
    dist_recorrida = np.sum(vel_magnitud)
    curvatura = dist_recorrida / (dist_directa + 0.001)
    features.append(curvatura)
    
    # === 6. CARACTERÍSTICAS ESPECÍFICAS PARA J y Z ===
    # J: principalmente vertical luego curva
    # Z: horizontal-diagonal-horizontal
    
    # Proporción de movimiento vertical vs horizontal
    mov_vertical = np.sum(np.abs(velocidades[:, 1]))
    mov_horizontal = np.sum(np.abs(velocidades[:, 0]))
    ratio_vh = mov_vertical / (mov_horizontal + 0.001)
    features.append(ratio_vh)
    
    # Detectar cambios de dirección significativos
    cambios_direccion = 0
    for i in range(1, len(velocidades)):
        if np.sign(velocidades[i, 0]) != np.sign(velocidades[i-1, 0]) and abs(velocidades[i, 0]) > 0.002:
            cambios_direccion += 1
    features.append(cambios_direccion)
    
    return features


def augmentar_secuencia(features, num_aug=2):
    """Data augmentation para secuencias"""
    augmentados = [features]
    
    for _ in range(num_aug):
        # Añadir ruido
        ruido = np.random.normal(0, 0.01, len(features))
        features_aug = np.array(features) + ruido
        augmentados.append(features_aug.tolist())
    
    return augmentados


def main():
    print("=" * 60)
    print("🏋️ ENTRENAMIENTO DE MODELO PARA GESTOS (J y Z)")
    print("=" * 60)
    
    # Verificar datos
    if not os.path.exists(DATA_DIR):
        print(f"❌ No existe el directorio: {DATA_DIR}")
        print("   Ejecuta primero: python collect_gesture_data.py")
        return
    
    # Cargar datos
    print("\n📂 Cargando secuencias...")
    data, labels, labels_dict = cargar_secuencias()
    
    if len(data) < 10:
        print(f"❌ Muy pocos datos ({len(data)}). Necesitas al menos 10 secuencias por letra.")
        return
    
    print(f"\n📊 Datos cargados: {len(data)} secuencias")
    print(f"   Características por secuencia: {len(data[0])}")
    
    # Data augmentation
    print("\n🔄 Aplicando data augmentation...")
    data_aug = []
    labels_aug = []
    
    for feat, label in zip(data, labels):
        augmentados = augmentar_secuencia(feat, num_aug=2)
        for aug in augmentados:
            data_aug.append(aug)
            labels_aug.append(label)
    
    data = np.array(data_aug)
    labels = np.array(labels_aug)
    
    print(f"   Muestras después de augmentation: {len(data)}")
    
    # Normalizar
    print("\n📐 Normalizando características...")
    scaler = StandardScaler()
    data_scaled = scaler.fit_transform(data)
    
    # Dividir datos
    print("\n🔀 Dividiendo datos...")
    x_train, x_test, y_train, y_test = train_test_split(
        data_scaled, labels,
        test_size=0.2,
        shuffle=True,
        stratify=labels,
        random_state=42
    )
    
    print(f"   Entrenamiento: {len(x_train)}")
    print(f"   Prueba: {len(x_test)}")
    
    # Entrenar modelo
    print("\n🏋️ Entrenando RandomForest...")
    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=20,
        min_samples_split=2,
        class_weight='balanced',
        random_state=42,
        n_jobs=-1
    )
    
    model.fit(x_train, y_train)
    
    # Evaluar
    print("\n📈 Evaluando modelo...")
    y_pred = model.predict(x_test)
    accuracy = accuracy_score(y_test, y_pred)
    
    print(f"\n{'=' * 60}")
    print(f"✅ PRECISIÓN: {accuracy * 100:.2f}%")
    print(f"{'=' * 60}")
    
    print("\n📋 Reporte:")
    print(classification_report(y_test, y_pred, target_names=['J', 'Z']))
    
    # Guardar modelo
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    
    model_data = {
        'model': model,
        'scaler': scaler,
        'labels_dict': labels_dict,
        'accuracy': accuracy,
        'n_features': len(data[0])
    }
    
    with open(MODEL_PATH, 'wb') as f:
        pickle.dump(model_data, f)
    
    print(f"\n💾 Modelo guardado en: {MODEL_PATH}")
    print("\n🎉 ¡Entrenamiento completado!")
    print("   El detector de gestos ahora usará este modelo.")


if __name__ == "__main__":
    main()
