"""
Entrenamiento robusto de modelo de landmarks v2
================================================
Mejoras:
- Más características: ángulos, distancias entre landmarks
- Data augmentation: pequeñas variaciones para más robustez
- RandomForest optimizado con más árboles
- Cross-validation para evaluación más confiable
- Normalización mejorada
"""

import os
import pickle
import numpy as np
import cv2
import mediapipe as mp
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.preprocessing import StandardScaler
import warnings
warnings.filterwarnings('ignore')

# Configuración - APUNTA A IA-SERVICE TRAINING DATA
DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'ia-service', 'datasets', 'training_data')
MODEL_PATH = os.path.join(os.path.dirname(__file__), 'models', 'landmark_model.p')


def calcular_angulo(p1, p2, p3):
    """Calcula el ángulo entre tres puntos (en p2)"""
    v1 = np.array([p1[0] - p2[0], p1[1] - p2[1]])
    v2 = np.array([p3[0] - p2[0], p3[1] - p2[1]])
    
    cos_angle = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-8)
    cos_angle = np.clip(cos_angle, -1, 1)
    angle = np.arccos(cos_angle)
    return angle / np.pi  # Normalizar a [0, 1]


def calcular_distancia(p1, p2):
    """Calcula distancia euclidiana entre dos puntos"""
    return np.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)


def extraer_caracteristicas_avanzadas(hand_landmarks):
    """
    Extrae características avanzadas de los landmarks:
    - Coordenadas normalizadas (42 features)
    - Ángulos de los dedos (15 features)
    - Distancias clave (10 features)
    - Ratios de dedos (5 features)
    Total: 72 features
    """
    # Obtener todos los puntos
    puntos = []
    for lm in hand_landmarks.landmark:
        puntos.append([lm.x, lm.y])
    puntos = np.array(puntos)
    
    # === 1. COORDENADAS NORMALIZADAS (42 features) ===
    # Normalizar respecto al centro de la palma (landmark 0)
    centro = puntos[0]  # Muñeca
    puntos_norm = puntos - centro
    
    # Escalar por la distancia máxima
    max_dist = np.max(np.abs(puntos_norm)) + 1e-8
    puntos_norm = puntos_norm / max_dist
    
    coords = puntos_norm.flatten().tolist()
    
    # === 2. ÁNGULOS DE LOS DEDOS (15 features) ===
    # Índices de los landmarks de cada dedo
    # Pulgar: 1-2-3-4
    # Índice: 5-6-7-8
    # Medio: 9-10-11-12
    # Anular: 13-14-15-16
    # Meñique: 17-18-19-20
    
    dedos = [
        [1, 2, 3, 4],      # Pulgar
        [5, 6, 7, 8],      # Índice
        [9, 10, 11, 12],   # Medio
        [13, 14, 15, 16],  # Anular
        [17, 18, 19, 20]   # Meñique
    ]
    
    angulos = []
    for dedo in dedos:
        # Ángulo en cada articulación
        ang1 = calcular_angulo(puntos[dedo[0]], puntos[dedo[1]], puntos[dedo[2]])
        ang2 = calcular_angulo(puntos[dedo[1]], puntos[dedo[2]], puntos[dedo[3]])
        # Ángulo total del dedo (extensión)
        ang3 = calcular_angulo(puntos[0], puntos[dedo[1]], puntos[dedo[3]])
        angulos.extend([ang1, ang2, ang3])
    
    # === 3. DISTANCIAS CLAVE (10 features) ===
    distancias = []
    
    # Distancia de cada punta de dedo a la muñeca
    puntas = [4, 8, 12, 16, 20]
    for punta in puntas:
        d = calcular_distancia(puntos[punta], puntos[0])
        distancias.append(d / max_dist)  # Normalizar
    
    # Distancias entre puntas de dedos adyacentes
    for i in range(len(puntas) - 1):
        d = calcular_distancia(puntos[puntas[i]], puntos[puntas[i+1]])
        distancias.append(d / max_dist)
    
    # Distancia pulgar-índice (importante para muchas letras)
    d_pulgar_indice = calcular_distancia(puntos[4], puntos[8])
    distancias.append(d_pulgar_indice / max_dist)
    
    # === 4. RATIOS DE DEDOS (5 features) ===
    ratios = []
    for i, dedo in enumerate(dedos):
        # Longitud del dedo
        long_dedo = (calcular_distancia(puntos[dedo[0]], puntos[dedo[1]]) +
                    calcular_distancia(puntos[dedo[1]], puntos[dedo[2]]) +
                    calcular_distancia(puntos[dedo[2]], puntos[dedo[3]]))
        
        # Distancia directa base-punta
        dist_directa = calcular_distancia(puntos[dedo[0]], puntos[dedo[3]])
        
        # Ratio (1 = dedo extendido, < 1 = dedo doblado)
        ratio = dist_directa / (long_dedo + 1e-8)
        ratios.append(ratio)
    
    # Combinar todas las características
    features = coords + angulos + distancias + ratios
    
    return features


