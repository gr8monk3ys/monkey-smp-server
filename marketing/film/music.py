"""The trailer's music: a sneaking bass line that turns into a chase. 24 bars at 120 BPM, D minor, played by sampled
instruments (FluidSynth with the FluidR3 sound font, MIT licence), so there is nothing to clear.

    python3 marketing/film/music.py <out.mid>
"""
import random
import sys

import mido

T = 480
S = T // 4
rng = random.Random(5)
mid = mido.MidiFile(ticks_per_beat=T)
events = {}
# channel, instrument, volume, left to right, how much room
BAND = {"bass": (0, 32, 118, 64, 8), "marimba": (1, 12, 88, 38, 46), "trumpet": (2, 59, 104, 82, 58),
        "clav": (3, 7, 74, 96, 22), "pizz": (4, 45, 92, 30, 52), "bari": (5, 67, 92, 50, 24),
        "brass": (6, 61, 96, 74, 44), "vibes": (7, 11, 64, 44, 70), "strings": (8, 44, 62, 64, 80),
        "drums": (9, 8, 116, 64, 24), "trombone": (10, 57, 88, 56, 40)}
N = {"C": 0, "Db": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "Gb": 6, "G": 7, "Ab": 8, "A": 9, "Bb": 10, "B": 11}


def p(name):
    return N[name[:-1]] + 12 * (int(name[-1]) + 1)


def note(who, bar, step, pitch, length=1.0, vel=90):
    """step in sixteenths; the off sixteenths lean late, so it swings"""
    swing = 0.24 if step % 2 == 1 else 0
    start = round((bar * 16 + step + swing) * S + rng.gauss(0, 4))
    start = max(0, start)
    v = max(1, min(127, round(vel + rng.gauss(0, 5))))
    q = p(pitch) if isinstance(pitch, str) else pitch
    events.setdefault(who, []).append((start, "note_on", q, v))
    events[who].append((start + max(20, round(length * S)), "note_off", q, 0))


KICK, SNARE, RIM, CLAP, CH_HAT, OP_HAT, RIDE, CRASH, SNAP = 36, 38, 37, 39, 42, 46, 51, 49, 39
BH, BL, CGA, CGB, CGL, SHAK, TOMS = 60, 61, 62, 63, 64, 70, (50, 47, 43)


def d(bar, step, what, vel=90):
    note("drums", bar, step, what, 1, vel)


RIFF = [(0, "D2", 1.6), (3, "D2", .8), (4, "F2", 1.4), (6, "G2", 1.2), (8, "Ab2", 1.4), (10, "G2", 1.0), (11, "F2", .8),
        (12, "D2", 1.4), (14, "C2", 1.0), (15, "Db2", .8)]
RIFF2 = [(0, "D2", 1.6), (3, "D2", .8), (4, "F2", 1.4), (6, "G2", 1.2), (8, "Ab2", 1.4), (10, "A2", 1.2),
         (12, "C3", 1.2), (13, "A2", .8), (14, "Ab2", 1.0), (15, "G2", .8)]
G = [(0, "G1", 1.6), (3, "G1", .8), (4, "Bb1", 1.4), (6, "C2", 1.2), (8, "Db2", 1.4), (10, "C2", 1.0), (11, "Bb1", .8),
     (12, "G1", 1.4), (14, "A1", 1.0), (15, "C2", .8)]


def bass(bar, line, vel=100):
    for s, n, ln in line:
        note("bass", bar, s, n, ln, vel + (6 if s in (0, 8) else 0))


def bari(bar, line, vel=84):
    for s, n, ln in line:
        note("bari", bar, s, p(n) + 12, ln * .8, vel)


def snaps(bar, vel=84):
    d(bar, 4, RIM, vel)
    d(bar, 12, RIM, vel)


def tip(bar):
    """marimba and plucked strings answering the bass in the gaps"""
    for s, n in ((2, "A4"), (5, "Ab4"), (7, "F4"), (9, "D5"), (13, "C5")):
        note("marimba", bar, s, n, 1, 72)
        if s in (2, 9):
            note("pizz", bar, s, p(n) - 12, 1, 70)


def groove(bar, big=False, fill=False):
    for s in (0, 3, 8, 10):
        d(bar, s, KICK, 104 if s in (0, 8) else 84)
    if big:
        d(bar, 7, KICK, 80)
    for s in (4, 12):
        d(bar, s, SNARE, 108)
    for s in (7, 9, 15):
        d(bar, s, SNARE, 34)
    for s in range(16):
        if fill and s >= 12:
            break
        if s == 14 and not fill:
            d(bar, s, OP_HAT, 70)
        else:
            d(bar, s, CH_HAT, 78 if s % 4 == 0 else 58 if s % 2 == 0 else 40)
    for s, w in ((2, CGA), (3, CGB), (6, CGL), (10, CGB), (11, CGB), (14, CGL)):
        d(bar, s, w, 58)
    if fill:
        for s, w in ((12, TOMS[0]), (13, TOMS[0]), (14, TOMS[1]), (15, TOMS[2])):
            d(bar, s, w, 96)




