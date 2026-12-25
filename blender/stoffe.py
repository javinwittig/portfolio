"""Gealterte Materialien: Abrieb an Kanten, Kratzer, Schmutz in Fugen, Staub, Rost. Größen sind in Szeneneinheiten."""
from bausteine import *

SCHMUTZ, STAUB, ROST = '#2a1c11', '#9a7f5f', '#6d3517'


def _dreh(m, scale, rot):
    q = m.n('Mapping'); m.link(m.co, q.inputs[0]); q.inputs['Scale'].default_value = scale; q.inputs['Rotation'].default_value = rot; return q.outputs[0]


def fugen(m, weit=.03):
    """1 in Fugen und Ecken, 0 auf freien Flächen."""
    a = m.n('AmbientOcclusion', samples=8, only_local=True); a.inputs['Distance'].default_value = weit; return m.math('SUBTRACT', 1., a.outputs['AO'])


def alt(m, c, rough=.45, metall=0., kante='#b7ab9c', abrieb=.7, kratzer=.5, schmutz=.7, staub=.25, rost=0., korn=.12, fein=60., radius=.006, weit=.035, hoehe=None, kante_metall=1., staubton=STAUB, kante_rau=.3):
    """Schichtet Alterung über eine Grundfarbe (Farbe oder Knotenausgang)."""
    v = m.map((1, 1, 1)); P = lambda a, b: m.math('MULTIPLY', a, b); A = lambda a, b: m.math('ADD', a, b); V = lambda a, w: P(m.math('SUBTRACT', a, .5), w)
    n1, n2, n3 = m.noise(v, 3.1, 8, .64), m.noise(v, 15, 8, .7), m.noise(v, fein, 5, .62)
    c = m.mix(P(m.step(n1, .36, .72), .55), c, '#7d7068', 'MULTIPLY')
    ka = P(m.step(A(m.edges(radius), V(n2, .62)), .15, .23), abrieb)
    kr = None
    for i, (s, r) in enumerate((((2.2, 85, 85), (.3, .2, .5)), ((2.6, 60, 60), (.9, 1.2, -.4)), ((3.5, 130, 130), (-.5, .5, 1.3)))):
        q = P(m.step(m.noise(_dreh(m, s, r), 1.5, 3, .55), .675 + .012 * i, .7 + .012 * i), m.step(m.noise(_dreh(m, (1, 1, 1), (i, 2, 1)), 4.5, 4, .6), .47, .6)); kr = q if kr is None else m.math('MAXIMUM', kr, q)
    kr = P(kr, kratzer); ab = m.math('MAXIMUM', ka, P(kr, .8), clamp=True)
    fu = fugen(m, weit); sm = m.math('MULTIPLY', m.step(A(fu, V(n2, .55)), .22, .62), schmutz, clamp=True); st = P(m.step(A(n1, V(n2, .5)), .5, .8), staub)
    c = m.mix(ab, c, kante); rf = m.math('ADD', m.math('MULTIPLY_ADD', n1, .34, rough - .17), V(n3, .16))
    if rost:
        ro = P(m.step(A(P(fu, .45), n2), .6, .74), rost); rc = m.ramp(n3, [(.3, '#3a1a0b'), (.55, ROST), (.8, '#a85c2a')]); c = m.mix(ro, c, rc)
    else: ro = 0.
    c = m.mix(sm, c, SCHMUTZ); c = m.mix(st, c, staubton)
    mix1 = lambda f, a, b: m.math('ADD', P(m.math('SUBTRACT', 1., f), a), P(f, b))
    rf = mix1(ab, rf, kante_rau); rf = mix1(sm, rf, .78); rf = mix1(st, rf, .9)
    me = mix1(ab, metall, kante_metall); me = mix1(m.math('MAXIMUM', sm, st), me, 0.)
    if rost: rf = mix1(ro, rf, .85); me = mix1(ro, me, 0.)
    h = A(P(n3, korn * 2.2), P(n2, korn * 1.4)); h = m.math('SUBTRACT', h, P(ab, .3)); h = m.math('SUBTRACT', h, P(kr, .45)); h = A(h, P(sm, .25))
    if rost: h = A(h, P(ro, .4))
    if hoehe is not None: h = A(h, hoehe)
    m.bump(h, .55, .0032); return m.out(c, m.math('MINIMUM', m.math('MAXIMUM', rf, .06), 1.), me)


def neu(n): return M(n)
def dunkelmetall(n='dunkel', c='#6b645c', rough=.38, **k): return alt(M(n), c, rough, 1., **{**dict(kante='#cfc4b6', abrieb=.75, kratzer=.5, schmutz=.62, staub=.16, rost=.22, korn=.16, fein=75), **k})
def guss(n='guss', c='#403b37', **k): return alt(M(n), c, .6, .85, **{**dict(kante='#a0958a', abrieb=.6, kratzer=.25, schmutz=.55, staub=.22, rost=.35, korn=.42, fein=95), **k})
def blank(n='blank', c='#c2b8ad', rough=.27, **k): return alt(M(n), c, rough, 1., **{**dict(kante='#d8cfc3', abrieb=.4, kratzer=.55, schmutz=.8, staub=.12, rost=.15, korn=.05, fein=40), **k})
def schwarzgummi(n='gummi', c='#2a2725', **k): return alt(M(n), c, .74, 0., **{**dict(kante='#4b443d', abrieb=.6, kante_metall=0., kante_rau=.8, kratzer=.15, schmutz=.4, staub=.45, korn=.5, fein=130), **k})
def altlack(n, c, unter='#8f867a', rough=.4, **k): return alt(M(n), c, rough, 0., **{**dict(kante=unter, abrieb=.85, kratzer=.55, schmutz=.75, staub=.24, rost=.4, korn=.1, fein=80), **k})
def altplast(n, c, unter=None, rough=.45, **k): return alt(M(n), c, rough, 0., **{**dict(kante=unter or c, abrieb=.35, kante_metall=0., kante_rau=.6, kratzer=.4, schmutz=.65, staub=.2, korn=.14, fein=110), **k})