def augmentar_landmarks(features, num_augmentaciones=3):
    """
    Data augmentation: genera variaciones de los landmarks
    """
    augmentados = [features]
    
    for _ in range(num_augmentaciones):
        # Añadir pequeño ruido gaussiano
        ruido = np.random.normal(0, 0.02, len(features))
        features_aug = np.array(features) + ruido
        augmentados.append(features_aug.tolist())
    
    return augmentados


def main():
    # Inicializar hand_landmarker dentro de main
    from mediapipe.tasks import python
    from mediapipe.tasks.python import vision
    import mediapipe as mp
    
    # Buscar el modelo hand_landmarker.task
    task_model_paths = [
        os.path.join('models', 'hand_landmarker.task'),
        os.path.join(os.path.dirname(__file__), 'models', 'hand_landmarker.task'),
        os.path.join('..', 'ia-compartir', 'models', 'hand_landmarker.task'),
    ]
    
    task_model_path = None
    for path in task_model_paths:
        if os.path.exists(path):
            task_model_path = path
            break
    
    if task_model_path is None:
        print("❌ No se encontró hand_landmarker.task")
        print("   Busqué en:")
        for path in task_model_paths:
            print(f"     - {os.path.abspath(path)}")
        return
    
    print(f"✅ Usando modelo: {os.path.abspath(task_model_path)}")
    
    options = vision.HandLandmarkerOptions(
        base_options=python.BaseOptions(model_asset_path=task_model_path),
        num_hands=1
    )
    hand_landmarker = vision.HandLandmarker.create_from_options(options)
    
    print("=" * 60)
    print("🚀 ENTRENAMIENTO ROBUSTO v2 - Landmarks Avanzados")
    print("=" * 60)
    
    # Verificar directorio de datos
    if not os.path.exists(DATA_DIR):
        print(f"❌ No existe el directorio: {DATA_DIR}")
        print(f"   Ruta absoluta: {os.path.abspath(DATA_DIR)}")
        return
    
    # Listar clases disponibles
    classes = sorted([d for d in os.listdir(DATA_DIR) 
                     if os.path.isdir(os.path.join(DATA_DIR, d))])
    
    if not classes:
        print("❌ No hay carpetas de letras en training_data/")
        return
    
    print(f"\n📁 Clases encontradas: {len(classes)}")
    print(f"   {', '.join(classes)}")
    
    # Procesar imágenes
    data = []
    labels = []
    labels_dict = {i: letra for i, letra in enumerate(classes)}
    
    print("\n🔍 Extrayendo características avanzadas...")
    
    total_imagenes = 0
    imagenes_procesadas = 0
    imagenes_augmentadas = 0
    for idx, letra in enumerate(classes):
        letra_dir = os.path.join(DATA_DIR, letra)
        imagenes = [f for f in os.listdir(letra_dir) if f.endswith(('.jpg', '.png', '.jpeg'))]
        total_imagenes += len(imagenes)
        procesadas_letra = 0
        for img_file in imagenes:
            img_path = os.path.join(letra_dir, img_file)
            img = cv2.imread(img_path)
            if img is None:
                continue
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=img_rgb)
            result = hand_landmarker.detect(mp_image)
            if len(result.hand_landmarks) > 0:
                for hand_landmarks in result.hand_landmarks:
                    # Convertir a objeto con .landmark para compatibilidad
                    class Landmarks:
                        pass
                    lm_obj = Landmarks()
                    lm_obj.landmark = []
                    for lm in hand_landmarks:
                        class LM:
                            pass
                        lm_instance = LM()
                        lm_instance.x = lm.x
                        lm_instance.y = lm.y
                        lm_obj.landmark.append(lm_instance)
                    # Extraer características avanzadas
                    features = extraer_caracteristicas_avanzadas(lm_obj)
                    # Data augmentation
                    features_augmentadas = augmentar_landmarks(features, num_augmentaciones=2)
                    for feat in features_augmentadas:
                        data.append(feat)
                        labels.append(idx)
                    procesadas_letra += 1
                    imagenes_procesadas += 1
                    imagenes_augmentadas += len(features_augmentadas)
        print(f"   [{idx + 1:2d}/{len(classes)}] {letra}: {procesadas_letra} imágenes procesadas")
    print(f"   Muestras totales (con augmentation): {imagenes_augmentadas}")
    print(f"   Características por muestra: {len(data[0]) if data else 0}")
    
    if len(data) < 100:
        print("\n⚠️ Muy pocos datos. Necesitas más imágenes de entrenamiento.")
        return
    
    # Convertir a numpy
    data = np.array(data)
    labels = np.array(labels)
    
    # Normalización con StandardScaler
    print("\n📐 Normalizando características...")
    scaler = StandardScaler()
    data_scaled = scaler.fit_transform(data)
    
    # Dividir datos
    print("\n🔀 Dividiendo datos (80% train, 20% test)...")
    x_train, x_test, y_train, y_test = train_test_split(
        data_scaled, labels,
        test_size=0.2,
        shuffle=True,
        stratify=labels,
        random_state=42
    )
    
    print(f"   Entrenamiento: {len(x_train)} muestras")
    print(f"   Prueba: {len(x_test)} muestras")
    
    # Entrenar modelo RandomForest optimizado
    print("\n🏋️ Entrenando RandomForest optimizado...")
    model = RandomForestClassifier(
        n_estimators=300,          # Más árboles
        max_depth=30,              # Mayor profundidad
        min_samples_split=2,
        min_samples_leaf=1,
        max_features='sqrt',
        bootstrap=True,
        class_weight='balanced',   # Manejar desbalance
        random_state=42,
        n_jobs=-1
    )
    
    model.fit(x_train, y_train)
    
    # Cross-validation
    print("\n🔄 Validación cruzada (5-fold)...")
    cv_scores = cross_val_score(model, data_scaled, labels, cv=5)
    print(f"   Scores: {[f'{s:.2%}' for s in cv_scores]}")
    print(f"   Media: {cv_scores.mean():.2%} (+/- {cv_scores.std() * 2:.2%})")
    
    # Evaluar en test
    print("\n📈 Evaluando en conjunto de prueba...")
    y_predict = model.predict(x_test)
    accuracy = accuracy_score(y_test, y_predict)
    
    print(f"\n{'=' * 60}")
    print(f"✅ PRECISIÓN EN TEST: {accuracy * 100:.2f}%")
    print(f"✅ PRECISIÓN CV MEDIA: {cv_scores.mean() * 100:.2f}%")
    print(f"{'=' * 60}")
    
    # Reporte detallado
    print("\n📋 Reporte de clasificación:")
    target_names = [labels_dict[i] for i in range(len(classes))]
    print(classification_report(y_test, y_predict, target_names=target_names))
    
    # Matriz de confusión simplificada - mostrar errores
    print("\n❌ Letras más confundidas:")
    cm = confusion_matrix(y_test, y_predict)
    errores = []
    for i in range(len(cm)):
        for j in range(len(cm)):
            if i != j and cm[i][j] > 0:
                errores.append((labels_dict[i], labels_dict[j], cm[i][j]))
    
    errores.sort(key=lambda x: x[2], reverse=True)
    for real, pred, count in errores[:10]:
        print(f"   {real} → {pred}: {count} veces")
    
    if not errores:
        print("   ¡Ninguna confusión! 🎉")
    
    # Guardar modelo
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    
    model_data = {
        'model': model,
        'scaler': scaler,
        'labels_dict': labels_dict,
        'classes': classes,
        'accuracy': accuracy,
        'cv_accuracy': cv_scores.mean(),
        'n_features': len(data[0]),
        'version': 'v2_advanced'
    }
    
    with open(MODEL_PATH, 'wb') as f:
        pickle.dump(model_data, f)
    
    print(f"\n💾 Modelo guardado en: {os.path.abspath(MODEL_PATH)}")
    
    # Importancia de características
    print("\n📊 Top 10 características más importantes:")
    importances = model.feature_importances_
    indices = np.argsort(importances)[::-1][:10]
    
    feature_names = []
    # Coords: 0-41, Ángulos: 42-56, Distancias: 57-66, Ratios: 67-71
    for i in range(72):
        if i < 42:
            lm = i // 2
            coord = 'x' if i % 2 == 0 else 'y'
            feature_names.append(f"lm{lm}_{coord}")
        elif i < 57:
            ang_idx = i - 42
            feature_names.append(f"ang_{ang_idx}")
        elif i < 67:
            dist_idx = i - 57
            feature_names.append(f"dist_{dist_idx}")
        else:
            ratio_idx = i - 67
            feature_names.append(f"ratio_{ratio_idx}")
    
    for rank, idx in enumerate(indices):
        name = feature_names[idx] if idx < len(feature_names) else f"feat_{idx}"
        print(f"   {rank + 1}. {name}: {importances[idx]:.4f}")
    
    print("\n🎉 ¡Entrenamiento completado!")
    
    hand_landmarker.close()


if __name__ == "__main__":
    main()
