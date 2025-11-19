import React, { useState, useEffect } from 'react';
import { postsAPI } from '../services/api';
import PostCard from '../components/PostCard';

const Feed = () => {
  const [posts, setPosts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchPosts = async () => {
    try {
      const response = await postsAPI.getPosts();
      setPosts(response.data);
    } catch (error) {
      setError('Error al cargar los posts');
      console.error('Error:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPosts();
  }, []);

  if (loading) {
    return (
      <div className="loading">
        <div>Cargando posts...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="alert alert-error">
        {error}
      </div>
    );
  }

  return (
    <div className="container-sm">
      <h1 className="form-title mb-8">Feed de AgroDeet</h1>
      
      {posts.length === 0 ? (
        <div className="empty-state">
          <div className="empty-state-icon">🌱</div>
          <h2 className="empty-state-title">No hay posts aún</h2>
          <p className="empty-state-description">
            Sé el primero en compartir un tip de agricultura urbana
          </p>
        </div>
      ) : (
        <div>
          {posts.map((post) => (
            <PostCard 
              key={post.id} 
              post={post} 
              onUpdate={fetchPosts}
            />
          ))}
        </div>
      )}
    </div>
  );
};

export default Feed;