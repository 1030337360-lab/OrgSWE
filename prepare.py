"""Extract only the pinned histories from a local pallets/click git object store."""
from pathlib import Path
import csv, json, subprocess, sys, hashlib, zipfile, io, ast
root=Path(__file__).resolve().parent
cat=root/'catalog'
cases=json.loads((cat/'cases.json').read_text(encoding='utf8'))
gh=json.loads((cat/'github.json').read_text(encoding='utf8'))
repo='https://github.com/pallets/click'
def git(*args):
    return subprocess.check_output(['git','-C',sys.argv[1],*args])
def show(sha,f): return git('show',sha+':'+f)
def table(name,heads,rows):
    with (cat/name).open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.writer(f);out.writerow(heads);out.writerows(rows)
def sha256(data):return hashlib.sha256(data).hexdigest()
def pack(p,files):
    p.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(p,'w') as z:
        for k,v in sorted(files.items()):
            z.writestr(zipfile.ZipInfo(k),v,compress_type=zipfile.ZIP_DEFLATED)
def archive(sha):
    data=git('archive','--format=zip',sha,'src/click','LICENSE.txt')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return {k:z.read(k) for k in z.namelist() if not k.endswith('/')}
def sourcefile(sha,f):return repo+'/blob/'+sha+'/'+f
if __name__=='__main__':
    sources=[]; reviews=[]; tasks=[]
    for c in cases:
        i=c['id']; d=root/'grader'/i; d.mkdir(exist_ok=True,parents=True)
        def row(key,kind,role,link,sha='',stamp='',author='',path='',digest=''):
            sources.append([i, i+'-'+str(key),kind,role,link,sha,stamp,author,path,digest])
        for n in c['events']:
            a=gh[str(n)]
            row(n,a['kind'],a['title'],a['url'],a.get('sha',''),a['created_at'],a['author'],'catalog/github.json')
            for v in a.get('reviews',[]):
                reviews.append([i,n,v['author'],v['submitted_at'],v['state'],v['author']==a['author'],v['submitted_at']<=a['merged_at'],v['id'],a['url']])
            for v in a['inline']:
                row(v['id'],'inline',v['path'],v['url'],'',v['created_at'],v['author'],'catalog/github.json')
        stages={}
        for n in c['stages']:
            a=gh[str(n)]; base=a['base']; sha=a['sha']
            assert git('rev-parse',sha+'^1').decode().strip()==base,(i,n,base)
            for suffix,rev in [('pre',base),('post',sha)]:
                stage=str(n)+'_'+suffix; stages[stage]=rev
                p=d/(stage+'.zip');pack(p,archive(rev))
                row(stage,'tree',suffix+' #'+str(n),repo+'/tree/'+rev+'/src/click',rev,git('show','-s','--format=%cI',rev).decode().strip(),'',p.relative_to(root).as_posix(),sha256(p.read_bytes()))
            patch=git('diff','--no-ext-diff','--no-renames',base,sha,'--','src/click','tests')
            p=d/(str(n)+'.diff');p.write_bytes(patch)
            row(str(n)+'-delta','diff','src/click + tests',repo+'/compare/'+base+'..'+sha,sha,a['merged_at'],'',p.relative_to(root).as_posix(),sha256(patch))
            if n==c['cut']:
                prep=archive(base)
                with zipfile.ZipFile(io.BytesIO(git('archive','--format=zip',base,'tests'))) as z:
                    prep.update({k:z.read(k) for k in z.namelist() if not k.endswith('/')})
                # Development starts before the change. The review case also gets the proposed code diff.
                if i=='L1': prep['candidate.diff']=patch
                pack(root/'inputs'/(i+'.zip'),prep)
        tests={}
        for tag,n,mod,name in c['oracle']:
            sha=gh[str(n)]['sha'];file='tests/test_'+mod+'.py';data=show(sha,file)
            node=next(x for x in ast.parse(data).body if isinstance(x,ast.FunctionDef) and x.name==name)
            start=min([node.lineno]+[x.lineno for x in node.decorator_list])
            p=d/(tag+'.zip');pack(p,{file:data,'tests/conftest.py':show(sha,'tests/conftest.py'),'LICENSE.txt':show(sha,'LICENSE.txt')})
            link=sourcefile(sha,file)+f'#L{start}-L{node.end_lineno}'
            row(tag,'test',name,link,sha,'','',p.relative_to(root).as_posix(),sha256(data))
            tests[tag]=file+'::'+name
        tasks.append(dict(id=i,stages=stages,tests=tests))
    (root/'grader'/'index.json').write_text(json.dumps(tasks,indent=2),encoding='utf8')
    table('sources.csv',['案例','来源ID','类型','标题或用途','公开链接','完整SHA','来源时间 ISO8601','公开账号','本地文件','SHA256（test 为原测试文件，tree 为压缩包，diff 为补丁）'],sources)
    table('reviews.csv',['案例','PR','账号','提交时间UTC','事件状态','与PR作者同账号','不晚于合并','公开Review节点ID','PR链接'],reviews)
