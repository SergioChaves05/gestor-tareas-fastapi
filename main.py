from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from typing import List # <--- Asegurate de importar esto arriba del todo si usas Python viejo, si usas 3.10+ no hace falta
from sqlalchemy.orm import joinedload # <--- IMPORTANTE

# --- 1. CONFIGURACIÓN DE LA BASE DE DATOS (SQLAlchemy) ---
# Usaremos SQLite (se creará un archivo 'test.db' en tu carpeta)
DATABASE_URL = "sqlite:///./test.db"

# El motor que conecta con la DB
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
# La fábrica de sesiones (para interactuar con la DB)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
# La base para crear nuestros modelos (tablas)
Base = declarative_base()

# --- 2. MODELOS DB ACTUALIZADOS ---

class UsuarioDB(Base):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, index=True)
    email = Column(String, unique=True, index=True)
    
    # Relación: Un usuario tiene muchas tareas
    # "back_populates" avisa a la otra tabla de esta conexión
    tareas = relationship("TareaDB", back_populates="propietario")

class TareaDB(Base):
    __tablename__ = "tareas"
    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String, index=True)
    descripcion = Column(String, index=True)
    
    # La Clave Foránea (ForeignKey): Aquí guardamos el ID del usuario dueño de la tarea
    propietario_id = Column(Integer, ForeignKey("usuarios.id"))
    
    # Relación inversa: Una tarea sabe quién es su propietario
    propietario = relationship("UsuarioDB", back_populates="tareas")

# --- 3. EL ESQUEMA (Validación de datos con Pydantic) ---
# Esto define qué datos esperamos recibir del usuario
class UsuarioCrear(BaseModel):
    nombre: str
    email: str
# --- ESQUEMA PYDANTIC PARA TAREAS ---
class TareaCrear(BaseModel):
    titulo: str
    descripcion: str

# --- SCHEMAS DE LECTURA (Lo que ve el usuario final) ---

# 1. Cómo se ve una Tarea al leerla
class TareaRead(BaseModel):
    id: int
    titulo: str
    descripcion: str
    propietario_id: int

    class Config:
        from_attributes = True  # Esto permite leer datos de SQLAlchemy

# 2. Cómo se ve un Usuario al leerlo (¡Incluye la lista de tareas!)
class UsuarioRead(BaseModel):
    id: int
    nombre: str
    email: str
    # AQUÍ ESTÁ LA CLAVE: Una lista del esquema de arriba
    tareas: list[TareaRead] = [] 

    class Config:
        from_attributes = True

Base.metadata.create_all(bind=engine)
# --- 4. LA APP FASTAPI ---
app = FastAPI()

# Dependencia: Función para obtener la sesión de la DB y cerrarla al terminar
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- 5. ENDPOINTS (Las rutas de tu API) ---

# RUTA 1: Crear un usuario (POST)
@app.post("/usuarios/")
def crear_usuario(usuario: UsuarioCrear, db: Session = Depends(get_db)):
    # 1. VERIFICAR
    usuario_existente = db.query(UsuarioDB).filter(UsuarioDB.email == usuario.email).first()
    
    if usuario_existente:
        # Si existe, cortamos aquí y devolvemos un error 400 (Bad Request)
        raise HTTPException(status_code=400, detail="El email ya está registrado")

    # 2. CREAR: Si no existe, procedemos
    nuevo_usuario = UsuarioDB(nombre=usuario.nombre, email=usuario.email)
    db.add(nuevo_usuario)
    db.commit()
    db.refresh(nuevo_usuario)
    
    # 3. RESPONDER: Devolvemos un JSON limpio
    return {
        "mensaje": "Usuario creado con éxito",
        "id": nuevo_usuario.id,
        "nombre": nuevo_usuario.nombre,
        "email": nuevo_usuario.email
    }

# RUTA 2: Leer todos los usuarios (GET)
@app.get("/usuarios/", response_model=list[UsuarioRead])
def leer_usuarios(db: Session = Depends(get_db)):
    # Añadimos .options(joinedload(...)) para forzar la carga de tareas
    usuarios = db.query(UsuarioDB).options(joinedload(UsuarioDB.tareas)).all()
    return usuarios


# RUTA 3: Leer un usuario específico (GET)
@app.get("/usuarios/{user_id}", response_model=UsuarioRead)
def leer_usuario(user_id: int, db: Session = Depends(get_db)):
    # Aquí también
    usuario = db.query(UsuarioDB).options(joinedload(UsuarioDB.tareas)).filter(UsuarioDB.id == user_id).first()

    if usuario is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    return usuario

# --- RUTA 4: Borrar un usuario (DELETE) ---
@app.delete("/usuarios/{user_id}")
def borrar_usuario(user_id: int, db: Session = Depends(get_db)):
    # 1. Primero buscamos si existe
    usuario = db.query(UsuarioDB).filter(UsuarioDB.id == user_id).first()
    
    if usuario is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    # 2. Si existe, lo borramos
    db.delete(usuario)
    db.commit()
    
    return {"mensaje": f"Usuario {user_id} eliminado correctamente"}

# --- RUTA 5: Crear una tarea para un usuario específico ---
@app.post("/usuarios/{user_id}/tareas/")
def crear_tarea_para_usuario(
    user_id: int, 
    tarea: TareaCrear, 
    db: Session = Depends(get_db)
):
    # 1. Buscamos si el usuario existe
    usuario = db.query(UsuarioDB).filter(UsuarioDB.id == user_id).first()
    if usuario is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    # 2. Creamos la tarea vinculada a ese ID
    nueva_tarea = TareaDB(
        titulo=tarea.titulo, 
        descripcion=tarea.descripcion, 
        propietario_id=user_id  # <--- Aquí ocurre la vinculación mágica
    )
    
    db.add(nueva_tarea)
    db.commit()
    db.refresh(nueva_tarea)
    
    return nueva_tarea