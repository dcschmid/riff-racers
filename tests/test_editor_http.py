import importlib.util,json,tempfile,threading,unittest
from pathlib import Path
from http.server import BaseHTTPRequestHandler,HTTPServer
spec=importlib.util.spec_from_file_location('editor_http',Path(__file__).resolve().parents[1]/'tools/editor_http.py');api=importlib.util.module_from_spec(spec);spec.loader.exec_module(api)
class EditorTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);(self.root/'.internal').mkdir();self.posts=[];self.result={'success':True};self.status=200;self.paths={'/command/compile':{'post':{}},'/command/run':{'post':{}}}
  owner=self
  class Handler(BaseHTTPRequestHandler):
   def log_message(self,*args):pass
   def do_GET(self):self.reply(200,{'paths':owner.paths})
   def do_POST(self):owner.posts.append(self.path);self.reply(owner.status,owner.result)
   def reply(self,status,obj):self.send_response(status);self.end_headers();self.wfile.write(json.dumps(obj).encode())
  self.server=HTTPServer(('127.0.0.1',0),Handler);(self.root/'.internal/editor.port').write_text(str(self.server.server_port));self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
 def tearDown(self):self.server.shutdown();self.server.server_close();self.thread.join();self.temp.cleanup()
 def test_compile_only(self):self.assertTrue(api.execute(self.root,'compile')['success']);self.assertEqual(self.posts,['/command/compile'])
 def test_missing_advertised_operation(self):
  self.paths={}
  with self.assertRaises(RuntimeError):api.execute(self.root,'run')
  self.assertEqual(self.posts,[])
 def test_http_error_rejected(self):
  self.status=422;self.result={'success':False,'issues':['bad material']}
  with self.assertRaisesRegex(RuntimeError,'422'):api.execute(self.root,'compile')
 def test_unsuccessful_http_200_rejected(self):
  self.result={'success':False}
  with self.assertRaises(RuntimeError):api.execute(self.root,'run')
 def test_missing_editor_clear_failure(self):
  (self.root/'.internal/editor.port').unlink()
  with self.assertRaisesRegex(RuntimeError,'No open editor'):api.execute(self.root,'inspect')
