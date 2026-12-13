from application.backend.main import engine,Profile
import json
for p,result in json.load(open("tests/expected.json",encoding="utf8")):
    assert json.loads(json.dumps(engine.rank(Profile(**p))))==result,p
print("All six market and remote views match the original engine.")
