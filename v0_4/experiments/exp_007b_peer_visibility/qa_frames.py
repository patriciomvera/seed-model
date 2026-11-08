"""EXP-007: rasterize actual recorded canvas drawing commands for visual QA."""
import json
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont,PngImagePlugin

LABEL='EXP-007B — Part B of EXP-007'


def render(path):
    path=Path(path);data=json.loads(path.read_bytes());font_path=Path('C:/Windows/Fonts/segoeui.ttf')
    font=ImageFont.truetype(str(font_path),14) if font_path.exists() else ImageFont.load_default()
    for shot in data['snapshots']:
        image=Image.new('RGB',(1200,560),'#fafafa');draw=ImageDraw.Draw(image);draw.text((10,5),LABEL,fill='black',font=font)
        for index,(arm,commands) in enumerate(shot['panels'].items()):
            offset=index*600;timing=f"t={shot['t']}" if shot['mode']=='life' else f"phase={shot['t']} / t={shot.get('clock', '?')}";draw.text((offset+10,28),f"{arm} / {shot['cid']} / {shot['mode']} / {timing} / food {shot['mapping']}",fill='black',font=font)
            for cmd in commands:
                points=cmd['points'];color=cmd['color'];width=max(1,round(cmd['width']))
                if isinstance(points,dict):
                    x,y,r=points['circle'];draw.ellipse((offset+x-r,55+y-r,offset+x+r,55+y+r),outline=color,width=width)
                elif points:
                    coords=[(offset+x,55+y) for x,y in points]
                    if cmd['kind']=='fill':draw.polygon(coords,fill=color)
                    else:draw.line(coords+[coords[0]],fill=color,width=width)
        meta=PngImagePlugin.PngInfo();meta.add_text('Title',LABEL)
        image.save(path.parent/f"qa_{shot['cid']}_{shot['mode']}_t{shot['t']}.png",pnginfo=meta)


if __name__=='__main__':render(sys.argv[1])
