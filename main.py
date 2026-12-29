"""HyperCoach uygulamasını başlatır. VS Code'da bu dosyayı açıp F5'e basın."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from hypercoach.gui import main  # noqa: E402  (önce src yolu eklenmeli)

if __name__ == "__main__":
    main()
