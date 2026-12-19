# How this repository was generated

Created with AI assistance (Claude Code) following the `create-bilayers-container` skill of
[bilayers-auto-container](https://github.com/NL-BioImaging/bilayers-auto-container), template
tag **v0.2.1** (created with v0.2.0, moved to v0.2.1: see below), from the BIAFLOWS workflow
[W_CellExpansion](https://github.com/TorecLuik/W_CellExpansion) at tag **v2.0.3** (commit
`8c44ffe`): a BIAFLOWS `descriptor.json` (cytomine-0.1) + `BiaflowsJob` `wrapper.py` around
`pyCellExpansion.py`, Python 3.7. Refs NL-BioImaging/biomero-workflows#3.

Not reviewed by a person yet.

## Update to template v0.2.1

Template tag moved from v0.2.0 to
[v0.2.1](https://github.com/NL-BioImaging/bilayers-auto-container/releases/tag/v0.2.1) in the
`Dockerfile` and `requirements-dev.txt` (`update-workflow` skill), which fixes the template issues
the v0.2.0 version worked around (descriptor, `HOME`, 2D TIFFs; also `from-biaflows` on
tab-indented JSON):

| Change | What it does |
|---|---|
| `wrapper.py` | The hand-written workarounds are removed: writing the BIAFLOWS descriptor (without the reserved `output_labels_only`), `--descriptor`, and `os.environ["HOME"]`; `biaflows_tool` does all three in v0.2.1 (descriptor `<work>/biaflows-descriptor.json`, `HOME` `<work>/home` for the subprocess only). The own `tiffs_2d` helper is replaced by the template's equivalent `conversion.plain_tiffs` (singleton axes dropped, `<name>.tif`). The hook is now `plain_tiffs` per input + `biaflows_tool(["python3.7", "/app/biaflows/wrapper.py"])`. |
| Renamed labels | With `output_labels_only` off, v0.2.1 matches a label image the tool renamed to its input by the name up to the last `_` (`sample1_Nuclei` -> `sample1_Cells`), so every cell mask now goes into `<input>.ome.zarr/labels/<name>` with the input's pixel sizes; with v0.2.0 the renamed one stayed a standalone TIFF. README and `workflow-outputs` skill updated, the limitation text removed. |
| `tests/test_workflow.py` | Results are checked within margins (result quality), not identity: the byte/pixel-identical label assert is replaced by `compare_images` (Dice >= 0.9, object counts within 5%) besides `container_test(..., expected=...)`. The `output_labels_only` off test now runs on export-like OME-Zarr input with 0.65 µm pixels and checks that both masks (also the renamed one) are in the copies with that pixel size, no standalone TIFF left. The hook test checks the new HOME and the `plain/` folder. Template pin `v0.2.1`. |
| `Dockerfile` | Template pin `v0.2.1`; comments updated. Already as the skill's v0.2.1 recipes for old base images: uv binary copied (Python 3.7 image), bullseye (glibc 2.31 >= 2.28), apt sources on archive.debian.org; the base's pip is 23.x, so `PIP_NO_CACHE_DIR` needs no change. |
| `.claude/skills/update-workflow` | Copied verbatim from the template's v0.2.1 `workflow-files/` (margins, not identity). `release.yml` and `release-workflow` unchanged in v0.2.1 (`PUBLISH: "true"` kept). |

## Tasks performed

| Change | What it does |
|---|---|
| `config.yaml` (new) | Drafted with `bilayers-auto from-biaflows` from the source's `descriptor.json`, then completed: input `infolder` (`--infolder`, TIFF, `subtype: [label]`, 2D), output `outfolder` (`--outfolder`, TIFF, `subtype: [label]`), parameters `max_pixels` (integer, 25) and `discard_cells_without_cytoplasm` (checkbox, true) with the BIAFLOWS ids as names, the reserved `output_labels_only` (SKILL.md step 3), citation (no DOI exists: the source release URL; GPL-3.0), `docker_image` `cellularimagingcf/bilayers_cellexpansion:v1.0.0`. |
| `descriptor.json` (not copied) | Removed, as the skill requires (the Slurm client would read it before `config.yaml`). The BIAFLOWS wrapper still needs a descriptor for its parameter types: `biaflows_tool` writes one from `config.yaml` at run time into the work folder (`--descriptor`; v0.2.1). |
| `biaflows/wrapper.py`, `biaflows/pyCellExpansion.py` | The source's files at v2.0.3, unchanged (line endings normalised to LF); identical to `/app` in the original image `torecluik/w_cellexpansion:v2.0.3`. BIAFLOWS/Cytomine-only files (`.github/workflows/docker-image.yml`, the source Dockerfile) are not used. |
| `wrapper.py` | Template entrypoint with a `tool(ctx)` hook: `conversion.plain_tiffs` drops singleton axes of (OME-)TIFF inputs (`<name>.tif` in `<work>/plain/`; the tool refuses images with more than 2 axes, and converted/exported TIFF is TCZYX), then `biaflows_tool(["python3.7", "/app/biaflows/wrapper.py"])`, which writes the descriptor and sets `HOME` (BIAFLOWS' `prepare_data` creates `$HOME/standalone/...`). |
| `Dockerfile` | Template Dockerfile. Base `docker.io/library/python:3.7-bullseye` (the source's base; the tool needs Python 3.7). Apt sources switched to `archive.debian.org` (bullseye is end of life; `deb.debian.org` no longer serves its packages: needed to build). Tool layer as the source Dockerfile: libgeos-dev, Cytomine python client v2.7.3, biaflows-utilities v0.9.2 (+ its `bin/`), with every package pinned by `requirements-tool.txt`. Bilayers layer: bilayers-auto-container v0.2.1 in its own Python 3.12 venv (`/opt/bilayers`) made with uv 0.13.15, copied from `ghcr.io/astral-sh/uv:0.13.15` because `pip install uv` fails on Python 3.7; `ENTRYPOINT` `/opt/bilayers/bin/python /app/wrapper.py`; OCI labels with the generated-with notice. |
| `requirements-tool.txt` | `pip freeze` of the published original image `torecluik/w_cellexpansion:v2.0.3` (without the two packages installed from git): keeps the source's pins (numpy 1.20.1, opencv-python-headless 4.5.5.64, scikit-image 0.19.3, pykdtree 1.3.7.post0, ismember 1.0.2, pandas 1.3.5) and pins what the source left open (imagecodecs 2021.11.20, imageio 2.31.2, tifffile 2021.11.2, the utilities' dependencies). |
| `run.sh`, `.gitattributes` | From the template's `references/run.sh` (`--infolder`, `--outfolder`); executable, LF. |
| `tests/test_workflow.py`, `pytest.ini`, `tests/data/` | Config validation (bilayers + Slurm parser), Slurm arguments, the tool hook against a fake BIAFLOWS wrapper (arguments, descriptor types, HOME, 2D staging of a 5-D OME-TIFF), Dockerfile checks, template pin, no descriptor; `container` tests: TIFF input and export-like OME-Zarr input against the reference outputs within margins (Dice, object counts), `output_labels_only` off on OME-Zarr with a pixel size. |
| `requirements-dev.txt`, `.github/workflows/ci.yml` | bilayers-auto-container[test] at v0.2.1; CI runs validate + `pytest -m "not container"`. |
| `.github/workflows/release.yml`, `.claude/skills/update-workflow`, `.claude/skills/release-workflow` | Copied verbatim from the template's `workflow-files/`; `PUBLISH: "true"` (Docker Hub `cellularimagingcf`). |
| `.claude/skills/workflow-outputs/SKILL.md` | From `references/outputs-skill.md`: what the cell masks hold and how they are made, the output folder, how outputs relate, a loader (run on the test outputs). |
| `notebooks/read-outputs.ipynb` | From `references/read-outputs.ipynb` with the loader and an analysis (cells per image, sizes, masks with ids); executed on both kept test outputs, committed without outputs. |
| `README.md`, `LICENSE`, `.gitignore`, `.dockerignore` | Workflow description with the generated-with notice and credit, Run it yourself, parameters; the source's GPL-3.0 license. |

## Test data

The source has no test data. Inputs are synthetic (`bilayers-auto synthetic` ground-truth label
masks used as nuclei masks: `sample1_Nuclei.tif`, 14 nuclei; `sample2.tif`, 10 nuclei; 128x128
uint16); expected outputs are a reference run of the original published image
`torecluik/w_cellexpansion:v2.0.3` (`--local -nmc`, defaults). See `tests/data/README.md`.

Results with template v0.2.1 (container rebuilt from this repository). The checks are within
margins (labels: Dice >= 0.9, object counts within 5%); exact matches are given as information:

| Check | Result |
|---|---|
| `container-test` / `pytest -m container`, TIFF input vs. `tests/data/expected` | Dice 1.000, objects 14/14 and 10/10 (in fact identical label values and dtype) |
| export-like OME-Zarr input (TIFFs converted, `omero` block added) | Dice 1.000, objects 14/14 and 10/10 (identical label values) |
| `output_labels_only` off, OME-Zarr input with 0.65 µm pixels | `sample1_Nuclei.ome.zarr/labels/sample1_Cells` (renamed by the tool) and `sample2.ome.zarr/labels/sample2`, NGFF image-label (OME-Zarr 0.4), scale 0.65 in Y/X like the image, within margins of the expected masks (identical label values); no standalone TIFF; the image copies equal the inputs |
| `run.sh tests/data/in <out>` | `bilayers-auto compare` with `tests/data/expected`: Dice 1.000, objects 14/14 and 10/10 |
| `run.sh tests/data/in <out> --output_labels_only=false` (TIFF input) | both masks inside `sample1_Nuclei.ome.zarr` / `sample2.ome.zarr` |

Earlier results (template v0.2.0 build, the same tool layer):

| Check | Result |
|---|---|
| `run.sh tests/data/in <out> --max_pixels=5` vs. a reference run with `--max_pixels 5` | identical label values |
| hand-made mask with a nucleus enclosed by another, discard on / off, vs. reference runs | identical (on: enclosed nucleus removed, ids 1..2; off: ids 1..3) |

## Verified

- `bilayers-auto validate config.yaml --slurm`: no issues.
- `bilayers-auto command`: prints the generic command (without `output_labels_only`); the BIAFLOWS
  hook builds its own, checked in the unit test and the container log:
  `python3.7 /app/biaflows/wrapper.py --descriptor <work>/biaflows-descriptor.json --infolder <work>/plain/infolder --outfolder ... --gtfolder ... --local -nmc --max_pixels 25 --discard_cells_without_cytoplasm true`.
- `pytest -m "not container"` (9 passed) and `pytest -m container` (3 passed) locally with v0.2.1; CI.
- Container on TIFF and export-like OME-Zarr input, both `output_labels_only` values (labels with
  the input's pixel size), `run.sh` with Docker; RO-Crate written (config, input reference, outputs).
- The workflow-outputs loader (via the notebook) and `notebooks/read-outputs.ipynb` on the kept
  output folders of `run.sh` (labels only, and inside image copies).

## Still to verify

- Not run under Apptainer/Singularity or Podman, nor through BIOMERO/OMERO/Slurm (e.g. the import of
  the labels inside the copies with `Import_Label_Zarrs`).
- Real (non-synthetic) nuclei masks; uint8/uint32 masks (only uint16 tested).
- The Release workflow (needs the Docker Hub secrets) and the published image.
- Only the cell mask is written (as the original workflow); the nuclei and cytoplasm masks the
  algorithm computes are not returned. To decide whether they should be outputs.

## Template update v0.3.0 (2026-12-19)

[v0.3.0](https://github.com/NL-BioImaging/bilayers-auto-container/releases/tag/v0.3.0) lets `--params` take an
earlier run's `parameters.yaml` or output folder, to run again with its values (command line arguments still
win; the output folder is the new run's), refuses a params file's unknown keys or invalid options with every
problem listed, and takes bilayers' `secret` parameters only from the environment (this workflow has none).
The tool layer and its results are unchanged.

| What | Change |
|---|---|
| `Dockerfile`, `requirements-dev.txt` | `bilayers-auto-container` pinned to **v0.3.0** (was v0.2.1). |
| `tests/test_workflow.py` | Template tag `v0.3.0`. |
| `run.sh` | `--params` also takes an earlier run's output folder, mounted read-only for the container. |
| `README.md` | The README's *Run it yourself* says how to run again with an earlier run's values; the container contract link points to v0.3.0. |

Verified: `bilayers-auto validate config.yaml --slurm` and `pytest -m "not container"` pass with v0.3.0. Not
run locally: `pytest -m container` and `run.sh` (Docker was not running); the Release workflow runs the
container test on the rebuilt image before it publishes it.
