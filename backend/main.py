from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import mysql.connector
from mysql.connector import Error
import os
from dotenv import load_dotenv
import bcrypt
import jwt
from datetime import datetime, timedelta
from pydantic import BaseModel, EmailStr, ConfigDict
from typing import Optional, List
import uuid

# Cargar variables de entorno
load_dotenv()

app = FastAPI(title="AgroDeet API", version="1.0.0")

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuración
SECRET_KEY = os.getenv('SECRET_KEY')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Montar directorio de uploads
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Schemas
class UserBase(BaseModel):
    username: str
    email: EmailStr
    bio: Optional[str] = None

class UserCreate(UserBase):
    password: str

class UserResponse(UserBase):
    id: int
    role: str
    is_active: bool
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class PostBase(BaseModel):
    content: str

class PostCreate(PostBase):
    pass

class PostResponse(PostBase):
    id: int
    owner_id: int
    is_active: bool
    created_at: datetime
    author: UserResponse
    images: List[str] = []
    like_count: int = 0
    comment_count: int = 0
    is_liked: bool = False
    is_favorited: bool = False
    
    model_config = ConfigDict(from_attributes=True)

class CommentBase(BaseModel):
    content: str
    post_id: int

class CommentCreate(CommentBase):
    pass

class CommentResponse(CommentBase):
    id: int
    author_id: int
    created_at: datetime
    author: UserResponse
    
    model_config = ConfigDict(from_attributes=True)

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

# Database connection
def get_db_connection():
    try:
        connection = mysql.connector.connect(
            host=os.getenv('DB_HOST'),
            database=os.getenv('DB_NAME'),
            user=os.getenv('DB_USER'),
            password=os.getenv('DB_PASSWORD')
        )
        return connection
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None

# Auth utilities
def verify_password(plain_password, hashed_password):
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def get_password_hash(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_current_user(token: str, db):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        email = payload.get("sub")
        if email is None:
            return None
        
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email = %s AND is_active = 1", (email,))
        user = cursor.fetchone()
        return user
    except jwt.JWTError:
        return None

# Auth routes
@app.post("/auth/register", response_model=Token)
async def register(user: UserCreate):
    db = get_db_connection()
    if not db:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = db.cursor(dictionary=True)
        
        # Check if user exists
        cursor.execute("SELECT id FROM users WHERE email = %s OR username = %s", 
                      (user.email, user.username))
        existing_user = cursor.fetchone()
        if existing_user:
            raise HTTPException(status_code=400, detail="El email o username ya está registrado")
        
        # Create user
        hashed_password = get_password_hash(user.password)
        cursor.execute("""
            INSERT INTO users (username, email, hashed_password, bio)
            VALUES (%s, %s, %s, %s)
        """, (user.username, user.email, hashed_password, user.bio))
        
        db.commit()
        user_id = cursor.lastrowid
        
        # Get created user
        cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
        new_user = cursor.fetchone()
        
        # Create token
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": new_user['email'], "user_id": new_user['id']},
            expires_delta=access_token_expires
        )
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": new_user
        }
        
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Error de base de datos: {str(e)}")
    finally:
        if db.is_connected():
            db.close()

@app.post("/auth/login", response_model=Token)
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
        
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": user['email'], "user_id": user['id']},
            expires_delta=access_token_expires
        )
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": user
        }
        
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Error de base de datos: {str(e)}")
    finally:
        if db.is_connected():
            db.close()

# Posts routes
@app.get("/posts", response_model=List[PostResponse])
async def get_posts(authorization: str = None):
    db = get_db_connection()
    if not db:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        token = authorization.replace("Bearer ", "") if authorization else None
        current_user = get_current_user(token, db) if token else None
        
        cursor = db.cursor(dictionary=True)
        cursor.execute("""
            SELECT p.*, u.username, u.email, u.bio, u.role, u.created_at as user_created_at
            FROM posts p
            JOIN users u ON p.owner_id = u.id
            WHERE p.is_active = 1
            ORDER BY p.created_at DESC
        """)
        posts = cursor.fetchall()
        
        for post in posts:
            # Get images
            cursor.execute("SELECT path FROM post_images WHERE post_id = %s", (post['id'],))
            images = cursor.fetchall()
            post['images'] = [img['path'] for img in images]
            
            # Get like count
            cursor.execute("SELECT COUNT(*) as like_count FROM likes WHERE post_id = %s", (post['id'],))
            like_result = cursor.fetchone()
            post['like_count'] = like_result['like_count'] if like_result else 0
            
            # Get comment count
            cursor.execute("SELECT COUNT(*) as comment_count FROM comments WHERE post_id = %s", (post['id'],))
            comment_result = cursor.fetchone()
            post['comment_count'] = comment_result['comment_count'] if comment_result else 0
            
            # Check if current user liked the post
            if current_user:
                cursor.execute("SELECT id FROM likes WHERE post_id = %s AND user_id = %s", 
                             (post['id'], current_user['id']))
                post['is_liked'] = cursor.fetchone() is not None
            else:
                post['is_liked'] = False
            
            # Check if current user favorited the post
            if current_user:
                cursor.execute("SELECT id FROM favorites WHERE post_id = %s AND user_id = %s", 
                             (post['id'], current_user['id']))
                post['is_favorited'] = cursor.fetchone() is not None
            else:
                post['is_favorited'] = False
            
            # Structure author
            post['author'] = {
                'id': post['owner_id'],
                'username': post['username'],
                'email': post['email'],
                'bio': post['bio'],
                'role': post['role'],
                'created_at': post['user_created_at']
            }
        
        return posts
        
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Error de base de datos: {str(e)}")
    finally:
        if db.is_connected():
            db.close()

