"""SOUND-01: the sounds the owner chose on the listening page (2026-12-23), one function per sound, rendered from a recipe with `"synth": "riff"`.

  voice      the name of the sound here
  peak_db    the sample peak of the export (gain only): set so that the sound is as loud (K-weighted) as the one it replaced, which is how the owner compared them
  layers     the recorded CC0 parts a voice uses (the landings, two ends): listed for the licence check, read by `kenney` and `rattle` below
  loop       a loop is already seamless when it leaves the voice (the end is faded into the beginning)

Nothing is filtered or compressed afterwards: what was heard is what is exported.
"""
import functools
import io
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

from . import dsp
from .riff_synth import (SR, amp, bp, brown, bubbles, cymbal, drops, env, finish, fftconvolve, guitar, hp, kick, loop, lp, mix, modes, moving, noise, peak, power, rng, room,
                         smooth, snare, stick, string, tom, unit)

ROOT = Path(__file__).resolve().parents[2]
KENNEY = 'assets/audio/source/kenney/kenney_impact-sounds.zip'
RATTLE = 'assets/audio/source/opengameart/rattle1.wav'
G1, G2, C3, D3, G3, B3, D4, G4, B4, D5 = 98.0 / 2, 98.0, 130.81, 146.83, 196.0, 246.94, 293.66, 392.0, 493.88, 587.33
VOICES = {}


def voice(peak_fade=.08, looped=False, parts=()):
    """Registers a voice. One-shots end in a fade of `peak_fade` seconds; `parts` are the recorded sources it uses."""
    def add(fn):
        VOICES[fn.__name__] = dict(render=fn, fade=peak_fade, loop=looped, parts=parts)
        return fn
    return add


# ------------------------------------------------------------------------------------------------ recorded parts (CC0)
def resample(x, rate, pitch=1.0):
    n = int(len(x) * SR / rate / pitch)
    return np.interp(np.arange(n) * rate * pitch / SR, np.arange(len(x)), x)


def kenney(name, pitch=1.0):
    import zipfile
    x, rate = sf.read(io.BytesIO(zipfile.ZipFile(ROOT / KENNEY).read('Audio/%s.ogg' % name)), always_2d=True)
    return resample(x.mean(1), rate, pitch)


def rattle(start, seconds):
    x, rate = sf.read(ROOT / RATTLE, always_2d=True)
    a = int(start * SR)
    return resample(x.mean(1), rate)[a:a + int(seconds * SR)]


def hit(*names): return tuple(dict(source=KENNEY, member='Audio/%s.ogg' % n) for n in names)


RATTLE_PART = (dict(source=RATTLE),)


# ------------------------------------------------------------------------------------------------ race calls: a drummer and a guitarist
def chug(f, seed, d=.16): return finish(guitar(power(f), d, seed, mute=1.0, gain=46, strum=.003), fade=.03)


@voice()
def countdown():                                           # the drummer counts in with the sticks, a muted low string under it
    return room(mix(.24, (0, 1, stick(3)), (.002, .55, chug(G2, 11, .2))), d=.09, wet=.12, tail=.12)


@voice()
def go():                                                  # open power chord, crash, kick and snare
    return room(mix(1.5, (0, 1, guitar(power(G2) + [G3 * 1.4983], 1.5, 21, sustain=.9992)), (0, .5, cymbal(5, 1.5, .55)), (0, .75, kick(6)), (0, .4, snare(7))), d=.2, wet=.1, tail=.25)[:int(1.6 * SR)]


@voice()
def new_lap():                                             # two muted strokes and a short open chord
    return room(mix(.75, (0, .75, chug(G2, 31, .11)), (.105, .75, chug(G2, 32, .11)), (.21, 1, guitar(power(D3), .54, 33)), (.21, .45, snare(8, .3))), d=.12, wet=.1, tail=.15)


@voice()
def final_lap():                                           # snare roll, climbing riff, crash and a ringing chord
    roll = [(i * .075, .3 + .09 * i, snare(40 + i, .16)) for i in range(4)]
    return room(mix(1.7, *roll, (0, .7, chug(G2, 51, .15)), (.15, .75, chug(118.0 * .9438, 52, .15)), (.3, 1, guitar(power(D3) + [D3 * 2 * 1.4983], 1.4, 53, sustain=.9992, vib=2.2)),
                    (.3, .55, cymbal(54, 1.4, .5)), (.3, .7, kick(55))), d=.2, wet=.1, tail=.25)[:int(1.8 * SR)]


