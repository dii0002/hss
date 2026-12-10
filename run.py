"""Сайт пен Streamlit панелін бір командамен іске қосу."""
import argparse,os,socket,subprocess,sys,time,webbrowser,json
from pathlib import Path
from dotenv import load_dotenv
from urllib.request import build_opener,ProxyHandler
from processes import ProcessGroup

ROOT=Path(__file__).resolve().parent
load_dotenv(ROOT/'.env')
http=build_opener(ProxyHandler({}))

def healthy(url):
    try:
        with http.open(url+'/api/health',timeout=2) as r:return json.load(r).get('application')=='SÄN-atelier'
    except (OSError,ValueError):return False

def main():
    sys.stdout.reconfigure(encoding='utf-8')
    p=argparse.ArgumentParser();p.add_argument('--api-port',type=int,default=8018);p.add_argument('--ui-port',type=int,default=8518);p.add_argument('--no-browser',action='store_true');p.add_argument('--host',default='127.0.0.1',help='Listen address; use 0.0.0.0 for a trusted local Wi-Fi network');args=p.parse_args()
    url=f'http://127.0.0.1:{args.api_port}'
    if healthy(url):
        print('Сайт іске қосылып тұр: '+url)
        if not args.no_browser:webbrowser.open(url)
        return
    for port in (args.api_port,args.ui_port):
        with socket.socket() as probe:
            try:probe.bind(('127.0.0.1',port))
            except OSError:raise SystemExit(f'{port} порты бос емес. --api-port немесе --ui-port арқылы басқа порт таңдаңыз.')
    env=dict(os.environ,BACKEND_URL=url,PUBLIC_SITE_URL=url,PYTHONUTF8='1')
    children=[];group=ProcessGroup()
    try:
        children.append(group.start([sys.executable,'-m','uvicorn','app.main:app','--host',args.host,'--port',str(args.api_port),'--no-access-log'],cwd=ROOT,env=env))
        for _ in range(120):
            if children[0].poll() is not None:raise RuntimeError('Сервер тоқтады. Жоғарыдағы хабарламаны қараңыз.')
            if healthy(url):break
            time.sleep(.5)
        else:raise RuntimeError('Серверді іске қосу уақыты аяқталды.')
        children.append(group.start([sys.executable,'-m','streamlit','run','ui.py','--server.port',str(args.ui_port),'--server.address','127.0.0.1','--server.headless=true'],cwd=ROOT,env=env))
        print(f'SÄN сайты: {url}\nStreamlit: http://127.0.0.1:{args.ui_port}\nSwagger: {url}/docs\nТоқтату: Ctrl+C.',flush=True)
        if not args.no_browser:webbrowser.open(url)
        while all(c.poll() is None for c in children):time.sleep(1)
    except KeyboardInterrupt:pass
    finally:
        group.close()

if __name__=='__main__':main()