@app.post("/posts", response_model=PostResponse)
async def create_post(post: PostCreate, authorization: str = None):
    db = get_db_connection()
    if not db:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    if not authorization:
        raise HTTPException(status_code=401, detail="Token requerido")
    
    token = authorization.replace("Bearer ", "")
    current_user = get_current_user(token, db)
    if not current_user:
        raise HTTPException(status_code=401, detail="Token inválido")
    
    try:
        cursor = db.cursor(dictionary=True)
        
        cursor.execute("""
            INSERT INTO posts (content, owner_id)
            VALUES (%s, %s)
        """, (post.content, current_user['id']))
        
        db.commit()
        post_id = cursor.lastrowid
        
        # Get created post
        cursor.execute("""
            SELECT p.*, u.username, u.email, u.bio, u.role, u.created_at as user_created_at
            FROM posts p
            JOIN users u ON p.owner_id = u.id
            WHERE p.id = %s
        """, (post_id,))
        new_post = cursor.fetchone()
        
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
            'created_at': new_post['user_created_at']
        }
        
        return new_post
        
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Error de base de datos: {str(e)}")
    finally:
        if db.is_connected():
            db.close()

@app.post("/posts/{post_id}/like")
async def toggle_like(post_id: int, authorization: str = None):
    db = get_db_connection()
    if not db:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    if not authorization:
        raise HTTPException(status_code=401, detail="Token requerido")
    
    token = authorization.replace("Bearer ", "")
    current_user = get_current_user(token, db)
    if not current_user:
        raise HTTPException(status_code=401, detail="Token inválido")
    
    try:
        cursor = db.cursor(dictionary=True)
        
        # Check if already liked
        cursor.execute("SELECT id FROM likes WHERE post_id = %s AND user_id = %s", 
                      (post_id, current_user['id']))
        existing_like = cursor.fetchone()
        
        if existing_like:
            # Remove like
            cursor.execute("DELETE FROM likes WHERE id = %s", (existing_like['id'],))
            action = "unliked"
        else:
            # Add like
            cursor.execute("INSERT INTO likes (user_id, post_id) VALUES (%s, %s)", 
                          (current_user['id'], post_id))
            action = "liked"
        
        db.commit()
        
        # Get new count
        cursor.execute("SELECT COUNT(*) as like_count FROM likes WHERE post_id = %s", (post_id,))
        like_count = cursor.fetchone()['like_count']
        
        return {"action": action, "like_count": like_count}
        
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Error de base de datos: {str(e)}")
    finally:
        if db.is_connected():
            db.close()

@app.post("/posts/{post_id}/comments", response_model=CommentResponse)
async def create_comment(post_id: int, comment: CommentCreate, authorization: str = None):
    db = get_db_connection()
    if not db:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    if not authorization:
        raise HTTPException(status_code=401, detail="Token requerido")
    
    token = authorization.replace("Bearer ", "")
    current_user = get_current_user(token, db)
    if not current_user:
        raise HTTPException(status_code=401, detail="Token inválido")
    
    try:
        cursor = db.cursor(dictionary=True)
        
        cursor.execute("""
            INSERT INTO comments (content, author_id, post_id)
            VALUES (%s, %s, %s)
        """, (comment.content, current_user['id'], post_id))
        
        db.commit()
        comment_id = cursor.lastrowid
        
        # Get created comment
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
            'created_at': new_comment['user_created_at']
        }
        
        return new_comment
        
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Error de base de datos: {str(e)}")
    finally:
        if db.is_connected():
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
                'created_at': comment['user_created_at']
            }
        
        return comments
        
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Error de base de datos: {str(e)}")
    finally:
        if db.is_connected():
            db.close()

@app.get("/")
async def root():
    return {"message": "Bienvenido a AgroDeet API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000, reload=True)