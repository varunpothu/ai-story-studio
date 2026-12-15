"""Offline story-directed score and voice mix, separate from production assets."""
import json
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro
from scripts.local_production import guard, MODELS, OUT
from scripts.expressive_narration import DIRECTION, contour

# Each cue is tied to the exact synthesized phrase duration, not guessed timestamps.
CUES=[
 ("mystery", [50,57,62,65], [69,72], .65),
 ("wonder", [53,60,65,69], [72,76,81], 1.0),
 ("discovery", [55,62,67,71], [74,79,83], .85),
 ("loneliness", [45,52,57,60], [69,64], .48),
 ("journey", [53,60,65,69], [72,74,76,79], .8),
 ("homecoming", [48,55,60,64,67], [72,76,79,84], 1.0),
]

def hz(n): return 440*2**((n-69)/12)
def cue_audio(n, sr, chord, motif, energy):
    t=np.arange(n)/sr
    end=n/sr
    env=np.minimum(1,t/.45)*np.minimum(1,np.maximum(0,(end-t)/.5))
    stereo=np.zeros((n,2))
    for j,note in enumerate(chord):
        f=hz(note)
        # Soft layered string-like tones with restrained vibrato.
        for ch,detune in enumerate((-.0015,.0015)):
            phase=2*np.pi*f*(1+detune)*t+.18*np.sin(2*np.pi*4.4*t+j)
            stereo[:,ch]+=(np.sin(phase)+.22*np.sin(2*phase)+.07*np.sin(3*phase))*.025*env*energy
    for j,note in enumerate(motif):
        start=int((.25+j*max(.42,(end-.5)/len(motif)))*sr)
        if start>=n: break
        u=t[:n-start]
        f=hz(note)
        bell=(np.sin(2*np.pi*f*u)+.27*np.sin(2*np.pi*2.01*f*u)+.1*np.sin(2*np.pi*3.01*f*u))*np.minimum(1,u/.018)*np.exp(-2.6*u)*.075*energy
        stereo[start:,0]+=bell*(.8 if j%2 else 1)
        stereo[start:,1]+=bell*(1 if j%2 else .8)
    return stereo

def write(path,data,sr):
    tmp=path.with_suffix(".tmp.wav")
    sf.write(tmp,data,sr,subtype="PCM_16")
    tmp.replace(path)

def main():
    guard(2,2)
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--voice",choices=["female","male"],default="female")
    a=p.parse_args()
    voice,lang=("af_heart","en-us") if a.voice=="female" else ("bm_george","en-gb")
    k=Kokoro(str(MODELS/"kokoro-v1.0.onnx"),str(MODELS/"voices-v1.0.bin"))
    parts=[]; sr=None
    for phrase,speed,pause,offsets,gain in DIRECTION:
        audio,rate=k.create(phrase,voice=voice,speed=speed,lang=lang)
        if sr is not None and sr!=rate: raise RuntimeError("Sample rate changed")
        sr=rate
        y=contour(audio,sr,offsets,1.35)
        peak=np.max(np.abs(y))
        if peak>0: y=y/peak*.62*gain
        fade=min(len(y)//2,int(sr*.012))
        if fade:
            y[:fade]*=np.linspace(0,1,fade); y[-fade:]*=np.linspace(1,0,fade)
        parts.append((phrase,y,round(sr*pause)))
    intro=round(sr*1.5); outro=round(sr*2.5)
    total=intro+outro+sum(len(y)+pause for _,y,pause in parts)
    narration=np.zeros(total); music=np.zeros((total,2)); duck=np.ones(total)
    music[:intro]=cue_audio(intro,sr,*CUES[0][1:])
    timeline=[]; pos=intro
    for (phrase,y,pause),(mood,chord,motif,energy) in zip(parts,CUES):
        n=len(y)+pause
        narration[pos:pos+len(y)]=y
        music[pos:pos+n]=cue_audio(n,sr,chord,motif,energy)
        # Narrator-aware gain: gentle release through the phrase pause.
        duck[pos:pos+len(y)]=.32
        if pause: duck[pos+len(y):pos+n]=np.linspace(.32,1,pause)
        timeline.append(dict(phrase=phrase,mood=mood,start=round(pos/sr,3),speech_end=round((pos+len(y))/sr,3),end=round((pos+n)/sr,3)))
        pos+=n
    music[pos:]=cue_audio(outro,sr,*CUES[-1][1:])
    # Smooth gain transitions and add a short stereo ambience tail to score.
    alpha=1-np.exp(-1/(sr*.045))
    for i in range(1,total): duck[i]=duck[i-1]+alpha*(duck[i]-duck[i-1])
    dry=music.copy()
    for delay,gain in [( .11,.12),(.19,.08),(.31,.04)]:
        d=round(sr*delay)
        if d<total: music[d:]+=dry[:-d,::-1]*gain
    fade=np.minimum(1,np.arange(total)/(sr*.35))*np.minimum(1,np.arange(total)[::-1]/(sr*.6))
    music*=fade[:,None]
    mixed=narration[:,None]+music*duck[:,None]
    peak=np.max(np.abs(mixed))
    if peak>.95: mixed*=.95/peak
    out=OUT/"story_soundtrack"/a.voice
    out.mkdir(parents=True,exist_ok=True)
    write(out/"narration.wav",narration,sr)
    write(out/"background_score.wav",music,sr)
    write(out/"story_with_music.wav",mixed,sr)
    (out/"cue_timeline.json").write_text(json.dumps(timeline,indent=2),encoding="utf-8")
    print("Saved combined story:",out/"story_with_music.wav")
    print("Original procedural score; manually directed pilot cues, not neural orchestral music.")

if __name__=="__main__": main()
