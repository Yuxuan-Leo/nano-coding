from gate import *
from types import SimpleNamespace
class Arm:
    def __init__(self,err):self.err=err; self.log=[]
    def goto(self,*a,**k):self.log.append((a,k));return SimpleNamespace(err_mm=self.err)
    def gripper(self,cmd):self.log.append(cmd)
    def look(self,*a,**k):self.log.append('look')
def test():
    m=dict(blocked=True,target=[.689,-.142,.107])
    other=dict(m,target=[.689,-.142,.108])
    near=dict(m,target=[.6891,-.142,.107])
    short=dict(m,blocked=False)
    assert first([m,m,m])==1 and first([short,short]) is None
    assert first([m,short,m]) is None and first([m,near])==1 and first([m,other]) is None
    assert first([m,other,other])==2
    for err in (6,15,15.1,47):
        a=Arm(err)
        exec(repair(m),dict(robot=a,print=lambda *args:None))
        assert a.log[0]==(((.689,-.037,.132),),dict(pitch=20,yaw=-90,roll=-90,grip='open'))
        assert a.log[1][0]==((.689,-.142,.107),)
        assert ('close' in a.log)==(err<=15) and a.log[-1]=='look'
    print('PASS target, sequence, one-shot, waypoint, closing threshold')
if __name__=='__main__':test()
