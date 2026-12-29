"""Build portable, interactive Chinese HTML with paired terminal views."""
import csv,json,base64,html
from pathlib import Path
def read(f):return json.loads(Path(f).read_text())
def rows(f):
    with Path(f).open(encoding="utf-8-sig") as inp:return list(csv.DictReader(inp))
def image(p):
    if not p.exists():return ''
    return 'data:image/jpeg;base64,'+base64.b64encode(p.read_bytes()).decode()
def material(folder,tag):
    out=[]
    root=Path(folder)
    for r in rows(root/'report/pairs.csv'):
        key='t'+r['task']+'s'+r['seed']
        d=root/'evidence'/key
        r['group']=tag or r['task']
        for a in 'AB':
            r[a+'image']=image(d/a/'last.jpg')
            ev=read(d/a/'trial.json')['events']
            r[a+'order']=' → '.join('#'+str(ev[0]['ids'][i]) for i in ev[0]['order'][:3]) if ev else '无匹配检测'
        out.append(r)
    return out
def fraction(i,n):return f'{i}/{n}（{100*i/n:.0f}%）'
def join(items):return '、'.join(map(str,items)) or '无'
def outcomes(s):
    n=s['n']
    return f"""<div class="stats"><div>对照成功<b>{fraction(s['control'],n)}</b></div>
    <div>学习排序成功<b>{fraction(s['success'],n)}</b></div><div>成功率变化<b>{s['delta_pp']:+.0f} 个百分点</b></div>
    <div>救回 / 误伤<b>{len(s['saved'])} / {len(s['harmed'])}</b></div></div>"""
def metrics(s,name,baseline):
    n=s['n']
    def ratio(k):return ' → '.join(str(s[a][k]) for a in 'AB')
    def means(k):return ' → '.join(f"{s[a][k]/n:.2f}" for a in 'AB')
    other='中层任务误拉上层 '+ratio('wrong_top')+' 次' if '中层' in name else '上层最大开度达到 100 mm 的回合 '+ratio('top100')
    return f"""<h3>{name}</h3>{outcomes(s)}
    <p>{baseline}。救回的 seed 为 {join(s['saved'])}。误伤的 seed 为 {join(s['harmed'])}。双侧精确 McNemar 检验 p = {s['p']:.5g}。</p>
    <p class="small">{other}　·　平均控制步 {means('step')}　·　平均回复轮数 {means('turns')}　·　绕行触发数 {ratio('repairs')}</p>"""
