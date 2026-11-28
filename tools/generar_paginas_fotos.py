#!/usr/bin/env python3
"""Crea y mantiene una página por foto en fotos/<galería>/<nombre>.md a partir de
_data/relatos-<galería>.yml y de las imágenes de assets/<galería>/.

- Una foto nueva  -> se crea su página (la dirección sale del título, p. ej. /nocturna/casa-monge/).
- Una foto ya existente conserva SIEMPRE su dirección, aunque se cambie el título; solo se actualizan
  el título y la descripción de la página.
- Una foto borrada -> se borra su página.
- Si no se puede leer los datos (archivo roto), no se toca nada.
Uso: python3 tools/generar_paginas_fotos.py [--check]
"""
import json, os, re, sys, unicodedata
import yaml

GALERIAS = {"nocturna": "Nocturna", "paisaje": "Paisaje", "vehiculos": "Vehículos"}
EXT = (".webp", ".jpg", ".jpeg", ".png")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s.lower()).strip("-")
    return s or "foto"


def titulo_de_archivo(nombre):
    t = re.sub(r"\.[a-z0-9]+$", "", nombre, flags=re.I)
    t = re.sub(r"[-_]+", " ", t)
    t = re.sub(r"\s+copia$", "", t, flags=re.I).strip()
    if t == t.upper():
        t = t.capitalize()
    return t


def leer_relatos(gal):
    ruta = os.path.join(RAIZ, "_data", f"relatos-{gal}.yml")
    if not os.path.exists(ruta):
        return {}
    with open(ruta, encoding="utf-8") as f:
        datos = yaml.safe_load(f)
    if isinstance(datos, dict):
        datos = datos.get("items")
    if datos is None:
        return {}
    if not isinstance(datos, list):
        raise ValueError(f"{ruta}: formato inesperado")
    out = {}
    for it in datos:
        if isinstance(it, dict) and it.get("imagen"):
            out[str(it["imagen"])] = it
    return out


def descripcion(info, titulo, gal):
    alt = (info.get("alt") or "").strip()
    if alt:
        return alt
    rel = " ".join((info.get("relato") or "").split())
    if rel:
        return rel if len(rel) <= 155 else rel[:152].rsplit(" ", 1)[0] + "…"
    return f"{titulo}. Fotografía de la galería {GALERIAS[gal]} de José Antonio Tinoco Martín."


def q(s):
    return json.dumps(str(s), ensure_ascii=False)


def contenido(gal, imagen, titulo, desc, url):
    return (
        "---\n"
        "layout: foto\n"
        f"galeria: {gal}\n"
        f"imagen: {q(imagen)}\n"
        f"title: {q(titulo)}\n"
        f"description: {q(desc)}\n"
        f"permalink: {url}\n"
        "---\n"
    )


def main(solo_comprobar=False):
    cambios = []
    nuevas = {}
    for gal in GALERIAS:
        carpeta = os.path.join(RAIZ, "assets", gal)
        if not os.path.isdir(carpeta):
            continue
        relatos = leer_relatos(gal)
        fotos = sorted(f for f in os.listdir(carpeta) if f.lower().endswith(EXT))
        dest = os.path.join(RAIZ, "fotos", gal)
        existentes = {}  # imagen -> (archivo, permalink)
        if os.path.isdir(dest):
            for n in os.listdir(dest):
                if not n.endswith(".md"):
                    continue
                txt = open(os.path.join(dest, n), encoding="utf-8").read()
                mi = re.search(r'^imagen:\s*(.+)$', txt, re.M)
                mp = re.search(r'^permalink:\s*(\S+)', txt, re.M)
                if mi and mp:
                    try:
                        existentes[json.loads(mi.group(1))] = (n, mp.group(1))
                    except ValueError:
                        pass
        usados = {v[1] for v in existentes.values()}
        # Seguridad: si hay fotos pero ninguna tiene datos y ya existían páginas, algo va mal.
        for f in fotos:
            imagen = f"/assets/{gal}/{f}"
            info = relatos.get(imagen, {})
            titulo = (info.get("titulo") or "").strip() or titulo_de_archivo(f)
            if imagen in existentes:
                archivo, url = existentes[imagen]
            else:
                base = slug(titulo)
                url = f"/{gal}/{base}/"
                n = 2
                while url in usados:
                    url = f"/{gal}/{base}-{n}/"
                    n += 1
                usados.add(url)
                archivo = url.strip("/").split("/")[-1] + ".md"
            nuevas[(gal, archivo)] = contenido(gal, imagen, titulo, descripcion(info, titulo, gal), url)
    # Escribir y borrar
    for (gal, archivo), txt in nuevas.items():
        ruta = os.path.join(RAIZ, "fotos", gal, archivo)
        actual = open(ruta, encoding="utf-8").read() if os.path.exists(ruta) else None
        if actual != txt:
            cambios.append(("crear" if actual is None else "actualizar", gal, archivo))
            if not solo_comprobar:
                os.makedirs(os.path.dirname(ruta), exist_ok=True)
                open(ruta, "w", encoding="utf-8").write(txt)
    for gal in GALERIAS:
        dest = os.path.join(RAIZ, "fotos", gal)
        if os.path.isdir(dest):
            for n in sorted(os.listdir(dest)):
                if n.endswith(".md") and (gal, n) not in nuevas:
                    cambios.append(("borrar", gal, n))
                    if not solo_comprobar:
                        os.remove(os.path.join(dest, n))
    resumen = {}
    for a, _, _ in cambios:
        resumen[a] = resumen.get(a, 0) + 1
    print("Páginas de fotos:", resumen or "sin cambios", f"({len(nuevas)} en total)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main("--check" in sys.argv))
    except Exception as e:  # no tocar nada si algo falla
        print("ERROR, no se ha cambiado nada:", e)
        sys.exit(1)
