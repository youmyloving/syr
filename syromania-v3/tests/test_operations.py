"""Проверки очереди Telegram и WSGI на подменённой границе: сеть бота не используется."""
import io,os,sys,unittest,tempfile,sqlite3,json,urllib.error,subprocess
from pathlib import Path
from contextlib import closing
ROOT=Path(__file__).resolve().parents[1]
def run_isolated(code):
    with tempfile.TemporaryDirectory() as d:
        env={k:os.environ[k] for k in ('PATH','HOME','LANG') if k in os.environ}
        env.update(APP_MODE='demo',DATA_DIR=d,PYTHONDONTWRITEBYTECODE='1',NOTIFY_ENABLED='0')
        return subprocess.run([sys.executable,'-c',code],check=True,cwd=ROOT,env=env,capture_output=True,text=True)
class Operations(unittest.TestCase):
    def test_outbox_commit_retry_order_and_perm_failure(self):
        run_isolated("""
from contextlib import closing
from io import BytesIO
from unittest.mock import patch
import urllib.error,sqlite3
import server as s
from domain import new_order,update_order
line={'id':'mozzarella','option':'1 шт (≈200 г)','flavor':'','qty':3}
body={'lines':[line],'contact':{'name':'Тест','phone':'89990000000','city':'Пенза','method':'pickup','point':'Центр'}}
o=new_order('101',body)
calls=[]
def stub(route,receiver,content):calls.append((route,receiver,content));return True
with closing(s.conn()) as db,patch.object(s,'NOTIFY',True),patch.object(s,'CHAT','-999'):
    with s.tx(db):
        s.notice(db,o,'new')
        o=update_order(o,'201',True,{'version':1},'confirm')
        s.notice(db,o,'confirm')
    assert db.execute('select count(*) from outbox').fetchone()[0]==4
    def retry(*args):
        raise urllib.error.HTTPError('synthetic',429,'wait',{},BytesIO(b'{"parameters":{"retry_after":33}}'))
    assert s.send_one(db,retry)
    a=db.execute('select * from outbox order by id limit 1').fetchone()
    assert a['delivered']==0 and a['attempt']==1
    assert s.send_one(db,stub) and calls[-1][:2]==('customer','101')
    assert s.send_one(db,stub) and calls[-1][:2]==('customer','101')
    assert 'Подтверждён' in calls[-1][2]
    assert not s.send_one(db,stub)
    db.execute('update outbox set due=0')
    assert s.send_one(db,stub) and calls[-1][:2]==('operator','-999')
    assert 'Заказ получен' in calls[-1][2] and '+7' not in calls[-1][2]
    def denied(*args):raise urllib.error.HTTPError('synthetic',403,'blocked',{},BytesIO())
    assert s.send_one(db,denied)
    assert db.execute('select count(*) from outbox where delivered=-1').fetchone()[0]==1
    assert db.execute("select count(*) from outbox where delivered=1 and payload!=''").fetchone()[0]==0
""")
    def test_wsgi_entry_catalog_and_session(self):
        run_isolated("""
import io,json
from production import application
def test(method,path,obj):
    data=json.dumps(obj).encode() if obj is not None else b''
    env={'HTTP_HOST':'localhost','REQUEST_METHOD':method,'PATH_INFO':path,'wsgi.input':io.BytesIO(data),'CONTENT_TYPE':'application/json','CONTENT_LENGTH':str(len(data))}
    status=[];heads=[]
    result=b''.join(application(env,lambda s,h:(status.append(s),heads.extend(h))))
    return status[0].split()[0],dict(heads),result
assert test('GET','/healthz',None)[0]=='200'
code,h,b=test('GET','/api/catalog',None)
assert code=='200' and len(json.loads(b)['products'])==70
code,h,b=test('POST','/api/session',{'demoRole':'customer'})
assert code=='200' and 'HttpOnly' in h['Set-Cookie'] and json.loads(b)['csrf']
assert test('DELETE','/api/orders',{})[0]=='405'
""")
if __name__=='__main__':unittest.main()
