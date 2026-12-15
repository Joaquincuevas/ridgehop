import subprocess
import sys


def test_link_imports_without_rasterio():
    subprocess.run(
        [sys.executable, "-c", "import sys; sys.modules['rasterio'] = None; import ridgehop.link"],
        check=True,
    )
