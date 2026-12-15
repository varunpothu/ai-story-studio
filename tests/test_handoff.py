import json, tempfile, unittest, ast
from pathlib import Path
import nbformat, yaml
from ai_story_studio import studio as S
from scripts.prepare_notebook import build_notebook, ROOT

class HandoffTests(unittest.TestCase):
    def test_notebook(self):
        with tempfile.TemporaryDirectory() as d:
            p=S.project(d,'job-123','A fox with a quote " and newline\n',10,'wan')
            script={'title':'Test','hero_description':'Red fox','music_prompt':'Gentle strings','shots':[{'id':i,'image_prompt':'Forest','motion_prompt':'Walks','speaker':'narrator','line':'A little fox walks home.','sfx':''} for i in (1,2)]}
            S.atomic_json(p/'screenplay.json',script)
            S.atomic_json(p/'director_model.json',{'model':'test/model:free'})
            out=build_notebook(Path(d)/'handoff.ipynb',p)
            nb=nbformat.read(out,as_version=4);nbformat.validate(nb)
            code='\n'.join(c.source for c in nb.cells if c.cell_type=='code')
            for cell in nb.cells:
                if cell.cell_type=='code': ast.parse(cell.source)
            self.assertIn('job-123',code)
            self.assertIn('A little fox walks home.',code)
            self.assertNotIn("userdata.get('OPENROUTER_API_KEY')",code)
            self.assertIn('S.gpu(23 if VIDEO_ENGINE',code)
            self.assertIn('S.compose(p)',code)
            self.assertTrue(all(not c.get('outputs') for c in nb.cells if c.cell_type=='code'))
    def test_template(self):
        with tempfile.TemporaryDirectory() as d:
            out=build_notebook(Path(d)/'base.ipynb')
            nb=nbformat.read(out,as_version=4);nbformat.validate(nb)
            for c in nb.cells:
                if c.cell_type=='code': ast.parse(c.source)
    def test_workflow_guards(self):
        for f in (ROOT/'.github/workflows').glob('*.yml'):
            workflow=yaml.load(f.read_text(),Loader=yaml.BaseLoader)
            self.assertIn('on',workflow)
            self.assertEqual(workflow['permissions']['contents'],'read')
            for job in workflow['jobs'].values():
                self.assertIn('ZERO_COST_CONFIRMED',job['if'])
                if f.name == 'own-instance.yml':
                    self.assertEqual(job['runs-on'], ['self-hosted', 'studio-gpu'])
                    self.assertIn("visibility == 'private'",job['if'])
                    self.assertIn('STUDIO_RUNNER_ENABLED',job['if'])
                    self.assertEqual(set(workflow['on']),{'workflow_dispatch'})
                else:
                    self.assertEqual(job['runs-on'],'ubuntu-24.04')
                self.assertIn('timeout-minutes',job)
        data=yaml.load((ROOT/'.github/workflows/prepare-film.yml').read_text(),Loader=yaml.BaseLoader)
        self.assertEqual(set(data['on']),{'workflow_dispatch'})
        self.assertIn('secrets.OPENROUTER_API_KEY',str(data))
