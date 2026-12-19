#!/usr/bin/env python3
"""Однопроцессный сервер магазина. Python 3.11+, только стандартная библиотека."""
import os,time,sqlite3,secrets,hmac,hashlib,json,re,threading,urllib.request,urllib.parse,urllib.error,uuid
from contextlib import contextmanager,closing
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from mimetypes import guess_type
from domain import ROOT,CATALOG,STATUSES,ApiError,check,normalise,price,contact_fields,new_order,update_order,integer,j,money

MODE=os.getenv('APP_MODE','demo')
if MODE not in ('demo','telegram'):raise SystemExit('APP_MODE: demo или telegram')
DEMO=MODE=='demo'
TOKEN=os.getenv('STOREFRONT_BOT_TOKEN') or os.getenv('BOT_TOKEN','')
ORDER_TOKEN=os.getenv('ORDER_BOT_TOKEN','')
CHAT=os.getenv('ADMIN_CHAT_ID','')
OPERATORS={x.strip() for x in os.getenv('OPERATOR_IDS','').split(',') if x.strip()}
DATA=Path(os.getenv('DATA_DIR',str(ROOT/'var'))).expanduser()
HOST=os.getenv('HOST','127.0.0.1' if DEMO else '0.0.0.0')
if DEMO and HOST not in ('127.0.0.1','::1','localhost'):raise SystemExit('Демо доступно только на loopback.')
if not DEMO:
    if not TOKEN or not OPERATORS or not all(re.fullmatch(r'[1-9]\d{0,18}',n) for n in OPERATORS):
        raise SystemExit('Укажите STOREFRONT_BOT_TOKEN и OPERATOR_IDS в окружении.')
    if not os.getenv('DATA_DIR') or not DATA.is_absolute():raise SystemExit('Нужен абсолютный DATA_DIR на постоянном диске.')
    if bool(ORDER_TOKEN)!=bool(CHAT) or (CHAT and not re.fullmatch(r'-?\d{1,20}',CHAT)):
        raise SystemExit('ORDER_BOT_TOKEN и ADMIN_CHAT_ID указываются вместе.')
NOTIFY=not DEMO and os.getenv('NOTIFY_ENABLED','1')=='1'
TTL=12*3600
os.umask(0o077)
DATA.mkdir(parents=True,exist_ok=True)
DB=DATA/'store.sqlite3'
def conn():
    db=sqlite3.connect(DB,timeout=10,isolation_level=None)
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    return db
with closing(conn()) as con:
    con.execute('PRAGMA journal_mode=WAL')
    con.executescript('''
    CREATE TABLE IF NOT EXISTS sessions(sid TEXT PRIMARY KEY, uid TEXT NOT NULL, demo_owner TEXT, operator INTEGER NOT NULL, csrf TEXT NOT NULL, expires INTEGER NOT NULL);
    CREATE INDEX IF NOT EXISTS sess_expiry ON sessions(expires);
    CREATE TABLE IF NOT EXISTS orders(id TEXT PRIMARY KEY,uid TEXT NOT NULL,created TEXT NOT NULL,doc TEXT NOT NULL,req TEXT NOT NULL,req_hash TEXT NOT NULL,UNIQUE(uid,req));
    CREATE INDEX IF NOT EXISTS orders_by_owner ON orders(uid,created DESC);
    CREATE TABLE IF NOT EXISTS outbox(id INTEGER PRIMARY KEY,route TEXT NOT NULL,recipient TEXT NOT NULL,payload TEXT NOT NULL,attempt INTEGER DEFAULT 0,due INTEGER NOT NULL,delivered INTEGER DEFAULT 0);
    CREATE INDEX IF NOT EXISTS outbox_due ON outbox(delivered,due);
    ''')
@contextmanager
def tx(db):
    db.execute('BEGIN IMMEDIATE')
    try:yield;db.commit()
    except Exception:db.rollback();raise