def build():
    data=material('.',None)+material('diagnostic54','wide')
    s=read('report/summary.json');g=s['0'];u=s['3'];w=read('diagnostic54/report/summary.json')['0']
    view=read('report/perception.json')
    test=read('protocol.json')
    transfer=Path('transfer.txt').read_text().strip()
    header=Path('conclusion.txt').read_text().strip()
    tab=''
    for k,n in [('1.0','45°　原提示'),('0.8','36°　原提示'),('1.2','54°　原提示'),('handle','45°　简化提示')]:
        v=view[k]
        tab+='<tr><td>'+n+'</td>'+''.join(f'<td>{v[c]}/20</td>' for c in ('simple','top3','learned','top3_mid','learned_mid'))+'</tr>'
    tag=html.escape(header).replace('\n','<br>')
    chart=Path('style.css').read_text()
    page=f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>RePlan-RUA V2 · 候选排序与跨任务测试</title><style>{chart}</style></head><body>
    <header><div class="wrap"><div class="kicker">REPLAN–RUA　/　02　　A800　·　FAST-RUA-4B-SFT</div>
    <h1>先找对把手，再决定怎样靠近</h1><p>用 14 个初态学习上、中、下三层把手的相对关系。冻结模型后，改变初态、任务指令、相机视角和分割提示，分别检查执行结果与定位表现。</p></div></header>
    <main class="wrap"><div class="take">{tag}</div><h2>01　同一初态，两种工具返回顺序</h2>
    <p>A 保留 Fast-RUA 的原始置信度顺序。B 用学习模型把选出的三个把手依上、中、下排列，其余候选排在后面。两组均启用 V1 的单次受阻绕行，4B 权重与动作预算一致。新增模块只影响第 0 步的正面把手检测列表。</p>
    {metrics(g,'主实验　打开中层抽屉','Goal t0，seed 25 至 44，对照为 V1')}
    {metrics(u,'迁移实验　打开上层抽屉并将碗放入','Goal t3，seed 25 至 34，对照为 V1')}
    <p>{html.escape(transfer)}</p>
    <p class="small">两项任务共享部分布局和种子，分别统计。误拉上层按上层最大开度 ≥ 100 mm 且中层 &lt; 10 mm 判断。最终成败只看环境返回值。开抽屉仅是放碗任务的一个步骤。</p>
    <h2>02　逐对复盘</h2><p><b>为什么能救回 12 次？</b> 在主实验的 40 次仿真里，模型第一次测量把手都使用了 <code>handles[1]</code>。V1 的 12 个失败中，8 次测到了上层（178 至 179 mm），4 次测到低位（38 至 39 mm）。排序后 20 次都测到中层高度（106 至 107 mm）。其中 6 次仍触发绕行。</p><p>切换任务和 seed 查看各自最后一张正面相机记录。两帧不要求同一时刻。候选编号取第 0 步首次匹配列表的前三项。</p>
    <div class="tabs" id="tabs"></div><div class="picks" id="picks"></div>
    <div id="caption" aria-live="polite"></div>
    <div class="frames"><div><h3 id="titleA"></h3><img id="imgA" alt="对照末帧"><p id="infoA"></p></div><div><h3 id="titleB"></h3><img id="imgB" alt="学习排序末帧"><p id="infoB"></p></div></div>
    <h2>03　学习模型比简单排序多带来了什么</h2>
    <p>几何规则只在恰有三个不同行的候选时按像素纵坐标排序，其他情况回退原顺序。在中层任务上它成功 {g['vs_geometry']['control']}/{g['n']}，上层放碗任务上成功 {u['vs_geometry']['control']}/{u['n']}。若规则在一条已执行轨迹的所有决策点都给出完全相同的排列，就复用该轨迹，独立执行数以记录为准。</p>
    <p>再取相同的 20 个中层初态，在仿真中改变正面相机的垂直视场角，或将 SAM 3 提示从 drawer handle 改为 handle。前三排序始终取分数最高的三个再按图像高度排列。下表检查候选中心到仿真把手投影的距离是否在 12 px 内。前三列要求三层全对，后两列只看中层。</p>
    <div class="scroll"><table><thead><tr><th>输入条件</th><th>几何规则</th><th>前三排序</th><th>学习排序</th><th>前三 · 中层</th><th>学习 · 中层</th></tr></thead><tbody>{tab}</tbody></table></div>
    <p class="small">80 次感知评估来自 20 个重复使用的初态。中心接近不能保证分割边界正确，也不能保证抓取成功。这里没有增加 80 个闭环回合。</p>
    <h2>04　把排序差异放回仿真</h2>
    {metrics(w,'诊断　54° 视角打开中层抽屉','对照改为前三排序。只选取其三层定位失败的 28、31、40 三个初态')}
    <p>seed 40 的前三排序首测高度为 74 mm，学习排序为 107 mm。后者多次受阻，在第 139 步绕行才抓住把手，用了 257 步，对照只用 148 步。合计三对，学习排序多用 101 步。这三对是看过感知结果后挑出的困难案例，只用于诊断。没有纳入主实验，也不能用于估算更换镜头后的平均成功率。</p>
    <h2>05　模型如何学习</h2>
    <p>从 Goal t0 的 seed 0 至 14 提取第 0 步检测。用仿真器将三个真实把手中心投影回相机平面来监督训练。seed 1 有两个候选落在中层的标签半径内，按歧义规则剔除。保留 14 个初态，另用 15 至 24 做开发检查。初态 45 至 49 保留未用。</p>
    <p>对三个候选的有序组合提取 10 个特征，包括两段相对位移，以及宽、高和像素面积的相邻对数比。拟合对角高斯分布，用平均标准化平方距离排序。所有维度的经验标准差均低于下限 0.08，实际主要学习了均值。超过 8 个、少于 3 个、最佳代价大于 9 或前两名差距小于 1 时沿用原顺序。</p>
    <p>在线输入只有工具返回的检测信息。排序不读取 seed、任务成败或关节真值，不向模型增加提示词。两组独立重置仿真，复用并核验分叉前的模型回复，首次改变顺序之后重新推理。每次最多 300 步和 60 轮回复。前缀回放会减少推理用时，故不比较墙钟速度。</p>
    <footer>本页内嵌末帧与数据，可离线阅读。完整代码和逐回合证据见配套压缩包。</footer></main>"""
    Path('V2.html').write_text(page+'<script>const rows='+json.dumps(data,ensure_ascii=False)+';'+chr(10)+Path('explore.js').read_text()+'</script></body></html>')
if __name__=='__main__':build()
