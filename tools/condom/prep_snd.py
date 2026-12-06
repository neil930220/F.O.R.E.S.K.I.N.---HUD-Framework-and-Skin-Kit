"""C.O.N.D.O.M.: the user's own sound effects -> sound/fx/CONDOM (trimmed, faded, levelled; 48 kHz 16-bit stereo).
    python3 prep_snd.py <folder with the source wavs> <out dir>"""
import sys, os, glob, wave
import numpy as np
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
def load(pat):
    f = glob.glob(os.path.join(src, pat))[0]
    w = wave.open(f); sr = w.getframerate(); ch = w.getnchannels()
    d = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float).reshape(-1, ch) / 32768
    return d, sr, ch
def make(pat, name, start, end, peak, fade_in=0.005, fade_out=0.3, drive=0):
    d, sr, ch = load(pat)
    d = d[int(start * sr):int(end * sr)].copy()
    n = len(d); fi = int(fade_in * sr); fo = int(fade_out * sr)
    e = np.ones(n); e[:fi] = np.linspace(0, 1, fi); e[-fo:] = np.linspace(1, 0, fo)
    d *= e[:, None]
    d *= peak / max(1e-9, np.abs(d).max())
    if drive > 0:
        # loud: push into a soft clip (tanh) so the whole hit is near full scale, not just its peak
        d = np.tanh(d * drive) / np.tanh(drive)
        d *= peak / max(1e-9, np.abs(d).max())
    with wave.open(os.path.join(out, name), 'wb') as w:
        w.setnchannels(ch); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((d * 32767).astype(np.int16).tobytes())
    print(name, round(n / sr, 2), 's')
make('Heavy_armored_sci-fi_on*', 'latch.wav', 1.21, 2.5, 0.98, fade_out=0.4, drive=6)      # helmet / suit locks on (from its main hit - the soft first clunk at 0.1 s made it late)
make('Retro_1950s_CRT_moni*', 'crt.wav', 0.0, 4.6, 0.45, fade_in=0.05, fade_out=1.2)   # the screen powers on, hum
make('Heavy_exoskeleton_hy*', 'servo.wav', 0.25, 3.6, 0.65, fade_out=0.3)        # the suit takes the weight
make('Powered_armor_system_off*', 'off.wav', 0.0, 3.6, 0.7, fade_out=0.5)        # power down
