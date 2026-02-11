import React from 'react';
import './App.css';

function Home({ onStartLessons, onStartEvaluation, isEvaluationUnlocked }) {
  return (
    <div className="home-container">
      <div className="home-content">
        <div className="home-header">
          <img src="/assets/dashboard/logo.png" alt="Ukura School" className="home-logo" />
          <h1>Bienvenido a Ukura School</h1>
          <p>Aprende lengua de señas de manera interactiva e inteligente</p>
        </div>

        <div className="home-actions">
          <button className="home-btn primary-btn" onClick={onStartLessons}>
            <span className="btn-icon">📚</span>
            <div className="btn-text">
              <h3>Lecciones</h3>
              <p>Aprende el abecedario paso a paso</p>
            </div>
          </button>

          <button 
            className={`home-btn secondary-btn ${!isEvaluationUnlocked ? 'locked' : ''}`}
            onClick={isEvaluationUnlocked ? onStartEvaluation : null}
            disabled={!isEvaluationUnlocked}
          >
            <span className="btn-icon">{isEvaluationUnlocked ? '🏆' : '🔒'}</span>
            <div className="btn-text">
              <h3>Evaluación</h3>
              <p>{isEvaluationUnlocked ? 'Pon a prueba tus conocimientos' : 'Completa todas las lecciones para desbloquear'}</p>
            </div>
          </button>
        </div>
      </div>
    </div>
  );
}

export default Home;
