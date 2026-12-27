"""Runs Blender with the given arguments, one instance at a time for all jobs of the queue."""
import fcntl, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
with open(os.path.join(ROOT, "art/prototype/out/blender.lock"), "w") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    sys.exit(subprocess.run(["/Applications/Blender.app/Contents/MacOS/Blender", *sys.argv[1:]], cwd=ROOT).returncode)
