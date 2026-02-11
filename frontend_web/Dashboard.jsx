import React from 'react';

const decoImages = [
  '/assets/dashboard/img-1.png',
  '/assets/dashboard/img-2.png',
  '/assets/dashboard/img-3.png',
  '/assets/dashboard/img-4.png',
  '/assets/dashboard/img-5.png'
];

function Dashboard({ lessons, onSelectLesson, getSignImage, onBack }) {
  return (
    <div className="app-container">
      <header className="app-header">
        {onBack && (
          <button onClick={onBack} className="nav-btn back-btn" style={{position: 'absolute', left: '20px', border: 'none', background: 'transparent'}}>
           🏠 Inicio
          </button>
        )}
        <img src="/assets/dashboard/logo.png" alt="Ukura School Logo" className="app-header-logo" />
        <h1>Ukura School</h1>
      </header>
      
      <div className="learning-path">
        {lessons.map((letter, index) => {
          // Determine placement and image
          const showDeco = index % 3 === 0 && index !== 0; // Show every 3rd node
          const decoImg = showDeco ? decoImages[(index / 3) % decoImages.length] : null;
          const isLeft = index % 2 === 0; // Alternate sides based on node position

          return (
            <div
              key={letter}
              className="path-node-container"
            >
              <div 
                className="path-node"
                onClick={() => onSelectLesson(letter)}
              >
                <div className="node-inner">
                  <span className="node-letter">{letter}</span>
                  {/* <img src={getSignImage(letter)} className="node-icon" alt={letter} /> */}
                </div>
                <div className="node-shadow"></div>
              </div>

              {showDeco && (
                <img 
                  src={decoImg} 
                  className={`path-decoration ${isLeft ? 'deco-left' : 'deco-right'}`}
                  alt="decoration"
                />
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default Dashboard;
