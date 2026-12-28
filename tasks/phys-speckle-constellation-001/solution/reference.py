"""Estimate a static constellation from an independently moving guide star."""
from pathlib import Path
import sys
import json
import cv2
import numpy as np
from scipy import fft, ndimage


def load(path):
    cap=cv2.VideoCapture(str(path))
    frames=[]
    while True:
        ok, frame=cap.read()
        if not ok:
            break
        frames.append(frame[:,:,0].astype(np.float32))
    cap.release()
    result=np.array(frames)
    assert result.shape==(27,900,900)
    return result


def spectra(frames,lo,hi):
    images=[]
    for img in frames:
        img=img/img.mean()
        images.append(cv2.GaussianBlur(img,(0,0),lo)-cv2.GaussianBlur(img,(0,0),hi))
    return fft.rfft2(np.stack(images))


def velocity(moving):
    # Fit translation per step from the cross spectra at different time lags.
    n=len(moving)
    lags=np.arange(3,n)
    means=[(moving[j:] * moving[:-j].conj()).mean(0) for j in lags]
    offsets=[]
    for corr in fft.irfft2(np.stack(means)):
        h,w=corr.shape
        y,x=np.unravel_index(corr.argmax(),corr.shape)
        def refine(i,j):
            a=corr[(y-i)%h,(x-j)%w]
            b=corr[y,x]
            c=corr[(y+i)%h,(x+j)%w]
            return .5*(c-a)/(2*b-c-a)
        offsets.append([(x+w//2)%w-w//2+refine(0,1),(y+h//2)%h-h//2+refine(1,0)])
    return np.linalg.lstsq(lags[:,None],np.array(offsets),rcond=None)[0][0]


def peaks(a,n=18):
    y,x=np.nonzero((ndimage.maximum_filter(a,11)==a)&(a>0))
    ok=(x>0)&(y>0)&(x<a.shape[1]-1)&(y<a.shape[0]-1)
    x,y=x[ok],y[ok]
    order=a[y,x].argsort()[::-1][:n]
    x,y=x[order],y[order]
    def adjust(i,j):
        l,m,r=a[y-i,x-j],a[y,x],a[y+i,x+j]
        return .5*(r-l)/(2*m-l-r)
    return np.c_[x+adjust(0,1)-100,y+adjust(1,0)-100],a[y,x]


def recover(frames,lo=1.,hi=12.,exclude=(),alignment=True):
    spec=spectra(frames,lo,hi)
    static=spec.mean(0)
    moving=spec-static
    u,v=velocity(moving)
    corr=fft.fftshift(fft.irfft2(moving * static.conj()),axes=(-2,-1))
    aligned=[]
    for i,z in enumerate(corr):
        if i not in exclude:
            shift=(-v*i,-u*i) if alignment else (0,0)
            aligned.append(ndimage.shift(z[350:550,350:550],shift,order=1))
    heat=np.mean(aligned,axis=0)
    loc,strength=peaks(heat)
    scale=complex(u,v)/complex(10,10)
    z=complex(155.5,155.5)-(loc[:,0]+1j*loc[:,1])/scale
    centers=np.column_stack((z.real,z.imag))
    return centers[:17],heat,strength,np.array([u,v])


if __name__=='__main__':
    dest=Path(sys.argv[1])
    estimate,*_=recover(load(dest.with_name('input.mp4')))
    dest.write_text(json.dumps({'centers':estimate.tolist()})+'\n')
