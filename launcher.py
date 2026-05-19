"""桌面启动器 — 启动 Streamlit 并自动打开浏览器"""

import sys
import os
import subprocess
import threading
import webbrowser
import time
import shutil
import urllib.request


def main():
    if getattr(sys, 'frozen', False):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))

    work_dir = os.getcwd()
    os.makedirs(os.path.join(work_dir, "data", "output"), exist_ok=True)
    os.makedirs(os.path.join(work_dir, "data", "uploads"), exist_ok=True)

    src_cfg = os.path.join(base, ".streamlit")
    dst_cfg = os.path.join(work_dir, ".streamlit")
    if os.path.isdir(src_cfg):
        if os.path.isdir(dst_cfg):
            shutil.rmtree(dst_cfg, ignore_errors=True)
        shutil.copytree(src_cfg, dst_cfg)

    env = os.environ.copy()
    env["STREAMLIT_CLIENT_SHOW_SIDEBAR_NAVIGATION"] = "false"
    env["STREAMLIT_SERVER_HEADLESS"] = "true"
    env["STREAMLIT_GLOBAL_DEVELOPMENT_MODE"] = "false"

    port = 8501
    script = os.path.join(base, "main.py")
    frozen = getattr(sys, 'frozen', False)

    if frozen:
        os.environ.update(env)

        def open_browser_when_ready():
            for _ in range(30):
                time.sleep(1)
                try:
                    r = urllib.request.urlopen(
                        f"http://localhost:{port}/_stcore/health"
                    )
                    if r.status == 200:
                        break
                except Exception:
                    pass
            webbrowser.open(f"http://localhost:{port}")

        threading.Thread(target=open_browser_when_ready, daemon=True).start()

        try:
            from streamlit.web.bootstrap import run as st_run
            st_run(
                script, False,
                [],
                {
                    "server.port": port,
                    "server.headless": True,
                    "browser.serverAddress": "localhost",
                    "global.developmentMode": False,
                },
            )
        except Exception:
            import traceback
            log = os.path.join(work_dir, "error.log")
            with open(log, "w", encoding="utf-8") as f:
                traceback.print_exc(file=f)
            webbrowser.open(f"file:///{log}")
    else:
        ready = threading.Event()

        def run_streamlit():
            subprocess.Popen(
                [sys.executable, "-m", "streamlit", "run", script,
                 "--server.port", str(port),
                 "--server.headless", "true",
                 "--browser.serverAddress", "localhost"],
                cwd=work_dir,
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            for _ in range(30):
                time.sleep(1)
                try:
                    r = urllib.request.urlopen(
                        f"http://localhost:{port}/_stcore/health"
                    )
                    if r.status == 200:
                        ready.set()
                        break
                except Exception:
                    pass

        t = threading.Thread(target=run_streamlit, daemon=True)
        t.start()

        ready.wait(timeout=40)
        if ready.is_set():
            webbrowser.open(f"http://localhost:{port}")
        else:
            webbrowser.open(f"http://localhost:{port}")

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
