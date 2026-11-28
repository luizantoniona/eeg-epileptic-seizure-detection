"""
TensorFlow settings that must be set before TensorFlow is imported by the training modules.
"""

import os

os.environ["TF_GPU_ALLOCATOR"] = "cuda_malloc_async"
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
