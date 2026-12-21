import sys,json,subprocess
for arg in sys.argv[1:]:
    lid,vals,year=arg.split(':'); vals=[float(v) for v in vals.split(',')]
    fn=f'/home/claude/work/cfg/{lid}.json'; c=json.load(open(fn))
    c.update(split=True,minlen=50,values=[0]+vals,year=int(year),nt=1); c.pop('lines',None); c.pop('spots',None); json.dump(c,open(fn,'w'),indent=1)
    for cmd in (['pipe/run2.py','tiles',lid],['pipe/autorank.py',lid,','.join(str(v) for v in vals)],['pipe/run2.py','make',lid]):
        r=subprocess.run(['python3']+cmd,capture_output=True,text=True,cwd='/home/claude/work')
        o=[x for x in (r.stdout+r.stderr).splitlines() if 'pin off' not in x and 'Warn' not in x]; print(lid,o[-1] if o else '')
