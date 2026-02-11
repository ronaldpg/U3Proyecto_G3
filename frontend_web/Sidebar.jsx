import React from 'react';

function Sidebar({ user, currentPage, onChangePage, onLogout, completedLessons = [], totalLessons = 26, completedEvaluations = [], totalEvaluations = 3 }) {
  return (
    <div className="sidebar">
      {/* Header with User Info */}
      <div className="sidebar-header">
        <img src="/assets/dashboard/logo.png" alt="Ukura" className="sidebar-logo" />
        <div style={{ display: 'flex', flexDirection: 'column' }}>
          <h2>Ukura</h2>
          {user && <span style={{ fontSize: '0.9rem', color: '#666' }}>Hola, {user}</span>}
        </div>
      </div>
      
      {/* Navigation Menu */}
      <nav className="sidebar-nav">
        <button 
          className={`sidebar-item ${currentPage === 'dashboard' ? 'active' : ''}`}
          onClick={() => onChangePage('dashboard')}
        >
          <span className="icon">📚</span>
          <span>Lecciones</span>
        </button>
        
        <button 
          className={`sidebar-item ${currentPage === 'eval-menu' ? 'active' : ''}`}
          onClick={() => onChangePage('eval-menu')}
        >
          <span className="icon">🏆</span>
          <span>Evaluación</span>
        </button>

        <button 
          className={`sidebar-item ${currentPage === 'report-history' ? 'active' : ''}`}
          onClick={() => onChangePage('report-history')}
        >
          <span className="icon">📊</span>
          <span>Historial</span>
        </button>
      </nav>

      <div className="sidebar-footer">
        
        {/* Profile Summary Widget */}
        <div className="user-profile-widget" style={{ 
          marginBottom: '15px', 
          padding: '12px', 
          background: 'rgba(0,0,0,0.03)', 
          borderRadius: '12px',
          border: '1px solid rgba(0,0,0,0.05)'
        }}>
          <div style={{ 
            fontSize: '0.75rem', 
            fontWeight: 'bold', 
            color: '#95a5a6', 
            marginBottom: '10px',
            textTransform: 'uppercase',
            letterSpacing: '1px'
          }}>
            Mi Actividad
          </div>
          
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '12px' }}>
             <div style={{ 
               width: '32px', 
               height: '32px', 
               background: 'linear-gradient(135deg, #6c5ce7, #a29bfe)', 
               borderRadius: '50%', 
               display: 'flex', 
               alignItems: 'center', 
               justifyContent: 'center', 
               color: 'white', 
               fontWeight: 'bold',
               boxShadow: '0 2px 5px rgba(108, 92, 231, 0.3)'
             }}>
               {user ? user[0].toUpperCase() : 'U'}
             </div>
             <div>
                <div style={{ fontWeight: '600', fontSize: '0.9rem', color: '#2d3436' }}>{user}</div>
                <div style={{ fontSize: '0.75rem', color: '#b2bec3' }}>Estudiante</div>
             </div>
          </div>

          <div style={{ fontSize: '0.8rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '5px', color: '#636e72' }}>
              <span>Progreso Curso</span>
              <span style={{ fontWeight: 'bold', color: '#6c5ce7' }}>
                {Math.round((completedLessons.length / totalLessons) * 100)}%
              </span>
            </div>
            <div style={{ width: '100%', height: '6px', background: '#dfe6e9', borderRadius: '3px', overflow: 'hidden' }}>
              <div style={{ 
                width: `${(completedLessons.length / totalLessons) * 100}%`, 
                height: '100%', 
                background: '#6c5ce7',
                borderRadius: '3px',
                transition: 'width 0.5s ease-in-out'
              }}></div>
            </div>
            <div style={{ marginTop: '5px', textAlign: 'right', fontSize: '0.7rem', color: '#b2bec3' }}>
              {completedLessons.length} de {totalLessons} lecciones
            </div>
            
            {/* Progress Evals */}
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '5px', color: '#636e72', marginTop: '10px' }}>
              <span>Evaluaciones</span>
              <span style={{ fontWeight: 'bold', color: '#00b894' }}>
                {Math.round((completedEvaluations.length / totalEvaluations) * 100)}%
              </span>
            </div>
            <div style={{ width: '100%', height: '6px', background: '#dfe6e9', borderRadius: '3px', overflow: 'hidden' }}>
              <div style={{ 
                width: `${(completedEvaluations.length / totalEvaluations) * 100}%`, 
                height: '100%', 
                background: '#00b894',
                borderRadius: '3px',
                transition: 'width 0.5s ease-in-out'
              }}></div>
            </div>
            <div style={{ marginTop: '5px', textAlign: 'right', fontSize: '0.7rem', color: '#b2bec3' }}>
              {completedEvaluations.length} de {totalEvaluations} pruebas
            </div>
          </div>
        </div>

        <button 
          className="sidebar-item" 
          onClick={onLogout}
          style={{ color: '#c0392b', marginTop: 'auto' }}
        >
          <span className="icon">🚪</span>
          <span>Cerrar Sesión</span>
        </button>
        <p style={{ marginTop: '10px' }}>© 2026 UkuraSchool</p>
      </div>
    </div>
  );
}

export default Sidebar;
