import React, { useState } from 'react';
import { postsAPI } from '../services/api';

const PostCard = ({ post, onUpdate }) => {
  const [isLiked, setIsLiked] = useState(post.is_liked);
  const [likeCount, setLikeCount] = useState(post.like_count);
  const [showComments, setShowComments] = useState(false);
  const [comments, setComments] = useState([]);
  const [newComment, setNewComment] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const handleLike = async () => {
    try {
      const response = await postsAPI.toggleLike(post.id);
      setIsLiked(!isLiked);
      setLikeCount(response.data.like_count);
      if (onUpdate) onUpdate();
    } catch (error) {
      console.error('Error al dar like:', error);
    }
  };

  const handleShowComments = async () => {
    if (!showComments && comments.length === 0) {
      setIsLoading(true);
      try {
        const response = await postsAPI.getComments(post.id);
        setComments(response.data);
      } catch (error) {
        console.error('Error al cargar comentarios:', error);
      } finally {
        setIsLoading(false);
      }
    }
    setShowComments(!showComments);
  };

  const handleAddComment = async (e) => {
    e.preventDefault();
    if (!newComment.trim()) return;

    try {
      const response = await postsAPI.createComment(post.id, {
        content: newComment,
        post_id: post.id
      });
      
      // Agregar el nuevo comentario a la lista
      setComments([...comments, response.data]);
      setNewComment('');
      
      // Actualizar el contador en el post principal
      if (onUpdate) onUpdate();
    } catch (error) {
      console.error('Error al agregar comentario:', error);
    }
  };

  // Función para generar color del avatar basado en el username
  const getAvatarColor = (username) => {
    const colors = [
      'linear-gradient(135deg, #667eea, #764ba2)',
      'linear-gradient(135deg, #f093fb, #f5576c)',
      'linear-gradient(135deg, #4facfe, #00f2fe)',
      'linear-gradient(135deg, #43e97b, #38f9d7)',
      'linear-gradient(135deg, #fa709a, #fee140)',
      'linear-gradient(135deg, #a8edea, #fed6e3)'
    ];
    const index = username.length % colors.length;
    return colors[index];
  };

  // Formatear fecha
  const formatDate = (dateString) => {
    const date = new Date(dateString);
    const now = new Date();
    const diffTime = Math.abs(now - date);
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
    
    if (diffDays === 1) return 'Hoy';
    if (diffDays === 2) return 'Ayer';
    if (diffDays <= 7) return `Hace ${diffDays - 1} días`;
    
    return date.toLocaleDateString('es-ES', {
      day: 'numeric',
      month: 'short',
      year: 'numeric'
    });
  };

  return (
    <div className="post-card">
      {/* Header del post */}
      <div className="post-header">
        <div 
          className="user-avatar"
          style={{ background: getAvatarColor(post.author.username) }}
        >
          {post.author.username.charAt(0).toUpperCase()}
        </div>
        <div className="user-info">
          <h3>{post.author.username}</h3>
          <p className="post-date">{formatDate(post.created_at)}</p>
        </div>
      </div>

      {/* Contenido del post */}
      <div className="post-content">
        {post.content}
      </div>

      {/* Stats y acciones */}
      <div className="post-stats">
        <span>{likeCount} {likeCount === 1 ? 'like' : 'likes'}</span>
        <span>{post.comment_count} {post.comment_count === 1 ? 'comentario' : 'comentarios'}</span>
      </div>

      {/* Botones de acción */}
      <div className="post-actions">
        <button
          onClick={handleLike}
          className={`action-btn ${isLiked ? 'liked' : ''}`}
        >
          {isLiked ? '❤️ Me gusta' : '🤍 Me gusta'}
        </button>
        <button
          onClick={handleShowComments}
          className="action-btn"
        >
          💬 Comentar
        </button>
      </div>

      {/* Sección de comentarios */}
      {showComments && (
        <div className="comments-section">
          {/* Formulario de comentario */}
          <form onSubmit={handleAddComment} className="comment-form">
            <textarea
              value={newComment}
              onChange={(e) => setNewComment(e.target.value)}
              placeholder="Escribe un comentario..."
              className="w-full p-3 border border-gray-300 rounded-lg resize-none focus:outline-none focus:ring-2 focus:ring-green-500"
              rows="3"
            />
            <div className="flex justify-end mt-3">
              <button
                type="submit"
                className="btn btn-primary"
                disabled={!newComment.trim()}
              >
                Publicar comentario
              </button>
            </div>
          </form>

          {/* Lista de comentarios */}
          <div className="comments-list">
            {isLoading ? (
              <div className="loading">
                <div>Cargando comentarios...</div>
              </div>
            ) : comments.length === 0 ? (
              <div className="empty-comments">
                <div className="empty-comments-icon">💬</div>
                <p className="empty-comments-text">
                  Sé el primero en comentar
                </p>
              </div>
            ) : (
              comments.map((comment) => (
                <div key={comment.id} className="comment">
                  <div className="comment-header">
                    <div 
                      className="comment-avatar"
                      style={{ background: getAvatarColor(comment.author.username) }}
                    >
                      {comment.author.username.charAt(0).toUpperCase()}
                    </div>
                    <span className="comment-author">{comment.author.username}</span>
                    <span className="comment-date">{formatDate(comment.created_at)}</span>
                  </div>
                  <div className="comment-content">
                    {comment.content}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default PostCard;