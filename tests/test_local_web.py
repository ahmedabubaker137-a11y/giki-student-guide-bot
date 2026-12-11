import json
import tempfile
import threading
import unittest
import urllib.request
import urllib.error
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import local_web

class LocalWebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root=Path(cls.tmp.name)
        (root/'data').mkdir()
        (root/'web').mkdir()
        (root/'data'/'manifest.json').write_text(json.dumps([dict(status='ok',title='Handbook',url='https://giki.edu.pk/test.pdf',page_count=75)]))
        (root/'web'/'index.html').write_text('<h1>GIKI Guide</h1>')
        with patch.object(local_web,'ROOT',root),patch.object(local_web,'ASSETS',root/'web'),patch.object(local_web.bot,'Library',return_value=SimpleNamespace(search=lambda q:[{'text':'evidence'}])):
            cls.server=local_web.create_server(0)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
        cls.base=f'http://127.0.0.1:{cls.server.server_port}'

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()
        cls.tmp.cleanup()

    def request(self,path,payload=None,headers=None):
        h={'Content-Type':'application/json',**(headers or {})}
        return urllib.request.urlopen(urllib.request.Request(self.base+path,data=json.dumps(payload).encode() if payload is not None else None,headers=h),timeout=3)

    def test_status_exposes_no_key(self):
        with patch.dict('os.environ',{'GEMINI_API_KEY':'secret-fixture'}):
            with self.request('/api/status') as res:
                text=res.read().decode()
                self.assertNotIn('secret-fixture',text)
                self.assertTrue(json.loads(text)['ready'])

    def test_cross_origin_generation_blocked(self):
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.request('/api/chat',{'question':'test'},headers={'Origin':'https://example.com'})
        self.assertEqual(error.exception.code,403)

    def test_raw_documents_not_served(self):
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.request('/data/manifest.json')
        self.assertEqual(error.exception.code,404)

    def test_chat_returns_answer_and_sources(self):
        answer={'answer':'Published rule [S1]','model':'test','sources':[{'id':'S1','url':'https://giki.edu.pk/test.pdf','title':'Handbook'}]}
        with patch.object(local_web.bot,'generate',return_value=answer):
            with self.request('/api/chat',{'question':'What is probation?','scope':'undergraduate'}) as res:
                self.assertEqual(json.load(res),answer)

    def test_invalid_scope_rejected(self):
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.request('/api/chat',{'question':'test','scope':'unknown'})
        self.assertEqual(error.exception.code,400)

    def test_greeting_works_without_an_api_call(self):
        with patch.object(local_web.bot,'generate') as generate:
            with self.request('/api/chat',{'question':'hey!'}) as res:
                result=json.load(res)
                self.assertEqual(result['model'],'Local welcome')
                self.assertIn('Hey!',result['answer'])
                self.assertEqual(result['sources'],[])
            generate.assert_not_called()

if __name__=='__main__':
    unittest.main()
