"""Привязка системных вызовов к строкам исходного кода.

Вход  -- вывод `strace -f -k -o FILE ...` (стек вызовов после каждого вызова).
Кадры, попавшие в исследуемую программу, переводятся в «функция файл:строка»
через llvm-symbolizer; вызовы с одинаковым путём суммируются.

    codemap.py TRACE БИНАРНИК[=ФАЙЛ_С_СИМВОЛАМИ] ...

Печатаются DEPTH ближайших к вызову кадров программы.
"""
import collections, os, re, subprocess, sys

DEPTH = 3
trace, bins = sys.argv[1], {}
for a in sys.argv[2:]:
    path, _, dbg = a.partition("=")
    bins[os.path.basename(path)] = dbg or path

FRAME = re.compile(r"^ > (\S+?)\((.*?)\) \[0x([0-9a-f]+)\]")
CALL = re.compile(r"^(?:\d+ +)?(?:<\.\.\. )?(\w+)(?:\(| resumed)")
cache = {}

def resolve(name, addr):
    """Цепочка «функция файл:строка», включая встроенные (inline) функции."""
    key = (name, addr)
    if key not in cache:
        # в стеке лежит адрес возврата, сам вызов -- на байт раньше
        out = subprocess.run(["llvm-symbolizer", "-C", "-f", "-i", "-e", bins[name], hex(addr - 1)],
                             capture_output=True, text=True, check=True).stdout.split("\n")
        cache[key] = []
        for func, loc in zip(out[::2], out[1::2]):
            # кадры системных заголовков (stdio2.h, STL) и crt-код без строк пропускаем
            if not loc or loc.startswith("/usr/include") or "/c++/" in loc or loc.startswith("??"):
                continue
            func = re.sub(r"\(anonymous namespace\)::|\[abi:\w+\]", "", func)
            func = (re.sub(r"[(<].*", "", func).split() or [func])[-1]
            cache[key].append(f"{func} {os.path.basename(loc).split(':')[0]}:{loc.split(':')[-2]}")
    return cache[key]

calls, cur = [], None
for line in open(trace, errors="replace"):
    m = FRAME.match(line)
    if m and cur:
        cur[1].append((os.path.basename(m[1]), m[2], int(m[3], 16)))
        continue
    m = CALL.match(line)
    cur = None
    if m:
        cur = (m[1], [], line)
        calls.append(cur)

stat = collections.OrderedDict()
for name, frames, line in calls:
    if not frames:                      # половина «<unfinished ...>» или exit
        continue
    path, lib = [], ""
    for mod, sym, addr in frames:
        if mod in bins:
            path += resolve(mod, addr)
        elif not path:
            lib = f"{mod.split('.so')[0]}:{sym.split('+')[0]}".rstrip(":")
    key = (name, lib, " <- ".join(path[:DEPTH]) or "(вне кода программы)")
    stat[key] = stat.get(key, 0) + 1
for (name, lib, path), n in stat.items():
    print(f"{n:5d}  {name:16s} {lib:32s} {path}")
print(f"{sum(stat.values()):5d}  всего")
