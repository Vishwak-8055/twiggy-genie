"""Fetch only the official contest dataset; verify known bytes and safe paths.
Optional --archive permits tests/offline build with the original authorized ZIP.
"""
from pathlib import Path
from io import BytesIO
from urllib.request import urlopen, Request
import argparse, hashlib, zipfile

URL="https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832421911-twiggy_genie_v1.zip"
SHA={
 "restaurants.json":"4b5456c2fc5d90e8f641a93bf0ed376503597e3eab25f3b7b5b1142235eaed08",
 "dishes.json":"c83e1dea36bc499cc46e5b01205694a7c3315d16720ab6caea08b3ed15b15c23",
 "intents.json":"9135aee90a94cc974c912253203610d96d07e3c94f9afa4b1b42bd012df0a2bc"}
MAX_ZIP=8*1024*1024
def main():
    p=argparse.ArgumentParser();p.add_argument("--archive",type=Path);p.add_argument("--dest",type=Path,default=Path(__file__).resolve().parents[1]/"data");a=p.parse_args()
    if all((a.dest/name).is_file() and hashlib.sha256((a.dest/name).read_bytes()).hexdigest()==sha for name,sha in SHA.items()):
        print("Official dataset already verified.");return
    if a.archive:
        if a.archive.stat().st_size>MAX_ZIP:raise ValueError("Archive too large")
        raw=a.archive.read_bytes()
    else:
        with urlopen(Request(URL,headers={"User-Agent":"TwiggyGenie/1.0"}),timeout=60) as response:
            raw=response.read(MAX_ZIP+1)
    if len(raw)>MAX_ZIP:raise ValueError("Archive too large")
    verified={}
    with zipfile.ZipFile(BytesIO(raw)) as z:
        for name,sha in SHA.items():
            info=z.getinfo("twiggy_genie_v1/"+name)
            if info.file_size>MAX_ZIP:raise ValueError("Dataset file too large")
            data=z.read(info)
            if hashlib.sha256(data).hexdigest()!=sha:raise ValueError("Official data checksum mismatch: "+name)
            verified[name]=data
    a.dest.mkdir(parents=True,exist_ok=True)
    for name,data in verified.items():
        dest=a.dest/name;tmp=dest.with_suffix(".tmp");tmp.write_bytes(data);tmp.replace(dest)
    print("Verified official dataset: 120 restaurants, 3000 dishes, 40 intents.")
if __name__=="__main__":main()
