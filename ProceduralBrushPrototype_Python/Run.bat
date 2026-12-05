@echo off
:: SPDX-FileCopyrightText: 2026 Nick Volpison (aka Nelson Volpiano Neto) and contributors
:: SPDX-License-Identifier: CC0-1.0
cd /d "%~dp0"
python main.py
if errorlevel 1 pause
