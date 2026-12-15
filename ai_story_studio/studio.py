"""Cinematic Story Studio: local or dedicated-instance backend. No paid endpoints."""
import os, re, json, math, shutil, subprocess, tempfile, time, gc, hashlib
from pathlib import Path
from decimal import Decimal, InvalidOperation

STYLE = ('Photorealistic cinematic fantasy feature film, physically believable anatomy and materials, '
         'natural fur detail, motivated soft lighting, realistic shadows, atmospheric depth, '
         'film-grade composition, restrained color grading, no text or logo')
NEG = 'cartoon, flat illustration, plastic texture, blurry, deformed anatomy, duplicate limbs, text, watermark, flickering, jitter'
VOICES = ['af_heart','af_bella','am_michael','am_adam','bf_emma','bm_george']
IMAGE_MODEL = 'stabilityai/stable-diffusion-xl-base-1.0'
WAN_MODEL = 'Wan-AI/Wan2.2-TI2V-5B-Diffusers'
LTX_MODEL = 'Lightricks/LTX-Video'

def run(*args, **kwargs):
    return subprocess.run([str(a) for a in args], check=True, **kwargs)

def atomic_json(p, data):
    p=Path(p); tmp=p.with_suffix(p.suffix+'.tmp'); tmp.write_text(json.dumps(data,indent=2,ensure_ascii=False)); tmp.replace(p)

