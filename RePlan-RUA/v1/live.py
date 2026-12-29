"""Two simulated episodes per seed. Exact reply replay until a single eligible intervention."""
from dataclasses import asdict
import os
from gate import *
from rua_harness.runtime import episode
from rua_harness.runtime.llm import Reply
from rua_harness.benches import run
def scripted(code):
    return Reply(text='',calls=[dict(id='pilot_action',type='function',function=dict(name='python',arguments=json.dumps(dict(code=code))))],finish_reason='tool_calls',usage={})
class Trial(episode.Episode):
    def _loop(self):
        arm=os.environ['ARM']
        assert arm in ('A','B')
        source=read(Path(os.environ['SOURCE'])/'prefix.json') if arm=='B' else None
        prefix=[];moves=[];requests=[]
        state=dict(arm=arm,moves=moves,requests=requests,first=None,decision=None)
        ask,dispatch=self.gateway.ask,self.kernel.dispatch
        def call(name,args,kwargs):
            r=dispatch(name,args,kwargs)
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
            if state['decision'] is None:
                if source is not None:assert key==source[t]['request_id'],('prefix mismatch',t)
                if state['first'] is not None:
                    b=moves[state['first']]
                    code=repair(b)
                    state['decision']=dict(step=self.session.step,cell=self.cells,turn=t,request=key,code=code,
                       physics=hashlib.sha256(Path(os.environ['OBSERVE_LOG']).read_bytes()).hexdigest())
                    use=arm=='B'
                elif arm=='B':mode='replay'
            if use:
                mode='repair';reply=scripted(code)
            elif mode=='replay':reply=Reply(**source[t]['reply'])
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
