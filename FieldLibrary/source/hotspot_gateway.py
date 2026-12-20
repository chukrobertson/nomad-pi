#!/usr/bin/env python3
"""Read-only hotspot view of the existing loopback document library."""
import argparse
import http.client
import ipaddress
import json
from pathlib import Path, PurePosixPath
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit


def application(upstream_port=8090, address='10.79.0.1', network='10.79.0.0/24'):
    assets=Path(__file__).parent/'static'
    connection=http.client.HTTPConnection('127.0.0.1',upstream_port,timeout=30)
    try:
        connection.request('GET','/api/documents')
        response=connection.getresponse()
        if response.status!=200:raise RuntimeError('The local library is unavailable.')
        documents=json.loads(response.read())
    finally:connection.close()
    ids={str(d['id']) for d in documents}
    files={d['path'] for d in documents}
    allowed_network=ipaddress.ip_network(network)

    class Handler(BaseHTTPRequestHandler):
        server_version='FieldHotspot'
        def log_message(self,*args):pass
        def send(self,status,body,content_type='text/plain; charset=utf-8'):
            if isinstance(body,str):body=body.encode()
            self.send_response(status)
            self.send_header('Content-Type',content_type)
            self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'")
            self.end_headers()
            if self.command!='HEAD':self.wfile.write(body)

        def do_GET(self):
            try:
                host=urlsplit('http://'+self.headers.get('Host','')).hostname
                if host not in (address,'localhost','127.0.0.1') or ipaddress.ip_address(self.client_address[0]) not in allowed_network:
                    self.send(403,'Hotspot library access only.');return
                parsed=urlsplit(self.path);path=unquote(parsed.path)
                if parsed.scheme or parsed.netloc or len(self.path)>2048 or '\\' in path or '..' in PurePosixPath(path).parts:
                    self.send(404,'Not found.');return
                local={'/':('hotspot.html','text/html; charset=utf-8'),'/portal.js':('hotspot.js','text/javascript; charset=utf-8')}
                if path in local:
                    name,kind=local[path];self.send(200,(assets/name).read_bytes(),kind);return
                allowed=(path in ('/style.css','/reader.js','/api/stats','/api/documents','/api/search')
                    or path.startswith('/api/document/') and path[len('/api/document/'):] in ids
                    or path.startswith('/read/') and path[len('/read/'):] in ids
                    or path.startswith('/files/') and path[len('/files/'):] in files
                    or path.startswith('/vendor/pdfjs/'))
                if not allowed:self.send(404,'Not found.');return
                self.proxy(self.path,path)
            except (BrokenPipeError,ConnectionResetError):pass
            except (OSError,ValueError,http.client.HTTPException):
                self.send(502,'The local library is temporarily unavailable.')

        def proxy(self,target,path):
            upstream=http.client.HTTPConnection('127.0.0.1',upstream_port,timeout=30)
            try:
                headers={}
                if self.headers.get('Range'):headers['Range']=self.headers['Range']
                upstream.request('GET',target,headers=headers)
                response=upstream.getresponse()
                if path=='/api/stats' and response.status==200:
                    data=json.loads(response.read());data.pop('engine',None)
                    self.send(200,json.dumps(data),'application/json; charset=utf-8');return
                self.send_response(response.status)
                for name in ('Content-Type','Content-Length','Accept-Ranges','Content-Range','Cache-Control',
                             'X-Content-Type-Options','Referrer-Policy','Content-Security-Policy'):
                    if response.getheader(name) is not None:self.send_header(name,response.getheader(name))
                self.end_headers()
                if self.command!='HEAD':
                    while True:
                        block=response.read(65536)
                        if not block:break
                        self.wfile.write(block)
            finally:upstream.close()

        do_HEAD=do_GET
        def do_POST(self):self.send(403,'This shared library is read-only.')
        do_PUT=do_POST
        do_DELETE=do_POST
        do_PATCH=do_POST
    return Handler


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--address',default='10.79.0.1')
    parser.add_argument('--port',default=8080,type=int)
    args=parser.parse_args()
    server=ThreadingHTTPServer((args.address,args.port),application(address=args.address))
    server.daemon_threads=True
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
