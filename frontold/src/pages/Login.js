import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';

const Login = () => {
  const [formData, setFormData] = useState({
    user_login: '', // изменяем email на user_login для соответствия бэкенду
    password: '',
    rememberMe: false
  });

  const [isSubmitting, setIsSubmitting] = useState(false);
  const { login, error: authError } = useAuth();
  const navigate = useNavigate();

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setFormData(prevState => ({
      ...prevState,
      [name]: type === 'checkbox' ? checked : value
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);

    try {
      // Подготавливаем данные для отправки
      const loginData = {
        user_login: formData.user_login,
        password: formData.password
      };

      await login(loginData);
      
      // Успешный вход - перенаправляем пользователя
      navigate('/dashboard'); // или на другую страницу
      
    } catch (error) {
      // Ошибка уже обработана в контексте, можно добавить дополнительную логику
      console.error('Login error:', error);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div>
      <section className="hero" style={{background: 'linear-gradient(rgba(98, 167, 68, 0.8), rgba(98, 167, 68, 0.9))', padding: '60px 0'}}>
        <div className="container">
          <h1 className="hero-title">Вход в систему</h1>
          <p className="hero-subtitle">Доступ к персональному кабинету ЦОДД</p>
        </div>
      </section>

      <section className="section">
        <div className="container">
          <div className="login-container">
            <div className="login-form-wrapper">
              <h2 className="section-title">Авторизация</h2>
              
              {/* Отображение ошибок */}
              {authError && (
                <div className="error-message" style={{
                  color: 'red',
                  padding: '10px',
                  marginBottom: '20px',
                  border: '1px solid red',
                  borderRadius: '4px',
                  backgroundColor: '#ffe6e6'
                }}>
                  Ошибка авторизации: {authError}
                </div>
              )}

              <form onSubmit={handleSubmit} className="login-form">
                <div className="form-group">
                  <label htmlFor="user_login" className="form-label">Логин</label>
                  <input
                    type="text"
                    id="user_login"
                    name="user_login"
                    className="form-input"
                    placeholder="Введите ваш логин"
                    value={formData.user_login}
                    onChange={handleChange}
                    required
                    disabled={isSubmitting}
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="password" className="form-label">Пароль</label>
                  <input
                    type="password"
                    id="password"
                    name="password"
                    className="form-input"
                    placeholder="Введите ваш пароль"
                    value={formData.password}
                    onChange={handleChange}
                    required
                    disabled={isSubmitting}
                  />
                </div>

                <div className="form-options">
                  <label className="checkbox-label">
                    <input
                      type="checkbox"
                      name="rememberMe"
                      checked={formData.rememberMe}
                      onChange={handleChange}
                      disabled={isSubmitting}
                    />
                    <span className="checkmark"></span>
                    Запомнить меня
                  </label>
                  
                  <Link to="/forgot-password" className="forgot-link">Забыли пароль?</Link>
                </div>

                <button 
                  type="submit" 
                  className="login-button"
                  disabled={isSubmitting}
                >
                  {isSubmitting ? 'Вход...' : 'Войти'}
                </button>

                <div className="login-links">
                  <p>Нет аккаунта? <Link to="/register">Зарегистрироваться</Link></p>
                </div>
              </form>
            </div>

            <div className="login-info">
              <h3>Возможности личного кабинета</h3>
              <ul className="features-list">
                <li>📊 Просмотр статуса заявок на услуги</li>
                <li>📝 Подача новых заявок онлайн</li>
                <li>💳 История платежей и заказов</li>
                <li>🔔 Уведомления о статусе проектов</li>
                <li>📋 Доступ к персональным документам</li>
              </ul>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};

export default Login;