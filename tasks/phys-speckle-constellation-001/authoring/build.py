"""Paired sensor and display stacks in the archived Figure 3 record."""
from pathlib import Path
from zipfile import ZipFile
import json
import sys
import subprocess
import hashlib
import numpy as np
import cv2


def read(archive):
    with ZipFile(archive) as z:
        raw, patterns = [], []
        for i in range(27):
            frame = np.fromstring(z.read(f'Figure 3/Img{i+1} .txt'), sep=' ',dtype=np.float32).reshape(900,900)
            raw.append(frame)
            buf = np.frombuffer(z.read(f'Figure 3/Random_{i:03d}.png'), np.uint8)
            dmd = cv2.imdecode(buf,0)
            assert dmd.shape == (1600,2560)
            patterns.append(dmd[544:1056,1024:1536])
    return np.stack(raw), np.stack(patterns)


def video_values(raw):
    return np.clip((raw-560)//3,0,255).astype(np.uint8)


def target(patterns):
    fixed = np.min(patterns,axis=0)
    n, _, stats, centers = cv2.connectedComponentsWithStats((fixed>0).astype(np.uint8))
    assert n==18 and np.all((stats[1:,4]>1300)&(stats[1:,4]<1350))
    return {'centers':centers[1:].tolist()}


def render(raw,destination,ffmpeg):
    mp4=destination/'environment/assets/input.mp4'
    mp4.parent.mkdir(parents=True,exist_ok=True)
    data=video_values(raw)
    subprocess.run([ffmpeg,'-v','error','-nostdin','-y','-f','rawvideo','-pix_fmt','gray',
                    '-video_size','900x900','-framerate','3','-i','pipe:0','-an','-map_metadata','-1',
                    '-c:v','libx264','-pix_fmt','gray','-color_range','pc','-crf','0','-preset','veryfast','-threads','1','-movflags',
                    '+faststart',str(mp4)],input=data.tobytes(),check=True)
    cap=cv2.VideoCapture(str(mp4))
    for a in data:
        ok,bgr=cap.read()
        assert ok and (bgr==a[:,:,None]).all()
    assert not cap.read()[0]
    cap.release()
    print(mp4.stat().st_size,hashlib.sha256(mp4.read_bytes()).hexdigest())


if __name__=='__main__':
    d=Path(sys.argv[2])
    raw,patterns=read(sys.argv[1])
    (d/'tests').mkdir(exist_ok=True,parents=True)
    (d/'tests/gt.json').write_text(json.dumps(target(patterns),indent=2)+'\n')
    render(raw,d,sys.argv[3] if len(sys.argv)>3 else 'ffmpeg')
