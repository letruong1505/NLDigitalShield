import importlib.util
import os
import sys
import time

from PIL import ImageGrab

here = os.path.dirname(os.path.abspath(__file__))
out = sys.argv[1]
spec = importlib.util.spec_from_file_location("p", os.path.join(here, "ctk_preview.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
app = m.App()
app.geometry("960x640+0+0")


def snap(name):
    app.update()
    time.sleep(0.8)
    app.update()
    img = ImageGrab.grab(xdisplay=os.environ["DISPLAY"])
    img.save(os.path.join(out, name + ".png"))
    print("saved", name, img.size, flush=True)


snap("parent")
app.show("setup")
snap("setup")
app.show("child")
snap("child")
app.destroy()
