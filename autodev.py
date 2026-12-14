#!/usr/bin/env python3
"""Safe, local-first autonomous developer for AI CREATOR HUB. Ollama is free/local."""
from __future__ import annotations
import argparse, json, os, re, subprocess, sys, urllib.error, urllib.request
from datetime import datetime
from pathlib import Path

MAX_CONTEXT, MAX_PATCH = 70000, 45000
BLOCKED = {".git","node_modules","dist","build",".next",".venv","coverage"}
BLOCKED_FILES = {".env",".env.local",".env.production",".npmrc","id_rsa","id_ed25519"}
ALLOWED = {".ts",".tsx",".js",".jsx",".mjs",".css",".scss",".html",".json",".md",".mdx",".sql",".py",".yml",".yaml",".toml"}
SYSTEM = """You are the senior engineer for AI CREATOR HUB, a business-grade Arabic RTL AI creator platform. Balanced priorities, free-first budget. Respect AGENTS.md and existing architecture. Make small tested changes. Never invent live integrations or expose/edit secrets. Never publish, deploy, push, merge, send messages, purchase, or change production. Return ONLY JSON with keys summary, patch, done, needs_human, human_reason, next_step. patch must be a standard unified git diff. No binary files, deletions, renames, secrets, or shell commands. Do not claim tests passed; the runner checks them. Set needs_human for credentials, paid services, permissions, production changes, or owner decisions. done=true only after implementation and passing checks are reported back."""
def run(cmd,cwd,timeout=180):
    try:
        p=subprocess.run(cmd,cwd=cwd,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout,check=False)
        return p.returncode,p.stdout[-12000:]
    except (FileNotFoundError,subprocess.TimeoutExpired) as e: return 127,str(e)
def git(repo,*args):
    c,o=run(["git",*args],repo,45)
    if c: raise RuntimeError(f"git {' '.join(args)} failed: {o}")
    return o.strip()
def allowed_path(name):
    p=Path(name.replace("\\","/")); n=name.replace("\\","/")
    return not p.is_absolute() and ".." not in p.parts and not any(x in BLOCKED for x in p.parts) and p.name.lower() not in BLOCKED_FILES and not n.startswith((".github/workflows/","supabase/.temp/")) and p.suffix.lower() in ALLOWED
def context(repo):
    paths=git(repo,"ls-files").splitlines()
    priority=["AGENTS.md","README.md","AUTODEV.md","package.json"]
    paths.sort(key=lambda x:(priority.index(x) if x in priority else len(priority),x))
    chunks=[]; size=0
    for name in paths:
        if not allowed_path(name): continue
        f=repo/name
        if not f.is_file() or f.is_symlink() or f.stat().st_size>24000: continue
        try: block=f"\n\n===== {name} =====\n"+f.read_text(encoding="utf-8",errors="replace")
        except OSError: continue
        if size+len(block)>MAX_CONTEXT: break
        chunks.append(block); size+=len(block)
    return "".join(chunks)
def ask_ollama(model,prompt):
    base=os.getenv("OLLAMA_URL","http://localhost:11434").rstrip("/")
    body=json.dumps({"model":model,"stream":False,"format":"json","messages":[{"role":"system","content":SYSTEM},{"role":"user","content":json.dumps(prompt,ensure_ascii=False)}],"options":{"temperature":0.1}}).encode()
    req=urllib.request.Request(base+"/api/chat",data=body,headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=240) as r: data=json.loads(r.read().decode())
    except (urllib.error.URLError,TimeoutError) as e: raise RuntimeError(f"Ollama unavailable at {base}; start it and pull {model}: {e}")
    result=json.loads(data.get("message",{}).get("content","{}"))
    for k in ("summary","patch","done","needs_human","human_reason","next_step"):
        if k not in result: raise ValueError(f"Model response missing {k}")
    if not isinstance(result["patch"],str): raise ValueError("patch must be text")
    return result
