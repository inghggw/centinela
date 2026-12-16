#!/usr/bin/env python3
"""Publica el boletín como página web: la vista que sí se le puede enviar a alguien.

    python3 -I tablero_publico.py --salida salida/tolima-2026 \
        --destino /var/www/publico/contratacion

Por qué no es `tablero_web.py` sin contraseña. Son tres documentos distintos y
la diferencia no es cosmética:

- `informe.md` y el tablero privado traen hipótesis, severidades, códigos de
  detector y nombres de personas naturales. Es la vista de trabajo de quien
  decide qué verificar. **No se publica nunca**: difundir una valoración propia
  sobre entidades identificadas es exactamente la línea que separa señalar un
  hecho de acusar a alguien.
- El boletín de `boletin.py` publica solo campos del dataset oficial, con lista
  blanca, sin severidades ni hipótesis, con la consulta que reproduce cada
  punto y un encabezado que dice expresamente que nada ahí afirma
  irregularidad. Esa es la pieza publicable, y ya pasa por `revisar-escrito.py`.
- Esto es lo único que falta: ese mismo boletín servido como página, para poder
  mandar un enlace a quien ejerce control político en vez de un archivo adjunto
  que nadie abre.

Así que este programa no decide qué publicar. `boletin.py` ya lo decidió, y aquí
solo se renderiza. Lo que sí hace, y es la razón de que exista en vez de un
`pandoc` suelto en el cron:

1. **Audita antes de escribir.** Compara el HTML final contra los expedientes y
   aborta si aparece el nombre o el documento de cualquier persona natural. Una
   página abierta es irrevocable en la práctica: para cuando alguien avisa, ya
   está copiada. La verificación va antes de publicar, no después.
2. **Corre el auditor de escritos** (`revisar-escrito.py --publico`) y aborta si
   falla. El mismo filtro que se aplica a lo que se manda por correo.
3. **Fecha visible.** La página dice de qué corrida es. Una página abierta que
   muestra datos viejos sin decirlo es una afirmación falsa frente a terceros.
4. **Renderiza las alertas desde el JSON, no desde el Markdown.** La prosa
   —encabezado, advertencia, glosario, cómo verificar, qué puede hacer el
   lector— sale del Markdown por `pandoc`, igual que antes. Los puntos salen de
   `registro()` en `boletin.py`, que pasa por **la misma lista blanca `CAMPOS`**
   que el Markdown: la página no puede enseñar un campo que el boletín no
   enseñe. Eso permite tarjetas con buscador, filtros y orden sin abrir una
   segunda puerta de salida con otras reglas. Para que un cambio de títulos en
   `boletin.py` no se trague puntos en silencio, al final se cuenta: si las
   tarjetas renderizadas no son exactamente las del JSON, aborta.

Sobre el diseño, que aquí es una decisión de fondo y no de gusto: la página
**no puede parecer un expediente de escándalo**. Se quitaron las severidades a
propósito, así que tampoco vuelven disfrazadas de color. No hay rojo, no hay
semáforo, no hay ranking de entidades «peores». El único acento fuerte es el
plazo que sigue corriendo, que habla de tiempo y no de culpa. Todo lo
interactivo es progresivo: sin JavaScript se ven todas las tarjetas y la página
sigue sirviendo para leer e imprimir.
"""
import argparse
import glob
import html
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from datetime import datetime, timedelta, timezone

BASE = os.path.dirname(os.path.abspath(__file__))
BOGOTA = timezone(timedelta(hours=-5))

RE_NIT_EMPRESA = re.compile(r"[89]\d{8,9}")
RE_H3 = re.compile(r'<h3\b[^>]*\bid="([^"]+)"[^>]*>(.*?)</h3>', re.S)
RE_ETIQUETAS = re.compile(r"<[^>]+>")

# Los títulos que `boletin.py` usa para agrupar los puntos. El valor es el grupo
# interno, que también es el que clasifica cada registro del JSON.
GRUPOS = {
    "Alertas sobre procesos cuyo plazo de ofertas sigue corriendo": "abiertos",
    "Alertas sobre procesos cerrados que todavía no se han adjudicado": "sin_adjudicar",
    "Otras alertas de riesgo": "resto",
}
ETIQUETA_GRUPO = {
    "abiertos": "Plazo de ofertas abierto",
    "sin_adjudicar": "Cerrado, sin adjudicar",
    "resto": "Plazo vencido o contrato firmado",
}

