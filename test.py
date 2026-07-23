from pix2tex.cli import LatexOCR
from PIL import Image

img = Image.open('file.png')
model = LatexOCR()
print(model(img)) # Outputs clean LaTeX syntax