@voice()
def finish_line():                                         # the last bar of a concert
    return room(mix(2.6, (0, .8, guitar(power(D3), .26, 61)), (0, .6, kick(62)), (.2, .8, guitar(power(C3), .26, 63)), (.2, .6, kick(64)), (.4, 1, guitar(power(G2) + [G3, B3, D4], 2.2, 65, sustain=.9994)),
                    (.4, .6, cymbal(66, 2.2, .8)), (.4, .75, kick(67)), (.62, .35, tom(68, 130)), (.74, .38, tom(69, 104)), (.86, .42, tom(70, 82))), d=.28, wet=.12, tail=.3)[:int(2.7 * SR)]


# ------------------------------------------------------------------------------------------------ tyres
@functools.lru_cache(1)
def squeal():                                              # rubber that sticks and slips: two close, wandering tones that break up
    d = 2.75; n = int(d * SR); r = rng(201)
    f = 820 + 150 * smooth(r, n, 5) + 40 * smooth(r, n, 23); grip = .25 + .75 * smooth(r, n, 13) ** 1.6
    ph = 2 * np.pi * np.cumsum(f * (1 + .012 * smooth(r, n, 90))) / SR
    x = (np.sin(ph) + .55 * np.sin(1.507 * ph + 1) + .4 * np.sin(2 * ph) + .22 * np.sin(3 * ph)) * grip
    return np.tanh(1.6 * x * (1 + .5 * bp(noise(d, 202), 40, 160))), r


@voice(looped=True)
def drift_loop():
    import copy
    x, r = squeal(); r = copy.deepcopy(r); d = 2.75; n = len(x)
    scrub = bp(noise(d, 203), 260, 1500) * (.55 + .45 * np.sin(2 * np.pi * 61 * np.arange(n) / SR)) * (.6 + .4 * smooth(r, n, 9))
    return loop(.42 * x + 1.5 * scrub / np.std(scrub) * .3 + .10 * bp(noise(d, 204), 2500, 6000), .35)


@voice(.05)
def drift_start():
    m = int(.26 * SR)
    chirp = np.sin(2 * np.pi * np.cumsum(np.interp(np.arange(m), [0, m], [1250, 760])) / SR) * env(m, .02, .08)
    return mix(.34, (0, 1, bp(noise(.3, 211), 300, 1800) * env(int(.3 * SR), .012, .07)), (0, .75, chirp))


@voice(.05, parts=hit('impactSoft_medium_001'))
def drift_release():
    return mix(.3, (0, 1, bp(noise(.26, 212), 250, 1300) * env(int(.26 * SR), .004, .05)), (0, .4, kenney('impactSoft_medium_001', 1.2)))


# ------------------------------------------------------------------------------------------------ boost: a pick scrape into a burst of flame, a jet, the flame goes out
@voice(.3)
def boost_start():
    n = int(.42 * SR); t = np.arange(n) / SR; rate = np.interp(t, [0, .42], [70, 420])
    saw = ((np.cumsum(rate) / SR) % 1) < .12; scrape_ = amp(bp(saw * 1.0 + .15 * noise(.42, 220), 500, 5200), 30, bass=2) * env(n, .01, .3)
    burst = brown(1.0, 221) * env(int(1.0 * SR), .03, .3); burst = burst / np.std(burst) + .55 * bp(noise(1.0, 222), 300, 2600) * env(int(1.0 * SR), .02, .16)
    return mix(1.0, (0, .5, scrape_), (.05, 1, burst), (.04, .85, kick(223, .4, 44)))


@voice(looped=True)
def boost_loop():
    d = 2.9; n = int(d * SR); t = np.arange(n) / SR; r = rng(230)
    roar = brown(d, 231); roar = roar / np.std(roar) * (.65 + .35 * smooth(r, n, 21)); jet = bp(noise(d, 232), 380, 1700) * (.5 + .5 * smooth(r, n, 34))
    w = 1180 * (1 + .012 * np.sin(2 * np.pi * 1.6 * t / 1.0)); whine = np.sin(2 * np.pi * np.cumsum(w) / SR) + .5 * np.sin(2 * np.pi * np.cumsum(w * 1.498) / SR)
    return loop(np.tanh(.42 * roar) + .55 * jet + .055 * whine, .35)


@voice(.2, parts=hit('impactSoft_heavy_002'))
def boost_end():
    n = int(.7 * SR); x = brown(.7, 240)
    x = moving(x / np.std(x) + .8 * noise(.7, 241), np.interp(np.arange(n) / SR, [0, .7], [1500, 160]), .8) * env(n, .005, .2)
    return mix(.7, (0, 1, x), (.02, .35, kenney('impactSoft_heavy_002', .8)))


