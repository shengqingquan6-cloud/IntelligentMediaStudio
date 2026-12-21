"""Uses synthetic media in a temporary workspace only."""
import tempfile, subprocess
from pathlib import Path
import studio
from PIL import Image
import imageio_ffmpeg as ff

def run():
    assert studio.initialize()>=10
    with tempfile.TemporaryDirectory() as td:
        studio.WORK=Path(td)
        name='2030.01.01+测试 作品'
        p=studio.project(name,True)
        try: studio.project(name,True)
        except FileExistsError: pass
        else: raise AssertionError('duplicate project')
        Image.new('RGB',(2400,1200),'teal').save(p/'素材/原图.png')
        for i in (1,2):
            result=studio.media('photo',p,'原图.png')
            assert result.stem.endswith(f'v0{i}')
            with Image.open(result) as img:assert img.size==(1920,960)
        subprocess.run([ff.get_ffmpeg_exe(),'-v','error','-f','lavfi','-i','testsrc2=s=320x180:r=24',
                        '-t','2','-c:v','libx264',str(p/'素材/样片.mp4')],check=True)
        result=studio.media('cut',p,'样片.mp4',0.5,1)
        assert ff.count_frames_and_secs(str(result))[0]==24
        print('PASS: skills, repeat setup, project, photo versions, 24 video frames')