CSS = """
/* Pensada para leerse en un portátil de oficina y en el teléfono de alguien de
   setenta años: base de 18px, interlineado alto, nada interactivo por debajo
   de 44px de alto, y ningún texto por debajo de 0.95rem salvo lo decorativo.
   La página usa todo el ancho, pero el texto corrido no: una línea de 200
   caracteres se pierde al saltar de renglón, y eso cuesta más a quien lee más
   despacio. Ancho completo para tarjetas y cifras; medida corta para prosa. */
*{box-sizing:border-box}
[hidden]{display:none!important}
:root{
 --tinta:#14181d; --papel:#fff; --suave:#4a5560; --linea:#d7dde3;
 --azul:#0a528f; --azul-claro:#eef5fb; --ambar:#a97c0a; --ambar-claro:#fdf6e3;
 --tarjeta:#fff; --sombra:0 1px 2px rgba(16,24,40,.07),0 2px 6px rgba(16,24,40,.07);
 --radio:12px; --medida:62rem; --toque:2.75rem;
}
html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
/* Red de seguridad para lo que venga del Markdown y no controlo: una tabla
   ancha o una URL larga del boletin no deben empujar el ancho de la pagina.
   Sin `overflow-x:hidden` en html ni en body: eso tapa el sintoma y ademas
   rompe el `position:sticky` de la barra de filtros. Se corrigen las causas. */
img,table,iframe{max-width:100%}
table{display:block;overflow-x:auto}
body{max-width:92rem;margin:0 auto;padding:0 1.5rem 5rem;
     font:18px/1.7 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;
     color:var(--tinta);background:var(--papel)}

/* Medida de lectura. Solo para texto corrido: las rejillas de abajo se
   quedan con todo el ancho. */
p,ul,ol,pre,footer,.nota-metrica,.corrida,details.tecnica{max-width:var(--medida)}
/* Los títulos y el recuadro de advertencia pueden ir más anchos: son cortos o
   se leen de una vez. Lo que no se ensancha es el párrafo largo, porque una
   línea de 120 caracteres se pierde al saltar de renglón y eso penaliza
   justo a quien lee más despacio. */
blockquote{max-width:74rem}
h1{font-size:2.5rem;line-height:1.15;margin:0 0 .6rem;letter-spacing:-.025em}
h2{font-size:1.55rem;margin:3rem 0 .8rem;padding-bottom:.4rem;
   border-bottom:3px solid var(--azul);scroll-margin-top:7rem;max-width:74rem}
h3{font-size:1.15rem;margin:2rem 0 .5rem;line-height:1.4;scroll-margin-top:7rem}
p{margin:.9rem 0}
ul{padding-left:1.4rem} li{margin:.5rem 0}
hr{border:0;border-top:1px solid var(--linea);margin:2.8rem 0}
a{color:var(--azul);text-underline-offset:.2em}
a:focus-visible,button:focus-visible,select:focus-visible,input:focus-visible,
summary:focus-visible{outline:3px solid var(--azul);outline-offset:2px;border-radius:4px}
code{background:#eef1f4;padding:.12rem .35rem;border-radius:4px;font-size:.92em;
     word-break:break-all}
pre{background:#f4f6f8;border:1px solid var(--linea);border-radius:8px;padding:1rem;
    overflow-x:auto;font-size:.95rem;margin:.8rem 0;line-height:1.5}
pre code{background:none;padding:0;word-break:normal}
blockquote{border-left:5px solid var(--azul);background:var(--azul-claro);margin:1.8rem 0;
           padding:1.1rem 1.3rem;font-size:1rem;border-radius:0 8px 8px 0}
blockquote p:first-child{margin-top:0} blockquote p:last-child{margin-bottom:0}
.aviso{border-left:5px solid var(--ambar);background:var(--ambar-claro);padding:1rem 1.1rem;
       margin:1.5rem 0;font-size:1rem;border-radius:0 8px 8px 0;max-width:var(--medida)}

/* ---- encabezado ---- */
.hero{padding:2.5rem 0 .5rem}
.kicker{font-size:.95rem;letter-spacing:.08em;text-transform:uppercase;
        color:var(--azul);font-weight:700;margin:0 0 .6rem}
.corrida{color:var(--suave);font-size:1rem;margin:.3rem 0 0}
.corrida b{font-weight:650;color:var(--tinta)}

/* ---- cifras ---- */
/* El `min(...,100%)` no es adorno: `minmax(16rem,1fr)` a secas obliga a la
   columna a medir 16rem aunque la pantalla mida menos, y entonces la pagina
   entera se vuelve mas ancha que el telefono y aparece scroll horizontal.
   Con min() la columna cede cuando no cabe. Va en las tres rejillas. */
.metricas{display:grid;gap:1rem;margin:2rem 0 .8rem;
          grid-template-columns:repeat(auto-fit,minmax(min(16rem,100%),1fr))}
.m{background:var(--tarjeta);border:1px solid var(--linea);border-radius:var(--radio);
   padding:1.2rem 1.25rem}
.m .n{display:block;font-size:2.2rem;font-weight:700;line-height:1.1;
      letter-spacing:-.025em;font-variant-numeric:tabular-nums}
.m .l{display:block;font-size:1rem;color:var(--suave);margin-top:.35rem;line-height:1.45}
.m.acento{border-color:var(--ambar);background:var(--ambar-claro);border-width:2px}
.m.acento .n{color:#8a6208}
.nota-metrica{font-size:.98rem;color:var(--suave);margin:.5rem 0 0}

/* ---- gráfico de tipos ---- */
.grafico{margin:1.8rem 0 0;display:grid;gap:.6rem;
         grid-template-columns:repeat(auto-fit,minmax(min(27rem,100%),1fr))}
.barra.vacia{opacity:.45}
.barra{display:grid;gap:.35rem;background:none;border:2px solid transparent;
       padding:.5rem .6rem;text-align:left;font:inherit;color:inherit;
       border-radius:10px;cursor:default;width:100%;min-height:var(--toque)}
html.js .barra{cursor:pointer}
html.js .barra:hover{background:var(--azul-claro)}
.barra .et{font-size:1rem;line-height:1.35}
.barra .riel{display:flex;align-items:center;gap:.8rem}
.barra .pista{flex:1;height:.85rem;background:#e4e9ee;border-radius:999px;overflow:hidden}
.barra .pista i{display:block;height:100%;background:var(--azul);border-radius:999px;
                transition:width .18s}
.barra .c{font-size:1.05rem;font-weight:650;color:var(--tinta);
          font-variant-numeric:tabular-nums;min-width:2.2rem;text-align:right}
.barra[aria-pressed="true"]{background:var(--azul-claro);border-color:var(--azul)}

/* ---- controles ---- */
/* Solo la fila de buscador y desplegables se queda pegada arriba. Las
   pastillas de tipo, el aviso y el conteo bajan al flujo normal.
   El motivo es duro: un elemento `sticky` mas alto que la ventana se clava y
   la pagina deja de poder desplazarse como es debido. Con las pastillas
   dentro, esta barra medi­a el 109% de la pantalla en un telefono de 390px y
   el 127% en uno de 360: el scroll se cortaba. */
.controles,.filtros-tipo{display:none}
html.js .controles{display:block;position:sticky;top:0;z-index:20;
  margin:2rem 0 0;padding:1rem 0 .9rem;background:var(--papel);
  border-bottom:2px solid var(--linea)}
html.js .filtros-tipo{display:block;margin:0 0 1.2rem}
/* Pantalla estrecha o baja: nada pegado. Por debajo de 40rem los tres
   controles se apilan y la barra pasa de 112px a 347px, que en un telefono es
   casi la mitad de lo que se ve; y en una ventana de menos de 704px de alto
   pasa lo mismo aunque sea ancha. */
@media (max-width:40rem),(max-height:44rem){
 html.js .controles{position:static;border-bottom-width:1px}
}
.fila{display:flex;gap:.8rem;flex-wrap:wrap;align-items:flex-end}

/* El buscador tiene que parecer un buscador antes de que nadie lea nada:
   etiqueta visible encima, lupa dentro, caja alta y borde marcado. Un input
   gris sin nada alrededor se lee como un campo de formulario cualquiera. */
.buscador{flex:1 1 min(24rem,100%);display:flex;flex-direction:column;gap:.3rem;
          min-width:0;max-width:100%}
.buscador>span{font-size:.98rem;font-weight:650;color:var(--tinta)}
.caja-busca{position:relative;display:flex;align-items:center}
.caja-busca svg{position:absolute;left:.85rem;width:1.3rem;height:1.3rem;
                pointer-events:none;color:var(--suave);flex:none}
.caja-busca input{width:100%;height:3.1rem;padding:0 3rem 0 2.9rem;font:inherit;
  font-size:1.05rem;border:2px solid #b9c3cd;border-radius:999px;
  background:var(--tarjeta);color:inherit}
.caja-busca input::placeholder{color:#78838e}
.caja-busca input:focus{border-color:var(--azul);outline:3px solid var(--azul);
                        outline-offset:1px}
.borrar-busca{position:absolute;right:.5rem;width:2.1rem;height:2.1rem;border:0;
  border-radius:50%;background:#e4e9ee;color:var(--tinta);font-size:1.15rem;
  line-height:1;cursor:pointer;display:flex;align-items:center;justify-content:center}
.borrar-busca:hover{background:#d2dae1}

.sel{display:flex;flex-direction:column;gap:.3rem;font-size:.98rem;font-weight:650;
     color:var(--tinta)}
select{height:3.1rem;padding:0 .8rem;font:inherit;font-size:1.02rem;
       border:2px solid #b9c3cd;border-radius:10px;background:var(--tarjeta);
       color:inherit;max-width:100%}
.chips{display:flex;gap:.55rem;flex-wrap:wrap;margin:1rem 0 0}
.chip{font:inherit;font-size:.98rem;line-height:1.3;padding:.55rem .95rem;cursor:pointer;
      min-height:var(--toque);border:2px solid var(--linea);border-radius:999px;
      background:var(--tarjeta);color:var(--suave);text-align:left}
.chip:hover{border-color:var(--azul);color:var(--azul)}
.chip[aria-pressed="true"]{background:var(--azul);border-color:var(--azul);color:#fff;
                           font-weight:650}
.chip.limpiar{border-style:dashed}
.filtro-activo{margin:.9rem 0 0;font-size:1.02rem;background:var(--azul-claro);
               border:2px solid #b9d3ea;border-radius:10px;padding:.8rem 1rem;
               color:#09406f;max-width:none}
.enlace{font:inherit;font-size:inherit;background:none;border:0;padding:.2rem 0;
        cursor:pointer;color:var(--azul);text-decoration:underline;font-weight:650}
.conteo{font-size:1.02rem;color:var(--suave);margin:.8rem 0 0;
        font-variant-numeric:tabular-nums;max-width:none}

/* ---- tarjetas ---- */
.grilla{display:grid;gap:1.2rem;margin:1.5rem 0 0;align-items:start;
        grid-template-columns:repeat(auto-fill,minmax(min(21.5rem,100%),1fr))}
.tarjeta{background:var(--tarjeta);border:1px solid var(--linea);border-radius:var(--radio);
         padding:1.3rem 1.35rem;box-shadow:var(--sombra);display:flex;
         flex-direction:column;gap:.65rem;scroll-margin-top:8rem}
.tarjeta[hidden]{display:none}
.tarjeta h3{margin:0;font-size:1.2rem;line-height:1.35;letter-spacing:-.01em;
            max-width:none}
.tarjeta h3 .ancla{color:var(--suave);text-decoration:none;font-weight:400;
                   margin-left:.3rem;opacity:0;transition:opacity .12s}
.tarjeta:hover h3 .ancla,.tarjeta h3 .ancla:focus{opacity:1}
.tarjeta h3 .ancla:hover{color:var(--azul)}
.ref{margin:0;font-size:.95rem;color:var(--suave);max-width:none}
.ref code{background:none;padding:0;font-size:1em;word-break:normal;
          overflow-wrap:anywhere}
.valor{margin:.2rem 0 0;font-size:1.75rem;font-weight:700;letter-spacing:-.025em;
       font-variant-numeric:tabular-nums;max-width:none;line-height:1.15}
.valor small{display:block;font-size:.85rem;font-weight:600;color:var(--suave);
             letter-spacing:.04em;text-transform:uppercase;margin-bottom:.1rem}
.campos{margin:.3rem 0 0;display:grid;gap:.35rem .9rem;font-size:1rem;
        grid-template-columns:minmax(0,max-content) minmax(min(9rem,45%),1fr)}
.campos dt{color:var(--suave)}
.campos dd{margin:0;word-break:break-word;font-weight:550}
.estado{display:inline-flex;align-items:center;gap:.4rem;font-size:.95rem;font-weight:650;
        padding:.4rem .8rem;border-radius:999px;border:2px solid var(--linea);
        color:var(--suave);align-self:flex-start}
.estado.abierto{background:var(--ambar-claro);border-color:var(--ambar);color:#7d5a06}
.pills{display:flex;flex-wrap:wrap;gap:.45rem;margin:.5rem 0 0;padding:0;list-style:none;
       max-width:none}
.pill{font-size:.95rem;line-height:1.35;padding:.45rem .85rem;border-radius:999px;
      background:var(--azul-claro);border:1px solid #b9d3ea;color:#09406f;
      text-decoration:none;display:inline-block}
.pill:hover{background:#dfecf7;text-decoration:underline}
.coincide{font-size:.95rem;color:var(--suave);margin:.2rem 0 0;max-width:none}
.t-pie{margin-top:auto;padding-top:.9rem;border-top:1px solid var(--linea);
       display:flex;flex-wrap:wrap;gap:.8rem;align-items:center;font-size:1rem}
.t-pie a{font-weight:650}
details.repro{width:100%;margin:.3rem 0 0}
details.repro summary{cursor:pointer;font-size:.98rem;color:var(--suave);
                      padding:.4rem 0;min-height:2.2rem}
details.repro summary:hover{color:var(--azul)}
.copiar{font:inherit;font-size:.95rem;padding:.5rem .9rem;border-radius:8px;cursor:pointer;
        min-height:2.5rem;border:2px solid var(--linea);background:var(--tarjeta);
        color:var(--suave)}
.copiar:hover{border-color:var(--azul);color:var(--azul)}
.vacio{grid-column:1/-1;color:var(--suave);font-size:1rem;padding:1rem 0;margin:0}
.seccion[hidden]{display:none}

/* ---- parte técnica plegada ---- */
details.tecnica{margin:3rem 0 0;border:2px solid var(--linea);border-radius:var(--radio);
                background:var(--tarjeta);padding:0 1.3rem}
details.tecnica>summary{cursor:pointer;list-style:none;padding:1.15rem 0;font-weight:700;
                        font-size:1.1rem;display:flex;align-items:baseline;gap:.7rem;
                        flex-wrap:wrap;min-height:var(--toque)}
details.tecnica>summary::-webkit-details-marker{display:none}
details.tecnica>summary::before{content:"\\203A";display:inline-block;font-size:1.5rem;
                                line-height:1;color:var(--azul);transition:transform .15s}
details.tecnica[open]>summary::before{transform:rotate(90deg)}
details.tecnica>summary small{font-weight:400;font-size:.98rem;color:var(--suave);
                              flex:1 1 16rem}
details.tecnica>summary:hover{color:var(--azul)}
details.tecnica h2{margin-top:0;border:0;padding:0;font-size:1.15rem}
details.tecnica>*:last-child{padding-bottom:1.2rem}

/* ---- volver arriba ---- */
.arriba{display:none}
html.js .arriba{display:block;position:fixed;right:1.2rem;bottom:1.2rem;z-index:30;
  min-height:var(--toque);padding:.7rem 1.1rem;font:inherit;font-size:1rem;font-weight:650;
  border:2px solid var(--linea);border-radius:999px;background:var(--tarjeta);
  color:var(--azul);cursor:pointer;box-shadow:var(--sombra)}
.arriba:hover{border-color:var(--azul)}
.arriba .corta{display:none}

footer{margin-top:4rem;padding-top:1.3rem;border-top:1px solid var(--linea);
       color:var(--suave);font-size:.98rem}

@media (max-width:40rem){
 body{padding:0 1rem 4rem;font-size:17px}
 h1{font-size:1.85rem}
 h2{font-size:1.3rem}
 .m .n{font-size:1.9rem}
 .grilla,.metricas,.grafico{grid-template-columns:1fr}
 html.js .controles{padding:.8rem 0}
 .fila{gap:.7rem}
 .buscador,.sel{flex:1 1 100%}
 select{width:100%}
 .chip{font-size:.95rem;padding:.5rem .8rem}
 /* En una pantalla estrecha, un boton flotante con texto largo tapa una
    linea entera de lo que se esta leyendo. Se queda solo con la flecha, con
    etiqueta accesible, y mantiene los 44px de area de toque. */
 .arriba{right:.7rem;bottom:.7rem;width:var(--toque);padding:0;
         display:flex;align-items:center;justify-content:center;font-size:1.3rem}
 .arriba .larga{display:none}
 .arriba .corta{display:inline}
 footer{padding-bottom:3.5rem}
}

@media (prefers-reduced-motion:reduce){
 html{scroll-behavior:auto}
 *{transition:none!important}
}

@media (prefers-color-scheme:dark){
 :root{--tinta:#eceff2;--papel:#121619;--suave:#a7b2bc;--linea:#333c45;
       --azul:#6fb3ec;--azul-claro:#17242f;--ambar:#d6a52a;--ambar-claro:#2a2416;
       --tarjeta:#1a1f24;--sombra:0 1px 3px rgba(0,0,0,.5)}
 a{color:#8cc5f5}
 code{background:#232a31} pre{background:#1a1f24}
 .m.acento .n{color:#e8c868}
 .barra .pista{background:#2a323a}
 .caja-busca input,select{border-color:#4a555f}
 .caja-busca input::placeholder{color:#96a2ac}
 .borrar-busca{background:#2a323a;color:#eceff2}
 .borrar-busca:hover{background:#3a444e}
 .pill{background:#17242f;border-color:#2f4a60;color:#9fcaef}
 .pill:hover{background:#1d2e3c}
 .chip[aria-pressed="true"]{color:#0b1015}
 .estado.abierto{color:#e8c868}
 .filtro-activo{border-color:#2f4a60;color:#9fcaef}
}

@media print{
 .controles,.grafico,.conteo,.arriba{display:none!important}
 body{max-width:none;font-size:11pt}
 h1,h2,h3,p,ul,blockquote,pre,footer{max-width:none}
 .tarjeta{break-inside:avoid;box-shadow:none;border:1px solid #999}
 .grilla{display:block}
 .tarjeta{margin:0 0 .8rem}
 details.repro{display:none}
 details.tecnica{border:1px solid #999}
}
"""

