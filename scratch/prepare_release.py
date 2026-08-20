import os
import sys
import zipfile
import shutil
import subprocess
from pathlib import Path

def get_dir_size(path: Path) -> int:
    return sum(f.stat().st_size for f in path.glob('**/*') if f.is_file())

def clean_pycache_and_temp(root: Path):
    print("Cleaning cache folders and temp files...")
    
    # 1. Clear JSON reports in reports/ folder
    reports_dir = root / "reports"
    if reports_dir.exists():
        for item in reports_dir.iterdir():
            if item.is_file() and item.suffix == ".json" and item.name.startswith("audit_report_"):
                print(f"Deleting report file: {item.name}")
                item.unlink()
                
    # 2. Clear log files in logs/
    logs_dir = root / "logs"
    if logs_dir.exists():
        for item in logs_dir.iterdir():
            if item.is_file():
                print(f"Emptying log file: {item.name}")
                with open(item, "w") as f:
                    f.write("")
                    
    # 3. Recursively delete pycache, pytest_cache, vscode, idea, venv, node_modules
    patterns_to_delete = [
        "**/__pycache__",
        "**/.pytest_cache",
        "**/.vscode",
        "**/.idea",
        "**/.venv",
        "**/node_modules"
    ]
    for pattern in patterns_to_delete:
        for folder in list(root.glob(pattern)):
            if folder.is_dir():
                print(f"Deleting directory: {folder}")
                shutil.rmtree(folder, ignore_errors=True)
            elif folder.is_file():
                print(f"Deleting file: {folder}")
                folder.unlink()

def ensure_dependencies(root: Path):
    req_file = root / "requirements.txt"
    print("Checking requirements.txt...")
    if req_file.exists():
        with open(req_file, "r") as f:
            content = f.read()
        
        updated = False
        if "psutil" not in content:
            print("Adding psutil to requirements.txt")
            content += "\npsutil>=5.9.0"
            updated = True
        if "httpx" not in content:
            print("Adding httpx to requirements.txt")
            content += "\nhttpx>=0.24.0"
            updated = True
            
        if updated:
            with open(req_file, "w") as f:
                f.write(content.strip() + "\n")

def recreate_and_seed_db(root: Path):
    db_file = root / "database" / "cloud_sentinel.db"
    if db_file.exists():
        print(f"Deleting existing database file to reset seed: {db_file}")
        db_file.unlink()
        
    print("Running database/seed.py to initialize a clean seeded SQLite database...")
    env = os.environ.copy()
    env["PYTHONPATH"] = str(root)
    res = subprocess.run([sys.executable, str(root / "database" / "seed.py")], env=env, capture_output=True, text=True)
    if res.returncode != 0:
        print("[FAIL] Database seeding failed:")
        print(res.stderr)
        sys.exit(1)
    print("[PASS] Database seeded successfully.")

def run_tests(root: Path):
    print("Running unit test suite to verify code correctness...")
    env = os.environ.copy()
    env["PYTHONPATH"] = str(root)
    res = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "testing"], env=env, capture_output=True, text=True)
    if res.returncode != 0:
        print("[FAIL] Test suite failed:")
        print(res.stderr)
        sys.exit(1)
    print("[PASS] All unit and integration tests completed successfully.")
    print(res.stdout)

