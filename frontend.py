import streamlit as st
import requests
import pandas as pd

# Configuración de la página
st.set_page_config(page_title="Gestor de Tareas", layout="wide")
st.title("🚀 Mi Primera App Full-Stack")

# URL de tu API (donde está corriendo FastAPI)
API_URL = "http://127.0.0.1:8000"

# --- SIDEBAR: CREAR USUARIO ---
st.sidebar.header("Nuevo Usuario")
with st.sidebar.form("form_usuario"):
    nombre = st.text_input("Nombre")
    email = st.text_input("Email")
    submitted = st.form_submit_button("Crear Usuario")
    
    if submitted:
        if nombre and email:
            # Enviamos los datos a la API (POST)
            respuesta = requests.post(f"{API_URL}/usuarios/", json={"nombre": nombre, "email": email})
            if respuesta.status_code == 200:
                st.success("¡Usuario creado!")
            else:
                st.error(f"Error: {respuesta.json().get('detail')}")
        else:
            st.warning("Rellena todos los campos")

# --- AREA PRINCIPAL: VER USUARIOS Y TAREAS ---
st.subheader("Lista de Usuarios y Tareas")

# Pedimos los datos a la API (GET)
try:
    respuesta = requests.get(f"{API_URL}/usuarios/")
    usuarios = respuesta.json()
    
    if usuarios:
        # Convertimos a DataFrame para ver datos básicos
        df_usuarios = pd.DataFrame(usuarios)
        # Ocultamos la columna de tareas para la tabla simple (porque es una lista compleja)
        st.dataframe(df_usuarios[["id", "nombre", "email"]])

        # --- DETALLE INTERACTIVO ---
        st.write("---")
        st.subheader("🔍 Ver Tareas de un Usuario")
        
        # Selector de usuario
        opciones_usuarios = {u['nombre']: u['id'] for u in usuarios}
        nombre_seleccionado = st.selectbox("Selecciona un usuario:", list(opciones_usuarios.keys()))
        id_seleccionado = opciones_usuarios[nombre_seleccionado]

        # Buscamos las tareas de ese usuario específico en los datos que ya descargamos
        usuario_data = next(u for u in usuarios if u['id'] == id_seleccionado)
        
        if usuario_data['tareas']:
            st.write(f"**Tareas de {nombre_seleccionado}:**")
            for tarea in usuario_data['tareas']:
                st.info(f"📌 **{tarea['titulo']}**: {tarea['descripcion']}")
        else:
            st.warning(f"{nombre_seleccionado} no tiene tareas aún.")
            
        # --- AÑADIR TAREA A ESTE USUARIO ---
        st.write("### Añadir nueva tarea")
        with st.form("form_tarea"):
            titulo_tarea = st.text_input("Título de la tarea")
            desc_tarea = st.text_area("Descripción")
            submit_tarea = st.form_submit_button("Guardar Tarea")
            
            if submit_tarea:
                # Enviamos la tarea a la API vinculada al ID seleccionado
                endpoint = f"{API_URL}/usuarios/{id_seleccionado}/tareas/"
                res_tarea = requests.post(endpoint, json={"titulo": titulo_tarea, "descripcion": desc_tarea})
                if res_tarea.status_code == 200:
                    st.success("Tarea añadida. Recarga la página para verla.")
                else:
                    st.error("Error al guardar la tarea")

    else:
        st.info("No hay usuarios registrados. ¡Crea uno en la barra lateral!")

except requests.exceptions.ConnectionError:
    st.error("🚨 NO SE PUEDE CONECTAR A LA API. ¿Tienes corriendo 'uvicorn main:app'?")