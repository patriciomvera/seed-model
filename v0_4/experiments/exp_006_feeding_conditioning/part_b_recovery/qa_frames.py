"""EXP-006B — Part B of EXP-006: rasterize actual recorded canvas commands."""
import json
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont,PngImagePlugin

LABEL='EXP-006B — Part B of EXP-006'


def render(path):
    path=Path(path);data=json.loads(path.read_bytes())
    font_path=Path('C:/Windows/Fonts/segoeui.ttf')
    font=ImageFont.truetype(str(font_path),14) if font_path.exists() else ImageFont.load_default()
    for snapshot in data['snapshots']:
        image=Image.new('RGB',(1200,560),'#fafafa');draw=ImageDraw.Draw(image)
        draw.text((10,5),LABEL,fill='black',font=font)
        for index,(mode,commands) in enumerate(snapshot['panels'].items()):
            offset=index*600
            draw.text((offset+10,28),f"{mode} / {snapshot['cid']} / t={snapshot['t']} / food {snapshot['mapping']}",fill='black',font=font)
            for cmd in commands:
                points=cmd['points'];width=max(1,round(cmd['width']));color=cmd['color']
                if isinstance(points,dict):
                    x,y,r=points['circle'];draw.ellipse((offset+x-r,55+y-r,offset+x+r,55+y+r),outline=color,width=width)
                elif points:
                    pts=[(offset+x,55+y) for x,y in points]
                    if cmd['kind']=='fill':draw.polygon(pts,fill=color)
                    else:draw.line(pts+[pts[0]],fill=color,width=width)
        metadata=PngImagePlugin.PngInfo();metadata.add_text('Title',LABEL)
        image.save(path.parent/f"qa_{snapshot['cid']}_t{snapshot['t']}.png",pnginfo=metadata)


if __name__=='__main__':render(sys.argv[1])
