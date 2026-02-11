import React, { useState } from 'react';
import './App.css';

function Register({ onRegisterSuccess, onSwitchToLogin }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const hasMinLength = password.length >= 8;
  const hasUpperCase = /[A-Z]/.test(password);
  const hasNumber = /[0-9]/.test(password);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');

    // Validaciones de contraseña (re-check on submit)
    if (!hasMinLength || !hasUpperCase || !hasNumber) {
      setError('La contraseña no cumple con los requisitos de seguridad.');
      return;
    }

    if (password !== confirmPassword) {
      setError('Las contraseñas no coinciden');
      return;
    }

    // --- 1. Call Backend to Register ---
    try {
      const response = await fetch('http://localhost:8000/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password }),
      });

      const data = await response.json();

      // --- 2. Handle Success/Error ---
      if (response.ok) {
        setSuccess('Usuario creado exitosamente. Ahora puedes iniciar sesión.');
        setTimeout(() => {
          onRegisterSuccess();
        }, 1500);
      } else {
        setError(data.detail || 'Error al registrar usuario');
      }
    } catch (err) {
      setError('Error de conexión con el servidor');
    }
  };

  return (
    <div className="auth-container">
      <div className="auth-card">
        <h1>Crear Cuenta</h1>
        <p>Únete a UkuraSchool</p>

        {error && <div className="auth-error">{error}</div>}
        {success && <div className="auth-success">{success}</div>}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Usuario</label>
            <input 
              type="text" 
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required 
            />
          </div>
          <div className="form-group">
            <label>Contraseña</label>
            <input 
              type="password" 
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required 
            />
          </div>

          <div className="password-checklist">
            <div className={`checklist-item ${hasMinLength ? 'met' : ''}`}>
              {hasMinLength ? '✅' : '⚪'} Mínimo 8 caracteres
            </div>
            <div className={`checklist-item ${hasUpperCase ? 'met' : ''}`}>
              {hasUpperCase ? '✅' : '⚪'} Al menos una mayúscula
            </div>
            <div className={`checklist-item ${hasNumber ? 'met' : ''}`}>
              {hasNumber ? '✅' : '⚪'} Al menos un número
            </div>
          </div>

          <div className="form-group">
            <label>Confirmar Contraseña</label>
            <input 
              type="password" 
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              required 
            />
          </div>
          <button type="submit" className="primary-btn full-width">Registrarse</button>
        </form>

        <div className="auth-footer">
          <p>¿Ya tienes cuenta? <span onClick={onSwitchToLogin} className="link-text">Inicia Sesión</span></p>
        </div>
      </div>
    </div>
  );
}

export default Register;