def digest(p):
    with open(p,'rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def project(root, slug, topic, seconds, engine='wan'):
    if not re.fullmatch(r'[a-zA-Z0-9_-]+',slug): raise ValueError('Use a simple project ID.')
    if not 10 <= seconds <= 120 or seconds % 5: raise ValueError('Pilot supports 10–120 seconds in 5-second increments.')
    if engine not in ('wan','ltx'): raise ValueError('Choose wan or ltx explicitly.')
    p=Path(root)/slug; p.mkdir(parents=True,exist_ok=True)
    config={'topic':topic,'seconds':seconds,'engine':engine,'language':'en','fps':24,'free_only':True}
    if (p/'config.json').exists() and json.loads((p/'config.json').read_text())!=config:
        raise ValueError('Configuration changed: use a new project ID to avoid stale assets.')
    atomic_json(p/'config.json',config)
    for n in ['reference','stills','voices','clips','upscaled','music','sfx','output']:(p/n).mkdir(exist_ok=True)
    return p

def config(p):return json.loads((p/'config.json').read_text())
def plan(p):return json.loads((p/'screenplay.json').read_text())
def file(p,stage,i,ext):return p/stage/f'{i:03d}.{ext}'

def free_models(items):
    out=[]
    for m in items:
        mid=m.get('id',''); pricing=m.get('pricing',{}); arch=m.get('architecture',{})
        if not mid.endswith(':free') or not all(k in pricing for k in ('prompt','completion')):continue
        try:
            if any(Decimal(str(v))!=0 for v in pricing.values() if v is not None):continue
        except (InvalidOperation,ValueError):continue
        if 'text' not in arch.get('input_modalities',[]) or 'text' not in arch.get('output_modalities',[]):continue
        out.append(m)
    return out

def director(p,key,preferred=''):
    import requests
    dest=p/'screenplay.json'
    if dest.exists():validate(plan(p),config(p));return plan(p)
    if not key:raise ValueError('Set OPENROUTER_API_KEY securely in the environment.')
    headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'}
    r=requests.get('https://openrouter.ai/api/v1/models',headers=headers,timeout=30);r.raise_for_status()
    models=free_models(r.json()['data'])
    if preferred:
        models=[m for m in models if m['id']==preferred]
    else:
        # Prefer larger context and known instruction families; not a quality ranking.
        models.sort(key=lambda m:(any(s in m['id'].lower() for s in ['qwen','gemma','nemotron','deepseek','mistral']),m.get('context_length') or 0),reverse=True)
    if not models:raise RuntimeError('No eligible zero-price text model found. No paid fallback.')
    c=config(p); n=math.ceil(c['seconds']/5); prompt=f'''Create an original, gentle cinematic children's story for ages 5–8, topic: {c['topic']}. English. Exactly {n} continuous 5-second moving shots. ONE original animal protagonist, no other recurring characters for this pilot. Narration and occasional offscreen dialogue only: no visible speaking mouths, no copyrighted characters, peril, violence, or text in images. Each shot should have 5–10 words total spoken, or be silent. Every shot must specify a distinct realistic composition, location, lighting, and motion. Maintain one distinctive coat/fur pattern and proportions. Return ONLY one JSON object, no markdown, with keys title, hero_description, music_prompt (instrumental orchestral soundtrack, <= 400 chars), shots (array of objects: id consecutive starting 1, image_prompt, motion_prompt, speaker one of narrator or hero, line string, sfx optional filename stem from library e.g. birds or wind, or empty string). Avoid camera movement that changes character identity. No other keys needed.'''
    errors=[]
    for m in models[:3]:
        mid=m['id']
        body={'model':mid,'messages':[{'role':'system','content':'You are a family film director. Output valid JSON only.'},{'role':'user','content':prompt}], 'temperature':0.65,'max_tokens':7000,'provider':{'allow_fallbacks':False,'max_price':{'prompt':0,'completion':0,'request':0,'image':0}}}
        try:
            r=requests.post('https://openrouter.ai/api/v1/chat/completions',headers=headers,json=body,timeout=180)
            if r.status_code in (401,402,429):raise RuntimeError(f'OpenRouter HTTP {r.status_code}; check access/quota; no paid fallback.')
            if not r.ok:errors.append(f'{mid}: HTTP {r.status_code}');continue
            data=r.json(); cost=(data.get('usage') or {}).get('cost')
            if cost is not None and Decimal(str(cost))!=0:raise RuntimeError('Unexpected nonzero cost; stopped.')
            content=data['choices'][0]['message']['content'].strip(); content=re.sub(r'^```(?:json)?\s*|\s*```$','',content)
            s=json.loads(content);validate(s,c);atomic_json(dest,s);atomic_json(p/'director_model.json',{'model':mid});return s
        except RuntimeError:raise
        except (ValueError,KeyError,TypeError,requests.RequestException) as e:errors.append(f'{mid}: {type(e).__name__}')
    raise RuntimeError('No valid free screenplay: '+', '.join(errors))

def validate(s,c):
    for k in ['title','hero_description','music_prompt']:
        if not isinstance(s.get(k),str) or not s[k].strip():raise ValueError(f'Invalid {k}')
    if len(s['music_prompt'])>512:raise ValueError('Music prompt too long')
    shots=s.get('shots',[])
    if len(shots)!=math.ceil(c['seconds']/5):raise ValueError('Unexpected shot count')
    for i,shot in enumerate(shots,1):
        if shot.get('id')!=i or shot.get('speaker') not in ('narrator','hero'):raise ValueError('Invalid shot ID or speaker')
        if any(not isinstance(shot.get(k),str) for k in ['image_prompt','motion_prompt','line']):raise ValueError('Invalid shot text')
        if not shot['image_prompt'].strip() or not shot['motion_prompt'].strip() or len(shot['line'].split())>11:raise ValueError('Invalid prompt or narration too long')
        if not re.fullmatch(r'[a-zA-Z0-9_-]*',shot.get('sfx','')):raise ValueError('Invalid SFX name')

def gpu(min_gb=12):
    import torch
    if not torch.cuda.is_available():raise RuntimeError('CUDA GPU unavailable. Stop before loading models.')
    props=torch.cuda.get_device_properties(0);gb=props.total_memory/1024**3
    print(f'{props.name}: {gb:.1f} GiB VRAM')
    if gb<min_gb:raise RuntimeError(f'GPU below {min_gb} GiB preflight requirement; use a suitable owned instance.')
    return torch

def clean():
    gc.collect()
    import torch
    if torch.cuda.is_available():torch.cuda.empty_cache()

def references(p,seed=177):
    from PIL import Image
    dest=p/'reference/hero.png'
    if dest.exists():return dest
    torch=gpu();from diffusers import StableDiffusionXLPipeline
    pipe=StableDiffusionXLPipeline.from_pretrained(IMAGE_MODEL,torch_dtype=torch.float16,variant='fp16',use_safetensors=True)
    pipe.enable_model_cpu_offload();pipe.vae.enable_tiling()
    im=pipe(prompt=STYLE+', full body single character reference, neutral woodland backdrop, '+plan(p)['hero_description'],negative_prompt=NEG,width=1024,height=1024,num_inference_steps=35,guidance_scale=6,generator=torch.Generator('cpu').manual_seed(seed)).images[0]
    tmp=dest.with_suffix('.tmp.png');im.save(tmp);tmp.replace(dest);del pipe;clean();return dest

def stills(p,seed=1000):
    from PIL import Image
    s=plan(p); todo=[x for x in s['shots'] if not file(p,'stills',x['id'],'png').exists()]
    if not todo:return
    if not (p/'reference/hero.png').exists():raise RuntimeError('Generate and approve hero first.')
    torch=gpu();from diffusers import StableDiffusionXLPipeline
    from transformers import CLIPVisionModelWithProjection
    enc=CLIPVisionModelWithProjection.from_pretrained('h94/IP-Adapter',subfolder='models/image_encoder',torch_dtype=torch.float16)
    pipe=StableDiffusionXLPipeline.from_pretrained(IMAGE_MODEL,image_encoder=enc,torch_dtype=torch.float16,variant='fp16',use_safetensors=True)
    pipe.load_ip_adapter('h94/IP-Adapter',subfolder='sdxl_models',weight_name='ip-adapter-plus_sdxl_vit-h.safetensors')
    pipe.set_ip_adapter_scale(0.65);pipe.enable_model_cpu_offload();pipe.vae.enable_tiling()
    ref=Image.open(p/'reference/hero.png').convert('RGB')
    for shot in todo:
        i=shot['id'];dest=file(p,'stills',i,'png');tmp=dest.with_suffix('.tmp.png')
        im=pipe(prompt=STYLE+', '+s['hero_description']+', '+shot['image_prompt'],negative_prompt=NEG,ip_adapter_image=ref,width=1344,height=768,num_inference_steps=35,guidance_scale=6,generator=torch.Generator('cpu').manual_seed(seed+i)).images[0]
        im.save(tmp);tmp.replace(dest);print('Saved',dest.name,flush=True)
    del pipe,enc;clean()

def voices(p):
    import numpy as np, soundfile as sf
    from kokoro import KPipeline
    pipe=KPipeline(lang_code='a',device='cpu',repo_id='hexgrad/Kokoro-82M')
    for shot in plan(p)['shots']:
        i=shot['id'];dest=file(p,'voices',i,'wav')
        if dest.exists():continue
        line=shot['line'].strip();voice='af_heart' if shot['speaker']=='narrator' else 'am_michael'
        parts=[np.asarray(audio) for _,_,audio in pipe(line,voice=voice,speed=0.98)] if line else []
        a=np.concatenate(parts) if parts else np.zeros(2400,dtype='float32')
        if len(a)/24000>4.65:raise ValueError(f'Shot {i} voice exceeds 4.65s. Shorten line in screenplay.json and rerun before rendering.')
        tmp=dest.with_suffix('.tmp.wav');sf.write(tmp,a,24000,subtype='PCM_16');tmp.replace(dest)

def animate(p,seed=4000):
    from PIL import Image,ImageOps
    s=plan(p); c=config(p);todo=[x for x in s['shots'] if not file(p,'clips',x['id'],'mp4').exists()]
    if not todo:return
    torch=gpu(23 if c['engine']=='wan' else 12);from diffusers.utils import export_to_video
    if c['engine']=='wan':
        if not torch.cuda.is_bf16_supported(including_emulation=False):raise RuntimeError('Wan preset requires native BF16 CUDA support.')
        from diffusers import WanImageToVideoPipeline,AutoencoderKLWan
        vae=AutoencoderKLWan.from_pretrained(WAN_MODEL,subfolder='vae',torch_dtype=torch.float32)
        pipe=WanImageToVideoPipeline.from_pretrained(WAN_MODEL,vae=vae,image_encoder=None,image_processor=None,torch_dtype=torch.bfloat16)
        w,h,frames,steps=1280,704,121,40
    else:
        from diffusers import LTXImageToVideoPipeline
        pipe=LTXImageToVideoPipeline.from_pretrained(LTX_MODEL,torch_dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16)
        w,h,frames,steps=1024,576,121,50
    pipe.enable_model_cpu_offload()
    if hasattr(pipe.vae,'enable_tiling'):pipe.vae.enable_tiling()
    for shot in todo:
        i=shot['id'];dest=file(p,'clips',i,'mp4');tmp=dest.with_suffix('.tmp.mp4')
        im=ImageOps.fit(Image.open(file(p,'stills',i,'png')).convert('RGB'),(w,h))
        frames_out=pipe(image=im,prompt=shot['motion_prompt']+', natural continuous motion, realistic physics, cinematic camera, stable identity, '+s['hero_description'],negative_prompt=NEG,width=w,height=h,num_frames=frames,num_inference_steps=steps,guidance_scale=5.0 if c['engine']=='wan' else 3.0,generator=torch.Generator('cpu').manual_seed(seed+i)).frames[0]
        export_to_video(frames_out,str(tmp),fps=24);tmp.replace(dest);print('Saved',dest.name,flush=True)
        del frames_out
    del pipe;clean()

def probe(path):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))

