"""Offline regression tests. Run with the link editor's Python environment."""
from pathlib import Path
import runpy
import unittest

worker=runpy.run_path(str(Path(__file__).with_name('link-render.py')))
Stop=worker['Stop']
video=dict(url='https://example.invalid/clip',ext='mp4',vcodec='avc1',acodec='none')
en=dict(url='https://example.invalid/en',ext='m4a',vcodec='none',acodec='aac',
        format_note='English (default)',language='en',language_preference=5,abr=192)
ru=dict(en,url='https://example.invalid/ru',format_note='Russian original',
        language='ru',language_preference=10,abr=96)
dub=dict(video,language='en',acodec='aac',format_note='English auto-dubbed')
plain=dict(video,acodec='aac')

def select(*formats,**hints):
    return worker['select_formats'](dict(formats=list(formats),**hints),'Youtube')

class OriginalAudioTest(unittest.TestCase):
    def test_bitrate_does_not_override_original(self):
        for sound in (ru,dict(ru,format_note=None),dict(ru,language_preference=-1)):
            self.assertEqual(select(video,en,sound),([video],[sound]))
            self.assertEqual(select(dub,sound,en),([dub],[sound]))
    def test_keep_english_when_original(self):
        original=dict(en,language_preference=10,format_note='English original')
        self.assertEqual(select(video,original,dict(ru,format_note='Russian',language_preference=-1,abr=300))[1],[original])
    def test_muxed_original(self):
        original=dict(plain,format_note='Japanese original')
        self.assertEqual(select(dub,video,en,original),([original],[]))
    def test_opus(self):
        opus=dict(ru,ext='webm',acodec='opus')
        self.assertEqual(select(video,opus,en)[1],[opus])
    def test_source_language_hint(self):
        fr=dict(en,language='fr',format_note='French',abr=64,language_preference=-1)
        self.assertEqual(select(video,en,fr,automatic_captions={'fr-orig':[]})[1],[fr])
        self.assertEqual(select(video,en,fr,original_language='fr-FR')[1],[fr])
    def test_no_duplicate_or_guess(self):
        for group in [(dub,), (video,en,dict(en,language='es')), (plain,dict(ru,has_drm=True)),
                      (video,dict(en,format_note='English auto-dubbed'))]:
            with self.assertRaisesRegex(Stop,'original'):
                select(*group)
    def test_single_audio(self):
        self.assertEqual(select(plain),([plain],[]))
        self.assertEqual(select(video,en),([video],[en]))
    def test_mp4_streams(self):
        streams=[{'codec_type':'audio','tags':{'handler_name':'English dubbed'}},
                 {'codec_type':'audio','disposition':{'original':1}}]
        self.assertEqual(worker['embedded_audio'](streams),1)
        with self.assertRaisesRegex(Stop,'original'):
            worker['embedded_audio']([{'codec_type':'audio'}]*2)

if __name__=='__main__':
    unittest.main()
