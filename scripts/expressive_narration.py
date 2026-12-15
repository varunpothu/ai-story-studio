"""CPU prosody auditions. Original Kokoro recordings are retained."""
import numpy as np
import soundfile as sf
import parselmouth
from parselmouth.praat import call
from kokoro_onnx import Kokoro
from scripts.local_production import guard, MODELS, OUT

# Phrase, speed, pause seconds, pitch offset curve in semitones, relative loudness.
DIRECTION = [
    ("Deep in the quiet forest...", .84, .65, [-1.0, -.3, -1.5], .76),
    ("little Finn noticed something magical!", .94, .55, [0., 2.0, 1.0], 1.0),
    ("A tiny, golden light...", .82, .55, [.5, 2.0, -.4], .87),
    ("all alone.", .76, .85, [-.5, -1., -2.0], .72),
    ("So Finn gently followed the glow.", .92, .5, [-.3, 1.2, -.8], .88),
    ("And before long, the little firefly was home.", .85, .7, [.3, 1.0, -1.8], .9),
]

def contour(audio, rate, offsets, strength):
    sound = parselmouth.Sound(np.asarray(audio,dtype=np.float64).reshape(-1), sampling_frequency=rate)
    manipulation=call(sound,"To Manipulation",.01,75,600)
    tier=call(manipulation,"Extract pitch tier")
    count=int(call(tier,"Get number of points"))
    if count<2:
        raise RuntimeError("No usable voiced pitch contour; no silent fallback.")
    points=[]
    for i in range(1,count+1):
        t=call(tier,"Get time from index",i)
        f=call(tier,"Get value at index",i)
        points.append((t,f))
    call(tier,"Remove points between",sound.xmin,sound.xmax)
    first,last=points[0][0],points[-1][0]
    for t,f in points:
        u=(t-first)/max(last-first,1e-6)
        shift=float(np.interp(u,[0,.55,1],offsets))*strength
        call(tier,"Add point",t,f*2**(shift/12))
    call([tier,manipulation],"Replace pitch tier")
    return call(manipulation,"Get resynthesis (overlap-add)").values.reshape(-1)

def main():
    guard(2,2)
    k=Kokoro(str(MODELS/"kokoro-v1.0.onnx"),str(MODELS/"voices-v1.0.bin"))
    dest=OUT/"expressive_auditions"
    dest.mkdir(parents=True,exist_ok=True)
    for voice,lang in [("af_heart","en-us"),("bm_george","en-gb")]:
        parts=[]
        rate=None
        for phrase,speed,pause,offsets,gain in DIRECTION:
            audio,sr=k.create(phrase,voice=voice,speed=speed,lang=lang)
            if rate is not None and sr!=rate:
                raise RuntimeError("Inconsistent sample rate")
            rate=sr
            parts.append((audio,pause,offsets,gain))
        for name,strength in [("natural",1.0),("animated",1.65)]:
            chunks=[]
            for audio,pause,offsets,gain in parts:
                y=contour(audio,rate,offsets,strength)
                peak=np.max(np.abs(y))
                if peak>0: y=y/peak*.75*gain
                n=min(len(y)//2,int(rate*.012))
                if n:
                    y[:n]*=np.linspace(0,1,n)
                    y[-n:]*=np.linspace(1,0,n)
                chunks.extend([y,np.zeros(round(rate*pause))])
            data=np.concatenate(chunks)
            path=dest/f"{voice}_{name}.wav"
            temp=path.with_suffix(".tmp.wav")
            sf.write(temp,data,rate,subtype="PCM_16")
            temp.replace(path)
            print("Saved:",path,flush=True)
    print("Auditions only. Existing production voice and music unchanged.")

if __name__=="__main__":
    main()
