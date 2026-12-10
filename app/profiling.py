"""Тек жүктеме сынағында қосылады; HTTP арқылы ресурстар жарияланбайды."""
import os,json,time,threading

def start_metrics():
    path=os.getenv('SALON_METRICS_PATH')
    if not path:return lambda:None
    import psutil
    stop=threading.Event()
    def monitor():
        process=psutil.Process(os.getpid());process.cpu_percent(None)
        with open(path,'w',encoding='utf-8') as output:
            while not stop.wait(1):
                row={'time':time.time(),'cpu_process_percent':process.cpu_percent(None),'rss_mb':process.memory_info().rss/2**20}
                output.write(json.dumps(row)+'\n');output.flush()
    thread=threading.Thread(target=monitor,daemon=True);thread.start()
    def finish():stop.set();thread.join(timeout=3)
    return finish
