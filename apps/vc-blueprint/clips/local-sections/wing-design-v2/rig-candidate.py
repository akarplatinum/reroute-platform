# Static two-wing design candidate. No video entry point.
import math
from html import escape
INK="#26313a"
PAPER="#f7f3e9"

def clamp(x):
    return max(0, min(1, x))

def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)

def lerp(a, b, q):
    return a + (b - a) * q

def rect(x, y, w, h, fill, rx=0, stroke='none', sw=1):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'

def path(d, fill='none', stroke='none', sw=2):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>'

def ell(x, y, rx, ry, fill, opacity=1):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" opacity="{opacity}"/>'

def text(x, y, s, size=24, color=INK, bold=False, anchor='start'):
    return f'<text x="{x}" y="{y}" font-family="DejaVu Sans" font-size="{size}" fill="{color}" font-weight="{(700 if bold else 400)}" text-anchor="{anchor}">{escape(s)}</text>'

def reach(t):
    return ease((t - 0.62) / 0.5) * (1 - ease((t - 2.25) / 0.65))

def bird(which, t, x, y, scale=2.05, face=1, wing_open=None):
    primary = '#a67639' if which == 0 else '#477c72'
    breast = '#e6bb6e' if which == 0 else '#a7c9a5'
    dark = '#77502e' if which == 0 else '#31594f'
    age = t - 4.7
    compression = 0
    if which == 1 and 0 <= age < 0.2:
        compression = 0.9 * math.sin(age / 0.2 * math.pi / 2)
    elif which == 1 and 0.2 <= age < 0.65:
        compression = 0.9 * (1 - ease((age - 0.2) / 0.45))
    if which == 0:
        gaze = 0.5 * ease((t - 0.2) / 0.15) * (1 - ease((t - 2.8) / 0.2)) + ease((t - 5.04) / 0.13)
        turn = -9 * ease((t - 0.38) / 0.3) * (1 - ease((t - 2.85) / 0.3)) + 9 * ease((t - 5.2) / 0.25)
        q = reach(t)
        bodyshift = -4 * ease((t - 0.8) / 0.3) * (1 - ease((t - 2.4) / 0.5)) + 3 * ease((t - 5.36) / 0.3)
    else:
        gaze = -0.65 + ease((t - 6.28) / 0.15) * 1.4
        turn = 6 + 6 * ease((t - 6.46) / 0.28)
        q = 0.08 * ease((t - 5.5) / 0.3)
        bodyshift = 0
    if wing_open is not None:
        q = wing_open
    c = compression * 16
    sy = 1 - 0.105 * compression
    sx = 1 + 0.05 * compression
    s = f'<g transform="translate({x:.3f} {y:.3f}) scale({scale * face} {scale})">'
    for xx in [-23, 23]:
        s += path(f'M{xx} {-39 + c * 0.6} Q{xx + (-6 if xx < 0 else 6)} -16 {xx + 2} -3 L{xx + 15} -3', stroke=dark, sw=5)
    s += f'<g transform="translate({bodyshift:.3f} {c:.3f}) translate(0 -35) scale({sx:.3f} {sy:.3f}) translate(0 35)">'
    tail = 2 * ease((t - 4.82) / 0.3) * (1 - ease((t - 5.2) / 0.3)) if which else 0
    s += path('M-39 -50 Q-87 -64 -76 -35 Q-61 -20 -35 -28Z', dark)
    s += f'<g data-part="far-wing" transform="rotate({12 * q:.3f} -32 -96)">' + path('M-31 -105 Q-61 -110 -76 -85 L-68 -55 L-60 -65 L-51 -46 L-45 -66 L-36 -61 Q-23 -86 -31 -105Z', dark, primary, 1.2) + path('M-41 -95 Q-59 -83 -61 -66', stroke=breast, sw=1.4) + '</g>'
    s += path('M-39 -113 Q-59 -82 -46 -43 Q-30 -14 9 -23 Q57 -25 54 -75 Q53 -116 16 -124 Q-19 -132 -39 -113Z', primary)
    s += path('M3 -111 Q33 -117 42 -80 Q49 -45 18 -31 Q-3 -22 -12 -42 Q-22 -81 3 -111Z', breast)
    for j in range(3):
        s += path(f'M{-23 + j * 13} -61 q4 6 9 0', stroke=dark, sw=1.6)
    s += path('M-17 -117 Q-10 -132 12 -128 L25 -110 Q5 -101 -17 -117Z', primary)
    s += f'<g transform="rotate({turn:.3f} 0 -128)">'
    s += path('M-39 -151 C-48 -191 -22 -212 8 -207 C39 -204 53 -183 47 -157 C40 -132 22 -116 -2 -119 C-22 -121 -34 -132 -39 -151Z', primary)
    s += path('M-21 -192 Q-9 -204 9 -200', stroke=breast, sw=3)
    if which == 0:
        s += path('M-7 -205 Q-27 -241 -11 -246 Q2 -242 1 -208Z', dark)
    else:
        s += path('M-12 -205 Q-18 -225 -3 -215 Q9 -234 15 -212 Q31 -222 29 -202Z', dark)
    blink = abs(t - (2.95 if which == 0 else 5.45)) < 0.065
    glare = ease((t - (7 if which == 0 else 7.48)) / 0.25)
    for j, (ex, ey) in enumerate([(8, -171), (31, -169 + (3 if which else 0))]):
        if blink:
            s += path(f'M{ex - 8} {ey}q8 3 16 0', stroke=INK, sw=2.2)
        else:
            pupil_y = ey + 0.5 + (-3 * ease((t - 0.2) / 0.15) * (1 - ease((t - 2.8) / 0.2)) if which == 0 else 0)
            s += ell(ex, ey, 9, 10, PAPER) + ell(ex + gaze * 3.2, pupil_y, 2.7, 3.5, INK) + ell(ex + gaze * 3.2 - 0.7, pupil_y - 1.2, 0.6, 0.8, 'white')
        if glare:
            s += path(f'M{ex - 9} {ey - 15 + glare * (3 if j == 0 else 7)}l17 {glare * (-4 if j else 4)}', stroke=dark, sw=2.4)
    s += path('M31 -155 Q46 -160 54 -150 L38 -140Z', '#d09a52') + path('M38 -147l15-3', stroke=dark, sw=1.3)
    s += '</g>'
    s += f'<g data-part="near-wing" transform="rotate({-52 * q:.3f} 28 -94)">'
    s += path('M24 -104 Q53 -114 73 -88 Q79 -77 67 -62 L59 -51 L50 -64 L43 -51 L35 -68 L25 -61 Q11 -84 24 -104Z', breast, primary, 1.6)
    s += path('M29 -97 Q46 -94 59 -76 M28 -91 Q38 -83 43 -69', stroke=primary, sw=1.5)
    s += '</g>'
    s += '</g></g>'
    return s