def clav(bar, chord=("D4", "F4", "C5")):
    for s, v in ((1, 60), (3, 82), (6, 86), (7, 56), (10, 84), (13, 80), (15, 60)):
        for n in chord:
            note("clav", bar, s, n, .55, v)


def stab(bar, step, notes, length=.9, vel=112, both=True):
    for n in notes:
        note("brass", bar, step, n, length, vel)
    if both:
        note("trombone", bar, step, p(notes[0]) - 12, length, vel - 6)


STAB_D = ("F4", "A4", "C5", "E5")
STAB_G = ("F4", "Bb4", "D5", "E5")


def tune(bar, notes, vel=98, who="trumpet"):
    for s, n, ln in notes:
        note(who, bar, s, n, ln, vel)


# 1-3: on tiptoe over the trees
for b in (0, 1, 2):
    bass(b, RIFF if b != 1 else RIFF2, 96)
    snaps(b)
    if b:
        tip(b)
        for s in range(0, 16, 2):
            d(b, s, SHAK, 44 if s % 4 else 54)
for n in ("D3", "A3", "F4"):
    note("vibes", 0, 0, n, 30, 62)
for s, w in ((12, TOMS[0]), (13, TOMS[1]), (14, TOMS[1]), (15, TOMS[2])):
    d(2, s, w, 90)
# 4-5: the band is in (the plaza)
MEL_A = [(0, "D5", 1.5), (2, "F5", 1), (3, "D5", .8), (6, "C5", 1.4), (8, "D5", 2.4), (13, "A4", .8), (14, "C5", 1.6)]
MEL_B = [(0, "D5", 1.5), (2, "F5", 1), (3, "G5", .8), (5, "Ab5", 1.2), (7, "G5", .8), (8, "F5", 1.4), (10, "D5", 2.5)]
d(3, 0, CRASH, 104)
for b in (3, 4):
    bass(b, RIFF if b == 3 else RIFF2)
    bari(b, RIFF if b == 3 else RIFF2)
    groove(b)
    clav(b)
tune(3, MEL_A)
tune(4, MEL_B)
# 6-7: digging, on G
for b in (5, 6):
    bass(b, G)
    bari(b, G)
    groove(b, fill=b == 6)
    clav(b, ("D4", "F4", "Bb4"))
    for s, n in ((0, "D6"), (3, "Bb5"), (6, "G5"), (8, "D6"), (11, "Bb5"), (14, "Db6")):
        note("marimba", b, s, p(n) - 12, 1, 84)
stab(6, 10, STAB_G, vel=96)
# 8-10: selling
for b in (7, 8, 9):
    bass(b, RIFF if b != 8 else RIFF2)
    bari(b, RIFF if b != 8 else RIFF2)
    groove(b, big=True, fill=b == 9)
    clav(b)
d(7, 0, CRASH, 96)
tune(7, MEL_A)
tune(8, MEL_B)
for s in (0, 3, 6):
    stab(9, s, STAB_D, vel=108)
stab(9, 10, ("Gb4", "Bb4", "Db5", "F5"), vel=104)
# 11-12: the auction house, trumpet and bari trading
for b in (10, 11):
    bass(b, G if b == 10 else RIFF2)
    groove(b, big=True)
    clav(b, ("D4", "F4", "Bb4") if b == 10 else ("D4", "F4", "C5"))
tune(10, [(0, "G5", 1), (2, "F5", .8), (3, "D5", 1), (6, "Db5", 1), (8, "C5", 2)])
tune(10, [(10, "G3", 1), (11, "Bb3", .8), (12, "C4", 1), (14, "Db4", 1.5)], 100, "bari")
tune(11, [(0, "D5", 1), (2, "C5", .8), (3, "A4", 1), (6, "Ab4", 1), (8, "G4", 2)])
tune(11, [(10, "D3", 1), (11, "F3", .8), (12, "G3", 1), (14, "Ab3", 1.5)], 100, "bari")
# 13-14: out through the mouth: the band drops away
for b in (12, 13):
    bass(b, RIFF, 104)
    snaps(b, 92)
    for s in range(0, 16, 2):
        d(b, s, RIDE, 40 + (b - 12) * 10 + s)
    for n in ("D4", "Ab4", "D5"):
        note("strings", b, 0, n, 15.8, 52 + (b - 12) * 26)
