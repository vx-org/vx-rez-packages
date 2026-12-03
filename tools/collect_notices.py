"""Collect actual license and notice texts from a digest-pinned upstream source archive."""

from __future__ import annotations

import argparse
import hashlib
import io
import tarfile
from pathlib import Path, PurePosixPath

from tools.build_bundle import BundleError, _validate_archive_entries, _verify_sha256


def collect_notices(source: Path, digest: str, source_url: str, destination: Path) -> str:
    """Write stable, unedited legal texts with upstream-relative source paths."""
    _verify_sha256(source, digest, "upstream source")
    sections = [f"Upstream source: {source_url}\nSHA-256: {digest}\n"]
    names = {"LICENSE", "LICENCE", "NOTICE", "COPYING", "COPYRIGHT"}
    try:
        with tarfile.open(source, "r:*") as archive:
            members = sorted(
                (
                    member
                    for member in archive
                    if (member.isfile() or member.islnk())
                    and PurePosixPath(member.name).name.upper().split(".", 1)[0] in names
                ),
                key=lambda member: member.name,
            )
            # Nothing from the source archive is extracted onto the host.
            # Validate the paths used for attribution, including collisions.
            _validate_archive_entries([(member.name, "file", None) for member in members])
            for member in members:
                contents = archive.extractfile(member)
                if contents is None:
                    raise BundleError(f"cannot read legal notice: {member.name!r}")
                with io.TextIOWrapper(contents, encoding="utf-8") as reader:
                    text = reader.read()
                sections.append(f"\n{'=' * 72}\n{member.name}\n{'=' * 72}\n\n{text.rstrip()}\n")
    except (tarfile.TarError, KeyError, RecursionError) as error:
        raise BundleError(f"cannot read upstream source notices: {error}") from error
    if len(sections) == 1:
        raise BundleError("upstream source archive contains no legal notices")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("\n".join(sections), encoding="utf-8", newline="\n")
    return hashlib.sha256(destination.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-archive", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(collect_notices(args.source_archive, args.sha256, args.source_url, args.output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
