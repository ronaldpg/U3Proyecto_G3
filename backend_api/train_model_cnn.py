"""
Entrenar modelo CNN para Sign Language Recognition
Reemplaza Random Forest con Deep Learning
"""

import os
import cv2
import numpy as np
from pathlib import Path
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
import joblib

# Rutas
TRAINING_DATA_PATH = "../training_data"
MODEL_SAVE_PATH = "../ia_service/models/sign_language_model_cnn.h5"
CLASSES_SAVE_PATH = "../ia_service/models/sign_language_classes.pkl"

def load_dataset():
    """Carga todas las imágenes del dataset"""
    print("=" * 60)
    print("📸 Cargando dataset...")
    print("=" * 60)
    
    X_data = []
    y_data = []
    class_names = []
    class_to_idx = {}
    
    training_path = Path(TRAINING_DATA_PATH)
    
    # Obtener todas las carpetas (letras)
    letter_folders = sorted([d for d in training_path.iterdir() if d.is_dir()])
    
    for idx, letter_folder in enumerate(letter_folders):
        letter = letter_folder.name
        class_names.append(letter)
        class_to_idx[letter] = idx
        
        # Cargar todas las imágenes de esa carpeta
        img_files = list(letter_folder.glob("*.jpg")) + list(letter_folder.glob("*.png"))
        
        print(f"📸 Procesando letra '{letter}': {len(img_files)} imágenes")
        
        for img_path in img_files:
            try:
                # Leer imagen
                img = cv2.imread(str(img_path))
                if img is None:
                    continue
                
                # Redimensionar a 128x128 (mejor para CNN)
                img = cv2.resize(img, (128, 128))
                
                # Normalizar a 0-1
                img = img / 255.0
                
                X_data.append(img)
                y_data.append(idx)
            except Exception as e:
                print(f"Error cargando {img_path}: {e}")
                continue
    
    X_data = np.array(X_data)
    y_data = np.array(y_data)
    
    print(f"\n✅ Dataset cargado:")
    print(f"   - Muestras: {len(X_data)}")
    print(f"   - Clases: {len(class_names)}")
    print(f"   - Shape: {X_data.shape}")
    print(f"   - Clases: {class_names}")
    
    return X_data, y_data, class_names, class_to_idx

def build_cnn_model(num_classes):
    """Construye un modelo CNN optimizado"""
    model = keras.Sequential([
        # Bloque 1
        layers.Conv2D(32, (3, 3), activation='relu', padding='same', input_shape=(128, 128, 3)),
        layers.BatchNormalization(),
        layers.Conv2D(32, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.MaxPooling2D((2, 2)),
        layers.Dropout(0.25),
        
        # Bloque 2
        layers.Conv2D(64, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.Conv2D(64, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.MaxPooling2D((2, 2)),
        layers.Dropout(0.25),
        
        # Bloque 3
        layers.Conv2D(128, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.Conv2D(128, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.MaxPooling2D((2, 2)),
        layers.Dropout(0.25),
        
        # Bloque 4
        layers.Conv2D(256, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.Conv2D(256, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.MaxPooling2D((2, 2)),
        layers.Dropout(0.25),
        
        # Clasificador
        layers.Flatten(),
        layers.Dense(512, activation='relu'),
        layers.BatchNormalization(),
        layers.Dropout(0.5),
        layers.Dense(256, activation='relu'),
        layers.BatchNormalization(),
        layers.Dropout(0.5),
        layers.Dense(num_classes, activation='softmax')
    ])
    
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=0.001),
        loss='sparse_categorical_crossentropy',
        metrics=['accuracy']
    )
    
    return model

def train_cnn():
    """Entrena el modelo CNN"""
    # Cargar dataset
    X_data, y_data, class_names, class_to_idx = load_dataset()
    
    # Dividir en entrenamiento y validación
    from sklearn.model_selection import train_test_split
    X_train, X_val, y_train, y_val = train_test_split(
        X_data, y_data, test_size=0.2, random_state=42, stratify=y_data
    )
    
    print(f"\n📊 Training/Validation split:")
    print(f"   - Training: {len(X_train)}")
    print(f"   - Validation: {len(X_val)}")
    
    # Construir modelo
    print(f"\n🏗️  Construyendo modelo CNN...")
    model = build_cnn_model(len(class_names))
    model.summary()
    
    # Entrenar
    print(f"\n⚙️  Entrenando modelo...")
    history = model.fit(
        X_train, y_train,
        validation_data=(X_val, y_val),
        epochs=50,
        batch_size=32,
        verbose=1,
        callbacks=[
            keras.callbacks.EarlyStopping(
                monitor='val_loss',
                patience=10,
                restore_best_weights=True
            ),
            keras.callbacks.ReduceLROnPlateau(
                monitor='val_loss',
                factor=0.5,
                patience=5,
                min_lr=1e-7
            )
        ]
    )
    
    # Evaluar
    print(f"\n✅ Evaluando modelo...")
    val_loss, val_accuracy = model.evaluate(X_val, y_val)
    print(f"   - Validación Accuracy: {val_accuracy*100:.2f}%")
    print(f"   - Validación Loss: {val_loss:.4f}")
    
    # Guardar modelo
    print(f"\n💾 Guardando modelo...")
    model.save(MODEL_SAVE_PATH)
    print(f"✅ Modelo guardado en: {MODEL_SAVE_PATH}")
    
    # Guardar clases
    joblib.dump(class_names, CLASSES_SAVE_PATH)
    print(f"✅ Clases guardadas en: {CLASSES_SAVE_PATH}")
    
    print("\n" + "=" * 60)
    print("✅ ¡ENTRENAMIENTO COMPLETADO!")
    print("=" * 60)

if __name__ == "__main__":
    train_cnn()
