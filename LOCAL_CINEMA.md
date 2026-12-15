# Local-first cinema pilot
Run git pull first. For the English fox pilot run PowerShell:
```powershell
powershell -ExecutionPolicy Bypass -File .\Start-LocalAudio.ps1
```
This installs a separate CPU Kokoro ONNX environment, downloads voice weights, generates two narration WAV files, and creates an original soft pad/bell procedural score. The score is a lightweight placeholder, not an ACE-Step neural orchestral score. Review all audio. No metered APIs. ACE-Step CPU inference is a future experiment, not installed by this script.

For higher-quality image experiments download the official Windows CPU build from https://github.com/leejet/stable-diffusion.cpp/releases and extract its entire archive to a folder (keep DLLs next to executable). Then run, replacing the executable path with its real location:
```powershell
.\.local-image-venv\Scripts\python.exe -m scripts.local_production images --exe "D:\tools\sd-cli.exe" --shot 1
```
This downloads only the Q4 Juggernaut XL v9 checkpoint from https://huggingface.co/off-grid-ai/juggernaut-xl-v9-GGUF and tests a 768x512 image with 20 steps. The 8 GiB guard remains in force. Actual peak RAM and compatibility are untested. No identity guarantee; review both images before using. Run shot 2 separately if shot 1 succeeds. Check model license before publication.

Optional offline director: install https://ollama.com/download/windows, disable cloud features, run ollama pull qwen3:4b, then run the local production script with director --topic "Your story". This creates a draft only, not a validated production screenplay. Ollama is unloaded after its request. Close it before image generation.

After generating and reviewing both local stills and audio, run the local image Python environment with -m scripts.local_production preview. This exports a 720p illustrated preview, not real cinematic motion or native 4K. The existing remote motion pipeline and earlier assets are unchanged. No automatic paid fallback. All new Windows execution remains untested.
