"""Create a portable Colab notebook with an approved-by-user screenplay handoff.
No secrets are written. The screenplay is data, serialized as a Python string literal.
"""
from pathlib import Path
import argparse, json, os
from ai_story_studio import studio as S

ROOT = Path(__file__).resolve().parents[1]

def code(cell):
    return ''.join(cell['source'])

def replace(cell, source):
    cell['source'] = source.splitlines(keepends=True)
    if cell['cell_type'] == 'code':
        cell['outputs'] = []
        cell['execution_count'] = None

def build_notebook(destination, project=None):
    nb = json.loads((ROOT/'AI_Story_Studio.ipynb').read_text(encoding='utf-8'))
    for cell in nb['cells']:
        if cell['cell_type'] != 'code':
            continue
        src = code(cell)
        if "Path('/content/story_studio/studio.py').write_text(" in src:
            source = "from pathlib import Path\nPath('/content/story_studio').mkdir(exist_ok=True)\n"
            for name in ('studio.py','music_worker.py'):
                content = (ROOT/'ai_story_studio'/name).read_text(encoding='utf-8')
                source += f"Path('/content/story_studio/{name}').write_text({content!r}, encoding='utf-8')\n"
            source += "import sys, importlib\nsys.path.insert(0,'/content/story_studio')\nimport studio as S\nimportlib.reload(S)\np=S.project(ROOT,PROJECT_ID,STORY_TOPIC,DURATION_SECONDS,VIDEO_ENGINE)\nprint('Project:',p)\nS.gpu(23 if VIDEO_ENGINE=='wan' else 12)\n"
            if project is not None:
                script = S.plan(project)
                S.validate(script, S.config(project))
                raw = json.dumps(script, ensure_ascii=False)
                provenance = json.loads((project/'director_model.json').read_text()) if (project/'director_model.json').exists() else {'model':'unknown'}
                source += f"import json\n_handoff = json.loads({raw!r})\nS.validate(_handoff,S.config(p))\nif (p/'screenplay.json').exists() and S.plan(p)!=_handoff:\n    raise RuntimeError('Existing screenplay differs; use a fresh project ID.')\nS.atomic_json(p/'screenplay.json',_handoff)\nS.atomic_json(p/'director_model.json', {provenance!r})\n"
            replace(cell,source)
        elif project is not None and 'PROJECT_ID=' in src and 'STORY_TOPIC=' in src:
            c=S.config(project)
            replace(cell,"drive.mount('/content/drive')\nROOT=Path('/content/drive/MyDrive/AI_Story_Studio')\nROOT.mkdir(exist_ok=True)\n"+f"PROJECT_ID={project.name!r}\nSTORY_TOPIC={c['topic']!r}\nDURATION_SECONDS={c['seconds']}\nVIDEO_ENGINE={c['engine']!r}\nPREFERRED_FREE_MODEL=''\n")
        elif project is not None and "key=userdata.get('OPENROUTER_API_KEY')" in src:
            replace(cell,"import json\nscreenplay=S.plan(p)\nS.validate(screenplay,S.config(p))\nprint(json.dumps(screenplay,indent=2,ensure_ascii=False))\nassert input('Type APPROVE after reading the screenplay: ').strip()=='APPROVE', 'Story review required.'\n")
    if project is not None:
        replace(nb['cells'][0], "# AI Story Studio | GitHub production handoff\nThis notebook contains the screenplay already generated using a free OpenRouter model in GitHub Actions. No OpenRouter key is needed in Colab for this job. Run on a hosted GPU (not local); approve each stage. Premium Wan requires an approximately 24 GB BF16-capable GPU and free access is not guaranteed. Save to Drive. AI inference remains unverified.\n")
        for cell in nb['cells']:
            if cell['cell_type']=='markdown' and 'Create a key at [OpenRouter]' in code(cell):
                replace(cell,'## 2 · Mount Drive and initialize the project\nThe job configuration is already supplied by GitHub Actions. Authorize Google Drive when prompted. No Google billing account is needed.\n')
            if cell['cell_type']=='markdown' and 'Fetches current catalogue' in code(cell):
                replace(cell,'## 4 · Review the screenplay\nThe screenplay was generated in GitHub Actions. Review for age appropriateness, continuity and originality before approving.\n')
    destination=Path(destination); destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(json.dumps(nb,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
    return destination

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',default='handoff/AI_Story_Studio.ipynb')
    parser.add_argument('--template-only',action='store_true')
    parser.add_argument('--project-id',default='fox-pilot')
    parser.add_argument('--topic',default='A young red fox helps a lost firefly return home')
    parser.add_argument('--seconds',type=int,default=10)
    parser.add_argument('--engine',choices=('wan','ltx'),default='wan')
    parser.add_argument('--model',default='')
    parser.add_argument('--root',default='projects')
    a=parser.parse_args()
    if a.template_only:
        build_notebook(a.output)
        return
    if not a.topic.strip() or len(a.topic)>1500:
        parser.error('Topic must have 1–1500 characters.')
    key=os.environ.get('OPENROUTER_API_KEY','')
    if not key:
        parser.error('Set OPENROUTER_API_KEY as a repository Actions secret.')
    p=S.project(a.root,a.project_id,a.topic,a.seconds,a.engine)
    S.director(p,key,a.model)
    build_notebook(a.output,p)
    print('Prepared notebook. No video has been rendered yet.')

if __name__=='__main__': main()
