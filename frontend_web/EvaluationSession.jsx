import React, { useState, useRef, useEffect } from 'react';
import { HandLandmarker, FilesetResolver } from '@mediapipe/tasks-vision';

function EvaluationSession({ onFinish, onBack, onGoToDashboard, testConfig, onComplete, onSaveReport }) {
  const [questions, setQuestions] = useState([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [score, setScore] = useState(0);
  const [gameState, setGameState] = useState('loading'); 
  const [feedback, setFeedback] = useState('');
  const [currentPrediction, setCurrentPrediction] = useState(null);
  const [timeLeft, setTimeLeft] = useState(25); 
  const [results, setResults] = useState([]); 
  
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const [handLandmarker, setHandLandmarker] = useState(null);
  const [isCapturing, setIsCapturing] = useState(true);
  
  const [isRecordingGesture, setIsRecordingGesture] = useState(false);
  const gestureFrames = useRef([]);
  const hasSavedReport = useRef(false);

  // --- 1. Game State Setup ---
  useEffect(() => {
    restartGame();
  }, [testConfig]);

  const restartGame = () => {
    if (!testConfig) return;
    
    // Shuffle questions and reset state
    const shuffled = [...testConfig.letters].sort(() => 0.5 - Math.random());
    setQuestions(shuffled);
    setScore(0);
    setCurrentIndex(0);
    setResults([]);
    setGameState('playing');
    setTimeLeft(testConfig.timePerQuestion || 25);
    setFeedback('');
    setIsCapturing(true);

    setIsRecordingGesture(false);
    gestureFrames.current = [];
    hasSavedReport.current = false;
  };

  // --- 2. Timer Logic ---
  useEffect(() => {
    let timerId;
    const isDynamicTest = testConfig?.id === 3;
    
    if (gameState === 'playing' && isCapturing && timeLeft > 0 && !isDynamicTest) {
      timerId = setInterval(() => {
        setTimeLeft((prev) => prev - 1);
      }, 1000);
    } else if (timeLeft === 0 && isCapturing && !isDynamicTest) {
      handleTimeOut();
    }
    return () => clearInterval(timerId);
  }, [timeLeft, gameState, isCapturing, testConfig]); 

  const handleTimeOut = () => {
    setIsCapturing(false);
    setFeedback('¡Tiempo agotado! ❌');
    
    setResults(prev => [...prev, {
      question: questions[currentIndex],
      status: 'incorrect',
      time: testConfig?.timePerQuestion || 25
    }]);

    
    setTimeout(() => {
      advanceQuestion();
    }, 2000);
  };

  const advanceQuestion = () => {
    if (currentIndex < questions.length - 1) {
      setCurrentIndex(prev => prev + 1);
      setFeedback('');
      setIsCapturing(true);
      setCurrentPrediction(null);
      setTimeLeft(testConfig?.timePerQuestion || 25); 
    } else {
      setGameState('finished');
    }
  };
  
  // --- Handle Completion ---
  useEffect(() => {
    if (gameState === 'finished' && questions.length > 0) {
      if (hasSavedReport.current) return;
      hasSavedReport.current = true;

      const isSuccess = score / questions.length >= 0.6;
      if (isSuccess && onComplete && testConfig) {
        onComplete(testConfig.id);
      }
      
      // Auto-save report to history history
      if (onSaveReport && testConfig) {
        onSaveReport({
          date: new Date().toISOString(),
          testId: testConfig.id,
          testTitle: testConfig.title,
          score: score,
          totalQuestions: questions.length,
          passed: isSuccess,
          details: results
        });
      }
    }
  }, [gameState, score, questions, onComplete, testConfig]); // Added onSaveReport to dependencies would trigger loop if not stable, but it's fine inside effect with proper flow

  useEffect(() => {
    const initLandmarker = async () => {
      const vision = await FilesetResolver.forVisionTasks(
        "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.0/wasm"
      );
      const landmarker = await HandLandmarker.createFromOptions(vision, {
        baseOptions: {
          modelAssetPath: "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
          delegate: "GPU"
        },
        runningMode: "VIDEO",
        numHands: 1
      });
      setHandLandmarker(landmarker);
    };
    initLandmarker();
  }, []);

  useEffect(() => {
    const startCamera = async () => {
      if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
        const stream = await navigator.mediaDevices.getUserMedia({ video: true });
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
        }
      }
    };
    startCamera();
  }, []);

  useEffect(() => {
    let interval;
    const isDynamicTest = testConfig?.id === 3; 

    if (gameState === 'playing' && isCapturing && !isDynamicTest) {
      interval = setInterval(() => {
        captureAndPredict();
      }, 1500); 
    }
    return () => clearInterval(interval);
  }, [gameState, isCapturing, currentIndex, questions, testConfig]);

  // --- 3. Dynamic Gesture (J/Z) Logic ---
  useEffect(() => {
    let animationFrameId;
    const isDynamicTest = testConfig?.id === 3;
    let lastVideoTime = -1;

    if (isDynamicTest && isRecordingGesture && videoRef.current && handLandmarker) {
      const captureFrame = () => {
        if (!videoRef.current || !handLandmarker) return;
        
        if (videoRef.current.currentTime !== lastVideoTime && videoRef.current.readyState >= 2) {
            lastVideoTime = videoRef.current.currentTime;
            
            try {
              const startTimeMs = performance.now();
              const results = handLandmarker.detectForVideo(videoRef.current, startTimeMs);
              if (results.landmarks && results.landmarks.length > 0) {
                gestureFrames.current.push({ landmarks: results.landmarks[0].map(lm => [lm.x, lm.y, lm.z]) });
              }
            } catch (e) {
                console.error("Tracking error:", e);
            }
        }
        animationFrameId = requestAnimationFrame(captureFrame);
      };
      
      if (gestureFrames.current.length > 100) gestureFrames.current = []; 
      
      captureFrame();
    }

    return () => cancelAnimationFrame(animationFrameId);
  }, [isRecordingGesture, handLandmarker, testConfig]);

  const startGestureRecording = () => {
    if (isRecordingGesture) return;
    setIsRecordingGesture(true);
    gestureFrames.current = [];
    setFeedback('Grabando... 👋');
    
    setTimeout(() => {
      setIsRecordingGesture(false);
      sendGestureToBackend();
    }, 3000);
  };

  const sendGestureToBackend = async () => {
    if (gestureFrames.current.length < 10) {
      setFeedback('⚠️ No detecté suficiente movimiento.');
      return;
    }

    try {
      setFeedback('Analizando...');
      const payload = { frames: gestureFrames.current };
      const response = await fetch('http://localhost:8000/predict_gesture', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await response.json();

      if (data.prediction) {
        setCurrentPrediction(data.prediction);
        if (data.prediction === questions[currentIndex]) {
          handleCorrectAnswer();
        } else {
          setFeedback('Incorrecto ❌ Inténtalo de nuevo.');
        }
      }
    } catch (err) {
      console.error("Gesture error:", err);
      setFeedback('Error al analizar gesto.');
    }
  };
// --- 4. Static Sign Logic ---
  
  const captureAndPredict = async () => {
    if (!videoRef.current || !canvasRef.current) return;
    
    const context = canvasRef.current.getContext('2d');
    canvasRef.current.width = videoRef.current.videoWidth;
    canvasRef.current.height = videoRef.current.videoHeight;
    context.drawImage(videoRef.current, 0, 0);
    
    canvasRef.current.toBlob(async (blob) => {
      if (!blob) return;
      
      const targetLetter = questions[currentIndex];
      const formData = new FormData();
      formData.append('image', blob);
      formData.append('target', targetLetter);

      try {
        const response = await fetch('http://localhost:8000/predict', {
          method: 'POST',
          body: formData,
        });
        const data = await response.json();

        if (data.prediction) {
          setCurrentPrediction(data.prediction);
          
          if (data.result === 'ok') {
            handleCorrectAnswer();
          }
        }
      } catch (err) {
        console.error("Prediction error:", err);
      }
    });
  };

  const handleCorrectAnswer = () => {
    setIsCapturing(false);
    setFeedback('¡Correcto! 🎉');
    setScore(s => s + 1);

    const maxTime = testConfig?.timePerQuestion || 25;
    const timeTaken = maxTime - timeLeft;
    setResults(prev => [...prev, {
      question: questions[currentIndex],
      status: 'correct',
      time: timeTaken
    }]);
    
    setTimeout(() => {
      advanceQuestion();
    }, 1500);
  };
// --- 5. Report Generation (Excel/PDF) ---
  const downloadExcel = () => {
    // Generate specialized XML for Excel to handle special chars properly
    const tableContent = `
      <html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel" xmlns="http://www.w3.org/TR/REC-html40">
      <head>
        <meta charset="utf-8" />
        <!--[if gte mso 9]><xml><x:ExcelWorkbook><x:ExcelWorksheets><x:ExcelWorksheet><x:Name>Reporte Ukura</x:Name><x:WorksheetOptions><x:DisplayGridlines/></x:WorksheetOptions></x:ExcelWorksheet></x:ExcelWorksheets></x:ExcelWorkbook></xml><![endif]-->
      </head>
      <body>
        <table>
          <thead>
            <tr>
              <th style="background-color: #f8f9fa; border: 1px solid #ddd; padding: 10px;">Letra</th>
              <th style="background-color: #f8f9fa; border: 1px solid #ddd; padding: 10px;">Resultado</th>
              <th style="background-color: #f8f9fa; border: 1px solid #ddd; padding: 10px;">Tiempo (s)</th>
            </tr>
          </thead>
          <tbody>
            ${results.map(row => `
              <tr>
                <td style="border: 1px solid #ddd; padding: 10px;">${row.question}</td>
                <td style="border: 1px solid #ddd; padding: 10px; color: ${row.status === 'correct' ? '#27ae60' : '#c0392b'};">
                  ${row.status === 'correct' ? 'Correcto' : 'Fallido'}
                </td>
                <td style="border: 1px solid #ddd; padding: 10px;">${row.time}</td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </body>
      </html>
    `;

    const blob = new Blob([tableContent], { type: 'application/vnd.ms-excel' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    const filename = `reporte_evaluacion_${new Date().toISOString().slice(0,10)}.xls`;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const printPDF = () => {
    window.print();
  };

  if (gameState === 'finished') {
    const isSuccess = score / questions.length >= 0.6; // 60% success rate
    return (
      <div className="eval-result-container">
        <div className="eval-result-card" style={{ maxWidth: '600px', width: '90%' }}>
          <h1>¡Prueba Completada!</h1>
          <div className={`score-circle ${!isSuccess ? 'low-score' : ''}`}>
            <span>{score}/{questions.length}</span>
          </div>

          {/* Detailed Report Table */}
          <div className="results-report" style={{ width: '100%', margin: '20px 0', border: '1px solid #eee', borderRadius: '8px', overflow: 'hidden' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead style={{ background: '#f8f9fa' }}>
                <tr>
                  <th style={{ padding: '12px', textAlign: 'left', borderBottom: '2px solid #eee' }}>Letra</th>
                  <th style={{ padding: '12px', textAlign: 'left', borderBottom: '2px solid #eee' }}>Resultado</th>
                  <th style={{ padding: '12px', textAlign: 'right', borderBottom: '2px solid #eee' }}>Tiempo</th>
                </tr>
              </thead>
              <tbody>
                {results.map((res, index) => (
                  <tr key={index} style={{ borderBottom: '1px solid #eee', background: res.status === 'correct' ? 'rgba(46, 204, 113, 0.1)' : 'rgba(231, 76, 60, 0.1)' }}>
                    <td style={{ padding: '10px', fontWeight: 'bold' }}>{res.question}</td>
                    <td style={{ padding: '10px' }}>
                      {res.status === 'correct' ? 
                        <span style={{ color: '#27ae60', fontWeight: 'bold' }}>Correcto</span> : 
                        <span style={{ color: '#c0392b', fontWeight: 'bold' }}>Fallido</span>
                      }
                    </td>
                    <td style={{ padding: '10px', textAlign: 'right' }}>{res.time}s</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="download-buttons" style={{ display: 'flex', gap: '10px', justifyContent: 'center', marginBottom: '20px' }}>
            <button 
              onClick={downloadExcel}
              style={{ 
                padding: '10px 20px', 
                backgroundColor: '#27ae60', 
                color: 'white', 
                border: 'none', 
                borderRadius: '5px', 
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '8px'
              }}
            >
              📥 Excel
            </button>
            <button 
              onClick={printPDF}
              style={{ 
                padding: '10px 20px', 
                backgroundColor: '#e74c3c', 
                color: 'white', 
                border: 'none', 
                borderRadius: '5px', 
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '8px'
              }}
            >
              🖨️ PDF
            </button>
          </div>
          
          {isSuccess ? (
            <>
              <h2>¡Felicidades! 🌟</h2>
              <p>Ya puedes reconocer las letras de señas con confianza.</p>
              <div className="result-actions">
                <button className="primary-btn" onClick={onFinish}>Volver al Menú</button>
                <button className="secondary-btn" onClick={restartGame}>Repetir Prueba</button>
              </div>
            </>
          ) : (
            <>
              <h2>¡No te desanimes! 💪</h2>
              <p>Vuelve a dar la lección o practica más para mejorar.</p>
              <div className="result-actions">
                <button className="primary-btn" onClick={onGoToDashboard}>Ir al Área de Práctica</button>
                <button className="secondary-btn" onClick={restartGame}>Repetir Prueba</button>
              </div>
            </>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="app-container">
       <header className="app-header practice-mode-header">
        <button className="nav-btn back-btn" onClick={onBack}>Salir</button>
        <div className="header-titles">
           <h1>{testConfig?.title || 'Evaluación'}</h1>
           <p>Pregunta {currentIndex + 1} de {questions.length}</p>
        </div>
        <div style={{width: '60px'}}></div>
      </header>

      <div className="eval-session-main">
        <div className="timer-bar-container">
          <div 
            className="timer-bar" 
            style={{ 
              width: `${(timeLeft / (testConfig?.timePerQuestion || 25)) * 100}%`, 
              backgroundColor: timeLeft < 5 ? '#ff4757' : '#56ab2f' 
            }}
          ></div>
        </div>

        <div className="target-display">
          <p>Realiza la seña:</p>
          <div className="target-letter">{questions[currentIndex]}</div>
        </div>

        <div className="webcam-container small-cam">
          <video ref={videoRef} autoPlay playsInline className="webcam-video" />
          <canvas ref={canvasRef} style={{ display: 'none' }} />
          
          {feedback && (
            <div className="eval-feedback-overlay">
              {feedback}
            </div>
          )}
        </div>

        {/* Dynamic Test Button */}
        {testConfig?.id === 3 && (isCapturing) && (
          <div style={{ marginTop: '20px' }}>
            <button 
              className={`primary-btn ${isRecordingGesture ? 'recording-pulse' : ''}`}
              onClick={startGestureRecording}
              disabled={isRecordingGesture}
              style={{
                background: isRecordingGesture ? '#ff4757' : '#56ab2f',
                padding: '15px 40px',
                fontSize: '1.2rem'
              }}
            >
              {isRecordingGesture ? 'Grabando...' : '📷 Grabar Seña (3s)'}
            </button>
          </div>
        )}

        <div className="prediction-debug">
           Predicción actual: {currentPrediction || '...'}
        </div>
      </div>
    </div>
  );
}

export default EvaluationSession;