JS = """
(function(){
 var doc=document, raiz=doc.documentElement;
 raiz.className+=' js';
 doc.addEventListener('DOMContentLoaded', function(){
  var tarjetas=[].slice.call(doc.querySelectorAll('.tarjeta'));
  if(!tarjetas.length) return;
  var q=doc.getElementById('q'), orden=doc.getElementById('orden'),
      conteo=doc.getElementById('conteo'),
      chips=[].slice.call(doc.querySelectorAll('[data-filtro]')),
      limpiar=doc.getElementById('limpiar'),
      municipio=doc.getElementById('municipio'),
      departamento=doc.getElementById('departamento'),
      avisoFiltro=doc.getElementById('filtro-activo'),
      verTodo=doc.getElementById('ver-todo');
  var tipos={}, estados={};

  // Mismo criterio que el panel en Python: la cifra corta es para leerla de un
  // vistazo, el valor exacto sigue en cada tarjeta.
  function compacto(v){
   var cortes=[[1e12,'billones'],[1e9,'mil millones'],[1e6,'millones']];
   for(var i=0;i<cortes.length;i++){
    if(v>=cortes[i][0]){
     var n=(v/cortes[i][0]).toFixed(1).replace('.',',').replace(/,0$/,'');
     return '$'+n+' '+cortes[i][1];
    }
   }
   return '$'+Math.round(v).toLocaleString('es-CO');
  }
  function pon(id,txt){ var e=doc.getElementById(id); if(e) e.textContent=txt; }

  function normaliza(s){
   return (s||'').toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'');
  }
  function activos(obj){
   var r=[]; for(var k in obj){ if(obj[k]) r.push(k); } return r;
  }
  function aplicar(){
   var texto=normaliza(q.value).trim().split(/\\s+/).filter(Boolean),
       t=activos(tipos), e=activos(estados), visibles=0,
       mun=municipio?municipio.value:'', dep=departamento?departamento.value:'',
       ents={}, abiertas=0, suma=0;
   tarjetas.forEach(function(c){
    var busca=c.getAttribute('data-busca'),
        mis=c.getAttribute('data-alertas').split('|'),
        est=c.getAttribute('data-estado'), ok=true;
    if(texto.length) ok=texto.every(function(w){ return busca.indexOf(w)>=0; });
    if(ok&&t.length) ok=t.some(function(x){ return mis.indexOf(x)>=0; });
    if(ok&&e.length) ok=e.indexOf(est)>=0;
    if(ok&&mun) ok=(c.getAttribute('data-municipio')===mun);
    if(ok&&dep) ok=(c.getAttribute('data-departamento')===dep);
    c.hidden=!ok;
    if(ok){
     visibles++;
     ents[c.getAttribute('data-entidad')]=1;
     if(est==='abiertos') abiertas++;
     suma+=parseFloat(c.getAttribute('data-valor'))||0;
    }
   });
   // Las barras cuentan lo mismo que la lista. Si se quedaran con el total de
   // la corrida mientras el panel dice otra cosa, el lector tiene que adivinar
   // cual de las dos cifras responde a lo que acaba de filtrar.
   var porTipo={};
   tarjetas.forEach(function(c){
    if(c.hidden) return;
    c.getAttribute('data-alertas').split('|').forEach(function(x){
     if(x) porTipo[x]=(porTipo[x]||0)+1;
    });
   });
   var tope=0;
   for(var k in porTipo){ if(porTipo[k]>tope) tope=porTipo[k]; }
   [].forEach.call(doc.querySelectorAll('.barra'), function(b){
    var n=porTipo[b.getAttribute('data-valor')]||0,
        c=b.querySelector('.c'), i=b.querySelector('.pista i');
    if(c) c.textContent=n;
    if(i) i.style.width = (tope ? Math.max(n?4:0, Math.round(n*100/tope)) : 0)+'%';
    // Un tipo sin resultados bajo el filtro actual se atenua en vez de
    // desaparecer: sigue diciendo que ese patron existe y que aqui dio cero.
    b.className = n ? 'barra' : 'barra vacia';
   });
   pon('m-alertas', visibles);
   pon('m-entidades', Object.keys(ents).length);
   pon('m-abiertos', abiertas);
   pon('m-suma', suma?compacto(suma):'$0');
   var caja=doc.getElementById('m-abiertos-caja');
   if(caja) caja.hidden=(abiertas===0);
   if(avisoFiltro) avisoFiltro.hidden=!(mun && mun===avisoFiltro.getAttribute('data-defecto'));
   // Una sección sin tarjetas visibles se oculta entera, con su título y su
   // párrafo: dejar el encabezado solo hace creer que el filtro no corrió.
   [].forEach.call(doc.querySelectorAll('.grilla'), function(g){
    var n=[].slice.call(g.querySelectorAll('.tarjeta')).filter(function(c){return !c.hidden;}).length,
        el=g.previousElementSibling, bloque=[g];
    while(el && el.tagName!=='H2' && el.tagName!=='HR'){ bloque.push(el); el=el.previousElementSibling; }
    if(el && el.tagName==='H2') bloque.push(el);
    else bloque=[g];
    bloque.forEach(function(x){ x.hidden=(n===0); });
   });
   conteo.textContent = visibles===tarjetas.length
    ? visibles+' alertas'
    : visibles+' de '+tarjetas.length+' alertas en la corrida';
   limpiar.hidden = (visibles===tarjetas.length && !q.value);
  }
  function ordenar(){
   var modo=orden.value;
   [].forEach.call(doc.querySelectorAll('.grilla'), function(g){
    var hijos=[].slice.call(g.querySelectorAll('.tarjeta'));
    hijos.sort(function(a,b){
     var va=parseFloat(a.getAttribute('data-valor'))||0,
         vb=parseFloat(b.getAttribute('data-valor'))||0,
         da=parseFloat(a.getAttribute('data-dias')), db=parseFloat(b.getAttribute('data-dias'));
     if(modo==='valor-asc') return va-vb;
     if(modo==='entidad') return a.getAttribute('data-entidad').localeCompare(b.getAttribute('data-entidad'),'es');
     if(modo==='cierre'){
      if(isNaN(da)&&isNaN(db)) return vb-va;
      if(isNaN(da)) return 1;
      if(isNaN(db)) return -1;
      return da-db;
     }
     return vb-va;
    });
    hijos.forEach(function(h){ g.appendChild(h); });
   });
  }
  chips.forEach(function(ch){
   ch.addEventListener('click', function(){
    var grupo = ch.getAttribute('data-filtro')==='estado' ? estados : tipos,
        clave = ch.getAttribute('data-valor'),
        on = ch.getAttribute('aria-pressed')==='true';
    grupo[clave] = !on;
    [].forEach.call(doc.querySelectorAll('[data-valor="'+clave+'"]'), function(o){
     o.setAttribute('aria-pressed', on?'false':'true');
    });
    aplicar();
   });
  });
  var borrar=doc.getElementById('borrar-busca');
  q.addEventListener('input', function(){
   if(borrar) borrar.hidden=!q.value;
   aplicar();
  });
  if(borrar) borrar.addEventListener('click', function(){
   q.value=''; borrar.hidden=true; aplicar(); q.focus();
  });
  orden.addEventListener('change', function(){ ordenar(); aplicar(); });
  if(municipio) municipio.addEventListener('change', aplicar);
  if(departamento) departamento.addEventListener('change', aplicar);
  if(verTodo) verTodo.addEventListener('click', function(){
   if(municipio) municipio.value='';
   if(departamento) departamento.value='';
   aplicar();
  });
  limpiar.addEventListener('click', function(){
   q.value='';
   if(borrar) borrar.hidden=true;
   tipos={}; estados={};
   if(municipio) municipio.value='';
   if(departamento) departamento.value='';
   [].forEach.call(doc.querySelectorAll('[data-filtro]'), function(o){
    o.setAttribute('aria-pressed','false');
   });
   aplicar();
   q.focus();
  });
  [].forEach.call(doc.querySelectorAll('.copiar'), function(b){
   b.addEventListener('click', function(){
    var destino=doc.getElementById(b.getAttribute('data-copiar'));
    if(!destino||!navigator.clipboard) return;
    navigator.clipboard.writeText(destino.textContent).then(function(){
     var antes=b.textContent;
     b.textContent='Copiado';
     setTimeout(function(){ b.textContent=antes; }, 1600);
    }, function(){});
   });
  });
  // Volver arriba: la página es larga y los filtros viven en la cabecera. Sin
  // esto hay que arrastrar media pantalla de scroll para cambiar de municipio.
  var arriba=doc.getElementById('arriba');
  if(arriba){
   arriba.addEventListener('click', function(){
    window.scrollTo({top:0,behavior:'smooth'});
    q.focus();
   });
   var verSiTocaArriba=function(){ arriba.hidden=(window.pageYOffset<700); };
   window.addEventListener('scroll', verSiTocaArriba, {passive:true});
   verSiTocaArriba();
  }

  aplicar();
 });
})();
"""

