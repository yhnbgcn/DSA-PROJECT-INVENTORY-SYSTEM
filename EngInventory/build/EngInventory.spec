import os

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))

a = Analysis(
    [os.path.join(ROOT, "src", "main.py")],
    pathex=[ROOT],
    datas=[
        (os.path.join(ROOT, "assets"), "assets"),
        (os.path.join(ROOT, "src", "db", "schema.sql"), os.path.join("src", "db")),
    ],
    hiddenimports=["selftest"],
    excludes=["tkinter", "pytest"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="stox",
    console=False,
    icon=os.path.join(ROOT, "assets", "icons", "app.ico"),
)
coll = COLLECT(exe, a.binaries, a.datas, name="stox")
