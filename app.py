import streamlit as st
from google import genai
import edge_tts
import asyncio
import uuid
import os

# Configuración del nombre e ícono de tu App
st.set_page_config(page_title="Wil Idiomas - Tu Tutor con Voz", page_icon="🌍", layout="centered")

st.title("👩‍🏫 Wil Idiomas: Tu Profesora con Voz")
st.caption("Practica idiomas chateando, recibe correcciones amables y escucha la pronunciación real.")

# Obtener la clave de forma segura desde Streamlit Secrets o desde la barra lateral
api_key = st.secrets.get("GEMINI_API_KEY", "")
if not api_key:
    with st.sidebar:
        st.header("⚙️ Configuración")
        api_key = st.text_input("Pega tu API Key de Gemini:", type="password")

# Selectores de idioma y nivel
col1, col2 = st.columns(2)
with col1:
    idioma = st.selectbox("Idioma a practicar:", ["Inglés", "Portugués", "Francés", "Italiano", "Quechua"])
with col2:
    nivel = st.selectbox("Tu nivel:", ["Principiante", "Intermedio", "Avanzado"])

VOCES_FEMENINAS = {
    "Inglés": "en-US-JennyNeural",
    "Portugués": "pt-BR-FranciscaNeural",
    "Francés": "fr-FR-DeniseNeural",
    "Italiano": "it-IT-ElsaNeural",
    "Quechua": "es-PE-CamilaNeural"
}

async def generar_audio(texto, idioma_sel):
    voz = VOCES_FEMENINAS.get(idioma_sel, "en-US-JennyNeural")
    archivo = f"voz_{uuid.uuid4().hex[:6]}.mp3"
    comunicador = edge_tts.Communicate(texto, voz)
    await comunicador.save(archivo)
    with open(archivo, "rb") as f:
        datos_audio = f.read()
    os.remove(archivo)
    return datos_audio

# Memoria del chat
if "mensajes" not in st.session_state:
    st.session_state.mensajes = []

# Mostrar historial en pantalla
for msg in st.session_state.mensajes:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if "audio" in msg:
            st.audio(msg["audio"], format="audio/mp3")

# Caja de mensaje abajo
if prompt := st.chat_input("Escribe tu mensaje aquí (en el idioma o en español)..."):
    if not api_key:
        st.warning("⚠️ Falta configurar tu API Key de Gemini para empezar.")
        st.stop()

    st.session_state.mensajes.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Pensando y preparando voz..."):
            try:
                client = genai.Client(api_key=api_key)
                instruccion = f"""
                Eres una profesora de {idioma} muy amable, paciente y motivadora para un estudiante de nivel {nivel}.
                Reglas:
                1. Si el estudiante escribió en {idioma} y tuvo algún error, corrígelo suavemente en español (máximo 2 líneas).
                2. Luego responde a su mensaje en {idioma} de forma natural y hazle una pregunta sencilla para continuar charlando.
                3. Si te habla en español, resuelve su duda en español y anímalo a intentarlo en {idioma} con un ejemplo fácil.
                4. No uses emojis ni asteriscos porque tu respuesta se leerá en voz alta.
                """
                historial_texto = instruccion + "\n\n"
                for m in st.session_state.mensajes[-6:]:
                    rol = "Estudiante" if m["role"] == "user" else "Profesora"
                    historial_texto += f"{rol}: {m['content']}\n"
                historial_texto += "Profesora:"

                respuesta = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=historial_texto
                )
                texto_resp = respuesta.text
                audio_bytes = asyncio.run(generar_audio(texto_resp, idioma))

                st.markdown(texto_resp)
                st.audio(audio_bytes, format="audio/mp3", autoplay=True)

                st.session_state.mensajes.append({
                    "role": "assistant",
                    "content": texto_resp,
                    "audio": audio_bytes
                })
            except Exception as e:
                st.error(f"Detalle técnico: {e}")
