#!/usr/bin/env python3
"""Gather information about a command-line tool and propose a build.py tuple.

Used by `cmdinfo add NAME`: gathers from the man page, `command -v`, the tool's
--version output and the GitHub repo (gh api or the web), prints a proposed
tuple for confirmation, and on yes appends it to the rows list in build.py.
Rebuild afterwards with ~/cmddb/rebuild.sh so the tuple reaches the database.
"""
import os, re, shutil, subprocess, sys

BUILD_PY = os.path.expanduser("~/cmddb/build.py")


def sh(cmd, **kw):
    """Run a command, return (returncode, stdout+stderr text). Never raises."""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=kw.pop("timeout", 30), **kw)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        return 1, str(e)


def man_sections(name):
    """Return (synopsis, description) text from the man page, or ('', '')."""
    rc, path = sh(["man", "-w", name])
    if rc != 0 or not path.strip():
        return "", ""
    rc, txt = sh(["man", path.strip()])
    synopsis, desc = "", ""
    m = re.search(r"(?ms)^\s*SYNOPSIS\s*\n(.*?)(?=^\s*[A-Z][A-Z ]+\s*$)", txt)
    if m:
        synopsis = " ".join(m.group(1).split())
    m = re.search(r"(?ms)^\s*DESCRIPTION\s*\n(.*?)(?=^\s*[A-Z][A-Z ]+\s*$)", txt)
    if m:
        desc = " ".join(m.group(1).split())
        # keep it to a paragraph or two
        paras = [p for p in re.split(r"\n\s*\n", m.group(1)) if p.strip()]
        if paras:
            desc = " ".join(paras[0].split())
    return synopsis, desc


def man_examples(name):
    """Example command lines from the man page's EXAMPLES section, at most 5.

    Looks for lines starting with '$ ' inside an EXAMPLES section; falls back to
    the SYNOPSIS line. Returns a list of strings (no '$ ' prefix)."""
    rc, path = sh(["man", "-w", name])
    if rc != 0 or not path.strip():
        return []
    rc, txt = sh(["man", path.strip()])
    if rc != 0 or not txt.strip():
        return []
    ex = []
    m = re.search(r"(?ms)^\s*EXAMPLES\s*\n(.*?)(?=^\s*[A-Z][A-Z ]+\s*$)", txt)
    if m:
        for line in m.group(1).splitlines():
            s = line.strip()
            # '$ cmd' (fd style) or an indented line starting with the command name
            if s.startswith("$ "):
                cmd = s[2:].strip()
            elif s.startswith(name + " ") or s == name:
                cmd = s
            else:
                continue
            if cmd and cmd not in ex:
                ex.append(cmd)
            if len(ex) >= 5:
                break
    if not ex:
        m = re.search(r"(?ms)^\s*SYNOPSIS\s*\n(.*?)(?=^\s*[A-Z][A-Z ]+\s*$)", txt)
        if m:
            for line in m.group(1).splitlines():
                s = line.strip()
                if s.startswith(name) or s.startswith(f"{name} "):
                    ex.append(s)
                    break
    return ex[:5]


# GNU packages whose source is mirrored on GitHub (org/repo), for tools that
# live at gnu.org rather than having their own project repo.
GNU_MIRRORS = {
    "find": "Distrotech/findutils", "xargs": "Distrotech/findutils",
    "locate": "Distrotech/findutils",
    "ls": "coreutils/coreutils", "cat": "coreutils/coreutils",
    "mv": "coreutils/coreutils", "cp": "coreutils/coreutils",
    "rm": "coreutils/coreutils", "mkdir": "coreutils/coreutils",
    "diff": "coreutils/coreutils", "sort": "coreutils/coreutils",
    "wc": "coreutils/coreutils", "head": "coreutils/coreutils",
    "tail": "coreutils/coreutils", "du": "coreutils/coreutils",
    "df": "coreutils/coreutils", "date": "coreutils/coreutils",
    "echo": "coreutils/coreutils", "printf": "coreutils/coreutils",
    "sleep": "coreutils/coreutils", "touch": "coreutils/coreutils",
    "bash": "mirror/bash", "sh": "mirror/bash",
}


def guess_repo(name):
    """Return (repo_url, how) for the tool's GitHub repo, or ('', '')."""
    # 0. known GNU package mirrors (xargs, locate, ls, ...)
    if name in GNU_MIRRORS:
        return f"https://github.com/{GNU_MIRRORS[name]}", f"GNU mirror ({GNU_MIRRORS[name]})"
    # 1. gh search, authenticated
    rc, out = sh(["gh", "search", "repos", name, "--limit", "5", "--json", "fullName,description,stargazersCount"])
    if rc == 0 and out.strip().startswith("["):
        import json
        try:
            repos = json.loads(out)
        except Exception:
            repos = []
        # prefer an exact name match, then most stars
        exact = [r for r in repos if r["fullName"].split("/")[-1].lower() == name.lower()]
        if exact:
            return f"https://github.com/{exact[0]['fullName']}", "gh search (exact name match)"
    # 2. guess common orgs
    for org in ("sharkdp", "junegunn", "BurntSushi", "bootandy", "ajeetdsouza", "dandavison"):
        rc, _ = sh(["gh", "api", f"repos/{org}/{name}", "--jq", ".html_url"])
        if rc == 0 and _ and "github.com" in _:
            return _.strip(), f"guessed github.com/{org}/{name}"
    return "", ""


