import React from 'react';
import { Link } from 'react-router-dom';

const Home = () => {
    return (
        <div>
            <section className="hero">
                <div className="container">
                    <h1 className="hero-title">Центр организации дорожного движения</h1>
                    <p className="hero-subtitle">
                        Добро пожаловать на сайт ЦОДД города Смоленск
                    </p>
                    <Link to="/services" className="cta-button">Наши услуги</Link>
                </div>
            </section>
        </div>
    );
};

export default Home;