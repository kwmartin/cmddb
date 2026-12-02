# cmddb: a small database of useful command-line tools

## What this is

This project keeps a short list of useful Unix command-line tools, that is,
programs you run by typing their name in a terminal (for example `rg`, a fast
text search, or `dust`, which shows what is using disk space). For each tool it
stores a one-line summary of what the tool does, a paragraph describing it, and
some example commands you can copy.

The information is kept in a database file, `~/cmddb/cmds.duckdb`. (Throughout
this document, `~` means your home directory, so `~/cmddb` is the folder
`cmddb` inside your home directory.) The file is a DuckDB database. DuckDB is a
small database program that stores everything in a single file, much like a
spreadsheet file, and lets you search it with SQL, the standard language for
asking a database questions.

Inside the database there is one table, called `tools`. A table is like a
spreadsheet sheet: each row describes one tool, and each column holds one kind of
information about it. The columns are:

| Column            | What it holds |
|-------------------|---------------|
| `name`            | The tool's name, for example `ripgrep`. Each name appears only once. |
| `one_liner`       | A one-line summary, written by hand. |
| `description`     | A paragraph describing the tool, written by hand from memory and not checked. |
| `examples`        | Example commands, written by hand from memory and not checked. |
| `url`             | The address of the tool's page on GitHub, the website where its source code is published. |
| `bin`             | The command you actually type to run the tool. Usually the same as `name`, but not always: the tool `ripgrep` is run by typing `rg`. |
| `installed`       | `true` if that command is installed on this computer, otherwise `false`. |
| `readme_para`     | A paragraph copied automatically from the tool's README, the introduction file that almost every GitHub project has. |
| `readme_examples` | Example commands copied automatically from the README, or written by you as corrections (see "Correcting wrong or missing information" below). |

The README columns are usually more reliable than the hand-written ones,
because they come from the tool's own authors.

## Looking up a tool

The everyday way to read the database is the `cmdinfo` command. Type one of the
following in a terminal, replacing `NAME` with a tool's name as it appears in
the `name` column:

- `cmdinfo list` shows every tool with its one-line summary and whether it is
  installed.
- `cmdinfo missing` shows only the tools that are not installed yet.
- `cmdinfo about NAME` shows the paragraph taken from the tool's README. If
  there is none, it shows the hand-written paragraph instead.
- `cmdinfo ex NAME` shows the example commands taken from the README. If
  there are none, it shows the hand-written examples instead.
- `cmdinfo all NAME` shows everything stored for the tool: every column of its
  row, each under its own heading, wrapped to fit the terminal (at most 100
  characters wide).
- `cmdinfo help` explains these commands. Typing `cmdinfo` alone, or a command
  it does not know, prints a one-line reminder of them.

For example, `cmdinfo ex jq` prints examples of using `jq`, a tool for reading
JSON files.

To see the hand-written text when a README version exists, use harlequin
(next section), for example
`SELECT description, examples FROM tools WHERE name = 'jq';`.

`cmdinfo` only reads the database; it never changes it.

## Searching the database with harlequin

If you want to search across all tools, use `harlequin`, a program that lets
you type SQL questions and see the answers in your terminal. Open the database
with:

    harlequin ~/cmddb/cmds.duckdb

Then type a question in SQL and run it. For example, this lists every tool
whose description mentions JSON (`ILIKE` means "matches, ignoring upper and
lower case", and `%` stands for any text):

    SELECT name, one_liner FROM tools WHERE description ILIKE '%json%';

harlequin cuts long text short in its results and makes copying awkward
(holding Shift while dragging with the mouse sometimes works). To read a tool's
full text, use `cmdinfo` instead.

Close harlequin before changing the database (see the next sections). DuckDB
allows only one program at a time to change a database file, so if harlequin
is open, the scripts below fail.

## How the database is built

You never edit the database file directly. Instead, it is rebuilt from scratch
by the script `~/cmddb/rebuild.sh`, which runs four steps in order:

1. `build.py` deletes the `tools` table and creates it again from a list of
   tools written inside `build.py` itself. This fills only the first five
   columns (`name` to `url`).
2. `installed.py` adds the `bin` and `installed` columns by checking which
   commands exist on this computer.
3. `fetch_readmes.py` downloads each tool's README from GitHub (this needs an
   internet connection) and fills `readme_para` and `readme_examples`.
4. The corrections in `fixes.sql` are applied last, so that they replace
   whatever the automatic steps produced.

Because step 1 deletes everything, always run the whole `rebuild.sh`, never
`build.py` on its own. If you run `build.py` alone, the database is left with
only five columns, and `cmdinfo list` fails with an error saying that column
`installed` was not found.

To rebuild, close harlequin and type:

    ~/cmddb/rebuild.sh

It prints `ok NAME para ex` for each tool whose README
was read. `NOPARA` means no paragraph was found, and `NOEX` means no examples
were found. In either case you can supply the missing text yourself (see
below).

## Adding a tool

1. Open `~/cmddb/build.py` in a text editor. It contains a list called `rows`,
   with one entry per tool. Copy an existing entry and paste it just before
   the line containing only `]`, which closes the list. Then change its five
   parts, which are, in order: the name, the one-line summary, the paragraph,
   the examples, and the GitHub address. In the examples, separate commands
   with `\n`, which means "new line". An entry looks like this:

       ("dust", "Disk usage viewer, a more intuitive du with bar graphs.",
        "dust is a Rust replacement for du that shows ...",
        "dust\ndust -d 2 /var\ndust -n 20 ~",
        "https://github.com/bootandy/dust"),

