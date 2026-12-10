from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import sqlite3,json,uuid,base64,os,hmac
ROOT=Path(__file__).parent
DATA=Path(os.environ.get('RAILWAY_VOLUME_MOUNT_PATH',str(ROOT)))
DATA.mkdir(parents=True,exist_ok=True)
DB=DATA/'pieces-fresh32.sqlite'
def db():
 c=sqlite3.connect(DB,timeout=10);c.execute('CREATE TABLE IF NOT EXISTS pieces (id INTEGER PRIMARY KEY AUTOINCREMENT, token TEXT UNIQUE, image TEXT)');return c
class Handler(BaseHTTPRequestHandler):
 def send(self,data,status=200,typ='application/json'):
  self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
 def js(self,obj,status=200): self.send(json.dumps(obj).encode(),status)
 def do_GET(self):
  if self.path=='/api/pieces':
   with db() as c: rows=c.execute('SELECT id,image FROM pieces ORDER BY id').fetchall()
   self.js([{'id':i,'image':im} for i,im in rows])
  elif self.path.split('?')[0]=='/admin':self.send((ROOT/'admin.html').read_bytes(),typ='text/html; charset=utf-8')
  elif self.path.split('?')[0] in ('/','/index.html'):self.send((ROOT/'index.html').read_bytes(),typ='text/html; charset=utf-8')
  else:self.js({'error':'Not found'},404)
 def do_POST(self):
  if self.path=='/api/admin/reset':
   secret=os.environ.get('ADMIN_PASSWORD','')
   if not secret:return self.js({'error':'Administrator password is not configured'},503)
   try:
    n=int(self.headers.get('Content-Length',0))
    if not 0<n<4096:raise ValueError()
    p=json.loads(self.rfile.read(n))
    if not hmac.compare_digest(str(p.get('password','')).encode(),secret.encode()):return self.js({'error':'Incorrect password'},403)
    if p.get('confirm')!='CLEAR':return self.js({'error':'Confirmation required'},400)
    with db() as c:c.execute('DELETE FROM pieces')
    return self.js({'ok':True})
   except Exception:return self.js({'error':'Reset failed'},400)
  if self.path!='/api/pieces':return self.js({'error':'Not found'},404)
  try:
   n=int(self.headers.get('Content-Length',0));assert 0<n<2000000
   p=json.loads(self.rfile.read(n));token=str(uuid.UUID(p['token']));im=p['image'];assert im.startswith('data:image/png;base64,');assert base64.b64decode(im.split(',',1)[1],validate=True).startswith(b'\x89PNG\r\n\x1a\n')
   with db() as c:
    c.execute('INSERT OR IGNORE INTO pieces(token,image) VALUES (?,?)',(token,im));i=c.execute('SELECT id FROM pieces WHERE token=?',(token,)).fetchone()[0]
   self.js({'id':i})
  except Exception:self.js({'error':'Invalid submission'},400)
if __name__=='__main__':
 port=int(os.environ.get('PORT','8000'));print(f'Open http://localhost:{port}');ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()