def duration(path):return float(probe(path)['format']['duration'])

def check_clips(p,stage='clips'):
    for shot in plan(p)['shots']:
        i=shot['id'];f=file(p,stage,i,'mp4')
        if not f.exists() or duration(f)<4.95:raise RuntimeError(f'Missing or short moving shot: {i}')
        v=next((x for x in probe(f)['streams'] if x['codec_type']=='video'),None)
        if not v:raise RuntimeError(f'No video stream: {i}')

def approve(p,stage):
    if stage=='reference': paths=[p/'reference/hero.png']
    elif stage in ('stills','clips','upscaled'):paths=[file(p,stage,x['id'],'png' if stage=='stills' else 'mp4') for x in plan(p)['shots']]
    elif stage=='audio':paths=[file(p,'voices',x['id'],'wav') for x in plan(p)['shots']]+[p/'music/score.wav']
    else:raise ValueError('Unknown approval stage')
    if any(not x.exists() for x in paths):raise RuntimeError('Missing assets')
    atomic_json(p/f'approved_{stage}.json',{str(x.relative_to(p)):digest(x) for x in paths})

def require_approval(p,stage):
    f=p/f'approved_{stage}.json'
    if not f.exists():raise RuntimeError(f'Please review and approve {stage} before proceeding.')
    for name,h in json.loads(f.read_text()).items():
        if not (p/name).exists() or digest(p/name)!=h:raise RuntimeError(f'{stage} assets changed; review again.')

