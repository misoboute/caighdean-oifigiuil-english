import sys, glob
from PIL import Image
files = sys.argv[3:]
cols = int(sys.argv[2]); out = sys.argv[1]
ims = [Image.open(f) for f in files]
w, h = ims[0].size
rows = (len(ims) + cols - 1) // cols
sheet = Image.new('RGB', (cols * w + (cols - 1) * 6, rows * h + (rows - 1) * 6), 'white')
for k, im in enumerate(ims):
    sheet.paste(im, ((k % cols) * (w + 6), (k // cols) * (h + 6)))
sheet.save(out, quality=80)
print(sheet.size)
