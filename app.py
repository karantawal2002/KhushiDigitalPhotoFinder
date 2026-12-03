import os,sys,sqlite3,threading,queue,hashlib,urllib.request
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from PIL import Image,ImageTk,ImageOps
import imagehash,numpy as np,cv2

DATA=Path(os.getenv("LOCALAPPDATA",str(Path.home())))/"KhushiDigitalPhotoFinder"
DATA.mkdir(parents=True,exist_ok=True); MODELS=DATA/"models"; MODELS.mkdir(exist_ok=True)
DB=DATA/"photo_index.db"; Y=MODELS/"face_detection_yunet_2023mar.onnx"; S=MODELS/"face_recognition_sface_2021dec.onnx"
URLS={Y:"https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx",S:"https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx"}
EXT={".jpg",".jpeg",".png",".bmp",".tif",".tiff",".webp",".gif"}
SKIP={"windows","program files","program files (x86)","$recycle.bin","system volume information"}
def asset(n): return Path(getattr(sys,"_MEIPASS",Path(__file__).parent))/"assets"/n

class App:
 def __init__(self,r):
  self.r=r;r.title("KHUSHI DIGITAL - Smart Photo Finder");r.geometry("1120x740");r.minsize(900,600);r.configure(bg="#edf3fb")
  self.q=queue.Queue();self.busy=False;self.photo=None;self.refs=[]
  self.db=sqlite3.connect(DB,check_same_thread=False)
  self.db.execute("CREATE TABLE IF NOT EXISTS photos(path TEXT PRIMARY KEY,sha TEXT,phash TEXT,mtime REAL)")
  self.db.execute("CREATE TABLE IF NOT EXISTS faces(path TEXT,n INTEGER,vec BLOB,PRIMARY KEY(path,n))");self.db.commit()
  self.ui();r.after(150,self.poll)
 def ui(self):
  st=ttk.Style()
  try:st.theme_use("vista")
  except:pass
  st.configure("TButton",font=("Segoe UI",10),padding=7)
  h=tk.Frame(self.r,bg="#123c83",padx=14,pady=9);h.pack(fill="x")
  try:
   x=Image.open(asset("khushi_digital_logo.png"));x.thumbnail((145,88));self.logo=ImageTk.PhotoImage(x);tk.Label(h,image=self.logo,bg="#123c83").pack(side="left",padx=(0,15))
  except:self.logo=None
  tk.Label(h,text="KHUSHI DIGITAL",font=("Segoe UI",24,"bold"),fg="white",bg="#123c83").pack(anchor="w")
  tk.Label(h,text="SMART PHOTO FINDER  |  Find photos anywhere on your PC",font=("Segoe UI",11),fg="#dceaff",bg="#123c83").pack(anchor="w")
  b=tk.Frame(self.r,bg="white",padx=8,pady=10);b.pack(fill="x",padx=14,pady=12)
  for t,f in [("Choose Photo",self.choose),("Start Search",self.search),("AI Face Search",self.face),("Scan All Drives",self.drives),("Scan Folder",self.folder),("Exact Duplicates",self.dupes),("Reset",self.reset)]:
   ttk.Button(b,text=t,command=f).pack(side="left",padx=3)
  self.sel=tk.StringVar(value="No reference photo selected");tk.Label(self.r,textvariable=self.sel,bg="#edf3fb",fg="#173a70",anchor="w").pack(fill="x",padx=18)
  self.status=tk.StringVar(value="Ready. Choose a photo or scan drives to build your photo library.")
  tk.Label(self.r,textvariable=self.status,bg="#edf3fb",fg="#263b57",anchor="w").pack(fill="x",padx=18,pady=7)
  self.pb=ttk.Progressbar(self.r,mode="indeterminate");self.pb.pack(fill="x",padx=16)
  area=tk.Frame(self.r,bg="white");area.pack(fill="both",expand=True,padx=14,pady=12)
  self.cv=tk.Canvas(area,bg="white",highlightthickness=0);sb=ttk.Scrollbar(area,command=self.cv.yview)
  self.gallery=tk.Frame(self.cv,bg="white");self.gallery.bind("<Configure>",lambda e:self.cv.configure(scrollregion=self.cv.bbox("all")))
  self.cv.create_window((0,0),window=self.gallery,anchor="nw");self.cv.configure(yscrollcommand=sb.set)
  self.cv.pack(side="left",fill="both",expand=True);sb.pack(side="right",fill="y")
  tk.Label(self.r,text="Photos stay on this PC. Face search returns possible matches, not guaranteed identity.",bg="#edf3fb",fg="#52657a").pack(fill="x",padx=16,pady=(0,8))
 def choose(self):
  p=filedialog.askopenfilename(filetypes=[("Images","*.jpg *.jpeg *.png *.bmp *.tif *.tiff *.webp *.gif")])
  if p:self.photo=p;self.sel.set("Selected: "+p);self.status.set("Photo selected. Press Start Search or AI Face Search.")
 def reset(self):
  self.photo=None;self.sel.set("No reference photo selected")
  for w in self.gallery.winfo_children():w.destroy()
  self.refs=[];self.pb.stop();self.status.set("Reset complete. Choose a photo or scan drives.")
 def job(self,fn):
  if self.busy:messagebox.showinfo("KHUSHI DIGITAL","A task is already running. Please wait.");return
  self.busy=True;self.pb.start(10);threading.Thread(target=fn,daemon=True).start()
 def drives(self):
  roots=[Path(f"{d}:\\") for d in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if Path(f"{d}:\\").exists()]
  self.job(lambda:self.index(roots))
 def folder(self):
  p=filedialog.askdirectory()
  if p:self.job(lambda:self.index([Path(p)]))
 def models(self):
  for p,u in URLS.items():
   if not p.exists():self.q.put(("status","Downloading AI face models for first use..."));urllib.request.urlretrieve(u,p)
  return cv2.FaceDetectorYN_create(str(Y),"",(320,320),.85,.3,5000),cv2.FaceRecognizerSF_create(str(S),"")
 def vectors(self,p,d,r):
  img=cv2.imread(str(p))
  if img is None:return []
  h,w=img.shape[:2];d.setInputSize((w,h));_,faces=d.detect(img);out=[]
  if faces is not None:
   for f in faces:out.append(r.feature(r.alignCrop(img,f)).astype(np.float32).flatten())
  return out
 def sha(self,p):
  z=hashlib.sha256()
  with open(p,"rb") as f:
   for b in iter(lambda:f.read(1048576),b""):z.update(b)
  return z.hexdigest()
 def index(self,roots):
  n=skip=0
  try:d,r=self.models()
  except Exception as e:self.q.put(("done",f"AI model download failed: {e}"));return
  for root in roots:
   self.q.put(("status",f"Scanning {root}"))
   for cur,dirs,files in os.walk(root):
    dirs[:]=[x for x in dirs if x.lower() not in SKIP and not x.startswith(".")]
    for fn in files:
     p=Path(cur)/fn
     if p.suffix.lower() not in EXT:continue
     try:
      mt=p.stat().st_mtime;old=self.db.execute("SELECT mtime FROM photos WHERE path=?",(str(p),)).fetchone()
      if old and old[0]==mt:continue
      with Image.open(p) as im:ph=str(imagehash.phash(ImageOps.exif_transpose(im).convert("RGB")))
      self.db.execute("INSERT OR REPLACE INTO photos VALUES(?,?,?,?)",(str(p),self.sha(p),ph,mt))
      self.db.execute("DELETE FROM faces WHERE path=?",(str(p),))
      for i,v in enumerate(self.vectors(p,d,r)):self.db.execute("INSERT INTO faces VALUES(?,?,?)",(str(p),i,v.tobytes()))
      n+=1
      if n%25==0:self.db.commit();self.q.put(("status",f"Indexed {n:,} photos"))
     except Exception:skip+=1
   self.db.commit()
  self.q.put(("done",f"Scan finished: {n:,} photos indexed/updated; {skip:,} files skipped."))
 def search(self):
  if not self.photo:self.choose()
  if self.photo:self.job(lambda:self.visual(self.photo))
 def visual(self,p):
  try:
   with Image.open(p) as im:q=imagehash.phash(ImageOps.exif_transpose(im).convert("RGB"))
   sha=self.sha(p);hits=[]
   for path,s,ph in self.db.execute("SELECT path,sha,phash FROM photos"):
    if os.path.normcase(path)==os.path.normcase(p):continue
    score=100 if s==sha else max(0,100-int((q-imagehash.hex_to_hash(ph))*100/64))
    if score>=58:hits.append((score,path,"Exact" if s==sha else "Similar"))
   hits.sort(reverse=True);self.q.put(("results",hits[:500],f"Found {len(hits)} possible photo matches."))
  except Exception as e:self.q.put(("done",f"Search failed: {e}"))
 def face(self):
  if not self.photo:self.choose()
  if self.photo:self.job(lambda:self.facework(self.photo))
 def facework(self,p):
  try:
   d,r=self.models();qs=self.vectors(p,d,r)
   if not qs:self.q.put(("done","No face detected. Choose a clear face photo."));return
   best={}
   for path,blob in self.db.execute("SELECT path,vec FROM faces"):
    v=np.frombuffer(blob,dtype=np.float32);score=max(float(np.dot(q,v)/(np.linalg.norm(q)*np.linalg.norm(v)+1e-9)) for q in qs)
    if score>=.36:best[path]=score
   hits=sorted([(int(v*100),p,"Possible same person") for p,v in best.items()],reverse=True)
   self.q.put(("results",hits[:500],f"AI Face Search: {len(hits)} possible matches. Not a guarantee of identity."))
  except Exception as e:self.q.put(("done",f"Face search failed: {e}"))
 def dupes(self):self.job(self.finddupes)
 def finddupes(self):
  try:
   rows=self.db.execute("SELECT sha,COUNT(*),GROUP_CONCAT(path,'|') FROM photos GROUP BY sha HAVING COUNT(*)>1").fetchall();hits=[]
   for _,n,paths in rows:
    for p in paths.split("|"):hits.append((100,p,f"Exact duplicate ({n} copies)"))
   self.q.put(("results",hits[:500],f"Found {len(hits)} duplicate file entries."))
  except Exception as e:self.q.put(("done",str(e)))
 def results(self,hits,msg):
  for w in self.gallery.winfo_children():w.destroy()
  self.refs=[];self.status.set(msg)
  if not hits:tk.Label(self.gallery,text="No matches found",bg="white",font=("Segoe UI",14)).grid(padx=20,pady=20);return
  for i,(score,p,label) in enumerate(hits):
   c=tk.Frame(self.gallery,bg="#f3f7fd",padx=7,pady=7);c.grid(row=i//4,column=i%4,padx=7,pady=7)
   try:
    im=Image.open(p);im.thumbnail((185,125));ph=ImageTk.PhotoImage(im.copy());self.refs.append(ph);tk.Label(c,image=ph,bg="#f3f7fd").pack()
   except:tk.Label(c,text="Preview unavailable",bg="#f3f7fd",width=24,height=7).pack()
   tk.Label(c,text=f"{label} | {score}%",bg="#f3f7fd",fg="#123c83",wraplength=185).pack(anchor="w")
   tk.Label(c,text=Path(p).name,bg="#f3f7fd",wraplength=185).pack(anchor="w")
   ttk.Button(c,text="Open Photo",command=lambda x=p:os.startfile(x)).pack(fill="x",pady=2)
   ttk.Button(c,text="Open Folder",command=lambda x=p:os.startfile(str(Path(x).parent))).pack(fill="x")
 def poll(self):
  try:
   while True:
    e=self.q.get_nowait()
    if e[0]=="status":self.status.set(e[1])
    elif e[0]=="done":self.status.set(e[1]);self.pb.stop();self.busy=False
    elif e[0]=="results":self.results(e[1],e[2]);self.pb.stop();self.busy=False
  except queue.Empty:pass
  self.r.after(150,self.poll)

if __name__=="__main__":
 root=tk.Tk();App(root);root.mainloop()
