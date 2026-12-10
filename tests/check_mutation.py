"""Жеке көшірмеде баға валидациясын бұзып, регрессиялық тесттің ұстайтынын дәлелдеу."""
from pathlib import Path
import tempfile,shutil,subprocess,sys,os,json

ROOT=Path(__file__).resolve().parents[1]

def main():
    with tempfile.TemporaryDirectory(prefix='san-mutant-') as folder:
        target=Path(folder)
        for name in ('app','tests','data'):
            shutil.copytree(ROOT/name,target/name,ignore=shutil.ignore_patterns('__pycache__','*.db','*.key','*.log','owner.json','first-run.txt'))
        shutil.copy2(ROOT/'pytest.ini',target/'pytest.ini')
        path=target/'app/schemas.py';source=path.read_text(encoding='utf-8')
        before='basePrice: Decimal=Field(ge=0,le=1000000';after='basePrice: Decimal=Field(ge=-100,le=1000000'
        if before not in source:raise RuntimeError('Mutation point not found')
        path.write_text(source.replace(before,after,1),encoding='utf-8')
        env=dict(os.environ,SALON_DB=str(target/'mutation.db'),PYTHONUTF8='1')
        result=subprocess.run([sys.executable,'-m','pytest','-q','tests/test_system.py','-k','invalid_service_validation'],cwd=target,env=env,capture_output=True,text=True)
        if result.returncode!=1 or '1 failed' not in result.stdout:raise RuntimeError('Mutation was not detected: '+result.stdout[-1000:])
        print(json.dumps({'mutation':'ServiceInput price minimum 0 → -100','exit_code':result.returncode,'detected':True,'original_source_unchanged':True,'result':result.stdout.split('short test summary info')[-1][-600:]},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
