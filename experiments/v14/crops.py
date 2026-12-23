from PIL import Image, ImageDraw
from pathlib import Path
import sys
def compare(src,dest):
 img=Image.open(src).convert('RGB')
 out=Image.new('RGB',(1280,840),'#202430');draw=ImageDraw.Draw(out)
 for row,(tag,y) in enumerate([('Shoulder',137),('Hem / leg',353)]):
  for i,(which,col,offset) in enumerate([('Front',0,0),('Left',2,0),('Rear',0,740),('Right',2,740)]):
   for mod in (0,1):
    x=(i*2+mod)*160;cx=(col+mod)*340+170
    region=img.crop((cx-78,y+offset,cx+78,y+offset+178))
    yy=row*420
    draw.text((x+5,yy+7),which+' / '+('NIF' if mod else 'VRM'),fill=('#87e6ad' if mod else '#ffcc80'))
    draw.text((x+5,yy+25),tag,fill='white')
    out.paste(region,(x+2,yy+48));out.paste(region.crop((39,29,117,118)).resize((156,178)),(x+2,yy+230))
 out.save(dest)
if __name__=='__main__':compare(Path(sys.argv[1]),Path(sys.argv[2]))
