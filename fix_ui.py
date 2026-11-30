import os
import re

ui_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui")

for filename in os.listdir(ui_dir):
    if filename.endswith(".ui"):
        filepath = os.path.join(ui_dir, filename)
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()

        # Ubah enum Qt 6 (Class::Enum::Value) menjadi format PyQt5 (Class::Value)
        fixed_content = re.sub(
            r"([A-Za-z0-9_]+)::[A-Za-z0-9_]+::([A-Za-z0-9_]+)",
            r"\1::\2",
            content,
        )

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(fixed_content)
        print(f"Berhasil dikonversi: {filename}")