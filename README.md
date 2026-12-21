# Capturando la Luz

Web de fotografía de José Antonio Tinoco Martín — https://tinocomartin.com
Hecha con Jekyll y publicada con GitHub Pages (dominio en Cloudflare).

## Publicar

Las fotos y las entradas se publican desde el panel; no hace falta tocar este repositorio.
Como alternativa está el editor de https://tinocomartin.com/admin/ (Sveltia CMS).

## Qué hace la web sola

- Al subir una foto a `assets/nocturna/`, `assets/paisaje/`, `assets/vehiculos/` o `assets/blog/` se crean sus versiones ligeras,
  convertidas a sRGB (`tools/generar_imagenes.py`). El original no se modifica. No edites a mano `assets/thumbs/` ni `assets/resp/`.
- Para cambiar la foto de la portada basta con sustituir `assets/portada/portada.jpg`: el resto de tamaños se rehace.
- Cada foto tiene su página (`fotos/`), creada desde `_data/relatos-*.yml` (`tools/generar_paginas_fotos.py`).

## Diseño

- Tipografías alojadas en `assets/fonts/` (licencia OFL): Didot / Bodoni Moda para títulos y textos, Jost para menú y etiquetas.
- Colores en variables al principio de `css/style.css`. El modo oscuro sigue al dispositivo.
