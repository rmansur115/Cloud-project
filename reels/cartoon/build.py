"""Build one cartoon-style reel (1080x1920 MP4) from a JSON spec.

Usage: python3 build.py specs/<name>.json <out_dir>
Needs: ffmpeg, node + playwright (Chromium), numpy, scipy.
The spec lists scenes (hook, tip, list, cta); timings, sound effects and the music
are generated here so the picture and the sound stay in sync.
"""
import html
import json
import math
import os
import random
import subprocess
import sys

import numpy as np
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from synth import (SR, adsr, bass_note, boing, clap, hat, honk, kaching, kick, marimba, pluck, pop, t_arr,  # noqa: E402
                   tick, whoosh)

spec_path, out_dir = sys.argv[1], sys.argv[2]
spec = json.load(open(spec_path, encoding='utf-8'))
slug = spec['slug']
os.makedirs(out_dir, exist_ok=True)
E = html.escape

# ---------------- timeline ----------------
scenes, talk, coins, sfx = [], [], [], []   # sfx: (time, kind)
t0 = 0.0
blocks = []


def el(cls, inner, tin, anim='up', extra=''):
    return f'<div class="{cls}" data-in="{tin}" data-anim="{anim}"{extra}>{inner}</div>'


def say(start, text):
    talk.append([round(start, 2), round(start + min(2.4, 0.4 + len(text) / 16), 2)])


for i, sc in enumerate(spec['scenes']):
    sid, kind, dur = f's{i + 1}', sc['type'], float(sc['dur'])
    a = t0
    parts = []
    if i > 0:
        sfx.append((a - 0.1, 'whoosh'))
    if kind == 'hook':
        arm = 'wave'
        parts.append(el('kicker', E(sc['kicker']), 0.1, 'pop')); sfx.append((a + 0.1, 'pop'))
        parts.append(el('big ol', E(sc['big']), 0.3)); say(a + 0.3, sc['big'])
        parts.append(el('accent ol', E(sc['accent']), 0.6, 'pop')); say(a + 0.6, sc['accent'])
        if sc.get('coins', True):
            coins.append(round(a + 0.6, 2)); sfx.append((a + 0.65, 'cash'))
        else:
            sfx.append((a + 0.6, 'pop'))
        parts.append(el('small ol', E(sc['small']), 1.0)); say(a + 1.0, sc['small'])
    elif kind == 'tip':
        arm = 'point'
        sticker = ''
        if sc.get('sticker'):
            sticker = el('sticker', E(sc['sticker']), 1.6, 'stamp', ' data-dur="0.4"')
            coins.append(round(a + 1.6, 2)); sfx.append((a + 1.7, 'cash'))
        head = (f'<div class="tiphead"><div class="badge">{E(str(sc["n"]))}</div>'
                f'<div class="icon">{E(sc["icon"])}</div><div class="ttl">{E(sc["title"])}</div></div>')
        inner = head + el('txt', E(sc['text']), 0.7) + sticker
        parts.append(el('card', inner, 0.15, 'pop')); sfx.append((a + 0.15, 'pop'))
        say(a + 0.2, sc['title'] + ' ' + sc['text'])
    elif kind == 'list':
        arm = 'point'
        parts.append(el('listttl ol', E(sc['title']), 0.1, 'pop')); sfx.append((a + 0.1, 'pop')); say(a + 0.1, sc['title'])
        for j, (em, lb, vl) in enumerate(sc['rows']):
            tin = round(0.6 + j * 0.75, 2)
            row = f'<span class="em">{E(em)}</span><span class="lb">{E(lb)}</span><span class="vl">{E(vl)}</span>'
            parts.append(el('row', row, tin, 'left')); sfx.append((a + tin, 'swish')); sfx.append((a + tin + 0.25, 'ding'))
            say(a + tin, lb + ' ' + vl)
        if sc.get('note'):
            parts.append(el('note', E(sc['note']), round(0.6 + len(sc['rows']) * 0.75 + 0.3, 2), 'up'))
    elif kind == 'cta':
        arm = 'wave'
        parts.append(el('big ol', E(sc['big']), 0.1)); say(a + 0.1, sc['big'])
        parts.append(el('accent ol', E(sc['accent']), 0.35, 'pop')); sfx.append((a + 0.35, 'pop')); say(a + 0.35, sc['accent'])
        parts.append(el('small ol', E(sc['small']), 1.0)); say(a + 1.0, sc['small'])
        parts.append(el('pill', E(sc['pill']), 1.6, 'pop')); sfx.append((a + 1.6, 'honk')); say(a + 1.6, sc['pill'])
        if sc.get('note'):
            parts.append(el('note', E(sc['note']), 2.3, 'up'))
    else:
        raise SystemExit(f'unknown scene type {kind}')
    colcls = 'col list' if kind == 'list' else 'col'
    blocks.append(f'<section class="scene" id="{sid}"><div class="{colcls}">' + ''.join(parts) + '</div></section>')
    scenes.append({'id': sid, 'start': round(a, 2), 'end': round(a + dur, 2), 'arm': arm})
    t0 += dur

TOTAL = round(t0, 2)
SPEC = {'total': TOTAL, 'scenes': scenes, 'talk': talk, 'coins': coins, 'handle': spec.get('handle', '')}
tpl = open(os.path.join(HERE, 'template.html'), encoding='utf-8').read()
tpl = tpl.replace('<!--SCENES-->', '\n'.join(blocks))
a, b = tpl.index('/*SPEC*/'), tpl.index('/*END*/')
tpl = tpl[:a] + json.dumps(SPEC, ensure_ascii=False) + tpl[b + len('/*END*/'):]
page = os.path.join(HERE, f'_page_{slug}.html')
open(page, 'w', encoding='utf-8').write(tpl)

