"""Optional local tools. No system package manager or global installs."""
import base64, hashlib, io, os, shutil, subprocess, sys, tarfile, tempfile, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOME = ROOT/'.studio'
PACKS = {
    'photo': ('摄影 · RAW 解码', 450, 'rawpy==0.28.0', 'import rawpy, numpy; assert rawpy.imread'),
    'video': ('剪辑 · 场景检测', 850, 'scenedetect-headless==0.7.4 opencv-python-headless==4.12.0.88', 'import cv2, scenedetect; assert scenedetect.ContentDetector()'),
    'motion': ('动画 · MoviePy 视频合成', 550, 'moviepy==2.2.1', 'from moviepy import ColorClip; assert ColorClip((4,4),color=(1,2,3)).get_frame(0).shape==(4,4,3)'),
    '3d': ('三维 · 网格与网页场景', 450, 'trimesh==5.2.5', 'import trimesh; assert len(trimesh.creation.box().faces)==12'),
    'web': ('网页 H5 · GSAP 动效', 60, '', ''),
}
JS = {
 '3d': ('three','0.187.0','Qiu7R+Cmh8CstZsY1uJOSWnVlfo7ZtNLV7mF8Jltk3LB3AtDu9cRZlcnRKkAk8Y4z6KKw35z7Y7Urd7jWY8etA==',['build/three.module.js','build/three.core.js','LICENSE']),
 'web': ('gsap','3.15.1','63yjWRFWj3QRP1UOuD8kcidCcy3nxb1mMRpwHr/xJRvPfm9GtWOXFAYUiL0ro1fgPq2nY53LR+98pAgy9BumBg==',['dist/gsap.min.js','dist/ScrollTrigger.min.js','README.md']),
}

def target(k):
    return HOME/'modules'/k

def verify(k, d):
    if k in JS:
        for f in JS[k][3]:
            if not (d/'assets'/Path(f).name).stat().st_size:
                raise ValueError('资源为空')
    if PACKS[k][2]:
        subprocess.run([sys.executable,'-I','-c','import sys;sys.path.insert(0,sys.argv[1]);'+PACKS[k][3],str(d)],check=True)

def available(k):
    d=target(k)
    return (d/'ready').is_file() and (d/'ready').read_text()==str((PACKS[k][2],JS.get(k)))

def install(k):
    d=target(k)
    if available(k):
        verify(k,d)
        print(k,'已验证，跳过下载')
        return
    if os.path.lexists(d):
        raise ValueError(f'{d} 已存在，请先检查或移走旧版本')
    d.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=d.parent) as tmp:
        stage=Path(tmp)/'pack'
        stage.mkdir()
        if PACKS[k][2]:
            uv=HOME/('uv.exe' if os.name=='nt' else 'uv')
            subprocess.run([str(uv),'pip','install','--python',sys.executable,'--only-binary',':all:',
                            '--target',str(stage),*PACKS[k][2].split()],check=True)
        if k in JS:
            name,version,digest,files=JS[k]
            url=f'https://registry.npmjs.org/{name}/-/{name}-{version}.tgz'
            with urllib.request.urlopen(url,timeout=90) as r:
                data=r.read(32*1024**2)
            if hashlib.sha512(data).digest()!=base64.b64decode(digest):
                raise ValueError('资源完整性检查失败')
            assets=stage/'assets'
            assets.mkdir()
            with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as tar:
                for f in files:
                    member=tar.getmember('package/'+f)
                    if not member.isfile():raise ValueError(f)
                    (assets/Path(f).name).write_bytes(tar.extractfile(member).read())
        verify(k,stage)
        (stage/'ready').write_text(str((PACKS[k][2],JS.get(k))))
        stage.rename(d)
    print(k,'安装验证通过',d)

def manage(args, interactive=False):
    keys=list(PACKS)
    if args and args[0]=='run':
        if len(args)<3 or args[1] not in PACKS or not available(args[1]):
            raise ValueError('请先安装模块，再用 modules run 模块名 脚本路径')
        script=Path(args[2]).resolve(strict=True)
        subprocess.run([sys.executable,'-X','utf8','-c',
            'import sys,runpy;sys.path.insert(0,sys.argv.pop(1));sys.argv.pop(0);runpy.run_path(sys.argv[0],run_name="__main__")',
            str(target(args[1])),str(script),*args[3:]],check=True)
        return
    free=shutil.disk_usage(ROOT).free//2**20
    print('磁盘可用',free,'MiB。下列为含临时空间的估算，实际随平台和缓存变化。')
    for i,k in enumerate(keys,1):
        label,size,*_=PACKS[k]
        print(i,k,label,'已装' if available(k) else f'约 {size} MiB')
    tools=[x for x in ['blender','ffmpeg','node','magick','darktable-cli'] if shutil.which(x)]
    print('系统 PATH 命令（仅供参考）',', '.join(tools) or '未发现')
    if interactive:
        values=input('输入编号，多选用空格分隔，回车取消 > ').split()
        if not values:return
        if not all(v in '12345' and len(v)==1 for v in values):raise ValueError('编号须为 1 到 5')
        args=[keys[int(i)-1] for i in values]
    if not args:return
    if not set(args)<=set(keys):raise ValueError('未知模块')
    todo=list(dict.fromkeys(args))
    need=sum(PACKS[k][1] for k in todo if not available(k))
    print('所选模块',', '.join(todo),'预计新增预算',need,'MiB')
    if need>free:raise ValueError('可用空间低于预计预算')
    if interactive and input('安装或复检？输入 y 继续 > ').strip().lower()!='y':return
    failed=[]
    for k in todo:
        try:install(k)
        except (OSError,ValueError,subprocess.CalledProcessError,tarfile.TarError,KeyError) as e:
            failed.append(k)
            print('安装失败',k,e)
    if failed:raise RuntimeError('请重试 '+' '.join(failed))
