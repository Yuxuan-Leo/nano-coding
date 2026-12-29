from analyze import *
from base64 import b64encode
from html import escape
def grid(header,lines):
    h=''.join(f'<th>{i}</th>' for i in header.split('|'))
    body=''.join('<tr>'+''.join(f'<td>{cell}</td>' for cell in line)+'</tr>' for line in lines)
    return f'<div class="scroll"><table><thead><tr>{h}</tr></thead><tbody>{body}</tbody></table></div>'
def pairlink(seed):
    return f'<a href="#s{seed:02}">seed {seed}</a>'
def links(seeds):return '、'.join(map(pairlink,seeds)) or '无'
def mark(r):
    return '<b class="'+{'救回':'up','误伤':'down'}.get(r['outcome'],'muted')+'">'+r['outcome']+'</b>'
def rate(n,d):return f'{n}/{d}（{n/d:.1%}）' if d else '无此类样本'
def pic(d,file,cap):
    return f'<figure><img loading="lazy" src="data:image/jpeg;base64,{b64encode(file.read_bytes()).decode()}" alt="{cap}"><figcaption>{cap}</figcaption></figure>'
def last_frame(d,arm,total,success):
    pics=sorted(d.glob('cell*_agentview.jpg'))
    if not pics:return '<p>未存主相机帧</p>'
    f=pics[-1];u=next(x for x in cells(d) if x['cell']==int(f.name[4:7]))
    return pic(d,f,arm+' · '+('成功' if success else '失败')+f" · 画面第 {u['step_after']} 步 / 结束第 {total} 步")
def moves_table(d,arm,t):
    v=read(d/'trial.json');lines=[]
    for m in v['moves']:
        if m['turn']<t-1:continue
        lines.append([m['turn'],m['step'],fmt_target(m),m['err_mm'],'BLOCKED' if m['blocked'] else '到位' if m['ok'] else '未到位'])
    return f'<details><summary>{arm} 组逐次移动反馈</summary>'+grid('轮次|累计步|目标位置 (m)|误差 (mm)|结果',lines)+'</details>'
def one(r,notes):
    seed=r['seed'];k=f's{seed:02}';d=D/k
    t=r['split_turn']
    note=notes.get(seed,'')
    pair=''.join(last_frame(d/a,a,r[a+'_steps'],r[a+'_success']) for a in 'AB')
    if t:
        feedback=next(c for c in cells(d/'B') if c['turn']==t+1)
        text=f"""第 {t} 轮结束于第 {r['split_step']} 步，目标 XYZ 为 ({r['target_xyz']}) m，连续两次受阻的偏差为 {r['prev_err_mm']:.1f} 和 {r['err_mm']:.1f} mm。剩余 {r['steps_left']} 步。"""
        trace='<details><summary>查看纠偏代码及其实际反馈</summary><pre>'+escape(feedback['code']+'\n\n'+feedback['output']+'\n'+(feedback['error'] or ''))+'</pre></details>'
    else:
        text='没有出现可执行干预的决策点，两次仿真完整回放的物理记录一致。'
        trace=''
    return f"""<details id="{k}" class="case" data-type="{r['outcome']}" data-fired="{r['triggered']}" {'open' if r['outcome'] in ('救回','误伤') else ''}>
    <summary>Seed {seed}　{mark(r)} <em>A {r['A_steps']} 步　/　B {r['B_steps']} 步</em></summary>
    <p>{text}</p><p>{note}</p><div class="pictures">{pair}</div>
    {grid('组别|中层末态开度 (mm)|BLOCKED 次数|回复轮数|结束原因',[[a,r[a+'_open_mm'],r[a+'_blocked'],r[a+'_turns'],r[a+'_end']] for a in 'AB'])}
    {trace}{moves_table(d/'A','A',t or 1)}{moves_table(d/'B','B',t) if t else ''}</details>"""
def summary_table(rows):
    return grid('种子|配对结果|触发步|A 成败|B 成败|A 步|B 步|步数差 B−A|受阻次数 A / B|开度 mm A / B',
       [[pairlink(r['seed']),mark(r),r['split_step'] if r['triggered'] else '—',*['成功' if r[a+'_success'] else '失败' for a in 'AB'],r['A_steps'],r['B_steps'],f"{r['delta_steps']:+}",f"{r['A_blocked']} / {r['B_blocked']}",f"{r['A_open_mm']} / {r['B_open_mm']}"] for r in rows])
def fix_table(rows):
    def disp(x):return x if x is not None else '未完成'
    return grid('种子|可用步数|原偏差 mm|绕行后偏差 mm|闭爪|纠偏消耗步数|分叉后受阻 A / B|结局',[
       [pairlink(r['seed']),r['steps_left'],r['err_mm'],disp(r['approach_err_mm']),'执行' if r['close'] else '未执行',r['fix_steps'],
       f"{r['A_after_blocked']} / {r['B_after_blocked']}",mark(r)] for r in rows if r['triggered']])
