"""
Predictor de Landmarks v2 - Características Avanzadas
=====================================================
Compatible con el modelo entrenado por train_landmark_model_v2.py
Usa 72 características: coords + ángulos + distancias + ratios
"""

import os
import pickle
import cv2
import numpy as np
import mediapipe as mp

class LandmarkWrapper:
    """Wrapper para hacer compatible la salida de Tasks API con el formato legacy"""
    def __init__(self, landmarks):
        self.landmark = landmarks

class LandmarkPredictorV2:
    """Predictor robusto usando características avanzadas de landmarks"""
    
    def __init__(self, model_path=None):
        # Ruta del modelo
        if model_path is None:
            model_path = os.path.join(
                os.path.dirname(__file__), 'landmark_model.p'
            )
        
        self.model_path = model_path
        self.model = None
        self.scaler = None
        self.labels_dict = None
        self.classes = None
        self.version = None
        
        self.use_tasks = False
        self.hands = None
        self.landmarker = None
        self.mp_drawing = None
        self.mp_hands = None

        # Intentar cargar MediaPipe (Legacy vs Tasks)
        try:
            # Intentar importar soluciones legacy (puede fallar en mediapipe >= 0.10.x faltante)
            if hasattr(mp, 'solutions') and hasattr(mp.solutions, 'hands'):
                self.mp_hands = mp.solutions.hands
                self.mp_drawing = mp.solutions.drawing_utils
                self.hands = self.mp_hands.Hands(
                    static_image_mode=False,
                    max_num_hands=1,
                    min_detection_confidence=0.5,
                    min_tracking_confidence=0.5
                )
                print("✅ MediaPipe Legacy Solutions cargado correctamente.")
            else:
                # Intentar imports manuales
                import mediapipe.python.solutions.hands as mp_hands
                import mediapipe.python.solutions.drawing_utils as mp_drawing
                self.mp_hands = mp_hands
                self.mp_drawing = mp_drawing
                self.hands = self.mp_hands.Hands(
                    static_image_mode=False,
                    max_num_hands=1,
                    min_detection_confidence=0.5,
                    min_tracking_confidence=0.5
                )
                print("✅ MediaPipe Legacy (manual import) cargado correctamente.")
        except (ImportError, AttributeError) as e:
            print(f"⚠️ No se pudo cargar API Legacy de MediaPipe ({e}). Intentando Tasks API...")
            self._init_tasks_api()
        
        # Cargar modelo
        self._cargar_modelo()
    
    def _init_tasks_api(self):
        try:
            from mediapipe.tasks import python
            from mediapipe.tasks.python import vision
            
            self.use_tasks = True
            
            # Buscar el modelo .task
            task_path = os.path.join(os.path.dirname(__file__), 'hand_landmarker.task')
            if not os.path.exists(task_path):
                # Fallback location (root of models or cwd)
                task_path = 'hand_landmarker.task'
            
            if not os.path.exists(task_path):
                 print(f"❌ Error: No se encuentra 'hand_landmarker.task' en {os.path.dirname(__file__)}")
                 return

            base_options = python.BaseOptions(model_asset_path=task_path)
            options = vision.HandLandmarkerOptions(
                base_options=base_options,
                num_hands=1,
                min_hand_detection_confidence=0.5,
                min_hand_presence_confidence=0.5,
                min_tracking_confidence=0.5)
            
            self.landmarker = vision.HandLandmarker.create_from_options(options)
            print("✅ MediaPipe Tasks API cargado correctamente.")
            
        except ImportError as e:
            print(f"❌ Error crítico: No se pudo cargar ni Legacy ni Tasks API de MediaPipe: {e}")
            raise e

    def _cargar_modelo(self):
        """Carga el modelo entrenado"""
        try:
            if os.path.exists(self.model_path):
                with open(self.model_path, 'rb') as f:
                    model_data = pickle.load(f)
                
                self.model = model_data['model']
                self.labels_dict = model_data['labels_dict']
                self.classes = model_data['classes']
                
                # Verificar si es versión v2 (con scaler)
                if 'scaler' in model_data:
                    self.scaler = model_data['scaler']
                    self.version = model_data.get('version', 'v2_advanced')
                    print(f"✅ Modelo Landmark v2 cargado: {len(self.classes)} clases")
                else:
                    self.scaler = None
                    self.version = 'v1_basic'
                    print(f"✅ Modelo Landmark v1 cargado: {len(self.classes)} clases")
            else:
                print(f"⚠️ No se encontró modelo en: {self.model_path}")
        except Exception as e:
            print(f"❌ Error cargando modelo pickle: {e}")
    
    def _process_image(self, img_rgb):
        """Procesa imagen y retorna landmarks wrapper (o None)"""
        if self.use_tasks:
            if self.landmarker is None: return None
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=img_rgb)
            result = self.landmarker.detect(mp_image)
            if result.hand_landmarks:
                return LandmarkWrapper(result.hand_landmarks[0])
            return None
        elif self.hands:
            results = self.hands.process(img_rgb)
            if results.multi_hand_landmarks:
                return results.multi_hand_landmarks[0]
            return None
        return None

    def _calcular_angulo(self, p1, p2, p3):
        v1 = np.array([p1[0] - p2[0], p1[1] - p2[1]])
        v2 = np.array([p3[0] - p2[0], p3[1] - p2[1]])
        cos_angle = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-8)
        cos_angle = np.clip(cos_angle, -1, 1)
        angle = np.arccos(cos_angle)
        return angle / np.pi
    
    def _calcular_distancia(self, p1, p2):
        return np.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)
    
    def _extraer_features_v2(self, hand_landmarks):
        # Obtener puntos (funciona para ambos formatos gracias a wrapper)
        puntos = []
        for lm in hand_landmarks.landmark:
            puntos.append([lm.x, lm.y])
        puntos = np.array(puntos)
        
        # 1. Coordenadas normalizadas
        centro = puntos[0]
        puntos_norm = puntos - centro
        max_dist = np.max(np.abs(puntos_norm)) + 1e-8
        puntos_norm = puntos_norm / max_dist
        coords = puntos_norm.flatten().tolist()
        
        # 2. Ángulos
        dedos = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12], [13, 14, 15, 16], [17, 18, 19, 20]]
        angulos = []
        for dedo in dedos:
            ang1 = self._calcular_angulo(puntos[dedo[0]], puntos[dedo[1]], puntos[dedo[2]])
            ang2 = self._calcular_angulo(puntos[dedo[1]], puntos[dedo[2]], puntos[dedo[3]])
            ang3 = self._calcular_angulo(puntos[0], puntos[dedo[1]], puntos[dedo[3]])
            angulos.extend([ang1, ang2, ang3])
        
        # 3. Distancias
        distancias = []
        puntas = [4, 8, 12, 16, 20]
        for punta in puntas:
            distancias.append(self._calcular_distancia(puntos[punta], puntos[0]) / max_dist)
        for i in range(len(puntas) - 1):
            distancias.append(self._calcular_distancia(puntos[puntas[i]], puntos[puntas[i+1]]) / max_dist)
        distancias.append(self._calcular_distancia(puntos[4], puntos[8]) / max_dist)
        
        # 4. Ratios
        ratios = []
        for dedo in dedos:
            long_dedo = sum([self._calcular_distancia(puntos[dedo[i]], puntos[dedo[i+1]]) for i in range(3)])
            dist_directa = self._calcular_distancia(puntos[dedo[0]], puntos[dedo[3]])
            ratios.append(dist_directa / (long_dedo + 1e-8))
            
        return coords + angulos + distancias + ratios
    
    def _extraer_features_v1(self, hand_landmarks):
        data_aux = []
        x_ = []
        y_ = []
        for lm in hand_landmarks.landmark:
            x_.append(lm.x)
            y_.append(lm.y)
        min_x, min_y = min(x_), min(y_)
        for lm in hand_landmarks.landmark:
            data_aux.append(lm.x - min_x)
            data_aux.append(lm.y - min_y)
        return data_aux
    
    def predecir(self, imagen, umbral_confianza=0.4):
        """Retorna: (letra, confianza, imagen)"""
        if self.model is None: return None, 0.0, imagen
        
        if isinstance(imagen, str): imagen = cv2.imread(imagen)
        if imagen is None: return None, 0.0, imagen
        
        img_rgb = cv2.cvtColor(imagen, cv2.COLOR_BGR2RGB)
        hand_landmarks = self._process_image(img_rgb)
        
        img_salida = imagen.copy()
        
        if hand_landmarks:
            # Dibujar landmarks solo si tenemos drawing_utils
            if self.mp_drawing and self.mp_hands and not self.use_tasks:
                 try:
                    self.mp_drawing.draw_landmarks(
                        img_salida,
                        hand_landmarks,
                        self.mp_hands.HAND_CONNECTIONS
                    )
                 except: pass # Si falla el dibujo, continuar
            
            # Feature extraction
            if self.version == 'v2_advanced':
                features = self._extraer_features_v2(hand_landmarks)
            else:
                features = self._extraer_features_v1(hand_landmarks)
            
            if self.scaler:
                features = self.scaler.transform([features])[0]
            
            # Predicción
            features_array = np.array([features])
            prediction = self.model.predict(features_array)[0]
            probabilities = self.model.predict_proba(features_array)[0]
            
            max_prob = np.max(probabilities)
            letra = self.labels_dict[prediction]
            
            if max_prob >= umbral_confianza:
                return letra, float(max_prob), img_salida
            
            return None, float(max_prob), img_salida
            
        return None, 0.0, img_salida

    def obtener_top_predicciones(self, imagen, top_n=3):
        if self.model is None: return []
        if isinstance(imagen, str): imagen = cv2.imread(imagen)
        if imagen is None: return []
        
        img_rgb = cv2.cvtColor(imagen, cv2.COLOR_BGR2RGB)
        hand_landmarks = self._process_image(img_rgb)
        
        if hand_landmarks:
            if self.version == 'v2_advanced':
                features = self._extraer_features_v2(hand_landmarks)
            else:
                features = self._extraer_features_v1(hand_landmarks)
            
            if self.scaler:
                features = self.scaler.transform([features])[0]
            
            features_array = np.array([features])
            probabilities = self.model.predict_proba(features_array)[0]
            indices = np.argsort(probabilities)[::-1][:top_n]
            
            resultados = []
            for idx in indices:
                letra = self.labels_dict[idx]
                prob = probabilities[idx]
                resultados.append((letra, float(prob)))
            return resultados
        return []

    def obtener_clases(self):
        return self.classes if self.classes else []

    def cerrar(self):
        if self.hands: self.hands.close()
        if self.landmarker: self.landmarker.close()


# Singleton para uso global
_predictor_instance = None

def get_predictor():
    """Obtiene la instancia singleton del predictor"""
    global _predictor_instance
    if _predictor_instance is None:
        _predictor_instance = LandmarkPredictorV2()
    return _predictor_instance
