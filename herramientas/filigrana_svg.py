#!/usr/bin/env python3
"""Dibuja los adornos de filigrana (hilos de plata en espiral) del paso «Tejeduría».

Uso: python3 filigrana_svg.py <carpeta_salida>

Escribe filigrana-1.svg (pluma), filigrana-2.svg (espiral doble en S),
filigrana-3.svg (gota) y filigrana-mini.svg (icono de la isla).
Cada hilo se dibuja dos veces: un trazo plateado y encima un trazo claro
punteado, para que parezca hilo torcido como el de la filigrana.
"""
import math
import os
import sys

BASE = '#7A7C84'
LUZ = '#E4E6EA'
SOMBRA = '#5E6068'


def espiral(cx, cy, R, vueltas, ang0, sentido=1, paso=0.13):
    """Puntos de una espiral que empieza afuera (radio R, ángulo ang0) y se cierra hacia el centro."""
    pts = []
    total = vueltas * 2 * math.pi
    n = int(total / paso)
    for i in range(n + 1):
        t = i / n
        a = ang0 + sentido * t * total
        r = R * (1 - 0.88 * t)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def ruta(pts):
    return 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)


def hilo(d, w=2.4):
    w = w * 1.55
    return (f'<path d="{d}" fill="none" stroke="{SOMBRA}" stroke-width="{w + 1.2:.1f}" stroke-linecap="round" stroke-linejoin="round" opacity=".35" transform="translate(1.2 1.6)"/>'
            f'<path d="{d}" fill="none" stroke="{BASE}" stroke-width="{w:.1f}" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{d}" fill="none" stroke="{LUZ}" stroke-width="{w * 0.45:.1f}" stroke-linecap="round" stroke-dasharray="1.4 2.2"/>')


def granos(pts, r=2.6):
    out = []
    for x, y in pts:
        out.append(f'<circle cx="{x + 0.8:.1f}" cy="{y + 1.1:.1f}" r="{r + 0.6:.1f}" fill="{SOMBRA}" opacity=".3"/>'
                   f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{BASE}"/>'
                   f'<circle cx="{x - r * 0.35:.1f}" cy="{y - r * 0.35:.1f}" r="{r * 0.38:.1f}" fill="{LUZ}"/>')
    return ''.join(out)


def svg(w, h, cuerpo):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
            f'<title>Adorno de filigrana</title>{cuerpo}</svg>')


def pluma():
    W, H = 300, 620
    x0, yb, yt = 150, 600, 24
    cuerpo = []
    # raquis (eje de la pluma), un poco curvo
    eje = [(x0 + 10 * math.sin(math.pi * t), yb - (yb - yt) * t) for t in [i / 60 for i in range(61)]]
    # contorno: ancho que crece y se cierra arriba
    def ancho(t):
        return 118 * math.sin(math.pi * min(1, t * 1.05)) ** 0.75 if t > 0.12 else 0
    izq, der = [], []
    for i in range(61):
        t = 0.12 + 0.88 * i / 60
        y = yb - (yb - yt) * t
        xe = x0 + 10 * math.sin(math.pi * t)
        a = ancho(t)
        izq.append((xe - a, y)); der.append((xe + a * 0.92, y))
    base_y = yb - (yb - yt) * 0.12
    contorno = [(x0 + 10 * math.sin(math.pi * 0.12), base_y)] + izq + der[::-1] + [(x0 + 10 * math.sin(math.pi * 0.12), base_y)]
    cuerpo.append(hilo(ruta(contorno), 3.2))
    cuerpo.append(hilo(ruta(eje), 3.6))
    # espirales a cada lado del eje
    for k in range(8):
        t = 0.2 + 0.72 * k / 7
        y = yb - (yb - yt) * t
        xe = x0 + 10 * math.sin(math.pi * t)
        a = ancho(t)
        if a < 22:
            continue
        r = min(a * 0.42, 30)
        for lado in (-1, 1):
            cx = xe + lado * (a * 0.5)
            ang0 = math.pi if lado > 0 else 0  # empieza del lado del eje
            pts = espiral(cx, y, r, 1.9, ang0, sentido=lado)
            cuerpo.append(hilo(ruta(pts), 2.2))
    cuerpo.append(granos([eje[0], eje[-1]] + [contorno[len(contorno) // 2]], 3.6))
    return svg(W, H, ''.join(cuerpo))


def ese():
    W, H = 420, 300
    c1, c2, R = (112, 118), (308, 182), 86
    s1 = espiral(c1[0], c1[1], R, 2.3, math.pi / 2, sentido=-1)
    s2 = espiral(c2[0], c2[1], R, 2.3, -math.pi / 2, sentido=-1)
    une = f'M{s1[0][0]:.1f},{s1[0][1]:.1f} C{c1[0] + 120:.1f},{c1[1] + R:.1f} {c2[0] - 120:.1f},{c2[1] - R:.1f} {s2[0][0]:.1f},{s2[0][1]:.1f}'
    cuerpo = hilo(une, 3.6) + hilo(ruta(s1), 2.6) + hilo(ruta(s2), 2.6)
    # espirales pequeñas que acompañan la curva
    cuerpo += hilo(ruta(espiral(214, 112, 26, 1.6, math.pi, 1)), 2.0)
    cuerpo += hilo(ruta(espiral(206, 192, 26, 1.6, 0, 1)), 2.0)
    cuerpo += granos([(210, 150), (40, 120), (380, 180)], 4)
    return svg(W, H, cuerpo)


def gota():
    W, H = 300, 380
    cx, cy, R = 150, 236, 118
    pts = []
    for i in range(121):
        a = -math.pi / 2 + 2 * math.pi * i / 120
        r = R * (1 - 0.0 * math.sin(a))
        x = cx + r * math.cos(a)
        y = cy + r * math.sin(a)
        # punta hacia arriba
        if math.sin(a) < 0:
            k = -math.sin(a)
            x = cx + (x - cx) * (1 - k ** 1.6 * 0.95)
            y = cy + (y - cy) * (1 + k * 0.62)
        pts.append((x, y))
    cuerpo = hilo(ruta(pts), 3.4)
    cuerpo += hilo(ruta(espiral(cx - 44, cy + 26, 44, 2.0, 0, -1)), 2.2)
    cuerpo += hilo(ruta(espiral(cx + 44, cy + 26, 44, 2.0, math.pi, 1)), 2.2)
    cuerpo += hilo(ruta(espiral(cx, cy - 64, 30, 1.7, math.pi / 2, 1)), 2.0)
    cuerpo += granos([(cx, cy + 92), (cx - 88, cy - 4), (cx + 88, cy - 4), (cx, 24)], 4)
    return svg(W, H, cuerpo)


def mini():
    W = H = 100
    cuerpo = hilo(ruta(espiral(36, 54, 26, 2.2, math.pi / 2, -1)), 3.0)
    cuerpo += hilo(ruta(espiral(66, 44, 26, 2.2, -math.pi / 2, -1)), 3.0)
    return svg(W, H, cuerpo)


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for nombre, f in (('filigrana-1', pluma), ('filigrana-2', ese), ('filigrana-3', gota), ('filigrana-mini', mini)):
        open(os.path.join(out, nombre + '.svg'), 'w').write(f())
        print(nombre)


if __name__ == '__main__':
    main()
