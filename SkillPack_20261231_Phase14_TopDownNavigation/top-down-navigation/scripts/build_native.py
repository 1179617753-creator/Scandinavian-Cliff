"""Pinned, bounded, no-install build for the original Phase 14 driver."""
import argparse, hashlib, io, json, pathlib, re, shutil, subprocess, tarfile, urllib.request
from pathlib import Path

SOURCE = "https://codeload.github.com/recastnavigation/recastnavigation/tar.gz/refs/tags/v1.6.0"
DIGEST = "d48ca0121962fa0639502c0f56c4e3ae72f98e55d88727225444f500775c0074"
COMMIT = "6dc1667f580357e8a2154c28b7867bea7e8ad3a7"
LIMIT = 10 * 1024 * 1024
HERE=Path(__file__).resolve().parent

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def build(work,archive=None,cxx="g++",sanitize=False):
    work=Path(work).resolve()
    work.mkdir(exist_ok=False,parents=True)
    if archive:
        with Path(archive).open("rb") as f:b=f.read(LIMIT+1)
    else:
        with urllib.request.urlopen(SOURCE,timeout=90) as f:b=f.read(LIMIT+1)
    if len(b)>LIMIT or hashlib.sha256(b).hexdigest()!=DIGEST:
        raise ValueError("Unexpected archive. Check the official release, do not skip verification.")
    with tarfile.open(fileobj=io.BytesIO(b),mode="r:gz") as tar:
        if tar.pax_headers.get("comment")!=COMMIT:raise ValueError("Wrong commit")
        for member in tar:
            match=re.fullmatch(r"recastnavigation-1\.6\.0/(License\.txt|(?:Recast|Detour)/(?:Source|Include)/[a-zA-Z0-9_]+\.(?:cpp|h|inl))",member.name)
            if not match or not member.isfile():continue
            dst=work/match.group(1)
            dst.parent.mkdir(parents=True,exist_ok=True)
            with dst.open("xb") as f:shutil.copyfileobj(tar.extractfile(member),f)
    flags=["-std=c++17","-ffp-contract=off","-O2"]
    if sanitize:flags=flags[:-1]+["-O1","-g","-fsanitize=address,undefined","-fno-omit-frame-pointer","-fno-pie","-no-pie"]
    includes=["-IRecast/Include","-IDetour/Include"]
    units=sorted(p.relative_to(work).as_posix() for p in work.glob("*/Source/*.cpp"))
    if len(units)!=18:raise ValueError(f"Unexpected translation units: {len(units)}")
    subprocess.run([cxx,*flags,*includes,str(HERE/"native.cpp"),*units,"-o","nav14"],cwd=work,check=True)
    manifest={"toolchain":subprocess.check_output([cxx,"--version"],text=True).splitlines()[0],
              "flags":flags,"vendor_units":units,"archive_sha256":DIGEST,"commit":COMMIT,
              "archive_bytes":len(b),"tag":"v1.6.0","archive_source":SOURCE,"driver_sha256":sha(HERE/"native.cpp")}
    (work/"build.json").write_text(json.dumps(manifest,indent=2)+"\n")
    return work/"nav14"

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--work",required=True,type=Path,help="New build directory outside the skill")
    ap.add_argument("--archive",type=Path,help="An existing, unmodified, pinned codeload archive")
    ap.add_argument("--cxx",default="g++")
    ap.add_argument("--sanitize",action="store_true")
    args=ap.parse_args()
    print(build(**vars(args)))

