"""5/20/50/100 пайдаланушы, 60/120/180/180 секунд; бөлек SQLite және процесс."""
import argparse,csv,json,os,subprocess,sys,tempfile,time,threading
from pathlib import Path
from urllib.request import build_opener,ProxyHandler
import psutil

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from processes import ProcessGroup

class LoadDirectory(tempfile.TemporaryDirectory):
    def cleanup(self):
        # Windows may retain file mappings briefly after every process has exited.
        for attempt in range(40):
            try:return super().cleanup()
            except PermissionError:
                if attempt==39:raise
                time.sleep(.25)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',default='docs/evidence/load');parser.add_argument('--quick',action='store_true');parser.add_argument('--port',type=int,default=8038);args=parser.parse_args()
    out=(ROOT/args.output).resolve();out.mkdir(parents=True,exist_ok=True)
    flags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0
    group=ProcessGroup()
    with LoadDirectory(prefix='san-load-') as temp:
        metrics_path=out/'server-resources.jsonl'
        env=dict(os.environ,SALON_DB=str(Path(temp)/'load.db'),SALON_DEMO='1',SALON_ADMIN_PASSWORD='Load-fixture-only2026!',SALON_METRICS_PATH=str(metrics_path),PYTHONUTF8='1')
        with (out/'server.log').open('w',encoding='utf-8') as log:
            server=group.start([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port',str(args.port),'--no-access-log'],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
            try:
                http=build_opener(ProxyHandler({}));base=f'http://127.0.0.1:{args.port}'
                for _ in range(120):
                    if server.poll() is not None:raise RuntimeError('Load server stopped; see server.log')
                    try:
                        if http.open(base+'/api/health',timeout=1).status==200:break
                    except OSError:time.sleep(.5)
                else:raise RuntimeError('Load server did not become ready')
                metrics=[];machine=dict(cpu_logical=psutil.cpu_count(),ram_gb=round(psutil.virtual_memory().total/2**30,2),platform=sys.platform,python=sys.version,measurement='CPU and RSS sampled inside the Uvicorn process once per second')
                for users,seconds in [(5,60),(20,120),(50,180),(100,180)]:
                    duration=8 if args.quick else seconds;prefix=out/f'users-{users}';started=time.monotonic();wall_start=time.time()
                    with (out/f'users-{users}.log').open('w',encoding='utf-8') as runlog:
                        result=subprocess.run([sys.executable,'-m','locust','-f','load/locustfile.py','--headless','--host',base,'-u',str(users),'-r',str(max(5,users//5)),'-t',f'{duration}s','--csv',str(prefix),'--csv-full-history','--html',str(prefix)+'.html','--only-summary','--exit-code-on-error','1'],cwd=ROOT,env=env,stdout=runlog,stderr=subprocess.STDOUT,creationflags=flags)
                    elapsed=time.monotonic()-started
                    samples=[json.loads(line) for line in metrics_path.read_text(encoding='utf-8').splitlines() if line.strip()]
                    samples=[x for x in samples if x['time']>=wall_start]
                    with Path(str(prefix)+'_stats.csv').open(encoding='utf-8-sig') as f:
                        rows=list(csv.DictReader(f));total=next(x for x in rows if x['Name']=='Aggregated')
                    record=dict(users=users,planned_seconds=duration,elapsed_seconds=round(elapsed,2),returncode=result.returncode,stats=total,cpu_mean=sum(x['cpu_process_percent'] for x in samples)/len(samples) if samples else 0,cpu_max=max((x['cpu_process_percent'] for x in samples),default=0),ram_max_mb=max((x['rss_mb'] for x in samples),default=0))
                    metrics.append(record);(out/f'resources-{users}.json').write_text(json.dumps(samples,indent=2),encoding='utf-8')
                    (out/'summary.json').write_text(json.dumps({'environment':machine,'quick':args.quick,'scenarios':metrics},ensure_ascii=False,indent=2),encoding='utf-8')
                    print(f"DONE users={users} duration={duration}s requests={total['Request Count']} failures={total['Failure Count']}",flush=True)
            finally:
                group.close()

if __name__=='__main__':main()
