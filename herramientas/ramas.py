#!/usr/bin/env python3
"""Pule los recortes de las aves y para cada una dibuja su propia rama debajo de las patas,
con el mismo estilo de las ramas del pendón.

Uso: python ramas.py <carpeta_originales> <carpeta_salida> <corteza.png> [ave-n ...]

Para cada foto:
  1. Borra restos de la rama original (BORRAR).
  2. Limpia el borde: quita el color del fondo viejo en el borde semitransparente,
     lo afina un poco y borra motas sueltas.
  3. Dibuja detrás del ave una rama con corteza real (corteza.png, la franja que se usó
     en el pendón: rama de la foto del bichofué de Oleg Rouvinski Vasilieva, iNaturalist
     342630247, CC BY-NC 4.0), con luz de arriba, puntas que se afinan y se desvanecen y
     una ramita corta.
  4. Vuelve a pintar la mitad de abajo de la rama encima de los dedos, para que se vean
     agarrando la rama, y oscurece un poco la rama bajo el cuerpo del ave.
  5. Guarda un WebP transparente recortado al contenido (máximo 900 px).

Coordenadas en píxeles de la foto original. Necesita pillow, numpy y scipy.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage


# linea: centro de la rama de (x0, y0) a (x1, y1). T: grosor en px. patas: x de cada pata
# (ahí la rama pasa por delante de los dedos). ramita: 1 arriba al final, -1 arriba al inicio, 0 sin ramita.
# frontal: ave de frente; la rama pasa por delante de la cola y solo en esas zonas (x0, x1) deja ver los dedos.
# encima: la rama tapa un poco la barriga (aves sentadas sin patas a la vista).
def subir(T):  # los dedos quedan sobre la mitad de arriba de la rama
    return 6 - 0.42 * T


def L(x0, y0, x1, y1, T):
    d = subir(T)
    return (x0, y0 + d, x1, y1 + d)


RAMAS = {
    'tangara-rastrojera-1': dict(linea=L(150, 487, 760, 371, 44), T=44, patas=[328, 558], ramita=1),
    'tangara-rastrojera-2': dict(linea=(250, 930, 1240, 629), T=70, patas=[], ramita=1),
    'tangara-rastrojera-3': dict(linea=L(40, 558, 660, 544, 44), T=44, patas=[245], ramita=1),
    'pechirrojo-1': dict(linea=(-150, 756, 610, 748), T=56, patas=[], ramita=-1, frontal=[(160, 228), (290, 348)]),
    'pechirrojo-2': dict(linea=L(70, 451, 600, 562, 40), T=40, patas=[255, 345], ramita=-1),
    'pechirrojo-3': dict(linea=(120, 492, 690, 290), T=42, patas=[], ramita=1),
    'bichofue-1': dict(linea=L(30, 819, 700, 819, 50), T=50, patas=[335], ramita=1),
    'bichofue-2': dict(linea=L(90, 657, 640, 822, 46), T=46, patas=[312, 408], ramita=-1),
    'bichofue-3': dict(linea=L(0, 687, 650, 730, 46), T=46, patas=[160, 330], ramita=1),
    'azulejo-1': dict(linea=L(160, 470, 680, 295, 38), T=38, patas=[372, 470], ramita=-1),
    'azulejo-2': dict(linea=L(120, 694, 740, 680, 50), T=50, patas=[380], ramita=-1),
    'azulejo-3': dict(linea=L(90, 742, 440, 432, 42), T=42, patas=[225, 290], ramita=-1),
    'espatulilla-1': dict(linea=(130, 562, 880, 554), T=52, patas=[], ramita=1, encima=10),
    'espatulilla-2': dict(linea=(90, 875, 720, 447), T=42, patas=[515], ramita=1),
    'espatulilla-3': dict(linea=(28, 219, 340, 471), T=23, patas=[], ramita=1, color='muestra'),
}

# Zonas a borrar (restos de la rama original), como polígonos.
BORRAR = {
}

TONO = np.array([0.74, 0.66, 0.56], np.float32)


def poligonos(size, polys):
    m = Image.new('L', size, 0)
    d = ImageDraw.Draw(m)
    for p in polys:
        d.polygon(p, fill=255)
    return np.array(m) > 0


def limpiar(rgba):
    rgb = rgba[..., :3].astype(np.float32)
    a = rgba[..., 3].astype(np.float32) / 255.0
    lab, n = ndimage.label(a > 0.35)
    if n > 1:
        tam = ndimage.sum(np.ones_like(a), lab, range(1, n + 1))
        quitar = np.isin(lab, [i + 1 for i, t in enumerate(tam) if t < max(60, tam.max() * 0.004)])
        a[quitar] = 0
        a[(a <= 0.35) & ~ndimage.binary_dilation(a > 0.35, iterations=3)] = 0
    interior = (a > 0.97).astype(np.float32)
    acc = np.zeros_like(rgb)
    hecho = np.zeros(a.shape, bool)
    for s in (2, 5, 10):
        w = ndimage.gaussian_filter(interior, s)
        c = np.stack([ndimage.gaussian_filter(rgb[..., k] * interior, s) for k in range(3)], -1)
        nuevo = ~hecho & (w > 0.02)
        acc[nuevo] = c[nuevo] / w[nuevo, None]
        hecho |= nuevo
    borde = (a < 0.97) & hecho
    mezcla = np.clip(a, 0, 1)[..., None] ** 1.5
    rgb[borde] = (rgb * mezcla + acc * (1 - mezcla))[borde]
    a = np.clip((a - 0.10) / 0.80, 0, 1)
    a = a * a * (3 - 2 * a)
    return rgb, a


def rama_capa(H, W, q0, q1, T0, T1, corteza, desde, puntas, base=None, sag=0.0):
    """Rama recta (con una leve curva) de q0 a q1. Devuelve rgb, alfa y vv (0 arriba, 1 abajo)."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    q0 = np.array(q0, np.float32); q1 = np.array(q1, np.float32)
    d = q1 - q0; Lg = float(np.hypot(*d)); u = d / Lg
    nrm = np.array([-u[1], u[0]], np.float32)
    if nrm[1] > 0:
        nrm = -nrm  # hacia arriba de la pantalla
    px, py = xx - q0[0], yy - q0[1]
    t = (px * u[0] + py * u[1]) / Lg
    tc = np.clip(t, 0, 1)
    s = px * nrm[0] + py * nrm[1] - sag * np.sin(np.pi * tc)
    if puntas == 'fin':
        fade = np.clip((1 - tc) / 0.12, 0, 1)
    elif puntas == 'inicio':
        fade = np.clip(tc / 0.12, 0, 1)
    else:
        fade = np.clip(np.minimum(tc, 1 - tc) / 0.11, 0, 1)
    fade = fade * fade * (3 - 2 * fade)
    grosor = T0 + (T1 - T0) * tc
    if puntas == 'ambas':
        grosor = grosor * (0.55 + 0.45 * fade)
    vv = (grosor / 2 - s) / np.maximum(grosor, 1e-3)  # 0 arriba, 1 abajo
    dentro = (t >= 0) & (t <= 1) & (vv >= -0.05) & (vv <= 1.05)
    # corteza: 150 px de alto = el grosor de la rama
    ch, cw = corteza.shape[:2]
    escala = ch / max(T0, T1)
    col_src = desde + tc * Lg * escala
    col_src = np.mod(col_src, 2 * (cw - 1))
    col_src = np.where(col_src > cw - 1, 2 * (cw - 1) - col_src, col_src).astype(int)
    fila = (np.clip(vv, 0, 1) * (ch - 1)).astype(int)
    col = corteza[fila, col_src]
    if base is not None:  # recolorear hacia el tono de una rama original
        media = corteza.reshape(-1, 3).mean(0)
        col = col / media * base
        luz = (1.05 - 0.45 * np.clip(vv, 0, 1) ** 1.4)[..., None]
        col = col * luz
    else:
        luz = (1.10 - 0.55 * np.clip(vv, 0, 1) ** 1.4)[..., None]
        col = col * TONO * luz
    borde = np.clip(np.minimum(vv, 1 - vv) * grosor / 1.4 + 0.5, 0, 1)
    alfa = np.where(dentro, borde * fade, 0)
    return np.clip(col, 0, 255), alfa, vv