PAGINA = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="{robots}">
<meta name="referrer" content="no-referrer">
<meta name="color-scheme" content="light dark">
<meta name="description" content="Alertas de riesgo en la contratación pública, a partir de los datos abiertos del SECOP. Un riesgo es la posibilidad de que algo ocurra, no el hecho de que haya ocurrido: ninguna alerta afirma irregularidad.">
<title>{titulo}</title>
<style>{css}</style>
<script>{js}</script>
</head>
<body>
{cabecera}
{cuerpo}
<footer>
{pie}
</footer>
<button type="button" class="arriba" id="arriba" hidden aria-label="Volver arriba">
<span class="larga">↑ Volver arriba</span><span class="corta" aria-hidden="true">↑</span></button>
</body>
</html>
"""


def es_documento_empresa(doc):
    return bool(RE_NIT_EMPRESA.fullmatch(str(doc or "").strip().rstrip(".")))


def fecha_legible(valor):
    if not valor:
        return "—"
    try:
        return datetime.fromisoformat(str(valor)).astimezone(BOGOTA).strftime("%Y-%m-%d %H:%M")
    except (TypeError, ValueError):
        return str(valor)


def leer_json(ruta):
    try:
        with open(ruta, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def pesos(valor):
    try:
        return "$" + f"{int(round(float(valor))):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "—"


RE_ISO = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}")


def fecha_campo(valor):
    """Las fechas del dataset vienen en ISO con milisegundos.

    El Markdown del boletín ya las imprime legibles; el JSON las deja crudas
    porque lo consumen máquinas. Aquí se formatean para que la página diga lo
    mismo que el documento del que sale, y no un `2026-11-30T14:00:00.000` que
    nadie lee de corrido.
    """
    texto = str(valor)
    if not RE_ISO.match(texto):
        return texto
    try:
        return datetime.fromisoformat(texto).strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return texto


def compacto(valor):
    """Cifra corta para una métrica: $13,8 mil millones. No reemplaza al valor exacto."""
    try:
        v = float(valor)
    except (TypeError, ValueError):
        return "—"
    for corte, nombre in ((1e12, "billones"), (1e9, "mil millones"), (1e6, "millones")):
        if v >= corte:
            num = f"{v / corte:.1f}".replace(".", ",").rstrip("0").rstrip(",")
            return f"${num} {nombre}"
    return pesos(v)


def normaliza(texto):
    texto = html.unescape(RE_ETIQUETAS.sub("", str(texto or "")))
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", texto.lower()).strip()


def clave(texto):
    return re.sub(r"\s+", "-", normaliza(texto)) or "sin-nombre"


def datos_personales(ruta_salida):
    """Nombres y documentos de persona natural presentes en los expedientes.

    Es la lista contra la que se audita el HTML. Sale de los expedientes y no de
    una lista escrita a mano: lo que hay que comprobar es que no se publique lo
    que esta corrida encontró, no lo que se recordó al escribir el programa.
    """
    docs, nombres = set(), set()
    for ruta in glob.glob(os.path.join(ruta_salida, "expedientes", "*.json")):
        datos = (leer_json(ruta) or {}).get("datos") or {}
        for kdoc, knom in (("documento_proveedor", "proveedor_adjudicado"),
                           ("identificaci_n_representante_legal", "nombre_representante_legal")):
            doc = str(datos.get(kdoc) or "").strip().rstrip(".")
            if not doc or es_documento_empresa(doc):
                continue
            docs.add(doc)
            nombre = str(datos.get(knom) or "").strip()
            if len(nombre) > 6:
                nombres.add(nombre)
    return docs, nombres


def auditar(texto, ruta_salida):
    """-> lista de fugas. Vacía = se puede publicar."""
    arriba = texto.upper()
    docs, nombres = datos_personales(ruta_salida)
    fugas = [f"documento de identidad {d}" for d in sorted(docs) if d in arriba]
    fugas += [f"nombre de persona natural «{n}»" for n in sorted(nombres)
              if n.upper() in arriba]
    return fugas


def generar_boletin(ruta_salida, destino_md, destino_json, titulo, repo):
    cmd = [sys.executable, "-I", os.path.join(BASE, "boletin.py"),
           "--salida", ruta_salida, "--destino", destino_md, "--json", destino_json]
    if titulo:
        cmd += ["--titulo", titulo]
    if repo:
        cmd += ["--repo", repo]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300, cwd=BASE)
    if proc.returncode != 0:
        raise RuntimeError(f"boletin.py falló: {proc.stderr.strip() or proc.stdout.strip()}")
    return proc.stdout.strip()


def revisar_escrito(ruta_md, repo, identidad_esperada=()):
    """Pasa el boletín por el auditor del propio proyecto. Devuelve (ok, salida).

    Códigos de `revisar-escrito.py`: 0 limpio, 1 solo avisos, 2 hay graves.
    Solo el 2 aborta. Un aviso se imprime y se publica igual, porque pide
    criterio humano y no describe una fuga; tratarlo como bloqueo haría que la
    página nunca se regenere sola y terminaría mostrando datos viejos, que es su
    propia forma de mentir.

    Si el auditor no está o no corre, se trata como fallo y no como permiso: un
    auditor que no se ejecuta no es un auditor que aprobó.
    """
    guion = os.path.join(BASE, "revisar-escrito.py")
    if not os.path.exists(guion):
        return False, "revisar-escrito.py no está en el proyecto"
    cmd = [sys.executable, "-I", guion, ruta_md, "--publico"]
    if repo:
        cmd += ["--repo", repo]
    # El ámbito de vigilancia es público por diseño y el municipio vigilado
    # aparece dentro del nombre de las entidades contratantes. Se declara cadena
    # por cadena, no se silencia la categoría: nombre, correo y teléfono siguen
    # siendo hallazgo grave y abortan la publicación.
    for cadena in identidad_esperada:
        cmd += ["--permitir-identidad", cadena]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300, cwd=BASE)
    except (subprocess.SubprocessError, OSError) as exc:
        return False, f"no se pudo ejecutar el auditor: {exc}"
    return proc.returncode in (0, 1), (proc.stdout + proc.stderr).strip()


def markdown_a_html(md):
    if not shutil.which("pandoc"):
        raise RuntimeError("falta pandoc: la página quedaría como texto plano y el boletín "
                           "trae tablas y enlaces que se perderían")
    salida = subprocess.run(
        ["pandoc", "--from=gfm", "--to=html5", "--no-highlight"],
        input=md, capture_output=True, text=True, timeout=120, check=True,
    ).stdout
    return (salida.replace('<td style="text-align: right;">', '<td class="n">')
                  .replace('<th style="text-align: right;">', '<th class="n">'))


def partir_md(md):
    """Saca los puntos del Markdown y deja una marca donde iba cada grupo.

    Los puntos se vuelven a dibujar desde el JSON, con los mismos campos. Lo que
    queda aquí es la prosa: encabezado, advertencia, los párrafos que explican
    cada grupo, el glosario y las dos secciones finales. Esa prosa es el marco
    legal de la página y sigue viniendo del boletín, que es lo que audita
    `revisar-escrito.py`.
    """
    fuera, grupo, saltando, marcados = [], None, False, []
    for linea in md.split("\n"):
        if linea.startswith("## "):
            grupo = GRUPOS.get(linea[3:].strip())
            saltando = False
            fuera.append(linea)
            continue
        if linea.startswith("### ") and grupo:
            if not saltando:
                saltando = True
                marcados.append(grupo)
                fuera += ["", f"<!--PUNTOS:{grupo}-->", ""]
            continue
        if saltando:
            continue
        fuera.append(linea)
    return "\n".join(fuera), marcados


def extraer_anclas(cuerpo):
    """texto normalizado del <h3> -> su id, tal como lo generó pandoc.

    Se lee del HTML ya producido en vez de recalcular el slug: el algoritmo de
    pandoc no es el nuestro y un enlace roto en el glosario deja al lector sin
    la tasa de falsos positivos, que es justo lo que vuelve honesta la alerta.
    """
    mapa = {}
    for ident, texto in RE_H3.findall(cuerpo):
        mapa.setdefault(normaliza(texto), ident)
    return mapa


def plegar_tecnica(cuerpo):
    """Mete la sección «Parte técnica» dentro de un botón que se abre.

    Es la última sección del boletín, así que se envuelve desde su `<h2>` hasta
    el final. Si algún día deja de ser la última, esto no la encuentra y la
    página se publica igual con la sección abierta: perder el plegado es un
    defecto cosmético, no publicar la forma de comprobar una alerta sí sería
    grave.
    """
    marca = re.search(r'<h2\b[^>]*>\s*Parte\s+técnica\s*</h2>', cuerpo)
    if not marca:
        return cuerpo, False
    return (cuerpo[:marca.start()]
            + '<details class="tecnica" id="parte-tecnica"><summary>Parte técnica'
              '<small>De dónde salen los datos, qué son esos códigos y cómo reproducir '
              'una alerta por tu cuenta</small></summary>\n'
            + cuerpo[marca.end():]
            + '\n</details>'), True


SIN_MUNICIPIO = "Sin municipio reportado"
SIN_DEPARTAMENTO = "Sin departamento reportado"

# Va dentro del propio HTML. La página no carga nada de terceros: ni fuentes,
# ni iconos, ni analitica. Quien la abre no deja rastro en ningún servidor
# ajeno, y eso importa cuando lo que se consulta es contratación pública.
LUPA = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" '
        'stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle>'
        '<path d="M20 20l-3.5-3.5"></path></svg>')


def municipio_de(punto):
    """Nunca cadena vacía.

    Una parte de las entidades no tiene municipio en SECOP. Si esas alertas se
    quedaran sin etiqueta, cualquier filtro las haría desaparecer sin decirlo, y
    el lector creería que en su municipio no hay nada cuando lo que pasa es que
    el dato no se reportó. Van a un grupo con nombre propio, visible en el
    desplegable.
    """
    return str(punto.get("municipio") or "").strip() or SIN_MUNICIPIO


def departamento_de(punto):
    return str(punto.get("departamento") or "").strip() or SIN_DEPARTAMENTO


def grupo_de(punto):
    if punto.get("dias_habiles_para_el_cierre") is not None:
        return "abiertos"
    if punto.get("sin_adjudicar"):
        return "sin_adjudicar"
    return "resto"


def tarjeta(punto, indice, anclas):
    ent = str(punto.get("entidad") or "entidad no identificada").strip()
    ref = str(punto.get("referencia") or "").strip()
    grupo = grupo_de(punto)
    dias = punto.get("dias_habiles_para_el_cierre")
    alertas = [str(a) for a in (punto.get("alertas") or [])]
    campos = punto.get("campos") or {}
    ident = f"alerta-{indice}"

    L = [f'<article class="tarjeta" id="{ident}"',
         f'  data-entidad="{html.escape(ent)}"',
         f'  data-valor="{float(punto.get("valor") or 0)}"',
         f'  data-dias="{"" if dias is None else int(dias)}"',
         f'  data-estado="{grupo}"',
         f'  data-municipio="{html.escape(municipio_de(punto))}"',
         f'  data-departamento="{html.escape(departamento_de(punto))}"',
         f'  data-alertas="{html.escape("|".join(clave(a) for a in alertas))}"']
    # El buscador compara contra lo mismo que la tarjeta enseña, nada más: si un
    # dato no está visible, tampoco se puede encontrar escribiéndolo.
    busca = " ".join([normaliza(ent), normaliza(ref)]
                     + [normaliza(fecha_campo(v)) for v in campos.values()]
                     + [normaliza(a) for a in alertas])
    L.append(f'  data-busca="{html.escape(busca)}">')

    L.append(f'<h3>{html.escape(ent)}'
             f'<a class="ancla" href="#{ident}" aria-label="Enlace a esta alerta">#</a></h3>')
    if ref:
        L.append(f'<p class="ref"><code>{html.escape(ref)}</code></p>')

    if punto.get("valor"):
        # Un proceso publica su presupuesto oficial; un contrato firmado, su valor.
        # Decirle «valor» a un presupuesto sugiere plata ya ejecutada.
        de_proceso = any(k in campos for k in
                         ("Ofertas recibidas", "Días hábiles para ofertar", "Cierre de ofertas"))
        etiq = "Presupuesto oficial" if de_proceso else "Valor"
        L.append(f'<p class="valor"><small>{etiq}</small>{html.escape(pesos(punto["valor"]))}</p>')

    if grupo == "abiertos":
        texto = ("cierra hoy" if int(dias) <= 0
                 else f"faltan {int(dias)} día(s) hábil(es) para el cierre de ofertas")
        L.append(f'<span class="estado abierto">⏳ Plazo abierto — {html.escape(texto)}</span>')
    else:
        L.append(f'<span class="estado">{html.escape(ETIQUETA_GRUPO[grupo])}</span>')

    if campos:
        L.append('<dl class="campos">')
        for etiq, val in campos.items():
            L.append(f'<dt>{html.escape(str(etiq))}</dt>'
                     f'<dd>{html.escape(fecha_campo(val))}</dd>')
        L.append('</dl>')

    if alertas:
        L.append('<ul class="pills">')
        for a in alertas:
            destino = anclas.get(normaliza(a))
            etiqueta = html.escape(a)
            L.append(f'<li><a class="pill" href="#{destino}">{etiqueta}</a></li>' if destino
                     else f'<li><span class="pill">{etiqueta}</span></li>')
        L.append('</ul>')
        if len(alertas) > 1:
            L.append('<p class="coincide">Dos patrones distintos coinciden sobre el mismo '
                     'objeto. No prueba nada, pero es lo que conviene revisar primero.</p>')

    L.append('<div class="t-pie">')
    if punto.get("url_secop"):
        L.append(f'<a href="{html.escape(punto["url_secop"])}" rel="noopener nofollow" '
                 f'target="_blank">Ver el proceso en SECOP →</a>')
    if punto.get("reproducir"):
        cid = f"cmd-{indice}"
        L.append('<details class="repro"><summary>Reproducir esta consulta</summary>'
                 f'<pre><code id="{cid}">{html.escape(punto["reproducir"])}</code></pre>'
                 f'<button class="copiar" type="button" data-copiar="{cid}">Copiar</button>'
                 '</details>')
    L.append('</div>')
    L.append('</article>')
    return "\n".join(L)


def grilla(puntos, anclas, indices, grupo):
    if not puntos:
        return (f'<div class="grilla" data-grupo="{grupo}"><p class="vacio">Esta corrida no '
                'encontró alertas de este tipo.</p></div>')
    tarjetas = "\n".join(tarjeta(p, indices[id(p)], anclas) for p in puntos)
    return f'<div class="grilla" data-grupo="{grupo}">\n{tarjetas}\n</div>'


def opciones_geo(puntos, leer, por_defecto):
    """-> (html de <option>, valor realmente preseleccionado).

    El valor por defecto solo se preselecciona si existe en esta corrida. Abrir
    la página filtrada por un municipio que hoy no tiene alertas la deja en
    blanco, y una página en blanco se lee como «aquí no pasa nada» o como
    «esto está roto». Ninguna de las dos es cierta.
    """
    cuenta = {}
    for p in puntos:
        v = leer(p)
        cuenta[v] = cuenta.get(v, 0) + 1
    # El grupo sin dato va al final aunque sea grande: no es un lugar.
    sin_dato = {SIN_MUNICIPIO, SIN_DEPARTAMENTO}
    orden = sorted((v for v in cuenta if v not in sin_dato), key=lambda s: s.lower())
    orden += [v for v in (SIN_MUNICIPIO, SIN_DEPARTAMENTO) if v in cuenta]
    elegido = por_defecto if por_defecto in cuenta else ""
    opts = [f'<option value=""{"" if elegido else " selected"}>Todos ({len(puntos)})</option>']
    for v in orden:
        sel = " selected" if v == elegido else ""
        opts.append(f'<option value="{html.escape(v)}"{sel}>'
                    f'{html.escape(v)} ({cuenta[v]})</option>')
    return "".join(opts), elegido


def controles(puntos, municipio_defecto):
    """Buscador, filtros y orden. Sin JavaScript no se muestran y no estorban."""
    tipos = {}
    for p in puntos:
        for a in (p.get("alertas") or []):
            tipos[str(a)] = tipos.get(str(a), 0) + 1
    chips = "".join(
        f'<button class="chip" type="button" data-filtro="tipo" '
        f'data-valor="{clave(a)}" aria-pressed="false">{html.escape(a)} '
        f'<span aria-hidden="true">· {n}</span></button>'
        for a, n in sorted(tipos.items(), key=lambda kv: (-kv[1], kv[0])))
    estados = "".join(
        f'<button class="chip" type="button" data-filtro="estado" data-valor="{g}" '
        f'aria-pressed="false">{html.escape(ETIQUETA_GRUPO[g])}</button>'
        for g in ("abiertos", "sin_adjudicar", "resto")
        if any(grupo_de(p) == g for p in puntos))
    op_mun, mun_elegido = opciones_geo(puntos, municipio_de, municipio_defecto)
    op_dep, _ = opciones_geo(puntos, departamento_de, "")
    deptos = {departamento_de(p) for p in puntos} - {SIN_DEPARTAMENTO}
    # Un desplegable con una sola opción no es un filtro, es ruido. El de
    # departamento aparece cuando el ámbito abarca más de uno de verdad; que
    # algunas entidades no reporten departamento no es un segundo departamento.
    sel_dep = (f'<label class="sel" for="departamento">Departamento'
               f'<select id="departamento">{op_dep}</select></label>') if len(deptos) > 1 else ""
    aviso = (f'<p class="filtro-activo" id="filtro-activo" hidden '
             f'data-defecto="{html.escape(mun_elegido)}">Mostrando solo '
             f'<b>{html.escape(mun_elegido)}</b>, que es donde nació el proyecto. '
             f'<button type="button" class="enlace" id="ver-todo">Ver todas las '
             f'alertas de la corrida →</button></p>') if mun_elegido else ""
    return f"""<div class="controles">
