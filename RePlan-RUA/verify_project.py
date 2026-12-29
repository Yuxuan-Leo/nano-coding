"""Recompute from the archived logs in a temporary workspace. No GPU required."""
import csv
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from collections import Counter


ROOT = Path(__file__).resolve().parent
if not __debug__ or sys.version_info < (3, 11):
    raise SystemExit("Use Python 3.11+ without -O.")

def rows(name, count):
    with (ROOT / 'history' / (name+'.csv')).open(encoding='utf-8-sig', newline='') as f:
        data = list(csv.DictReader(f))
    assert len(data) == count, name
    return data

def totals(data, fields):
    return [sum(r[k] in ('True','1') for r in data) for k in fields.split()]

def main():
    first = rows('Comparison-50', 50)
    assert totals(first,'A_success B_success early_hybrid_success repair_hybrid_success') == [43,40,46,47]
    validation = rows('Validation100',100)
    assert totals(validation,'base_success early_policy_success repair_policy_success') == [92,92,93]
    data = rows('Episodes150',150)
    assert Counter(r['group'] for r in data) == {'Goal':50,'Long':50,'Spatial':50}
    assert Counter(r['group'] for r in data if int(r['success'])) == {'Goal':38,'Long':29,'Spatial':38}
    br = rows('Branches64',64)
    outcomes = {(r['tag'],r['arm']):int(r['success']) for r in br}
    assert len(outcomes)==64
    assert [sum(int(r['success']) for r in br if r['arm']==k) for k in 'ABCD']==[2,3,1,0]
    blind = rows('Qwen4-Decisions16',16)
    assert len({r['tag'] for r in blind})==16
    assert all(outcomes[r['tag'],r['choice']]==int(r['observed_success']) for r in blind)
    assert sum(int(r['observed_success']) for r in blind)==1
    assert sum(max(outcomes[r['tag'],k] for k in 'ABCD') for r in blind)==4
    print('PASS 历史表格  Object 50 / 100，跨套件 150，分支 64，盲选 16', flush=True)

    with tempfile.TemporaryDirectory() as td:
        path = Path(td)/'v1'
        shutil.copytree(ROOT/'v1', path, ignore=shutil.ignore_patterns('report','__pycache__'))
        for script in ('tests.py','analyze.py','diagnosis.py','report.py'):
            proc = subprocess.run([sys.executable,'-B',script],cwd=path,capture_output=True,text=True)
            if proc.returncode:
                raise SystemExit(proc.stdout+proc.stderr)
            print('PASS',script,flush=True)
        summary = json.loads((path/'report/summary.json').read_text())
        assert summary == json.loads((ROOT/'v1/report/summary.json').read_text())
        for p in (ROOT/'v1/report').glob('*.csv'):
            assert (path/'report'/p.name).read_text()==p.read_text(), p.name
        assert summary['rescued']==[18,24] and not summary['harmed']
        print('PASS Goal t0  7/20 → 9/20，救回 18、24，误伤 0，双侧 p =',summary['p_exact_mcnemar'])

    for file in ('policies.py','gate.py'):
        assert (ROOT/'v1'/file).read_bytes()==(ROOT/'v2'/file).read_bytes()
    with tempfile.TemporaryDirectory() as td:
        dest=Path(td)/'v2'
        shutil.copytree(ROOT/'v2',dest,ignore=shutil.ignore_patterns('report','__pycache__'))
        p=subprocess.run([sys.executable,'-B','audit.py'],cwd=dest,capture_output=True,text=True)
        if p.returncode:
            raise SystemExit(p.stdout+p.stderr)
        for path in (ROOT/'v2').rglob('report/*'):
            if path.suffix in {'.json','.csv'}:
                copy=dest/path.relative_to(ROOT/'v2')
                assert path.read_text()==copy.read_text(),path
        stats=json.loads((dest/'report/summary.json').read_text())
        g,t=stats['0'],stats['3']
        assert (g['n'],g['control'],g['success'],len(g['saved']),len(g['harmed']))==(20,8,20,12,0)
        assert (t['control'],t['success'],t['A']['top100'],t['B']['top100'])==(0,0,4,9)
        print('PASS V2 主实验 8/20 → 20/20，救回 12，误伤 0')
        print('PASS 迁移任务 0/10 → 0/10，上层开度达到 100 mm 的回合 4 → 9')
        print('PASS 重新拟合模型、80 次感知检查、3 对 54° 诊断，历史统计表一致')

if __name__ == '__main__':
    main()
