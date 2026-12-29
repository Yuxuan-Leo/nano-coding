"""CPU tests. The robot and model responses are fixtures, never benchmark results."""
import os
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
import numpy as np
from replan_hook import attach
from utility import fit, predict, paired, deltas, FEATURES, read


class UtilityTest(unittest.TestCase):
    def test_signs(self):
        a = dict(step=90, turns=3, success=False)
        b = dict(step=80, turns=4, success=True)
        self.assertEqual(deltas(a,b), [1,1,-10])
        self.assertEqual(deltas(b,a), [-1,-1,10])

    def test_cost(self):
        x = [0]*len(FEATURES)
        model = fit([dict(x=x, delta=d) for d in ([1,1,10],[0,1,10])])
        self.assertAlmostEqual(predict(model, x, .02)[0], .48)
        self.assertLess(predict(model, x, .6)[0], 0)


try:
    from rua_harness.kernel.host import Kernel
    from rua_harness.benches.results import Grip
    from rua_harness.runtime.llm import Reply
except ModuleNotFoundError:
    Kernel = None


class FixtureKernel:
    """CPU unit test for hard-coded fixtures only. No worker bootstrap or external model."""
    def __init__(self, workspace, dispatch, python, proxy):
        from rua_harness.kernel.worker import Worker
        from rua_harness.kernel.host import CallFailed
        from rua_harness.robot.proxy import RobotError
        from rua_harness.benches.libero.proxy import Robot
        self.dispatch = dispatch
        self.worker = Worker(None, workspace, 10, proxy=proxy)
        def rpc(name, args, kwargs):
            try:
                return self.dispatch(name,args,kwargs)
            except CallFailed as err:
                raise RobotError(err.text) from None
        self.worker.ns["robot"] = Robot(rpc)

    def run(self, code):
        import signal
        prev = [signal.getsignal(sig) for sig in (signal.SIGINT, signal.SIGPROF)]
        try:
            _, err, _ = self.worker.run_cell(code)
            return NS(error=err, output="")
        finally:
            for sig, handler in zip((signal.SIGINT, signal.SIGPROF), prev):
                signal.signal(sig, handler)

    def start(self):
        pass

    def close(self):
        pass


@unittest.skipIf(Kernel is None, "Set PYTHONPATH to Fast-RUA/harness/src and install httpx")
class HookTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def run_case(self, mode, holding=False, seed=1, separate=False, model=None):
        root = self.root / mode
        root.mkdir()
        def write(name, data):
            (root/name).write_text(json.dumps(data))
        sent, queries = [], []
        def fake_dispatch(name, args, kwargs):
            sent.append(name)
            if name == "gripper":
                return Grip(0., .015 if holding else .001, holding, 0., steps_left=100)
            return "fixture"
        def fake_ask(*args, **kwargs):
            queries.append(True)
            return Reply(text="fixture", calls=[], finish_reason="stop", usage={})
        backend = Kernel if os.getenv("USE_REAL_KERNEL") == "1" else FixtureKernel
        k = backend(root/"workspace", fake_dispatch, python=os.getenv("WORKER_PYTHON"),
                   proxy="rua_harness.benches.libero.proxy")
        self.addCleanup(k.close)
        try:
            k.start()
        except Exception:
            print((root/"worker.err").read_text())
            raise
        ep = NS(kernel=k, turns=0, cells=0, gateway=NS(ask=fake_ask),
                rec=NS(write_json=write), s=NS(model="fixture", max_turns=40,
                script="", api="openai", responses=False), session=NS(bench="libero",
                task="fixture", seed=seed, over=False, step_limit=220, step=120,
                host=NS(proprio={"tcp":np.eye(4)})))
        def answer(code):
            ep.cells += 1
            result = k.run(code)
            return result.error or result.output
        ep._answer_inner = answer
        def loop():
            ep.gateway.ask([], [])
            ep.turns += 1
            close = 'g = robot.gripper("close")'
            move = 'robot.goto(by=(0.,0.,.08))'
            if separate:
                ep._answer_inner(close)
                ep.text = ep._answer_inner(move)
            else:
                ep.text = ep._answer_inner(close+"\n"+move)
            ep._answer_inner('robot.gripper("open")')
            ep.gateway.ask([], [])
            ep.turns += 1
            ep._answer_inner('robot.state()')
        ep._loop = loop
        attach(ep, mode, self.root/"record", model)
        ep._loop()
        k.close()
        return sent, queries, ep.text

    def test_pair_and_resume(self):
        sent, queries, _ = self.run_case("record")
        self.assertEqual(sent, ["gripper","goto","gripper","state"])
        self.assertEqual(len(queries), 2)
        sent, queries, text = self.run_case("branch")
        self.assertEqual(sent, ["gripper","state"])
        self.assertIn("Plan paused", text)
        self.assertEqual(len(queries), 1)
        for key, success in (("record",False),("branch",True)):
            (self.root/key/"result.json").write_text(json.dumps(
                dict(success=success, turns=4, step=160, errors=[], end="episode_over")))
        self.assertEqual(paired(self.root/"record", self.root/"branch")["delta"], [1,0,0])

    def test_repeat(self):
        sent, queries, _ = self.run_case("record")
        sent2, queries2, _ = self.run_case("repeat")
        self.assertEqual(sent2, sent)
        self.assertEqual(len(queries2), len(queries)-1)
        self.assertFalse(read(self.root/"repeat"/"decision.json")["pause"])

    def test_wrong_state(self):
        self.run_case("record")
        with self.assertRaisesRegex(ValueError, "diverged"):
            self.run_case("branch", seed=2)

    def test_no_cross_cell_trigger(self):
        self.assertIn("goto", self.run_case("always", separate=True)[0])
        self.assertFalse((self.root/"always"/"decision.json").exists())

    def test_rules(self):
        self.assertIn("goto", self.run_case("empty", holding=True)[0])
        self.assertNotIn("goto", self.run_case("always", holding=True)[0])

    def test_learned(self):
        x = [0]*len(FEATURES)
        m = fit([dict(x=x, delta=[1,1,10])]*2)
        self.assertNotIn("goto", self.run_case("learned", model=m)[0])


if __name__ == "__main__":
    unittest.main()
