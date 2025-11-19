import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { postsAPI } from '../services/api';

const CreatePost = () => {
  const [content, setContent] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      await postsAPI.createPost({ content });
      navigate('/feed');
    } catch (error) {
      setError(error.response?.data?.detail || 'Error al crear el post');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container-sm">
      <h1 className="form-title mb-8">Crear Nuevo Post</h1>
      
      {error && (
        <div className="alert alert-error mb-4">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="card">
        <div className="form-group">
          <label htmlFor="content" className="form-label">
            Comparte tu tip de agricultura urbana
          </label>
          <textarea
            id="content"
            value={content}
            onChange={(e) => setContent(e.target.value)}
            required
            rows="6"
            className="form-textarea"
            placeholder="¿Qué consejo quieres compartir sobre agricultura urbana?"
          />
        </div>
        
        <div className="flex justify-between items-center">
          <button
            type="button"
            onClick={() => navigate('/feed')}
            className="btn btn-secondary"
          >
            Cancelar
          </button>
          <button
            type="submit"
            disabled={loading || !content.trim()}
            className="btn btn-primary"
          >
            {loading ? 'Publicando...' : 'Publicar'}
          </button>
        </div>
      </form>
    </div>
  );
};

export default CreatePost;