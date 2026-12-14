import argparse
import gzip
import hashlib
import json
from pathlib import Path
import tarfile


ARCHITECTURES = ("amd64", "arm64")


def sha256(file):
    digest = hashlib.sha256()
    for chunk in iter(lambda: file.read(1024 * 1024), b""):
        digest.update(chunk)
    return digest.hexdigest()


def checksums(path):
    return {
        name: digest
        for digest, name in (line.split(maxsplit=1) for line in path.read_text().splitlines())
    }


def package(version, architecture, input_dir, output_dir, expected):
    binary = input_dir / f"magpie-linux-{architecture}"
    files = (
        (binary, "magpie", 0o755),
        (input_dir / "LICENSE", "LICENSE", 0o644),
        (input_dir / "THIRD_PARTY_NOTICES", "THIRD_PARTY_NOTICES", 0o644),
    )
    with binary.open("rb") as reader:
        if sha256(reader) != expected:
            raise ValueError(f"Upstream checksum mismatch for {binary.name}")

    archive = output_dir / f"magpie-{version}-linux-{architecture}.tar.gz"
    with gzip.GzipFile(archive, "wb", compresslevel=6, mtime=0) as compressed, \
            tarfile.open(fileobj=compressed, mode="w") as package_file:
        for path, name, mode in files:
            info = tarfile.TarInfo(name)
            info.size = path.stat().st_size
            info.mode = mode
            with path.open("rb") as reader:
                package_file.addfile(info, reader)

    with tarfile.open(archive, "r:gz") as package_file:
        member = package_file.getmember("magpie")
        with package_file.extractfile(member) as reader:
            if member.mode != 0o755 or sha256(reader) != expected:
                raise ValueError(f"Invalid executable in {archive.name}")
    with archive.open("rb") as reader:
        return {"name": archive.name, "sha256": sha256(reader)}


def build(version, input_dir, output_dir, repository):
    output_dir.mkdir(parents=True, exist_ok=True)
    expected = checksums(input_dir / "SHA256SUMS")
    assets = {
        architecture: package(version, architecture, input_dir, output_dir, expected[f"magpie-linux-{architecture}"])
        for architecture in ARCHITECTURES
    }
    for architecture, asset in assets.items():
        asset["url"] = f"https://github.com/{repository}/releases/download/v{version}/{asset['name']}"
    manifest = {"version": version, **assets}
    (output_dir / "release-assets.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repository", required=True)
    arguments = parser.parse_args()
    build(arguments.version, arguments.input, arguments.output, arguments.repository)
