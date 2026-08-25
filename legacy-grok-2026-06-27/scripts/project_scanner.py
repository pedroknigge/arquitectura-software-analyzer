#!/usr/bin/env python3
"""
Project Scanner Helper for Arquitectura Software Analyzer skill.
Provides objective metrics: file counts by extension, largest files, directory summary.
Run with: python scripts/project_scanner.py /path/to/project [--max-depth 3] [--top-n 10]
"""

import os
import sys
import argparse
from collections import defaultdict
from pathlib import Path

def scan_project(root_path: str, max_depth: int = 4, top_n: int = 10, ignore_dirs=None):
    if ignore_dirs is None:
        ignore_dirs = {'.git', 'node_modules', '__pycache__', 'venv', '.venv', 'env', 'target', 'build', 'dist', '.next', 'out', 'coverage', '.idea', '.vscode'}

    root = Path(root_path).resolve()
    if not root.exists():
        print(f"Error: Path {root} does not exist.")
        return

    print(f"\n=== Project Scan: {root} ===\n")

    ext_counts = defaultdict(int)
    dir_file_counts = defaultdict(int)
    largest_files = []  # (size, path)
    total_files = 0
    total_dirs = 0

    for dirpath, dirnames, filenames in os.walk(root):
        # Prune ignored directories
        dirnames[:] = [d for d in dirnames if d not in ignore_dirs and not d.startswith('.')]

        rel_depth = len(Path(dirpath).relative_to(root).parts)
        if rel_depth > max_depth:
            continue

        total_dirs += 1
        dir_file_counts[str(Path(dirpath).relative_to(root))] = len(filenames)

        for filename in filenames:
            if filename.startswith('.'):
                continue
            filepath = Path(dirpath) / filename
            try:
                size = filepath.stat().st_size
            except OSError:
                size = 0

            ext = filepath.suffix.lower() or 'no_ext'
            ext_counts[ext] += 1
            total_files += 1

            largest_files.append((size, str(filepath.relative_to(root))))

    # Sort and print extension summary
    print("## File counts by extension (top extensions)")
    sorted_exts = sorted(ext_counts.items(), key=lambda x: -x[1])[:15]
    for ext, count in sorted_exts:
        print(f"  {ext:12} : {count:5d}")

    print(f"\nTotal files scanned (depth <= {max_depth}): {total_files}")
    print(f"Total directories traversed: {total_dirs}")

    # Largest files
    print(f"\n## Largest {top_n} files (by bytes)")
    largest_files.sort(reverse=True)
    for size, path in largest_files[:top_n]:
        size_kb = size / 1024
        print(f"  {size_kb:8.1f} KB  {path}")

    # Directory with most files (potential god directories)
    print("\n## Directories with most files (potential hotspots)")
    sorted_dirs = sorted(dir_file_counts.items(), key=lambda x: -x[1])[:10]
    for d, count in sorted_dirs:
        if count > 5:  # only show if meaningful
            print(f"  {count:3d} files  {d}")

    print("\n=== Scan complete ===\n")
    print("Use these metrics to inform Maintainability, Cohesion, and Coupling scores.")
    print("Large files or directories with many files often indicate violations of Single Responsibility or High Cohesion.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scan project for architecture-relevant metrics.")
    parser.add_argument("path", help="Path to project root")
    parser.add_argument("--max-depth", type=int, default=4, help="Maximum directory depth to scan")
    parser.add_argument("--top-n", type=int, default=10, help="Number of largest files to show")
    args = parser.parse_args()

    scan_project(args.path, args.max_depth, args.top_n)