def fetch_readme_para(url):
    """Fetch the README first prose paragraph for a repo URL, or ''."""
    m = re.match(r"https://github\.com/([^/]+)/([^/]+?)(?:\.git)?/?$", url or "")
    if not m:
        return ""
    path = f"{m.group(1)}/{m.group(2)}"
    for fn in ("README.md", "readme.md", "README.rst", "README"):
        rc, txt = sh(["curl", "-fsL", "--max-time", "20",
                      f"https://raw.githubusercontent.com/{path}/HEAD/{fn}"])
        if rc == 0 and txt.strip():
            # first prose paragraph of >= 25 chars, stripped of markdown and HTML
            md = re.sub(r"(?m)^#.*$", "", txt)
            for para in re.split(r"\n\s*\n", md):
                p = " ".join(para.split())
                p = re.sub(r"<[^>]+>", " ", p)                    # drop HTML tags
                p = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", p)   # [text](url) -> text
                p = re.sub(r"[`*_>\[\]()]", "", p)
                p = re.sub(r"^https?://\S+\s*", "", p)           # leading bare URL
                p = re.sub(r"\s+", " ", p).strip()
                if (len(p) >= 25 and not re.search(r"(?i)badge|license|install|copyright|screenshot"
                                                   r"|^\s*$|<|>|align=|img src", p)):
                    return p[:600]
    return ""


def py_quote(s):
    """Return a Python string literal for s, escaping as needed."""
    if "'" in s and '"' not in s:
        return f"'{s}'"
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def ask(prompt, default=""):
    """input() that treats EOF (Ctrl-D) as 'take the default' instead of crashing.
    Returns None on EOF when default is None (loop prompts)."""
    try:
        return input(prompt)
    except EOFError:
        print()
        return None if default is None else default


def main():
    if len(sys.argv) != 2 or not re.fullmatch(r"[A-Za-z0-9_.+-]+", sys.argv[1]):
        print("usage: add_tool.py NAME   (NAME must be a plain command name)", file=sys.stderr)
        return 2
    name = sys.argv[1]

    # Duplicate check
    if os.path.exists(BUILD_PY):
        src = open(BUILD_PY).read()
        if re.search(rf'\n\s*\(\s*"{re.escape(name)}"\s*,', src):
            print(f"build.py already has a tuple for '{name}'. Edit it by hand or remove the old one first.", file=sys.stderr)
            return 1

    print(f"Gathering information about '{name}' (man page, --version, GitHub)...", file=sys.stderr)
    binname = shutil.which(name)
    rc, ver = sh([binname or name, "--version"], timeout=10)
    ver_line = ver.strip().splitlines()[0] if ver.strip() else ""

    synopsis, desc = man_sections(name)
    print(f"  man page: {'found' if synopsis or desc else 'not found'}", file=sys.stderr)
    man_ex = man_examples(name)
    if man_ex:
        print(f"  man EXAMPLES: {len(man_ex)} found", file=sys.stderr)
    repo, how = guess_repo(name)
    print(f"  GitHub repo: {repo or 'not found'} ({how})" if repo else "  GitHub repo: not found", file=sys.stderr)
    readme_para = fetch_readme_para(repo) if repo else ""
    if readme_para:
        print("  README paragraph: fetched", file=sys.stderr)

    one_liner = ""
    if desc:
        one_liner = desc.split(". ")[0].rstrip(".") + "."
    elif synopsis:
        one_liner = f"See man {name}: {synopsis[:80]}"
    if not one_liner:
        one_liner = ask(f"No description found for '{name}'. One-line summary: ").strip()

    if man_ex:
        print("\nExamples found in the man page:")
        for e in man_ex:
            print(f"  {e}")
        use = ask("Use these? [Y/n] ").strip().lower()
        if use in ("", "y", "yes"):
            lines = man_ex
        else:
            lines = []
    else:
        lines = []
    if not lines:
        print("Example commands, one per line; type 'done' on its own line to finish:")
        while True:
            line = ask("", None)
            if line is None:
                break
            line = line.strip()
            if line.lower() in ("done", "end", "quit"):
                break
            if line:
                lines.append(line)
    examples = "\\n".join(lines)   # stored in build.py as the escape \n, like the existing tuples

    if not repo:
        repo = ask("GitHub URL (blank to leave empty): ").strip()

    desc_final = readme_para or desc or ask("Description paragraph: ").strip()

    print("\n--- Proposed tuple for build.py ---")
    print(f'("{name}", {py_quote(one_liner)},')
    print(f' {py_quote(desc_final)},')
    print(f' {py_quote(examples)},')
    print(f' {py_quote(repo)})   # source: {how or "manual"}' + (f", version: {ver_line}" if ver_line else ""))
    print("-----------------------------------")
    if binname:
        print(f"installed: yes ({binname}); no bin override needed in installed.py")
    else:
        print(f"installed: NO ({name} not on PATH)")

    ans = ask("Append to build.py? [y/N] ").strip().lower()
    if ans != "y":
        print("Aborted; build.py unchanged.")
        return 1

    with open(BUILD_PY) as f:
        src = f.read()
    m = re.search(r"\n\]\n", src)
    if not m:
        print("Could not find the end of the rows list in build.py; not modified.", file=sys.stderr)
        return 1
    tuple_src = (f'\n("{name}", {py_quote(one_liner)},\n'
                 f' {py_quote(desc_final)},\n'
                 f' {py_quote(examples)},\n'
                 f' {py_quote(repo)}),')
    src = src[:m.start()] + tuple_src + src[m.start():]
    with open(BUILD_PY, "w") as f:
        f.write(src)
    print(f"Appended to {BUILD_PY}. Now run: ~/cmddb/rebuild.sh")
    return 0


if __name__ == "__main__":
    sys.exit(main())