# ---------------- music (original, generated per video) ----------------
rng = random.Random(spec.get('music_seed', 1))
N = int((TOTAL + 0.2) * SR)
MUS, SFX = np.zeros((N, 2)), np.zeros((N, 2))


def place(buf, sig, start, gain=1.0, pan=0.0, pan_to=None):
    i = int(round(start * SR))
    if i >= N or i + len(sig) <= 0:
        return
    if i < 0:
        sig, i = sig[-i:], 0
    sig = sig[:N - i]
    p = np.full(len(sig), pan) if pan_to is None else np.linspace(pan, pan_to, len(sig))
    ang = (p + 1) / 2 * np.pi / 2
    buf[i:i + len(sig), 0] += sig * gain * np.cos(ang)
    buf[i:i + len(sig), 1] += sig * gain * np.sin(ang)


CH = {'C': ([60, 64, 67], 48), 'G': ([55, 59, 62], 43), 'Am': ([57, 60, 64], 45), 'F': ([53, 57, 60], 41), 'Em': ([52, 55, 59], 40)}
prog = rng.choice([['C', 'G', 'Am', 'F'], ['F', 'C', 'G', 'Am'], ['C', 'Am', 'F', 'G'], ['Am', 'F', 'C', 'G']])
bpm = rng.choice([108, 112, 116])
beat = 60 / bpm
bar, step = beat * 4, beat / 2
scale = [60, 62, 64, 65, 67, 69, 71, 72, 74, 76, 77, 79]
motif = []
prev = 7
for bi in range(4):          # a 4-bar melody, repeated with small changes
    tones, _ = CH[prog[bi]]
    line = []
    for s_ in range(8):
        if s_ in (0, 4):
            target = rng.choice([x + 12 for x in tones])
            prev = min(range(len(scale)), key=lambda k: abs(scale[k] - target))
        elif rng.random() < 0.3:
            line.append(None)
            continue
        else:
            prev = max(0, min(len(scale) - 1, prev + rng.choice([-1, 1, 1, 2, -2])))
        line.append(scale[prev])
    motif.append(line)
K, Cl = kick(), clap()
nbars = math.ceil(TOTAL / bar) + 1
for b_ in range(nbars):
    b0 = b_ * bar
    tones, root = CH[prog[b_ % 4]]
    last = b0 + bar > TOTAL - 0.6
    for s_ in range(8):
        ts = b0 + s_ * step
        if ts >= TOTAL - 0.3:
            break
        place(MUS, hat(), ts, 0.10 if s_ % 2 else 0.06, pan=0.25)
        if s_ in (0, 4, 7):
            place(MUS, K, ts, 0.45)
        if s_ in (2, 6) and b_ > 0:
            place(MUS, Cl, ts, 0.28)
        if s_ in (0, 3, 4, 6):
            place(MUS, bass_note(root, step * (2 if s_ in (0, 4) else 1) * 0.95), ts, 0.30)
        if s_ % 2 == 1:
            for m in tones:
                place(MUS, pluck(m + 12, 0.18), ts, 0.035, pan=-0.3)
        note = motif[b_ % 4][s_]
        if note and b_ > 0 and not last:
            place(MUS, marimba(note + (12 if (b_ // 4) % 2 else 0) - 12), ts, 0.16, pan=0.15)
place(MUS, marimba(72, 1.2), max(0, TOTAL - 1.1), 0.2)

# ---------------- sound effects ----------------
place(SFX, boing(), 0.05, 0.35)
for ts, k in sfx:
    if k == 'whoosh':
        place(SFX, whoosh(), ts, 0.30, pan=-0.7, pan_to=0.7)
    elif k == 'pop':
        place(SFX, pop(), ts, 0.30)
    elif k == 'cash':
        place(SFX, kaching(), ts, 0.38)
    elif k == 'swish':
        place(SFX, whoosh(0.25), ts, 0.16, pan=-0.8, pan_to=0.0)
    elif k == 'ding':
        place(SFX, tick(2600) * 3, ts, 0.10)
    elif k == 'honk':
        place(SFX, honk(), ts, 0.22)


def rms(x):
    return float(np.sqrt(np.mean(x ** 2)) + 1e-12)


MUS *= 0.12 / rms(MUS)
SFX *= 0.75 / (np.abs(SFX).max() + 1e-9)
mix = MUS + SFX
nf = int(0.6 * SR)
mix[-nf:] *= np.linspace(1, 0, nf)[:, None] ** 2
mix = np.tanh(1.1 * mix / np.abs(mix).max()) * 0.95
wav = os.path.join(out_dir, f'{slug}.wav')
wavfile.write(wav, SR, (mix * 32767).astype(np.int16))

# ---------------- render & mux ----------------
silent = os.path.join(out_dir, f'{slug}_silent.mp4')
cover = os.path.join(out_dir, f'{slug}_muqova.jpg')
env = dict(os.environ, COVER_T=str(spec.get('cover_t', 2.2)))
subprocess.run(['node', os.path.join(HERE, 'render.js'), 'video', page, silent, cover], check=True, env=env)
final = os.path.join(out_dir, f'{slug}.mp4')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', silent, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '44100', '-c:a', 'aac', '-b:a', '192k', '-shortest',
                '-movflags', '+faststart', final], check=True)
os.remove(silent)
os.remove(wav)
os.remove(page)
print(json.dumps({'video': final, 'cover': cover, 'seconds': TOTAL, 'scenes': len(scenes)}))
