"""art_quality.py reports a rejected GLB as a line and exit code 1, never as a traceback."""
import json,struct,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
TOOL=ROOT/'tools/validation/art_quality.py'

def glb(doc,binary=b''):
    text=json.dumps(doc).encode();text+=b' '*(-len(text)%4);binary+=b'\0'*(-len(binary)%4)
    body=struct.pack('<II',len(text),0x4E4F534A)+text
    if binary:body+=struct.pack('<II',len(binary),0x004E4942)+binary
    return struct.pack('<III',0x46546C67,2,12+len(body))+body

class ArtQualityCli(unittest.TestCase):
    def run_tool(self,*files):
        with tempfile.TemporaryDirectory() as tmp:
            return subprocess.run([sys.executable,str(TOOL),'--output',str(Path(tmp)/'out.json'),*map(str,files)],capture_output=True,text=True)
    def test_missing_colors_is_a_report_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'raw.glb'
            path.write_bytes(glb({'asset':{'version':'2.0'},'buffers':[{'byteLength':36}],'bufferViews':[{'buffer':0,'byteLength':36}],
                'accessors':[{'bufferView':0,'componentType':5126,'count':3,'type':'VEC3'}],
                'meshes':[{'primitives':[{'attributes':{'POSITION':0,'NORMAL':0}}]}]},bytes(36)))
            result=self.run_tool(path)
        self.assertEqual(result.returncode,1)
        self.assertIn('ART QUALITY FAIL',result.stdout)
        self.assertIn('Missing runtime position, normal or surface colors',result.stdout)
        self.assertNotIn('Traceback',result.stderr)
    def test_unreadable_files_are_report_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad=Path(tmp)/'bad.glb';bad.write_bytes(b'nope')
            result=self.run_tool(bad,Path(tmp)/'absent.glb')
        self.assertEqual(result.returncode,1)
        self.assertEqual(result.stdout.count('ART QUALITY FAIL'),2)
        self.assertNotIn('Traceback',result.stderr)

if __name__=='__main__':unittest.main()
