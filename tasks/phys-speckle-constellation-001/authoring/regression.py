"""Binary verifier regression checks, including finite decimal boundaries."""
import json
import sys
from decimal import Decimal
from pathlib import Path
import subprocess
import tempfile

test=Path(__file__).resolve().parents[1]/'tests'
gt=json.loads((test/'gt.json').read_text())['centers']
def pack(c):
    return json.dumps({'centers':c})
def at(delta):
    return pack([['REPLACE',gt[0][1]]]+gt[1:]).replace('"REPLACE"',str(Decimal(str(gt[0][0]))+Decimal(delta)))
right=pack(gt)
cases={'exact':right,'reverse':pack(gt[::-1]),'boundary':at('8'),'outside':at('8.000000001'),
       'wrong':at('14'),'missing_point':pack(gt[:-1]),'extra_point':pack(gt+[gt[0]]),
       'duplicate':pack(gt[1:]+gt[1:2]),'empty':'','absent':None,'invalid':'{',
       'duplicate_key':'{"centers":[],'+right[1:],'extra_field':right[:-1]+',"y":1}',
       'too_big':right+' '*8192,'bad_pair':pack([[15]]+gt[1:]),
       'bool':pack([[True,0]]+gt[1:]),'nan':pack([[float('nan'),3]]+gt[1:]),
       'inf':pack([[1,float('inf')]]+gt[1:]),'out_of_grid':pack([[512,20]]+gt[1:]),
       'no_image':pack([[155.5+10*i]*2 for i in range(17)])}
out={}
with tempfile.TemporaryDirectory() as d:
    pred,result,reward=[Path(d)/p for p in ['answer.json','report.json','reward.txt']]
    for k,v in cases.items():
        pred.unlink(missing_ok=True)
        if v is not None:
            pred.write_text(v)
        subprocess.run([sys.executable,str(test/'evaluate.py'),'--pred',str(pred),'--report',str(result),'--reward',str(reward),'--gt',str(test/'gt.json')],stdout=subprocess.DEVNULL,check=True)
        out[k]=int(reward.read_text())
        assert out[k]==json.loads(result.read_text())['reward']==int(k in ('exact','reverse','boundary')),k
print(json.dumps(out,indent=2))
