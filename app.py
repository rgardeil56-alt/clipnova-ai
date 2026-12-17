import streamlit as st
import json
from datetime import datetime
st.set_page_config(page_title="ClipNova AI Studio",page_icon="🎬",layout="wide")
st.markdown("""<style>
.stApp{background:#10101b;color:#f5f3ff}
[data-testid="stHeader"]{background:transparent}
h1,h2,h3,p,label{color:#f5f3ff!important}
.stButton button,.stDownloadButton button{background:#7854df;color:white;border:0;border-radius:12px}
[data-testid="stSidebar"]{background:#19172a}
.stTextArea textarea{background:#211e33;color:white}
</style>""",unsafe_allow_html=True)
st.title("🎬 ClipNova AI Studio")
st.caption("SCRIPT → CINÉMA  •  Studio de création vidéo")
st.info("Mode préparation : le moteur de génération vidéo IA n’est pas encore connecté. Aucun MP4 ne sera généré dans cette version.")
if "projects" not in st.session_state: st.session_state.projects=[]
studio,library=st.tabs(["✦ Nouveau projet","Bibliothèque"])
with studio:
    story=st.text_area("Ton scénario",height=220,placeholder="Décris les personnages, leurs dialogues, les actions et les décors…")
    style=st.selectbox("Style visuel",["Fruits 3D cinématographiques","Animation 3D","Réaliste","Manga","Horreur"])
    a,b=st.columns(2)
    duration=a.selectbox("Durée (secondes)",[30,60,120],index=1)
    quality=b.selectbox("Résolution souhaitée",["720 × 1280","1080 × 1920"],index=1)
    voice=st.selectbox("Voix",["Dialogues entre personnages","Narrateur masculin","Narratrice féminine","Sans voix"])
    subtitles=st.checkbox("Sous-titres dynamiques",True)
    music=st.checkbox("Musique et bruitages",True)
    st.caption("Format vertical 9:16 • Paramètres destinés au futur moteur IA")
    if st.button("Préparer mon projet",use_container_width=True):
        if not story.strip(): st.warning("Écris d’abord ton scénario.")
        else:
            project=dict(script=story,style=style,duration_seconds=duration,resolution=quality,aspect_ratio="9:16",voice=voice,subtitles=subtitles,music=music,created=datetime.now().isoformat(),status="prepared")
            st.session_state.projects.append(project)
            st.success("Projet préparé. Génération vidéo en attente de connexion du moteur IA.")
    if st.session_state.projects:
        st.download_button("Télécharger les paramètres du dernier projet",json.dumps(st.session_state.projects[-1],ensure_ascii=False,indent=2),"clipnova-projet.json","application/json")
with library:
    st.caption("Les projets restent disponibles pendant cette session. Télécharge le JSON pour les conserver.")
    if not st.session_state.projects: st.write("Aucun projet pour le moment.")
    for i,project in enumerate(reversed(st.session_state.projects)):
        with st.expander(project["script"][:75]):
            st.write(project["script"])
            st.write(project["style"],str(project["duration_seconds"])+" s")
            st.download_button("Exporter le projet",json.dumps(project,ensure_ascii=False,indent=2),f"projet-{i}.json","application/json",key=f"export-{i}")
