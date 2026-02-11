import React, { useState, useRef, useEffect } from 'react';
import { HandLandmarker, FilesetResolver } from '@mediapipe/tasks-vision';

function LessonDetail({
  lesson,
  lessons,
  onBack,
  onPrevious,
  onNext,
  getSignImage,
  onComplete
}) {
  const [feedback, setFeedback] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [isCapturing, setIsCapturing] = useState(true);
  const [lastCapture, setLastCapture] = useState(null);
  const [topPredictions, setTopPredictions] = useState([]);
  const [currentPrediction, setCurrentPrediction] = useState(null);
  const [confidence, setConfidence] = useState(0);
  const [showResultOverlay, setShowResultOverlay] = useState(true);
  const [correctCount, setCorrectCount] = useState(0);
  const [totalCount, setTotalCount] = useState(0);

  const [handLandmarker, setHandLandmarker] = useState(null);
  const [isHandLandmarkerReady, setIsHandLandmarkerReady] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const gestureFrames = useRef([]);

  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const intervalRef = useRef(null);
  const resultTimeoutRef = useRef(null);

  // Efecto para inicializar el HandLandmarker
  useEffect(() => {
    const createHandLandmarker = async () => {
      try {
        const vision = await FilesetResolver.forVisionTasks(
          'https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.0/wasm'
        );
        const newHandLandmarker = await HandLandmarker.createFromOptions(vision, {
          baseOptions: {
            modelAssetPath: `https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task`,
            delegate: 'GPU',
          },
          runningMode: 'VIDEO',
          numHands: 1,
        });
        setHandLandmarker(newHandLandmarker);
        setIsHandLandmarkerReady(true);
        console.log('HandLandmarker listo.');
      } catch (error) {
        console.error('Error al inicializar HandLandmarker:', error);
      }
    };
    createHandLandmarker();
  }, []);

  // Limpiar resultado después de mostrar
  useEffect(() => {
    if (result && (result.result === 'ok' || result.result === 'no')) {
      setShowResultOverlay(true);
      resultTimeoutRef.current = setTimeout(() => {
        setShowResultOverlay(false);
        resultTimeoutRef.current = null;
      }, 1500);
    }
    
    return () => {
      if (resultTimeoutRef.current) clearTimeout(resultTimeoutRef.current);
    };
  }, [result]);

  // Initialize webcam and auto-capture
  useEffect(() => {
    navigator.mediaDevices
      .getUserMedia({ video: true })
      .then((stream) => {
        if (videoRef.current) videoRef.current.srcObject = stream;
      })
      .catch((err) => console.error('Webcam error:', err));

    // Auto-capture for STATIC letters only
    if (isCapturing && !['J', 'Z'].includes(lesson)) {
      intervalRef.current = setInterval(() => {
        capturePhotoAuto();
      }, 1000);
    }

    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current);
      if (videoRef.current?.srcObject) {
        videoRef.current.srcObject.getTracks().forEach((track) => track.stop());
      }
    };
  }, [lesson, isCapturing]);

  // Main prediction loop for GESTURES (J, Z)
  useEffect(() => {
    let animationFrameId;

    const predictWebcam = () => {
      if (videoRef.current && handLandmarker && isRecording) {
        const startTimeMs = performance.now();
        const results = handLandmarker.detectForVideo(videoRef.current, startTimeMs);

        if (results.landmarks && results.landmarks.length > 0) {
          // Guardar solo los landmarks de la primera mano detectada
          gestureFrames.current.push({ landmarks: results.landmarks[0].map(lm => [lm.x, lm.y, lm.z]) });
        }
      }
      animationFrameId = requestAnimationFrame(predictWebcam);
    };

    if (isRecording && ['J', 'Z'].includes(lesson)) {
      gestureFrames.current = []; // Limpiar frames al iniciar grabación
      predictWebcam();
    }

    return () => {
      cancelAnimationFrame(animationFrameId);
    };
  }, [isRecording, handLandmarker, lesson]);

  // Auto-capture photo from webcam
  const capturePhotoAuto = () => {
    if (videoRef.current && canvasRef.current) {
      const context = canvasRef.current.getContext('2d');
      canvasRef.current.width = videoRef.current.videoWidth;
      canvasRef.current.height = videoRef.current.videoHeight;
      context.drawImage(videoRef.current, 0, 0);
      canvasRef.current.toBlob((blob) => {
        sendToBackend(blob);
        setLastCapture(new Date().toLocaleTimeString());
      });
    }
  };

  // --- GESTURE RECORDING ---
  const handleStartRecording = () => {
    setIsRecording(true);
    setResult(null);
    setCurrentPrediction(null);
    setConfidence(0);

    // Detener la grabación después de 3 segundos y enviar
    setTimeout(() => {
      setIsRecording(false);
      handleSendGesture();
    }, 3000);
  };

  const handleSendGesture = async () => {
    if (gestureFrames.current.length < 10) {
      setFeedback('⚠️ No se capturaron suficientes datos. Inténtalo de nuevo.');
      return;
    }

    setLoading(true);
    try {
      const payload = { frames: gestureFrames.current };
      const response = await fetch('http://localhost:8000/predict_gesture', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
      
      const data = await response.json();
      setResult(data);

      if (data.prediction) {
        setCurrentPrediction(data.prediction);
        setConfidence(data.confidence);
        setTotalCount(prev => prev + 1);
        if (data.prediction === lesson) {
          setCorrectCount(prev => prev + 1);
          setResult({ ...data, isCorrect: true, result: 'ok' });
          if (onComplete) onComplete(true);
        } else {
          setResult({ ...data, isCorrect: false, result: 'no' });
        }
      } else {
        setCurrentPrediction(null);
        setConfidence(0);
      }

    } catch (error) {
      console.error('Error enviando gesto:', error);
      setFeedback('⚠️ Error al predecir el gesto.');
    }
    setLoading(false);
    gestureFrames.current = []; // Limpiar para la próxima
  };


  // Send to backend for evaluation
  const sendToBackend = async (imageBlob) => {
    setLoading(true);

    const formData = new FormData();
    formData.append('image', imageBlob);
    formData.append('target', lesson);

    try {
      const response = await fetch('http://localhost:8000/predict', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      setResult(data);

      // Manejar resultado según tipo
      if (data.result === 'no-detection') {
        // ⚠️ No se detectó mano
        setCurrentPrediction(null);
        setConfidence(0);
        setTopPredictions([]);
      } else if (data.prediction) {
        // ✅ O ❌ Se detectó algo
        setCurrentPrediction(data.prediction);
        setConfidence(data.confidence || 0);
        
        // Actualizar contadores de accuracy
        setTotalCount(totalCount + 1);
        if (data.result === 'ok') {
          // ✅ Respuesta correcta - incrementar aciertos
          setCorrectCount(correctCount + 1);
          setResult({ ...data, isCorrect: true });
          if (onComplete) onComplete(true);
        } else if (data.result === 'no') {
          // ❌ Respuesta incorrecta
          setResult({ ...data, isCorrect: false });
        }
      }

      // Extraer top predicciones si existen
      if (data.top_predictions && data.top_predictions.length > 0) {
        setTopPredictions(data.top_predictions);
      }
    } catch (error) {
      console.error('Error de conexión:', error);
      setFeedback('⚠️ No se pudo conectar al servidor. Verifica que esté en http://localhost:8000');
      setCurrentPrediction(null);
      setConfidence(0);
      setTopPredictions([]);
    }
    setLoading(false);
  };

  const currentIndex = lessons.indexOf(lesson);
  const canGoPrevious = currentIndex > 0;
  const canGoNext = currentIndex < lessons.length - 1;

  return (
    <div className="app-container">
      <header className="app-header practice-mode-header">
        <button className="nav-btn back-btn" onClick={onBack} title="Volver al menú">
          ← Volver
        </button>
        
        <div className="header-titles">
          <h1>Lección {currentIndex + 1}: <span className="highlight-letter">{lesson}</span></h1>
          <p>Aprende la seña correcta paso a paso</p>
        </div>

        <div className="lesson-nav-controls">
           {canGoPrevious && (
             <button className="nav-btn prev-btn" onClick={onPrevious}>← Anterior</button>
           )}
           {canGoNext && (
             <button className="nav-btn next-btn" onClick={onNext}>Siguiente →</button>
           )}
        </div>
      </header>

      <div className="lesson-content">
        {/* Ejemplo de referencia en la parte superior */}
        <div className="lesson-example">
          <h2>Ejemplo de la seña</h2>
          <img
            src={getSignImage(lesson)}
            alt={`Seña ${lesson}`}
            className="example-image"
            onError={(e) => e.target.style.display = 'none'}
          />
        </div>

        {/* Zona de práctica - Layout horizontal similar a test_realtime_v2.py */}
        <div className="lesson-practice">
          <div className="practice-header">
            <h2>Practica aquí</h2>
            <p>Usa la cámara para capturar tu seña</p>
          </div>

          <div className="practice-main">
            {/* Lado izquierdo: Cámara GRANDE */}
            <div className="webcam-section">
              <div className="webcam-container">
                <video ref={videoRef} autoPlay playsInLine className="webcam-video" />
                <canvas ref={canvasRef} style={{ display: 'none' }} />

                {/* Indicador en vivo */}
                {isCapturing && !['J', 'Z'].includes(lesson) && (
                  <div className="live-indicator">
                    🔴 EN VIVO
                  </div>
                )}
                {isRecording && (
                  <div className="live-indicator recording">
                    REC...
                  </div>
                )}
              </div>

              {/* Botón de control */}
              <div className="capture-controls">
                {['J', 'Z'].includes(lesson) ? (
                  <button
                    className="btn-capture gesture"
                    onClick={handleStartRecording}
                    disabled={!isHandLandmarkerReady || isRecording || loading}
                  >
                    {isRecording ? 'Grabando...' : '▶ Grabar Gesto (3s)'}
                  </button>
                ) : (
                  <button 
                    className={`btn-capture ${isCapturing ? 'active' : ''}`}
                    onClick={() => setIsCapturing(!isCapturing)}
                  >
                    {isCapturing ? '⏸ Detener' : '▶ Empezar'}
                  </button>
                )}
              </div>
            </div>

            {/* Lado derecho: Panel de información LIMPIO */}
            <div className="info-panel">
              {/* Predicción GRANDE */}
              <div className="prediction-display">
                {currentPrediction ? (
                  <>
                    <div className={`prediction-letter-large confidence-${
                      confidence >= 0.7 ? 'high' : confidence >= 0.5 ? 'medium' : 'low'
                    }`}>
                      {currentPrediction}
                    </div>
                    <div className="prediction-confidence-large">
                      {(confidence * 100).toFixed(0)}%
                    </div>
                  </>
                ) : (
                  <div className="prediction-letter-large no-detection">?</div>
                )}
              </div>

              {/* Resultado de corrección SI/NO */}
              <div className="correction-display">
                {result && (result.result === 'ok' || result.result === 'no') ? (
                  <div className={`correction-box ${result.result === 'ok' ? 'correct' : 'incorrect'}`}>
                    <div className="correction-emoji">
                      {result.result === 'ok' ? '✅' : '❌'}
                    </div>
                    <div className="correction-text">
                      {result.result === 'ok' ? '¡CORRECTO!' : 'INCORRECTO'}
                    </div>
                  </div>
                ) : (
                  <div className="correction-box waiting">
                    <div className="correction-text">Esperando...</div>
                  </div>
                )}
              </div>

              {/* Top 3 predicciones */}
              <div className="top-predictions-panel">
                <h3>Top 3</h3>
                {topPredictions.length > 0 ? (
                  topPredictions.map((pred, idx) => (
                    <div key={idx} className="prediction-item">
                      <span className="rank">{idx + 1}.</span>
                      <span className="letter">{pred[0]}</span>
                      <span className="percentage">{(pred[1] * 100).toFixed(1)}%</span>
                    </div>
                  ))
                ) : (
                  <p className="empty">Detectando...</p>
                )}
              </div>

              {/* Estadísticas */}
              <div className="stats-display">
                <div className="stat-row">
                  <span className="stat-label">Aciertos:</span>
                  <span className="stat-value">{correctCount}/{totalCount}</span>
                </div>
                <div className="stat-row accuracy-row">
                  <span className="stat-label">Precisión:</span>
                  <span className="stat-value">
                    {totalCount > 0 ? ((correctCount / totalCount) * 100).toFixed(1) : 0}%
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Botones de control */}
          <div className="button-group">
            <button onClick={onBack} className="btn btn-nav btn-back">
              Volver al inicio
            </button>
            <button
              onClick={onPrevious}
              disabled={!canGoPrevious}
              className="btn btn-nav"
            >
              ← Anterior
            </button>
            <button
              onClick={onNext}
              disabled={!canGoNext}
              className="btn btn-nav"
            >
              Siguiente →
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default LessonDetail;
