"""Re-score saved OrgSWE submissions offline. No credentials or model calls."""
import argparse
import json
import tempfile
from pathlib import Path

from solo import ROOT, dependencies, dump, run, sandbox, setup, shell, unpack


def apply_submission(case, path):
    files = setup(case)
    if case == 'L1':
        original = unpack(ROOT / 'grader/L1/2563_post.zip')
        assert all(files[k] == v for k, v in original.items() if k.startswith('src/'))
        return files
    with tempfile.TemporaryDirectory() as work:
        for k, v in files.items():
            p = Path(work) / k
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(v)
        patch = (path / 'submission.diff').read_bytes()
        if patch:
            run(['git', 'apply', '--no-index', '--whitespace=nowarn', '-'], patch, cwd=work)
        for k in files:
            if k.startswith('src/'):
                files[k] = (Path(work) / k).read_bytes()
    return files


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('submissions', type=Path)
    parser.add_argument('--wheels', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    lib = dependencies(args.wheels)
    args.out.mkdir(parents=True, exist_ok=False)
    rows = []
    for c in json.loads((ROOT/'grader/index.json').read_text()):
        case = c['id']
        sub = args.submissions / case
        if not (sub / 'answer.md').is_file():
            continue
        files = apply_submission(case, sub)
        sources = {k: v for k, v in files.items() if k.startswith('src/')}
        for tag, node in c['tests'].items():
            oracle = unpack(ROOT/'grader'/case/(tag+'.zip'))
            with sandbox({**sources, **oracle}, lib) as box:
                result = shell(box, 'python -m pytest -vv --tb=short --color=no -p no:cacheprovider '+node)
            log = case+'-'+tag+'.txt'
            (args.out/log).write_text(result, encoding='utf8')
            status = {'exit=0': 'PASS', 'exit=1': 'FAIL', 'exit=124': 'TIMEOUT'}.get(
                result.splitlines()[0], 'ERROR')
            print(case, tag, status, result.splitlines()[-1][:110], flush=True)
            rows.append({'case': case, 'target': 'fixed review candidate' if case=='L1' else 'model patch',
                         'test': node, 'status': status, 'log': log})
    if not rows:
        raise ValueError('No completed submissions')
    dump(args.out/'results.json', rows)


if __name__ == '__main__':
    main()
