import re
from pathlib import Path


# --- Helper Functions ---
def format_file_name(name):
    """
    File naming rules:
    - Has "_" -> My_Book
    - No "_" -> Mybook
    """
    if "_" in name:
        parts = name.split("_")
        capitalized_parts = [p.capitalize() for p in parts if p]
        return "_".join(capitalized_parts)
    else:
        return name.capitalize()


def clean_foldername_prefix(foldername):
    """
    Remove existing '01_' or 'S01_' prefixes from the foldername.
    """
    if "_" in foldername:
        prefix, rest = foldername.split("_", 1)
        if prefix.isdigit() or (prefix.upper().startswith("S") and prefix[1:].isdigit()):
            return rest
    return foldername


def clean_filename_prefix(filename):
    """
    Recursively remove all nested/repeated prefixes including composite
    'Series - Vol. XX - ' patterns and leading numbers.
    """
    original = filename
    pattern = r"^(?:[^-_]+[-_\s]+(?:vol\.?|volume|v)\s*\d+[-_\s]+|(?:vol\.?|volume|v)\s*\d+[-_\s]+|\d+[-_\s]+)"

    while True:
        cleaned = re.sub(pattern, "", filename, count=1, flags=re.IGNORECASE)
        if cleaned == filename:
            break
        filename = cleaned

    if not Path(filename).stem:
        return original

    return filename


# --- Core Logic ---
def process_directory_recursively(current_dir):
    """
    Recursively process directory: rename and traverse subfolders,
    then process .epub files in the current level.
    """
    print(f"--- Scanning: {current_dir} ---")

    try:
        all_items = list(current_dir.iterdir())
    except PermissionError:
        print(f"  [!] Permission denied, skipping: {current_dir}")
        return

    subdirs = sorted([x for x in all_items if x.is_dir()])
    files = sorted([x for x in all_items if x.is_file()])

    # --- Step 1: Rename and recurse into subfolders ---
    folder_counter = 1
    for folder_path in subdirs:
        original_folder_name = folder_path.name
        cleaned_folder_name = clean_foldername_prefix(original_folder_name)
        new_folder_name = f"{folder_counter:02d}_{cleaned_folder_name}"
        new_folder_path = folder_path.with_name(new_folder_name)

        if folder_path != new_folder_path:
            try:
                folder_path.rename(new_folder_path)
                print(f"  [Folder] Renamed: '{original_folder_name}' -> '{new_folder_name}'")
                folder_path = new_folder_path
            except OSError as e:
                print(f"  [!] Folder rename failed '{original_folder_name}': {e}")
        else:
            print(f"  [Folder] No change needed: '{original_folder_name}'")

        process_directory_recursively(folder_path)
        folder_counter += 1

    # --- Step 2: Process .epub files ---
    epub_files = [f for f in files if f.suffix.lower() == ".epub"]

    if not epub_files:
        return

    counter = 1
    for file_path in epub_files:
        original_name = file_path.name

        name_without_prefix = clean_filename_prefix(original_name)
        file_stem = Path(name_without_prefix).stem
        file_suffix = file_path.suffix

        cleaned_stem = format_file_name(file_stem)

        if not cleaned_stem:
            print(f"  Skipping: Main filename is empty '{original_name}'")
            continue

        # Format: 01_Title.epub
        new_filename = f"{counter:02d}_{cleaned_stem}{file_suffix}"
        new_file_path = file_path.with_name(new_filename)

        if file_path != new_file_path:
            try:
                file_path.rename(new_file_path)
                print(f"  [File] Renamed: '{original_name}' -> '{new_filename}'")
            except OSError as e:
                print(f"  [!] File rename failed '{original_name}': {e}")
        else:
            print(f"  [File] No change needed: '{original_name}'")

        counter += 1


if __name__ == "__main__":
    root_path = Path.cwd()
    print(f"Start processing root directory: {root_path}\n")
    process_directory_recursively(root_path)
    print("\nProcessing complete!")
