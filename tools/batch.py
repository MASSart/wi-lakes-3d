import sys,json,subprocess,os
sys.path.insert(0,'/home/claude/work/pipe'); import build as B, run
for lid in sys.argv[1:]:
    fn=f'/home/claude/work/cfg/{lid}.json'; c=run.prep(lid); g=B.scan(c['wbic'],0); m=max(g.shape)
    mx=c['maxD']; vals=[v for v in range(5,int(mx)+1,5)] or [3]
    c.update(bold=max(3,int(m/530)),bendR=m/40,nt=1,minlen=max(60,int(m/58)),inkthr=40,values=[0]+vals,autovals=vals); c.pop('lines',None); c.pop('spots',None)
    json.dump(c,open(fn,'w'),indent=1)
    for cmd in (['pipe/bend.py',lid],['pipe/run2.py','tiles',lid],['pipe/autorank.py',lid,','.join(map(str,vals))],['pipe/run2.py','make',lid]):
        r=subprocess.run(['python3']+cmd,capture_output=True,text=True,cwd='/home/claude/work')
        out=[x for x in (r.stdout+r.stderr).splitlines() if 'pin off' not in x and 'Warn' not in x]
        print(lid,cmd[0].split('/')[-1],out[-1] if out else '')
