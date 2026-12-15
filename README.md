# AI Story Studio — GitHub + Own Instances

**Active workflow: no Colab, no Google Drive, no paid GPU services.** GitHub stores source, runs CPU tests and can prepare a screenplay using the existing OpenRouter secret. Your own machine/instance executes Python directly. A dedicated private self-hosted runner can trigger local stages from Actions. The original notebooks are retained only as legacy reference; do not use them.

## No dedicated GPU? Remote demo mode

A separate CPU-only client now supports public Hugging Face GPU demos for reference images, character edits, short moving clips and a soundtrack candidate. See [REMOTE_DEMO.md](REMOTE_DEMO.md) for installation, explicit free-account controls and step-by-step commands. This is preview-only: public quotas and the motion endpoint's source resolution do not meet the original premium target. No automatic downgrade or paid fallback.

## Hardware and cost

Standard hosted GitHub runners are CPU-only; do not run Wan/SDXL/ACE-Step there. The current quality-first Wan preset requires a CUDA-capable NVIDIA GPU with >=23 GiB visible VRAM and native BF16, around 32 GB system RAM (64 recommended), and substantial SSD space (200 GB recommended). These are conservative preflight checks, not guaranteed performance. Your 16 GB RAM laptop can control the project and run lightweight jobs but is not supported for this full premium preset. No paid fallback, slideshow or automatic lower-quality substitution. Existing instance charges/electricity remain your responsibility. Do not provision paid hardware.

## Local installation (one time, on suitable owned instance)

Install Python 3.11, Git, FFmpeg/ffprobe, eSpeak NG, NVIDIA drivers, CUDA-enabled PyTorch from https://pytorch.org/get-started/locally/ and uv. Use a dedicated venv; on Windows use PowerShell or WSL2 on the GPU instance (Linux preferred for ACE-Step). Confirm that ffmpeg and espeak-ng are on PATH and CUDA is available. Clone:
```sh
git clone https://github.com/varunpothu/ai-story-studio.git
cd ai-story-studio
python -m venv .venv
```
Activate .venv for your OS, install compatible CUDA-enabled torch first using the official selector, then:
```sh
python -m pip install -r requirements-instance.txt
python -m scripts.run_studio doctor
```
If you only want screenplay or diagnostics, install requirements-ci.txt and psutil rather than GPU dependencies. No models are downloaded by doctor. Heavy installation and real inference have not been validated on your hardware.

## Generate the first film (no API key needed)

```sh
python -m scripts.run_studio prepare --pilot
python -m scripts.run_studio run
```
Default project is fox_firefly_v1, stored under projects/ outside Git tracking. Inspect the embedded screenplay first. The run command stops at each quality checkpoint: reference, stills, clips, audio, upscaled. Review the corresponding files, then e.g.:
```sh
python -m scripts.run_studio approve --asset reference --reviewed
python -m scripts.run_studio run
```
Repeat for each review stage. Do not approve defective assets. For changed story or reference use a fresh project ID; delete rejected and dependent assets before rerunning. Final MP4: projects/fox_firefly_v1/output/story_4k.mp4. UHD is AI-upscaled, not native. Separate English SRT and render report are provided. Set STUDIO_DATA_DIR to another persistent path if desired. Optional STUDIO_CACHE_DIR controls ACE and Real-ESRGAN cache; set HF_HOME for Hugging Face weights. Keep model caches and projects out of Git.

For another story set OPENROUTER_API_KEY in the process environment securely (never commit it) or run the hosted Prepare Cinematic Film workflow and download its small screenplay artifact. Run prepare --project NEW_ID --topic "matching topic" --seconds 30 --screenplay /path/to/screenplay.json to import it. You can run voices separately on a CPU instance with Kokoro installed; use the same persistent project files for subsequent stages.

## Optional one-click GitHub Actions on your own instance

**Never attach a self-hosted runner to this public repository.** Change visibility to private first, restrict collaborators, use a dedicated isolated machine rather than your main laptop, and register a repository runner via Settings → Actions → Runners → New self-hosted runner. Give it the label studio-gpu. Follow GitHub's generated instructions; do not share registration tokens. The runner must already have the dependencies above and the dedicated Python environment on PATH for its service account. Configure an absolute STUDIO_DATA_DIR outside the Git checkout in that account's environment, plus cache directories. Keep it online while running. No public-facing service, network tunnel or cloud credentials needed. Review GitHub billing and block overages; set ZERO_COST_CONFIRMED=true only after verification, then STUDIO_RUNNER_ENABLED=true after security and hardware setup. The new Run on Own Instance workflow refuses to run on a public repo, or before both variables are true. It uses only manual dispatch on the default branch, one job at a time. Choose doctor, prepare-pilot, run, approve (reviewed=true only after actual inspection), etc. Output stays on the instance, not GitHub artifacts. OpenRouter secret is exposed only to the prepare-story step. GitHub runner setup and account settings require the owner, and live GPU tests remain pending.

## Hosted CPU workflows

- Validate Studio: unit tests and synthetic FFmpeg composition, no secrets or model downloads. Public standard runners are free; private runners require ZERO_COST_CONFIRMED.
- Prepare Cinematic Film: optional free-only OpenRouter screenplay, small JSON artifact with one-day retention; budget interlock required. No film rendering or notebooks. Public runs and artifacts may be visible to everyone.

Existing OpenRouter key: repository Settings → Secrets and variables → Actions → OPENROUTER_API_KEY. Never share keys or passwords in chat. Use a dedicated free-only key, no paid providers. Free quotas can stop generation. Actual account billing controls, not workflow variables, determine spending.

## Validation and scope

```sh
python -m pip install -r requirements-ci.txt
python -m unittest discover -s ai_story_studio -t . -v
python -m unittest discover -s tests -v
```
Initial six tests previously passed on GitHub; local-instance tests added. Actual AI inference, music quality and final cinematic output still need live GPU validation. Current pilot supports one main visible animal protagonist, English narration/offscreen dialogue and 10–120 seconds, with manual quality review. Visible lip-sync, multilingual dubbing and advanced multi-character animation remain future work. Check model/asset licences and child suitability before publishing. See ENGINE_NOTES.md for engine details (older notebook paths there are historical).
