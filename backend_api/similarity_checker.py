"""
Comparador de similitud para lenguaje de señas
Compara imagen capturada con todas las del dataset de una letra
"""

import cv2
import numpy as np
from pathlib import Path
from sklearn.preprocessing import StandardScaler
import joblib
import os

class SimilarityChecker:
    def __init__(self):
        """Inicializa el verificador"""
        self.dataset_path = Path("../training_data")
        self.scaler = None
        
    def extract_features(self, imagen):
        """Extrae características de una imagen"""
        try:
            # Redimensionar a 64x64
            img = cv2.resize(imagen, (64, 64))
            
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
            
            # 5. Simetría
            h, w = gray.shape
            left_half = np.sum(edges[:, :w//2])
            right_half = np.sum(edges[:, w//2:])
            symmetry = min(left_half, right_half) / (max(left_half, right_half) + 1)
            features.append(symmetry)
            
            # 6. Compacidad
            if edge_count > 0:
                perimeter = edge_count
                area = cv2.countNonZero(cv2.threshold(gray, 50, 255, cv2.THRESH_BINARY)[1])
                if area > 0:
                    compactness = (perimeter ** 2) / (area + 1)
                    features.append(min(compactness, 100))
                else:
                    features.append(0)
            else:
                features.append(0)
            
            return np.array(features, dtype=np.float32)
            
        except Exception as e:
            print(f"Error extrayendo features: {e}")
            return None

    def calculate_similarity(self, features1, features2):
        """Calcula similitud usando distancia normalizada con exponencial"""
        try:
            # Distancia euclidiana normalizada
            distance = np.linalg.norm(features1 - features2)
            
            # Usar exponencial negativa para similitud
            # Factor de 20 para que la curva sea menos abrupta
            similarity = np.exp(-distance / 20.0)
            
            return float(similarity)
        except:
            return 0.0

    def verify_sign(self, imagen, target_letter, threshold=0.55):
        """
        Verifica si la imagen coincide con el dataset de target_letter
        
        Retorna:
        - result: "ok" si es similar, "no" si no es similar, "no-detection" si hay error
        - similarities: lista de similitudes con cada imagen del dataset
        - avg_similarity: similitud promedio
        """
        try:
            # Extraer features de la imagen capturada
            captured_features = self.extract_features(imagen)
            if captured_features is None:
                return "no-detection", [], 0.0
            
            # Obtener carpeta del dataset para la letra
            letter_folder = self.dataset_path / target_letter
            if not letter_folder.exists():
                print(f"⚠️ Carpeta {target_letter} no encontrada")
                return "no-detection", [], 0.0
            
            # Cargar todas las imágenes de la carpeta
            img_files = list(letter_folder.glob("*.jpg")) + list(letter_folder.glob("*.png"))
            
            if not img_files:
                print(f"⚠️ No hay imágenes en {letter_folder}")
                return "no-detection", [], 0.0
            
            print(f"📊 Comparando con {len(img_files)} imágenes de {target_letter}")
            
            similarities = []
            
            for img_path in img_files[:100]:  # Limitar a 100 para velocidad
                try:
                    dataset_img = cv2.imread(str(img_path))
                    if dataset_img is None:
                        continue
                    
                    dataset_features = self.extract_features(dataset_img)
                    if dataset_features is None:
                        continue
                    
                    sim = self.calculate_similarity(captured_features, dataset_features)
                    similarities.append(sim)
                except:
                    continue
            
            if not similarities:
                return "no-detection", [], 0.0
            
            avg_similarity = np.mean(similarities)
            max_similarity = np.max(similarities)
            
            print(f"📊 Similitud promedio: {avg_similarity:.2%} | Máxima: {max_similarity:.2%}")
            
            # Determinar si es correcto
            if avg_similarity >= threshold:
                result = "ok"
            else:
                result = "no"
            
            return result, similarities, avg_similarity
            
        except Exception as e:
            print(f"❌ Error verificando seña: {e}")
            return "no-detection", [], 0.0

# Instancia global
checker = SimilarityChecker()
