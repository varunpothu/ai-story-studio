"""Translate workflow inputs into arguments without shell interpolation."""
import os
from pathlib import Path
from scripts.run_studio import main, REPO

def run():
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise SystemExit("This entry point is for the dedicated GitHub runner.")
    root = os.environ.get("STUDIO_DATA_DIR")
    if not root or not Path(root).is_absolute():
        raise SystemExit("Set STUDIO_DATA_DIR to an absolute persistent directory on the runner.")
    p = Path(root).resolve()
    if p == REPO or REPO in p.parents:
        raise SystemExit("Data directory must be outside the checkout.")
    action = os.environ["STUDIO_ACTION"]
    args = ["--root", str(p), "--project", os.environ.get("STUDIO_PROJECT", "fox_firefly_v1")]
    if action == "prepare-pilot":
        main(["prepare", "--pilot", *args])
    elif action == "prepare-story":
        main(["prepare", "--topic", os.environ["STUDIO_TOPIC"], "--seconds", os.environ["STUDIO_SECONDS"], *args])
    elif action == "approve":
        if os.environ.get("STUDIO_REVIEWED") != "true":
            raise SystemExit("Review media on the instance before approving.")
        main(["approve", "--asset", os.environ["STUDIO_ASSET"], "--reviewed", *args])
    elif action in ("doctor", "run", "voices", "preview", "final", "status"):
        main([action, *args])
    else:
        raise SystemExit("Unknown runner action")

if __name__ == "__main__":
    run()
