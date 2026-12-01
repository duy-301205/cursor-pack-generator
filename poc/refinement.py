"""An anchored, tapered plume effect for the flowing Working strategy."""
from math import hypot, pi, sin

from .model import Shape

# Each strand has a different flow path, thickness, reach and phase offset.
STRANDS = (
    ((30, 23), (43, 20), (34, 12), (43, 8), 2.10, 0.05, 1.0),
    ((31, 25), (43, 27), (39, 20), (44, 16), 1.35, 0.41, .63),
    ((34, 28), (39, 32), (43, 29), (43, 25), .80, 0.74, .47),
)

def anchored_plumes(phase, amplitude):
    shapes = []
    for start, a, b, end, spread, offset, gain in STRANDS:
        points = []
        for i in range(33):
            t = i/32
            u = 1-t
            x,y = (u**3*p + 3*u*u*t*q + 3*u*t*t*r + t**3*s
                   for p,q,r,s in zip(start,a,b,end))
            wavelength = 2*pi*(phase + offset - .78*t)
            wave = sin(wavelength)
            y += amplitude*gain*t*wave
            x += amplitude*.28*gain*t*sin(wavelength+.7)
            width = spread*(.22+.78*sin(pi*t)**.9)*(1-.92*t*t)
            width *= 1+.12*wave
            points.append((x,y,width))
        for token, ratio, shift in (("shade",1.,0.),("body",.70,-.08),("glint",.29,-.24)):
            left,right = [],[]
            for i,(x,y,width) in enumerate(points):
                p,q = points[max(0,i-1)],points[min(len(points)-1,i+1)]
                dx,dy = q[0]-p[0],q[1]-p[1]
                length = hypot(dx,dy)
                nx,ny = -dy/length,dx/length
                left.append((x+width*(ratio+shift)*nx,y+width*(ratio+shift)*ny))
                right.append((x-width*(ratio-shift)*nx,y-width*(ratio-shift)*ny))
            shapes.append(Shape("polygon",tuple(left+right[::-1]),token))
    return tuple(shapes)

