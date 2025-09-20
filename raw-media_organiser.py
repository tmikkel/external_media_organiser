import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

# Supported extensions
IMAGE_EXTS = [".arw", ".cr2", ".tif", ".dng", ".psd"]
VIDEO_EXTS = [".mp4", "mov"]

def is_media_file(file_path):
    return file_path.suffix.lower() in IMAGE_EXTS + VIDEO_EXTS

def get_date_taken(file_path):
    """Use file's modification time as a proxy for date taken."""
    try:
        ts = file_path.stat().st_mtime
        return datetime.fromtimestamp(ts)
    except Exception:
        return None

def safe_move(src, dest, dry_run=True):
    """Move file safely, avoiding overwrites."""
    target = dest / src.name
    counter = 1
    while target.exists():
        target = dest / f"{counter}_{src.stem}{src.suffix}"
        counter += 1

    if dry_run:
        print(f"[DRY RUN] Would move: {src} → {target}")
    else:
        shutil.move(str(src), str(target))
        print(f"Moved: {src} → {target}")

def organize_media(volume_name, dry_run=True):
    base_path = Path(f"/Volumes/{volume_name}")
    if not base_path.exists():
        print(f"❌ Volume '{volume_name}' not found at /Volumes/{volume_name}")
        return

    print(f"📂 Organizing media in {base_path} (dry_run={dry_run})")

    for root, dirs, files in os.walk(base_path, topdown=True):

        # Ignore year-only folders like "2018", "2019", etc.
        dirs[:] = [d for d in dirs if not (len(d) == 4 and d.isdigit())]

        for filename in files:
            file_path = Path(root) / filename
            if not is_media_file(file_path):
                continue

            date_taken = get_date_taken(file_path)
            if not date_taken:
                continue

            year = str(date_taken.year)
            month = str(date_taken.month).zfill(2)

            dest_folder = base_path / year / month
            if not dry_run:
                dest_folder.mkdir(parents=True, exist_ok=True)

            safe_move(file_path, dest_folder, dry_run=dry_run)

        # Cleanup: delete empty folders
        if not dry_run and not os.listdir(root):
            try:
                Path(root).rmdir()
                print(f"🗑️ Removed empty folder: {root}")
            except OSError:
                pass

if __name__ == "__main__":
    # 1. Ask for volume name interactively
    volume = input("Enter the name of the external drive volume (e.g. MyDrive): ").strip()

    # 2. Default to dry_run=True, but override with command line args
    dry_run = True
    for arg in sys.argv[1:]:
        if arg.lower() == "false":
            dry_run = False
        elif arg.lower() == "true":
            dry_run = True

    # 3. If dry_run is False, ask for confirmation
    if not dry_run:
        confirm = input("⚠️  Are you sure you want to move files? (y/n): ").strip().lower()
        if confirm != "y":
            print("❌ Operation cancelled.")
            sys.exit(0)

    # 4. Run the organizer
    organize_media(volume, dry_run=dry_run)