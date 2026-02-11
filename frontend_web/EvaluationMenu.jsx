import React from 'react';
import './App.css';

const TESTS = [
  {
    id: 1,
    title: 'Prueba Inicial',
    letters: ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'K', 'L', 'M'],
    image: '/assets/dashboard/img-5.png',
    description: 'Evaluación de las primeras letras (Estáticas).',
    timePerQuestion: 25,
  },
  {
    id: 2,
    title: 'Prueba Intermedia',
    letters: ['N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y'],
    image: '/assets/dashboard/img-2.png',
    description: 'Letras intermedias con menos tiempo.',
    timePerQuestion: 15,
  },
  {
    id: 3,
    title: 'Prueba de Movimiento',
    letters: ['J', 'Z'],
    image: '/assets/dashboard/img-1.png',
    description: 'Desafío de señas con movimiento.',
    timePerQuestion: 25,
  },
];

function EvaluationMenu({ onSelectTest, onBack }) {
  return (
    <div className="app-container">
      <header className="app-header practice-mode-header">
        {onBack && (
          <button className="nav-btn back-btn" onClick={onBack}>
            ← Volver al Inicio
          </button>
        )}
        <div className="header-titles">
          <h1>Zona de Evaluación</h1>
          <p>Selecciona una prueba para comenzar</p>
        </div>
        <div style={{ width: '80px' }}></div> {/* Spacer for alignment */}
      </header>

      <div className="eval-menu-container">
        <div className="eval-cards">
          {TESTS.map((test) => (
            <div key={test.id} className="eval-card">
              <div className="eval-card-image-container">
                 <img src={test.image} alt={`Icono ${test.title}`} className="eval-card-img" />
              </div>
              <div className="eval-card-header">
                <h2>{test.title}</h2>
                <span className="eval-badge">{test.letters.length} Preguntas</span>
              </div>
              <p>{test.description}</p>
              <button 
                className="start-eval-btn"
                onClick={() => onSelectTest(test)}
              >
                Comenzar Prueba
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export default EvaluationMenu;