2. If the command you type to run the tool differs from its name (as `rg`
   differs from `ripgrep`), open `~/cmddb/installed.py` and add a line next to
   the existing ripgrep line, for example:

       con.execute("UPDATE tools SET bin = 'batcat' WHERE name = 'bat'")

3. Close harlequin and run `~/cmddb/rebuild.sh`.
4. Check the result with `cmdinfo about NAME` and `cmdinfo ex NAME`.

## After installing a tool

The `installed` column is only updated when a script checks it. After you
install a tool, update it by running the whole rebuild:

    ~/cmddb/rebuild.sh

You can also run just the check, which is faster and needs no internet, but you
must then reapply your corrections yourself, because only `rebuild.sh` does
that automatically:

    ~/cmddb/venv/bin/python ~/cmddb/installed.py
    duckdb ~/cmddb/cmds.duckdb < ~/cmddb/fixes.sql

The same applies to downloading the READMEs again on their own with
`~/cmddb/venv/bin/python ~/cmddb/fetch_readmes.py`: follow it with the
`duckdb` line above.

(`~/cmddb/venv` is a private copy of Python with the DuckDB library installed;
the scripts must be run with it, as shown.)

## Correcting wrong or missing information

The automatic download sometimes picks the wrong paragraph, finds no examples,
or picks installation instructions instead of examples. You fix these by
adding lines to `~/cmddb/fixes.sql`. Because that file is applied at the end of
every rebuild, your corrections are never lost.

Each correction is one line in SQL. To replace a tool's README paragraph:

    UPDATE tools SET readme_para = 'Your corrected paragraph.' WHERE name = 'dust';

To replace its examples, join the lines with `|| chr(10) ||`. Here `||` joins
two pieces of text and `chr(10)` is a line break:

    UPDATE tools SET readme_examples = 'dust -d 2' || chr(10) || 'dust -n 20 ~' WHERE name = 'dust';

Text in SQL is written between single quotes. If the text itself contains a
single quote, write it twice: `'jq ''.name'' file.json'` stores
`jq '.name' file.json`.

After editing `fixes.sql`, apply it with `~/cmddb/rebuild.sh`, or, more
quickly, with just:

    duckdb ~/cmddb/cmds.duckdb < ~/cmddb/fixes.sql

`fixes.sql` already contains examples for zellij, eza, tldr, jq, duf and tmux,
whose READMEs had no usable examples.

If the hand-written examples are wrong, edit that tool's entry in `build.py`
and rebuild. `cmdinfo ex` shows them whenever there are no README examples.

## When the same mistake affects many tools

If the download picks the wrong text for many tools, the rules in
`~/cmddb/fetch_readmes.py` can be adjusted. Near the top are two lists of
words, written as regular expressions (search patterns):

- `BAD` lists words that mark a block of code as installation or settings
  rather than usage, such as `apt`, `brew` or `cargo install`. Blocks
  containing them are skipped.
- `GOOD` lists words in section headings, such as "usage" or "example". Code
  under such headings is preferred.

At most four blocks of examples are kept per tool, and each is cut to its first
12 lines. After changing the rules, run `~/cmddb/rebuild.sh`.

If a README could not be downloaded at all, check the GitHub address in
`build.py`. The script tries the file names `README.md`, `readme.md`,
`Readme.md`, `README.rst` and `README` on the project's main branch.

## Setting it up on a new computer

The project must live in the folder `~/cmddb`, because the scripts and the
`cmdinfo` command have that folder name written into them and will not work
from anywhere else. First copy the project from GitHub into that folder with
git, the version-control program (this needs git installed and an internet
connection):

    git clone https://github.com/kwmartin/cmddb ~/cmddb

The database file `cmds.duckdb` is not stored on GitHub; the setup below
creates it.

Then run `~/cmddb/setup.sh` once. It creates the private Python copy in
`~/cmddb/venv` (deleting any old one first), installs DuckDB and harlequin, and
makes the `cmdinfo` command available by linking it into `~/.local/bin`, a
folder where your shell looks for commands. If it warns that `~/.local/bin` is
not on your PATH (the list of folders your shell searches for commands), add
that folder to it. It finishes by running `rebuild.sh`; add `--no-rebuild` to
skip that step. If it reports that `python3-venv` is missing, install it with
`sudo apt install python3-venv` and run it again.

## Known problems

- The hand-written summaries, paragraphs and examples in `build.py` were
  written from memory and have not been checked.
- Downloading a README occasionally fails because the connection times out.
  Running the rebuild again usually fixes it.
- On Ubuntu, the tool `bat` may be installed under the name `batcat`.
  `installed.py` looks only for `bat`. On this computer both names exist.
- `cmdinfo` places the tool name directly into its SQL question, so a name
  containing a quote character breaks it. Do not give tools such names.

## Files in ~/cmddb

| File               | Purpose |
|--------------------|---------|
| `cmds.duckdb`      | The database. |
| `build.py`         | The list of tools; step 1 of the rebuild. |
| `installed.py`     | Checks which tools are installed; step 2. |
| `fetch_readmes.py` | Downloads the READMEs; step 3. |
| `fixes.sql`        | Your corrections; step 4. |
| `rebuild.sh`       | Runs steps 1 to 4 in order. |
| `cmdinfo`          | The lookup command. |
| `setup.sh`         | One-time setup on a new computer. |
| `venv/`            | The private Python copy used by the scripts. |
| `CLAUDE.md`        | Notes for the Claude Code assistant; not needed for normal use. |
