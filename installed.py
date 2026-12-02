import duckdb, os, shutil

con = duckdb.connect(os.path.expanduser("~/cmddb/cmds.duckdb"))
con.execute("ALTER TABLE tools ADD COLUMN IF NOT EXISTS bin VARCHAR")
con.execute("ALTER TABLE tools ADD COLUMN IF NOT EXISTS installed BOOLEAN")
con.execute("UPDATE tools SET bin = name")
con.execute("UPDATE tools SET bin = 'rg' WHERE name = 'ripgrep'")
for name, b in con.execute("SELECT name, bin FROM tools").fetchall():
    ok = shutil.which(b) is not None
    con.execute("UPDATE tools SET installed = ? WHERE name = ?", [ok, name])
print(con.execute("SELECT name, installed FROM tools ORDER BY installed, name").fetchall())

