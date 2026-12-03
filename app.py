import os, sys, hashlib, sqlite3, threading, queue, urllib.request
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk, ImageOps
import imagehash
import cv2
import numpy as np

APP_NAME="KHUSHI DIGITAL - Smart Photo Finder"
DATA=Path(os.getenv("LOCALAPPDATA",str(Path.home())))/"KhushiDigitalPhotoFinder"
DATA.mkdir(parents=True,exist_ok=True)
DB_PATH=DATA/"photo_index.db"
MODEL_DIR=DATA/"models"
MODEL_DIR.mkdir(exist_ok=True)
YUNET=MODEL_DIR/"face_detection_yunet_2023mar.onnx"
SFACE=MODEL_DIR/"face_recognition_sface_2021dec.onnx"
MODEL_URLS={
 YUNET:"https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx",
 SFACE:"https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx"
}
EXTS={".jpg",".jpeg",".png",".bmp",".gif",".tif",".tiff",".webp"}
SKIP={"$recycle.bin","system volume information","windows","program files","program files (x86)"}

class App:
 def __init__(self,root):
  self.root=root; root.title(APP_NAME); root.geometry("1200x780"); root.minsize(900,600); root.configure(bg="#101827")
  self.db=sqlite3.connect(DB_PATH,check_same_thread=False)
  self.db.execute("CREATE TABLE IF NOT EXISTS photos(path TEXT PRIMARY KEY,sha TEXT,phash TEXT,width INTEGER,height INTEGER,mtime REAL)")
  self.db.execute("CREATE TABLE IF NOT EXISTS faces(path TEXT,face_no INTEGER,embedding BLOB,PRIMARY KEY(path,face_no))")
  self.db.commit(); self.q=queue.Queue(); self.thumbs=[]; self.build(); root.after(200,self.poll)
 def build(self):
  head=tk.Frame(self.root,bg="#101827"); head.pack(fill="x",padx=22,pady=16)
  tk.Label(head,text="KHUSHI DIGITAL",font=("Segoe UI",24,"bold"),fg="white",bg="#101827").pack(anchor="w")
  tk.Label(head,text="SMART PHOTO FINDER  |  PRIVATE LOCAL PHOTO SEARCH",font=("Segoe UI",10),fg="#9fb3c8",bg="#101827").pack(anchor="w")
  bar=tk.Frame(self.root,bg="#172438",padx=10,pady=12); bar.pack(fill="x",padx=20)
  for label,fn in [("Scan All Drives",self.scan_drives),("Add Folder",self.scan_folder),("Search by Photo",self.search_photo),("AI Face Search",self.face_search),("Exact Duplicates",self.duplicates)]:
   ttk.Button(bar,text=label,command=fn).pack(side="left",padx=5)
  self.status=tk.StringVar(value="Ready. Scan your drives first.")
  tk.Label(self.root,textvariable=self.status,bg="#101827",fg="#e3edf8").pack(anchor="w",padx=24,pady=10)
  self.pb=ttk.Progressbar(self.root,mode="indeterminate"); self.pb.pack(fill="x",padx=22)
  area=tk.Frame(self.root,bg="#101827"); area.pack(fill="both",expand=True,padx=20,pady=12)
  self.canvas=tk.Canvas(area,bg="#f3f6fa",highlightthickness=0); sb=ttk.Scrollbar(area,command=self.canvas.yview)
  self.cards=tk.Frame(self.canvas,bg="#f3f6fa"); self.cards.bind("<Configure>",lambda e:self.canvas.configure(scrollregion=self.canvas.bbox("all")))
  self.canvas.create_window((0,0),window=self.cards,anchor="nw"); self.canvas.configure(yscrollcommand=sb.set)
  self.canvas.pack(side="left",fill="both",expand=True); sb.pack(side="right",fill="y")
  self.canvas.bind_all("<MouseWheel>",lambda e:self.canvas.yview_scroll(int(-e.delta/120),"units"))
  tk.Label(self.root,text="All matching and face data are stored locally on this PC.",bg="#101827",fg="#9fb3c8").pack(anchor="w",padx=22,pady=(0,12))
 def job(self,fn):
  self.pb.start(10); threading.Thread(target=fn,daemon=True).start()
 def scan_drives(self):
  roots=[Path(f"{d}:\\") for d in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if Path(f"{d}:\\").exists()]
  self.job(lambda:self.index(roots))
 def scan_folder(self):
  p=filedialog.askdirectory()
  if p:self.job(lambda:self.index([Path(p)]))
 def ensure_models(self):
  for path,url in MODEL_URLS.items():
   if not path.exists():
    self.q.put(("status","Downloading AI face models (first time only)..."))
    urllib.request.urlretrieve(url,path)
  return cv2.FaceDetectorYN_create(str(YUNET),"",(320,320),0.9,0.3,5000),cv2.FaceRecognizerSF_create(str(SFACE),"")
 def face_features(self,path,det,rec):
  img=cv2.imread(str(path))
  if img is None:return []
  h,w=img.shape[:2]; det.setInputSize((w,h)); _,faces=det.detect(img)
  out=[]
  if faces is not None:
   for face in faces:
    aligned=rec.alignCrop(img,face); feat=rec.feature(aligned).astype(np.float32).flatten()
    out.append(feat)
  return out
 def index(self,roots):
  count=0; skipped=0
  try: det,rec=self.ensure_models()
  except Exception as e:
   self.q.put(("done",f"AI model setup failed: {e}")); return
  for root in roots:
   self.q.put(("status",f"Scanning {root} ..."))
   for cur,dirs,files in os.walk(root):
    dirs[:]=[d for d in dirs if d.lower() not in SKIP and not d.startswith(".")]
    for name in files:
     p=Path(cur)/name
     if p.suffix.lower() not in EXTS:continue
     try:
      st=p.stat(); old=self.db.execute("SELECT mtime FROM photos WHERE path=?",(str(p),)).fetchone()
      if old and old[0]==st.st_mtime:continue
      with Image.open(p) as im:
       im=ImageOps.exif_transpose(im).convert("RGB"); w,h=im.size; ph=str(imagehash.phash(im))
      sha=self.sha(p)
      self.db.execute("INSERT OR REPLACE INTO photos VALUES(?,?,?,?,?,?)",(str(p),sha,ph,w,h,st.st_mtime))
      self.db.execute("DELETE FROM faces WHERE path=?",(str(p),))
      for i,feat in enumerate(self.face_features(p,det,rec)):
       self.db.execute("INSERT INTO faces VALUES(?,?,?)",(str(p),i,feat.tobytes()))
      count+=1
      if count%30==0:self.db.commit();self.q.put(("status",f"Indexed {count:,} photos..."))
     except Exception:skipped+=1
   self.db.commit()
  self.q.put(("done",f"Scan complete: {count:,} photos indexed/updated; {skipped:,} skipped."))
 @staticmethod
 def sha(p):
  h=hashlib.sha256()
  with open(p,"rb") as f:
   for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
  return h.hexdigest()
 def search_photo(self):
  p=filedialog.askopenfilename(filetypes=[("Images","*.jpg *.jpeg *.png *.bmp *.tif *.tiff *.webp")])
  if p:self.job(lambda:self.visual_search(p))
 def visual_search(self,p):
  try:
   with Image.open(p) as im:qhash=imagehash.phash(ImageOps.exif_transpose(im).convert("RGB"))
   sha=self.sha(p); hits=[]
   for path,s,ph,w,h in self.db.execute("SELECT path,sha,phash,width,height FROM photos"):
    if os.path.normcase(path)==os.path.normcase(p):continue
    if s==sha:score=100;label="Exact match"
    else:
     score=max(0,100-int((qhash-imagehash.hex_to_hash(ph))*100/64))
     if score<65:continue
     label="Visually similar"
    hits.append((score,path,label,w,h))
   hits.sort(reverse=True);self.q.put(("results",hits[:500],f"{len(hits)} similar/exact matches (showing up to 500)."))
  except Exception as e:self.q.put(("done",f"Search error: {e}"))
 def face_search(self):
  p=filedialog.askopenfilename(filetypes=[("Face photo","*.jpg *.jpeg *.png *.bmp *.webp *.tif *.tiff")])
  if p:self.job(lambda:self.do_face_search(p))
 def do_face_search(self,p):
  try:
   det,rec=self.ensure_models(); feats=self.face_features(p,det,rec)
   if not feats:self.q.put(("done","No clear face detected in the selected photo."));return
   rows=self.db.execute("SELECT path,embedding FROM faces").fetchall(); best={}
   for path,blob in rows:
    emb=np.frombuffer(blob,dtype=np.float32)
    score=max(float(np.dot(q,emb)/(np.linalg.norm(q)*np.linalg.norm(emb)+1e-9)) for q in feats)
    if score>=0.363:best[path]=max(score,best.get(path,0))
   hits=[]
   for path,score in best.items():
    try:
     with Image.open(path) as im:w,h=im.size
     hits.append((int(score*100),path,"Possible same person",w,h))
    except:pass
   hits.sort(reverse=True);self.q.put(("results",hits[:500],f"Face search: {len(hits)} possible matches. Similarity is not a guarantee of identity."))
  except Exception as e:self.q.put(("done",f"Face search setup/search failed: {e}"))
 def duplicates(self):
  rows=self.db.execute("SELECT sha,COUNT(*),GROUP_CONCAT(path,'|') FROM photos GROUP BY sha HAVING COUNT(*)>1").fetchall();hits=[]
  for sha,n,paths in rows:
   for p in paths.split("|"):
    try:
     with Image.open(p) as im:w,h=im.size
     hits.append((100,p,f"Exact duplicate ({n} copies)",w,h))
    except:pass
  self.show(hits,"Exact duplicate files (same file content).")
 def show(self,hits,msg):
  self.thumbs=[]
  for x in self.cards.winfo_children():x.destroy()
  self.status.set(msg)
  if not hits:
   tk.Label(self.cards,text="No matching photos found.",bg="#f3f6fa").grid();return
  for i,(score,path,label,w,h) in enumerate(hits):
   c=tk.Frame(self.cards,bg="white",bd=1,relief="solid",padx=8,pady=8);c.grid(row=i//4,column=i%4,padx=8,pady=8,sticky="n")
   try:
    im=Image.open(path);im.thumbnail((190,140));ph=ImageTk.PhotoImage(im);self.thumbs.append(ph);tk.Label(c,image=ph,bg="white").pack()
   except:tk.Label(c,text="Preview unavailable",width=24,height=8).pack()
   tk.Label(c,text=f"{label} | {score}%",bg="white",fg="#174a78",font=("Segoe UI",9,"bold")).pack(anchor="w")
   tk.Label(c,text=Path(path).name,bg="white",wraplength=190).pack(anchor="w")
   ttk.Button(c,text="Open file",command=lambda p=path:os.startfile(p)).pack(fill="x",pady=3)
   ttk.Button(c,text="Open folder",command=lambda p=path:os.startfile(str(Path(p).parent))).pack(fill="x")
 def poll(self):
  try:
   while True:
    x=self.q.get_nowait()
    if x[0]=="status":self.status.set(x[1])
    elif x[0]=="results":self.show(x[1],x[2]);self.pb.stop()
    elif x[0]=="done":self.status.set(x[1]);self.pb.stop()
  except queue.Empty:pass
  self.root.after(200,self.poll)

if __name__=="__main__":
 root=tk.Tk()
 try:ttk.Style().theme_use("vista")
 except:pass
 App(root);root.mainloop()
