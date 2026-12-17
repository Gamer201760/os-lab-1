"""Сводная матрица «системный вызов x программа» из выводов strace -c."""
import sys, pathlib
inc = pathlib.Path(sys.argv[1])
cols = [("nano", "count_nano.txt"), ("ЛР2", "count_c2.txt"), ("ЛР3", "count_c3.txt"),
        ("ЛР4", "count_c4.txt"), ("ЛР5\\,№1", "count_c5a.txt"), ("ЛР5\\,№2", "count_c5b.txt"),
        ("ЛР6--8", "count_c68.txt")]
def parse(p):
    d, inside = {}, False
    for line in p.read_text().splitlines():
        if line.startswith("------"):
            inside = not inside; continue
        f = line.split()
        if inside and len(f) >= 5 and f[-1] != "total":
            d[f[-1]] = int(f[3])
    return d
data = [parse(inc / f) for _, f in cols]
groups = [
 ("Процессы и потоки", ["execve", "clone", "clone3", "wait4", "prctl", "getpid", "getppid"]),
 ("Память", ["mmap", "munmap", "mprotect", "brk", "madvise", "ftruncate"]),
 ("Файлы и каталоги", ["openat", "close", "read", "write", "pread64", "fstat", "newfstatat", "access", "unlink", "getcwd", "readlink", "fsync", "fcntl", "dup2"]),
 ("Межпроцессное взаимодействие", ["pipe2", "socket", "bind", "listen", "connect", "accept4", "sendto", "recvfrom", "eventfd2"]),
 ("Сигналы", ["rt_sigaction", "rt_sigprocmask", "rt_sigsuspend", "rt_sigreturn", "kill"]),
 ("Ожидание и синхронизация", ["pselect6", "poll", "epoll_wait", "futex", "clock_nanosleep"]),
 ("Терминал", ["ioctl"]),
]
out = []
out.append("\\begin{longtable}{|l|" + "r|" * len(cols) + "}")
cap = "\\caption{Число вызовов по программам (\\texttt{strace -f -c}); «--»~-- вызова нет}\\\\ \\hline"
head = "\\thead{Вызов} & " + " & ".join("\\multicolumn{1}{c|}{\\cellcolor{gray!20}\\textbf{%s}}" % n for n, _ in cols) + " \\\\ \\hline"
out += [cap, head, "\\endfirsthead", "\\hline " + head, "\\endhead"]
for g, names in groups:
    out.append("\\multicolumn{%d}{|l|}{\\textit{%s}} \\\\ \\hline" % (len(cols) + 1, g))
    for n in names:
        cells = [str(d[n]) if n in d else "--" for d in data]
        out.append("\\texttt{%s} & %s \\\\ \\hline" % (n.replace("_", "\\_"), " & ".join(cells)))
tot = [str(sum(d.values())) for d in data]
uniq = [str(len(d)) for d in data]
out.append("\\textbf{Всего вызовов} & " + " & ".join(tot) + " \\\\ \\hline")
out.append("\\textbf{Разных вызовов} & " + " & ".join(uniq) + " \\\\ \\hline")
out.append("\\end{longtable}")
print("\n".join(out))
