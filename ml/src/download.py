import urllib.request as url, zipfile, json, shutil
from pathlib import Path

base = "https://www.kaggle.com/api/v1/datasets/"
dest = Path("paysim.csv")
if dest.exists():
    raise SystemExit("Already downloaded")
with (
    url.urlopen(base + "download/ealaxi/paysim1", timeout=180) as stream,
    open("/tmp/raw.zip", "wb") as f,
):
    shutil.copyfileobj(stream, f)
with zipfile.ZipFile("/tmp/raw.zip") as z:
    print(z.namelist())
    [source] = [s for s in z.namelist() if s.endswith(".csv")]
    with z.open(source) as f, open("raw.tmp", "wb") as out:
        shutil.copyfileobj(f, out)
    Path("raw.tmp").rename(dest)
info = json.load(url.urlopen(base + "view/ealaxi/paysim1"))
print(info.get("licenseName"), info.get("currentVersionNumber"))
Path("source.json").write_text(
    json.dumps(
        {
            k: info.get(k)
            for k in [
                "licenseName",
                "currentVersionNumber",
                "title",
                "ref",
                "ownerName",
            ]
        }
    )
)
