import os,tempfile,subprocess,re
import streamlit as st
from faster_whisper import WhisperModel
st.set_page_config(page_title='ClipNova AI',page_icon='✂️',layout='wide')
st.title('ClipNova AI')
st.caption('Transformez vos vidéos en clips verticaux de 60 secondes.')
@st.cache_resource
def model(): return WhisperModel('base',device='cpu',compute_type='int8')
def run(*args): subprocess.run(args,check=True,capture_output=True)
def stamp(t):
 m,s=divmod(int(t*1000),60000); h,m=divmod(m,60); s,ms=divmod(s,1000); return f'{h:02}:{m:02}:{s:02},{ms:03}'
url=st.text_input('Lien YouTube (vidéo autorisée)')
upload=st.file_uploader('Ou importez votre vidéo originale',type=['mp4','mov','webm'])
allowed=st.checkbox('Je possède les droits nécessaires pour traiter et republier cette vidéo.')
if st.button('Générer les 10 shorts',type='primary',disabled=not allowed):
 if not url and not upload: st.error('Ajoutez une vidéo.'); st.stop()
 try:
  with tempfile.TemporaryDirectory() as d:
   src=d+'/source.mp4'
   with st.spinner('Importation et transcription…'):
    if upload: open(src,'wb').write(upload.getvalue())
    else:
     if not re.match(r'^https://(?:www\.|m\.)?(?:youtube\.com/watch\?|youtu\.be/)',url): raise ValueError('Lien YouTube non reconnu.')
     run('yt-dlp','--no-playlist','--max-filesize','200M','-f','bv*[height<=720]+ba/b[height<=720]','--merge-output-format','mp4','-o',src,url)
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
    run('ffmpeg','-y','-ss',str(start),'-i',src,'-t','60','-vf',vf,'-c:v','libx264','-preset','ultrafast','-crf','25','-c:a','aac','-movflags','+faststart',out)
    results.append((start,txt,open(out,'rb').read())); progress.progress((i+1)/10)
   st.session_state.results=results
 except Exception as e: st.error(f'Traitement impossible : {e}')
for i,(start,txt,data) in enumerate(st.session_state.get('results',[])):
 with st.container(border=True):
  st.subheader(f'Clip {i+1} · {start//60:02}:{start%60:02}')
  a,b=st.columns([1,2]); a.video(data); b.write('Titre suggéré : '+(' '.join(txt.split()[:9]) or 'Moment fort')); b.write('Description : '+txt[:180]+' #shorts #tiktok'); b.download_button('Télécharger MP4',data,f'clip-{i+1}.mp4',key=f'd{i}')