def validate_patch(patch):
    if not patch.strip(): return
    if len(patch.encode())>MAX_PATCH: raise ValueError("Patch exceeds size limit")
    if re.search(r"(?i)(api[_-]?key|secret|password|private[_-]?key)\s*[:=]",patch): raise ValueError("Secret-like content detected")
    headers=re.findall(r"^diff --git a/(.+?) b/(.+?)$",patch,re.M)
    if not headers: raise ValueError("No standard git diff headers")
    for old,new in headers:
        if old!=new or not allowed_path(new): raise ValueError(f"Blocked path or rename: {new}")
    if re.search(r"^deleted file mode |^GIT binary patch",patch,re.M): raise ValueError("Deletion/binary patch disabled")
def apply_patch(repo,patch,dry):
    validate_patch(patch)
    if not patch.strip(): return
    p=subprocess.run(["git","apply","--check","-"],cwd=repo,input=patch,text=True,capture_output=True)
    if p.returncode: raise RuntimeError("git apply --check: "+p.stderr)
    if not dry:
        p=subprocess.run(["git","apply","-"],cwd=repo,input=patch,text=True,capture_output=True)
        if p.returncode: raise RuntimeError("git apply: "+p.stderr)
def checks(repo):
    package=repo/"package.json"
    if not package.exists(): return {"status":"not_run","reason":"package.json missing"}
    scripts=json.loads(package.read_text()).get("scripts",{}); results=[]
    for name,cmd in (("test",["npm","run","test","--","--run"]),("build",["npm","run","build"])):
        if name not in scripts: results.append({"name":name,"status":"skipped"}); continue
        code,out=run(cmd,repo,300); results.append({"name":name,"status":"passed" if code==0 else "failed","exit_code":code,"output":out})
        if code: return {"status":"failed","checks":results}
    passed=any(x["status"]=="passed" for x in results)
    return {"status":"passed" if passed else "not_run","checks":results}
def main():
    p=argparse.ArgumentParser(description="AI CREATOR HUB local-first autonomous developer")
    p.add_argument("--repo",required=True); p.add_argument("--task",required=True)
    p.add_argument("--model",default=os.getenv("OLLAMA_MODEL","qwen2.5-coder:7b"))
    p.add_argument("--iterations",type=int,default=5); p.add_argument("--dry-run",action="store_true")
    a=p.parse_args(); repo=Path(a.repo).expanduser().resolve()
    if not repo.is_dir(): print("Repository folder does not exist",file=sys.stderr); return 2
    try:
        git(repo,"rev-parse","--is-inside-work-tree")
        dirty=git(repo,"status","--porcelain")
        if dirty: raise RuntimeError("Working tree is not clean; commit/stash user edits first:\n"+dirty)
        original=git(repo,"branch","--show-current"); branch="autodev/"+datetime.now().strftime("%Y%m%d-%H%M%S")
        git(repo,"switch","-c",branch)
        report={"task":a.task,"branch":branch,"base_branch":original,"iterations":[],"completed":False,"pushed":False,"deployed":False}
        latest={"status":"not_run"}; previous=""
        for i in range(1,max(1,min(a.iterations,8))+1):
            proposal=ask_ollama(a.model,{"task":a.task,"iteration":i,"previous_summary":previous,"latest_checks":latest,"repository_context":context(repo)})
            print(f"[{i}] {proposal['summary']}")
            if proposal["needs_human"]:
                report["human_reason"]=proposal["human_reason"]; report["next_step"]=proposal["next_step"]; break
            patch=proposal["patch"]
            if not patch:
                report["completed"]=bool(proposal["done"] and latest["status"]=="passed"); report["next_step"]=proposal["next_step"]; break
            apply_patch(repo,patch,a.dry_run)
            if a.dry_run: report["next_step"]="Patch validated only; rerun without --dry-run."; break
            latest=checks(repo); report["iterations"].append({"iteration":i,"summary":proposal["summary"],"checks":latest}); previous=proposal["summary"]
            print("Checks:",latest["status"])
            if latest["status"]=="passed" and proposal["done"]:
                report["completed"]=True; report["next_step"]=proposal["next_step"]; break
        report["working_tree"]=git(repo,"status","--short")
        (repo/"AUTODEV_REPORT.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
        print(json.dumps(report,ensure_ascii=False,indent=2)); return 0 if report["completed"] else 1
    except Exception as e: print("ERROR:",e,file=sys.stderr); return 2
if __name__=="__main__": raise SystemExit(main())
