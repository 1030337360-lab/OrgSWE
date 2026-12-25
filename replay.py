"""Offline, bounded replay of pinned upstream tests. No agent calls."""
import zipfile, json, csv, os, subprocess, sys, tempfile, platform
from pathlib import Path
from datetime import datetime,timezone
def run():
    root=Path('/data')
    os.environ.update(PYTHONDONTWRITEBYTECODE='1',PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',PYTHONUTF8='1')
    for whl in Path('/deps').glob('*.whl'):
        zipfile.ZipFile(whl).extractall('/tmp/pkg')
    sys.path.insert(0,'/tmp/pkg')
    import pytest
    print(json.dumps(dict(python=platform.python_version(),platform=platform.platform(),pytest=pytest.__version__,utc=datetime.now(timezone.utc).isoformat())),flush=True)
    for c in json.loads((root/'index.json').read_text()):
        d=root/c['id']
        for stage,sha in c['stages'].items():
            for tag,node in c['tests'].items():
                with tempfile.TemporaryDirectory() as work:
                    for z in (stage,tag):zipfile.ZipFile(d/(z+'.zip')).extractall(work)
                    env=dict(os.environ,PYTHONPATH=work+'/src:/tmp/pkg')
                    cmd=['python','-m','pytest','-vv','--color=no','-p','no:cacheprovider','--tb=short',node]
                    try:
                        p=subprocess.run(cmd,cwd=work,env=env,capture_output=True,text=True,timeout=3)
                        log=p.stdout+p.stderr
                        status={0:'PASS',1:'FAIL'}.get(p.returncode,'ERROR')
                    except subprocess.TimeoutExpired as e:
                        status='TIMEOUT';log=(e.stdout or b'').decode(errors='replace')+'\n3 s timeout\n'
                    print(json.dumps([c['id'],stage,sha,tag,node,status,log]),flush=True)
if __name__=='__main__':
    if '--inside' in sys.argv:run();sys.exit(0)
    r=Path(__file__).resolve().parent
    wheels=Path(sys.argv[1]).resolve()
    out=Path(sys.argv[2]).resolve()
    out.mkdir(parents=True,exist_ok=False)
    image='python@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76'
    command=['docker','run','--rm','--pull=never','--network=none','--cap-drop=ALL','--security-opt=no-new-privileges','--memory=768m','--pids-limit=64','--read-only','--user','65534:65534','--tmpfs','/tmp:rw,nosuid,size=256m','-v',str(wheels)+':/deps:ro','-v',str(r/'grader')+':/data:ro','-v',str(r/'replay.py')+':/script.py:ro',image,'python','/script.py','--inside']
    raw=subprocess.check_output(command,timeout=180).decode('utf8').splitlines()
    meta=json.loads(raw[0]);meta['image']=image
    (out/'env.json').write_text(json.dumps(meta,indent=2),encoding='utf8')
    with (out/'results.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['case','stage','sha','tag','node','status','log'])
        for line in raw[1:]:
            *row,log=json.loads(line)
            file='_'.join([row[0],row[1],row[3]])+'.txt'
            (out/file).write_text(log,encoding='utf8')
            print(row[0],row[1],row[3],row[5],log.splitlines()[-1][:125])
            w.writerow(row+[file])
