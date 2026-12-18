"""Build the portable archive from the maintainer's installed, verified V9 runtime."""
from pathlib import Path
import hashlib, json, shutil, sys, zipfile
ROOT = Path(__file__).resolve().parent
OUT = ROOT/'runtime'
V9 = 'f5fb874cb53a81f182578e4bef41a164b404ae29c5b4cff225bcf0cfc3890b8a'
def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def stage(src):
    src=Path(src).resolve()
    b=src/'engine/bin'
    t=src/'engine/src/Strata-main/terminal'
    if digest(b/'strata.exe')!=V9:
        raise SystemExit('Expected KI29 V9 engine')
    if OUT.exists():
        raise SystemExit('Stage in a clean copy of the repo')
    def copy(path,dest):
        if (path.suffix=='.pem' and path.name!='cacert.pem') or path.is_symlink() or path.suffix.lower() in ('.gguf','.safetensors','.log','.key','.pyc','.pdb','.env'):
            raise ValueError(path)
        target=OUT/dest
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(path,target)
    for name in ['strata.exe','strata-vision.exe','cublas64_13.dll','cublasLt64_13.dll','MSVCP140.dll','VCRUNTIME140.dll','VCRUNTIME140_1.dll']:
        copy(b/name,'bin/'+name)
    for p in (b/'licenses').glob('*.txt'):
        copy(p,'bin/licenses/'+p.name)
    for p in (t.parent/'notices').glob('*.txt'):
        copy(p,'notices/'+p.name)
    for d in ('serve','strata_control','tools'):
        for p in (t/d).rglob('*'):
            if not p.is_file() or p.name.startswith('test_') or '__pycache__' in p.parts:
                continue
            rel=p.relative_to(t)
            if (len(rel.parts)==2 and p.suffix=='.py') or rel.parts[:2] in [('serve','web'),('serve','server_parts')]:
                copy(p,Path('terminal')/rel)
    for name in ['client.py','__init__.py']:
        copy(t/'strata_cli'/name,'terminal/strata_cli/'+name)
    for name in ['draft_vocab.bin','settings-register.json']:
        copy(t/'data'/name,'terminal/data/'+name)
    py=src/'python'
    for p in py.rglob('*'):
        rel=p.relative_to(py)
        if not p.is_file() or '__pycache__' in rel.parts or p.suffix in ['.pdb','.pyc','.lib'] or p.name in ['direct_url.json','RECORD']:
            continue
        if rel.parts[0] in ['DLLs','Lib'] or p.name in ['python.exe','python3.dll','python312.dll','LICENSE.txt','vcruntime140.dll','vcruntime140_1.dll']:
            copy(p,Path('python')/rel)
    print('Staged',OUT)
def release():
    if digest(OUT/'bin/strata.exe')!=V9:
        raise SystemExit('V9 missing')
    archive=ROOT.parent/'Strata-V9-4070Ti-win64.zip'
    files=[ROOT/p for p in ['README.md','STRATA-LICENSE.txt','THIRD_PARTY.md','launch.py','weights.json','Start.cmd','Start-256K.cmd','Choose.cmd','Start-V6.cmd','Start-V6-256K.cmd','Check.cmd','docs/RESULTS.md','docs/PARAMETERS.md']]
    files+=sorted((ROOT/"profiles").glob("v[69]-q4_0-*.json"))
    files+=sorted(f for f in OUT.rglob('*') if f.is_file() and '__pycache__' not in f.parts)
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for f in files:
            rel=f.relative_to(ROOT)
            if f.suffix.lower() in ('.gguf','.safetensors','.log','.key','.pyc','.pdb','.env') or f.is_symlink() or (f.suffix=='.bin' and f.name!='draft_vocab.bin'):
                raise ValueError(f)
            z.write(f,ROOT.name+'/'+rel.as_posix())
    sha=digest(archive)
    archive.with_suffix('.zip.sha256').write_text(sha+'  '+archive.name+'\n',encoding='ascii')
    print(archive,archive.stat().st_size,sha)
if __name__=='__main__':
    if len(sys.argv)==2:
        stage(sys.argv[1])
    else:
        release()