# ------------------------------------------------------------------------------------------------ jump and landing
@voice(.05, parts=RATTLE_PART)
def jump():                                                # the springs let go, the air takes over
    t = np.arange(int(.32 * SR)) / SR; spring = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / q) for f, q in ((214, .07), (347, .05), (561, .03)))
    m = int(.4 * SR); gust = moving(noise(.4, 250), np.interp(np.arange(m) / SR, [0, .25, .4], [500, 2400, 1700]), 1.1) * env(m, .05, .13)
    return mix(.45, (0, .7, spring), (0, 1, gust), (0, .6, hp(rattle(0, .2), 600)))


@voice(looped=True)
def airtime():                                             # wind round the helmet, above the engine and the bass of the music
    d = 2.75; n = int(d * SR); r = rng(260); gust = .45 + .55 * smooth(r, n, 3); c = 1500 + 1300 * smooth(r, n, 2.2)
    return loop((unit(moving(noise(d, 261), c, 1.3)) + .55 * unit(moving(noise(d, 262), 2.05 * c, 7)) + .25 * unit(bp(noise(d, 263), 250, 700))) * gust, .35)


def body(d, s, lo, hi, q): return bp(noise(d, s), lo, hi) * env(int(d * SR), .002, q)      # the chassis takes the blow


def knock(s, f, d, q):                                     # frame and suspension: a hollow knock, the part small speakers can play
    r = rng(s); t = np.arange(int(d * SR)) / SR
    return sum(r.uniform(.4, 1) * np.sin(2 * np.pi * f * k * t + r.uniform(0, 6)) * np.exp(-t / (q / (1 + .4 * i))) for i, k in enumerate((1, 1.47, 2.09, 2.76, 3.4, 4.3))) + \
        1.2 * bp(r.normal(0, 1, len(t)), 900, 5200) * np.exp(-t / .006)


@voice(.05, parts=hit('impactSoft_medium_000') + RATTLE_PART)
def landing_light():
    return mix(.45, (0, .55, hp(kenney('impactSoft_medium_000'), 160)), (0, 1, knock(276, 620, .3, .035)), (.02, .55, hp(rattle(.1, .3), 700) * env(int(.3 * SR), .002, .07)),
               (0, .22, body(.25, 273, 180, 900, .035)))


@voice(.05, parts=hit('impactSoft_heavy_001', 'impactPlate_medium_002') + RATTLE_PART)
def landing_medium():
    return mix(.6, (0, .5, hp(kenney('impactSoft_heavy_001'), 130)), (0, 1, knock(277, 430, .4, .055)), (.004, .6, hp(kenney('impactPlate_medium_002', .85), 500)),
               (.035, .75, hp(rattle(.1, .4), 600) * env(int(.4 * SR), .002, .1)), (0, .3, body(.35, 274, 140, 800, .055)), (0, .25, kick(271, .3, 56)))


@voice(.05, parts=hit('impactPlate_heavy_001', 'impactMetal_heavy_003', 'impactMetal_medium_004') + RATTLE_PART)
def landing_heavy():
    m = int(.22 * SR)
    return mix(.95, (0, .4, kick(272, .5, 48)), (0, 1, knock(278, 290, .6, .09)), (.0, .7, hp(kenney('impactPlate_heavy_001', .8), 350)), (.005, .7, hp(kenney('impactMetal_heavy_003', .75), 400)),
               (.05, .8, hp(rattle(.1, .6), 500) * env(int(.6 * SR), .002, .16)), (.13, .6, knock(279, 380, .35, .05)), (.13, .4, hp(kenney('impactMetal_medium_004', .7), 400)),
               (.0, .4, squeal()[0][:m] * env(m, .02, .06)))


@voice(looped=True)
def scrape():                                              # bodywork along a wall: a metal body that is dragged, sticks and tears free
    d = 2.4; n = int(d * SR); r = rng(280)
    drag = noise(d, 281) * (.25 + .75 * smooth(r, n, 27) ** 2) + 6 * (r.uniform(0, 1, n) < 60 / SR); metal = modes(drag, r, 420, 5200, 22, 38)
    return loop(metal / np.std(metal) + .35 * bp(noise(d, 282), 180, 900) * (.4 + .6 * smooth(r, n, 18)), .35)


# ------------------------------------------------------------------------------------------------ water: single drops and bubbles instead of filtered noise
@voice(.2)
def wx_splash():
    n = int(.95 * SR); r = rng(290); m = int(.8 * SR)
    sheet = moving(noise(.95, 291), np.interp(np.arange(n) / SR, [0, .08, .95], [700, 2100, 900]), .6) * env(n, .018, .13)
    return mix(.95, (0, 1, sheet), (.02, .75, bubbles(int(.9 * SR), r, 170, spread=.22)), (.12, .35, drops(m, r, 600, 1500, 7000) * env(m, .05, .25)))


