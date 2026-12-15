# AI Story Studio — Cinematic Cloud Edition

Quality-first, English children's storytelling: original screenplay, a reference-conditioned photorealistic animal hero, full-motion shots, realistic synthetic narration, instrumental score, audio mixing and AI-upscaled UHD delivery. No local heavy processing or paid model fallback.

**Status:** integrated pilot; six local tests pass. GitHub-hosted Actions and real AI/GPU inference have not yet been run. Native 4K, movie-studio quality, instant production and unlimited free GPU access are not guaranteed.

## One-time GitHub setup

1. Create a **private** repository named `ai-story-studio` in your GitHub account. Add a README when creating it to initialize `main`. Grant the ChatGPT GitHub connection access to this repository if you want the assistant to commit the files. Alternatively upload the contents of this archive (including the hidden `.github` directory) yourself using GitHub Desktop or Git. Do not upload the ZIP as a single file if you want Actions to discover the workflows.
2. Before enabling jobs, review [GitHub billing](https://github.com/settings/billing) and [Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions). Set applicable Actions/compute and storage spending controls to prevent overage, or use an account with no payment method and no paid billing arrangement. Private repositories have included allowances but additional use may be billed. GitHub's current controls govern actual charges; the repository variable below is only a user attestation, not an independent spending cap. If you cannot enforce zero paid spend, leave it unset and run the standalone Colab notebook instead.
3. Repository **Settings → Secrets and variables → Actions → Secrets → New repository secret**: name `OPENROUTER_API_KEY`; enter a dedicated key from https://openrouter.ai/settings/keys. Use a free-only account/workspace with no paid credits or paid/BYOK providers. Never put keys in source, workflow inputs, notebook cells, Drive, or chat.
4. Under **Settings → Secrets and variables → Actions → Variables**, create repository variable `ZERO_COST_CONFIRMED` = `true` only after step 2. Check that Actions are enabled. The film-preparation workflow intentionally skips its job until this variable is true. The CI workflow can also run without the variable while the repository is public: it uses a standard free CPU runner, no API keys, and no uploaded artifacts or caches. If the repository becomes private, CI again requires the variable. No schedules, paid GPU runners, or large render artifacts are configured.

## Create a film

1. In repository **Actions → Validate Studio → Run workflow**, run the tests. No key is needed for this workflow. Pushes to `main` that change production code also trigger checks when enabled.
2. In **Actions → Prepare Cinematic Film → Run workflow**, enter the story idea, duration (start at 10 seconds), and `wan` engine (quality-first default). Leave the optional model ID empty for catalogue-based selection of a free model. The workflow validates zero-price catalogue entries, requests an explicitly free model with provider price caps, generates the screenplay, and produces a small self-contained notebook. It does not make paid fallback calls.
3. Open the finished run, download the `cinematic-film-notebook` artifact, and unzip. Artifact retention is one day. Do not include sensitive personal information in story ideas; workflow inputs, logs and artifacts may be visible to anyone when the repository is public; keep original unpublished story ideas out of public runs.
4. Open https://colab.research.google.com/ in your browser, upload `AI_Story_Studio.ipynb`, choose a **hosted GPU** runtime, not a local runtime, and run cells in order. Authorize Drive when prompted. This generated notebook already contains the screenplay, so it does not need your OpenRouter key in Colab. The ordinary `AI_Story_Studio.ipynb` in the repository also works independently of Actions and reads the key from Colab Secrets.
5. Approve the story, hero, cinematic keyframes, full-motion shots, soundtrack and upscaled footage at the indicated stages. The notebook saves each completed asset to Drive. If disconnected, restart the same notebook with the same project ID to resume; no automatic free-cloud switching is promised.
6. Final output: `MyDrive/AI_Story_Studio/film-<run-id>/output/story_4k.mp4` with `english.srt` and `render_report.json`. Preview and review before publication.

## Why Actions + Colab?

GitHub Actions standard hosted runners are CPU-based; GPU larger runners cost money even for public repositories. Actions therefore runs unit tests and the lightweight OpenRouter director only. Colab runs SDXL/IP-Adapter, Wan or explicitly chosen LTX, Kokoro, ACE-Step, Real-ESRGAN and FFmpeg. No remote-runner workaround, always-on free API server or quota bypass is provided. The premium Wan stage stops if a suitable roughly 24 GB BF16 GPU is unavailable. Free Colab does not guarantee that hardware. The user must start the GPU notebook and approve the stages. No automatic substitution with slideshows or lower quality. See [Engine notes](ENGINE_NOTES.md) for scope, licensing and recovery.

## Repository contents

- `.github/workflows/ci.yml` — automated checks on free public standard CPU runners, with the spending interlock retained for private repositories
- `.github/workflows/prepare-film.yml` — manual screenplay and portable GPU notebook workflow
- `scripts/prepare_notebook.py` — regenerates notebook from current engine source, embeds validated screenplay as data, never embeds credentials
- `ai_story_studio/studio.py` — model selection, project state, image/video/voice/music/upscale/composition code
- `ai_story_studio/music_worker.py` — isolated ACE-Step integration
- `ai_story_studio/test_studio.py`, `tests/test_handoff.py` — tests
- `AI_Story_Studio.ipynb` — standalone Colab notebook
- `requirements-ci.txt` — lightweight test/director dependencies (no GPU model downloads)

## Development and validation

On a Linux CI runner with FFmpeg/ffprobe installed:

```sh
python -m pip install -r requirements-ci.txt
python -m unittest discover -s ai_story_studio -t . -v
python -m unittest discover -s tests -v
python -m scripts.prepare_notebook --template-only --output AI_Story_Studio.ipynb
```

The six tests cover zero-price model filters, synthetic media composition and subtitle timing, approval invalidation, project resume, notebook generation/compilation and workflow budget guards. The code has not been executed against live OpenRouter, GitHub Actions or Colab GPU services. Workflow action versions and Python dependencies must be reviewed periodically; model weights and ACE-Step upstream may change. A production release requires real pilot validation, security/dependency review, and human assessment of quality and child suitability.

## Known limitations

The current pilot is one main visible animal protagonist, narrator/offscreen dialogue, 10–120 seconds. Multi-character control, automated vision inspection, visible lip-sync, multilingual voices, longer films and the permanent browser dashboard are not implemented. Optional sound effects require licensed WAV assets. The first output will determine whether quality is acceptable; 4K is upscaled, not native. There is no guarantee of free GPU availability or render time. Do not purchase compute units if staying at zero budget.
