"""Beget layout, WSGI request and cron runner tests; no real keys or network."""
import json
import os
import pathlib
import shutil
import signal
import subprocess
import sys
import tempfile
import textwrap
import unittest

ROOT=pathlib.Path(__file__).resolve().parents[1]
ADAPTER=ROOT/'deploy'/'beget'
POSIX=(os.name=='posix' and hasattr(signal,'setitimer'))

@unittest.skipUnless(POSIX,'Beget Passenger and CronTab run on Linux')
class Beget(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.site=pathlib.Path(self.tmp.name).resolve()
        self.app=self.site/'syromania-v3'
        self.app.mkdir()
        (self.site/'public_html').mkdir()
        (self.site/'private').mkdir(mode=0o700)
        self.conf=self.site/'private/config.json'
        self.settings={'public_host':'shop.example.test','storefront_bot_token':'synthetic-local-test-token',
                       'operator_ids':'1024','notify_enabled':False}
        self.cfg()
        for f in ('catalog.json','domain.py','server.py','production.py'):
            shutil.copyfile(ROOT/f,self.app/f)
        pub=self.app/'public'
        pub.mkdir()
        shutil.copyfile(ROOT/'public/index.html',pub/'index.html')
        (self.app/'deploy').mkdir()
        shutil.copytree(ADAPTER,self.app/'deploy/beget',ignore=shutil.ignore_patterns('__pycache__'))
        shutil.copyfile(ADAPTER/'passenger_wsgi.py',self.site/'passenger_wsgi.py')
        self.env={k:os.environ[k] for k in ('PATH','LANG') if k in os.environ}
        self.env.update(PYTHONDONTWRITEBYTECODE='1',HOME=str(self.site),PYTHONPATH=str(self.site),APP_MODE='demo')
    def cfg(self):
        self.conf.write_text(json.dumps(self.settings))
        self.conf.chmod(0o600)
    def script(self,code,**kw):
        return subprocess.run([sys.executable,'-c',textwrap.dedent(code)],cwd=self.site,env=self.env,
                              timeout=8,capture_output=True,text=True,**kw)
    def assert_script(self,code):
        p=self.script(code)
        self.assertEqual(p.returncode,0,p.stderr)
        return p
    def test_passenger_entry_uses_telegram_private_database_and_secure_session(self):
        self.assert_script("""
            from io import BytesIO
            import hmac,hashlib,time,urllib.parse,json,threading
            from pathlib import Path
            from passenger_wsgi import application
            d=Path('private/data')
            assert (d/'store.sqlite3').exists() and d.stat().st_mode & 0o077==0
            assert len(threading.enumerate())==1,'Passenger must not start a worker'
            def read(url,host='shop.example.test',method='GET',body=None):
                out={}
                def start(status,headers):
                    out.update(status=status,headers=dict(headers))
                raw=json.dumps(body).encode() if body is not None else b''
                env={'REQUEST_METHOD':method,'PATH_INFO':url,'HTTP_HOST':host,'wsgi.input':BytesIO(raw),
                     'CONTENT_TYPE':'application/json','CONTENT_LENGTH':str(len(raw)),'wsgi.url_scheme':'https',
                     'HTTP_ORIGIN':'https://'+host}
                out['body']=b''.join(application(env,start))
                return out
            assert read('/')['status']=='200 OK'
            assert read('/healthz')['status']=='200 OK'
            assert json.loads(read('/api/config')['body'])=={'mode':'telegram'}
            assert len(json.loads(read('/api/catalog')['body'])['products'])==70
            assert read('/private/config.json')['status']=='404 Not Found'
            assert read('/healthz',host='other.example.test')['status'].startswith('421')
            assert read('/api/session',method='POST',body={'demoRole':'operator'})['status'].startswith('403')
            fields={'auth_date':str(int(time.time())),'user':json.dumps({'id':1024})}
            secret=hmac.digest(b'WebAppData',b'synthetic-local-test-token','sha256')
            fields['hash']=hmac.new(secret,'\\n'.join(k+'='+fields[k] for k in sorted(fields)).encode(),hashlib.sha256).hexdigest()
            login=read('/api/session',method='POST',body={'initData':urllib.parse.urlencode(fields)})
            assert login['status']=='200 OK',login['body']
            assert 'Secure' in login['headers']['Set-Cookie'] and 'HttpOnly' in login['headers']['Set-Cookie']
            assert json.loads(login['body'])['user']['isOperator'] is True
        """)
    def test_rejects_broad_config_permissions_and_symlinks(self):
        self.conf.chmod(0o640)
        for link_case in (False,True):
            if link_case:
                target=self.conf.with_name('real.json')
                self.conf.rename(target)
                target.chmod(0o600)
                self.conf.symlink_to(target)
            r=self.script('import passenger_wsgi')
            self.assertNotEqual(r.returncode,0)
            self.assertNotIn(self.settings['storefront_bot_token'],r.stderr)
            self.assertFalse((self.site/'private/data').exists())
    def test_rejects_beget_technical_domain(self):
        self.settings['public_host']='sample.beget.tech'
        self.cfg()
        r=self.script('import passenger_wsgi')
        self.assertNotEqual(r.returncode,0)
        self.assertFalse((self.site/'private/data').exists())
    def test_no_network_and_no_data_in_open_directory_when_notifications_disabled(self):
        command=[sys.executable,str(self.app/'deploy/beget/run_outbox.py')]
        p=subprocess.run(command,cwd=self.site,env=self.env,text=True,capture_output=True,timeout=5)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertIn('отключены',p.stdout)
        self.assertEqual(list((self.site/'public_html').iterdir()),[])
    def test_cron_excludes_concurrent_workers_and_recovers_killed_worker(self):
        self.assert_script("""
            import os,sys,subprocess
            from pathlib import Path
            sys.path.insert(0,str(Path('syromania-v3/deploy/beget').resolve()))
            from run_outbox import drain_once
            lock=Path('private/test.lock').resolve()
            def invoke():
                raise AssertionError('Second worker must not claim anything')
            script='''import sys,time
            from pathlib import Path
            sys.path.insert(0,str(Path("syromania-v3/deploy/beget").resolve()))
            from run_outbox import drain_once
            def pause():
                print("claimed",flush=True);time.sleep(20)
                return True
            drain_once(Path("private/test.lock"),pause)
            '''
            p=subprocess.Popen([sys.executable,'-c',script],stdout=subprocess.PIPE,text=True)
            try:
                assert p.stdout.readline().strip()=='claimed'
                assert drain_once(lock,invoke)==('busy',0)
            finally:
                p.kill();p.wait(timeout=3);p.stdout.close()
            assert lock.is_file(),'stale lockfile should remain'
            assert drain_once(lock,lambda:False)==('complete',0)
        """)
    def test_cron_deadline_and_batch_size(self):
        self.assert_script("""
            import sys,time
            from pathlib import Path
            sys.path.insert(0,str(Path('syromania-v3/deploy/beget').resolve()))
            from run_outbox import drain_once
            lock=Path('private/test.lock')
            assert drain_once(lock,lambda:True,limit=4)==('complete',4)
            assert drain_once(lock,lambda:time.sleep(10),seconds=.05)==('deadline',0)
            assert drain_once(lock,lambda:False)==('complete',0)
        """)
if __name__=='__main__':unittest.main()
