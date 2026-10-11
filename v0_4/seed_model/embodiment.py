"""One convex body polygon for both contact and first-surface visual occlusion."""
from dataclasses import dataclass
import math
import numpy as np
from v0_4.reference.geometry import Polygon
from v0_4.reference.morphology import EyeSpec


@dataclass(frozen=True)
class Body:
    length: float = 1.0
    width: float = 0.36
    prey_length_ratio: float = 0.05
    prey_width_ratio: float = 0.03
    n_rays_per_eye: int = 77
    max_range: float = 20.0
    angular_subsamples: int = 9
    support_radius_bins: int = 1
    outline_half_segments: int = 12
    eye_angle_deg: float = 30.0
    eye_fov_deg: float = 120.0
    mouth_radius_ratio: float = 0.10
    mouth_forward_ratio: float = 0.50

    def __post_init__(self):
        if min(self.length,self.width,self.prey_length_ratio,self.prey_width_ratio,self.max_range) <= 0:
            raise ValueError('body/prey dimensions and range must be positive')
        if self.angular_subsamples < 1 or self.n_rays_per_eye < 2 or self.outline_half_segments < 6:
            raise ValueError('invalid angular or polygon resolution')
        if self.support_radius_bins < 0 or self.width >= self.length:
            raise ValueError('invalid support or body proportions')
        if self.eye_angle_deg != 30 or self.eye_fov_deg != 120:
            raise ValueError('inherited ROM requires 30-degree axes and 120-degree eye fields')

    @property
    def eye_fov_rad(self): return math.radians(self.eye_fov_deg)
    @property
    def no_hit_value(self): return self.max_range
    @property
    def prey_radius(self): return self.length*self.prey_length_ratio/2
    @property
    def mouth_radius(self): return self.length*self.mouth_radius_ratio
    @property
    def mouth_forward(self): return self.length*self.mouth_forward_ratio

    def local_vertices(self):
        # Rear tip and an elliptical front cap with exactly L longitudinal extent.
        center = .32*self.length
        angles = np.linspace(-math.pi/2, math.pi/2, self.outline_half_segments+1)
        return ((-.5*self.length,0.0),)+tuple((center+.18*self.length*math.cos(a),
                                               .5*self.width*math.sin(a)) for a in angles)

    def polygon(self, pose):
        c,s=math.cos(pose.heading),math.sin(pose.heading)
        return Polygon(tuple((pose.x+c*x-s*y,pose.y+s*x+c*y) for x,y in self.local_vertices()),'body')

    def eyes(self):
        # Both anchors are exact vertices of the cap, on its ±30-degree positions.
        angle=math.radians(self.eye_angle_deg)
        forward=.32*self.length+.18*self.length*math.cos(angle)
        lateral=.5*self.width*math.sin(angle)
        return (EyeSpec('left',forward,lateral,angle),EyeSpec('right',forward,-lateral,-angle))

    def prey_polygon(self, position, phase):
        c,s=math.cos(phase),math.sin(phase)
        points=[]
        for a in np.linspace(0,2*math.pi,12,endpoint=False):
            x=self.prey_radius*math.cos(a); y=.5*self.length*self.prey_width_ratio*math.sin(a)
            points.append((position[0]+c*x-s*y,position[1]+s*x+c*y))
        return Polygon(tuple(points),'prey_visual')


def overlaps(a, b):
    """Separating-axis test on the exact convex polygons used for raycasting."""
    av,bv=np.asarray(a.vertices),np.asarray(b.vertices)
    if (av.max(axis=0)<bv.min(axis=0)-1e-9).any() or (bv.max(axis=0)<av.min(axis=0)-1e-9).any():
        return False
    for vertices in (av,bv):
        edges=np.roll(vertices,-1,axis=0)-vertices
        axes=np.column_stack((-edges[:,1],edges[:,0]))
        pa,pb=av@axes.T,bv@axes.T
        if ((pa.max(axis=0) <= pb.min(axis=0)+1e-10) | (pb.max(axis=0) <= pa.min(axis=0)+1e-10)).any():
            return False
    return True


def valid_pose(world, pose, body):
    polygon=body.polygon(pose)
    return (all(1e-8 <= x <= world.width-1e-8 and 1e-8 <= y <= world.height-1e-8
                for x,y in polygon.vertices) and not any(overlaps(polygon,o) for o in world.objects))


def sample(world, pose, body):
    """Binocular angular-bin first-surface minima followed by uniform local support.

    Nine real subrays per inherited bin prevent small silhouettes falling between
    central rays. One adjacent-bin minimum on either side expresses finite angular
    receptor support. All surfaces are processed identically after ordinary occlusion.
    """
    seg=world.segment_array(); ax,ay=seg[:,0],seg[:,1]
    ex,ey=seg[:,2]-ax,seg[:,3]-ay
    count=body.n_rays_per_eye*body.angular_subsamples
    offsets=-body.eye_fov_rad/2+(np.arange(count)+.5)*body.eye_fov_rad/count
    profiles=[]
    for eye in pose.eyes(body):
        angles=eye.axis_angle+offsets; dx,dy=np.cos(angles)[:,None],np.sin(angles)[:,None]
        wx,wy=ax-eye.origin[0],ay-eye.origin[1]
        den=dx*ey-dy*ex; safe=np.abs(den)>1e-12; den=np.where(safe,den,1)
        t=(wx*ey-wy*ex)/den; u=(wx*dy-wy*dx)/den
        depths=np.where(safe & (t>=0) & (t<=body.max_range) & (u>=0) & (u<=1),t,body.max_range).min(axis=1)
        raw=depths.reshape(body.n_rays_per_eye,body.angular_subsamples).min(axis=1)
        profile=raw.copy()
        for shift in range(1,body.support_radius_bins+1):
            profile[shift:]=np.minimum(profile[shift:],raw[:-shift])
            profile[:-shift]=np.minimum(profile[:-shift],raw[shift:])
        profiles.append(profile)
    return tuple(profiles)
