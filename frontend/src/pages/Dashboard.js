import React from 'react';
import { useAuth } from '../contexts/AuthContext';

const Dashboard = () => {
  const { user, logout } = useAuth();

  return (
    <div style={{ padding: '20px' }}>
      <h1>Личный кабинет</h1>
      <p>Добро пожаловать в личный кабинет ЦОДД!</p>
      <p>Вы успешно авторизованы.</p>
      
      <button 
        onClick={logout}
        style={{
          padding: '10px 20px',
          backgroundColor: '#62a744',
          color: 'white',
          border: 'none',
          borderRadius: '5px',
          cursor: 'pointer'
        }}
      >
        Выйти
      </button>
    </div>
  );
};

export default Dashboard;