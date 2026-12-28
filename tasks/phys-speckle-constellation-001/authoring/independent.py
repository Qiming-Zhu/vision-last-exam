"""Blind reconstruction of displacements using intensity only. Pixel units are sensor coordinates until calibrated."""
import cv2
import numpy as np
from scipy import fft
from scipy.ndimage import maximum_filter
def solve(signal):
    S=signal.astype('float32')
    n,h,w=S.shape
    A=S/S.mean((1,2),keepdims=True)
    A-=A.mean(0)
    A=np.array([cv2.GaussianBlur(a,(0,0),1.5)-cv2.GaussianBlur(a,(0,0),16) for a in A])
    F=fft.rfft2(A)
    result=np.zeros((n,n,2))
    for i in range(n):
        for j in range(i+1,n):
            z=fft.irfft2(F[j]*F[i].conj(),s=(h,w))
            y,x=np.unravel_index(np.argmax(z),z.shape)
            def offset(l,c,r):
                return 0.5*(l-r)/(l+r-2*c)
            dx=offset(z[y,x-1],z[y,x],z[y,(x+1)%w])
            dy=offset(z[y-1,x],z[y,x],z[(y+1)%h,x])
            result[i,j]=[(x+w//2)%w-w//2+dx,(y+h//2)%h-h//2+dy]
            result[j,i]=-result[i,j]
    return result.mean(0)


def blind(S):
    n,h,w=S.shape
    obs=solve(S)
    slope=np.polyfit(np.arange(n),obs,1)[0]
    z=(slope[0]+slope[1]*1j)/(10+10j)
    A=S.astype(float)
    A/=A.mean((1,2),keepdims=True)
    A=np.array([a-cv2.GaussianBlur(a,(0,0),9) for a in A],np.float32)
    F=fft.rfft2(A)
    mean=F.mean(0);M=F-mean
    dx,dy=np.meshgrid(np.fft.rfftfreq(w),np.fft.fftfreq(h))
    phase=np.exp(2j*np.pi*(dx*slope[0]+dy*slope[1])[None,:]*np.arange(n)[:,None,None]).astype(np.complex64)
    coherence=1-abs(phase.mean(axis=0))**2
    B=np.mean(M*phase,axis=0)/(coherence+.15)
    C=mean-B*phase.mean(0).conj()
    signal=C*B.conj()
    corr=fft.fftshift(fft.irfft2(signal))
    yy,xx=np.indices((512,512))
    uv=((xx-155.5)+(yy-155.5)*1j)*z
    X=(uv.real+w//2).astype(np.float32)
    Y=(uv.imag+h//2).astype(np.float32)
    return cv2.remap(corr,X,Y,cv2.INTER_CUBIC)
def peaks(a,sig=6,rad=17):
    b=cv2.GaussianBlur(a,(0,0),sig)
    b[:16]=-1e3;b[-16:]=-1e3;b[:,:16]=-1e3;b[:,-16:]=-1e3
    y,x=np.where(maximum_filter(b,2*rad+1)==b)
    o=b[y,x].argsort()[::-1][:23]
    return np.stack([x[o[:17]],y[o[:17]]],1)
