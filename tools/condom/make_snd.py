"""C.O.N.D.O.M. sounds, synthesised: boot (CRT power-on) / ready / warn / shutdown / beep / kill / no_power .wav (44.1 kHz, 16-bit mono).
    python3 make_snd.py <out dir>"""
import sys, os, wave
import numpy as np
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
R = 44100
def t(sec): return np.arange(int(R * sec)) / R
def env(n, a=0.01, r=0.05):
    e = np.ones(n); na, nr = int(R * a), int(R * r)
    e[:na] = np.linspace(0, 1, na); e[-nr:] = np.linspace(1, 0, nr); return e
def chirp(f0, f1, sec):
    x = t(sec); f = np.linspace(f0, f1, x.size); return np.sin(2 * np.pi * np.cumsum(f) / R)
def tone(f, sec, harm=0.25):
    x = t(sec); return np.sin(2 * np.pi * f * x) + harm * np.sin(4 * np.pi * f * x)
def save(sig, name, vol=0.35):
    sig = sig / max(1e-9, np.abs(sig).max()) * vol
    with wave.open(os.path.join(out, name), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(R)
        w.writeframes((sig * 32767).astype(np.int16).tobytes())
rng = np.random.default_rng(3)
# boot: a hum swelling up, a rising sweep, then two short confirm beeps
hum = (np.sin(2*np.pi*60*t(1.1)) + 0.5*np.sin(2*np.pi*120*t(1.1)) + 0.15*rng.standard_normal(t(1.1).size)) * np.linspace(0, 1, t(1.1).size) ** 0.5
boot = hum * 0.5
sw = chirp(300, 1700, 0.35) * env(t(0.35).size, 0.02, 0.1)
boot[int(R*0.15):int(R*0.15)+sw.size] += sw * 0.6
# (the confirm beeps are ready.wav now, played when the HUD comes up) - a high CRT whine on top of the hum
whine = np.sin(2*np.pi*15700*t(1.1)) * np.linspace(0, 1, t(1.1).size) * 0.08
boot += whine
boot *= env(boot.size, 0.02, 0.3)
save(boot, 'boot.wav', 0.4)
# ready: a crisp double chirp (self-check passed)
rd = np.zeros(int(R*0.26))
for st, f in ((0.0, 1400), (0.11, 2100)):
    b = tone(f, 0.08, 0.15) * env(t(0.08).size, 0.003, 0.03); rd[int(R*st):int(R*st)+b.size] += b
save(rd, 'ready.wav', 0.3)
# warn: three harsh square beeps (self-check: armour damaged / a limb crippled)
wn = np.zeros(int(R*0.62))
for st in (0.0, 0.2, 0.4):
    x = t(0.13); b = np.sign(np.sin(2*np.pi*740*x)) * 0.6 + np.sin(2*np.pi*1480*x) * 0.3
    b *= env(x.size, 0.003, 0.02); wn[int(R*st):int(R*st)+b.size] += b
save(wn, 'warn.wav', 0.3)
# shutdown: a falling sweep and a soft click
sd = chirp(1300, 90, 0.38) * np.linspace(1, 0.2, t(0.38).size)
click = rng.standard_normal(int(R*0.015)) * np.linspace(1, 0, int(R*0.015))
sd = np.concatenate([sd, click * 0.8, np.zeros(int(R*0.05))])
save(sd * env(sd.size, 0.005, 0.04), 'shutdown.wav', 0.35)
# beep: low integrity, two short beeps
bp = np.zeros(int(R*0.25))
for st in (0.0, 0.12):
    b = tone(1250, 0.07) * env(t(0.07).size, 0.004, 0.02); bp[int(R*st):int(R*st)+b.size] += b
save(bp, 'beep.wav', 0.3)
# kill confirm: two rising notes
k = np.concatenate([tone(880, 0.06) * env(t(0.06).size, 0.004, 0.02), np.zeros(int(R*0.02)), tone(1320, 0.09) * env(t(0.09).size, 0.004, 0.04)])
save(k, 'kill.wav', 0.3)
# no power (NCR salvaged): a crackling buzz that dies, then a dull clunk
t2 = t(0.45); buzz = np.sign(np.sin(2*np.pi*120*t2))*0.5 + np.sin(2*np.pi*240*t2)*0.3
envc = np.ones(t2.size); ch = int(R*0.02)
for i in range(0, t2.size, ch): envc[i:i+ch] = rng.choice([1, 0.2, 0.6, 0], p=[0.4, 0.2, 0.25, 0.15])
np_sig = (buzz*envc + rng.standard_normal(t2.size)*0.25*envc) * np.linspace(1, 0.3, t2.size)
tt = t(0.18); thunk = np.sin(2*np.pi*70*tt)*np.exp(-tt*25) + rng.standard_normal(tt.size)*np.exp(-tt*60)*0.4
save(np.concatenate([np_sig, np.zeros(int(R*0.03)), thunk*1.2]), 'no_power.wav', 0.35)
print('ok')