def generate_zip(root: Path, zip_path: Path):
    print(f"Packaging project into ZIP file: {zip_path.name}...")
    
    # Exclude list for the zip archive
    exclude_prefixes = [
        str(root / ".venv"),
        str(root / "node_modules"),
        str(root / ".vscode"),
        str(root / ".idea"),
        str(root / ".pytest_cache"),
        str(zip_path) # Exclude the zip archive itself
    ]
    
    file_count = 0
    total_uncompressed_size = 0
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for file_path in root.glob('**/*'):
            # Check if this file is within any excluded directory
            str_path = str(file_path)
            is_excluded = False
            for prefix in exclude_prefixes:
                if str_path.startswith(prefix):
                    is_excluded = True
                    break
                    
            if is_excluded:
                continue
                
            # Skip directories, write only files
            if file_path.is_file():
                # Avoid zipping cache folders
                if "__pycache__" in str_path or ".pytest_cache" in str_path:
                    continue
                    
                rel_path = file_path.relative_to(root)
                zipf.write(file_path, rel_path)
                file_count += 1
                total_uncompressed_size += file_path.stat().st_size
                
    print(f"[PASS] Project packaged successfully. Zipped {file_count} files.")
    return file_count, total_uncompressed_size

def print_project_structure(root: Path):
    print("\n--- Project Structure ---")
    structure_lines = []
    
    def walk_dir(path: Path, prefix=""):
        # Sort files/dirs for consistent tree output
        entries = sorted(list(path.iterdir()), key=lambda e: (not e.is_dir(), e.name))
        
        # Filter entries to display cleanly (exclude hidden, pycache, venv, node_modules)
        exclude_dirs = [".venv", "node_modules", ".vscode", ".idea", "__pycache__", ".git", ".pytest_cache"]
        filtered_entries = [
            e for e in entries 
            if e.name not in exclude_dirs and not e.name.startswith(".")
        ]
        
        for idx, entry in enumerate(filtered_entries):
            is_last = (idx == len(filtered_entries) - 1)
            char = "\\-- " if is_last else "|-- "
            
            if entry.is_dir():
                structure_lines.append(f"{prefix}{char}{entry.name}/")
                new_prefix = prefix + ("    " if is_last else "|   ")
                walk_dir(entry, new_prefix)
            else:
                structure_lines.append(f"{prefix}{char}{entry.name}")
                
    structure_lines.append(f"{root.name}/")
    walk_dir(root)
    for line in structure_lines:
        print(line)
    return "\n".join(structure_lines)

def main():
    workspace_root = Path("c:/Users/akash/Downloads/stitch_aura_cloud_guardian/stitch_aura_cloud_guardian").resolve()
    zip_path = workspace_root / "Cloud_Sentinel_Framework_v1.0.zip"
    
    # 1. Clean up old pycache, report files and logs
    clean_pycache_and_temp(workspace_root)
    
    # 2. Check and add dependencies (psutil and httpx)
    ensure_dependencies(workspace_root)
    
    # 3. Reset database and populate clean seeds
    recreate_and_seed_db(workspace_root)
    
    # 4. Run tests
    run_tests(workspace_root)
    
    # 5. Clean pycache again in case seed/tests compiled new pyc files
    clean_pycache_and_temp(workspace_root)
    
    # 6. Generate ZIP package
    file_count, total_uncompressed_size = generate_zip(workspace_root, zip_path)
    
    # 7. Print project structure
    tree_str = print_project_structure(workspace_root)
    
    # 8. Sizes
    zip_size_bytes = zip_path.stat().st_size
    print("\n=========================================================")
    print("RELEASE EXPORT SUMMARY")
    print("=========================================================")
    print(f"Archive Name:         {zip_path.name}")
    print(f"Location:             {zip_path}")
    print(f"Total Files Packed:   {file_count}")
    print(f"Zipped Size:          {zip_size_bytes / (1024*1024):.2f} MB ({zip_size_bytes} bytes)")
    print(f"Uncompressed Size:    {total_uncompressed_size / (1024*1024):.2f} MB ({total_uncompressed_size} bytes)")
    print("Intentionally Excluded:")
    print("  - Python Cache: __pycache__, .pytest_cache")
    print("  - Virtual Environments: .venv")
    print("  - IDE Specific settings: .vscode, .idea")
    print("  - Dependencies folder: node_modules")
    print("  - Dynamic JSON reports: reports/audit_report_*.json")
    print("=========================================================")

if __name__ == "__main__":
    main()
