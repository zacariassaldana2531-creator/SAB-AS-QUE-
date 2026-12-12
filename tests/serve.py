"""Servidor local para las pruebas: sirve el repositorio con las mismas cabeceras
que define vercel.json, para que las pruebas detecten errores de la política de seguridad (CSP).
Uso: python3 tests/serve.py PUERTO [RAIZ]"""
import sys, os, re, json, http.server, functools
port = int(sys.argv[1]); root = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), '..'))
rules = []
try:
    for h in json.load(open(os.path.join(root, 'vercel.json'))).get('headers', []):
        rules.append((re.compile('^' + h['source'].replace('(.*)', '(.*)') + '$'), h['headers']))
except FileNotFoundError:
    pass
class H(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        path = self.path.split('?')[0]
        for rx, hs in rules:
            if rx.match(path):
                for x in hs:
                    if x['key'] != 'Strict-Transport-Security':
                        self.send_header(x['key'], x['value'].replace(' upgrade-insecure-requests', ''))
        super().end_headers()
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(H, directory=root)).serve_forever()
