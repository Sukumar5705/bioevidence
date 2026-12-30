import subprocess,sys,json,os,time
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import URLError
os.chdir(Path(__file__).resolve().parent)
def run(*args):
    subprocess.run(["docker","compose",*args],check=True)
def request(path,payload=None):
    body=json.dumps(payload).encode() if payload else None
    req=Request("http://127.0.0.1:8000"+path,data=body,headers={"Content-Type":"application/json"})
    with urlopen(req,timeout=600 if body else 5) as resp:return json.load(resp)
run("config","--quiet")
run("build","api")
print("Image build and fast tests passed")
if "--build-only" in sys.argv:sys.exit(0)
if not Path("runtime/artifact_manifest.json").is_file():raise SystemExit("Extract the matching runtime/ folder alongside compose.yaml")
run("run","--rm","--no-deps","-e","BIO_RUN_LIVE=1","api","python","-m","pytest","-p","no:cacheprovider","-q","test_live.py")
try:
    run("up","-d","--no-build","api")
    for _ in range(180):
        try:
            if request("/ready")["status"]=="ready":break
        except (URLError,TimeoutError,ConnectionError):pass
        time.sleep(5)
    else:raise RuntimeError("Readiness timed out")
    info=request("/api/v1/capabilities")
    assert info["device"]=="cpu" and info["corpus_documents"]==5183
    q="Physical activity has been studied in relation to cardiovascular outcomes."
    answer=request("/api/v1/verify",{"claim":q})
    assert answer["claim"]==q and answer["verdict"] in ("SUPPORT","CONTRADICT","NOINFO") and len(answer["documents"])==3
    print("CPU Docker verification passed",answer["verdict"],answer["latency_ms"])
except Exception:
    run("logs","--tail","60","api")
    raise
finally:run("down")
