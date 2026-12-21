"""Analyse a batch of 128 x 72 luminance frames; all tracks are request-local."""
import base64
import numpy as np
from scipy.ndimage import label, find_objects
from scipy.optimize import linear_sum_assignment
from .common import require, number, report, table


def scene():
    for i in range(80):
        a = np.zeros((72,128),dtype=np.uint8)
        for x,y in [(4+i*1.47,11),(119-i*1.43,35),(-30+i*1.7,55)]:
            if 0<=x<=121:
                a[y:y+6,int(x):int(x)+7]=235
        yield a


def process(frames,line,threshold,fps,emit=None):
    active,all_ids,events,timeline,dwell = {},0,[],[],{}
    peak = right_total = left_total = 0
    for n,frame in enumerate(frames):
        marked,count = label(frame>=threshold)
        require(count<900,"Too much visual noise. Increase the threshold.")
        points = []
        for y,x in find_objects(marked):
            w,h = x.stop-x.start,y.stop-y.start
            if 6<=w*h<1600:
                points.append(((x.start+x.stop)/2,(y.start+y.stop)/2,w,h))
        require(len(points)<=60,"Limit the scene to 60 objects.")
        previous = list(active)
        mapping = {}
        if points and previous:
            dist = np.linalg.norm(np.array([active[i][0][:2] for i in previous])[:,None,:]-np.array(points)[None,:,:2],axis=2)
            for u,v in zip(*linear_sum_assignment(dist)):
                if dist[u,v]<=16:
                    mapping[v]=previous[u]
        track,occupied = [],0
        for j,p in enumerate(points):
            if j in mapping:
                i = mapping[j]
                q,t = active[i]
                if (q[0]<line)!=(p[0]<line):
                    events.append([i,round(n/fps,3),"Right" if p[0]>=line else "Left",
                                   round(float(np.linalg.norm(np.subtract(p[:2],q[:2])))*fps/(n-t),2)])
            else:
                all_ids += 1
                i = all_ids
            active[i]=(p,n)
            track.append([i,*p])
            if abs(p[0]-line)<=12:
                occupied+=1
                dwell[i]=dwell.get(i,0)+1
        peak=max(peak,occupied)
        active = {i:v for i,v in active.items() if n-v[1]<3}
        if emit:
            right_total += sum(r[2]=='Right' for r in events)
            left_total += sum(r[2]=='Left' for r in events)
            emit(dict(frame=n,objects=track,crossings=events,right=right_total,left=left_total,occupancy=occupied))
            events=[]
            dwell={k:v for k,v in dwell.items() if k in active}
        else:
            timeline.append(track)
    if emit:
        return
    right = sum(r[2]=='Right' for r in events)
    return report(f"{len(events)} line crossings",
        "Bright objects on a dark background. Centroids are matched by distance. Occlusion, rapid motion or camera movement can split tracks. Dwell covers the shaded 24-pixel strip.",
        {"Tracks":all_ids,"Right":right,"Left":len(events)-right,"Peak in zone":peak},
        frames=timeline,line=line,fps=fps,
        tables=[table("Crossing events","Track|Second|Direction|Pixels/s",events),
                table("Zone dwell","Track|Seconds",[[i,round(v/fps,2)] for i,v in dwell.items()])])


def run(d):
    raw = d.get('frames')
    if raw is None:
        frames=scene()
    else:
        require(isinstance(raw,list) and 2<=len(raw)<=120,"Send 2 to 120 frames.")
        def decode(s):
            require(isinstance(s,str) and len(s)==12288,"Expected a 128 by 72 grayscale frame.")
            return np.frombuffer(base64.b64decode(s,validate=True),dtype=np.uint8).reshape(72,128)
        frames=map(decode,raw)
    return process(frames,number(d['line'],8,120,True),number(d['threshold'],1,255,True),number(d['fps'],1,60))
