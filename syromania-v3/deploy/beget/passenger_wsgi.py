"""Copy to the SITE root, next to public_html. Do not put this file in public_html."""
import sys
from pathlib import Path
_SITE=Path(__file__).resolve().parent
_APP=_SITE/'syromania-v3'
sys.path.insert(0,str(_APP))
sys.path.insert(0,str(_APP/'deploy'/'beget'))
from site_config import configure
_HOST=configure()
from production import application as _core

def application(environ,start_response):
    if environ.get('HTTP_HOST','').lower() not in (_HOST,_HOST+':443'):
        body=b'Misdirected request.'
        start_response('421 Misdirected Request',[('Content-Type','text/plain; charset=utf-8'),('Cache-Control','no-store'),('Content-Length',str(len(body)))])
        return [] if environ.get('REQUEST_METHOD')=='HEAD' else [body]
    # TLS may terminate at Beget's edge; configure an HTTPS redirect there.
    # Do not infer transport security from client-supplied forwarding headers.
    return _core(environ,start_response)
