"""
TDSS 3.0 Optimization Module
Provides utilities for memory optimization, lazy loading, and performance monitoring.
"""

import sys
import importlib
import types
import logging
import time
import functools
import psutil
import os

logger = logging.getLogger(__name__)

class LazyLoader(types.ModuleType):
    """
    Lazily import a module, mainly to avoid pulling in large dependencies 
    like pandas, numpy, or torch until they are actually needed.
    """
    def __init__(self, local_name, parent_module_globals, name):
        self._local_name = local_name
        self._parent_module_globals = parent_module_globals
        super().__init__(name)

    def _load(self):
        """Import the module and insert it into the parent's globals."""
        module = importlib.import_module(self.__name__)
        self._parent_module_globals[self._local_name] = module
        return module

    def __getattr__(self, item):
        module = self._load()
        return getattr(module, item)

    def __dir__(self):
        module = self._load()
        return dir(module)

def memory_monitored(func):
    """Decorator to log memory usage of a function."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        process = psutil.Process(os.getpid())
        mem_before = process.memory_info().rss / 1024 / 1024  # MB
        start_time = time.time()
        
        try:
            result = func(*args, **kwargs)
            return result
        finally:
            end_time = time.time()
            mem_after = process.memory_info().rss / 1024 / 1024  # MB
            duration = end_time - start_time
            mem_diff = mem_after - mem_before
            
            # Log only if significant change or duration
            if mem_diff > 1.0 or duration > 0.5:
                logger.debug(
                    f"PERF: {func.__name__} took {duration:.3f}s, "
                    f"Mem: {mem_before:.1f}MB -> {mem_after:.1f}MB ({'+' if mem_diff >=0 else ''}{mem_diff:.1f}MB)"
                )
    return wrapper

def get_memory_usage() -> float:
    """Get current process memory usage in MB."""
    process = psutil.Process(os.getpid())
    return process.memory_info().rss / 1024 / 1024

def garbage_collect():
    """Force garbage collection and log result."""
    import gc
    mem_before = get_memory_usage()
    gc.collect()
    mem_after = get_memory_usage()
    freed = mem_before - mem_after
    if freed > 1.0:
        logger.info(f"GC: Freed {freed:.2f}MB. Current usage: {mem_after:.2f}MB")

class LatencyGuard:
    """
    NQA A16: Low Latency Optimization.
    Context manager to enforce strict latency limits (default 10ms).
    """
    def __init__(self, name: str, limit_ms: float = 10.0, strict: bool = False):
        self.name = name
        self.limit_ms = limit_ms
        self.strict = strict
        self.start_time = 0
        
    def __enter__(self):
        self.start_time = time.perf_counter()
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        end_time = time.perf_counter()
        duration_ms = (end_time - self.start_time) * 1000
        
        if duration_ms > self.limit_ms:
            msg = f"LATENCY_VIOLATION: {self.name} took {duration_ms:.2f}ms > {self.limit_ms}ms"
            if self.strict:
                logger.critical(f"NQA A16 Strict Veto: {msg}")
                raise TimeoutError(msg)
            else:
                logger.warning(f"NQA A16 Warning: {msg}")
        else:
            # Optional: Log success for very critical paths if needed
            pass