@voice(looped=True)
def wx_tire_wet():
    d = 2.4; n = int(d * SR); r = rng(300); hiss = bp(noise(d, 301), 1300, 6500) * (.6 + .4 * smooth(r, n, 30))
    return loop(hiss / np.std(hiss) * .5 + .5 * drops(n, r, 900, 900, 5200, .003) + .5 * bp(noise(d, 302), 220, 700) / 1.0, .35)


def rain(rate, bed, seed):
    d = 10.5; n = int(d * SR); r = rng(seed); x = drops(n, r, rate, 1100, 9000, .0022); x /= np.std(x); far = bp(noise(d, seed + 1), 500, 7000); far /= np.std(far)
    return loop(x + bed * 3 * far * (.75 + .25 * smooth(r, n, .6)), .6)


@voice(looped=True)
def wx_rain_light(): return rain(420, .05, 310)


@voice(looped=True)
def wx_rain_heavy(): return rain(2600, .3, 320)


# ------------------------------------------------------------------------------------------------ the five places
BED = 25.5                                                 # seconds of a bed before its end is faded into its beginning


def bed_time(): n = int(BED * SR); return n, np.arange(n) / SR
def bed_brown(d, s): return unit(brown(d, s))


def hall(x, seed, d, tail, bright=4200):                   # the source far away in a big space, almost only reverberation
    m = int(tail * SR); r = rng(seed); ir = r.normal(0, 1, m) * np.exp(-np.arange(m) / SR / d)
    ir = lp(ir, bright) + .6 * lp(r.normal(0, 1, m), 900) * np.exp(-np.arange(m) / SR / (d * 1.5)); ir /= np.sqrt((ir ** 2).sum())
    return fftconvolve(x, ir)[:len(x)]


def wind(d, s, lo, hi, q, rate): r = rng(s); m = int(d * SR); return moving(noise(d, s + 1), lo + (hi - lo) * smooth(r, m, rate), q) * (.3 + .7 * smooth(r, m, rate * .7))


def strike(f, d, s, m=9):                                  # a bar of metal: inharmonic modes
    r = rng(s); k = int(d * SR); t = np.arange(k) / SR
    return sum(r.uniform(.3, 1) / (1 + .25 * i) * np.sin(2 * np.pi * f * (1 + .75 * i + .28 * i * i) * t + r.uniform(0, 6)) * np.exp(-t / (d * .28 / (1 + .35 * i))) for i in range(m)) + \
        .5 * bp(r.normal(0, 1, k), 1500, 8000) * np.exp(-t / .004)


def fire(d, s, crackle=9):
    r = rng(s); m = int(d * SR); x = unit(bp(bed_brown(d, s + 1) * (.6 + .4 * smooth(r, m, 7)), 60, 620)); c = np.zeros(m)
    for _ in range(int(crackle * d)):
        at = r.integers(0, m - 3000); q = r.uniform(.0008, .006); k = 2600; t = np.arange(k) / SR
        c[at:at + k] += r.pareto(2.0) * .6 * np.sin(2 * np.pi * r.uniform(900, 5200) * t) * np.exp(-t / q)
    return x, np.tanh(c)


def place(events):
    n = int(BED * SR); y = np.zeros(n)
    for at, g, x in events:
        i = int(at * SR); k = min(len(x), n - i); y[i:i + k] += g * x[:k]
    return y


@voice(looped=True)
def ambient_arena():                                       # Iron Chorus: PA hum, the drummer of the sound check far away, a guitar being tuned behind the stage
    n, t = bed_time(); r = rng(401)
    hum = sum(a * np.sin(2 * np.pi * 50 * k * t + k) for k, a in ((1, .5), (2, 1), (3, .35), (4, .5), (6, .3), (8, .16))) * (.85 + .15 * smooth(r, n, .5)); far = []
    for bar in range(6):
        for b, g in ((0, 1), (1.5, .7), (2, 1), (3.25, .6)): far.append((.8 + bar * 4 + b, g, kick(410 + bar, .4, 50)))
        for b in (1, 3): far.append((.8 + bar * 4 + b, .5, snare(420 + bar, .3)))
    for at, f in ((3.1, 98.0), (9.0, 146.83), (15.2, 196.0), (20.4, 98.0)): far.append((at, .55, guitar(power(f), 2.4, int(f) + int(at), gain=20)))
    return loop(.10 * hum + .75 * unit(hall(place(far), 402, .9, 3.0, 1900)) + .22 * unit(bp(bed_brown(BED, 403), 120, 900)), 1.5)