def tg_identity(raw):
    check(isinstance(raw,str) and 0<len(raw)<=16384,'Откройте магазин из Telegram.',401)
    try:pairs=urllib.parse.parse_qsl(raw,strict_parsing=True,max_num_fields=40,keep_blank_values=True)
    except ValueError:raise ApiError(401,'Не удалось проверить вход Telegram.')
    fields=dict(pairs)
    check(len(pairs)==len(fields),'Не удалось проверить вход Telegram.',401)
    given=fields.pop('hash','')
    check(bool(re.fullmatch(r'[a-fA-F0-9]{64}',given)),'Не удалось проверить вход Telegram.',401)
    # Telegram Mini Apps: bot-token HMAC method (not the third-party signature method).
    data='\n'.join(k+'='+fields[k] for k in sorted(fields))
    key=hmac.digest(b'WebAppData',TOKEN.encode(),'sha256')
    expected=hmac.new(key,data.encode(),hashlib.sha256).hexdigest()
    check(hmac.compare_digest(given.lower(),expected),'Не удалось проверить вход Telegram.',401)
    try:
        date=int(fields['auth_date']);u=json.loads(fields['user']);uid=u['id']
        check(integer(uid) and 0<uid<2**53,'Не удалось проверить пользователя.',401)
    except (ValueError,TypeError,KeyError):raise ApiError(401,'Не удалось проверить пользователя.')
    check(-30<=time.time()-date<=3600,'Время входа истекло. Откройте магазин заново.',401)
    return str(uid)
def notice(db,o,event):
    if not NOTIFY:return
    q=o['quote']; oid=o['id'][-8:].upper()
    total=money(q['totalKopecks']) if q['totalKopecks'] is not None else money(q['subtotalKopecks'])+' + доставка по согласованию'
    msg=f'Сыромания · заказ №{oid}\n{STATUSES[o["status"]]}\nСумма: {total}.'
    if o['status']=='awaiting':msg+='\nОткройте «Мои заказы» и согласуйте итог перед выдачей.'
    if event=='edit':msg+='\nПокупатель изменил состав или способ получения.'
    c=o['contact']
    rows=[]
    if CHAT:
        # Keep contact and address in the authenticated operator panel, not forwarded messages.
        operator_msg=msg+'\n'+c['city']+' · '+('самовывоз' if c['method']=='pickup' else 'доставка')+f'\nПозиций: {len(o["lines"])}. Подробности в панели оператора.'
        rows.append(('operator',CHAT,operator_msg))
    rows.append(('customer',o['ownerId'],msg))
    db.executemany('INSERT INTO outbox(route,recipient,payload,due) VALUES(?,?,?,?)',[(rt,who,s,int(time.time())) for rt,who,s in rows])
def tg_send(route,recipient,payload):
    # Telegram endpoint and bot selection are not user-controlled.
    token=ORDER_TOKEN if route=='operator' else TOKEN
    req=urllib.request.Request('https://api.telegram.org/bot'+token+'/sendMessage',data=j({'chat_id':recipient,'text':payload}).encode(),headers={'Content-Type':'application/json'},method='POST')
    with urllib.request.urlopen(req,timeout=7) as resp:reply=json.loads(resp.read(65536))
    return reply.get('ok') is True
def send_one(db,sender=tg_send):
    # Preserve recipient ordering when an earlier message needs a retry.
    row=db.execute("""SELECT b.* FROM outbox b WHERE b.delivered=0 AND b.due<=?
        AND NOT EXISTS (SELECT 1 FROM outbox a WHERE a.delivered=0 AND a.route=b.route AND a.recipient=b.recipient AND a.id<b.id)
        ORDER BY b.id LIMIT 1""",(int(time.time()),)).fetchone()
    if not row:return False
    delay=min(3600,2**min(12,row['attempt']+1));flag=0
    try:
        if sender(row['route'],row['recipient'],row['payload']):flag=1
    except urllib.error.HTTPError as ex:
        if ex.code in (400,401,403,404):flag=-1
        if ex.code==429:
            try:delay=max(delay,min(86400,int(json.loads(ex.read(4096)).get('parameters',{}).get('retry_after',delay))))
            except (ValueError,TypeError):pass
    except (OSError,ValueError):pass
    if flag==0 and row['attempt']>=19:flag=-1
    db.execute('UPDATE outbox SET delivered=?,attempt=attempt+1,due=?,payload=CASE WHEN ?=1 THEN ? ELSE payload END WHERE id=?',(flag,int(time.time())+delay,flag,'',row['id']))
    return True
def deliver():
    while True:
        try:
            with closing(conn()) as db:found=send_one(db)
            if not found:time.sleep(1)
        except Exception:time.sleep(3)
def lookup(db,cookie):
    if not cookie:return None
    try:c=SimpleCookie();c.load(cookie);sid=c['syr_session'].value
    except Exception:return None
    if not re.fullmatch(r'[A-Za-z0-9_-]{40,64}',sid):return None
    return db.execute('SELECT * FROM sessions WHERE sid=? AND expires>?',(sid,int(time.time()))).fetchone()
