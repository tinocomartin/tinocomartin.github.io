#!/usr/bin/env python3
"""Vigila la web sin modificar nada.

  python3 tools/comprobar_web.py _site           web recién compilada: enlaces rotos y código ajeno
  python3 tools/comprobar_web.py --vivo          web publicada: responde, HTTPS, certificado y código ajeno
  python3 tools/comprobar_web.py --fotos A B     fotos originales borradas o cambiadas entre dos versiones
"""
import os, re, socket, ssl, subprocess, sys, time, urllib.error, urllib.request
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlparse

WEB = "https://tinocomartin.com"
PERMITIDO = {"/contacto/": {"disfora.com"}, "/admin/": {"unpkg.com"}}  # código externo admitido, y solo ahí
MAX_FOTOS = 5  # más originales borrados o cambiados de golpe = aviso
fallos = []
avisos = []  # no ponen la tarea en rojo


class Pagina(HTMLParser):
    def __init__(self, texto):
        super().__init__()
        self.enlaces, self.codigo, self.redirige = [], [], []
        self.feed(texto)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "iframe", "embed") and a.get("src"):
            self.codigo.append(a["src"])
        if tag == "object" and a.get("data"):
            self.codigo.append(a["data"])
        if tag == "a" and "gallery-item" in (a.get("class") or "") and a.get("data-alt", "") == a.get("data-titulo", ""):
            avisos.append(f"Foto sin texto ALT: {a.get('data-titulo')}")
        if tag == "form" and a.get("action"):
            self.codigo.append(a["action"])
        if tag == "meta" and (a.get("http-equiv") or "").lower() == "refresh":
            self.redirige.append((a.get("content") or "").split("url=")[-1].strip())
        for k in ("href", "src", "data-full", "data-m", "data-l"):
            if a.get(k):
                self.enlaces.append(a[k])
        for s in (a.get("srcset") or "").split(","):
            if s.strip():
                self.enlaces.append(s.split()[0])


def codigo_ajeno(ruta, pag):
    propio = urlparse(WEB).hostname
    for u in pag.codigo + pag.redirige:
        host = urlparse(urljoin(WEB + ruta, u)).hostname
        if host != propio and host not in PERMITIDO.get(ruta, set()):
            fallos.append(f"Código o redirección no autorizados en {ruta}: {host}")


def compilada(raiz):
    n = 0
    existe = lambda r: any(os.path.isfile(raiz + r + s) for s in ("", "index.html", "/index.html", ".html"))
    for d, _, fs in os.walk(raiz):
        for f in fs:
            if not f.endswith(".html"):
                continue
            n += 1
            ruta = "/" + os.path.relpath(os.path.join(d, f), raiz).replace("index.html", "")
            with open(os.path.join(d, f), encoding="utf-8") as h:
                pag = Pagina(h.read())
            codigo_ajeno(ruta, pag)
            for u in pag.enlaces:
                p = urlparse(urljoin(WEB + ruta, u))
                if p.hostname == urlparse(WEB).hostname and not existe(unquote(p.path)):
                    fallos.append(f"Enlace roto en {ruta}: {unquote(p.path)}")
    if n < 100:
        fallos.append(f"Solo se han compilado {n} páginas")
    print(n, "páginas revisadas")


def pedir(url):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "comprobar-web"}), timeout=30) as r:
                return r.status, r.geturl(), r.read()
        except urllib.error.HTTPError as e:
            if e.code < 500:
                return e.code, url, b""
        except OSError:
            pass
        time.sleep(10)
    return 0, url, b""


def viva():
    _, _, mapa = pedir(WEB + "/sitemap.xml")
    urls = re.findall(r"<loc>(.*?)</loc>", mapa.decode("utf-8", "replace"))
    if len(urls) < 100:
        fallos.append(f"El mapa del sitio solo tiene {len(urls)} direcciones")
    fotos = [u for u in urls if re.search(r"/(nocturna|paisaje|vehiculos)/.", u)]
    for u in [x for x in urls if x not in fotos] + fotos[::20] + [WEB + "/admin/"]:
        estado, _, cuerpo = pedir(u)
        if estado != 200:
            fallos.append(f"{u} responde {estado or 'sin conexión'}")
        else:
            codigo_ajeno(urlparse(u).path, Pagina(cuerpo.decode("utf-8", "replace")))
    host = urlparse(WEB).hostname
    if not pedir(f"http://{host}/")[1].startswith("https://"):
        fallos.append("La dirección http:// no lleva a https://")
    try:
        with socket.create_connection((host, 443), 30) as s, ssl.create_default_context().wrap_socket(s, server_hostname=host) as t:
            dias = (ssl.cert_time_to_seconds(t.getpeercert()["notAfter"]) - time.time()) / 86400
        print(f"Certificado: {dias:.0f} días")
        if dias < 10:
            fallos.append(f"El certificado caduca en {dias:.0f} días")
    except OSError as e:
        fallos.append(f"Certificado: {e}")


def fotos(a, b):
    r = subprocess.run(["git", "-c", "core.quotepath=off", "diff", "--no-renames", "--diff-filter=DM", "--name-status", a, b, "--",
                        "assets/nocturna", "assets/paisaje", "assets/vehiculos", "assets/portada/portada.jpg"],
                       capture_output=True, text=True, check=True).stdout.splitlines()
    for x in r:
        print("Original", {"D": "borrado:", "M": "cambiado:"}[x[0]], x[2:])
    if len(r) > MAX_FOTOS:
        fallos.append(f"{len(r)} fotos originales borradas o cambiadas de golpe")
    print(len(r), "originales afectados")


if __name__ == "__main__":
    if sys.argv[1] == "--vivo":
        viva()
    elif sys.argv[1] == "--fotos":
        fotos(*sys.argv[2:4])
    else:
        compilada(sys.argv[1].rstrip("/"))
    for a in sorted(set(avisos)):
        print("::warning::" + a)
    for f in sorted(set(fallos)):
        print("::error::" + f)
    sys.exit(bool(fallos))
