import os
import zipfile
from pathlib import Path

# Base project directory
project_dir = Path(__file__).resolve().parent
output_zip = project_dir / "ai-recruitment-system.zip"

# Exclude patterns
EXCLUDE_DIRS = {"__pycache__", "venv", ".venv", "env", "node_modules", ".git", ".pytest_cache", ".idea", ".vscode"}
EXCLUDE_FILES = {".env", "recruitment.db", "ai-recruitment-system.zip"}
EXCLUDE_EXTS = {".pyc", ".pyo", ".pyd"}

print(f"Archiving project from {project_dir} to {output_zip}...")

count = 0
with zipfile.ZipFile(output_zip, "w", zipfile.ZIP_DEFLATED) as zipf:
    for root, dirs, files in os.walk(project_dir):
        # Modify dirs in-place to avoid traversing excluded directories
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        
        for file in files:
            if file in EXCLUDE_FILES:
                continue
            if any(file.endswith(ext) for ext in EXCLUDE_EXTS):
                continue
            
            full_path = Path(root) / file
            rel_path = full_path.relative_to(project_dir)
            
            zipf.write(full_path, arcname=str(rel_path))
            count += 1

print(f"Successfully created {output_zip.name} with {count} files ({output_zip.stat().st_size} bytes).")
