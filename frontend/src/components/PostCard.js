import React, { useState } from 'react';
import { postsAPI } from '../services/api';

const PostCard = ({ post, onUpdate }) => {
  const [isLiked, setIsLiked] = useState(post.is_liked);
  const [likeCount, setLikeCount] = useState(post.like_count);
  const [showComments, setShowComments] = useState(false);
  const [comments, setComments] = useState([]);
  const [newComment, setNewComment] = useState('');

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
    if (!showComments) {
      try {
        const response = await postsAPI.getComments(post.id);
        setComments(response.data);
      } catch (error) {
        console.error('Error al cargar comentarios:', error);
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
      setComments([...comments, response.data]);
      setNewComment('');
      if (onUpdate) onUpdate();
    } catch (error) {
      console.error('Error al agregar comentario:', error);
    }
  };

  return (
    <div className="bg-white rounded-lg shadow-md p-6 mb-4">
      {/* Header del post */}
      <div className="flex items-center mb-4">
        <div className="w-10 h-10 bg-green-500 rounded-full flex items-center justify-center text-white font-bold">
          {post.author.username.charAt(0).toUpperCase()}
        </div>
        <div className="ml-3">
          <h3 className="font-semibold">{post.author.username}</h3>
          <p className="text-gray-500 text-sm">
            {new Date(post.created_at).toLocaleDateString()}
          </p>
        </div>
      </div>

      {/* Contenido del post */}
      <p className="text-gray-800 mb-4 whitespace-pre-wrap">{post.content}</p>

      {/* Stats y acciones */}
      <div className="flex justify-between items-center text-sm text-gray-500 mb-3">
        <span>{likeCount} likes</span>
        <span>{post.comment_count} comentarios</span>
      </div>

      {/* Botones de acción */}
      <div className="flex border-t border-b border-gray-200 py-2">
        <button
          onClick={handleLike}
          className={`flex-1 flex items-center justify-center py-2 ${
            isLiked ? 'text-red-500' : 'text-gray-500'
          } hover:text-red-600`}
        >
          ❤️ {isLiked ? 'Liked' : 'Like'}
        </button>
        <button
          onClick={handleShowComments}
          className="flex-1 flex items-center justify-center py-2 text-gray-500 hover:text-blue-600"
        >
          💬 Comentar
        </button>
      </div>

      {/* Sección de comentarios */}
      {showComments && (
        <div className="mt-4">
          <form onSubmit={handleAddComment} className="mb-4">
            <textarea
              value={newComment}
              onChange={(e) => setNewComment(e.target.value)}
              placeholder="Escribe un comentario..."
              className="w-full p-3 border border-gray-300 rounded-lg resize-none focus:outline-none focus:ring-2 focus:ring-green-500"
              rows="3"
            />
            <button
              type="submit"
              className="mt-2 bg-green-600 text-white px-4 py-2 rounded-lg hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-green-500"
            >
              Comentar
            </button>
          </form>

          <div className="space-y-3">
            {comments.map((comment) => (
              <div key={comment.id} className="border-b border-gray-200 pb-3">
                <div className="flex items-center mb-2">
                  <div className="w-8 h-8 bg-blue-500 rounded-full flex items-center justify-center text-white text-sm font-bold mr-2">
                    {comment.author.username.charAt(0).toUpperCase()}
                  </div>
                  <span className="font-semibold">{comment.author.username}</span>
                </div>
                <p className="text-gray-700">{comment.content}</p>
                <p className="text-gray-400 text-xs mt-1">
                  {new Date(comment.created_at).toLocaleDateString()}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default PostCard;