def procesar(nombre, src_dir, out_dir, corteza):
    im = Image.open(os.path.join(src_dir, nombre + '.webp')).convert('RGBA')
    arr = np.array(im)
    h0, w0 = arr.shape[:2]
    if nombre in BORRAR:
        arr[poligonos((w0, h0), BORRAR[nombre]), 3] = 0
    p = RAMAS[nombre]
    base = None
    if p.get('color') == 'muestra':
        a = arr[..., 3] > 200
        r, g, b = [arr[..., k].astype(int) for k in range(3)]
        m = a & (r > g + 15) & (g > b + 5) & (r < 235) & (np.arange(h0)[:, None] > h0 * 0.7)
        if m.sum() > 50:
            base = np.array([r[m].mean(), g[m].mean(), b[m].mean()], np.float32) * 0.92
    rgb, a = limpiar(arr)
    x0l, y0l, x1l, y1l = p['linea']; T = p['T']
    Lg = math.hypot(x1l - x0l, y1l - y0l)
    # ramita: sale cerca de una punta, hacia arriba y afuera
    ram = None
    if p.get('ramita'):
        tt = 0.80 if p['ramita'] > 0 else 0.20
        bx, by = x0l + (x1l - x0l) * tt, y0l + (y1l - y0l) * tt
        ang = math.atan2(y1l - y0l, x1l - x0l)
        ang = ang - math.radians(38) if p['ramita'] > 0 else ang + math.pi + math.radians(38)
        Lr = Lg * 0.20
        ram = ((bx, by - T * 0.1), (bx + Lr * math.cos(ang), by - T * 0.1 + Lr * math.sin(ang)))
    xs = [0, w0, x0l, x1l] + ([ram[1][0]] if ram else [])
    ys = [0, h0, y0l, y1l] + ([ram[1][1]] if ram else [])
    mg = int(T) + 12
    X0, Y0 = int(min(xs)) - mg, int(min(ys)) - mg
    W, H = int(max(xs)) + mg - X0, int(max(ys)) + mg - Y0
    ox, oy = -X0, -Y0
    ave_rgb = np.zeros((H, W, 3), np.float32); ave_a = np.zeros((H, W), np.float32)
    ave_rgb[oy:oy + h0, ox:ox + w0] = rgb
    ave_a[oy:oy + h0, ox:ox + w0] = a
    semilla = sum(map(ord, nombre))
    desde = (semilla * 37) % 1200
    r_rgb = np.zeros((H, W, 3), np.float32); r_a = np.zeros((H, W), np.float32)
    if ram:
        c, al, _ = rama_capa(H, W, (ram[0][0] + ox, ram[0][1] + oy), (ram[1][0] + ox, ram[1][1] + oy),
                             T * 0.5, T * 0.28, corteza, desde + 900, 'fin', base, sag=-Lg * 0.006)
        r_rgb = c * al[..., None]; r_a = al
    c, al, vv = rama_capa(H, W, (x0l + ox, y0l + oy), (x1l + ox, y1l + oy), T, T * 0.8, corteza, desde,
                          'ambas', base, sag=Lg * 0.012)
    r_rgb = c * al[..., None] + r_rgb * (1 - al[..., None]); r_a = al + r_a * (1 - al)
    r_rgb = r_rgb / np.maximum(r_a, 1e-4)[..., None]
    # sombra del ave sobre la rama
    sombra = ndimage.gaussian_filter(ndimage.shift(ave_a, (5, 2), order=1), 6)
    r_rgb = r_rgb * (1 - 0.45 * np.clip(sombra, 0, 1))[..., None]
    out_a = ave_a + r_a * (1 - ave_a)
    out_rgb = (ave_rgb * ave_a[..., None] + r_rgb * (r_a * (1 - ave_a))[..., None]) / np.maximum(out_a, 1e-4)[..., None]
    # la mitad de abajo de la rama por delante de los dedos
    frente = np.zeros((H, W), np.float32)
    xx = np.arange(W, dtype=np.float32)[None, :]
    for fx in p.get('patas', []):
        wv, suave = T * 0.85, T * 0.3
        mh = np.clip((wv + suave - np.abs(xx - (fx + ox))) / suave, 0, 1)
        frente = np.maximum(frente, mh * np.clip((vv - 0.42) / 0.10, 0, 1))
    if p.get('encima'):
        e = p['encima']
        frente = np.maximum(frente, np.clip(ndimage.shift(r_a, (e, 0), order=1), 0, 1))
    if p.get('frontal'):
        dedos = np.zeros((H, W), np.float32)
        for fa, fb in p['frontal']:
            dedos = np.maximum(dedos, np.clip(np.minimum(xx - (fa + ox), (fb + ox) - xx) / 5 + 1, 0, 1))
        frente = np.maximum(frente, 1 - dedos * (1 - np.clip((vv - 0.42) / 0.10, 0, 1)))
    frente = frente * al
    out_rgb = out_rgb * (1 - frente[..., None]) + r_rgb * frente[..., None]
    out_a = np.maximum(out_a, frente)
    out = np.dstack([np.clip(out_rgb, 0, 255), np.clip(out_a * 255, 0, 255)]).astype(np.uint8)
    img = Image.fromarray(out, 'RGBA')
    img = img.crop(img.getbbox())
    pad = Image.new('RGBA', (img.width + 8, img.height + 8), (0, 0, 0, 0)); pad.paste(img, (4, 4))
    if max(pad.size) > 900:
        k = 900 / max(pad.size)
        pad = pad.resize((round(pad.width * k), round(pad.height * k)), Image.LANCZOS)
    pad.save(os.path.join(out_dir, nombre + '.webp'), 'WEBP', quality=88, method=6)
    return {'ar': round(pad.width / pad.height, 4), 'ancho_ave': w0, 'ancho_lienzo': img.width + 8}


def main():
    src, dst, corteza_png = sys.argv[1], sys.argv[2], sys.argv[3]
    corteza = np.asarray(Image.open(corteza_png).convert('RGB'), np.float32)
    nombres = sys.argv[4:] or list(RAMAS)
    os.makedirs(dst, exist_ok=True)
    res = {}
    for n in nombres:
        res[n] = procesar(n, src, dst, corteza)
        print(n, res[n])
    json.dump(res, open(os.path.join(dst, 'medidas-ramas.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
