import tempfile, unittest, json
from pathlib import Path
from ai_story_studio.studio import *

class StudioTests(unittest.TestCase):
    def test_free_models(self):
        base={'id':'a/b:free','pricing':{'prompt':'0','completion':'0','request':'0'},'architecture':{'input_modalities':['text'],'output_modalities':['text']}}
        self.assertEqual(len(free_models([base])),1)
        self.assertEqual(free_models([{**base,'id':'a/b'}]),[])
        self.assertEqual(free_models([{**base,'pricing':{'prompt':'0','completion':'0.1'}}]),[])
        self.assertEqual(free_models([{**base,'pricing':{'prompt':'0'}}]),[])
    def test_composition_and_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=project(tmp,'demo','test',10,'ltx')
            s={'title':'Test','hero_description':'Red fox','music_prompt':'piano','shots':[{'id':i,'image_prompt':'forest','motion_prompt':'move','speaker':'narrator','line':'Hello fox','sfx':'wind'} for i in [1,2]]}
            validate(s,config(p));atomic_json(p/'screenplay.json',s)
            for i in (1,2):
                run('ffmpeg','-v','error','-y','-f','lavfi','-i','testsrc2=size=320x180:rate=24','-t','5','-c:v','libx264','-pix_fmt','yuv420p',file(p,'clips',i,'mp4'))
                run('ffmpeg','-v','error','-y','-f','lavfi','-i','sine=frequency=500:sample_rate=24000','-t','2',file(p,'voices',i,'wav'))
            run('ffmpeg','-v','error','-y','-f','lavfi','-i','sine=frequency=200:sample_rate=48000','-t','11',p/'music/score.wav')
            run('ffmpeg','-v','error','-y','-f','lavfi','-i','sine=frequency=100:sample_rate=48000','-t','1',p/'sfx/wind.wav')
            approve(p,'clips');approve(p,'audio');f=compose(p,'clips',(320,180));self.assertTrue(f.exists());self.assertAlmostEqual(duration(f),10,places=1)
            self.assertIn('00:00:05,180',(p/'output/english.srt').read_text())
            with open(file(p,'voices',1,'wav'),'ab') as out:out.write(b'changed')
            with self.assertRaises(RuntimeError):require_approval(p,'audio')
    def test_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=project(tmp,'demo','test',10,'ltx');self.assertEqual(p,project(tmp,'demo','test',10,'ltx'))
            with self.assertRaises(ValueError):project(tmp,'demo','changed',10,'ltx')
if __name__=='__main__':unittest.main()