def music(p,repo=None):
    if repo is None:repo=Path(os.environ.get('STUDIO_CACHE_DIR',str(p.parent/'model_cache')))/'ACE-Step-1.5'
    Path(repo).parent.mkdir(parents=True,exist_ok=True)
    dest=p/'music/score.wav'
    if dest.exists():return
    gpu();repo=Path(repo)
    if not repo.exists():run('git','clone','--depth','1','https://github.com/ACE-Step/ACE-Step-1.5.git',repo)
    # Separate environment keeps ACE dependencies from altering Diffusers.
    run('uv','sync',cwd=repo)
    run('uv','run','python',Path(__file__).with_name('music_worker.py').resolve(),str(repo),str(dest),plan(p)['music_prompt'],str(len(plan(p)['shots'])*5+3),cwd=repo)
    if not dest.exists():raise RuntimeError('Music engine did not produce a score.')

def upscale(p):
    """Tiled Real-ESRGAN 4x per frame, downsample to exact 4K. Slow; no cheap fallback."""
    import urllib.request, numpy as np, cv2
    from spandrel import ModelLoader
    torch=gpu(); weights=Path(os.environ.get('STUDIO_CACHE_DIR',str(p.parent/'model_cache')))/'RealESRGAN_x4plus.pth'; weights.parent.mkdir(parents=True,exist_ok=True)
    if not weights.exists():
        temp=weights.with_suffix('.tmp');urllib.request.urlretrieve('https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth',temp);temp.replace(weights)
    model=ModelLoader().load_from_file(weights).eval().to('cuda')
    def enhance(rgb):
        height,width=rgb.shape[:2];out=np.empty((height*4,width*4,3),np.uint8);tile=192;pad=16
        for y in range(0,height,tile):
            for x in range(0,width,tile):
                y1=min(y+tile,height);x1=min(x+tile,width); ya=max(0,y-pad);xa=max(0,x-pad);yb=min(height,y1+pad);xb=min(width,x1+pad)
                a=torch.from_numpy(rgb[ya:yb,xa:xb].copy()).permute(2,0,1).unsqueeze(0).float().to('cuda')/255
                with torch.inference_mode():b=model(a).clamp(0,1)[0].permute(1,2,0).mul(255).round().byte().cpu().numpy()
                out[y*4:y1*4,x*4:x1*4]=b[(y-ya)*4:(y1-ya)*4,(x-xa)*4:(x1-xa)*4]
        # center-crop to 16:9 without stretching
        hh,ww=out.shape[:2]; cropw=min(ww,int(hh*16/9));croph=min(hh,int(ww*9/16));out=out[(hh-croph)//2:(hh-croph)//2+croph,(ww-cropw)//2:(ww-cropw)//2+cropw]
        return cv2.resize(out,(3840,2160),interpolation=cv2.INTER_AREA)
    for shot in plan(p)['shots']:
        i=shot['id'];dest=file(p,'upscaled',i,'mp4');tmp=dest.with_suffix('.tmp.mp4')
        if dest.exists():continue
        cap=cv2.VideoCapture(str(file(p,'clips',i,'mp4')))
        proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','3840x2160','-r','24','-i','-','-an','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p',str(tmp)],stdin=subprocess.PIPE)
        count=0
        try:
            while count<120:
                ok,frame=cap.read()
                if not ok:break
                proc.stdin.write(enhance(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)).tobytes());count+=1
        finally:
            cap.release();proc.stdin.close();status=proc.wait()
        if status or count!=120:raise RuntimeError(f'Upscale failed on {i}: {count} frames')
        tmp.replace(dest);print('Upscaled',i,flush=True)
    del model;clean()

