import cv2
import numpy as np
from ia_service.models.predict import SignPredictor

# Inicializa el predictor globalmente
predictor = SignPredictor()

def verificar_sena_adapter(imagen: np.ndarray, sena_esperada: str):
    # Convierte imagen RGB a BGR si es necesario
    if imagen.shape[2] == 3:
        imagen_bgr = cv2.cvtColor(imagen, cv2.COLOR_RGB2BGR)
    else:
        imagen_bgr = imagen
    return predictor.verificar_sena(imagen_bgr, sena_esperada)
