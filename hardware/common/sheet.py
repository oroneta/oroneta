"""Contact sheet: python sheet.py out.png in1.png in2.png ..."""
import sys
from PIL import Image
I=[Image.open(p) for p in sys.argv[2:]]; w,h=I[0].size; c=2; r=(len(I)+1)//2
S=Image.new("RGB",(w*c,h*r))
for k,i in enumerate(I): S.paste(i.resize((w,h)),((k%c)*w,(k//c)*h))
S.save(sys.argv[1])
