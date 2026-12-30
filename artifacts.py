"""Restore the Phase 8A runtime by manifest hash, never by stale absolute Kaggle paths."""
from pathlib import Path,PurePosixPath
import hashlib,json,os,shutil,zipfile

def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(8*1024*1024),b""):h.update(b)
    return h.hexdigest()
def safe(s):
    q=PurePosixPath(s)
    need(not q.is_absolute() and ".." not in q.parts and "\\" not in s,f"Unsafe artifact path {s}")
    return q
def dataset(input_root,slug):
    options=sorted({p for p in Path(input_root).rglob(slug) if p.is_dir()})
    need(len(options)==1,f"Attach exactly one {slug}; found {options}")
    return options[0]
def find_root(input_root,override=None):
    if override:
        p=Path(override);return p
    direct=[]
    for p in Path(input_root).rglob("artifact_manifest.json"):
        try:
            if json.loads(p.read_text()) .get("phase")=="8A": direct.append(p.parent)
        except (OSError,ValueError):pass
    if direct:
        need(len(direct)==1,f"Multiple Phase 8A manifests: {direct}")
        return direct[0]
    zips=list(Path(input_root).rglob("BioEvidence_Phase_08A_Checkpoint.zip"))
    need(len(zips)==1,f"Attach Phase 8A checkpoint, found {zips}")
    return zips[0]
class Source:
    def __init__(self,p):
        self.path=Path(p); self.z=None
        if self.path.is_file():
            self.z=zipfile.ZipFile(self.path)
            self.members=self.z.namelist()
        else:need(self.path.is_dir(),f"Missing source {p}")
    def close(self):
        if self.z:self.z.close()
    def find(self,rel):
        safe(rel)
        if self.z:
            matches=[m for m in self.members if m==rel or m.endswith("/"+rel)]
            need(len(matches)<=1,f"Ambiguous archive member: {rel}")
            if matches:safe(matches[0]);return matches[0]
        else:
            p=self.path/rel
            if p.is_file():return p
        return None
    def read(self,member):
        return self.z.read(member) if self.z else Path(member).read_bytes()
    def materialize(self,member,dest):
        dest=Path(dest);dest.parent.mkdir(parents=True,exist_ok=True)
        temp=dest.with_suffix(dest.suffix+".tmp")
        if temp.exists() or temp.is_symlink():temp.unlink()
        if self.z:
            size=self.z.getinfo(member).file_size
            need(shutil.disk_usage(dest.parent).free>size+100_000_000,f"Not enough disk for {dest.name}")
            with self.z.open(member) as f,temp.open("wb") as out:shutil.copyfileobj(f,out,8*1024*1024)
        else:temp.symlink_to(Path(member).resolve())
        os.replace(temp,dest)

def source_file(input_root,slug,rel):
    """Return Source+member from a named dataset. Caller closes Source."""
    base=dataset(input_root,slug)
    paths=[p for p in base.rglob(PurePosixPath(rel).name) if p.is_file() and
           (p.relative_to(base).as_posix()==rel or p.as_posix().endswith("/"+rel))]
    if paths:
        need(len(paths)==1,f"Ambiguous {slug}/{rel}")
        return Source(base),paths[0]
    found=[]
    for p in base.rglob("*.zip"):
        with zipfile.ZipFile(p) as z:
            for m in z.namelist():
                if m==rel or m.endswith("/"+rel):safe(m);found.append((p,m))
    need(len(found)==1,f"Missing/ambiguous {slug}/{rel}; found {found}")
    return Source(found[0][0]),found[0][1]

def prepare(input_root,out,checkpoint=None):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    bundle=Source(find_root(input_root,checkpoint))
    try:
        member=bundle.find("artifact_manifest.json")
        need(member is not None,"No Phase 8A manifest inside checkpoint")
        manifest=json.loads(bundle.read(member))
        need(manifest.get("phase")=="8A" and manifest.get("schema_version")==1 and
             manifest.get("status")=="CORE_ARTIFACTS_VALIDATED","Finish all Phase 8A CPU tests before Phase 8B.")
        need(len(manifest.get("model_smoke",[]))==5 and all(r["status"]=="PASS" for r in manifest["model_smoke"]),
             "Phase 8A model smoke tests not complete")
        # Runtime + evaluator + benchmark labels (isolated from the engine).
        required={"data/corpus.jsonl","data/claims_dev.jsonl","config/locked_policy.json",
            "config/phase3_config.json","config/phase5_config.json","metadata/authority_original_observed.json",
            "indexes/document_ids.npy","indexes/bm25_index.npz","indexes/bm25_vocabulary.json","indexes/medcpt_articles.faiss"}
        files=manifest["files"]
        need(len({r["target"] for r in files})==len(files),"Duplicate manifest targets")
        for name in ("query_encoder","cross_encoder","rationale","label"):
            for suffix in ("config.json","tokenizer_config.json","special_tokens_map.json"):
                required.add(f"models/{name}/{suffix}")
            required.add(f"models/{name}/"+("model.safetensors" if name=="query_encoder" else "pytorch_model.bin"))
            for suffix in (("vocab.json","merges.txt") if name in ("rationale","label") else ("vocab.txt","tokenizer.json")):
                required.add(f"models/{name}/{suffix}")
        need(required<={r["target"] for r in files},f"Manifest missing {required-{r['target'] for r in files}}")
        audit=[]
        for r in files:
            target=r["target"];safe(target)
            if target not in required and not target.startswith(("reference/","metadata/","models/query_encoder/","models/cross_encoder/","models/rationale/","models/label/")):continue
            dest=out/target
            if dest.is_file() and dest.stat().st_size==r["bytes"] and sha(dest)==r["sha256"]:
                audit.append({"target":target,"sha256":r["sha256"],"status":"REUSED_VERIFIED"});continue
            # Archive paths include BioEvidence_Phase_08A/ prefix; extracted root does not.
            m=bundle.find(target)
            if m is not None:bundle.materialize(m,dest)
            else:
                need(r["kind"]=="weight" and r.get("dataset") and r.get("source_relative"),f"Checkpoint missing {target}")
                src,mem=source_file(input_root,r["dataset"],r["source_relative"])
                try:src.materialize(mem,dest)
                finally:src.close()
            need(dest.stat().st_size==r["bytes"] and sha(dest)==r["sha256"],f"Size/hash mismatch: {target}")
            audit.append({"target":target,"sha256":r["sha256"],"status":"VERIFIED"})
            print("VERIFIED",target,flush=True)
        (out/"artifact_manifest.json").write_text(json.dumps(manifest,indent=2))
        (out/"runtime_integrity.json").write_text(json.dumps(audit,indent=2))
        return manifest,audit
    finally:bundle.close()

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--input-root",required=True);p.add_argument("--out",required=True);p.add_argument("--checkpoint")
    a=p.parse_args();prepare(a.input_root,a.out,a.checkpoint)
