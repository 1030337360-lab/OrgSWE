"""Post-run diagnostics on visible tests. These do not change the frozen oracles."""
import argparse
import difflib
from pathlib import Path
from evaluate import apply_submission
from solo import dependencies, setup, sandbox, shell

p=argparse.ArgumentParser()
p.add_argument('submissions',type=Path)
p.add_argument('--wheels',required=True,type=Path)
p.add_argument('--out',required=True,type=Path)
a=p.parse_args()
lib=dependencies(a.wheels)
a.out.mkdir(parents=True,exist_ok=False)
for case,tests in [('L2','tests/test_termui.py::test_confirmation_prompt'),
                   ('L3','tests/test_termui.py tests/test_testing.py')]:
    old=setup(case)
    new=apply_submission(case,a.submissions/case)
    changes=[]
    for k in sorted(old):
        if k.startswith('src/') and new[k]!=old[k]:
            changes.extend(difflib.unified_diff(
                old[k].decode().replace('\r\n','\n').splitlines(True),
                new[k].decode().replace('\r\n','\n').splitlines(True),'a/'+k,'b/'+k))
    (a.out/(case+'-source.diff')).write_bytes(''.join(changes).encode())
    for label,files in [('before',old),('after',new)]:
        with sandbox(files,lib) as box:
            obs=shell(box,'python -m pytest -q -p no:cacheprovider --tb=short '+tests)
        print(case,label,obs.splitlines()[-1][:150],flush=True)
        (a.out/(case+'-'+label+'.txt')).write_text(obs,encoding='utf8')
