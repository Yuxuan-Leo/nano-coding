"""One intervention only. Uses the instruction, previous tool target and feedback. No simulator oracle."""
def adjust(kind,last):
    if kind=='loop':
        return """print(robot.goto(by=(-0.025,0,0)))
print(robot.state())
robot.look('all',tile=True)"""
    x,y,z=map(float,last.target)
    if kind=='blocked':
        return f"""print(robot.goto(({x:.4f},{y+.105:.4f},{z+.025:.4f}),pitch=20,yaw=-90,roll=-90,grip='open'))
fix=robot.goto(({x:.4f},{y:.4f},{z:.4f}),pitch=20,yaw=-90,roll=-90)
print(fix)
if fix.err_mm<=15:
    print(robot.gripper('close'))
robot.look('all',tile=True)"""
    if kind=='empty':
        x-=.014
        yaw=90 if abs(float(last.target_angles[1]))<45 else 0
        clearance=.12
    else:
        yaw=0
        clearance=.225
    return f"""print(robot.goto(({x:.4f},{y:.4f},{z+clearance:.4f}),pitch=90,yaw={yaw},grip='open'))
fix=robot.goto(({x:.4f},{y:.4f},{z:.4f}),pitch=90,yaw={yaw})
print(fix)
if fix.err_mm<=15:
    grasp=robot.gripper('close')
    print(grasp)
    if grasp.holding and grasp.width_m<.070:
        print(robot.goto(by=(0,0,0.20)))
robot.look('all',tile=True)"""
def perceive(kind,task):
    # Search nouns are taken from the task text only.
    noun={'libero_goal_t2':'wine bottle','libero_goal_t0':'drawer handle',
          'libero_10_t3':'drawer' if kind=='loop' else 'black bowl','libero_10_t4':'mug',
          'libero_10_t8':'moka pot','libero_10_t9':'microwave'}[task]
    return f"""robot.look('all',tile=True)
print(robot.state())
print(robot.measure({noun!r}))"""
def instruction(kind,left,turns):
    issue={'loop':'Three identical observation programs produced no physical progress.',
           'empty':'Two gripper closes have reported empty. Check the object rather than assuming it moved.',
           'blocked':'Two approach commands stopped short or were blocked.',
           'approach':'The approach stopped short. The pending close was canceled.'}[kind]
    return (f"{issue} You have {left} control steps and {turns} replies left. "
            "Discard the remaining plan and replan the whole remaining task from the current scene. "
            "Check what has already been achieved, preserve completed subgoals and choose a different feasible route. "
            "Do not repeat an unchanged failed program. Execute the first useful action of your new plan now using Python.")
