"""Build a short Chinese decision memo from the last atomic summary. No model calls."""
import argparse,json,os
from pathlib import Path

def render(r):
    n=r['valid_A']
    e=r['eligible']
    aa=r['AA_n']
    ab=r['AB_n']
    ready=n==50 and aa==min(5,e) and ab==e
    def ratio(a,b):
        return f'{a}/{b}（{100*a/b:.1f}%）' if b else '暂无样本'
    def fmt(v):
        return '无有效配对' if v is None else f'{v:+.2f}'
    lines=['# Fast-RUA-4B · LIBERO-Object 第一阶段','',
        '**记录完整**' if ready else '**运行中或记录不全，暂不作效果判断。**','',
        f"- 有效基线 {n}/50，成功 {ratio(r['A_successes'],n)}。",
        f"- 合格点覆盖 {ratio(e,n)}，其中基线失败 {r['eligible_failures']} 条。",
        f"- A/A 完成 {aa}/{min(5,e)}，成功标签翻转 {r['AA_flips']} 条。",
        f"- A/B 完成 {ab}/{e}，挽救 {r['rescues']} 条，损害 {r['harms']} 条，均成功 {r['both_success']} 条，均失败 {r['both_fail']} 条。",
        f"- 配对平均回复轮次变化 {fmt(r['mean_paired_delta_turns'])}，控制步变化 {fmt(r['mean_paired_delta_steps'])}。",
        f"- 无效尝试累计 {r['invalid_attempts']} 次，包括后续已成功重跑的尝试。",'']
    if n==50:
        lines.append(f"当前样本中，若所有触发失败都能挽救且不损害成功回合，理论上限为 {r['ceiling_pp']:.1f} 个百分点。")
    if ready:
        assert r['full_gain_pp'] is not None
        lines.extend(['',f"每逢合格点强制中断一次，折算全组成功率为 {100*r['full_forced_rate']:.1f}%，差值 {r['full_gain_pp']:+.1f} 个百分点。"])
        if r['AA_flips']:
            lines.append('A/A 存在翻转。增加同策略重放并检查波动，再评估中断效果。')
        if r['eligible_failures']<3:
            lines.append('按目标 +5 个百分点估算，当前触发范围不足。复核未触发失败，评估更早的检查点。')
        elif not r['rescues']:
            lines.append('本次未观察到成功挽救。先核查中断反馈能否帮助模型改变动作。')
        else:
            lines.append('已观察到可挽救案例。逐条复核其原因与受损案例，扩充独立样本后验证能否提前区分。')
    lines+=['','## 按任务汇总','','|任务|基线成功|','|---|---|']
    for t,(s,n0) in sorted(r['by_task'].items()):
        lines.append(f'|{t}|{ratio(s,n0)}|')
    lines+=['','当前为训练种子上的可行性检查，不能代表完整基准或学习式策略效果。','']
    return '\n'.join(lines)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',type=Path,default=Path('runs')/os.environ.get('RUN_ID','object50'))
    root=parser.parse_args().root
    f=root/'summary.json'
    if not f.exists():raise SystemExit('Run bash run.sh report first')
    text=render(json.loads(f.read_text()))
    (root/'REPORT.md').write_text(text,encoding='utf-8')
    print(text)
