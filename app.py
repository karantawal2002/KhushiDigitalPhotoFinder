import os, sys, sqlite3, threading, queue, hashlib, urllib.request, time, webbrowser, json
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk, ImageOps
import imagehash, numpy as np, cv2

APP_NAME='KHUSHI DIGITAL - AI Smart Photo Finder'
DATA=Path(os.getenv('LOCALAPPDATA',str(Path.home())))/'KhushiDigitalPhotoFinder'
DATA.mkdir(parents=True,exist_ok=True); MODELS=DATA/'models'; MODELS.mkdir(exist_ok=True)
DB=DATA/'photo_index.db'; Y=MODELS/'face_detection_yunet_2023mar.onnx'; S=MODELS/'face_recognition_sface_2021dec.onnx'
URLS={Y:'https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx',S:'https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx'}
EXT={'.jpg','.jpeg','.png','.bmp','.tif','.tiff','.webp','.gif','.heic','.dng','.nef','.cr2','.arw'}
SKIP={'windows','program files','program files (x86)','$recycle.bin','system volume information','recovery'}
def asset(n): return Path(getattr(sys,'_MEIPASS',Path(__file__).parent))/'assets'/n

class App:
 def __init__(self,r):
  self.r=r; r.title(APP_NAME); r.geometry('1240x820'); r.minsize(1000,680); r.configure(bg='#edf3fb')
  self.q=queue.Queue(); self.busy=False; self.pause_event=threading.Event(); self.pause_event.set(); self.stop_event=threading.Event(); self.photo=None; self.refs=[]; self.sample_ref=None; self.selected_roots=[]; self.search_hits=[]
  self.db=sqlite3.connect(DB,check_same_thread=False); self.lock=threading.Lock()
  with self.lock:
   self.db.execute('CREATE TABLE IF NOT EXISTS photos(path TEXT PRIMARY KEY,sha TEXT,phash TEXT,mtime REAL)')
   self.db.execute('CREATE TABLE IF NOT EXISTS faces(path TEXT,n INTEGER,vec BLOB,PRIMARY KEY(path,n))')
   self.db.execute('CREATE TABLE IF NOT EXISTS recent(id INTEGER PRIMARY KEY AUTOINCREMENT,when_text TEXT,kind TEXT,query TEXT,count INTEGER)'); self.db.commit()
  self.ui(); r.after(150,self.poll); self.load_recent()
 def ui(self):
  st=ttk.Style();
  try: st.theme_use('vista')
  except: pass
  st.configure('TButton',font=('Segoe UI',9),padding=6); st.configure('Treeview',rowheight=24,font=('Segoe UI',9))
  h=tk.Frame(self.r,bg='#123c83',padx=16,pady=9); h.pack(fill='x')
  try:
   x=Image.open(asset('khushi_digital_logo.png')); x.thumbnail((145,78)); self.logo=ImageTk.PhotoImage(x); tk.Label(h,image=self.logo,bg='#123c83').pack(side='left',padx=(0,14))
  except: self.logo=None
  tk.Label(h,text='KHUSHI DIGITAL',font=('Segoe UI',23,'bold'),fg='white',bg='#123c83').pack(anchor='w')
  tk.Label(h,text='AI + MANUAL PHOTO FINDER  |  Original photos from your own drives',font=('Segoe UI',10),fg='#dceaff',bg='#123c83').pack(anchor='w')
  top=tk.Frame(self.r,bg='white',padx=9,pady=9); top.pack(fill='x',padx=12,pady=(10,6))
  for t,f in [('Insert Sample Photo',self.choose),('Start Search',self.search),('AI Face Search',self.face),('Scan Selected Drives',self.scan_selected),('Add Folder',self.add_folder),('Scan All Drives',self.scan_all),('Pause',self.pause),('Resume',self.resume),('Stop',self.stop),('Reset',self.reset)]: ttk.Button(top,text=t,command=f).pack(side='left',padx=2)
  body=tk.Frame(self.r,bg='#edf3fb'); body.pack(fill='both',expand=True,padx=12,pady=6)
  left=tk.Frame(body,bg='white',width=290,padx=10,pady=10); left.pack(side='left',fill='y'); left.pack_propagate(False)
  tk.Label(left,text='SAMPLE PHOTO',font=('Segoe UI',10,'bold'),bg='white',fg='#123c83').pack(anchor='w')
  self.sample_box=tk.Label(left,text='No sample photo selected',bg='#f3f6fb',fg='#66758a',height=9,width=31); self.sample_box.pack(fill='x',pady=7)
  self.sel=tk.StringVar(value='No reference photo selected'); tk.Label(left,textvariable=self.sel,bg='white',fg='#334a68',wraplength=260,justify='left').pack(fill='x',pady=3)
  ttk.Separator(left).pack(fill='x',pady=9)
  tk.Label(left,text='DRIVES & FOLDERS',font=('Segoe UI',10,'bold'),bg='white',fg='#123c83').pack(anchor='w')
  self.drive_list=tk.Listbox(left,selectmode='extended',height=8,font=('Segoe UI',9),activestyle='dotbox'); self.drive_list.pack(fill='x',pady=6)
  for d in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
   p=Path(f'{d}:\\')
   if p.exists(): self.drive_list.insert('end',str(p))
  ttk.Button(left,text='Select All Drives',command=lambda:self.drive_list.selection_set(0,'end')).pack(fill='x',pady=2)
  ttk.Button(left,text='Clear Drive Selection',command=lambda:self.drive_list.selection_clear(0,'end')).pack(fill='x',pady=2)
  ttk.Separator(left).pack(fill='x',pady=9)
  tk.Label(left,text='MANUAL FILE NAME SEARCH',font=('Segoe UI',9,'bold'),bg='white',fg='#123c83').pack(anchor='w')
  self.manual_var=tk.StringVar(); ttk.Entry(left,textvariable=self.manual_var).pack(fill='x',pady=4)
  ttk.Button(left,text='Find File Name in Index',command=self.manual_search).pack(fill='x')
  ttk.Separator(left).pack(fill='x',pady=9)
  tk.Label(left,text='RECENT SEARCHES',font=('Segoe UI',9,'bold'),bg='white',fg='#123c83').pack(anchor='w')
  self.recent=tk.Listbox(left,height=6,font=('Segoe UI',8)); self.recent.pack(fill='both',expand=True,pady=4)
  right=tk.Frame(body,bg='white',padx=10,pady=10); right.pack(side='left',fill='both',expand=True,padx=(8,0))
  self.status=tk.StringVar(value='Ready. Select drives/folders, insert a sample photo, then start search.')
  tk.Label(right,textvariable=self.status,bg='white',fg='#263b57',anchor='w').pack(fill='x')
  self.pb=ttk.Progressbar(right,mode='determinate',maximum=100); self.pb.pack(fill='x',pady=6)
  cols=('score','name','path','type'); self.table=ttk.Treeview(right,columns=cols,show='tree headings',selectmode='browse')
  self.table.heading('#0',text='Original Preview'); self.table.column('#0',width=150,stretch=False)
  for c,t,w in [('score','Match',75),('name','Original File Name',210),('path','Original Folder Path',450),('type','Match Type',150)]: self.table.heading(c,text=t); self.table.column(c,width=w,anchor='w')
  vs=ttk.Scrollbar(right,orient='vertical',command=self.table.yview); hs=ttk.Scrollbar(right,orient='horizontal',command=self.table.xview); self.table.configure(yscrollcommand=vs.set,xscrollcommand=hs.set)
  self.table.pack(fill='both',expand=True); vs.place(in_=self.table,relx=1,rely=0,relheight=1,anchor='ne'); hs.pack(fill='x')
  actions=tk.Frame(right,bg='white'); actions.pack(fill='x',pady=7)
  for t,f in [('Open Original Photo',self.open_photo),('Open Original Folder',self.open_folder),('Copy File Path',self.copy_path),('Create Google Drive Link',self.drive_link)]: ttk.Button(actions,text=t,command=f).pack(side='left',padx=3)
  tk.Label(self.r,text='Only real files found on selected local drives are shown. No sample, demo or generated photos are inserted.',bg='#edf3fb',fg='#52657a').pack(fill='x',padx=15,pady=(0,8))
 def choose(self):
  p=filedialog.askopenfilename(filetypes=[('Image files','*.jpg *.jpeg *.png *.bmp *.tif *.tiff *.webp *.gif *.heic *.dng *.nef *.cr2 *.arw')])
  if p:
   self.photo=p; self.sel.set('Selected: '+p)
   try:
    im=Image.open(p); im=ImageOps.exif_transpose(im); im.thumbnail((245,170)); self.sample_ref=ImageTk.PhotoImage(im.copy()); self.sample_box.configure(image=self.sample_ref,text='',height=175)
   except Exception as e: self.sample_box.configure(image='',text='Preview unavailable for this format'); self.sample_ref=None
   self.status.set('Original sample selected. Choose Start Search or AI Face Search.')
 def reset(self):
  if self.busy: self.stop()
  self.photo=None; self.sel.set('No reference photo selected'); self.sample_box.configure(image='',text='No sample photo selected'); self.sample_ref=None
  for x in self.table.get_children(): self.table.delete(x)
  self.refs=[]; self.search_hits=[]; self.pb['value']=0; self.status.set('Reset complete. Existing indexed photos are preserved.')
 def job(self,fn):
  if self.busy: messagebox.showinfo('KHUSHI DIGITAL','A task is already running.'); return
  self.busy=True; self.stop_event.clear(); self.pause_event.set(); self.pb['value']=0; threading.Thread(target=fn,daemon=True).start()
 def roots_from_list(self): return [Path(self.drive_list.get(i)) for i in self.drive_list.curselection()]
 def scan_selected(self):
  roots=self.roots_from_list()
  if not roots: messagebox.showinfo(APP_NAME,'Select one or more drives, or use Add Folder.'); return
  self.job(lambda:self.index(roots))
 def scan_all(self):
  roots=[Path(f'{d}:\\') for d in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' if Path(f'{d}:\\').exists()]
  self.job(lambda:self.index(roots))
 def add_folder(self):
  p=filedialog.askdirectory()
  if p:
   self.selected_roots.append(Path(p)); self.status.set('Added custom folder: '+p+' (use Scan Selected Drives after selecting a drive, or Start Scan Folder).')
   self.job(lambda:self.index([Path(p)]))
 def pause(self):
  if self.busy: self.pause_event.clear(); self.status.set('Paused. Press Resume to continue.')
 def resume(self):
  if self.busy: self.pause_event.set(); self.status.set('Resuming…')
 def stop(self):
  self.stop_event.set(); self.pause_event.set(); self.status.set('Stopping after current file…')
 def models(self):
  for p,u in URLS.items():
   if not p.exists(): self.q.put(('status','Downloading AI face models for first use…')); urllib.request.urlretrieve(u,p)
  return cv2.FaceDetectorYN_create(str(Y),'',(320,320),.55,.3,5000),cv2.FaceRecognizerSF_create(str(S),'')
 def vectors(self,p,d,r):
  # Load through Pillow so EXIF orientation and non-ASCII Windows paths work.
  try:
   with Image.open(p) as pil:
    pil=ImageOps.exif_transpose(pil).convert('RGB')
    rgb=np.asarray(pil)
   img=cv2.cvtColor(rgb,cv2.COLOR_RGB2BGR)
  except Exception:
   return []
  if img is None or img.size==0:return []
  out=[]
  # Retry at progressively larger sizes: small faces in album scans can be missed
  # when the detector sees the original low-resolution image.
  for scale in (1.0,1.5,2.0):
   work=cv2.resize(img,None,fx=scale,fy=scale,interpolation=cv2.INTER_CUBIC) if scale!=1.0 else img
   h,w=work.shape[:2]
   try:
    d.setInputSize((w,h)); _,faces=d.detect(work)
   except Exception:
    continue
   if faces is not None:
    for f in faces:
     try:
      v=r.feature(r.alignCrop(work,f)).astype(np.float32).flatten()
      if v.size:out.append(v)
     except Exception:pass
    if out:break
  return out
 def sha(self,p):
  z=hashlib.sha256()
  with open(p,'rb') as f:
   for b in iter(lambda:f.read(1048576),b''): z.update(b)
  return z.hexdigest()
 def index(self,roots,announce=True):
  n=skip=0
  try: d,r=self.models()
  except Exception as e:
   d=r=None; self.q.put(('status',f'AI model download unavailable; continuing normal photo indexing. Details: {e}'))
  for root in roots:
   if self.stop_event.is_set(): break
   self.q.put(('status',f'Scanning {root}'))
   for cur,dirs,files in os.walk(root):
    if self.stop_event.is_set(): break
    dirs[:]=[x for x in dirs if x.lower() not in SKIP and not x.startswith('.')]
    for fn in files:
     while not self.pause_event.wait(.2):
      if self.stop_event.is_set(): break
     if self.stop_event.is_set(): break
     p=Path(cur)/fn
     if p.suffix.lower() not in EXT: continue
     try:
      mt=p.stat().st_mtime
      with self.lock: old=self.db.execute('SELECT mtime FROM photos WHERE path=?',(str(p),)).fetchone()
      if old and old[0]==mt: continue
      with Image.open(p) as im: ph=str(imagehash.phash(ImageOps.exif_transpose(im).convert('RGB')))
      sha=self.sha(p); vecs=self.vectors(p,d,r) if d is not None and r is not None else []
      with self.lock:
       self.db.execute('INSERT OR REPLACE INTO photos VALUES(?,?,?,?)',(str(p),sha,ph,mt)); self.db.execute('DELETE FROM faces WHERE path=?',(str(p),))
       for i,v in enumerate(vecs): self.db.execute('INSERT INTO faces VALUES(?,?,?)',(str(p),i,v.tobytes()))
       self.db.commit()
      n+=1
      if n%10==0:self.q.put(('status',f'Indexed {n:,} new/updated photos…'))
     except Exception: skip+=1
  if announce:self.q.put(('done',f"Scan {'stopped' if self.stop_event.is_set() else 'finished'}: {n:,} new/updated photos indexed; {skip:,} unsupported/locked files skipped."))
 def search(self):
  if not self.photo: self.choose()
  if not self.photo:return
  roots=self.roots_from_list()
  if roots:self.job(lambda:self.index_then_visual(roots,self.photo))
  else:self.job(lambda:self.visual(self.photo))
 def index_then_visual(self,roots,p):
  self.index(roots,announce=False)
  if not self.stop_event.is_set(): self.visual(p)
  else:self.q.put(('done','Search stopped.'))
 def visual(self,p):
  try:
   with Image.open(p) as im:q=imagehash.phash(ImageOps.exif_transpose(im).convert('RGB'))
   sha=self.sha(p); hits=[]
   with self.lock: rows=self.db.execute('SELECT path,sha,phash FROM photos').fetchall()
   for path,s,ph in rows:
    if os.path.normcase(path)==os.path.normcase(p):continue
    score=100 if s==sha else max(0,100-int((q-imagehash.hex_to_hash(ph))*100/64))
    if score>=58:hits.append((score,path,'Exact' if s==sha else 'Similar'))
   hits.sort(reverse=True); self.q.put(('results',hits[:1000],f'Found {len(hits)} possible visual matches.'))
  except Exception as e:self.q.put(('done',f'Search failed: {e}'))
 def face(self):
  if not self.photo:self.choose()
  if self.photo:self.job(lambda:self.facework(self.photo))
 def facework(self,p):
  try:
   d,r=self.models(); qs=self.vectors(p,d,r)
   if not qs:self.q.put(('done','Face not detected. Try a front-facing, well-lit original JPG/PNG; avoid tiny face crops or blurred photos. Face detection now retries at multiple sizes.')); return
   with self.lock: rows=self.db.execute('SELECT path,vec FROM faces').fetchall()
   best={}
   for path,blob in rows:
    v=np.frombuffer(blob,dtype=np.float32); score=max(float(np.dot(q,v)/(np.linalg.norm(q)*np.linalg.norm(v)+1e-9)) for q in qs)
    if score>=.36:best[path]=score
   hits=sorted([(int(v*100),p,'Possible same person') for p,v in best.items()],reverse=True)
   self.q.put(('results',hits[:1000],f'AI Face Search: {len(hits)} possible matches. Similarity is approximate, not identity verification.'))
  except Exception as e:self.q.put(('done',f'Face search failed: {e}'))
 def manual_search(self):
  q=self.manual_var.get().strip().lower()
  if not q:return
  with self.lock: rows=self.db.execute('SELECT path FROM photos WHERE lower(path) LIKE ?',(f'%{q}%',)).fetchall()
  hits=[(100,p,'File name/path match') for (p,) in rows]; self.show_results(hits,f'Manual search: {len(hits)} indexed file(s) matched.')
  self.save_recent('Manual',q,len(hits))
 def show_results(self,hits,msg):
  for x in self.table.get_children():self.table.delete(x)
  self.refs=[]; self.search_hits=[]
  for score,p,label in hits:
   if not Path(p).is_file():continue
   try:
    with Image.open(p) as im:
     im=ImageOps.exif_transpose(im); im.thumbnail((125,78)); thumb=ImageTk.PhotoImage(im.copy())
    self.refs.append(thumb); iid=self.table.insert('', 'end', image=thumb, text='', values=(f'{score}%',Path(p).name,str(Path(p).parent),label))
    # Treeview text column cannot display a PIL thumbnail reliably; keep original path and use the dedicated preview window.
    self.search_hits.append((score,p,label))
   except Exception: continue
  self.status.set(msg+' Select a row and use Open Original Photo for the actual file.')
  if hits:self.save_recent('Photo search',self.photo or '',len(self.search_hits))
 def selected_path(self):
  s=self.table.selection()
  if not s:return None
  vals=self.table.item(s[0],'values'); p=Path(vals[2])/vals[1]
  return str(p) if p.is_file() else None
 def open_photo(self):
  p=self.selected_path()
  if p:os.startfile(p)
  else:messagebox.showinfo(APP_NAME,'Select a result row first.')
 def open_folder(self):
  p=self.selected_path()
  if p:os.startfile(str(Path(p).parent))
  else:messagebox.showinfo(APP_NAME,'Select a result row first.')
 def copy_path(self):
  p=self.selected_path()
  if p:self.r.clipboard_clear();self.r.clipboard_append(p);self.status.set('Original file path copied.')
  else:messagebox.showinfo(APP_NAME,'Select a result row first.')
 def drive_link(self):
  p=self.selected_path()
  if not p:messagebox.showinfo(APP_NAME,'Select an original photo row first.');return
  creds=filedialog.askopenfilename(title='Select Google OAuth client_secret.json',filetypes=[('JSON credentials','*.json')])
  if not creds:return
  self.job(lambda:self.upload_drive(p,creds))
 def upload_drive(self,p,creds):
  try:
   from google.oauth2.credentials import Credentials
   from google_auth_oauthlib.flow import InstalledAppFlow
   from google.auth.transport.requests import Request
   from googleapiclient.discovery import build
   from googleapiclient.http import MediaFileUpload
   token=DATA/'google_token.json'; scopes=['https://www.googleapis.com/auth/drive.file']; c=None
   if token.exists():c=Credentials.from_authorized_user_file(str(token),scopes)
   if not c or not c.valid:
    if c and c.expired and c.refresh_token:c.refresh(Request())
    else:c=InstalledAppFlow.from_client_secrets_file(creds,scopes).run_local_server(port=0)
    token.write_text(c.to_json(),encoding='utf-8')
   service=build('drive','v3',credentials=c)
   meta={'name':Path(p).name}; media=MediaFileUpload(p,resumable=True)
   f=service.files().create(body=meta,media_body=media,fields='id,name,webViewLink').execute()
   service.permissions().create(fileId=f['id'],body={'type':'anyone','role':'reader'}).execute()
   link=service.files().get(fileId=f['id'],fields='webViewLink').execute().get('webViewLink','')
   self.q.put(('drive_link',link))
  except Exception as e:self.q.put(('done',f'Google Drive upload failed: {e}'))
 def save_recent(self,kind,query,count):
  try:
   with self.lock:self.db.execute('INSERT INTO recent(when_text,kind,query,count) VALUES(?,?,?,?)',(time.strftime('%Y-%m-%d %H:%M'),kind,str(query)[:500],count));self.db.commit()
   self.q.put(('recent',None))
  except:pass
 def load_recent(self):
  self.recent.delete(0,'end')
  with self.lock: rows=self.db.execute('SELECT when_text,kind,query,count FROM recent ORDER BY id DESC LIMIT 12').fetchall()
  for t,k,q,n in rows:self.recent.insert('end',f'{t} | {k} | {n} found')
 def poll(self):
  try:
   while True:
    e=self.q.get_nowait()
    if e[0]=='status':self.status.set(e[1])
    elif e[0]=='done':self.status.set(e[1]);self.pb.stop();self.busy=False;self.pause_event.set()
    elif e[0]=='results':self.show_results(e[1],e[2]);self.pb.stop();self.busy=False;self.pause_event.set()
    elif e[0]=='recent':self.load_recent()
    elif e[0]=='drive_link':
     link=e[1];self.r.clipboard_clear();self.r.clipboard_append(link);self.status.set('Google Drive upload complete. Share link copied to clipboard: '+link);messagebox.showinfo('Google Drive Link','Upload complete. Link copied to clipboard.\n\n'+link)
  except queue.Empty:pass
  self.r.after(150,self.poll)

if __name__=='__main__':
 root=tk.Tk();App(root);root.mainloop()
