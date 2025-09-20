import json
from steward.schemas import Plan

def test_plan_roundtrip():
    js = {"issues":[{"title":"A","body":"B","labels":["x"],"priority":"P2","paths":["a.py"],"severity":"medium","assignee":None,"meta":{}}]}
    p = Plan.from_json(js)
    assert p.issues[0].title == "A"
    assert p.to_json()["issues"][0]["title"] == "A"
