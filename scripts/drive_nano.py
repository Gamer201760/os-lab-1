import os, pty, sys, time, fcntl, termios, struct
out, extra = sys.argv[1], sys.argv[2:]   # extra -- доп. ключи strace, например -k
pid, fd = pty.fork()
if pid == 0:
    os.environ["TERM"] = "xterm-256color"
    os.execvp("strace", ["strace", *extra, "-f", "-s", "64", "-C", "-o", out, "nano", "--ignorercfiles", "note.txt"])
fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
def drain(t):
    end = time.time() + t
    while time.time() < end:
        try:
            import select
            r, _, _ = select.select([fd], [], [], 0.1)
            if r: os.read(fd, 65536)
        except OSError: return
drain(1.5)
for chunk in [b"\x1b[F", b"Hello", b" from nano"]:   # End, typing
    os.write(fd, chunk); drain(0.3)
os.write(fd, b"\x0f"); drain(0.5)    # ^O write out
os.write(fd, b"\r"); drain(0.8)      # confirm filename
os.write(fd, b"\x18"); drain(1.0)    # ^X exit
os.waitpid(pid, 0)
