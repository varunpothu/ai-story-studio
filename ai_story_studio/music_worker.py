import sys, subprocess
from pathlib import Path
repo, dest, caption, seconds = sys.argv[1:]
repo=Path(repo);dest=Path(dest);sys.path.insert(0,str(repo))
from acestep.handler import AceStepHandler
from acestep.llm_inference import LLMHandler
from acestep.inference import GenerationParams,GenerationConfig,generate_music
h=AceStepHandler(); lm=LLMHandler()
status,ok=h.initialize_service(project_root=str(repo),config_path='acestep-v15-turbo',device='cuda',offload_to_cpu=True)
if not ok:raise RuntimeError(str(status))
p=GenerationParams(task_type='text2music',caption=caption,lyrics='[Instrumental]',instrumental=True,duration=float(seconds),bpm=85,keyscale='C Major',timesignature='4',thinking=False,use_cot_metas=False,use_cot_caption=False,use_cot_language=False,inference_steps=8)
c=GenerationConfig(batch_size=1,audio_format='wav')
r=generate_music(h,lm,p,c,save_dir=str(dest.parent/'candidates'))
if not r.success or not r.audios:raise RuntimeError(str(r.error))
tmp=dest.with_suffix('.tmp.wav');subprocess.run(['ffmpeg','-v','error','-y','-i',r.audios[0]['path'],'-ar','48000','-ac','2',str(tmp)],check=True);tmp.replace(dest)
