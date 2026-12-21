# The official vLLM v0.32.0 image for CUDA 12.9, pinned by digest, adjusted for a host driver
# that supports CUDA 12.9 but not CUDA 13 (driver 575 here).
FROM vllm/vllm-openai@sha256:bc0445dac61accbf1c3b17fbb524a71eee0b1b32f55ba45952095e3be8991c3f

# torchcodec 0.17.0 in the image is the PyPI build for CUDA 13; it fails to load and stops vLLM
# at startup. HLE sends no audio or video, and vLLM treats torchcodec as optional.
RUN pip uninstall --yes torchcodec

# On Blackwell GPUs Triton compiles with its bundled ptxas-blackwell (CUDA 13.1), whose kernels
# a CUDA 12.9 driver cannot load (segfault in cuModuleLoadData). Use the image's CUDA 12.9 ptxas.
ENV TRITON_PTXAS_BLACKWELL_PATH=/usr/local/cuda/bin/ptxas
