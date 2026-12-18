"""Run from a dedicated clean clone, with Git authentication configured locally.
A failed push stops rather than retrying stale simulated decisions.
"""
import subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def git(*args,check=True):return subprocess.run(["git",*args],cwd=ROOT,check=check,text=True,capture_output=True)
def main():
    while True:
        if git("status","--porcelain").stdout.strip():raise RuntimeError("Use a clean dedicated checkout; no automatic reset.")
        git("pull","--ff-only","origin","main")
        import sys
        subprocess.run([sys.executable,str(ROOT/"tools/wolf-runtime/runner.py"),"--source","thinkpad"],cwd=ROOT,check=True)
        git("add","content/wolves-runtime.json")
        if git("diff","--cached","--quiet",check=False).returncode:
            git("commit","-m","Record ThinkPad Wolf paper cycle")
            git("push","origin","HEAD:main")
        time.sleep(1800)
if __name__=="__main__":main()
