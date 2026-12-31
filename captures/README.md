# Nissen · Isaac Sim capture archive

This branch holds the final render files from 31 December 2026. Use [main](https://github.com/cluster2600/sock_macking_machine) for the current project, software, films and cost workbooks. The capture sets show the original kinematic simulations. The later Economy hardware is a design proposal.

| Files | Contents |
| --- | --- |
| [Nissen-Bench-RTX.zip](Nissen-Bench-RTX.zip) | Scene, Kit experience, Python entry point, poses and 12 full-resolution RTX stills |
| [v3](v3) | The 1,075 JPEG inputs to the supervised cycle film and the exact runner used for this render |
| [v4](v4) | The 935 JPEG inputs to the automatic cycle film and the exact runner used for this render |

## Recover the two frame archives

The parts in each directory form a single ZIP in ascending filename order. From this directory in a local checkout of this branch, use the commands below with new output paths. They leave the source files unchanged.

```sh
for version in v3 v4
do
  (
    set -e
    cd "$version"
    set -C
    cat frames.zip.part* > frames.zip
    shasum -a 256 -c frames.sha256
    unzip -tq frames.zip
  ) || exit 1
done
```

On Windows, run this Python 3 snippet in the archive directory.

```python
from hashlib import sha256
from pathlib import Path
from shutil import copyfileobj
from zipfile import ZipFile

for folder in (Path("v3"), Path("v4")):
    full = folder / "frames.zip"
    with full.open("xb") as out:
        for part in sorted(folder.glob("frames.zip.part*")):
            with part.open("rb") as src:
                copyfileobj(src, out)
    if sha256(full.read_bytes()).hexdigest() != (folder / "frames.sha256").read_text().split()[0]:
        raise ValueError(full)
    with ZipFile(full) as archive:
        if archive.testzip() is not None:
            raise ValueError(full)
```

Both hashes match `returned_capture_archive` in the published [V3](../v3/run.json) and [V4](../v4/run.json) records. Each archive contains the exact JPEGs used for the film, the capture schedule, phase marker, plan and run information. To rebuild a film, extract the corresponding ZIP into an empty results directory and follow the [V3](../v3/README.md) or [V4](../v4/README.md) instructions. For an exact replay of the historic input files use this archive's version of `kit_run.py` with the corresponding scene and other source files in the version directory. The current V3 runner has since been generalised.

The duplicate intermediate PNG sequences, failed trials, machine logs and caches are outside the archive.
