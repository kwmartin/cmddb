import duckdb, os, re, urllib.request

con = duckdb.connect(os.path.expanduser("~/cmddb/cmds.duckdb"))
con.execute("ALTER TABLE tools ADD COLUMN IF NOT EXISTS readme_para VARCHAR")
con.execute("ALTER TABLE tools ADD COLUMN IF NOT EXISTS readme_examples VARCHAR")

BAD = re.compile(r"curl|wget|cargo (install|binstall)|brew |apt |apt-get|pacman|snap |pip |pipx|npm |go install|sudo|dnf |yum |choco|scoop|nix|git clone|\.toml|\.yaml|\.yml|\.json|make install|winget|zypper|apk ", re.I)
GOOD = re.compile(r"usage|example|quick|getting started|basic|how to|synopsis|demo|tour", re.I)

def get(path):
    for fn in ("README.md", "readme.md", "Readme.md", "README.rst", "README"):
        u = f"https://raw.githubusercontent.com/{path}/HEAD/{fn}"
        try:
            with urllib.request.urlopen(u, timeout=15) as r:
                return r.read().decode("utf-8", "replace")
        except Exception:
            continue
    return None

def strip_md(s):
    s = re.sub(r"\[([^\]]*)\]\(([^)]*)\)", lambda m: m.group(1) or m.group(2), s)
    return re.sub(r"<[^>]+>", "", s)

def first_para(md):
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)
    md = re.sub(r"```.*?```", "", md, flags=re.S)
    for blk in re.split(r"\n\s*\n", md):
        b = blk.strip()
        if re.match(r"^(#|!|\[!|<|\||-|\*|>|\+|\d+\.|=|~|Why\b)", b):
            continue
        b = re.sub(r"\s+", " ", strip_md(b)).strip()
        if len(b) >= 25:
            return b[:1200]
    return None

def examples(md, names):
    blocks = [(m.start(), m.end(), m.group(1)) for m in re.finditer(r"```[^\n]*\n(.*?)```", md, flags=re.S)]
    incode = lambda p: any(s <= p < e for s, e, _ in blocks)
    heads = [(m.start(), m.group(1).strip()) for m in re.finditer(r"(?m)^#{1,6}\s+(.*)$", md) if not incode(m.start())]
    cands = []
    for s, e, c in blocks:
        c = "\n".join(c.strip().splitlines()[:12])
        if not any(n in c for n in names) or BAD.search(c):
            continue
        h = ""
        for hp, ht in heads:
            if hp < s:
                h = ht
        cands.append((0 if GOOD.search(h) else 1, s, strip_md(re.sub(r"(?m)^\$ ", "", c))))
    cands.sort(key=lambda t: (t[0], t[1]))
    out = [c for _, _, c in cands[:4]]
    return "\n\n".join(out) if out else None

for name, url, b in con.execute("SELECT name, url, bin FROM tools").fetchall():
    path = url.replace("https://github.com/", "")
    md = get(path)
    if md is None:
        # Not an error: the tool has no fetchable GitHub README (e.g. a GNU
        # package whose home is gnu.org). The hand-written description and
        # examples in build.py are used instead (cmdinfo about/ex fall back).
        print("skip", name, "(no GitHub README; using hand-written text)")
        continue
    p = first_para(md)
    e = examples(md, {name, b})
    con.execute("UPDATE tools SET readme_para=?, readme_examples=? WHERE name=?", [p, e, name])
    print("ok", name, "para" if p else "NOPARA", "ex" if e else "NOEX")

