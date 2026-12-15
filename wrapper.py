"""bilayers container entrypoint.

Resolves the values the Slurm client passes (see config.yaml), converts OME-Zarr/TIFF where the
tool needs it, runs the tool and writes RO-Crate metadata.

The tool is the original BIAFLOWS wrapper of W_CellExpansion v2.0.3, unchanged in /app/biaflows/,
called BIAFLOWS style (--infolder --outfolder --gtfolder --local -nmc --<id> <value>).
"""
import dataclasses
import json
import os
from pathlib import Path

from bilayers_auto import run
from bilayers_auto.biaflows import biaflows_tool, descriptor_from_bilayers
from bilayers_auto.conversion import TIFF, image_format, image_stem, link_or_copy
from bilayers_auto.labels import RESERVED_PARAMS

CONFIG = Path(__file__).with_name("config.yaml")
BIAFLOWS_WRAPPER = ["python3.7", "/app/biaflows/wrapper.py"]


def tiffs_2d(folder: Path, staging: Path) -> Path:
    """The tool reads 2D TIFFs only (it refuses images with more than 2 axes), but (OME-)TIFF from the
    Slurm client or converted from OME-Zarr is TCZYX: drop singleton axes, as a plain <name>.tif."""
    import numpy as np
    import tifffile

    staging.mkdir(parents=True)
    for entry in sorted(folder.iterdir()):
        if image_format(entry) == TIFF:
            data = tifffile.imread(entry, squeeze=False)
            squeezed = np.squeeze(data)
            if squeezed.ndim < data.ndim:
                tifffile.imwrite(staging / f"{image_stem(entry)}.tif", squeezed)
                continue
        link_or_copy(entry, staging / entry.name)
    return staging


def tool(ctx):
    ctx = dataclasses.replace(ctx, inputs={name: tiffs_2d(path, ctx.workdir / "in-2d" / name)
                                           for name, path in ctx.inputs.items()})
    # BiaflowsJob reads the parameter types from a descriptor.json: written from config.yaml, without
    # the parameters bilayers_auto handles itself (they are not passed to the tool)
    descriptor = descriptor_from_bilayers(ctx.spec)
    descriptor["inputs"] = [param for param in descriptor["inputs"] if param["id"] not in RESERVED_PARAMS]
    descriptor_path = ctx.workdir / "descriptor.json"
    descriptor_path.write_text(json.dumps(descriptor, indent=2), encoding="utf-8")
    # BIAFLOWS' prepare_data makes its working folders under $HOME: keep them in the staging folder
    os.environ["HOME"] = str(ctx.workdir)
    biaflows_tool([*BIAFLOWS_WRAPPER, "--descriptor", str(descriptor_path)])(ctx)


if __name__ == "__main__":
    raise SystemExit(run(spec=CONFIG, tool=tool))
