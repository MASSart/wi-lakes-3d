"""Usage: setv.py lid page 'comp=val,comp=val' ['x,y,val;...' pins from last zoom] ['x,y,val;...' spots from last zoom]"""
import sys,json
lid,p=sys.argv[1],sys.argv[2]; fn=f'/home/claude/work/cfg/{lid}.json'; c=json.load(open(fn))
if sys.argv[3]:
    d=c.setdefault('lines',{}).setdefault(p,{})
    for kv in sys.argv[3].split(','):
        k,v=kv.split('='); d[k.strip()]=float(v)
z=json.load(open('/home/claude/work/img/z.json'))
def conv(s): 
    x,y,v=[float(a) for a in s.split(',')]; return [int(z['ox']+x/z['k']),int(z['oy']+y/z['k']),v]
if len(sys.argv)>4 and sys.argv[4]: c.setdefault('gpins',{}).setdefault(p,[]).extend(conv(s) for s in sys.argv[4].split(';'))
if len(sys.argv)>5 and sys.argv[5]: c.setdefault('gspots',{}).setdefault(p,[]).extend(conv(s) for s in sys.argv[5].split(';'))
json.dump(c,open(fn,'w'),indent=1)
