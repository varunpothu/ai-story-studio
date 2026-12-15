"""Offline narrator auditions; never overwrite production narration."""
from pathlib import Path
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro
from scripts.local_production import guard, MODELS, OUT

PHRASES = [
    ("Deep in the quiet forest...", .65),
    ("little Finn noticed something magical.", .8),
    ("A tiny, golden light...", .55),
    ("all alone.", .8),
    ("So Finn gently followed the glow.", .55),
    ("And before long, the little firefly was home.", .5),
]
def main():
    guard(2,2)
    model=MODELS/"kokoro-v1.0.onnx"
    voices=MODELS/"voices-v1.0.bin"
    if not model.is_file() or not voices.is_file():
        raise SystemExit("Run Start-LocalAudio.ps1 first to install the voice files.")
    k=Kokoro(str(model),str(voices))
    dest=OUT/"storyteller_auditions"
    dest.mkdir(parents=True,exist_ok=True)
    for name,voice,lang,speed in [
        ("warm_female","af_heart","en-us",.86),
        ("gentle_british_female","bf_emma","en-gb",.84),
        ("warm_british_male","bm_george","en-gb",.86),
    ]:
        chunks=[]
        rate=None
        for phrase,pause in PHRASES:
            audio,sr=k.create(phrase,voice=voice,speed=speed,lang=lang)
            if rate is not None and sr!=rate:
                raise RuntimeError("Inconsistent sample rate")
            rate=sr
            chunks.extend([np.asarray(audio,dtype=np.float32).reshape(-1),np.zeros(round(rate*pause),dtype=np.float32)])
        audio=np.concatenate(chunks)
        peak=float(np.max(np.abs(audio)))
        if peak>0:
            audio*=.85/peak
        path=dest/(name+".wav")
        temp=path.with_suffix(".tmp.wav")
        sf.write(temp,audio,rate,subtype="PCM_16")
        temp.replace(path)
        print(f"Saved {path.name}: {len(audio)/rate:.1f} seconds",flush=True)
    print("Audition only: longer narration needs a longer scene timeline. Production assets unchanged.")
if __name__=="__main__":
    main()
