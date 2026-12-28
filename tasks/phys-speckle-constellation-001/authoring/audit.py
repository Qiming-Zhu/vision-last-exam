"""Optical controls, algorithm stability and display-ground-truth verification."""
from pathlib import Path
import sys, json
import numpy as np
import cv2
from scipy.spatial.distance import cdist,pdist
from scipy.optimize import linear_sum_assignment
from build import read, target, video_values
from independent import blind, peaks

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'solution'))
from reference import load,recover


def measure(centers,gt):
    mat=cdist(centers,gt)
    a,b=linear_sum_assignment(mat)
    distances=mat[a,b]
    return {'matched':int((distances<=8).sum()),'mean':float(distances.mean()),'max':float(distances.max()),
            'min_separation':float(pdist(centers).min())}


def audit(archive):
    video=load(root/'environment/assets/input.mp4')
    estimate,heat,power,velocity=recover(video)
    other=peaks(blind(video))
    raw,patterns=read(archive)
    assert np.array_equal(video,video_values(raw))
    gt=np.array(target(patterns)['centers'])
    assert np.array_equal(gt,json.loads((root/'tests/gt.json').read_text())['centers'])
    sizes=[];positions=[]
    fixed=np.min(patterns,axis=0)
    for a in patterns:
        mask=a>fixed
        sizes.append(int(mask.sum()))
        positions.append(np.mean(np.argwhere(mask),axis=0)[::-1].tolist())
    nonoverlap=np.where(np.asarray(sizes)==max(sizes))[0]
    dif=np.array(positions)[nonoverlap]-(155.5+10*nonoverlap[:,None])
    assert np.linalg.norm(dif,axis=1).max()<.05
    cutoffs={}
    for th in (0,31,80,127,175,223):
        lab=cv2.connectedComponentsWithStats((fixed>th).astype(np.uint8))
        assert lab[0]==18
        cutoffs[th]=measure(lab[3][1:],gt)['max']
    result={'reference':measure(estimate,gt),'second_method':measure(other,gt),
            'prediction':estimate.tolist(),'second_prediction':other.tolist(),
            'agreement':measure(estimate,other),'measured_sensor_step':velocity.tolist(),
            'weakest_to_next_peak_ratio':float(power[16]/power[17]),
            'gt_min_separation':float(pdist(gt).min()),'cutoff_sensitivity':cutoffs,
            'nonoverlap_frames':len(nonoverlap),'star_max_offset_when_clear':float(np.linalg.norm(dif,axis=1).max()),
            'star_visible_area':sizes,'clipped_high_samples':int((raw>=1328).sum()),
            'sensor_samples':int(raw.size),'bandpass':{},'controls':{}}
    for a,b in [(.8,15),(1,9),(1,12),(1.2,8),(1.2,24),(1.4,15),(1.5,20),(1.6,10),(1.6,15),(2,15)]:
        est,_,v,_=recover(video,a,b)
        result['bandpass'][str([a,b])]={**measure(est,gt),'peak_ratio':float(v[16]/v[17])}
    for name,f,k in [('reversed',video[::-1],{}),('even_terms_only',video,{'exclude':tuple(range(1,27,2))}),
                     ('odd_terms_only',video,{'exclude':tuple(range(0,27,2))}),
                     ('shuffled',video[np.random.default_rng(23).permutation(27)],{})]:
        est,*_=recover(f,**k)
        result['controls'][name]=measure(est,gt)
    result["camera_windows"]={}
    for span in (450,550,700,800,850):
        for side,window in (("top",np.s_[:,:span,:]),("bottom",np.s_[:,-span:,:]),
                            ("left",np.s_[:,:,:span]),("right",np.s_[:,:,-span:])):
            masked=np.full_like(video,94)
            masked[window]=video[window]
            est,*_=recover(masked)
            result["camera_windows"][side+str(span)]=measure(est,gt)
    print(result['reference'],result['second_method'],result['agreement'],result['controls'])
    return result


if __name__=='__main__':
    Path(__file__).with_name('audit.json').write_text(json.dumps(audit(sys.argv[1]),indent=2)+'\n')
