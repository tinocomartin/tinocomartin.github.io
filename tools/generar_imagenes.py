#!/usr/bin/env python3
"""Crea y mantiene las versiones ligeras de las fotos. Los originales NUNCA se modifican.

- assets/thumbs/<carpeta>/<foto>.jpg          miniatura (1000 px)
- assets/resp/<carpeta>/<foto>.1200.webp      móvil
- assets/resp/<carpeta>/<foto>.2000.webp      pantallas normales
- assets/portada/portada-{1200,1800,2400}.webp y portada-1200.jpg, a partir de assets/portada/portada.jpg

Color: el original puede venir en ProPhoto, Adobe RGB, Display P3… Antes de reducirlo se CONVIERTE a sRGB,
que es lo que entiende cualquier pantalla. Quitar el perfil sin convertir deja las fotos apagadas.
Autoría: cada versión lleva dentro el nombre del autor y el aviso de derechos (nunca GPS ni otros datos).

tools/imagenes.json guarda la huella de cada original: si se sustituye una foto conservando su nombre,
sus versiones se rehacen. Uso: python3 tools/generar_imagenes.py [--todo]
"""
import hashlib, io, json, os, sys
from PIL import Image, ImageCms, ImageOps

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARPETAS = ("nocturna", "paisaje", "vehiculos", "blog")
EXT = (".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff")
SRGB = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB"))
BPC = getattr(ImageCms.Flags, "BLACKPOINTCOMPENSATION", 0x2000)
MANIFIESTO = os.path.join(RAIZ, "tools", "imagenes.json")

EXIF = Image.Exif()
EXIF[0x013B] = "José Antonio Tinoco Martín".encode("utf-8").decode("latin-1")  # Artist
EXIF[0x8298] = "© José Antonio Tinoco Martín · tinocomartin.com".encode("utf-8").decode("latin-1")  # Copyright


def abrir(ruta):
    """Foto derecha, en RGB y convertida a sRGB."""
    im = ImageOps.exif_transpose(Image.open(ruta))
    perfil = im.info.get("icc_profile")
    if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info:
        rgba = im.convert("RGBA")
        im = Image.new("RGB", rgba.size, "white")
        im.paste(rgba, mask=rgba.getchannel("A"))
    if perfil:
        origen = ImageCms.ImageCmsProfile(io.BytesIO(perfil))
        if im.mode not in ("RGB", "CMYK", "L"):
            im = im.convert("RGB")
        im = ImageCms.profileToProfile(im, origen, SRGB, renderingIntent=1, outputMode="RGB", flags=BPC)
    im = im.convert("RGB")
    im.info.clear()
    return im


def guardar(im, lado, ruta, calidad):
    v = im.copy()
    if max(v.size) > lado:
        v.thumbnail((lado, lado), Image.LANCZOS, reducing_gap=None)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    tmp = ruta + ".tmp"
    if ruta.endswith(".jpg"):
        v.save(tmp, "JPEG", quality=calidad, progressive=True, optimize=True, exif=EXIF)
    else:
        v.save(tmp, "WEBP", quality=calidad, method=6, exif=EXIF)
    os.replace(tmp, ruta)


def salidas(carpeta, nombre):
    return [
        (1000, f"assets/thumbs/{carpeta}/{nombre}.jpg", 82),
        (1200, f"assets/resp/{carpeta}/{nombre}.1200.webp", 88),
        (2000, f"assets/resp/{carpeta}/{nombre}.2000.webp", 90),
    ]


def main():
    todo = "--todo" in sys.argv
    try:
        with open(MANIFIESTO, encoding="utf-8") as f:
            antes = json.load(f)
    except (OSError, ValueError):
        antes = {}
    ahora, fallos, validas = {}, [], set()
    trabajos = [
        (f"assets/{c}/{n}", salidas(c, n))
        for c in CARPETAS if os.path.isdir(os.path.join(RAIZ, "assets", c))
        for n in sorted(os.listdir(os.path.join(RAIZ, "assets", c))) if n.lower().endswith(EXT)
    ]
    if os.path.exists(os.path.join(RAIZ, "assets/portada/portada.jpg")):
        trabajos.append(("assets/portada/portada.jpg", [
            (2400, "assets/portada/portada-2400.webp", 82), (1800, "assets/portada/portada-1800.webp", 82),
            (1200, "assets/portada/portada-1200.webp", 82), (1200, "assets/portada/portada-1200.jpg", 85)]))
    for origen, sal in trabajos:
        validas.update(s[1] for s in sal)
        ruta = os.path.join(RAIZ, origen)
        with open(ruta, "rb") as f:
            huella = hashlib.sha256(f.read()).hexdigest()[:16]
        ahora[origen] = huella
        faltan = [s for s in sal if todo or antes.get(origen) != huella or not os.path.exists(os.path.join(RAIZ, s[1]))]
        if not faltan:
            continue
        try:
            im = abrir(ruta)
            for lado, destino, calidad in faltan:
                guardar(im, lado, os.path.join(RAIZ, destino), calidad)
            print("Creadas las versiones de", origen)
        except Exception as e:  # una foto rota no debe impedir el resto
            ahora.pop(origen)
            fallos.append(f"{origen}: {e}")
    # Borrar versiones de fotos que ya no existen
    for base in ("thumbs", "resp"):
        for c in CARPETAS:
            d = os.path.join(RAIZ, "assets", base, c)
            for n in os.listdir(d) if os.path.isdir(d) else []:
                rel = f"assets/{base}/{c}/{n}"
                if rel not in validas:
                    os.remove(os.path.join(RAIZ, rel))
                    print("Borrada versión huérfana", rel)
    with open(MANIFIESTO, "w", encoding="utf-8") as f:
        json.dump(ahora, f, ensure_ascii=False, indent=0, sort_keys=True)
        f.write("\n")
    for x in fallos:
        print("::warning::No se pudo procesar", x)


if __name__ == "__main__":
    main()
