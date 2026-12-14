import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.error
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from package_desktop import build


UPSTREAM = "yetone/magpie-releases"
SOURCE = "yetone/magpie"
ARCHITECTURES = ("amd64", "arm64")
ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
INPUT = BUILD / "upstream"
OUTPUT = BUILD / "release"


def api(url):
    request = urllib.request.Request(
        url,
        headers={
            "Authorization": "Bearer " + os.environ["GH_TOKEN"],
            "Accept": "application/vnd.github+json",
            "User-Agent": "magpie-cage-desktop-release",
        },
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def download(url, path):
    request = urllib.request.Request(url, headers={"User-Agent": "magpie-cage-desktop-release"})
    with urllib.request.urlopen(request, timeout=300) as response, path.open("wb") as target:
        while chunk := response.read(1 << 20):
            target.write(chunk)


def existing_release(repository, tag):
    try:
        return api(f"https://api.github.com/repos/{repository}/releases/tags/{tag}")
    except urllib.error.HTTPError as failure:
        if failure.code == 404:
            return None
        raise


def main():
    repository = os.environ["GITHUB_REPOSITORY"]
    latest = api(f"https://api.github.com/repos/{UPSTREAM}/releases/latest")
    tag = latest["tag_name"]
    version = tag[1:] if tag.startswith("v") else tag
    release = existing_release(repository, tag)
    if release and not release["draft"]:
        print(f"{tag} is already released")
        return
    if release:
        subprocess.run(
            ["gh", "release", "delete", tag, "--repo", repository, "--yes", "--cleanup-tag"],
            check=True,
        )

    INPUT.mkdir(parents=True, exist_ok=True)
    assets = {asset["name"]: asset["browser_download_url"] for asset in latest["assets"]}
    for name in ("SHA256SUMS", *[f"magpie-linux-{architecture}" for architecture in ARCHITECTURES]):
        download(assets[name], INPUT / name)
    for name in ("LICENSE", "THIRD_PARTY_NOTICES"):
        download(f"https://raw.githubusercontent.com/{SOURCE}/{tag}/{name}", INPUT / name)

    manifest = build(version, INPUT, OUTPUT, repository)
    files = [
        OUTPUT / f"magpie-{version}-linux-{architecture}.tar.gz"
        for architecture in ARCHITECTURES
    ]
    files.append(OUTPUT / "release-assets.json")
    notes = (
        f"Unofficial redistribution of the unmodified Magpie {tag} Linux desktop executables. "
        "The archives add the packaging required by Claude-Cage's desktop application installer "
        "and include the upstream license and third-party notices.\n\n"
        f"Upstream release: https://github.com/{UPSTREAM}/releases/tag/{tag}\n\n"
        "The plugin reads release-assets.json from the latest release, so new versions do not "
        "require a plugin update."
    )
    subprocess.run(
        [
            "gh", "release", "create", tag, *map(str, files),
            "--repo", repository,
            "--title", f"Magpie {tag} for Claude-Cage",
            "--notes", notes,
            "--draft",
        ],
        check=True,
    )
    subprocess.run(
        ["gh", "release", "edit", tag, "--repo", repository, "--draft=false"],
        check=True,
    )
    print(f"Published {tag}: {', '.join(manifest[architecture]['name'] for architecture in ARCHITECTURES)}")


if __name__ == "__main__":
    main()
