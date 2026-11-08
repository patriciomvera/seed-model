"""Render the actual playback JavaScript's recorded canvas commands for inspection."""
from pathlib import Path
import json
import sys
from PIL import Image, ImageDraw


def render(path):
    path=Path(path);data=json.loads(path.read_text())
    for snapshot in data['snapshots']:
        canvas=Image.new('RGB',(1800,550),'#fafafa');draw=ImageDraw.Draw(canvas)
        for index,(arm,commands) in enumerate(snapshot['panels'].items()):
            offset=index*600
            draw.text((offset+10,10),f"{arm} - case {snapshot['cid']} - t={snapshot['t']} - food {snapshot['mapping']}",fill='black')
            for cmd in commands:
                points=cmd['points'];color=cmd['color'];width=max(1,round(cmd['width']))
                if isinstance(points,dict):
                    x,y,r=points['circle'];draw.ellipse((offset+x-r,40+y-r,offset+x+r,40+y+r),outline=color,width=width)
                elif points:
                    coords=[(offset+x,40+y) for x,y in points]
                    if cmd['kind']=='fill':draw.polygon(coords,fill=color)
                    else:draw.line(coords+[coords[0]],fill=color,width=width)
        canvas.save(path.parent/f"qa_case_{snapshot['cid']}_t{snapshot['t']}.png")


if __name__=='__main__':render(sys.argv[1])
