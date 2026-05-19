# -*- mode: python ; coding: utf-8 -*-

import sys
from pathlib import Path

from PyInstaller.utils.hooks import copy_metadata, collect_data_files, collect_submodules

_project_root = Path('.').resolve()

_streamlit_imports = collect_submodules('streamlit')

a = Analysis(
    ['launcher.py'],
    pathex=[str(_project_root)],
    binaries=[],
    datas=[
        ('main.py', '.'),
        ('config.py', '.'),
        ('launcher.py', '.'),
        ('pages', 'pages'),
        ('src', 'src'),
        ('.streamlit', '.streamlit'),
        ('data', 'data'),
        ('requirements.txt', '.'),
    ] + copy_metadata('streamlit') + collect_data_files('streamlit'),
    hiddenimports=[
        'streamlit',
        'jieba',
        'openai',
        'httpx',
        'PyPDF2',
        'docx',
        'reportlab',
        'openpyxl',
        'matplotlib',
        'matplotlib.backends.backend_agg',
        'tiktoken',
        'langchain_text_splitters',
        'langchain_community',
        'pydantic',
        'pydantic_core',
        'certifi',
        'dotenv',
        'lxml',
        'urllib3',
        'charset_normalizer',
        'idna',
        'h11',
        'httpcore',
        'sniffio',
        'anyio',
    ] + _streamlit_imports,
    hookspath=[],
    runtime_hooks=[],
    excludes=['torch', 'tensorflow', 'numpy.random', 'scipy', 'sympy', 'sentence_transformers'],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='AI智能组卷系统',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=True,
    target_arch=None,
    icon=None,
)
