# -*- coding: utf-8 -*-
"""Extract a .unitypackage into a Unity project folder.

A .unitypackage is a gzipped tarball where every asset lives in a directory named
by its GUID and contains: 'pathname' (target path inside the project), 'asset'
(the file bytes) and 'asset.meta' (the .meta file). This lets us import packages
that cannot be imported through AssetDatabase.ImportPackage in batch mode
(for example TMP Essential Resources).

Usage:
    python Tools/extract_unitypackage.py <package.unitypackage> <project_root>
"""
import io
import os
import sys
import tarfile


def extract(package_path: str, project_root: str) -> int:
    written = 0
    with tarfile.open(package_path, "r:gz") as tar:
        members = {}
        for member in tar.getmembers():
            if not member.isfile():
                continue
            name = member.name.replace("\\", "/")
            while name.startswith("./"):
                name = name[2:]
            parts = name.split("/")
            if len(parts) != 2:
                continue
            guid, item = parts
            members.setdefault(guid, {})[item] = tar.extractfile(member).read()

        for guid, files in members.items():
            pathname = files.get("pathname")
            asset = files.get("asset")
            meta = files.get("asset.meta")
            if not pathname or asset is None:
                continue
            rel = pathname.decode("utf-8").strip()
            if not rel or not rel.startswith("Assets/"):
                continue
            target = os.path.join(project_root, rel.replace("/", os.sep))
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as f:
                f.write(asset)
            if meta is not None:
                with open(target + ".meta", "wb") as f:
                    f.write(meta)
            written += 1
    return written


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    count = extract(sys.argv[1], sys.argv[2])
    print(f"extracted {count} assets")
    return 0


if __name__ == "__main__":
    sys.exit(main())
