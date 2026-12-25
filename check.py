"""Offline integrity, source coverage, and repeatability checks. No network calls."""
from pathlib import Path
from hashlib import sha256
import json,csv,zipfile
root=Path(__file__).resolve().parent
def readcsv(p):
    with (root/p).open(encoding='utf-8-sig',newline='') as f:return list(csv.reader(f))[1:]
def readjson(p):return json.loads((root/p).read_text(encoding='utf8'))
def readzip(p):
    with zipfile.ZipFile(p) as z:
        assert not z.testzip()
        return {k:z.read(k) for k in z.namelist()}
def status(name):
    data={}
    for case,stage,sha,tag,node,s,log in readcsv(name+'/results.csv'):
        t=(root/name/log).read_text(encoding='utf8')
        assert node in t
        assert s in ('PASS','FAIL','TIMEOUT')
        assert {'PASS':' passed','FAIL':' failed','TIMEOUT':'3 s timeout'}[s] in t
        assert (case,stage,tag) not in data
        data[case,stage,tag]=(sha,node,s)
    return data
def main():
    assert __debug__,'Do not disable assertions'
    catalog=readcsv('catalog/sources.csv')
    assert len(set(x[1] for x in catalog))==len(catalog)
    index={c['id']:c for c in readjson('grader/index.json')}
    assert set(index)=={c['id'] for c in readjson('catalog/cases.json')}
    for i,key,kind,label,url,sha,stamp,author,path,h in catalog:
        assert i in index and url.startswith('https://github.com/pallets/click/') and (root/path).is_file()
        if h:
            p=root/path
            if kind=='test':
                tag=key[len(i)+1:]
                data=readzip(p)[index[i]['tests'][tag].split('::')[0]]
            else:data=p.read_bytes()
            assert sha256(data).hexdigest()==h and sha in url,key
    first=status('replay_log')
    assert first==status('repeat_log')
    expected={}
    for c in readjson('catalog/cases.json'):
        i=c['id'];obj=index[i]
        stage=str(c['cut'])+'_pre'
        f=readzip(root/'inputs'/(i+'.zip'))
        assert all(k.startswith(('src/click/','tests/')) or k in ('candidate.diff','LICENSE.txt') for k in f)
        assert all(f[k]==v for k,v in readzip(root/'grader'/i/(stage+'.zip')).items())
        for st,sha in obj['stages'].items():
            for tag,node in obj['tests'].items():expected[i,st,tag]=(sha,node)
    assert expected=={k:v[:2] for k,v in first.items()}
    print('OK:',len(index),'cases,',len(catalog),'source rows,',len(first),'pairs x 2 with equal statuses')
if __name__=='__main__':main()
