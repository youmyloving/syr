"""WSGI entry: one Waitress process, bounded concurrency, TLS at hosting edge."""
from email.message import Message
from http import HTTPStatus
from io import BytesIO
from pathlib import Path
import threading,os
from server import Handler,HOST,NOTIFY,deliver,DEMO
class WSGIHandler(Handler):
    def __init__(self,environ):
        self.command=environ.get('REQUEST_METHOD','GET')
        self.path=environ.get('PATH_INFO','/')+('?' + environ['QUERY_STRING'] if environ.get('QUERY_STRING') else '')
        self.headers=Message()
        for k,v in environ.items():
            if k.startswith('HTTP_'):self.headers[k[5:].replace('_','-')]=str(v)
        for k in ('CONTENT_TYPE','CONTENT_LENGTH'):
            if environ.get(k):self.headers[k.replace('_','-')]=str(environ[k])
        self.rfile=environ['wsgi.input'];self.wfile=BytesIO()
        self.status=500;self.response_headers=[]
    def send_response(self,status,*_):self.status=status
    def send_header(self,k,v):self.response_headers.append((k,v))
    def end_headers(self):pass
def application(environ,start_response):
    h=WSGIHandler(environ)
    if h.command not in ('GET','HEAD','POST','PUT'):
        h.send(405,{'error':'Метод не поддерживается.'})
    else:h.dispatch()
    start_response(str(h.status)+' '+HTTPStatus(h.status).phrase,h.response_headers)
    return [h.wfile.getvalue()]
if __name__=='__main__':
    from waitress import serve
    if NOTIFY:threading.Thread(target=deliver,name='telegram-outbox',daemon=True).start()
    serve(application,host=HOST,port=int(os.getenv('PORT','8787')),threads=8,connection_limit=128,channel_timeout=30,max_request_body_size=96000,
          max_request_header_size=32768,expose_tracebacks=False,clear_untrusted_proxy_headers=True)
