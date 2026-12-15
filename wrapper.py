"""bilayers container entrypoint.

Resolves the values the Slurm client passes (see config.yaml), converts OME-Zarr/TIFF where the
tool needs it, runs the tool and writes RO-Crate metadata.

The tool is the original BIAFLOWS wrapper of W_CellExpansion v2.0.3, unchanged in /app/biaflows/,
called BIAFLOWS style (--infolder --outfolder --gtfolder --local -nmc --<id> <value>);
biaflows_tool writes the descriptor it reads from config.yaml and gives it its own HOME.
"""
from pathlib import Path

from bilayers_auto import run
from bilayers_auto.biaflows import biaflows_tool
from bilayers_auto.conversion import plain_tiffs

CONFIG = Path(__file__).with_name("config.yaml")
BIAFLOWS_WRAPPER = ["python3.7", "/app/biaflows/wrapper.py"]


def tool(ctx):
    # the tool reads 2D TIFFs only (it refuses images with more than 2 axes), but (OME-)TIFF from the
    # Slurm client or converted from OME-Zarr is TCZYX: drop the singleton axes
    for name in ctx.inputs:
        ctx.inputs[name] = plain_tiffs(ctx.inputs[name], ctx.workdir / "plain" / name)
    biaflows_tool(BIAFLOWS_WRAPPER)(ctx)


if __name__ == "__main__":
    raise SystemExit(run(spec=CONFIG, tool=tool))
