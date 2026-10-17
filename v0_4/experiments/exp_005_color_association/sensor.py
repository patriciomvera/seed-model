"""Exact inherited depths with first-surface chromatic provenance, never hidden color."""
from dataclasses import dataclass
import numpy as np
from v0_4.seed_model.world import scene


@dataclass(frozen=True)
class Reflectance:
    rgb: tuple = (1/3,1/3,1/3)

    def __post_init__(self):
        if len(self.rgb)!=3 or any(not np.isfinite(x) or not 0<=x<=1 for x in self.rgb):
            raise ValueError('surface RGB must contain three finite values in [0,1]')

    @property
    def contrast(self):
        r,g,b=self.rgb
        return (r-g)/(r+g+b) if r+g+b else 0.0


def sample(world,pose,body,reflectances,labels=None):
    """Return distances/contrasts separately from observer-only winning surface indices.

    Ties: first segment, first subray, then existing raw bin followed by the
    inherited shift-order neighbors. Comparisons are strict less-than, never hue.
    """
    if len(reflectances)!=len(world.objects)+1: raise ValueError('wall plus object properties required')
    segment_surfaces=np.array([0]*4+[j+1 for j,o in enumerate(world.objects) for _ in o.segments()])
    seg=world.segment_array();ax,ay=seg[:,0],seg[:,1];ex,ey=seg[:,2]-ax,seg[:,3]-ay
    count=body.n_rays_per_eye*body.angular_subsamples
    offsets=-body.eye_fov_rad/2+(np.arange(count)+.5)*body.eye_fov_rad/count
    profiles=[];contrasts=[];provenance=[]
    for eye in pose.eyes(body):
        angles=eye.axis_angle+offsets;dx,dy=np.cos(angles)[:,None],np.sin(angles)[:,None]
        wx,wy=ax-eye.origin[0],ay-eye.origin[1]
        den=dx*ey-dy*ex;safe=np.abs(den)>1e-12;den=np.where(safe,den,1)
        t=(wx*ey-wy*ex)/den;u=(wx*dy-wy*dx)/den
        valid=safe & (t>=0) & (t<=body.max_range) & (u>=0) & (u<=1)
        candidates=np.where(valid,t,body.max_range);depths=candidates.min(axis=1)
        winning=np.argmin(candidates,axis=1)
        # At max range invalid placeholder segments must not displace a real hit.
        at_max=depths==body.max_range
        if at_max.any():winning[at_max]=np.argmax(valid[at_max],axis=1)
        surfaces=np.where(valid[np.arange(count),winning],segment_surfaces[winning],-1)
        raw=depths.reshape(body.n_rays_per_eye,body.angular_subsamples).min(axis=1)
        sub=np.argmin(depths.reshape(body.n_rays_per_eye,body.angular_subsamples),axis=1)
        origins=surfaces.reshape(body.n_rays_per_eye,body.angular_subsamples)[np.arange(body.n_rays_per_eye),sub]
        profile=raw.copy();winner=origins.copy()
        for shift in range(1,body.support_radius_bins+1):
            better=raw[:-shift]<profile[shift:];winner[shift:]=np.where(better,origins[:-shift],winner[shift:]);profile[shift:]=np.minimum(profile[shift:],raw[:-shift])
            better=raw[shift:]<profile[:-shift];winner[:-shift]=np.where(better,origins[shift:],winner[:-shift]);profile[:-shift]=np.minimum(profile[:-shift],raw[shift:])
        values=np.array([0.0]+[r.contrast for r in reflectances])
        profiles.append(profile);contrasts.append(values[winner+1]);provenance.append(winner)
    return tuple(profiles),tuple(contrasts),tuple(provenance)


def observe(state,sc,focal,appearance,visible=True):
    world=scene(state,sc,focal,visible)
    properties=[Reflectance(tuple(appearance['neutral']))]+[Reflectance(tuple(appearance['obstacles'])) for _ in sc.world.objects]
    labels=['walls']+[f'static-{j}' for j in range(len(sc.world.objects))]
    for p in state.prey:
        if p.available:properties.append(Reflectance(tuple(appearance['food'])));labels.append(p.identifier)
    if visible:
        for i,own in enumerate(state.controllers):
            if i!=focal and not own.terminal:properties.append(Reflectance(tuple(appearance['neutral'])));labels.append(f'body-{i+1}')
    distances,contrasts,surfaces=sample(world,state.poses[focal],sc.body,properties)
    return distances,contrasts,{'surface_labels':labels,'winning_surfaces':[x.tolist() for x in surfaces],
        'contribution_bins':{label:sum(int((eye==j).sum()) for eye in surfaces) for j,label in enumerate(labels)}}