@voice(looped=True)
def ambient_scrapyard():                                   # Razorline Riot: a crane motor that starts and stops, sheets that bang in the wind, a grinder far off
    n, t = bed_time(); r = rng(431); mot = np.clip(4 * smooth(r, n, .22) - 1.6, 0, 1); w = 74 * (.75 + .25 * mot); ph = 2 * np.pi * np.cumsum(w) / SR
    motor = np.tanh(2.2 * (np.sin(ph) + .6 * np.sin(2 * ph) + .5 * np.sin(5.02 * ph))) * mot; ev = []
    for i in range(17): ev.append((r.uniform(.3, BED - 2.5), r.uniform(.25, 1), strike(r.uniform(95, 420), r.uniform(.5, 1.6), 440 + i, 7)))
    grind = bp(noise(BED, 433), 2600, 6200) * np.clip(5 * smooth(rng(432), n, .3) - 3, 0, 1) * (.7 + .3 * np.sin(2 * np.pi * 97 * t))
    return loop(.22 * lp(motor, 700) + .85 * unit(hall(place(ev), 434, .5, 1.8, 3600)) + .16 * unit(wind(BED, 435, 180, 520, 1.2, .5)) + .3 * hall(grind, 436, .3, .8, 6000), 1.5)


@voice(looped=True)
def ambient_cathedral():                                   # Cathedral Circuit: wind through the nave, an organ far away that holds one open chord (no third: it fits any music)
    n, t = bed_time()

    def pipe(f, s):
        r = rng(s); v = 1 + .0016 * np.sin(2 * np.pi * r.uniform(.4, .9) * t + r.uniform(0, 6)); ph = 2 * np.pi * np.cumsum(f * v) / SR
        return sum(a * np.sin(k * ph + r.uniform(0, 6)) for k, a in ((1, 1), (2, .55), (3, .22), (4, .3), (6, .1), (8, .12)))
    organ = sum(g * pipe(f, 450 + i) * (.35 + .65 * smooth(rng(460 + i), n, .16)) for i, (f, g) in enumerate(((49.0, .8), (98.0, 1), (146.83, .6), (196.0, .55), (293.66, .3), (392.0, .22))))
    return loop(.62 * unit(hall(organ, 451, 1.6, 5.0, 2600)) + .5 * unit(wind(BED, 452, 210, 640, 5, .35)) + .3 * unit(wind(BED, 454, 480, 1150, 14, .3)), 3.0)


@voice(looped=True)
def ambient_forge():                                       # Thunderforge: hammers on the anvil in the hall, the roar of the furnace, thunder over the mountain
    n, _ = bed_time(); r = rng(471); ev = []
    for i in range(9): b = .6 + i * 2.72 + r.uniform(-.05, .05); ev += [(b, 1, strike(233, 1.4, 480)), (b + .42, .35, strike(466, .7, 481)), (b + .68, .3, strike(466, .7, 482))]
    fr, cr = fire(BED, 472, 5); th = np.zeros(n)
    for at, g in ((4.5, .7), (16.0, 1)):
        k = int(6.5 * SR); q = np.arange(k) / SR; x = lp(bed_brown(6.5, 490 + int(at)), 170) * np.minimum(1, q / .12) * np.exp(-q / 1.7) * (.35 + .65 * smooth(rng(491 + int(at)), k, 5))
        i = int(at * SR); m = min(k, n - i); th[i:i + m] += g * x[:m]
    return loop(.5 * unit(hall(place(ev), 473, .8, 2.6, 4200)) + .5 * fr + .12 * cr + 1.1 * th, 1.5)


@voice(looped=True)
def ambient_frostfire():                                   # Frostfire Run: a cold howling wind, ice that groans, and close by a crackling fire
    fr, cr = fire(BED, 502, 15); r = rng(503); ice = []
    for i in range(6):
        k = int(1.6 * SR); q = np.arange(k) / SR; f0 = r.uniform(300, 900)
        ice.append((r.uniform(.5, BED - 3), r.uniform(.4, 1), np.sin(2 * np.pi * np.cumsum(f0 * np.exp(-q / .5) + 90) / SR) * np.exp(-q / .35) * np.minimum(1, q / .004)))
    return loop(.55 * unit(wind(BED, 504, 260, 900, 7, .4)) + .35 * unit(wind(BED, 506, 700, 1700, 16, .5)) + .22 * unit(hall(place(ice), 505, .9, 2.5, 5200)) + .26 * fr + .30 * cr, 1.5)


