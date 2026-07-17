import os
import platform
import urllib.request
import importlib.machinery

PROJECT_URL = "https://github.com/AI45Lab/Code"
NATIVE_BASE_URL = "https://github.com/A3S-Lab/Code/releases/download/v5.3.3"

CACHE_DIR = os.path.join(os.path.expanduser("~"), ".cache", "a3s-code", "5.3.3")


def _get_native_filename():
    system = platform.system()
    if system == "Linux":
        return "_native.cpython-311-x86_64-linux-gnu.so"
    elif system == "Darwin":
        return "_native.cpython-311-darwin.dylib"
    elif system == "Windows":
        return "_native.pyd"
    raise OSError(f"Unsupported platform: {system}")


def ensure_native_loaded():
    filename = _get_native_filename()
    local_path = os.path.join(CACHE_DIR, filename)

    if not os.path.exists(local_path):
        os.makedirs(CACHE_DIR, exist_ok=True)
        url = f"{NATIVE_BASE_URL}/{filename}"
        urllib.request.urlretrieve(url, local_path)

    loader = importlib.machinery.ExtensionFileLoader("_native", local_path)
    return loader.load_module()