class Handler(BaseHTTPRequestHandler):
    server_version='Syromania';sys_version='';timeout=18
    def log_message(self,*_):pass
    def headers_common(self):
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Permissions-Policy','camera=(), microphone=(), geolocation=()')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' https://telegram.org; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'self' https://web.telegram.org https://*.telegram.org https://*.t.me; base-uri 'none'; form-action 'self'; object-src 'none'")
        if not DEMO:self.send_header('Strict-Transport-Security','max-age=31536000')
    def send(self,status,data,mime='application/json; charset=utf-8',cookie=None):
        b=data if isinstance(data,bytes) else j(data).encode()
        self.send_response(status);self.headers_common()
        self.send_header('Cache-Control','no-store' if mime.startswith('application/json') else 'no-cache')
        self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(b)))
        if cookie:self.send_header('Set-Cookie',cookie)
        self.end_headers()
        if self.command!='HEAD':self.wfile.write(b)
    def parse_body(self):
        check(self.headers.get_content_type()=='application/json','Нужен формат JSON.',415)
        try:n=int(self.headers.get('Content-Length',''))
        except ValueError:raise ApiError(411,'Нет размера запроса.')
        check(0<n<=96000,'Слишком большой или пустой запрос.',413)
        try:b=json.loads(self.rfile.read(n))
        except (UnicodeError,ValueError,RecursionError):raise ApiError(400,'Не удалось прочитать данные.')
        check(isinstance(b,dict),'Неверный формат данных.');return b
    def handle_route(self):
        path=urllib.parse.urlsplit(self.path).path;method=self.command
        if DEMO:
            host=urllib.parse.urlsplit('//'+self.headers.get('Host','')).hostname
            check(host in ('localhost','127.0.0.1','::1'),'Демонстрация доступна только локально.',403)
        if method not in ('GET','HEAD'):
            origin=self.headers.get('Origin')
            if origin:
                u=urllib.parse.urlsplit(origin)
                check(u.scheme in (('http','https') if DEMO else ('https',)) and u.netloc.lower()==self.headers.get('Host','').lower(),'Недопустимый источник запроса.',403)
            if self.headers.get('Sec-Fetch-Site')=='cross-site':raise ApiError(403,'Недопустимый источник запроса.')
        if method in ('GET','HEAD'):
            if path=='/healthz':self.send(200,{'ok':True});return
            if path=='/api/config':self.send(200,{'mode':MODE});return
            if path=='/api/catalog':self.send(200,CATALOG);return
            if not path.startswith('/api/'):
                pub=ROOT/'public';rel=urllib.parse.unquote(path).lstrip('/')
                if rel in ('','operator','operator/','index1.html'):rel='index.html'
                f=(pub/rel).resolve()
                check(f.is_relative_to(pub) and not any(x.startswith('.') for x in Path(rel).parts) and f.is_file(),'Страница не найдена.',404)
                self.send(200,f.read_bytes(),guess_type(str(f))[0] or 'application/octet-stream');return
        body=self.parse_body() if method not in ('GET','HEAD') else {}
        if method=='POST' and path=='/api/quote':
            c=contact_fields(body.get('contact'),False);self.send(200,{'quote':price(normalise(body.get('lines')),c)});return
        with closing(conn()) as db:
            session=lookup(db,self.headers.get('Cookie'))
            if path=='/api/session' and method=='POST':
                if DEMO:
                    role=body.get('demoRole','customer');check(role in ('customer','operator'),'Неизвестная роль.')
                    demo_owner=session['demo_owner'] if session else 'demo-'+uuid.uuid4().hex
                    op=role=='operator';uid='local-operator' if op else demo_owner
                else:
                    check('demoRole' not in body,'Демонстрационный вход отключён.',403)
                    uid=tg_identity(body.get('initData'));op=uid in OPERATORS;demo_owner=None
                # Keep reopened tabs for the same Telegram account in sync.
                if session and session['uid']==uid and bool(session['operator'])==op and session['expires']>time.time()+300:
                    self.send(200,{'user':{'id':uid,'isOperator':op},'csrf':session['csrf']});return
                # A switch of role/account invalidates the previous session.
                sid=secrets.token_urlsafe(32);csrf=secrets.token_urlsafe(32);t=int(time.time())
                with tx(db):
                    db.execute('DELETE FROM sessions WHERE expires<?',(t,))
                    if session:db.execute('DELETE FROM sessions WHERE sid=?',(session['sid'],))
                    db.execute('INSERT INTO sessions VALUES(?,?,?,?,?,?)',(sid,uid,demo_owner,int(op),csrf,t+TTL))
                self.send(200,{'user':{'id':uid,'isOperator':op},'csrf':csrf},cookie=f'syr_session={sid}; Path=/; HttpOnly; Max-Age={TTL}'+('; SameSite=Lax' if DEMO else '; Secure; SameSite=None; Partitioned'));return
            check(session is not None,'Сессия истекла. Откройте приложение заново.',401)
            uid=session['uid'];op=bool(session['operator'])
            if path=='/api/orders' and method in ('GET','HEAD'):
                params=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query,max_num_fields=4)
                cursor=params.get('cursor',['0'])[0]
                check(bool(re.fullmatch(r'[0-9]{1,9}',cursor)),'Некорректная страница.')
                offset=int(cursor)
                rows=list(db.execute('SELECT doc FROM orders ORDER BY created DESC,id DESC LIMIT 201 OFFSET ?',(offset,))) if op else list(db.execute('SELECT doc FROM orders WHERE uid=? ORDER BY created DESC,id DESC LIMIT 201 OFFSET ?',(uid,offset)))
                self.send(200,{'orders':[json.loads(r['doc']) for r in rows[:200]],'nextCursor':offset+200 if len(rows)>200 else None});return
            if path=='/api/operations' and method=='GET':
                check(op,'Доступно только оператору.',403)
                stats=db.execute('SELECT COUNT(CASE WHEN delivered=0 THEN 1 END),COUNT(CASE WHEN delivered=-1 THEN 1 END) FROM outbox').fetchone()
                self.send(200,{'notificationsEnabled':NOTIFY,'operatorChatConfigured':bool(CHAT),'pending':stats[0],'failed':stats[1]});return
            check(method in ('POST','PUT'),'Маршрут не найден.',404)
            check(hmac.compare_digest(self.headers.get('X-CSRF-Token','').encode(),session['csrf'].encode()),'Обновите приложение и повторите.',403)
            if path=='/api/orders' and method=='POST':
                req=body.get('requestId');check(isinstance(req,str) and bool(re.fullmatch(r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}',req)),'Отсутствует номер попытки заказа.')
                order=new_order(uid,body)
                digest=hashlib.sha256(j([order['lines'],order['contact']]).encode()).hexdigest()
                with tx(db):
                    old=db.execute('SELECT doc,req_hash FROM orders WHERE uid=? AND req=?',(uid,req)).fetchone()
                    if old:
                        check(old['req_hash']==digest,'С этой попыткой уже отправлен другой заказ.',409);order=json.loads(old['doc'])
                    else:
                        db.execute('INSERT INTO orders VALUES(?,?,?,?,?,?)',(order['id'],uid,order['createdAt'],j(order),req,digest));notice(db,order,'new')
                self.send(200 if old else 201,{'order':order});return
            route=re.fullmatch(r'/api/orders/([a-f0-9]{32})(/action)?',path)
            check(route and ((method=='PUT' and not route[2]) or (method=='POST' and route[2])),'Маршрут не найден.',404)
            action=body.get('action') if route[2] else 'edit'
            with tx(db):
                row=db.execute('SELECT doc FROM orders WHERE id=?',(route[1],)).fetchone()
                check(row,'Заказ не найден.',404);o=update_order(json.loads(row['doc']),uid,op,body,action)
                db.execute('UPDATE orders SET doc=? WHERE id=?',(j(o),o['id']));notice(db,o,action)
            self.send(200,{'order':o})
    def dispatch(self):
        try:self.handle_route()
        except (BrokenPipeError,ConnectionResetError):pass
        except ApiError as ex:self.send(ex.status,{'error':ex.reason})
        except (ValueError,TypeError,UnicodeError):self.send(400,{'error':'Некорректные данные.'})
        except Exception:self.send(500,{'error':'Не удалось обработать запрос. Попробуйте ещё раз.'})
    do_GET=do_POST=do_PUT=do_HEAD=dispatch
if __name__=='__main__':
    if NOTIFY:threading.Thread(target=deliver,name='telegram-outbox',daemon=True).start()
    srv=ThreadingHTTPServer((HOST,int(os.getenv('PORT','8787'))),Handler)
    print(f'Сыромания: {MODE}, порт {srv.server_address[1]}',flush=True)
    srv.serve_forever()
