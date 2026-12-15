# How this repository was generated

Created with AI assistance (Claude Code) following the `create-bilayers-container` skill of
[bilayers-auto-container](https://github.com/NL-BioImaging/bilayers-auto-container), template
tag **v0.2.0**, from the BIAFLOWS workflow
[W_CellExpansion](https://github.com/TorecLuik/W_CellExpansion) at tag **v2.0.3** (commit
`8c44ffe`): a BIAFLOWS `descriptor.json` (cytomine-0.1) + `BiaflowsJob` `wrapper.py` around
`pyCellExpansion.py`, Python 3.7. Refs NL-BioImaging/biomero-workflows#3.

Not reviewed by a person yet.

## Tasks performed

| Change | What it does |
|---|---|
| `config.yaml` (new) | Drafted with `bilayers-auto from-biaflows` from the source's `descriptor.json`, then completed: input `infolder` (`--infolder`, TIFF, `subtype: [label]`, 2D), output `outfolder` (`--outfolder`, TIFF, `subtype: [label]`), parameters `max_pixels` (integer, 25) and `discard_cells_without_cytoplasm` (checkbox, true) with the BIAFLOWS ids as names, the reserved `output_labels_only` (SKILL.md step 3), citation (no DOI exists: the source release URL; GPL-3.0), `docker_image` `cellularimagingcf/bilayers_cellexpansion:v1.0.0`. |
| `descriptor.json` (not copied) | Removed, as the skill requires (the Slurm client would read it before `config.yaml`). The BIAFLOWS wrapper still needs a descriptor for its parameter types: `wrapper.py` writes one from `config.yaml` at run time into the staging folder (`--descriptor`). |
| `biaflows/wrapper.py`, `biaflows/pyCellExpansion.py` | The source's files at v2.0.3, unchanged (line endings normalised to LF); identical to `/app` in the original image `torecluik/w_cellexpansion:v2.0.3`. BIAFLOWS/Cytomine-only files (`.github/workflows/docker-image.yml`, the source Dockerfile) are not used. |
| `wrapper.py` | Template entrypoint with a `tool(ctx)` hook: drops singleton axes of (OME-)TIFF inputs into a staging folder (`<name>.tif`; the tool refuses images with more than 2 axes, and converted/exported TIFF is TCZYX), writes the descriptor (without reserved parameters), sets `HOME` to the staging folder (BIAFLOWS' `prepare_data` creates `$HOME/standalone/...`) and runs `biaflows_tool(["python3.7", "/app/biaflows/wrapper.py", "--descriptor", ...])`. |
| `Dockerfile` | Template Dockerfile. Base `docker.io/library/python:3.7-bullseye` (the source's base; the tool needs Python 3.7). Apt sources switched to `archive.debian.org` (bullseye is end of life; `deb.debian.org` no longer serves its packages: needed to build). Tool layer as the source Dockerfile: libgeos-dev, Cytomine python client v2.7.3, biaflows-utilities v0.9.2 (+ its `bin/`), with every package pinned by `requirements-tool.txt`. Bilayers layer: bilayers-auto-container v0.2.0 in its own Python 3.12 venv (`/opt/bilayers`) made with uv 0.13.15, copied from `ghcr.io/astral-sh/uv:0.13.15` because `pip install uv` fails on Python 3.7; `ENTRYPOINT` `/opt/bilayers/bin/python /app/wrapper.py`; OCI labels with the generated-with notice. |
| `requirements-tool.txt` | `pip freeze` of the published original image `torecluik/w_cellexpansion:v2.0.3` (without the two packages installed from git): keeps the source's pins (numpy 1.20.1, opencv-python-headless 4.5.5.64, scikit-image 0.19.3, pykdtree 1.3.7.post0, ismember 1.0.2, pandas 1.3.5) and pins what the source left open (imagecodecs 2021.11.20, imageio 2.31.2, tifffile 2021.11.2, the utilities' dependencies). |
| `run.sh`, `.gitattributes` | From the template's `references/run.sh` (`--infolder`, `--outfolder`); executable, LF. |
| `tests/test_workflow.py`, `pytest.ini`, `tests/data/` | Config validation (bilayers + Slurm parser), Slurm arguments, the tool hook against a fake BIAFLOWS wrapper (arguments, descriptor types, HOME, 2D staging of a 5-D OME-TIFF), Dockerfile checks, template pin, no descriptor; `container` tests: TIFF input and export-like OME-Zarr input against the reference outputs (exact label values), `output_labels_only` off. |
| `requirements-dev.txt`, `.github/workflows/ci.yml` | bilayers-auto-container[test] at v0.2.0; CI runs validate + `pytest -m "not container"`. |
| `.github/workflows/release.yml`, `.claude/skills/update-workflow`, `.claude/skills/release-workflow` | Copied verbatim from the template's `workflow-files/`; `PUBLISH: "true"` (Docker Hub `cellularimagingcf`). |
| `.claude/skills/workflow-outputs/SKILL.md` | From `references/outputs-skill.md`: what the cell masks hold and how they are made, the output folder, how outputs relate, a loader (run on the test outputs). |
| `notebooks/read-outputs.ipynb` | From `references/read-outputs.ipynb` with the loader and an analysis (cells per image, sizes, masks with ids); executed on both kept test outputs, committed without outputs. |
| `README.md`, `LICENSE`, `.gitignore`, `.dockerignore` | Workflow description with the generated-with notice and credit, Run it yourself, parameters; the source's GPL-3.0 license. |

## Test data

The source has no test data. Inputs are synthetic (`bilayers-auto synthetic` ground-truth label
masks used as nuclei masks: `sample1_Nuclei.tif`, 14 nuclei; `sample2.tif`, 10 nuclei; 128x128
uint16); expected outputs are a reference run of the original published image
`torecluik/w_cellexpansion:v2.0.3` (`--local -nmc`, defaults). See `tests/data/README.md`.

Results (container built from this repository):

| Check | Result |
|---|---|
| `container-test --sample tests/data/in --expected tests/data/expected` (TIFF input) | Dice 1.000, objects 14/14 and 10/10; label values identical |
| export-like OME-Zarr input (TIFFs converted, `omero` block added) | identical label values |
| `run.sh tests/data/in <out> --max_pixels=5` vs. a reference run with `--max_pixels 5` | identical label values |
| hand-made mask with a nucleus enclosed by another, discard on / off, vs. reference runs | identical (on: enclosed nucleus removed, ids 1..2; off: ids 1..3) |
| `output_labels_only` off | `sample2.ome.zarr/labels/sample2` (NGFF image-label) equals the expected mask, the image copy equals the input; `sample1_Cells_labels.tif` stays standalone (renamed by the tool, no input of that name; warning logged) |

## Verified

- `bilayers-auto validate config.yaml --slurm`: no issues.
- `bilayers-auto command`: prints the generic command; the BIAFLOWS hook builds its own, checked
  in the unit test and the logs: `python3.7 /app/biaflows/wrapper.py --descriptor ... --infolder ... --outfolder ... --gtfolder ... --local -nmc --max_pixels 25 --discard_cells_without_cytoplasm true`.
- `pytest -m "not container"` (9 passed) and `pytest -m container` (3 passed) locally; CI.
- Container on TIFF and export-like OME-Zarr input, both `output_labels_only` values, both values of
  each tool parameter, `run.sh` with Docker; RO-Crate written (config, input reference, outputs).
- The workflow-outputs loader and the notebook on the kept output folders.

## Still to verify

- Not run under Apptainer/Singularity or Podman, nor through BIOMERO/OMERO/Slurm.
- Real (non-synthetic) nuclei masks; uint8/uint32 masks (only uint16 tested).
- The Release workflow (needs the Docker Hub secrets) and the published image.
- Template issues worked around here (reported, not changed in the template): `from-biaflows` fails
  on tab-indented descriptor JSON; `to-biaflows`/`descriptor_from_bilayers` includes the reserved
  `output_labels_only` (as a required BIAFLOWS parameter); `biaflows_tool` does not provide a
  descriptor or keep `HOME` out of the user's home; the skill's `pip install uv` recipe fails on
  Python < 3.8; the tool gets 5-D TIFF from conversion (no option to drop singleton axes).