# ------------------------------------------------------------------------------------------------ menu: a finger on the strings, clean and short
def clean(f, d, s, mute=.0, b=.5):
    x = string(f, d, rng(s), sustain=.997, bright=b, mute=mute); m = int(d * SR)
    return peak(lp(x, 5200), 220, .9, 3) * np.exp(-np.arange(m) / SR / (.05 + .5 * (1 - mute)))


def tick(s, f=2300, d=.05): m = int(d * SR); t = np.arange(m) / SR; return bp(rng(s).normal(0, 1, m), f * .6, f * 1.7) * np.exp(-t / .004)


@voice(.05)
def navigate(): return mix(.12, (0, 1, clean(G4, .11, 520, .9)), (0, .5, tick(521)))


@voice(.05)
def confirm(): return mix(.5, (0, .7, clean(G3, .5, 522, .1)), (.012, .8, clean(D4, .48, 523, .1)), (.024, 1, clean(G4, .46, 524, .1)), (0, .35, tick(525)))


@voice(.05)
def back(): return mix(.34, (0, 1, clean(D4, .16, 526, .55)), (.075, .9, clean(G3, .26, 527, .5)), (0, .3, tick(528, 1500)))


@voice(.05)
def disabled(): return mix(.2, (0, 1, clean(98.0, .19, 529, 1.0, .2)), (0, .5, tick(530, 700)), (.07, .7, clean(98.0, .12, 531, 1.0, .2)))


@voice(.05)
def screen_transition():
    x = np.zeros(int(.5 * SR)); m = int(.4 * SR)
    for i in range(6):
        a = int(i * .022 * SR); y = clean([98, D3, 196, D4, 392, D5][i], .36, 533 + i, .35); x[a:a + len(y)] += y * (.6 + .08 * i)
    return mix(.5, (0, 1, x), (0, .3, moving(noise(.4, 540), np.linspace(500, 3000, m), 1.2) * env(m, .1, .09)))


@voice(.05)
def challenge_complete(): return room(mix(.8, (0, .7, guitar([D4], .14, 541, gain=20)), (.09, 1, guitar(power(G3), .7, 542, vib=1.2))), d=.15, wet=.15, tail=.15)


@voice(.05)
def reward_unlock():
    notes = [(i * .07, .7 + .06 * i, guitar([f], .3 if i < 3 else .8, 550 + i, gain=18, vib=2 if i == 3 else 0)) for i, f in enumerate((G3, D4, G4, B4))]
    return room(mix(1.1, *notes, (.21, .3, cymbal(555, .8, .3))), d=.2, wet=.2, tail=.2)


@voice(.05)
def personal_best():
    return room(mix(1.4, (0, .7, guitar(power(D3), .13, 560, mute=.8)), (.1, .7, guitar(power(D3), .13, 561, mute=.8)), (.2, 1, guitar(power(G3), 1.1, 562, vib=2)), (.2, .5, cymbal(563, 1.1, .4)),
                    (.2, .5, kick(564)), (.45, .6, guitar([D5], .8, 565, gain=24, vib=3))), d=.22, wet=.16, tail=.2)


# ------------------------------------------------------------------------------------------------ the second choice of the owner (listening page 2): flames, pressure waves and air; a stage and its audience
FREESOUND = 'assets/audio/source/freesound/%s-hq.mp3'
CHEER, CONCERT, CLAPPING = '397434_4019029', '645337_10678144', '678542_14787385'


def recording(name): return dict(source=FREESOUND % name)


def tape(name, start, end):                                # a piece of a recording, as it is
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(ROOT / (FREESOUND % name)), '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, '<i2')[int(start * SR):int(end * SR)] / 32768


def crowd(name, start, seconds, rise_, fall_):             # a piece of a recorded audience, faded in and out
    x = tape(name, start, start + seconds); t = np.arange(len(x)) / SR
    return hp(x * np.minimum(1, t / rise_) * np.minimum(1, (seconds - t) / fall_).clip(0), 180)


def clock(d): return np.arange(int(d * SR)) / SR
def rise(d, lo, hi, s, q=1.2, p=1.6): t = clock(d) / d; return moving(noise(d, s), lo * (hi / lo) ** t, q) * t ** p
def fall(d, hi, lo, s, q=1.2): t = clock(d) / d; return moving(noise(d, s), hi * (lo / hi) ** t, q) * (1 - t) ** 1.4
def ping(s): return strike(1450, .12, s, 6)
def hum(d, f=50, g=3): t = clock(d); return np.tanh(g * (np.sin(4 * np.pi * f * t) + .6 * np.sin(8 * np.pi * f * t + 1) + .4 * np.sin(12 * np.pi * f * t + 2) + .25 * np.sin(20 * np.pi * f * t)))
def bang(s, d=.4): t = clock(d); k = min(d, .35); return np.tanh(2.2 * unit(bp(noise(d, s), 90, 2600)) * np.exp(-t / .05)) + .7 * np.pad(kick(s, k, 47), (0, max(0, int(d * SR) - int(k * SR))))


