import React from 'react';
import { Link } from 'react-router-dom';

const Header = () => {
    return (
        <header className="header">
            <div className="container">
                <div className="header-content">
                    <Link to="/" className="logo">
                        <div className="logo-icon">ЦОДД</div>
                        <div className="logo-text">
                            <div className="logo-title">Центр организации</div>
                            <div className="logo-title">дорожного движения</div>
                            {/* <div className="logo-subtitle">Смоленской области</div> */}
                        </div>
                    </Link>

                    <nav className="nav-menu">
                        <Link to="/" className="nav-link">Главная</Link>
                        <Link to="/about" className="nav-link">О ЦОДД</Link>
                        <Link to="/team" className="nav-link">Команда</Link>
                        <Link to="/projects" className="nav-link">Проекты</Link>
                        <Link to="/news" className="nav-link">Новости</Link>
                        <Link to="/documents" className="nav-link">Документы</Link>
                        <Link to="/vacancies" className="nav-link">Вакансии</Link>
                        <Link to="/services" className="nav-link">Услуги</Link>
                        <Link to="/contacts" className="nav-link">Контакты</Link>
                        <Link to="/login" className="nav-link login-link">Войти</Link>
                    </nav>
                </div>
            </div>
        </header>
    );
};

export default Header;