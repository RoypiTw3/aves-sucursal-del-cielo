#!/usr/bin/env python3
"""Prepara las fotos de las esculturas en filigrana para la página de Tejeduría.

Uso: python esculturas.py <carpeta_fotos> <carpeta_recortes_png> <carpeta_salida>

Las fotos son de las esculturas de Néstor Miller Lemos González (Drive «Foto de aves»):
<ave>-a/b/c.jpg, de 896 x 1200. Los recortes sin fondo se hacen antes con
./recortar <foto.jpg> <recorte.png> todas
Escribe escultura-portada-1..3.webp, escultura-<ave>.webp y escultura-detalle-<ave>.webp.
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ramas import limpiar  # noqa: E402

PORTADA = ['tangara-rastrojera-c', 'bichofue-a', 'pechirrojo-c']
# foto: (centro x, arriba y, ancho) del cuadro en px; el alto es 5/4 del ancho
PERFIL = {
    'tangara-rastrojera': ('c', 465, 200, 690), 'pechirrojo': ('c', 470, 200, 690), 'bichofue': ('a', 430, 190, 690),
    'azulejo': ('b', 470, 195, 690), 'espatulilla': ('c', 430, 215, 600),
}
DETALLE = {'bichofue': ('c', 456, 150, 575), 'espatulilla': ('b', 445, 243, 445), 'pechirrojo': ('b', 453, 246, 455)}


def main():
    fotos, recortes, out = sys.argv[1:4]
    for i, n in enumerate(PORTADA, 1):
        rgb, a = limpiar(np.array(Image.open(os.path.join(recortes, n + '.png')).convert('RGBA')))
        im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.uint8), 'RGBA')
        im = im.crop(im.getbbox())
        im.save(os.path.join(out, f'escultura-portada-{i}.webp'), 'WEBP', quality=90, method=6)
        print(f'escultura-portada-{i}', n, im.size, 'ar', round(im.width / im.height, 4))
    for pref, tabla in (('escultura-', PERFIL), ('escultura-detalle-', DETALLE)):
        for ave, (l, cx, y0, w) in tabla.items():
            im = Image.open(os.path.join(fotos, f'{ave}-{l}.jpg')).convert('RGB')
            h = round(w * 5 / 4); x0 = round(cx - w / 2)
            im = im.crop((x0, y0, x0 + w, y0 + h))
            im.save(os.path.join(out, pref + ave + '.webp'), 'WEBP', quality=86, method=6)
            print(pref + ave, im.size)


if __name__ == '__main__':
    main()
