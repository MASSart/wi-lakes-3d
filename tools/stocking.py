"""Pull DNR fish stocking records for every lake in the app -> repo stocking.json"""
import json,subprocess,time,os
R='/home/claude/wi-lakes-3d'
subprocess.run(["curl","-s","-c","/tmp/ck.txt","--max-time","60","-o","/dev/null","https://apps.dnr.wi.gov/fisheriesmanagement/Public/Summary"])
out={'checked':time.strftime('%Y-%m-%d'),'source':'Wisconsin DNR Fish Stocking Summary (apps.dnr.wi.gov/fisheriesmanagement/Public/Summary)','lakes':{}}
for l in [l for l in json.load(open(f'{R}/lakes.json')) if l['ready']]:
    w=json.load(open(f"{R}/{l['id']}.json"))['wbic']
    r=subprocess.run(["curl","-s","-b","/tmp/ck.txt","--max-time","90","-X","POST","https://apps.dnr.wi.gov/fisheriesmanagement/Public/Summary/LoadResults",
      "--data",f"draw=1&start=0&length=500&STOCKED_WB_WBIC={w}&STOCKING_YEAR=&SPECIES_NAME=&COUNTY_CODE=&STOCKED_WB_NAME=&LOCAL_WB_NAME="],capture_output=True,text=True)
    try: d=json.loads(r.stdout)['data']
    except Exception: print('fail',l['id']); continue
    recs=sorted([[x['STOCKING_YEAR'],x['SPECIES_NAME'].title(),(x['AGE_CLASS'] or '').title(),x['SUM_FISH_STOCKED_NUMBER'],x['AVERAGE_FISH_LENGTH_INCHES'],x['SOURCE_TYPE']] for x in d],key=lambda x:(-x[0],x[1]))
    out['lakes'][l['id']]=recs; print(l['id'],len(recs),recs[:2]); time.sleep(.3)
json.dump(out,open(f'{R}/stocking.json','w'),separators=(',',':'))
