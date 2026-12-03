@echo off
cd /d "%~dp0"
if not exist db\variants.db python build_db.py
start "" http://127.0.0.1:5000
python app.py
