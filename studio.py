"""Portable launch, project management and local media helpers."""
from pathlib import Path
import argparse, datetime, json, os, shutil, subprocess, sys, tempfile

ROOT = Path(__file__).resolve().parent
WORK = ROOT/'活动'
SKILLS = ROOT/'Skills'
PARTS = ('素材','工程','成片','其他')


def initialize():
    WORK.mkdir(exist_ok=True)
    for folder in ('工具','源码'):
        (ROOT/'相关项目'/folder).mkdir(exist_ok=True)
    dest = ROOT/'.agents'/'skills'
    dest.parent.mkdir(exist_ok=True)
    # ZIP on Windows may turn the git symlink into a plain text file.
    if not dest.is_symlink() and dest.is_file() and dest.read_bytes() == b'../Skills':
        dest.unlink()
    if not os.path.lexists(dest):
        if os.name == 'nt':
            subprocess.run(['cmd.exe','/d','/c','mklink','/J',str(dest),str(SKILLS)],
                           cwd=ROOT, check=True)
        else:
            dest.symlink_to('../Skills',target_is_directory=True)
    if not dest.samefile(SKILLS):
        raise ValueError('发现其他技能目录，保留原目录。请在全新解压目录启动。')
    return len(list(dest.glob('*/SKILL.md')))


def project(name,create=False):
    if len(name)<12 or name[10]!='+' or not name[11:].strip() or name[-1] in '. ' or any(
            c in '<>:"/\\|?*' or ord(c)<32 for c in name):
        raise ValueError('请使用 YYYY.MM.DD+作品名称，避免特殊符号')
    if datetime.datetime.strptime(name[:10],'%Y.%m.%d').strftime('%Y.%m.%d') != name[:10]:
        raise ValueError('日期格式错误')
    p=WORK/name
    if p.resolve().parent != WORK.resolve() or p.is_symlink():
        raise ValueError('路径不安全')
    if create:
        p.mkdir()
        for d in PARTS:
            (p/d).mkdir()
        (p/'其他'/'活动说明.md').write_text('# '+name+'\n\n## 受众和交付规格\n\n## 来源与授权\n\n## 版本记录\n\n## 归档检查\n',encoding='utf8')
    for d in PARTS:
        if not (p/d).is_dir() or (p/d).resolve()!=p.resolve()/d:
            raise ValueError('活动目录缺失或引用了外部位置')
    return p


def media(action,p,filename,start=0,duration=10):
    source=(p/'素材'/filename).resolve()
    if not source.is_relative_to((p/'素材').resolve()) or not source.is_file():
        raise ValueError('请选择本活动素材目录中的文件')
    import imageio_ffmpeg as ff
    from PIL import Image, ImageOps
    if action=='cut' and not (0<=start<1e9 and 0<duration<1e9):
        raise ValueError('起点与时长无效')
    with tempfile.TemporaryDirectory(dir=p/'工程') as td:
        tmp=Path(td)/('preview.jpg' if action=='photo' else 'clip.mp4')
        if action=='photo':
            with Image.open(source) as im:
                im=ImageOps.exif_transpose(im).convert('RGB')
                im.thumbnail((1920,1920))
                im.save(tmp,quality=92)
        else:
            subprocess.run([ff.get_ffmpeg_exe(),'-nostdin','-v','error','-ss',str(start),
                '-i',str(source),'-t',str(duration),'-map','0:v:0','-map','0:a:0?',
                '-vf','scale=ceil(iw/2)*2:ceil(ih/2)*2','-c:v','libx264','-pix_fmt',
                'yuv420p','-c:a','aac','-movflags','+faststart',str(tmp)],check=True)
            frames=ff.read_frames(str(tmp))
            next(frames)
            first=next(frames,None)
            frames.close()
            if not first:
                raise ValueError('无画面，请检查时间范围')
        for v in range(1,10000):
            out=p/'成片'/f'{source.stem}_{action}_v{v:02d}{tmp.suffix}'
            try:
                with out.open('xb') as dst,tmp.open('rb') as src:
                    shutil.copyfileobj(src,dst)
                return out
            except FileExistsError:
                continue
        raise ValueError('输出版本号已用完')


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('action',nargs='?',choices=['check','list','new','space','photo','cut','restore','modules','test'])
    ap.add_argument('args',nargs=argparse.REMAINDER)
    a=ap.parse_args()
    n=initialize()
    import imageio_ffmpeg as ff
    import PIL
    print(f'智能融媒体创作工作室 | {n} 个技能 | FFmpeg {ff.get_ffmpeg_version()} | Pillow {PIL.__version__}')
    if a.action=='test':
        import smoke
        return smoke.run()
    while True:
        if not a.action:
            print('1 新建作品  2 查看作品  3 统计空间  4 导出图片  5 截取视频  6 可选技能  7 专业模块  0 退出')
            k=input('请选择 > ').strip()
            if k=='0':return
            action=dict(zip('1234567',['new','list','space','photo','cut','restore','modules'])).get(k)
            if not action:continue
        else: action=a.action
        try:
            if action=='check':return
            if action=='list':
                for p in sorted(WORK.iterdir(),reverse=True):
                    if p.is_dir() and not p.is_symlink():print(p.name)
            elif action=='modules':
                import modules
                modules.manage(a.args,not a.action)
            elif action=='restore':
                args=a.args
                if not a.action:
                    print(' '.join(json.loads((SKILLS/'upstream.json').read_text())))
                    args=input('输入已审查的技能英文名，多个用空格分隔，回车返回 > ').split()
                    if not args:continue
                subprocess.run([sys.executable,'-X','utf8',str(ROOT/'restore.py'),*args],check=True)
            else:
                name=a.args[0] if a.action else input('作品目录名 YYYY.MM.DD+名称 > ')
                p=project(name,action=='new')
                if action=='new':print(p)
                elif action=='space':
                    for d in PARTS:
                        size=sum(f.stat().st_size for f in (p/d).rglob('*') if not f.is_symlink() and f.is_file() and f.resolve().is_relative_to(p.resolve()))
                        print(d,round(size/1048576,2),'MiB')
                else:
                    f=a.args[1] if a.action else input('素材目录内文件名 > ')
                    times=[]
                    if action=='cut':
                        values=a.args[2:] if a.action else input('起点秒数和时长秒数，用空格分隔 > ').split()
                        if len(values)!=2:raise ValueError('需要两个数字')
                        times=list(map(float,values))
                    print(media(action,p,f,*times))
        except (ValueError,OSError,IndexError,subprocess.CalledProcessError,RuntimeError) as e:
            if a.action:raise
            print('未完成，请检查输入和文件权限。',e)
        if a.action:return


if __name__=='__main__':
    main()
