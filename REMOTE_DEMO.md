# Remote demo mode — no local GPU or notebook service

This is a **limited full-motion prototype**, not a replacement for the premium native generation target. The public Wan 2.2 14B distilled demo limits input/output dimensions to approximately 832×480 landscape and 16 FPS. It cannot guarantee cinematic quality or native HD/4K. The application labels the result as a demo preview and does not automatically perform a 4K export. The existing premium path remains unchanged and requires a suitable GPU instance.

## Free usage and privacy

Hugging Face Spaces have shared GPU quotas, queues, outages and changing interfaces. See https://huggingface.co/docs/hub/en/spaces-api-endpoints . Use anonymous access or a free account with no payment method and no paid credit balance. Never use paid inference endpoints or buy quota. The script makes one generation request per invocation; no retries or account rotation. If a quota or endpoint error occurs, stop. Only submit original fictional prompts and images you are allowed to share; public Space operators process them. Never send personal data. The APIs below were identified from public app source; live generation has not been validated.

## Windows menu launcher

After installing Git and Python 3.11, clone the repository and open a PowerShell window in its folder. Run `powershell -File .\\Start-RemoteStudio.ps1`. The launcher installs only lightweight remote dependencies and provides a numbered menu for each generation and review stage. FFmpeg and optional CPU TTS still need installation as described below. If PowerShell execution policy blocks scripts, use the Python commands below instead of changing global security policy.

## Windows or Linux

On the laptop install Git, Python 3.11, FFmpeg/ffprobe and eSpeak NG (for optional narration). Clone or pull the repository. Create a virtual environment and activate it, then:
```
python -m pip install -r requirements-remote.txt
python -m scripts.run_studio prepare --pilot --project fox_remote_v1
python -m scripts.remote_studio inspect --inspect-stage reference
```
The inspection prints the current endpoint schema and does not generate assets. No CUDA or heavyweight model is installed. Run one stage at a time and inspect each result. The following examples are intentionally explicit:
```
python -m scripts.remote_studio reference --allow-public-demo
python -m scripts.run_studio approve --project fox_remote_v1 --asset reference --reviewed
python -m scripts.remote_studio still --shot 1 --allow-public-demo
python -m scripts.remote_studio still --shot 2 --allow-public-demo
python -m scripts.run_studio approve --project fox_remote_v1 --asset stills --reviewed
python -m scripts.remote_studio clip --shot 1 --allow-public-demo
python -m scripts.remote_studio clip --shot 2 --allow-public-demo
python -m scripts.run_studio approve --project fox_remote_v1 --asset clips --reviewed
python -m scripts.remote_studio music --allow-public-demo
```
For a free account token, store STUDIO_HF_TOKEN securely in your process environment and append --free-account to the remote commands, only after verifying that your account cannot incur charges. The unauthenticated quota may be too small for music or image editing. Do not commit tokens.

For CPU narration, install CPU PyTorch using the official selector, then pip install kokoro soundfile; run:
```
python -m scripts.run_studio voices --project fox_remote_v1
python -m scripts.run_studio approve --project fox_remote_v1 --asset audio --reviewed
python -m scripts.remote_studio preview
```
Approve only after inspecting real files. Output: projects/fox_remote_v1/output/remote_demo_preview.mp4. The preview is scaled to 1280×720, not native 720p. Music/voice quality and motion require human review. Existing assets are retained between runs. No paid fallback. There is no promise that the free allowance is enough for a complete film in one day.

## Endpoints

- Reference: https://huggingface.co/spaces/black-forest-labs/FLUX.1-schnell
- Reference edits: https://huggingface.co/spaces/Qwen/Qwen-Image-Edit (50 steps, 240-second published GPU reservation, prompt rewriting disabled). Restored after the accelerated public demo returned repeated server errors. This original endpoint produced shot 1 in the Windows pilot; subsequent requests require sufficient free quota. Existing assets are preserved.
- Motion: https://huggingface.co/spaces/zerogpu-aoti/wan2-2-fp8da-aoti-faster
- Music candidate: https://huggingface.co/spaces/timefractal/ACE-Step-Turbo-Music-Gen

The community music Space and all remote endpoints can change or stop. Do not bypass their restrictions. The earlier premium local route is the only configured neural 4K path; it remains blocked on machines without sufficient GPU and RAM. A free, fast, high-end native video service has not been verified.
