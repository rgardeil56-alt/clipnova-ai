import os,tempfile,subprocess,re,shutil
from urllib.parse import urlparse, parse_qs
import streamlit as st
from faster_whisper import WhisperModel
st.set_page_config(page_title='ClipNova AI',page_icon='✂️',layout='wide')
st.title('ClipNova AI')
st.caption('Transformez vos vidéos en clips verticaux de 60 secondes.')
@st.cache_resource
def model(): return WhisperModel('base',device='cpu',compute_type='int8')
def run(*args):
 result = subprocess.run(args, capture_output=True, text=True)
 if result.returncode:
  raise RuntimeError(result.stderr.strip()[-2500:] or 'Erreur de traitement.')

def youtube_url(value):
 u=urlparse(value.strip())
 if u.scheme != 'https': raise ValueError('Utilisez un lien HTTPS YouTube.')
 if u.hostname == 'youtu.be': vid=u.path.strip('/')
 elif u.hostname in ('youtube.com','www.youtube.com','m.youtube.com'):
  vid=parse_qs(u.query).get('v',[''])[0] if u.path=='/watch' else (u.path.split('/')[2] if u.path.startswith(('/shorts/','/live/')) and len(u.path.split('/'))>2 else '')
 else: vid=''
 if not re.fullmatch(r'[A-Za-z0-9_-]{11}',vid): raise ValueError('Lien YouTube non reconnu.')
 return 'https://www.youtube.com/watch?v='+vid

def stamp(t):
 m,s=divmod(int(t*1000),60000); h,m=divmod(m,60); s,ms=divmod(s,1000); return f'{h:02}:{m:02}:{s:02},{ms:03}'
url=st.text_input('Lien YouTube (vidéo autorisée)')
upload=st.file_uploader('Ou importez votre vidéo originale',type=['mp4','mov','webm'],max_upload_size=1024)
allowed=st.checkbox('Je possède les droits nécessaires pour traiter et republier cette vidéo.')
if st.button('Générer les 10 shorts',type='primary',disabled=not allowed):
 if not url and not upload: st.error('Ajoutez une vidéo.'); st.stop()
 try:
  with tempfile.TemporaryDirectory() as d:
   src=d+'/source.mp4'
   with st.spinner('Importation et transcription…'):
    if upload:
     upload.seek(0)
     with open(src,'wb') as f: shutil.copyfileobj(upload,f,1024*1024)
    else:
     clean=youtube_url(url)
     try:
      run('yt-dlp','--js-runtimes','node','--no-playlist','--max-filesize','1G','--socket-timeout','30','--retries','2','-f','bv*[height<=720]+ba/b[height<=720]','--merge-output-format','mp4','-o',src,clean)
     except RuntimeError as e:
      raise RuntimeError('Import YouTube impossible. Si YouTube refuse le serveur, importez le fichier original autorisé. Détail : '+str(e)) from e
     if not os.path.isfile(src): raise ValueError('Aucune vidéo récupérée (limite de taille ou format indisponible).')
    duration=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',src]))
    if duration<600: raise ValueError('Une vidéo de 10 minutes minimum est nécessaire pour dix clips distincts de 60 secondes.')
    if duration>3600: raise ValueError('Cette version accepte les vidéos de 60 minutes maximum.')
    segs,_=model().transcribe(src,vad_filter=True); segs=list(segs)
   candidates=[]
   for start in range(0,int(duration)-59,15):
    ss=[s for s in segs if s.start<start+60 and s.end>start]; txt=' '.join(s.text.strip() for s in ss); score=len(txt.split())+8*sum(txt.count(x) for x in ['?','!'])+10*len(re.findall(r'\b(?:pourquoi|comment|secret|incroyable|important|erreur|why|how|never)\b',txt.lower())); candidates.append((score,start,ss,txt))
   chosen=[]
   for c in sorted(candidates,key=lambda x:x[0],reverse=True):
    if all(abs(c[1]-p[1])>=60 for p in chosen): chosen.append(c)
    if len(chosen)==10: break
   if len(chosen)<10:
    chosen=[next(c for c in candidates if c[1]==s) for s in range(0,600,60)]
   results=[]; progress=st.progress(0)
   for i,(_,start,ss,txt) in enumerate(chosen):
    sub=d+'/captions.srt'; out=d+f'/clip{i}.mp4'
    with open(sub,'w') as f:
     for j,s in enumerate(ss): f.write(f'{j+1}\n{stamp(max(0,s.start-start))} --> {stamp(min(60,s.end-start))}\n{s.text.strip()}\n\n')
    vf=f"scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,setsar=1,subtitles={sub}:force_style='FontSize=18,Alignment=2,MarginV=90,Outline=2'"
    run('ffmpeg','-y','-ss',str(start),'-i',src,'-t','60','-vf',vf,'-c:v','libx264','-preset','veryfast','-crf','27','-threads','2','-c:a','aac','-movflags','+faststart',out)
    results.append((start,txt,open(out,'rb').read())); progress.progress((i+1)/10)
   st.session_state.results=results
 except Exception as e: st.error(f'Traitement impossible : {e}')
for i,(start,txt,data) in enumerate(st.session_state.get('results',[])):
 with st.container(border=True):
  st.subheader(f'Clip {i+1} · {start//60:02}:{start%60:02}')
  a,b=st.columns([1,2]); a.video(data); b.write('Titre suggéré : '+(' '.join(txt.split()[:9]) or 'Moment fort')); b.write('Description : '+txt[:180]+' #shorts #tiktok'); b.download_button('Télécharger MP4',data,f'clip-{i+1}.mp4',key=f'd{i}')
