import threading,uvicorn,runpy,time
from application.backend.main import app
server=uvicorn.Server(uvicorn.Config(app,port=8771,access_log=False))
worker=threading.Thread(target=server.run,daemon=True)
worker.start()
for _ in range(100):
    if server.started:break
    time.sleep(.1)
if not server.started:raise RuntimeError('Server failed')
try: runpy.run_path('tests/e2e/browser.py')
finally:
    server.should_exit=True
    worker.join(5)