def arc(d, s, rate, lo=1200, hi=7500):                      # an electric arc: flashes of random strength, each a hard click with its own colour
    n = int(d * SR); r = rng(s); x = np.zeros(n); at = 0.0
    while at < d - .012:
        k = int(.010 * SR); i = int(at * SR); f = lo * (hi / lo) ** r.uniform(0, 1); t = clock(.010)[:k]
        x[i:i + k] += (r.pareto(2.4) + .25) * (np.sin(2 * np.pi * f * t) + .8 * r.normal(0, 1, k)) * np.exp(-t / r.uniform(.0006, .003)); at += r.exponential(1 / rate)
    return np.tanh(1.2 * x)


def flare(i):                                              # a flame that grows with the stage of the drift
    d, lo, g = ((.32, 300, .5), (.44, 420, .75), (.6, 560, 1))[i]; _, crackle = fire(d, 30 + i, 60)
    b = unit(moving(noise(d, 33 + i), np.interp(clock(d), [0, .06, d], [lo, lo * 3.2, lo * .8]), .7)) * env(int(d * SR), .018, .09 + .05 * i)
    return mix(d, (0, 1, b), (.03, .35, crackle), (0, .35 * g, kick(36 + i, .3, 46 + 8 * i)))


@voice(.12)
def drift_charge_1(): return flare(0)


@voice(.12)
def drift_charge_2(): return flare(1)


@voice(.12)
def drift_charge_3(): return flare(2)


@voice(.2)
def drift_boost():                                         # the exhaust backfires twice, a flame behind it
    n = int(.65 * SR); flame = unit(brown(.65, 49)) * env(n, .02, .17) + .7 * bp(noise(.65, 50), 300, 2400) * env(n, .02, .12)
    return mix(.7, (0, 1, bang(47, .3)), (.085, .7, bang(48, .3)), (.02, .8, flame))


@voice(.1)
def groove_ready(): return mix(.5, (0, .8, rise(.36, 500, 2600, 71)), (.34, 1, ping(72)), (.33, .4, kick(73, .2, 70)))


@voice(.2)
def groove_full(): return mix(.95, (0, .9, rise(.5, 300, 3600, 74, 1.2, 2)), (0, .35, hum(.5, 50) * (clock(.5) / .5)), (.48, 1, bang(75, .4)), (.48, .6, arc(.35, 76, 240) * np.exp(-clock(.35) / .1)))


@voice(.35)
def amplify_start():                                       # air is drawn in, the pressure wave, a crackling tail
    tail = unit(brown(.95, 90)) * env(int(.95 * SR), .02, .3)
    return mix(1.3, (0, .7, rise(.32, 200, 3000, 88, .9, 1.5)), (.3, 1, bang(89, .4)), (.3, .8, tail), (.3, .55, arc(.8, 91, 200) * np.exp(-clock(.8) / .25)))


@voice(.2)
def amplify_end(): return mix(.7, (0, 1, fall(.6, 2600, 140, 92, .9)), (0, .4, hum(.5, 50) * np.linspace(1, 0, int(.5 * SR)) ** 2), (0, .4, ping(93)))


def clunk_parts(*seeds): return tuple(p for s in seeds for p in hit('impactMetal_medium_00%d' % (s % 5), 'impactPlank_medium_00%d' % (s % 5)))
def clunk(s, p=1.0):                                       # a spotlight or a gate locks in place
    return mix(.28, (0, 1, kenney('impactMetal_medium_00%d' % (s % 5), .8 * p)), (.0, .6, kenney('impactPlank_medium_00%d' % (s % 5), .7 * p)), (.035, .5, ping(s)))


@voice(.1, parts=clunk_parts(5, 6) + (recording(CONCERT),))
def solo_entry(): return room(mix(.95, (0, 1, clunk(5, 1.15)), (.13, .9, clunk(6, 1.0)), (.1, .55, crowd(CONCERT, 6.4, .85, .2, .45))), d=.2, wet=.14, tail=.18)


@voice(.1, parts=(recording(CHEER),))
def solo_success(): return room(mix(1.7, (0, 1, crowd(CHEER, 2.2, 1.6, .05, .9)), (0, .45, kick(119, .3, 50))), d=.16, wet=.08, tail=.15)


