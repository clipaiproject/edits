import tempfile
from pathlib import Path

import streamlit as st
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

import gerar_edit

st.title("Gerador de edits")

# Sem palavra-passe, qualquer pessoa com o link podia publicar no teu canal
if "PASSWORD" not in st.secrets:
    st.error("Define PASSWORD nos Secrets da app.")
    st.stop()
if st.text_input("Palavra-passe", type="password") != st.secrets["PASSWORD"]:
    st.stop()

clips = st.file_uploader("Clips", type=["mp4", "mov", "mkv", "webm"], accept_multiple_files=True)
musica = st.file_uploader("Música", type=["mp3"])
duracao = st.slider("Duração (segundos)", 10, 60, 20)
batidas = st.slider("Batidas por corte", 1, 4, 2)

if st.button("Gerar edit", disabled=not (clips and musica)):
    pasta = Path(tempfile.mkdtemp())
    (pasta / "clips").mkdir()
    for i, c in enumerate(clips):
        (pasta / "clips" / f"{i}{Path(c.name).suffix.lower()}").write_bytes(c.getvalue())
    (pasta / "musica.mp3").write_bytes(musica.getvalue())
    gerar_edit.PASTA_CLIPS = pasta / "clips"
    gerar_edit.MUSICA = str(pasta / "musica.mp3")
    gerar_edit.SAIDA = str(pasta / "edit.mp4")
    gerar_edit.DURACAO = duracao
    gerar_edit.BATIDAS_POR_CORTE = batidas
    with st.spinner("A editar..."):
        gerar_edit.main()
    st.session_state.video = gerar_edit.SAIDA

if "video" in st.session_state:
    video = st.session_state.video
    st.video(video)
    st.download_button("Descarregar (para o TikTok)", Path(video).read_bytes(), "edit.mp4")

    titulo = st.text_input("Título", "Anime edit #shorts", max_chars=100)
    privacidade = st.selectbox("Visibilidade", ["private", "unlisted", "public"])
    if st.button("Enviar para o YouTube"):
        cred = Credentials(
            None,
            refresh_token=st.secrets["REFRESH_TOKEN"],
            client_id=st.secrets["CLIENT_ID"],
            client_secret=st.secrets["CLIENT_SECRET"],
            token_uri="https://oauth2.googleapis.com/token",
        )
        yt = build("youtube", "v3", credentials=cred)
        r = yt.videos().insert(
            part="snippet,status",
            body={"snippet": {"title": titulo, "categoryId": "1"},
                  "status": {"privacyStatus": privacidade, "selfDeclaredMadeForKids": False}},
            media_body=MediaFileUpload(video, mimetype="video/mp4", resumable=True),
        ).execute()
        st.success(f"Enviado: https://youtu.be/{r['id']}")
