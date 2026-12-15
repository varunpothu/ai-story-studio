# Intel laptop local image pilot

This isolated test uses the OpenVINO LCM Dreamshaper INT8 model on the CPU, not CUDA. No paid API calls. The model download is approximately 2.3 GB. The pilot requires at least 8 GiB currently available RAM and 10 GiB free project disk space. Close unused applications. The guard reduces risk but cannot guarantee that the laptop will not run out of memory.

In VS Code PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\Start-LocalImageTest.ps1
```

The first command installs a separate local image environment and checks hardware. It does not download model weights. If preflight passes:

```powershell
powershell -ExecutionPolicy Bypass -File .\Start-LocalImageTest.ps1 -Generate
```

One 512x512 test image is saved under projects/local_image_test/fox_test.png. It does not alter the existing remote project or ensure the same character identity. CPU-first is intentional; do not force the integrated GPU or increase resolution until tested. This is not video generation, not a 4K quality test, and not validated on the laptop yet. Read upstream model license and restrictions before publication.

Model: https://huggingface.co/OpenVINO/LCM_Dreamshaper_v7-int8-ov
Runtime: https://docs.openvino.ai/2026/openvino-workflow-generative/inference-with-genai.html
