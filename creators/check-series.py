"""Offline checks for the split timeline and high quality export."""
import runpy
from pathlib import Path
import unittest

module=runpy.run_path(str(Path(__file__).with_name('link-render.py')))
cuts=module['cuts']

class SeriesTest(unittest.TestCase):
    def test_subtitle_layout(self):
        script=module['subtitle_script']
        layout=(8,576,1024,False,3.6,650,250)
        self.assertEqual(script([], *layout),'')
        rows=script([(0,.4,'ЭТО'),(.45,.7,'Я'),(4,4.2,'ВОТ'),(4.2,5,'ДА!'),(9,10,'КОНЕЦ')],*layout)
        self.assertEqual(rows.count('Dialogue:'),2)
        self.assertIn(r'\pos(288,860)',rows)
        self.assertIn('ЭТО Я',rows)
        self.assertIn(r'ВОТ {\1c&H00EEFF&}ДА!',rows)
        self.assertNotIn('КОНЕЦ',rows)
        self.assertNotIn(r'\pos(288,860)',rows.splitlines()[-1])
        self.assertEqual(module['recognize'](bytes(8000)),[])
    def test_short_tail(self):
        self.assertEqual(cuts(62,30),[(0,30),(30,46),(46,62)])
        self.assertEqual(cuts(120,60),[(0,60),(60,120)])
        self.assertEqual(cuts(4.4,90),[(0,4.4)])
    def test_continuous(self):
        for seconds in (30,60,90):
            for duration in (4.4,9,30,30.01,59.95,60.07,92,180.01,3599.9,7200):
                parts=cuts(duration,seconds)
                pos=0
                for start,end in parts:
                    self.assertEqual(start,pos)
                    self.assertGreaterEqual(end-start,4.4)
                    self.assertLessEqual(end-start,seconds+.001)
                    pos=end
                self.assertEqual(pos,duration)
    def test_invalid_length(self):
        with self.assertRaises(module['Stop']):
            cuts(66,0)
    def test_youtube_limits(self):
        video=dict(url='https://example.invalid/clip',ext='mp4',vcodec='avc1',acodec='aac')
        info=dict(duration=7200,formats=[video])
        select=module['select_formats']
        self.assertEqual(select(info,'Youtube',series=True),([video],[]))
        with self.assertRaisesRegex(module['Stop'],'duration'):
            select(info,'Youtube')
        with self.assertRaisesRegex(module['Stop'],'duration'):
            select(dict(info,duration=7210),'Youtube',series=True)
        for restricted in [dict(is_live=True),dict(availability='private'),dict(age_limit=18)]:
            with self.assertRaisesRegex(module['Stop'],'access'):
                select(dict(info,**restricted),'Youtube',series=True)
        with self.assertRaisesRegex(module['Stop'],'access'):
            module['download']('https://vm.tiktok.com/Zabcde/','node',series=True)
    def test_quality(self):
        make=lambda w: dict(url='https://example.invalid/video',ext='mp4',vcodec='avc1',acodec='aac',width=w,height=w*16//9)
        videos,_=module['select_formats']({'formats':[make(720),make(1080)]},'Youtube')
        self.assertEqual(videos[0]['width'],1080)
        self.assertIn('hqdn3d',module['enhance'](360)[0])
        self.assertEqual(module['enhance'](1080)[0],'')

if __name__=='__main__':
    unittest.main()
