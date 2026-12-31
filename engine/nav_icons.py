"""Render the three bundled Lucide 0.468.0 icons on the Tk canvas.

The original SVGs and licenses are in nav_icons/. No network or SVG
dependency is needed at runtime. Only the SVG primitives used by these
specific files are supported.
"""
# SPDX-License-Identifier: GPL-3.0-only
from functools import lru_cache
from pathlib import Path
import math
import re
import xml.etree.ElementTree as ET

ASSETS=Path(__file__).with_name("nav_icons")
ICONS={"combat":"swords","farm":"pickaxe","leveling":"arrow-up"}
TOKEN=re.compile(r"[A-Za-z]|[-+]?(?:[0-9]*\.[0-9]+|[0-9]+)(?:[eE][-+]?[0-9]+)?")


def circle_arc(start,end,radius,large,sweep):
    """Sample an unrotated circular SVG arc, including its endpoint."""
    dx=end[0]-start[0];dy=end[1]-start[1];span=math.hypot(dx,dy)
    if not span or not radius:return [end]
    radius=max(abs(radius),span/2)
    height=math.sqrt(max(0,radius*radius-span*span/4))
    direction=1 if bool(large)!=bool(sweep) else -1
    cx=(start[0]+end[0])/2-direction*dy/span*height
    cy=(start[1]+end[1])/2+direction*dx/span*height
    a=math.atan2(start[1]-cy,start[0]-cx)
    b=math.atan2(end[1]-cy,end[0]-cx)
    delta=(b-a)%(2*math.pi) if sweep else -((a-b)%(2*math.pi))
    n=max(2,math.ceil(abs(delta)*radius/.35))
    return [(cx+radius*math.cos(a+delta*i/n),cy+radius*math.sin(a+delta*i/n))
            for i in range(1,n)]+[end]


def path_points(data):
    tokens=TOKEN.findall(data);i=0;cmd=None;pos=(0.,0.);first=pos;points=[]
    while i<len(tokens):
        if tokens[i].isalpha():
            cmd=tokens[i];i+=1
            if cmd.lower()=="z":
                points.append(first);pos=first;cmd=None;continue
        kind=cmd.upper();relative=cmd.islower()
        count={"M":2,"L":2,"H":1,"V":1,"A":7}[kind]
        v=list(map(float,tokens[i:i+count]));i+=count
        if kind in ("M","L"):
            end=(v[0]+pos[0],v[1]+pos[1]) if relative else tuple(v)
            if kind=="M":
                if points:raise ValueError("Multiple subpaths are not supported")
                first=end;cmd="l" if relative else "L"
            points.append(end)
        elif kind=="H":
            end=(v[0]+pos[0] if relative else v[0],pos[1]);points.append(end)
        elif kind=="V":
            end=(pos[0],v[0]+pos[1] if relative else v[0]);points.append(end)
        else:
            rx,ry,rotation,large,sweep,x,y=v
            if rx!=ry or rotation:raise ValueError("Expected unrotated circular arc")
            end=(x+pos[0],y+pos[1]) if relative else (x,y)
            points.extend(circle_arc(pos,end,rx,large,sweep))
        pos=end
    return tuple(points)


@lru_cache(maxsize=3)
def icon_paths(target):
    svg=ET.parse(ASSETS/(ICONS[target]+".svg")).getroot()
    paths=[]
    for node in svg:
        tag=node.tag.rsplit("}",1)[-1];a=node.attrib
        if tag=="line":
            paths.append(((float(a["x1"]),float(a["y1"])),(float(a["x2"]),float(a["y2"]))))
        elif tag=="polyline":
            values=list(map(float,TOKEN.findall(a["points"])))
            paths.append(tuple(zip(values[::2],values[1::2])))
        elif tag=="path":paths.append(path_points(a["d"]))
        else:raise ValueError("Unsupported SVG primitive: "+tag)
    return tuple(paths)


def draw_icon(canvas,target,x,y,size,color):
    scale=size/24
    for points in icon_paths(target):
        coords=[v for px,py in points for v in (x+(px-12)*scale,y+(py-12)*scale)]
        canvas.create_line(*coords,fill=color,width=max(1.2,2*scale),
                           capstyle="round",joinstyle="round")
