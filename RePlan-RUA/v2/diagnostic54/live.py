"""V1 in every arm. Reuse prior replies only while the observable history is identical."""
from dataclasses import asdict
import os,rank
from gate import *
from rua_harness.runtime import episode
from rua_harness.runtime.llm import Reply
from rua_harness.benches import run
def scripted(code):
    return Reply(text='',calls=[dict(id='pilot_action',type='function',function=dict(name='python',arguments=json.dumps(dict(code=code))))],finish_reason='tool_calls',usage={})
class Trial(episode.Episode):
    def _loop(self):
        arm=os.environ['ARM']
        assert arm in ('A','B','C')
        model=rank.load()
        source=read(Path(os.environ['SOURCE'])/'prefix.json') if arm!='A' else None
        prefix=[];moves=[];requests=[]
        state=dict(arm=arm,moves=moves,requests=requests,first=None,decision=None,events=[],changed=None)
        ask,dispatch=self.gateway.ask,self.kernel.dispatch
        def call(name,args,kwargs):
            r=dispatch(name,args,kwargs)
            if (name=='find' and self.session.step==0 and len(r) and
                all(m.cam=='agentview' and m.label=='drawer handle' for m in r)):
                d=rank.encode(r)
                learned,loss=rank.predict(d,model)
                geom=rank.geometry(d)
                identity=list(range(len(d)))
                order={'A':rank.top3(d),'B':learned,'C':geom}[arm] or identity
                ev=dict(turn=self.turns,step=self.session.step,raw=d,ids=[int(m.id) for m in r],
                        learned=learned,geometry=geom,order=order,loss=loss)
                state['events'].append(ev)
                if order!=rank.top3(d):
                    if state['changed'] is None: state['changed']=self.turns
                if order!=identity:
                    r=type(r)([r[i] for i in order])
            if name=='goto' and not kwargs.get('dry_run') and not r.dry_run:
                move=dict(turn=self.turns,cell=self.cells,step=self.session.step,target=list(map(float,r.target)),
                    at=list(map(float,r.at)),blocked=bool(r.blocked and r.moved),moved=bool(r.moved),
                    err_mm=float(r.err_mm),ok=bool(r.ok),line=str(r).splitlines()[0])
                moves.append(move)
                if state['first'] is None and len(moves)>1 and match(moves[-2],move):
                    state['first']=len(moves)-1
            return r
        def query(messages,tools,**kw):
            t=self.turns
            key=digest([messages,tools])
            mode='live'
            use=False
            replay=source is not None and state['changed'] is None
            if replay: assert key==source[t]['request_id'],('prefix mismatch',t)
            if state['decision'] is None and state['first'] is not None:
                b=moves[state['first']]
                code=repair(b)
                state['decision']=dict(step=self.session.step,cell=self.cells,turn=t,request=key,code=code)
                mode='repair';reply=scripted(code)
            elif replay:
                mode='replay';reply=Reply(**source[t]['reply'])
            else:reply=ask(messages,tools,**kw)
            requests.append(dict(turn=t+1,digest=key,mode=mode))
            if arm=='A':prefix.append(dict(request_id=key,reply=asdict(reply)))
            return reply
        self.kernel.dispatch=call
        self.gateway.ask=query
        super()._loop()
        self.rec.write_json('trial.json',state)
        if arm=='A':self.rec.write_json('prefix.json',prefix)
if __name__=='__main__':
    episode.Episode=Trial
    raise SystemExit(run.main())
