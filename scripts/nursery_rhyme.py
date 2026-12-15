"""Original beat-aligned children's rhyme, local rhythmic speech (not singing)."""
import json
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro
from scripts.local_production import guard, MODELS, OUT
from scripts.expressive_narration import contour
from parselmouth.praat import call
import parselmouth

LYRICS=[
 ("Little Finn went out one night", [0,2,-1]),
 ("Spied a tiny golden light", [0,3,1]),
 ("Twinkle, twinkle, little glow", [1,3,-1]),
 ("Which way home? Come on, let's go!", [0,3,0]),
 ("Over leaves and past a tree", [0,2,-1]),
 ("Finn was kind as kind could be", [0,2,-2]),
 ("Home at last, the lights shine bright", [1,3,0]),
 ("Friends together, what a night!", [0,3,-2]),
]
CHORDS=[(48,60,64,67),(43,59,62,67),(45,60,64,69),(41,60,65,69),(48,60,64,67),(41,60,65,69),(43,59,62,67),(48,60,64,67)]
MELODY=[(72,76,79,76),(74,79,77,74),(76,81,79,76),(77,76,72,72),(72,76,79,84),(81,77,76,72),(74,79,81,79),(76,74,72,72)]

def render_music(sr,bpm):
    beat=60/bpm; bars=10
    music=np.zeros((round(bars*4*beat*sr),2),dtype=np.float64)
    rng=np.random.default_rng(42)
    def add(start,duration,kind,note,volume,pan=0):
        i=round(start*sr); n=min(round(duration*sr),len(music)-i)
        if n<=0: return
        t=np.arange(n)/sr; f=440*2**((note-69)/12)
        if kind=="kick": y=np.sin(2*np.pi*(45*t+5*(1-np.exp(-35*t))))*np.exp(-14*t)
        elif kind=="clap": y=rng.normal(0,1,n)*np.exp(-26*t)*np.minimum(1,t/.004)*.45
        elif kind=="shake": y=np.diff(rng.normal(0,1,n+1))*np.exp(-45*t)*.25
        elif kind=="bass": y=(np.sin(2*np.pi*f*t)+.2*np.sin(4*np.pi*f*t))*np.exp(-2.8*t)
        else:
            y=(np.sin(2*np.pi*f*t)+.25*np.sin(4*np.pi*f*t)+.12*np.sin(6*np.pi*f*t))*np.exp(-(5 if kind=="marimba" else 3)*t)
        env=np.minimum(1,t/.009)*np.minimum(1,np.arange(n)[::-1]/max(1,sr*.025))
        y*=env*volume
        music[i:i+n,0]+=y*np.sqrt((1-pan)/2)
        music[i:i+n,1]+=y*np.sqrt((1+pan)/2)
    for bar in range(bars):
        j=max(0,min(7,bar-1)); chord=CHORDS[j]
        for b in range(4):
            start=(bar*4+b)*beat
            if b%2==0:
                add(start,.25,"kick",36,.17)
                add(start,beat*.85,"bass",chord[0],.13)
            else: add(start,.16,"clap",60,.095)
            add(start+beat*.5,.13,"shake",60,.055,.3)
            for k,note in enumerate(chord[1:]):
                add(start+k*.024,beat*.84,"marimba",note,.038,(-.35+k*.35))
            add(start+beat*.5,beat*.55,"bell",MELODY[j][b],.09 if bar in (0,9) else .035,-.25)
    music*=np.minimum(1,np.arange(len(music))[::-1]/(sr*.65))[:,None]
    return music

def main():
    guard(2,2)
    k=Kokoro(str(MODELS/"kokoro-v1.0.onnx"),str(MODELS/"voices-v1.0.bin"))
    lines=[]; sr=None
    for text,pitches in LYRICS:
        audio,rate=k.create(text,voice="af_heart",speed=1.02,lang="en-us")
        if sr is not None and sr!=rate: raise RuntimeError("Sample rate changed")
        sr=rate
        y=contour(audio,sr,pitches,1.2)
        lines.append(y)
    # Pick a single beat tempo that fits every line, without truncation.
    bpm=min(104,int(240/(max(len(y)/sr for y in lines)+.35)))
    if bpm<65: raise RuntimeError("Rhyming delivery too long for this arrangement")
    beat=60/bpm
    music=render_music(sr,bpm)
    voice=np.zeros(len(music)); timeline=[]
    for j,y in enumerate(lines):
        start=round(((j+1)*4+.15)*beat*sr)
        peak=np.max(np.abs(y))
        if peak>0: y=y/peak*.59
        n=min(len(y)//2,int(sr*.012))
        if n: y[:n]*=np.linspace(0,1,n); y[-n:]*=np.linspace(1,0,n)
        voice[start:start+len(y)]=y
        timeline.append({"line":LYRICS[j][0],"bar":j+2,"start":start/sr,"end":(start+len(y))/sr})
    # Keep percussion audible and lower music during each vocal line.
    gain=np.ones(len(music))
    for c in timeline:
        a=round(c["start"]*sr); b=round(c["end"]*sr)
        gain[a:b]=.62
        n=min(round(sr*.12),a); gain[a-n:a]=np.linspace(1,.62,n)
        n=min(round(sr*.22),len(gain)-b); gain[b:b+n]=np.linspace(.62,1,n)
    mix=voice[:,None]+music*gain[:,None]
    peak=np.max(np.abs(mix))
    if peak>.95: mix*=.95/peak
    out=OUT/"nursery_rhyme";out.mkdir(parents=True,exist_ok=True)
    for name,data in [("rhyming_voice",voice),("playful_beats",music),("fox_rhyme_with_music",mix)]:
        tmp=out/(name+".tmp.wav");sf.write(tmp,data,sr,subtype="PCM_16");tmp.replace(out/(name+".wav"))
    (out/"lyrics_and_timing.json").write_text(json.dumps({"bpm":bpm,"lines":timeline},indent=2),encoding="utf-8")
    print("Saved:",out/"fox_rhyme_with_music.wav",flush=True)
    print("Original synthesized accompaniment and rhythmic speech; not a sung vocal.")

if __name__=="__main__": main()
