"""Fast-RUA LIBERO research hook. Attach only to a simulated episode, before run()."""
from __future__ import annotations
import hashlib
import json
import os
from dataclasses import asdict
from pathlib import Path
import numpy as np
from utility import features, predict, read


def digest(obj):
    b = json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(b).hexdigest()


def attach(ep, mode="record", source=None, model=None, threshold=0., call_cost=.02, step_cost=0.):
    if ep.session.bench != "libero":
        raise ValueError("LIBERO simulation only")
    if mode not in {"record", "branch", "repeat", "always", "empty", "learned"}:
        raise ValueError(mode)
    if ep.s.script or ep.s.api != "openai" or ep.s.responses:
        raise ValueError("Use the standard OpenAI-compatible chat gateway")
    if mode == "learned" and model is None:
        raise ValueError("Supply a trained model")
    old_loop = ep._loop

    def loop():
        controller = Controller(ep, mode, source, model, threshold, call_cost, step_cost)
        ep.kernel.dispatch = controller.dispatch
        ep._answer_inner = controller.answer
        ep.gateway.ask = controller.ask
        old_loop()
    ep._loop = loop


def attach_from_env(ep):
    mode = os.getenv("REPLAN_MODE", "off")
    if mode != "off":
        attach(ep, mode, os.getenv("REPLAN_SOURCE"),
               read(os.environ["REPLAN_MODEL"]) if mode == "learned" else None,
               float(os.getenv("REPLAN_TAU", "0")), float(os.getenv("REPLAN_CALL_COST", ".02")),
               float(os.getenv("REPLAN_STEP_COST", "0")))


class Controller:
    def __init__(self, ep, mode, source, model, threshold, call_cost, step_cost):
        self.ep, self.mode, self.model = ep, mode, model
        self.threshold, self.costs = threshold, (call_cost, step_cost)
        self.run_call, self.run_answer, self.query = ep.kernel.dispatch, ep._answer_inner, ep.gateway.ask
        self.prev_move = self.grip = self.paused_turn = None
        self.done = False
        self.prefix = []
        self.error = None
        self.expected = None
        if mode in {"branch", "repeat"}:
            self.expected = read(Path(source)/"decision.json")
            state = self.expected["point"]
            if (state["task"], state["seed"], state["model"]) != (
                    ep.session.task, ep.session.seed, ep.s.model):
                raise ValueError("Task, seed or model diverged")
            self.prefix = read(Path(source)/"prefix.json")
            if self.expected["mode"] != "record" or digest(self.prefix) != self.expected["prefix_id"]:
                raise ValueError("Invalid prefix")

    def ask(self, messages, tools, **kwargs):
        if self.done or self.mode not in {"branch", "record", "repeat"}:
            return self.query(messages, tools, **kwargs)
        request_id = digest([messages, tools])
        if self.mode in {"branch", "repeat"}:
            from rua_harness.runtime.llm import Reply
            i = self.ep.turns
            if i >= len(self.prefix) or request_id != self.prefix[i]["request_id"]:
                raise ValueError("Replay did not match the recorded conversation")
            return Reply(**self.prefix[i]["reply"])
        reply = self.query(messages, tools, **kwargs)
        self.prefix.append({"request_id": request_id, "reply": asdict(reply)})
        return reply

    def answer(self, call):
        if self.paused_turn == self.ep.turns:
            return "Skipped: the previous plan was interrupted. Replan next turn."
        self.grip = None  # require both calls to be inside the same Python cell
        text = self.run_answer(call)
        if self.error:
            raise ValueError(self.error)
        if self.paused_turn == self.ep.turns:
            text += "\n" + self.reason
        return text

    def dispatch(self, name, args, kwargs):
        from rua_harness.kernel.host import CallFailed
        if self.paused_turn == self.ep.turns:
            raise CallFailed("RobotError", self.reason)
        g, self.grip = self.grip, None
        if (not self.done and not self.ep.session.over and g is not None
                and name == "goto" and not kwargs.get("dry_run") and kwargs.get("grip") is None
                and self.ep.turns < self.ep.s.max_turns):
            try:
                self.decide(g, args, kwargs)
            except Exception as exc:
                self.error = str(exc) or type(exc).__name__
                self.paused_turn = self.ep.turns
                self.reason = "Replay or predictor failed. Discard this episode."
            if self.paused_turn == self.ep.turns:
                raise CallFailed("RobotError", self.reason)
        result = self.run_call(name, args, kwargs)
        if name == "goto" and not kwargs.get("dry_run"):
            self.prev_move = result
        if name == "gripper" and result.goal <= .05:
            self.grip = result
        return result

    def decide(self, g, args, kwargs):
        e = self.ep
        x = features(g, self.prev_move, args, kwargs, e.s.max_turns-e.turns)
        proprio = e.session.host.proprio
        point = dict(task=e.session.task, seed=e.session.seed, model=e.s.model,
                     step=e.session.step, limit=e.session.step_limit, turn=e.turns,
                     cell=e.cells, tcp=np.round(proprio["tcp"], 5).tolist(),
                     joints=np.round(proprio.get("joints", []), 5).tolist(),
                     pending=repr((args, kwargs)), x=x)
        if self.expected and point != self.expected["point"]:
            raise ValueError("Branch state or pending command diverged")
        delta = score = None
        pause = self.mode in {"branch", "always"} or (self.mode == "empty" and x[0]==0 and x[1]==0)
        if self.mode == "learned":
            score, delta = predict(self.model, x, *self.costs)
            pause = score > self.threshold
        if self.mode == "record":
            e.rec.write_json("prefix.json", self.prefix)
        e.rec.write_json("decision.json", dict(point=point, prefix_id=digest(self.prefix),
                         mode=self.mode, pause=bool(pause), prediction=delta, score=score,
                         threshold=self.threshold, costs=self.costs))
        self.done = True
        if pause:
            self.paused_turn = e.turns
            self.reason = (f"Plan paused BEFORE goto. Last close completed: holding={g.holding}, "
                           f"gap={g.width_m:.4f} m. The remaining robot calls were blocked. "
                           "Check the current state and issue a new plan.")