tip(12)
for s in range(8, 16):
    d(13, s, SNARE, 30 + (s - 8) * 9)
# 15-18: the fight, double brass
d(14, 0, CRASH, 118)
for b in (14, 15, 16, 17):
    if b == 16:
        continue
    bass(b, RIFF if b % 2 == 0 else RIFF2, 110)
    bari(b, RIFF if b % 2 == 0 else RIFF2, 96)
    groove(b, big=True, fill=b == 15)
    clav(b)
    for s in range(0, 16, 2):
        d(b, s, RIDE, 60)
for s in (0, 3, 6):
    stab(14, s, STAB_D)
tune(14, [(8, "D5", 1), (10, "F5", 1), (11, "G5", 1), (12, "Ab5", 2), (14, "G5", 1.4)], 108)
for s in (0, 3):
    stab(15, s, STAB_G)
tune(15, [(6, "F5", 1), (7, "G5", 1), (8, "Ab5", 1.4), (10, "A5", 2)], 110)
# 17: the kill. One hit, then nothing but the heart
stab(16, 0, ("D4", "A4", "D5", "F5"), 2.4, 124)
d(16, 0, CRASH, 124)
d(16, 0, KICK, 120)
for s, n in ((6, "D2"), (8, "D2"), (14, "D2")):
    note("bass", 16, s, n, 1.2, 104)
d(16, 12, RIM, 88)
tune(16, [(10, "A4", 1), (11, "D5", 1), (12, "F5", 1), (13, "A5", 2.4)], 90, "marimba")
d(17, 0, CRASH, 116)
for s in (0, 3, 6, 10):
    stab(17, s, STAB_D)
# 19-20: the border comes in, walking down by half steps
for b, line in ((18, ("D2", "D2", "Db2", "Db2")), (19, ("C2", "C2", "B1", "Bb1"))):
    for i, n in enumerate(line):
        for s in (0, 2, 3):
            note("bass", b, i * 4 + s, n, .9, 108)
            note("bari", b, i * 4 + s, p(n) + 12, .7, 92)
        chord = [p(n) + 27, p(n) + 34, p(n) + 36]
        for c in chord:
            note("strings", b, i * 4, c, 3.9, 60 + (b - 18) * 24 + i * 5)
    groove(b, big=True, fill=b == 19)
    stab(b, 0, STAB_D if b == 18 else ("Eb4", "G4", "Bb4", "D5"))
    stab(b, 8, ("E4", "Ab4", "B4", "Eb5") if b == 18 else ("Db4", "F4", "A4", "Db5"))
# 21-24: the name, the date, one last look over the shoulder
d(20, 0, CRASH, 120)
for b in (20, 21):
    bass(b, RIFF if b == 20 else RIFF2, 108)
    bari(b, RIFF if b == 20 else RIFF2, 90)
    groove(b, big=True, fill=b == 21)
    clav(b)
tune(20, MEL_A, 108)
tune(21, MEL_B, 110)
for s in (0, 3, 6):
    stab(20, s, STAB_D, vel=100)
stab(22, 0, STAB_D, 1.2, 122)
stab(22, 3, STAB_D, 1.0, 116)
stab(22, 6, ("Gb4", "Bb4", "Db5", "F5"), 1.0, 118)
stab(22, 8, ("F4", "A4", "D5", "A5"), 3.0, 126)
for s in (0, 3, 6, 8):
    d(22, s, KICK, 116)
    d(22, s, CRASH if s in (0, 8) else SNARE, 112)
for s, n in ((0, "D2"), (3, "D2"), (6, "Eb2"), (8, "D2")):
    note("bass", 22, s, n, 1.2 if s < 8 else 4, 112)
for s, n in ((14, "A4"), (15, "Ab4")):
    note("pizz", 22, s, n, 1, 84)
note("pizz", 23, 0, "D4", 1, 96)
note("marimba", 23, 0, "D5", 1, 84)
note("bass", 23, 0, "D2", 1.5, 104)
d(23, 0, RIM, 96)

tempo = mido.MidiTrack([mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(120))])
mid.tracks.append(tempo)
for who, evs in events.items():
    track = mido.MidiTrack()
    c, program, *mix = BAND[who]
    track.append(mido.Message("program_change", channel=c, program=program))
    for control, value in zip((7, 10, 91), mix, strict=True):
        track.append(mido.Message("control_change", channel=c, control=control, value=value))
    now = 0
    for t, kind, q, v in sorted(evs, key=lambda e: (e[0], e[1] == "note_on")):
        track.append(mido.Message(kind, channel=c, note=q, velocity=v, time=t - now))
        now = t
    mid.tracks.append(track)
mid.save(sys.argv[1])
