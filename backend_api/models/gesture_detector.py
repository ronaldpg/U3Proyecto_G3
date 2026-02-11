"""
Detector de Gestos Dinámicos - Letras J y Z
============================================
Detecta letras que requieren movimiento analizando
la trayectoria del dedo índice en el tiempo.

Versión 2: Usa modelo entrenado si está disponible,
sino usa detección basada en reglas.
"""

import numpy as np
from collections import deque
import time
import os
import pickle
import joblib


class GestureDetector:
    """Detecta gestos dinámicos (J y Z) basándose en trayectorias"""
    
    def __init__(self, buffer_size=30, min_movement=0.05):
        """
        Args:
            buffer_size: Cantidad de frames a recordar (30 = ~1 segundo a 30fps)
            min_movement: Movimiento mínimo para considerar que hay gesto
        """
        self.buffer_size = buffer_size
        self.min_movement = min_movement
        
        # Buffer de posiciones del dedo índice (punta, landmark 8)
        self.positions = deque(maxlen=buffer_size)
        self.timestamps = deque(maxlen=buffer_size)
        
        # Buffer de landmarks completos para el modelo
        self.landmarks_buffer = deque(maxlen=buffer_size)
        
        # Estado del gesto
        self.last_gesture = None
        self.gesture_confidence = 0.0
        self.cooldown_until = 0  # Evitar detecciones repetidas
        
        # Cargar modelo si existe
        self.model = None
        self.scaler = None
        self.labels_dict = None
        self._cargar_modelo()
    
    def _cargar_modelo(self):
        """Carga el modelo de gestos si existe"""
        # Intentar cargar .joblib primero, luego .p
        model_path_joblib = os.path.join(os.path.dirname(__file__), 'gesture_model.joblib')
        model_path_pickle = os.path.join(os.path.dirname(__file__), 'gesture_model.p')
        
        data = None
        if os.path.exists(model_path_joblib):
            try:
                print(f"🔄 Cargando modelo de gestos (JOBLIB): {model_path_joblib}")
                data = joblib.load(model_path_joblib)
            except Exception as e:
                print(f"❌ Error cargando modelo .joblib: {e}")

        if data is None and os.path.exists(model_path_pickle):
            try:
                print(f"🔄 Cargando modelo de gestos (PICKLE): {model_path_pickle}")
                with open(model_path_pickle, 'rb') as f:
                    data = pickle.load(f)
            except Exception as e:
                print(f"❌ Error cargando modelo .p: {e}")
        
        if data:
            try:
                self.model = data['model']
                self.scaler = data['scaler']
                self.labels_dict = data['labels_dict']
                # Verificar si existe el umbral de confianza en el modelo
                if 'confidence_threshold' in data:
                     # Usar un umbral ligeramente más bajo que el del entrenamiento para ser más permisivo en tiempo real
                    self.confidence_threshold = max(0.6, data['confidence_threshold'] - 0.1)
                else:
                    self.confidence_threshold = 0.7  # Valor por defecto
                    
                print(f"✅ Modelo de gestos cargado correctamente. Clases: {self.labels_dict}")
            except Exception as e:
                print(f"❌ Error procesando datos del modelo: {e}")
        else:
            print("⚠️ No se encontró o no se pudo cargar el modelo de gestos")

        
    def update(self, hand_landmarks):
        """
        Actualiza el buffer con la nueva posición del dedo índice.
        Llamar en cada frame.
        """
        if hand_landmarks is None:
            return
        
        # Obtener punta del índice (landmark 8) y base (landmark 5)
        index_tip = hand_landmarks.landmark[8]
        index_base = hand_landmarks.landmark[5]
        wrist = hand_landmarks.landmark[0]
        
        # Normalizar respecto a la muñeca
        pos = np.array([
            index_tip.x - wrist.x,
            index_tip.y - wrist.y
        ])
        
        self.positions.append(pos)
        self.timestamps.append(time.time())
        
        # Guardar landmarks completos para el modelo
        landmarks = []
        for lm in hand_landmarks.landmark:
            landmarks.append([lm.x - wrist.x, lm.y - wrist.y, lm.z])
        self.landmarks_buffer.append(landmarks)
    
    def _get_trajectory(self):
        """Obtiene la trayectoria como array numpy"""
        if len(self.positions) < 10:
            return None
        return np.array(list(self.positions))
    
    def _calculate_movement(self, trajectory):
        """Calcula el movimiento total de la trayectoria"""
        if trajectory is None or len(trajectory) < 2:
            return 0
        
        # Distancia total recorrida
        diffs = np.diff(trajectory, axis=0)
        distances = np.sqrt(np.sum(diffs**2, axis=1))
        return np.sum(distances)
    
    def _detect_J(self, trajectory):
        """
        Detecta el gesto de J:
        1. Movimiento principalmente hacia abajo
        2. Seguido de una curva hacia la izquierda
        """
        if trajectory is None or len(trajectory) < 15:
            return False, 0.0
        
        # Dividir trayectoria en dos partes
        mid = len(trajectory) // 2
        first_half = trajectory[:mid]
        second_half = trajectory[mid:]
        
        # Primera mitad: movimiento hacia abajo (y aumenta)
        y_change_first = first_half[-1, 1] - first_half[0, 1]
        
        # Segunda mitad: movimiento hacia la izquierda (x disminuye) y algo de curva
        x_change_second = second_half[-1, 0] - second_half[0, 0]
        y_change_second = second_half[-1, 1] - second_half[0, 1]
        
        # Criterios para J:
        # - Primera parte baja (y positivo = hacia abajo en coordenadas de imagen)
        # - Segunda parte va hacia izquierda (x negativo)
        is_down = y_change_first > 0.03
        is_left_curve = x_change_second < -0.02
        
        if is_down and is_left_curve:
            # Calcular confianza basada en qué tan claro es el movimiento
            confidence = min(1.0, (abs(y_change_first) + abs(x_change_second)) * 5)
            return True, confidence
        
        return False, 0.0
    
    def _detect_Z(self, trajectory):
        """
        Detecta el gesto de Z:
        1. Movimiento horizontal hacia la derecha
        2. Diagonal hacia abajo-izquierda
        3. Horizontal hacia la derecha
        """
        if trajectory is None or len(trajectory) < 20:
            return False, 0.0
        
        # Dividir en 3 partes
        third = len(trajectory) // 3
        part1 = trajectory[:third]
        part2 = trajectory[third:2*third]
        part3 = trajectory[2*third:]
        
        # Parte 1: derecha (x aumenta, y relativamente estable)
        x1 = part1[-1, 0] - part1[0, 0]
        y1 = abs(part1[-1, 1] - part1[0, 1])
        
        # Parte 2: diagonal abajo-izquierda (x disminuye, y aumenta)
        x2 = part2[-1, 0] - part2[0, 0]
        y2 = part2[-1, 1] - part2[0, 1]
        
        # Parte 3: derecha (x aumenta)
        x3 = part3[-1, 0] - part3[0, 0]
        y3 = abs(part3[-1, 1] - part3[0, 1])
        
        # Criterios para Z
        part1_right = x1 > 0.02 and y1 < 0.05
        part2_diagonal = x2 < -0.02 and y2 > 0.02
        part3_right = x3 > 0.02 and y3 < 0.05
        
        if part1_right and part2_diagonal and part3_right:
            confidence = min(1.0, (abs(x1) + abs(x2) + abs(y2) + abs(x3)) * 3)
            return True, confidence
        
        return False, 0.0
    
    def _predict_with_model(self):
        """Usa el modelo entrenado para predecir el gesto"""
        if self.model is None or len(self.landmarks_buffer) < 20:
            return None, 0.0
        
        # Extraer características de la secuencia
        frames = [{'landmarks': lm} for lm in list(self.landmarks_buffer)]
        features = self._extraer_features_secuencia(frames)
        
        if features is None:
            return None, 0.0
        
        # Normalizar y predecir
        features_scaled = self.scaler.transform([features])[0]
        prediction = self.model.predict([features_scaled])[0]
        probabilities = self.model.predict_proba([features_scaled])[0]
        
        max_prob = np.max(probabilities)
        letra = self.labels_dict[prediction]
        
        return letra, float(max_prob)
    
    def _extraer_features_secuencia(self, frames):
        """Extrae características de una secuencia (mismo método que entrenamiento)"""
        if len(frames) < 10:
            return None
        
        features = []
        
        # Extraer trayectoria del dedo índice
        trayectoria = []
        for frame in frames:
            landmarks = frame['landmarks']
            index_tip = landmarks[8]
            trayectoria.append([index_tip[0], index_tip[1]])
        
        trayectoria = np.array(trayectoria)
        
        # Estadísticas de posición
        x_range = np.max(trayectoria[:, 0]) - np.min(trayectoria[:, 0])
        y_range = np.max(trayectoria[:, 1]) - np.min(trayectoria[:, 1])
        features.extend([x_range, y_range])
        features.extend(trayectoria[0].tolist())
        features.extend(trayectoria[-1].tolist())
        
        desp_x = trayectoria[-1, 0] - trayectoria[0, 0]
        desp_y = trayectoria[-1, 1] - trayectoria[0, 1]
        features.extend([desp_x, desp_y])
        
        # Velocidades
        velocidades = np.diff(trayectoria, axis=0)
        vel_magnitud = np.sqrt(np.sum(velocidades**2, axis=1))
        features.extend([np.mean(vel_magnitud), np.max(vel_magnitud), np.std(vel_magnitud)])
        
        # Direcciones por segmentos
        n_segments = 5
        segment_size = len(trayectoria) // n_segments
        for i in range(n_segments):
            start = i * segment_size
            end = min((i + 1) * segment_size, len(trayectoria) - 1)
            if end > start:
                dx = trayectoria[end, 0] - trayectoria[start, 0]
                dy = trayectoria[end, 1] - trayectoria[start, 1]
                features.extend([dx, dy])
        
        # Ángulos
        if len(velocidades) > 1:
            angulos = []
            for i in range(1, len(velocidades)):
                v1, v2 = velocidades[i-1], velocidades[i]
                norm1, norm2 = np.linalg.norm(v1), np.linalg.norm(v2)
                if norm1 > 0.001 and norm2 > 0.001:
                    cos_ang = np.clip(np.dot(v1, v2) / (norm1 * norm2), -1, 1)
                    angulos.append(np.arccos(cos_ang))
            if angulos:
                features.extend([np.mean(angulos), np.max(angulos), np.sum(angulos)])
            else:
                features.extend([0, 0, 0])
        else:
            features.extend([0, 0, 0])
        
        # Curvatura
        dist_directa = np.sqrt(desp_x**2 + desp_y**2)
        dist_recorrida = np.sum(vel_magnitud)
        features.append(dist_recorrida / (dist_directa + 0.001))
        
        # Ratio vertical/horizontal
        mov_vertical = np.sum(np.abs(velocidades[:, 1]))
        mov_horizontal = np.sum(np.abs(velocidades[:, 0]))
        features.append(mov_vertical / (mov_horizontal + 0.001))
        
        # Cambios de dirección
        cambios = sum(1 for i in range(1, len(velocidades)) 
                     if np.sign(velocidades[i, 0]) != np.sign(velocidades[i-1, 0]) 
                     and abs(velocidades[i, 0]) > 0.002)
        features.append(cambios)
        
        return features
    
    def detect(self, hand_landmarks, static_prediction=None):
        """
        Detecta si hay un gesto dinámico (J o Z).
        
        Args:
            hand_landmarks: Landmarks de MediaPipe
            static_prediction: Predicción del modelo estático (letra, confianza)
        
        Returns:
            (letra, confianza) o (None, 0) si no hay gesto dinámico
        """
        # Actualizar buffer
        self.update(hand_landmarks)
        
        # Verificar cooldown
        if time.time() < self.cooldown_until:
            return None, 0.0
        
        # Si hay modelo, usarlo es preferible, pero requiere una secuencia completa.
        # Esta función es para tiempo real, así que usamos reglas simples.
        return self._detect_by_rules()

    def _detect_by_rules(self):
        """
        Detecta gestos usando un conjunto de reglas simples.
        (Fallback si no hay modelo entrenado).
        """
        trajectory = self._get_trajectory()
        if trajectory is None:
            return None, 0.0
        
        # Verificar si hay suficiente movimiento
        movement = self._calculate_movement(trajectory)
        if movement < self.min_movement:
            self.last_gesture = None
            return None, 0.0
        
        # Detección de 'J'
        if (
            vertical_dist > self.min_movement and
            horizontal_dist > self.min_movement * 0.7 and
            angle > 1.5
        ):
            self.last_gesture = 'J'
            self.gesture_confidence = 0.9
            self.cooldown_until = time.time() + 1.0
            self._clear_buffer()
            return 'J', 0.9
        
        # Detección de 'Z'
        if (
            abs(trajectory[p2, 0] - trajectory[p1, 0]) > self.min_movement * 0.7 and # Mov. horizontal
            vertical_dist > self.min_movement and
            angle > 1.5
        ):
            self.last_gesture = 'Z'
            self.gesture_confidence = 0.9
            self.cooldown_until = time.time() + 1.0
            self._clear_buffer()
            return 'Z', 0.9
        
        return None, 0.0
    
    def _clear_buffer(self):
        """Limpia los buffers para una nueva detección."""
        self.positions.clear()
        self.timestamps.clear()
        self.landmarks_buffer.clear()
        self.last_gesture = None
        self.gesture_confidence = 0.0

    def detect_from_buffer(self):
        """
        Intenta detectar un gesto a partir de los datos actualmente en el buffer.
        Ideal para procesar una secuencia ya capturada.
        """
        if self.model and len(self.landmarks_buffer) > 10:
            return self._predict_with_model()
        
        # Fallback a reglas si no hay modelo o datos insuficientes
        return self._detect_by_rules()

    def reset(self):
        """Reinicia el detector"""
        self._clear_buffer()
        self.last_gesture = None
        self.gesture_confidence = 0.0
        self.cooldown_until = 0


# Test simple
if __name__ == "__main__":
    print("GestureDetector para J y Z")
    print("Este módulo se usa junto con el predictor estático")
    
    detector = GestureDetector()
    print(f"Buffer size: {detector.buffer_size}")
    print("Listo para detectar gestos dinámicos")
