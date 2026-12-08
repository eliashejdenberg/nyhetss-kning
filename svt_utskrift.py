"""Skriver ut ljudet i ett SVT Play-klipp och visar var tyngdlyftning nämns.

Körs av .github/workflows/svt_utskrift.yml (svtplay.se går inte att nå från Claude-miljön).
Kör: python svt_utskrift.py https://www.svtplay.se/video/<id>/...
"""
import json
import re
import subprocess
import sys
import urllib.request

from radio import ladda_modell, personer, tid, traffar_i

url = sys.argv[1]
svt_id = re.search(r"/video/([A-Za-z0-9]+)", url).group(1)
with urllib.request.urlopen(f"https://api.svt.se/video/{svt_id}", timeout=30) as r:
    info = json.load(r)
print("titel:", info.get("programTitle"), "|", info.get("episodeTitle"), "| längd:", info.get("contentDuration"),
      "| publicerad:", (info.get("rights") or {}).get("validFrom"))
refs = info.get("videoReferences") or []
hls = next((v.get("url") or v.get("resolve") for v in refs if "hls" in (v.get("format") or "")), None) or refs[0].get("url")
if hls and "resolve" in hls and not hls.endswith(".m3u8"):
    with urllib.request.urlopen(hls, timeout=30) as r:
        hls = json.load(r).get("location", hls)
subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", hls, "-vn", "-ac", "1", "-ar", "16000", "ljud.wav"], check=True)
import wave
import numpy as np
with wave.open("ljud.wav", "rb") as w:
    ljud = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
modell, _ = ladda_modell()
segs, _ = modell.transcribe(ljud, language="sv", beam_size=1, vad_filter=True, condition_on_previous_text=False)
segment = [{"start": s.start, "slut": s.end, "text": s.text} for s in segs]
print("\n--- UTSKRIFT ---")
for s in segment:
    print(tid(s["start"]), s["text"].strip())
print("\n--- TRÄFFAR ---")
for t in traffar_i(segment, personer()):
    print(tid(t["start"]), t["ord"], t["utdrag"][:300])
