# AI Story Studio — Cinematic cloud pilot

This is a self-contained, staged Google Colab notebook and Python source, not a deployed web application. It targets original photorealistic fantasy children's storytelling, initially English, with one main animal character, narrator/offscreen dialogue, full-motion five-second shots, an instrumental score and AI-upscaled 4K delivery. No paid Google AI or OpenRouter models are needed. No local GPU is used.

## Start here
1. Create a dedicated key at https://openrouter.ai/settings/keys. Use an account/workspace with no purchased credits and no paid/BYOK providers. Never send your key to anyone or store it in Drive.
2. Open https://colab.research.google.com/ and upload `AI_Story_Studio.ipynb` (File > Upload notebook). Choose a hosted GPU runtime, not local runtime, and do not buy compute units.
3. In Colab's Secrets panel (key icon), add `OPENROUTER_API_KEY` and allow notebook access. Mount Google Drive when prompted. You do not need a Google Cloud project or billing account.
4. Run the cells in sequence. Set a topic and project ID, then inspect each approval stage. Default pilot: 30 seconds, six five-second shots, Wan 2.2. For a small diagnostic run use 10 seconds and a new ID. Do not run all cells blindly: the review gates ask for explicit approval.
5. Final video: `MyDrive/AI_Story_Studio/<project_id>/output/story_4k.mp4`; subtitles: `english.srt`. The report documents resolution and missing optional SFX. Review the exported film before publishing.

## Resource limits
The premium Wan preset requires a BF16-capable GPU with approximately 24 GB VRAM (23 GiB preflight); enough host RAM and disk are also necessary. Such GPUs may not be offered free. The preflight is conservative, not a guarantee. If your assigned GPU is a T4, the notebook stops the Wan stage. LTX is an explicitly selectable alternative with a different visual quality profile, not an automatic downgrade; start a separate project to try it. Free notebook quotas, download time and runtime resets are real constraints. Free cloud resources are not a permanent API service. This build does not automatically switch providers or run unattended.

Stages save complete files atomically. Run the notebook from the start after a reset using the same project ID and unchanged configuration. Rejected images or clips can be regenerated with the supplied seed controls; remove dependent artifacts and re-review them. If you edit a screenplay after generating dependent files, start a fresh project or invalidate the affected downstream assets first. Large weights are cached only in temporary cloud storage; avoid storing them on Drive. Check free disk/Drive quota before a long run.

Music uses ACE-Step's separate `uv` environment and open model downloads. If its setup fails, stop and report the error. Alternatively, you may deliberately supply your own approved, properly licensed full-length instrumental `music/score.wav`; this is not an automatic substitute. Optional sound effects use WAV files placed in the project's `sfx/` folder (e.g. birds.wav, wind.wav); missing effects are reported. No sound-effect library is bundled. Check all model/asset licenses before commercial publication: see links below.

## Validation and scope
- Actual local tests: free-only model filtering, project resume/config protection, approval hash invalidation, and FFmpeg assembly with synthetic 10-second video/audio/SFX, subtitle timing and output verification.
- AI inference, real OpenRouter credentials, Google Drive mounting, GPU memory use, ACE-Step setup, and end-to-end quality have NOT been tested on a live Colab runtime. The notebook uses documented interfaces, but dependency changes or model access can still require fixes. Do not assume production readiness.
- 4K is neural upscaling plus resizing, not native 4K. Frame-wise upscaling can introduce flicker; review the output. No automatic identity/vision scoring, automatic lip-sync, multiple visible-character control, web dashboard, Telugu/Hindi dubbing or Kaggle adapter in this pilot. These are later integrations. Child-safety and commercial rights require human review.
- No timing guarantees. Neural generation and per-frame enhancement can take hours, especially on limited GPUs. Rendering, models and outputs do not consume your laptop's resources beyond the browser.

## References / licences to review
- https://openrouter.ai/pricing — rate limits and free variants
- https://openrouter.ai/docs/api/api-reference/models/get-models — live model catalogue
- https://research.google.com/colaboratory/faq.html — runtime availability and policies
- https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0 — image weights / licence
- https://huggingface.co/h94/IP-Adapter — character reference adapter
- https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B-Diffusers — premium animation model
- https://huggingface.co/Lightricks/LTX-Video — alternate animation model / licence
- https://huggingface.co/hexgrad/Kokoro-82M — narration
- https://github.com/ACE-Music/ACE-Step-1.5/blob/main/docs/en/INFERENCE.md — score engine
- https://github.com/xinntao/Real-ESRGAN — neural upscaler
- https://ffmpeg.org/ — final composition
