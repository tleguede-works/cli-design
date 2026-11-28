#!/usr/bin/env python3
import sys, os, shutil, time

def main():
    if len(sys.argv) < 3:
        print("usage: backup.py SRC DEST [--password PW] [--clean]")
        sys.exit(0)
    src, dest = sys.argv[1], sys.argv[2]
    pw = None
    if "--password" in sys.argv:
        pw = sys.argv[sys.argv.index("--password") + 1]
    print("\033[32mStarting backup\033[0m")
    if not os.path.isdir(src):
        print("Error: source not found")
        sys.exit(0)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    target = os.path.join(dest, "backup-" + stamp)
    shutil.copytree(src, target)
    print("Backed up %s to %s" % (src, target))
    if "--clean" in sys.argv:
        for d in sorted(os.listdir(dest))[:-3]:
            shutil.rmtree(os.path.join(dest, d))
            print("deleted " + d)
    print("done")

main()
