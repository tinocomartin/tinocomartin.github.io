---
layout: page
title: Contacto
permalink: /contacto/
antetitulo: "Redes y opiniones"
clase: "prose is-center"
description: "Escribe a José Antonio Tinoco Martín, sigue su trabajo en redes y deja tu opinión sobre sus fotografías."
redirect_from:
  - /opiniones/
---
{% assign redes = site.redes | where_exp: "r", "r.url != ''" %}

{% if redes.size > 0 %}
<p>Puedes seguir mi trabajo y escribirme a través de mis redes:</p>

<ul class="social-list">
{%- for r in redes %}
<li><a href="{{ r.url }}" target="_blank" rel="noopener">{{ r.nombre }}</a></li>
{%- endfor %}
</ul>
{% else %}
<p>Muy pronto encontrarás aquí los enlaces a mis perfiles en redes sociales, donde podrás seguir mi trabajo y escribirme.</p>
{% endif %}

<section class="opiniones" id="opiniones">
<h2>Opiniones</h2>
<p>¿Qué te han parecido las fotografías? Escribe aquí lo que quieras compartir: lo que te ha gustado, lo que cambiarías o la historia de un lugar que conozcas.</p>
<div class="opiniones-caja">
<div data-disfora-comments></div>
<p class="opiniones-aviso">Los comentarios se publican después de revisarlos. Al enviar uno, tu nombre y el contenido del mensaje se guardan en el servicio Disfora.</p>
</div>
</section>

<script src="/js/cierra-panel.js"></script>
<script src="https://disfora.com/public/disfora.js" async></script>