<div class="fila">
 <label class="buscador" for="q"><span>Buscar una entidad o un proceso</span>
  <span class="caja-busca">{LUPA}
   <input id="q" type="search" autocomplete="off" enterkeyhint="search"
          placeholder="Escriba un nombre, por ejemplo: alcaldía">
   <button type="button" class="borrar-busca" id="borrar-busca" hidden
           aria-label="Borrar lo escrito">✕</button>
  </span></label>
 <label class="sel" for="municipio">Municipio<select id="municipio">{op_mun}</select></label>
 {sel_dep}
 <label class="sel" for="orden">Ordenar por<select id="orden">
  <option value="valor-desc">Mayor valor primero</option>
  <option value="valor-asc">Menor valor primero</option>
  <option value="cierre">Cierre más próximo</option>
  <option value="entidad">Entidad (A–Z)</option>
 </select></label>
 <button class="chip limpiar" type="button" id="limpiar" hidden>Quitar todos los filtros</button>
</div>
</div>
<div class="filtros-tipo">
<div class="chips">{chips}{estados}</div>
{aviso}
<p class="conteo" id="conteo" role="status"></p>
</div>"""


def resumen(puntos):
    """Las cuatro cifras de arriba y la distribución por tipo de alerta.

    Sobre la suma de valores: es el tamaño de lo que se está mirando, y se dice
    así en la propia página. Escribir «$X en riesgo» sería inventar un
    detrimento que ningún dato de aquí sostiene, y es la frase con la que un
    tablero honesto se convierte en un titular falso.
    """
    total = len(puntos)
    entidades = len({str(p.get("entidad") or "") for p in puntos})
    abiertos = sum(1 for p in puntos if grupo_de(p) == "abiertos")
    suma = sum(float(p.get("valor") or 0) for p in puntos)

    tipos = {}
    for p in puntos:
        for a in (p.get("alertas") or []):
            tipos[str(a)] = tipos.get(str(a), 0) + 1
    tope = max(tipos.values()) if tipos else 1
    barras = "".join(
        f'<button class="barra" type="button" data-filtro="tipo" data-valor="{clave(a)}" '
        f'aria-pressed="false">'
        f'<span class="et">{html.escape(a)}</span>'
        f'<span class="riel"><span class="pista"><i style="width:{max(4, round(n * 100 / tope))}%"></i></span>'
        f'<span class="c">{n}</span></span></button>'
        for a, n in sorted(tipos.items(), key=lambda kv: (-kv[1], kv[0])))

    # Las cifras llevan id porque se recalculan al filtrar. Un panel que dice
    # 20 mientras la lista enseña 2 obliga al lector a decidir a cuál creerle.
    metricas = [
        ("m", "m-alertas", total, "alertas de riesgo"),
        ("m", "m-entidades", entidades, "entidades contratantes"),
    ]
    tarjetas = "".join(
        f'<div class="{cls}"><span class="n" id="{ident}">{val}</span>'
        f'<span class="l">{lbl}</span></div>'
        for cls, ident, val, lbl in metricas)
    if abiertos:
        tarjetas += (f'<div class="m acento" id="m-abiertos-caja">'
                     f'<span class="n" id="m-abiertos">{abiertos}</span>'
                     f'<span class="l">con el plazo de ofertas todavía abierto</span></div>')
    if suma:
        tarjetas += (f'<div class="m"><span class="n" id="m-suma">'
                     f'{html.escape(compacto(suma))}</span>'
                     f'<span class="l">suma de los valores publicados</span></div>')

    nota = ('<p class="nota-metrica">La suma es el tamaño de lo que se observa, no un monto en '
            'riesgo ni un detrimento: son los valores que las propias entidades publicaron en '
            'SECOP para esos procesos.</p>') if suma else ""
    grafico = f'<div class="grafico">{barras}</div>' if barras else ""
    return f'<div class="metricas">{tarjetas}</div>{nota}{grafico}'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", default=None,
                    help="carpeta salida/<slug>; por omisión, la única que haya")
    ap.add_argument("--destino", required=True)
    ap.add_argument("--titulo",
                    default="Alertas de riesgo en la contratación pública del Tolima")
    ap.add_argument("--repo", default=os.environ.get("REPO_PUBLICO", "").strip() or None)
    ap.add_argument("--contacto", default=os.environ.get("CONTACTO_PUBLICO", "").strip(),
                    help="correo para derecho de réplica; sin él no se ofrece corrección")
    ap.add_argument("--municipio", default=os.environ.get("MUNICIPIO_POR_DEFECTO", "").strip(),
                    help="municipio preseleccionado al abrir la página. Solo se aplica si "
                         "tiene alertas en esta corrida, y la página avisa de que está "
                         "filtrada con un enlace para ver todo. Vacío = sin preselección.")
    ap.add_argument("--indexable", action="store_true",
                    help="permitir que los buscadores indexen la página (por omisión, no)")
    ap.add_argument("--identidad-esperada", default=os.environ.get("IDENTIDAD_ESPERADA", ""),
                    help="cadenas de identidad.local.json que este documento lleva a "
                         "propósito, separadas por coma (normalmente el municipio "
                         "vigilado). Se pasan una por una al auditor.")
    ap.add_argument("--saltar-auditor", action="store_true",
                    help="no correr revisar-escrito.py (la auditoría de datos personales "
                         "se hace igual y no es opcional)")
    args = ap.parse_args()

    identidad_esperada = [s.strip() for s in str(args.identidad_esperada).split(",")
                          if s.strip()]

    if args.salida:
        ruta_salida = args.salida
    else:
        candidatos = sorted(d for d in glob.glob(os.path.join(BASE, "salida", "*"))
                            if os.path.isdir(d))
        if len(candidatos) != 1:
            print(f"hay {len(candidatos)} ámbitos en salida/; pasar --salida", file=sys.stderr)
            return 1
        ruta_salida = candidatos[0]

    if not os.path.isdir(ruta_salida):
        print(f"no existe {ruta_salida}", file=sys.stderr)
        return 1

    os.makedirs(args.destino, exist_ok=True)
    tmp_md = os.path.join(args.destino, ".boletin.md")
    tmp_json = os.path.join(args.destino, ".boletin.json")

    try:
        generar_boletin(ruta_salida, tmp_md, tmp_json, args.titulo, args.repo)
        with open(tmp_md, encoding="utf-8") as fh:
            md = fh.read()
        datos = leer_json(tmp_json)

        if not args.saltar_auditor:
            ok, detalle = revisar_escrito(tmp_md, args.repo, identidad_esperada)
            if not ok:
                print("el auditor de escritos rechazó el boletín; no se publica nada:",
                      file=sys.stderr)
                print(detalle, file=sys.stderr)
                return 2
            if detalle and "Sin hallazgos" not in detalle:
                print("avisos del auditor (se publica igual, revisar):", file=sys.stderr)
                print(detalle, file=sys.stderr)

        prosa, marcados = partir_md(md)
        cuerpo = markdown_a_html(prosa)
    finally:
        for t in (tmp_md, tmp_json):
            if os.path.exists(t):
                os.remove(t)

    puntos = datos.get("puntos") or []
    if not isinstance(puntos, list):
        print("el JSON del boletín no trae una lista de puntos", file=sys.stderr)
        return 2
    indices = {id(p): i + 1 for i, p in enumerate(puntos)}
    anclas = extraer_anclas(cuerpo)

    # Cada grupo entra donde `boletin.py` puso su sección, para que conserve el
    # párrafo que explica por qué ese grupo importa. Lo que no tenga sección se
    # añade al final con título propio: un punto que no se dibuja es un punto que
    # desaparece sin avisar, y eso aquí es peor que una página fea.
    escritas = 0
    for grupo in ("abiertos", "sin_adjudicar", "resto"):
        delgrupo = [p for p in puntos if grupo_de(p) == grupo]
        marca = f"<!--PUNTOS:{grupo}-->"
        if marca in cuerpo:
            cuerpo = cuerpo.replace(marca, grilla(delgrupo, anclas, indices, grupo))
            escritas += len(delgrupo)
        elif delgrupo:
            cuerpo += (f'\n<section class="seccion"><h2>{html.escape(ETIQUETA_GRUPO[grupo])}</h2>'
                       f'{grilla(delgrupo, anclas, indices, grupo)}</section>')
            escritas += len(delgrupo)
            print(f"aviso: el boletín no trae sección para «{grupo}»; "
                  f"sus {len(delgrupo)} alertas se añadieron al final", file=sys.stderr)
    # Marcas de grupos vacíos que sí quedaron en la prosa.
    for grupo in GRUPOS.values():
        cuerpo = cuerpo.replace(f"<!--PUNTOS:{grupo}-->", "")

    if escritas != len(puntos):
        print(f"ABORTADO: el JSON trae {len(puntos)} alertas y la página dibujó {escritas}. "
              "No se publica una página que pierde puntos en silencio.", file=sys.stderr)
        return 4

    estado = leer_json(os.path.join(ruta_salida, "estado.json"))
    corrida = fecha_legible(estado.get("ultima_corrida"))
    generado = datetime.now(BOGOTA).strftime("%Y-%m-%d %H:%M")

    fallos = estado.get("fallos") or []
    aviso = ""
    if fallos:
        detalle = ", ".join(html.escape(str(f)) for f in fallos[:8])
        aviso = (f'<div class="aviso"><strong>Aviso: {len(fallos)} de las consultas falló en '
                 f"esta corrida.</strong> Lo que no corrió no aparece abajo, y esa ausencia "
                 f"no significa que no haya nada: {detalle}</div>\n")

    cabecera = (
        '<header class="hero">'
        '<p class="kicker">Datos abiertos del SECOP · Tolima</p>'
        f'<p class="corrida">Datos de la corrida del <b>{html.escape(str(corrida))}</b> '
        "(hora de Bogotá). Esta página se regenera con cada escaneo; si la fecha es vieja, "
        "el escaneo falló.</p>"
        "</header>\n" + aviso
    )

    # Las cifras y los filtros van **después** de la advertencia y antes de la primera
    # sección de alertas. El orden importa: quien llega a la página lee que nada de
    # esto afirma una irregularidad antes de ver un total de miles de millones. Al
    # revés, la cifra es lo primero que se recuerda y lo primero que se cita mal.
    panel = resumen(puntos) + controles(puntos, args.municipio)
    corte = cuerpo.find("<h2")
    cuerpo = (panel + cuerpo) if corte < 0 else (cuerpo[:corte] + panel + cuerpo[corte:])

    cuerpo, plegada = plegar_tecnica(cuerpo)
    if not plegada:
        print("aviso: no se encontró la sección «Parte técnica»; se publica sin plegar",
              file=sys.stderr)

    pie = ("Página generada automáticamente a partir de los datos abiertos de contratación "
           "publicados por las propias entidades en "
           '<a href="https://www.datos.gov.co" rel="noopener">datos.gov.co</a> '
           f"(SECOP I y SECOP II). Renderizada el {generado} sobre la corrida del "
           f"{html.escape(str(corrida))}.<br>"
           "No se publican nombres ni documentos de identidad de personas naturales. "
           "Esta página no imputa responsabilidad a nadie.")
    if args.contacto:
        pie += (" Si considera que un dato aparece aquí indebidamente, o que un punto tiene "
                "explicación documentada, escriba a "
                f'<a href="mailto:{html.escape(args.contacto)}">{html.escape(args.contacto)}</a>'
                " y se corrige o se retira.")

    pagina = PAGINA.format(
        titulo=args.titulo, css=CSS, js=JS, cabecera=cabecera, cuerpo=cuerpo, pie=pie,
        robots="index, follow" if args.indexable else "noindex, nofollow, noarchive")

    fugas = auditar(pagina, ruta_salida)
    if fugas:
        print("ABORTADO: la página contendría datos personales y no se escribió nada.",
              file=sys.stderr)
        for f in fugas:
            print(f"  - {f}", file=sys.stderr)
        return 3

    ruta_index = os.path.join(args.destino, "index.html")
    with open(ruta_index, "w", encoding="utf-8") as fh:
        fh.write(pagina)
    ruta_robots = os.path.join(args.destino, "robots.txt")
    with open(ruta_robots, "w", encoding="utf-8") as fh:
        fh.write("User-agent: *\nAllow: /\n" if args.indexable
                 else "User-agent: *\nDisallow: /\n")

    print(ruta_index)
    print(ruta_robots)
    return 0


if __name__ == "__main__":
    sys.exit(main())
