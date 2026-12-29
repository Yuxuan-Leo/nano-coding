"""Synthetic records for auditing aggregation, never saved under runs/."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from phase1 import cases,save,summarize,digest,check

class StudyTest(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)

    def make(self,k,mode='record',success=True,eligible=True,step=50):
        t,s=cases()[k]
        folder=self.root/mode/f'{t}-s{s}'
        rec=folder/'try-1'/'rec'
        save(folder/'active.json',dict(path='try-1/rec'))
        save(rec/'result.json',dict(task=t,seed=s,success=success,turns=4,step=step,errors=[],end='episode_over'))
        if eligible:
            save(rec/'prefix.json',[])
            save(rec/'decision.json',dict(mode=mode,pause=mode=='branch',prefix_id=digest([]),
                 point=dict(task=t,seed=s,turn=2,step=21,cell=2,x=[0]*10)))
        return rec

    def test_fifty(self):
        self.assertEqual(len(set(cases())),50)
        for k in range(50):
            self.make(k,success=k>=2,eligible=k<4)
        for k in range(3):
            self.make(k,'branch',success=k<2,step=60)
        self.assertIsNone(summarize(self.root)['full_gain_pp'])
        self.make(3,'branch',step=60)
        self.make(0,'repeat',True)
        r=summarize(self.root)
        self.assertEqual((r['rescues'],r['harms'],r['AA_flips']),(2,1,1))
        self.assertEqual((r['full_gain_pp'],r['ceiling_pp'],r['full_forced_rate']),(2,4,0.98))
        self.assertEqual(r['mean_paired_delta_steps'],10)

    def test_empty(self):
        r=summarize(self.root)
        self.assertIsNone(r['full_gain_pp'])
        self.assertEqual(len(r['missing_A']),50)
        self.assertIsNone(r['A_success_rate'])

    def test_mismatch(self):
        a=self.make(0)
        b=self.make(1,'branch')
        with self.assertRaises(ValueError):
            check(b,*cases()[1],'branch',a)
        save(a/'prefix.json',['corrupt'])
        with self.assertRaises(ValueError):
            check(a,*cases()[0],'record')

    def test_censored(self):
        b=self.make(0,step=None)
        with self.assertRaises(ValueError):
            check(b,*cases()[0],'record')

if __name__=='__main__':
    unittest.main()