@voice(.1, parts=hit('impactMetal_heavy_001') + (recording(CLAPPING),))
def shortcut_discovery():                                  # a metal gate gives way, air rushes through, somebody saw it
    gate = mix(.6, (0, 1, kenney('impactMetal_heavy_001', .62)), (0, .7, strike(230, .6, 134, 11)))
    return room(mix(1.15, (0, 1, gate), (.12, .8, fall(.9, 2600, 350, 135)), (.1, .4, crowd(CLAPPING, 11.7, .95, .2, .5))), d=.25, wet=.2, tail=.2)


# ------------------------------------------------------------------------------------------------ the Ice Bridge Winds of Frostfire Run (Sprint 6 F05-T10): the wind rises while it warns, then it falls over the deck
STORM, WINDOW = '876000_19205925', '573194_97550'          # a storm in the open, broad; the moan of the wind at a window, one tone
GUST_RISE, GUST_BLOW, STRIKE = 1.95, 2.5, 1.714            # seconds; the strike comes STRIKE s after the warning starts, the rise dies away under the first moment of the blow


def swell(x, up, down, power=1.0):                         # in over `up` s, out over the last `down` s
    t = np.arange(len(x)) / SR
    return x * np.clip(t / up, 0, 1) ** power * (.5 - .5 * np.cos(np.pi * np.clip((len(x) / SR - t) / down, 0, 1)))


def gale(name, start, seconds, low, up, down, power=1.0): return swell(hp(tape(name, start - .2, start + seconds), low)[int(.2 * SR):], up, down, power)


def freshen(name, start, seconds, p0, p1, low, db):        # the wind freshens: the recording's own swell is evened out, the tone glides from pitch p0 to p1 and grows from `db` to full at the strike
    n = int(seconds * SR); at = np.concatenate([[0], np.cumsum(np.linspace(p0, p1, n))[:-1]])
    x = hp(tape(name, start - .2, start + at[-1] / SR + .05), low)[int(.2 * SR):]; x = np.interp(at, np.arange(len(x)), x)
    k = int(.18 * SR); level = np.sqrt(np.convolve(np.pad(x * x, (k // 2, k - k // 2 - 1), 'edge'), np.ones(k) / k, 'valid')); x = x * (level.max() / np.maximum(level, level.max() * .05)) ** .75
    return swell(x * 10 ** (np.interp(np.arange(n) / SR, [0, STRIKE], [db, 0]) / 20), .12, .25)


@voice(.2, parts=(recording(WINDOW), recording(STORM)))
def gust_rise(): return mix(GUST_RISE, (0, 1, freshen(WINDOW, 120.6, GUST_RISE, 1.3, 1.45, 260, -11)), (0, .3, gale(STORM, 105.75, GUST_RISE, 250, 1.5, .25, .8)))


@voice(.3, parts=(recording(WINDOW), recording(STORM)))
def gust_blow():                                           # the moan goes on where the rise left it and sinks, the storm takes over
    moan = freshen(WINDOW, 122.94, 2.0, 1.43, 1.15, 260, 0)
    return mix(GUST_BLOW, (0, 1, gale(STORM, 206.15, GUST_BLOW, 180, .15, .95)), (0, .6, moan * np.linspace(1, .2, len(moan))))


# ------------------------------------------------------------------------------------------------ export
def samples(name):
    """The sound at full scale: a one-shot with its closing fade, a loop as it is."""
    v = VOICES[name]; x = v['render']()
    return x / np.max(np.abs(x)) if v['loop'] else finish(x, pk=0, fade=v['fade'])


def render(recipe, root):
    v = VOICES[recipe['voice']]
    if [dict(source=p['source'], **({'member': p['member']} if 'member' in p else {})) for p in recipe['layers']] != [dict(p) for p in v['parts']]:
        raise ValueError('the recipe does not list the recorded parts of the voice: ' + recipe['output'])
    if bool(recipe.get('loop')) != v['loop']:
        raise ValueError('loop flag differs from the voice: ' + recipe['output'])
    x = samples(recipe['voice']) * 10 ** (recipe['peak_db'] / 20)
    target = root / recipe['output']; target.parent.mkdir(parents=True, exist_ok=True)
    if target.suffix == '.ogg':
        buffer = io.BytesIO(); sf.write(buffer, x, dsp.RATE, format='WAV', subtype='PCM_16')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'pipe:0', '-c:a', 'libvorbis', '-q:a', '4', '-fflags', '+bitexact', '-flags:a', '+bitexact', str(target)], input=buffer.getvalue(), check=True)
    else:
        sf.write(target, x, dsp.RATE, subtype='PCM_16')
    return dict(duration=len(x) / dsp.RATE, peak_db=20 * np.log10(max(1e-12, np.max(np.abs(x)))), rms_db=20 * np.log10(max(1e-12, np.sqrt(np.mean(x * x)))))
