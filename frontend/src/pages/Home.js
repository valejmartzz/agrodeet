import React from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const Home = () => {
  const { isAuthenticated } = useAuth();

  return (
    <div className="home-container">
      <div className="container">
        <h1 className="home-title">
          Bienvenido a <span className="accent">AgroDeet</span>
        </h1>
        <p className="home-subtitle">
          La red social para compartir tips y experiencias de agricultura urbana
        </p>
        
        <div className="features-grid">
          <div className="feature-card">
            <div className="feature-icon">🌿</div>
            <h3 className="feature-title">Comparte Tips</h3>
            <p className="feature-description">
              Comparte tus conocimientos sobre cultivos urbanos y técnicas de agricultura
            </p>
          </div>
          
          <div className="feature-card">
            <div className="feature-icon">👥</div>
            <h3 className="feature-title">Conecta</h3>
            <p className="feature-description">
              Conecta con otros entusiastas de la agricultura urbana
            </p>
          </div>
          
          <div className="feature-card">
            <div className="feature-icon">📚</div>
            <h3 className="feature-title">Aprende</h3>
            <p className="feature-description">
              Aprende nuevas técnicas y métodos de cultivo sostenible
            </p>
          </div>
        </div>

        <div className="home-actions">
          {!isAuthenticated ? (
            <>
              <Link to="/register" className="btn btn-primary btn-large">
                Comenzar Ahora
              </Link>
              <Link to="/login" className="btn btn-secondary btn-large">
                Iniciar Sesión
              </Link>
            </>
          ) : (
            <>
              <Link to="/feed" className="btn btn-primary btn-large">
                Ver Feed
              </Link>
              <Link to="/create-post" className="btn btn-secondary btn-large">
                Crear Post
              </Link>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default Home;