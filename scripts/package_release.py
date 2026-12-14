#!/usr/bin/env python3
"""Package a PyInstaller build and project notices for a GitHub Release."""
import argparse
import os
import platform
import re
import shutil
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RELEASE_DOCUMENTS = ("LICENSE", "README.md", "README_RU.md")


def _platform_label():
    return {
        "Windows": "windows",
        "Darwin": "macos",
        "Linux": "linux",
    }.get(platform.system(), platform.system().lower())


def _architecture_label():
    machine = platform.machine().lower()
    return {
        "amd64": "x86_64",
        "x64": "x86_64",
        "x86_64": "x86_64",
        "aarch64": "arm64",
        "arm64": "arm64",
    }.get(machine, machine)


def _find_build(dist_dir):
    for candidate in (
        dist_dir / "botyaratime.app",
        dist_dir / "botyaratime.exe",
        dist_dir / "botyaratime",
    ):
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        f"No botyaratime build found in {dist_dir}; run PyInstaller first."
    )


def _copy_payload(source, destination):
    if source.is_dir():
        shutil.copytree(source, destination, symlinks=True)
    else:
        shutil.copy2(source, destination)


def _create_zip(source_dir, archive_path):
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in source_dir.rglob("*"):
            if path.is_file():
                archive.write(path, path.relative_to(source_dir.parent))


def package_release(version, dist_dir, output_dir):
    if not re.fullmatch(r"[A-Za-z0-9._+-]+", version):
        raise ValueError("Version may only contain letters, numbers, '.', '_', '+', and '-'.")

    dist_dir = Path(dist_dir)
    output_dir = Path(output_dir)
    build = _find_build(dist_dir)
    system = platform.system()
    platform_name = _platform_label()
    archive_suffix = ".tar.gz" if system == "Linux" else ".zip"
    release_name = f"botyaratime-{version}-{platform_name}-{_architecture_label()}"

    output_dir.mkdir(parents=True, exist_ok=True)
    archive_path = output_dir / f"{release_name}{archive_suffix}"
    if archive_path.exists():
        archive_path.unlink()

    with tempfile.TemporaryDirectory(prefix="botyaratime-release-") as temporary_dir:
        staging_root = Path(temporary_dir)
        package_dir = staging_root / release_name
        package_dir.mkdir()
        _copy_payload(build, package_dir / build.name)
        for document in RELEASE_DOCUMENTS:
            shutil.copy2(ROOT / document, package_dir / document)

        if system == "Linux":
            with tarfile.open(archive_path, "w:gz") as archive:
                archive.add(package_dir, arcname=package_dir.name, recursive=True)
        elif system == "Darwin":
            ditto = shutil.which("ditto")
            if not ditto:
                raise RuntimeError("The macOS 'ditto' utility is required to preserve .app bundles.")
            subprocess.run(
                [ditto, "-c", "-k", "--sequesterRsrc", "--keepParent", str(package_dir), str(archive_path)],
                check=True,
            )
        else:
            _create_zip(package_dir, archive_path)

    return archive_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--version",
        default=os.environ.get("GITHUB_REF_NAME", "dev"),
        help="release tag/version (default: GITHUB_REF_NAME or 'dev')",
    )
    parser.add_argument("--dist-dir", type=Path, default=ROOT / "dist")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "release-assets")
    args = parser.parse_args()

    archive = package_release(args.version, args.dist_dir, args.output_dir)
    print(f"Created {archive}")


if __name__ == "__main__":
    main()
