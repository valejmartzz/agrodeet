import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const Navbar = () => {
  const { user, logout, isAuthenticated } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  return (
    <nav className="navbar">
      <div className="nav-container">
        <Link to="/" className="nav-logo">
          🌱 AgroDeet
        </Link>
        
        <div className="nav-links">
          <Link to="/" className="nav-link">
            Inicio
          </Link>
          
          {isAuthenticated ? (
            <>
              <Link to="/feed" className="nav-link">
                Feed
              </Link>
              <Link to="/create-post" className="nav-link">
                Crear Post
              </Link>
              <span className="nav-user">Hola, {user?.username}</span>
              <button 
                onClick={handleLogout}
                className="btn btn-secondary"
              >
                Cerrar Sesión
              </button>
            </>
          ) : (
            <>
              <Link to="/login" className="nav-link">
                Iniciar Sesión
              </Link>
              <Link to="/register" className="btn btn-primary">
                Registrarse
              </Link>
            </>
          )}
        </div>
      </div>
    </nav>
  );
};

export default Navbar;