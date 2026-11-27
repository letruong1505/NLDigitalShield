import os
import sys
import tempfile
import time

from PIL import ImageGrab

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shield import config as C  # noqa: E402
from shield import gui  # noqa: E402

out = sys.argv[1]
base = tempfile.mkdtemp()
cfg = C.load(os.path.join(base, "config.json"))
cfg["password"] = C.hash_password("abcdef")
C.save(os.path.join(base, "config.json"), cfg)
app = gui.App(base)
app.geometry("900x680+0+0")


def snap(name):
    app.update()
    time.sleep(0.8)
    app.update()
    ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).save(os.path.join(out, name + ".png"))
    print("saved", name, flush=True)


snap("home_child")
app.unlocked = True
app.show_home(select_parent=True)
snap("home_parent")
app.destroy()
