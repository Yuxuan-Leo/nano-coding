from layout import *
from diagnosis import diagnosis
from case_notes import notes,insight,headline,recommendation
def main():
    rows,arms,s=calculate()
    di=diagnosis(rows)
    a=s['A_success'];b=s['B_success'];f=20-a;t=len(s['triggered']);ft=len(s['failed_triggered'])
    g=len(s['rescued']);h=len(s['harmed']);unt=[i['seed'] for i in rows if not i['triggered'] and not i['A_success']]
    assert s['rescued']==[18,24] and s['triggered']==[12,13,16,18,24] and not s['harmed']
    assert [i for i in unt if di[i,'A']['max_top']>=150 and di[i,'A']['max_middle']==0]==[6,8,9,11,21,22]
    assert s['A_steps']==4852 and s['B_steps']==4706 and s['A_blocked']==58 and s['B_blocked']==41
    table('Goal0-Notes20.csv',[dict(seed=i['seed'],outcome=i['outcome'],fired=i['triggered'],note=notes[i['seed']]) for i in rows])
    first=f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>中层抽屉 · 冻结规则对照实验</title><style>{Path('design.css').read_text()}</style></head>
    <body><nav><div><a href="#top">总览</a><a href="#check">触发与救回</a><a href="#all">20 对结果</a><a href="#trace">轨迹复盘</a><a href="#method">实验方法</a></div></nav>
    <main><header id="top"><div class="eyebrow">FAST-RUA-4B-SFT　 /　 LIBERO-GOAL T0　 /　 A800</div>
    <h1>{headline}</h1><p>任务为打开中层抽屉。对 seed 5 至 24 逐一配对，每组各运行 20 次仿真。A 为原始执行，B 为冻结的局部路径重规划。</p>
    <div class="kpi"><div>原始成功率<b>{a*5}%</b>{a} / 20 回合</div><div>纠偏后成功率<b>{b*5}%</b>{b} / 20 回合</div>
    <div>救回失败<b>{g} / {f}</b>以基线失败为分母</div><div>新增失败<b>{h} / {a}</b>以基线成功为分母</div></div></header>"""
    cost=grid('指标|A 基线|B 冻结规则|B − A',[[title,fmt(s['A_'+k]/den),fmt(s['B_'+k]/den),sign((s['B_'+k]-s['A_'+k])/den)] for title,k,den,fmt,sign in [
      ('累计控制步','steps',1,lambda x:str(int(x)),lambda x:f'{x:+.0f}'),('平均控制步','steps',20,lambda x:f'{x:.2f}',lambda x:f'{x:+.2f}'),
      ('明确受阻总次数','blocked',1,lambda x:str(int(x)),lambda x:f'{x:+.0f}'),('平均回复轮数','turns',20,lambda x:f'{x:.2f}',lambda x:f'{x:+.2f}')]])
    ua=sum(di[i,'A']['blocked']==0 for i in unt)
    uc=sum(di[i,'A']['short']>0 for i in unt)
    first+=f"""<section id="check"><h2>01　哪些回合因纠偏改变了结果？</h2>
    <p>在 {f} 个基线失败中，{ft} 个触发了局部纠偏，救回 {g} 个。触发的基线失败中，救回比例为 {rate(g,ft)}。另有 {len(unt)} 个失败未触发。</p>
    <div class="compare"><div class="card"><b>救回 {g} 条</b><p>{links(s['rescued'])}</p></div>
    <div class="card"><b>误伤 {h} 条</b><p>{links(s['harmed'])}</p></div></div>
    <p>同一初态下两组均成功 {len(s['both_ok'])} 条，均失败 {len(s['both_fail'])} 条。净变化为 {b-a:+d} 条，相差 {(b-a)*5:+d} 个百分点。</p>
    <h3>{t} 次实际触发的反馈</h3>{fix_table(rows)}
    <p class="small">原偏差取第二次受阻反馈。绕行后偏差取再次接近原目标时的距离误差，未完成指预算内未获得该动作的完成反馈。闭爪只代表发出了命令。任务成败由环境判定。</p>
    {insight}<h3>没有触发的失败</h3><p>{links(unt)}。其中 {ua} 条从未收到明确的 BLOCKED 反馈，{uc} 条出现过 short of target。两项可重叠。没有触发的样本不提供干预后的反事实结果。</p>
    <h3>控制与推理成本</h3>{cost}<p class="small">只计实际 goto 反馈中的 BLOCKED，不含试算和 short of target。回复轮数包含固定纠偏轮。所有种子计入均值。</p>
    <aside>20 对样本中只有 {g+h} 对结局发生变化，双侧精确 McNemar 检验 p = {s['p_exact_mcnemar']:.3f}。本批只能说明该任务上观察到的成败变化，不能据此断言具有稳定的总体收益。</aside></section>
    <section id="all"><h2>02　20 对种子逐项对照</h2><p>点击 seed 查看两次执行的结果和反馈。步数差为负时，B 使用的控制步更少。</p>{summary_table(rows)}</section>
    <section id="trace"><h2>03　逐回合复盘</h2><p>图片来自各回合最后保存的主相机画面，点击可放大。开度来自事后记录的中层抽屉关节。</p>
    <div class="buttons"><button data-f="all" class="active">全部</button><button data-f="fired">触发纠偏</button><button data-f="救回">救回</button><button data-f="误伤">误伤</button><button data-f="均失败">均失败</button><span id="n"></span></div>"""
    first+=''.join(one(i,notes) for i in sorted(rows,key=lambda r:({'救回':0,'误伤':1,'均失败':2,'均成功':3}[r['outcome']],-r['triggered'],r['seed'])))
    first+=f"""</section><section id="method"><h2>04　冻结规则与结论边界</h2>
    <p>用 Fast-RUA-4B-SFT、Panda、深度输入和 SAM 3 执行。每次上限 300 控制步、60 轮、1,800 秒。没有调用额外的大模型或引入训练。旧的 seed 0 至 4 未计入本次结果。</p>
    <p>两次连续的非试算 goto 都明确受阻，且目标三维坐标按毫米显示相同，才在下一轮干预一次。角度可以不同。中间点为原目标 y 增加 105 mm、z 增加 25 mm，张爪移动后以俯仰 20°、偏航 −90°、滚转 −90° 返回原目标。距离误差不超过 15 mm 才闭爪。原 4B 模型负责后续动作。</p>
    <p>每个种子两次重新初始化仿真。A 实时生成，B 在干预前逐轮核验请求并复用 A 的回复，实际重新执行动作，干预后恢复实时推理。没有触发时，B 重放整条动作序列。两组没有独立重复采样模型。对照核验覆盖记录精度下的物体、关节、末端位置和夹爪历史。没有提供给策略任何模拟器内部的任务进度。</p>
    <p>预先冻结的脚本和环境指纹均已核验。启动与结束时间分别为 {escape((D/'start.time').read_text().strip())} 和 {escape((D/'end.time').read_text().strip())}。</p>
    <h3>下一步</h3>{recommendation}</section><footer>RePlan-RUA　·　20 个初始状态　·　40 次环境执行</footer></main>
    <dialog><img alt=""><div></div></dialog>"""
    first+='''<script>
    const items=[...document.querySelectorAll("details.case")];
    function mode(v){
    for(const e of items)e.hidden=!(v==="all"||v===e.dataset.type||v==="fired"&&e.dataset.fired==="1");
    document.querySelectorAll("button[data-f]").forEach(b=>b.classList.toggle("active",b.dataset.f===v));
    document.getElementById('n').textContent=items.filter(e=>!e.hidden).length+' 对';
    }
    document.querySelectorAll("button[data-f]").forEach(b=>b.onclick=()=>mode(b.dataset.f));
    document.querySelectorAll("a[href^='#s']").forEach(b=>b.onclick=()=>{mode("all");document.querySelector(b.hash).open=true;});
    let pop=document.querySelector('dialog');
    document.querySelectorAll('figure img').forEach(i=>i.onclick=()=>{pop.querySelector('img').src=i.src;pop.querySelector('div').textContent=i.alt;pop.showModal()});
    pop.onclick=()=>pop.close();mode("all");
    </script></body></html>'''
    (O/'Goal0-40.html').write_text(first)
    print(s)
if __name__=='__main__':main()
