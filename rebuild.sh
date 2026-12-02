#!/bin/bash
set -e
PY=~/cmddb/venv/bin/python
$PY ~/cmddb/build.py
$PY ~/cmddb/installed.py
$PY ~/cmddb/fetch_readmes.py
duckdb ~/cmddb/cmds.duckdb < ~/cmddb/fixes.sql