def timestamp(s):
    ms=round(s*1000);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);sec,ms=divmod(ms,1000);return f'{h:02}:{m:02}:{sec:02},{ms:03}'

def compose(p,stage='upscaled',size=(3840,2160),require_review=True):
    s=plan(p);n=len(s['shots']);total=n*5;check_clips(p,stage)
    if require_review:
        require_approval(p,stage);require_approval(p,'audio')
    score=p/'music/score.wav'
    if not score.exists() or duration(score)<total-0.1:raise RuntimeError('Score missing or too short. Generate full-length soundtrack.')
    output=p/'output';w,h=size
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td); vids=[]; auds=[]; subs=[]
        for shot in s['shots']:
            i=shot['id'];v=tmp/f'v{i:03}.mp4';a=tmp/f'a{i:03}.wav';voice=file(p,'voices',i,'wav')
            if not voice.exists() or duration(voice)>4.65+0.02:raise RuntimeError(f'Voice timing invalid for {i}')
            run('ffmpeg','-v','error','-y','-i',file(p,stage,i,'mp4'),'-t','5','-vf',f'fps=24,scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1','-an','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p',v)
            run('ffmpeg','-v','error','-y','-i',voice,'-af','adelay=180:all=1,apad','-t','5','-ar','48000','-ac','2',a);vids.append(v);auds.append(a)
            if shot['line'].strip():subs.append(f'{len(subs)+1}\n{timestamp((i-1)*5+.18)} --> {timestamp((i-1)*5+.18+duration(voice))}\n{shot["line"]}\n')
        def cat(paths,name,ext):
            f=tmp/(name+'.txt');f.write_text(''.join(f"file '{x.name}'\n" for x in paths));out=tmp/(name+ext)
            run('ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',f,'-c','copy',out);return out
        v=cat(vids,'video','.mp4');a=cat(auds,'voice','.wav');srt=output/'english.srt';srt.write_text('\n'.join(subs),encoding='utf-8')
        args=['ffmpeg','-v','error','-y','-i',v,'-i',a,'-i',score];filters=['[1:a]asplit=2[dialog][side]','[2:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=0.23[music]','[music][side]sidechaincompress=threshold=0.035:ratio=6:attack=15:release=350[duck]'];mix='[dialog][duck]';k=3
        for shot in s['shots']:
            stem=shot.get('sfx','');fx=p/'sfx'/f'{stem}.wav'
            if stem and fx.exists():
                args+=['-i',fx];filters.append(f'[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=duration=5,volume=0.15,adelay={(shot["id"]-1)*5000}:all=1[fx{k}]');mix+=f'[fx{k}]';k+=1
            elif stem:print('Optional SFX missing:',stem)
        filters.append(f'{mix}amix=inputs={k-1}:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9[aout]')
        args+=['-filter_complex',';'.join(filters),'-map','0:v','-map','[aout]','-c:v','copy','-c:a','aac','-b:a','320k','-ar','48000','-t',str(total),'-movflags','+faststart',tmp/'final.mp4']
        run(*args);dest=output/('story_4k.mp4' if size==(3840,2160) else 'preview.mp4');shutil.copy2(tmp/'final.mp4',dest.with_suffix('.tmp.mp4'));dest.with_suffix('.tmp.mp4').replace(dest)
    meta=probe(dest);v=next(x for x in meta['streams'] if x['codec_type']=='video');a=next(x for x in meta['streams'] if x['codec_type']=='audio');assert (v['width'],v['height'])==size and a['codec_name']=='aac'
    atomic_json(output/'render_report.json',{'file':dest.name,'seconds':duration(dest),'width':w,'height':h,'fps':v['avg_frame_rate'],'upscale':stage=='upscaled','human_final_review_required':True,'missing_optional_sfx':[x.get('sfx') for x in s['shots'] if x.get('sfx') and not (p/'sfx'/f'{x["sfx"]}.wav').exists()]});return dest
