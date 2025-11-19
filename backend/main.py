from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional, List
import mysql.connector
from mysql.connector import Error
import os
from dotenv import load_dotenv
import bcrypt
import jwt
from datetime import datetime, timedelta

# Importar el módulo de base de datos
from database import get_db_connection, create_database

load_dotenv()

app = FastAPI(title="AgroDeet API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SECRET_KEY = os.getenv('SECRET_KEY', 'clave-secreta-agrodeet-2025')
ALGORITHM = "HS256"
security = HTTPBearer()

# Schemas
class UserCreate(BaseModel):
    username: str
    email: str
    password: str
    bio: Optional[str] = None

class LoginRequest(BaseModel):
    email: str
    password: str

class PostCreate(BaseModel):
    content: str

class CommentCreate(BaseModel):
    content: str
    post_id: int

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    bio: Optional[str]
    role: str
    is_active: bool
    created_at: datetime

class PostResponse(BaseModel):
    id: int
    content: str
    owner_id: int
    is_active: bool
    created_at: datetime
    author: UserResponse
    images: List[str] = []
    like_count: int = 0
    comment_count: int = 0
    is_liked: bool = False
    is_favorited: bool = False

class CommentResponse(BaseModel):
    id: int
    content: str
    author_id: int
    post_id: int
    created_at: datetime
    author: UserResponse

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

# Auth utilities
def get_password_hash(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(plain_password, hashed_password):
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=7)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Token inválido")

def get_current_user(payload: dict = Depends(verify_token)):
    db = get_db_connection()
    if not db:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = db.cursor(dictionary=True)
        user_id = payload.get("user_id")
        cursor.execute("SELECT id, username, email, bio, role, is_active, created_at FROM users WHERE id = %s AND is_active = 1", (user_id,))
        user = cursor.fetchone()
        
        if not user:
            raise HTTPException(status_code=401, detail="Usuario no encontrado")
        
        return user
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    finally:
        if db and db.is_connected():
            db.close()

# Auth Routes
@app.post("/auth/register", response_model=TokenResponse)
async def register(user: UserCreate):
    db = get_db_connection()
    if not db:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = db.cursor(dictionary=True)
        
        # Verificar si el usuario ya existe
        cursor.execute("SELECT id FROM users WHERE email = %s OR username = %s", 
                      (user.email, user.username))
        existing_user = cursor.fetchone()
        if existing_user:
            raise HTTPException(status_code=400, detail="El email o username ya está registrado")
        
        # Crear usuario en la base de datos
        hashed_password = get_password_hash(user.password)
        cursor.execute(
            "INSERT INTO users (username, email, hashed_password, bio) VALUES (%s, %s, %s, %s)",
            (user.username, user.email, hashed_password, user.bio)
        )
        db.commit()
        
        # Obtener el usuario creado
        user_id = cursor.lastrowid
        cursor.execute("SELECT id, username, email, bio, role, is_active, created_at FROM users WHERE id = %s", (user_id,))
        new_user = cursor.fetchone()
        
        # Crear token
        access_token = create_access_token({"sub": user.email, "user_id": user_id})
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": new_user
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")
    finally:
        if db and db.is_connected():
            db.close()

@app.post("/auth/login", response_model=TokenResponse)
async def login(login_data: LoginRequest):
    db = get_db_connection()
    if not db:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email = %s AND is_active = 1", (login_data.email,))
        user = cursor.fetchone()
        
        if not user or not verify_password(login_data.password, user['hashed_password']):
            raise HTTPException(status_code=401, detail="Credenciales incorrectas")
        
        access_token = create_access_token({"sub": user['email'], "user_id": user['id']})
        
        user_response = {
            "id": user['id'],
            "username": user['username'],
            "email": user['email'],
            "bio": user['bio'],
            "role": user['role'],
            "is_active": user['is_active'],
            "created_at": user['created_at']
        }
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": user_response
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")
    finally:
        if db and db.is_connected():
            db.close()

# Posts Routes
@app.get("/posts", response_model=List[PostResponse])
async def get_posts(current_user: dict = Depends(get_current_user)):
    db = get_db_connection()
    if not db:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = db.cursor(dictionary=True)
        
        # Obtener posts con información del autor
        cursor.execute("""
            SELECT p.*, u.username, u.email, u.bio, u.role, u.created_at as user_created_at
            FROM posts p
            JOIN users u ON p.owner_id = u.id
            WHERE p.is_active = 1
            ORDER BY p.created_at DESC
        """)
        posts = cursor.fetchall()
        
        for post in posts:
            # Obtener imágenes
            cursor.execute("SELECT path FROM post_images WHERE post_id = %s", (post['id'],))
            images = cursor.fetchall()
            post['images'] = [img['path'] for img in images]
            
            # Obtener conteo de likes
            cursor.execute("SELECT COUNT(*) as like_count FROM likes WHERE post_id = %s", (post['id'],))
            like_result = cursor.fetchone()
            post['like_count'] = like_result['like_count'] if like_result else 0
            
            # Obtener conteo de comentarios
            cursor.execute("SELECT COUNT(*) as comment_count FROM comments WHERE post_id = %s", (post['id'],))
            comment_result = cursor.fetchone()
            post['comment_count'] = comment_result['comment_count'] if comment_result else 0
            
            # Verificar si el usuario actual dio like
            cursor.execute("SELECT id FROM likes WHERE post_id = %s AND user_id = %s", 
                         (post['id'], current_user['id']))
            post['is_liked'] = cursor.fetchone() is not None
            
            # Verificar si está en favoritos
            cursor.execute("SELECT id FROM favorites WHERE post_id = %s AND user_id = %s", 
                         (post['id'], current_user['id']))
            post['is_favorited'] = cursor.fetchone() is not None
            
            # Estructurar autor
            post['author'] = {
                'id': post['owner_id'],
                'username': post['username'],
                'email': post['email'],
                'bio': post['bio'],
                'role': post['role'],
                'is_active': True,
                'created_at': post['user_created_at']
            }
        
        return posts
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")
    finally:
        if db and db.is_connected():
            db.close()

@app.post("/posts", response_model=PostResponse)
async def create_post(post: PostCreate, current_user: dict = Depends(get_current_user)):
    db = get_db_connection()
    if not db:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = db.cursor(dictionary=True)
        
        # Insertar post en la base de datos
        cursor.execute(
            "INSERT INTO posts (content, owner_id) VALUES (%s, %s)",
            (post.content, current_user['id'])
        )
        db.commit()
        
        # Obtener el post creado
        post_id = cursor.lastrowid
        cursor.execute("""
            SELECT p.*, u.username, u.email, u.bio, u.role, u.created_at as user_created_at
            FROM posts p
            JOIN users u ON p.owner_id = u.id
            WHERE p.id = %s
        """, (post_id,))
        new_post = cursor.fetchone()
        
        # Agregar campos adicionales
        new_post['images'] = []
        new_post['like_count'] = 0
        new_post['comment_count'] = 0
        new_post['is_liked'] = False
        new_post['is_favorited'] = False
        new_post['author'] = {
            'id': current_user['id'],
            'username': new_post['username'],
            'email': new_post['email'],
            'bio': new_post['bio'],
            'role': new_post['role'],
            'is_active': True,
            'created_at': new_post['user_created_at']
        }
        
        return new_post
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")
    finally:
        if db and db.is_connected():
            db.close()

@app.post("/posts/{post_id}/like")
async def toggle_like(post_id: int, current_user: dict = Depends(get_current_user)):
    db = get_db_connection()
    if not db:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = db.cursor(dictionary=True)
        
        # Verificar si ya dio like
        cursor.execute("SELECT id FROM likes WHERE post_id = %s AND user_id = %s", 
                      (post_id, current_user['id']))
        existing_like = cursor.fetchone()
        
        if existing_like:
            # Quitar like
            cursor.execute("DELETE FROM likes WHERE id = %s", (existing_like['id'],))
            action = "unliked"
        else:
            # Dar like
            cursor.execute("INSERT INTO likes (user_id, post_id) VALUES (%s, %s)", 
                          (current_user['id'], post_id))
            action = "liked"
        
        db.commit()
        
        # Obtener nuevo conteo
        cursor.execute("SELECT COUNT(*) as like_count FROM likes WHERE post_id = %s", (post_id,))
        like_count = cursor.fetchone()['like_count']
        
        return {"action": action, "like_count": like_count}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")
    finally:
        if db and db.is_connected():
            db.close()

@app.post("/posts/{post_id}/comments", response_model=CommentResponse)
async def create_comment(post_id: int, comment: CommentCreate, current_user: dict = Depends(get_current_user)):
    db = get_db_connection()
    if not db:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = db.cursor(dictionary=True)
        
        # Insertar comentario en la base de datos
        cursor.execute(
            "INSERT INTO comments (content, author_id, post_id) VALUES (%s, %s, %s)",
            (comment.content, current_user['id'], post_id)
        )
        db.commit()
        
        # Obtener el comentario creado
        comment_id = cursor.lastrowid
        cursor.execute("""
            SELECT c.*, u.username, u.email, u.bio, u.role, u.created_at as user_created_at
            FROM comments c
            JOIN users u ON c.author_id = u.id
            WHERE c.id = %s
        """, (comment_id,))
        new_comment = cursor.fetchone()
        
        new_comment['author'] = {
            'id': current_user['id'],
            'username': new_comment['username'],
            'email': new_comment['email'],
            'bio': new_comment['bio'],
            'role': new_comment['role'],
            'is_active': True,
            'created_at': new_comment['user_created_at']
        }
        
        return new_comment
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")
    finally:
        if db and db.is_connected():
            db.close()

@app.get("/posts/{post_id}/comments", response_model=List[CommentResponse])
async def get_post_comments(post_id: int):
    db = get_db_connection()
    if not db:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = db.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT c.*, u.username, u.email, u.bio, u.role, u.created_at as user_created_at
            FROM comments c
            JOIN users u ON c.author_id = u.id
            WHERE c.post_id = %s
            ORDER BY c.created_at ASC
        """, (post_id,))
        comments = cursor.fetchall()
        
        for comment in comments:
            comment['author'] = {
                'id': comment['author_id'],
                'username': comment['username'],
                'email': comment['email'],
                'bio': comment['bio'],
                'role': comment['role'],
                'is_active': True,
                'created_at': comment['user_created_at']
            }
        
        return comments
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")
    finally:
        if db and db.is_connected():
            db.close()

# User Routes
@app.get("/users/me", response_model=UserResponse)
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    return current_user

@app.get("/")
async def root():
    return {"message": "AgroDeet API está funcionando!"}

@app.get("/health")
async def health():
    return {"status": "ok", "timestamp": datetime.now().isoformat()}

# Evento de startup para crear la base de datos al iniciar
@app.on_event("startup")
async def startup_event():
    print("🚀 Iniciando AgroDeet API...")
    create_database()
    print("✅ Base de datos verificada/creada")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)