"""Hugging Face Space entry point: runs the ANCHOR demo (app/anchor_demo.py) on the bundled case files."""
import os
import runpy

os.environ.setdefault("GRADIO_SERVER_NAME", "0.0.0.0")
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "app", "anchor_demo.py"), run_name="__main__")
