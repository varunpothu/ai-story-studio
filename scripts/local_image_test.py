"""Isolated CPU-only OpenVINO pilot. Does not modify production assets."""
import argparse
import os
from pathlib import Path
import shutil
import time

MODEL = "OpenVINO/LCM_Dreamshaper_v7-int8-ov"
REPO = Path(__file__).resolve().parents[1]
PROMPT = ("A realistic young red fox standing on moss in a woodland clearing at "
          "golden hour, natural wildlife photography, detailed fur, warm cinematic light")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generate", action="store_true",
                        help="Explicitly authorize model download and one local image")
    a = parser.parse_args()
    import psutil
    import openvino as ov
    free_ram = psutil.virtual_memory().available / 2**30
    free_disk = shutil.disk_usage(REPO).free / 2**30
    print("Available RAM GiB:", round(free_ram, 1), flush=True)
    print("Free project disk GiB:", round(free_disk, 1), flush=True)
    print("OpenVINO devices:", ov.Core().available_devices, flush=True)
    if free_ram < 8 or free_disk < 10:
        raise SystemExit("Preflight stopped: need 8 GiB available RAM and 10 GiB free disk. Close unused apps or free disk space. Do not bypass.")
    if not a.generate:
        print("Preflight passed. No model downloaded. Run with --generate to test one image.")
        return
    target = REPO / "projects" / "local_image_test"
    target.mkdir(parents=True, exist_ok=True)
    dest = target / "fox_test.png"
    if dest.exists():
        print("Existing test image:", dest)
        return
    os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"
    from huggingface_hub import snapshot_download
    import openvino_genai
    from PIL import Image
    print("Downloading/caching the public compressed model (about 2.3 GB).", flush=True)
    model = snapshot_download(MODEL, local_dir=target / "model", token=False, max_workers=2)
    if psutil.virtual_memory().available < 8 * 2**30:
        raise SystemExit("Memory guard stopped before loading model. Close unused apps.")
    print("Loading CPU model; one 512x512 image, four denoising steps.", flush=True)
    started = time.monotonic()
    pipe = openvino_genai.Text2ImagePipeline(model, "CPU", INFERENCE_NUM_THREADS=4)
    result = pipe.generate(PROMPT, width=512, height=512, num_inference_steps=4,
                           num_images_per_prompt=1, rng_seed=42, guidance_scale=8.0)
    temp = target / "fox_test.tmp.png"
    Image.fromarray(result.data[0]).save(temp)
    temp.replace(dest)
    print("Saved local test image:", dest, flush=True)
    print("Load + generation seconds:", round(time.monotonic()-started, 1))

if __name__ == "__main__":
    main()
