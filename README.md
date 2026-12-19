# bilayers_CellExpansion

> 🧩 **Standalone tool, also integrated in <img src="https://raw.githubusercontent.com/NL-BioImaging/OMERO.biomero/refs/tags/v1.2.1/webapp/src/img/biomero-logo.svg" alt="BIOMERO" height="16" style="height:16px; width:auto; vertical-align:middle;"> BIOMERO 2.0** — Use it on its own (see below), or as part of a complete FAIR infrastructure: see the [**NL-BIOMERO Documentation**](https://nl-bioimaging.github.io/NL-BIOMERO/) 📖

> This bilayers workflow container was generated with AI assistance (Claude Code, using the
> `create-bilayers-container` skill) using
> [bilayers-auto-container](https://github.com/NL-BioImaging/bilayers-auto-container) from
> [W_CellExpansion](https://github.com/TorecLuik/W_CellExpansion) (v2.0.3). It runs on Slurm,
> is described by a [bilayers](https://github.com/bilayer-containers/bilayers) spec
> (`config.yaml`), and adds OME-Zarr conversion and RO-Crate metadata. See
> [generated-notes.md](generated-notes.md) for how it was made.

**CellExpansion** expands a 2D nuclei label mask into a cell label mask: every background pixel
within `max_pixels` of a nucleus is given the label of its nearest nucleus, so each cell keeps the
id of its nucleus. It is used e.g. to count granules per cell (with
[bilayers_CountMaskOverlap](https://github.com/Cellular-Imaging-Amsterdam-UMC/bilayers_CountMaskOverlap)).

The container runs the original BIAFLOWS workflow W_CellExpansion v2.0.3 unchanged
(`biaflows/`, Python 3.7 with its pinned packages), behind the bilayers entrypoint `wrapper.py`,
which the Slurm client (BIOMERO) calls with the values in `config.yaml`.

## Credit and license

- Algorithm (`biaflows/pyCellExpansion.py`): Ron Hoebe, Amsterdam UMC.
- BIAFLOWS workflow (`biaflows/wrapper.py`): Torec Luik, https://github.com/TorecLuik/W_CellExpansion.
- License: GNU GPL v3 ([LICENSE](LICENSE)), as the source. No DOI exists for the workflow; cite the
  source repository and release (v2.0.3).

## Inputs, outputs and parameters

- **Input** (`--infolder`): 2D nuclei label masks (integer images, 0 = background, one id per
  nucleus), one image per file or OME-Zarr store: TIFF/OME-TIFF or OME-Zarr (converted to TIFF for
  the tool). Singleton T/C/Z axes are dropped; a mask with more channels or planes is refused.
- **Output** (`--outfolder`): per input, one cell label mask (TIFF, the input's dtype and
  shape, the nucleus ids). The tool names it like the input with `Nuclei` replaced by `Cells`;
  bilayers_auto adds `_labels` unless the name already says `mask`/`label`/..., e.g.
  `img1_Nuclei.tif` -> `img1_Cells_labels.tif`, `img2.ome.zarr` -> `img2_labels.tif`. Only the cell
  mask is written; the nuclei and cytoplasm masks the algorithm computes are not.
  With `output_labels_only` off, each cell mask is written as `<input>.ome.zarr/labels/<name>`
  inside an OME-Zarr copy of its input mask, with the input's pixel sizes, also when the tool
  renamed it (matched by the name up to the last `_`: `img1_Nuclei` -> `img1_Cells` goes into
  `img1_Nuclei.ome.zarr/labels/img1_Cells`).
- The output folder is a Workflow RO-Crate: `ro-crate-metadata.json`, `config.yaml`,
  `parameters.yaml` (and `ro-crate-preview.html`). The `workflow-outputs` skill
  (`.claude/skills/workflow-outputs/SKILL.md`) and `notebooks/read-outputs.ipynb` describe and read it.

| Flag | Type | Default | Meaning |
|---|---|---|---|
| `--max_pixels` | integer | `25` | maximum distance (pixels) a cell is expanded beyond its nucleus |
| `--discard_cells_without_cytoplasm` | checkbox | `True` | remove nuclei that get no cytoplasm pixels and relabel the remaining cells 1..n |
| `--output_labels_only` | checkbox | `True` | write only the label images (on), or each inside an OME-Zarr copy of its input (off) |

## Run it yourself

**Get the image**: `docker pull cellularimagingcf/bilayers_cellexpansion:<tag>` once it is
released (the Release workflow publishes it to Docker Hub `cellularimagingcf`); until then build
it: `docker build -t cellularimagingcf/bilayers_cellexpansion:v1.0.0 .` (the name `run.sh` reads
from `config.yaml`).

**With the script** (Linux/macOS, or Git Bash on Windows):

```
./run.sh tests/data/in out --max_pixels=10
RUNTIME=apptainer IMAGE=bilayers_cellexpansion.sif ./run.sh <input folder> <output folder>
./run.sh --help
```

`RUNTIME` is `docker` (default), `podman`, `apptainer` or `singularity`; `IMAGE` an image name or
a `.sif` file.

**Without the script**, the commands it runs:

```
docker run --rm -v <in>:/data/in -v <out>:/data/out cellularimagingcf/bilayers_cellexpansion:<tag> \
  --infolder=/data/in --outfolder=/data/out --max_pixels=10
apptainer run --bind <in>:/data/in,<out>:/data/out docker://cellularimagingcf/bilayers_cellexpansion:<tag> \
  --infolder=/data/in --outfolder=/data/out --max_pixels=10
```

(Podman as Docker; add `:Z` to the volumes on SELinux hosts.) Parameters left out take their
defaults. All parameters can also be given in a file, `--params params.yaml`:

```yaml
max_pixels: 10
discard_cells_without_cytoplasm: true
output_labels_only: true
```

To run again with an earlier run's values, give its `parameters.yaml` (every output folder has one):
`./run.sh images/ more-results/ --params results/parameters.yaml`. Arguments on the command line still
win, e.g. to change one value, and the output folder is the new run's. With `docker run`, mount the
earlier output folder and give it as `--params` (template v0.3.0).

**Settings** (environment, e.g. `ZIP_OUTPUT=true ./run.sh ...`, or `-e NAME=value` for
Docker/Podman, `--env NAME=value` for Apptainer): `OUTPUT_FORMAT` (`auto`, `zarr`, `tiff`,
`keep`), `ZIP_OUTPUT`, `RO_CRATE`, `RO_CRATE_INPUT` (`reference`/`copy`), `CONVERT_INPUTS`,
`TOOL_FORMATS`, `OMEZARR_VERSION`; see the template's
[container contract](https://github.com/NL-BioImaging/bilayers-auto-container/blob/v0.3.0/.claude/skills/create-bilayers-container/references/container-contract.md).

## Development and release

- Tests: `pip install -r requirements-dev.txt`, then `pytest -m "not container"` (CI) and, with
  Docker, `pytest -m container` (builds the image and runs it on `tests/data`, see
  [tests/data/README.md](tests/data/README.md)). The `update-workflow` skill lists all checks.
- Release: the **Release** workflow (`gh workflow run release.yml -f version=vX.Y.Z`) sets
  `docker_image.tag`, builds and pushes `cellularimagingcf/bilayers_cellexpansion:vX.Y.Z` (it
  needs the repository secrets `DOCKERHUB_USERNAME`/`DOCKERHUB_TOKEN` or
  `REGISTRY_USERNAME`/`REGISTRY_TOKEN`), then tags and creates the GitHub release; see the
  `release-workflow` skill. Never edit `docker_image.tag` by hand.
