import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';

const Login = () => {
  const [formData, setFormData] = useState({
    email: '',
    password: '',
    rememberMe: false
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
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
    setLoading(true);
    setError('');

    // Локальная проверка для админа (без запроса к серверу)
    if (formData.email === 'admin' && formData.password === 'admin') {
      localStorage.setItem('isAdmin', 'true');
      localStorage.setItem('access_token', 'admin-token');
      setLoading(false);
      navigate('/admin/dashboard');
      return;
    }

    // Обычная авторизация через бэкенд
    try {
      const response = await fetch('http://localhost:8000/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_login: formData.email,
          password: formData.password
        })
      });

      if (!response.ok) {
        const errData = await response.json();
        setError(errData.detail || 'Ошибка входа');
        setLoading(false);
        return;
      }

      const data = await response.json();
      
      localStorage.setItem('access_token', data.access_token);
      if (formData.rememberMe) {
        localStorage.setItem('refresh_token', data.refresh_token);
      }

      if (data.role === 'admin' || formData.email === 'admin') {
        localStorage.setItem('isAdmin', 'true');
        navigate('/admin/dashboard');
      } else {
        navigate('/');
      }
      
    } catch (err) {
      console.error('Ошибка подключения:', err);
      setError('Сервер недоступен. Проверьте подключение.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <section className="hero" style={{background: 'linear-gradient(rgba(98, 167, 68, 0.8), rgba(98, 167, 68, 0.9))', padding: '60px 0'}}>
        <div className="container">
          <h1 className="hero-title">Вход в систему</h1>
        </div>
      </section>

      <section className="section">
        <div className="container">
          <div style={{maxWidth: '500px', margin: '0 auto'}}>
            <div style={{background: 'white', padding: '40px', borderRadius: '10px', boxShadow: '0 5px 15px rgba(0,0,0,0.1)'}}>
              <h2 style={{textAlign: 'center', marginBottom: '30px', color: '#2c3e50'}}>Авторизация</h2>
              
              {error && (
                <div style={{
                  background: '#f8d7da',
                  color: '#721c24',
                  border: '1px solid #f5c6cb',
                  borderRadius: '5px',
                  padding: '10px',
                  marginBottom: '20px',
                  fontSize: '14px'
                }}>
                  {error}
                </div>
              )}
              
              <form onSubmit={handleSubmit}>
                <div style={{marginBottom: '20px'}}>
                  <label style={{display: 'block', marginBottom: '8px', fontWeight: '600'}}>Email или логин</label>
                  <input
                    type="text"
                    name="email"
                    style={{width: '100%', padding: '12px 15px', border: '2px solid #e0e0e0', borderRadius: '6px', fontSize: '16px'}}
                    placeholder="Введите ваш email или логин"
                    value={formData.email}
                    onChange={handleChange}
                    required
                  />
                </div>

                <div style={{marginBottom: '20px'}}>
                  <label style={{display: 'block', marginBottom: '8px', fontWeight: '600'}}>Пароль</label>
                  <input
                    type="password"
                    name="password"
                    style={{width: '100%', padding: '12px 15px', border: '2px solid #e0e0e0', borderRadius: '6px', fontSize: '16px'}}
                    placeholder="Введите ваш пароль"
                    value={formData.password}
                    onChange={handleChange}
                    required
                  />
                </div>

                <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '25px'}}>
                  <label style={{display: 'flex', alignItems: 'center'}}>
                    <input
                      type="checkbox"
                      name="rememberMe"
                      checked={formData.rememberMe}
                      onChange={handleChange}
                      style={{marginRight: '8px'}}
                    />
                    Запомнить меня
                  </label>
                  
                  <a href="#forgot" style={{color: '#62a744', textDecoration: 'none', fontSize: '14px'}}>Забыли пароль?</a>
                </div>

                <button 
                  type="submit" 
                  disabled={loading}
                  style={{
                    width: '100%', 
                    background: loading ? '#ccc' : 'linear-gradient(135deg, #62a744, #558b3d)',
                    color: 'white', 
                    border: 'none', 
                    padding: '14px',
                    borderRadius: '6px', 
                    fontSize: '16px', 
                    fontWeight: '600',
                    cursor: loading ? 'not-allowed' : 'pointer'
                  }}
                >
                  {loading ? 'Загрузка...' : 'Войти'}
                </button>

                <div style={{
                  background: '#fff3cd',
                  border: '1px solid #ffeaa7',
                  borderRadius: '5px',
                  padding: '15px',
                  marginTop: '20px',
                  fontSize: '14px'
                }}>
                </div>
              </form>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};

export default Login;