import React, { useState, useEffect } from 'react';
import Dashboard from './Dashboard';
import LessonDetail from './LessonDetail';
import EvaluationMenu from './EvaluationMenu';
import EvaluationSession from './EvaluationSession';
import ReportHistory from './ReportHistory';
import Sidebar from './Sidebar';
import Login from './Login';
import Register from './Register';
import './App.css';

const LESSONS = [...'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.split('')];


function App() {
  const [user, setUser] = useState(() => localStorage.getItem('ukuraUser') || null);
  const [authView, setAuthView] = useState('login'); 

  const [currentPage, setCurrentPage] = useState('dashboard'); 
  const [selectedLesson, setSelectedLesson] = useState(null);
  const [selectedTest, setSelectedTest] = useState(null);
  // State for progress is now managed manually to support multi-user via useEffect below
  const [completedLessons, setCompletedLessons] = useState([]);
  const [completedEvaluations, setCompletedEvaluations] = useState([]); // New state for evaluations
  const [reportHistory, setReportHistory] = useState([]); // Report History

  // --- User Progress Management ---
  // Load progress when user changes
  useEffect(() => {
    if (user) {
      const savedProgress = localStorage.getItem(`ukuraProgress_${user}`);
      const savedEvals = localStorage.getItem(`ukuraEvals_${user}`); 
      const savedReports = localStorage.getItem(`ukuraReports_${user}`);
      
      if (savedProgress) setCompletedLessons(JSON.parse(savedProgress)); else setCompletedLessons([]);
      if (savedEvals) setCompletedEvaluations(JSON.parse(savedEvals)); else setCompletedEvaluations([]);
      if (savedReports) setReportHistory(JSON.parse(savedReports)); else setReportHistory([]);
    } else {
      setCompletedLessons([]);
      setCompletedEvaluations([]);
      setReportHistory([]);
    }
  }, [user]);

  // Save progress when it changes
  useEffect(() => {
    if (user) {
      if (completedLessons.length > 0) localStorage.setItem(`ukuraProgress_${user}`, JSON.stringify(completedLessons));
      if (completedEvaluations.length > 0) localStorage.setItem(`ukuraEvals_${user}`, JSON.stringify(completedEvaluations));
      if (reportHistory.length > 0) localStorage.setItem(`ukuraReports_${user}`, JSON.stringify(reportHistory));
    }
  }, [completedLessons, completedEvaluations, reportHistory, user]);

  const handleLogin = (username) => {
    setUser(username);
    localStorage.setItem('ukuraUser', username);
  };

  const handleLogout = () => {
    setUser(null);
    localStorage.removeItem('ukuraUser');
    setAuthView('login');
  };

  if (!user) {
    if (authView === 'login') {
      return <Login onLogin={handleLogin} onSwitchToRegister={() => setAuthView('register')} />;
    } else {
      return <Register onRegisterSuccess={() => setAuthView('login')} onSwitchToLogin={() => setAuthView('login')} />;
    }
  }

  const getSignImage = (letter) =>
    `/signs/${letter}.png`;

  const goDashboard = () => setCurrentPage('dashboard');
  
  const goToLesson = (letter) => {
    setSelectedLesson(letter);
    setCurrentPage('lesson');
  };

  const backToDashboard = () => {
    setCurrentPage('dashboard');
    setSelectedLesson(null);
  };

  const nextLesson = () => {
    const currentIndex = LESSONS.indexOf(selectedLesson);
    if (currentIndex < LESSONS.length - 1) {
      setSelectedLesson(LESSONS[currentIndex + 1]);
    }
  };

  const prevLesson = () => {
    const currentIndex = LESSONS.indexOf(selectedLesson);
    if (currentIndex > 0) {
      setSelectedLesson(LESSONS[currentIndex - 1]);
    }
  };

  const goEvalMenu = () => setCurrentPage('eval-menu');
  const startEvalSession = (testConfig) => {
    setSelectedTest(testConfig);
    setCurrentPage('eval-session');
  }
  
  const handleLessonComplete = (letter) => {
    if (!completedLessons.includes(letter)) {
      const newProgress = [...completedLessons, letter];
      setCompletedLessons(newProgress);
      // Explicitly save immediately to ensure consistency
      if (user) {
        localStorage.setItem(`ukuraProgress_${user}`, JSON.stringify(newProgress));
      }
    }
  };

  const handleEvaluationComplete = (testId) => {
    if (!completedEvaluations.includes(testId)) {
      const newEvals = [...completedEvaluations, testId];
      setCompletedEvaluations(newEvals);
      if (user) {
         localStorage.setItem(`ukuraEvals_${user}`, JSON.stringify(newEvals));
      }
    }
  };

  const handleSaveReport = (reportData) => {
    const newHistory = [...reportHistory, reportData];
    setReportHistory(newHistory);
    // Directly save to ensure it persists immediately
    if (user) localStorage.setItem(`ukuraReports_${user}`, JSON.stringify(newHistory));
  };

  const isEvaluationUnlocked = LESSONS.every(l => completedLessons.includes(l));
  
  const showSidebar = ['dashboard', 'eval-menu', 'report-history'].includes(currentPage);

  return (
    <div className="main-layout">
      {showSidebar && (
        <Sidebar 
          user={user}
          currentPage={currentPage}
          completedLessons={completedLessons}
          totalLessons={LESSONS.length}
          completedEvaluations={completedEvaluations}
          totalEvaluations={3}
          onChangePage={(page) => setCurrentPage(page)}
          onLogout={handleLogout}
        />
      )}

      <div className="main-content-area">
        
        {currentPage === 'dashboard' && (
          <Dashboard
            lessons={LESSONS}
            onSelectLesson={goToLesson}
            getSignImage={getSignImage}
            onBack={null} 
          />
        )}

        {currentPage === 'lesson' && (
          <LessonDetail
            lesson={selectedLesson}
            lessons={LESSONS}
            onBack={backToDashboard}
            onPrevious={prevLesson}
            onNext={nextLesson}
            getSignImage={getSignImage}
            onComplete={() => handleLessonComplete(selectedLesson)}
          />
        )}

        {currentPage === 'eval-menu' && (
          <EvaluationMenu 
            onSelectTest={startEvalSession} 
            onBack={null} 
          />
        )}

        {currentPage === 'eval-session' && (
          <EvaluationSession 
            testConfig={selectedTest}
            onFinish={goEvalMenu} 
            onBack={goEvalMenu} 
            onGoToDashboard={goDashboard}
            onComplete={handleEvaluationComplete}
            onSaveReport={handleSaveReport}
          />
        )}

        {currentPage === 'report-history' && (
          <ReportHistory
             history={reportHistory}
             onBack={goDashboard}
          />
        )}
      </div>
    </div>
  );
}

export default App;
