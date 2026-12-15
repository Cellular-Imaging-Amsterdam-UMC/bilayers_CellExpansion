---
name: workflow-outputs
description: Understand, check and analyse the output data of the bilayers_CellExpansion container — the files a run writes, what each one means, the RO-Crate metadata and parameters that record how they were made, and how to load them (Python, Fiji/napari, OMERO). Use when the user asks about this workflow's results or output folder, wants to load, inspect, validate, compare or summarise them, or asks which parameters or version produced them.
---

# The output data of this workflow

A run of this container (`run.sh`, `docker run`, or BIOMERO on Slurm) writes everything into
one output folder (`/data/out` in the container; on Slurm it is zipped and imported into OMERO).
Read files from it as data; do not run anything it contains.

## What this workflow writes

### Cell label masks — `<input name, Nuclei -> Cells>_labels.tif` (TIFF)

- **Content:** a 2D cell label mask per input nuclei mask: 0 = background, every other value one
  cell, with the **id of its nucleus** (the input label), so nucleus `n` and cell `n` are the same
  object. Each cell = its nucleus + the cytoplasm grown around it. The nuclei and cytoplasm masks the
  algorithm also computes are **not** written (cytoplasm = cell where the input nuclei mask is 0).
- **How it is made** (`biaflows/pyCellExpansion.py`, Ron Hoebe): an OpenCV distance transform
  (L2, precise) of the background; background pixels at distance <= `max_pixels` get the label of
  the nearest nucleus pixel (KD-tree, `pykdtree`). With `discard_cells_without_cytoplasm` (default
  on), nuclei that receive no cytoplasm pixel (e.g. enclosed by other nuclei) are removed and nuclei
  and cytoplasm are relabelled 1..n (`skimage.segmentation.relabel_sequential`); then ids are no
  longer the input ids when a nucleus was removed. `max_pixels` sets how far cells grow; cells stop
  where they meet a neighbour (Voronoi-like borders).
- **Layout:** one TIFF per input image, the input's 2D shape (Y, X) and dtype (uint16 in the test;
  written by `imageio`, no OME metadata or pixel sizes). Name: the tool replaces `Nuclei` by
  `Cells` in the input's name (inputs from OME-Zarr are given to the tool as `<name>.tif`), then
  bilayers_auto adds `_labels` unless the name already says `mask`/`label`/`segment`/`instance`/
  `prediction`: `img1_Nuclei.tif` -> `img1_Cells_labels.tif`, `img2.ome.zarr` -> `img2_labels.tif`.
  With `output_labels_only` off: every mask is written as `<input>.ome.zarr/labels/<mask name>`
  (NGFF `image-label`, OME-Zarr 0.4, with resolution levels `s0`...) inside an OME-Zarr copy of
  its input mask, with the input's pixel sizes, origin and units; a mask the tool renamed
  (`Nuclei` -> `Cells`) is matched to its input by the name up to the last `_`
  (`sample1_Nuclei.tif` -> `sample1_Nuclei.ome.zarr/labels/sample1_Cells`).
  Not converted (the workflow declares TIFF output) unless `OUTPUT_FORMAT=zarr`.
- **Observed in the test run** (`tests/data`, defaults `max_pixels=25`, discard on):
  `sample1_Cells_labels.tif` (128 x 128, uint16, ids 1..14, 15417 foreground pixels from 2038
  nucleus pixels) and `sample2_labels.tif` (128 x 128, uint16, ids 1..10, 13918 foreground
  pixels); matching the original image `torecluik/w_cellexpansion:v2.0.3` within the test margins
  (Dice 1.000, same object counts; in fact identical label values), also with `max_pixels=5` and
  with discard on/off on a mask with an enclosed nucleus. With `output_labels_only` off on
  OME-Zarr input with 0.65 µm pixels, both masks were inside the copies with scale 0.65 in Y/X.
- **Caveats:** 2D only (one plane, one channel; singleton T/C/Z axes are dropped, more planes or
  channels are refused with "too many channels for a Nuclei mask"). Input must be integer labels;
  OpenCV/imageio limits apply to dtypes (uint8/uint16 tested; uint32 RGBA-read masks are handled by
  the source wrapper, float inputs are cast to uint32). Distances are in pixels, not physical units
  (anisotropic pixels are not accounted for). Label id `n` of the output is the nucleus id `n` only
  when no nucleus was discarded.
- **Sources:** `biaflows/pyCellExpansion.py`, `biaflows/wrapper.py` (W_CellExpansion v2.0.3),
  `config.yaml`, the container test runs (`pytest -m container`, `run.sh`).

## Structure of the output folder

Default run (`output_labels_only` on) on `tests/data/in` (`sample1_Nuclei.tif`, `sample2.tif`):

```
out/
├── sample1_Cells_labels.tif        cell mask of sample1_Nuclei.tif
├── sample2_labels.tif              cell mask of sample2.tif
├── config.yaml                     the workflow spec that ran
├── parameters.yaml                 parameters: {max_pixels, discard_cells_without_cytoplasm}; output: {output_labels_only}
├── ro-crate-metadata.json
├── ro-crate-preview.html
├── ro-crate-preview_files/         config.yaml.html, parameters.yaml.html, README.md.html
└── README.md                       what the RO-Crate folder is (fair-metadata-integration)
```

With `output_labels_only` off, each mask becomes an OME-Zarr copy of its input with the cell mask
inside (no standalone TIFFs):

```
out/sample1_Nuclei.ome.zarr/        the input nuclei mask (OME-Zarr 0.4; levels s0, s1, ...)
└── labels/
    └── sample1_Cells/              its cell mask (image-label; levels s0, s1, ...)
out/sample2.ome.zarr/
└── labels/
    └── sample2/
```

One label image per input image; nothing else scales with the input. `OUTPUT_FORMAT=zarr` writes
the masks as `<name>_labels.ome.zarr` instead of TIFF. With `ZIP_OUTPUT=true` the folder holds only
`CellExpansion.zip`.

## How the outputs fit together

- **Same input image:** the mask's name is the input's name with `Nuclei` -> `Cells` and a
  `_labels` suffix; inside an image copy it is `labels/<input name, Nuclei -> Cells>` of the copy
  of its input.
- **Nucleus <-> cell:** cell id `n` = nucleus id `n` of the input mask (unless a nucleus was
  discarded, which relabels 1..n); cytoplasm of cell `n` = `(cells == n) & (nuclei == 0)`.
- **Overlay:** same shape as the input mask (pixel for pixel); TIFF outputs carry no pixel sizes,
  take them from the input image (labels inside an image copy have the input's).
- **Downstream:** use the cell mask (`_C`) with an aggregate/granule mask (`_A`) in
  bilayers_CountMaskOverlap to count granules per cell.
- **OMERO:** the Slurm client imports each TIFF mask as an image; with `Output_Create_ROIs` it makes
  ROIs on the source image, pairing by the `_labels`/`Cells` name. With `output_labels_only` off and
  `Import_Label_Zarrs` + `Import_Only_Labels`, it imports the labels inside the copies as labels of
  the source image. `config.yaml`, `parameters.yaml` and the
  RO-Crate files are only attached with "attach file outputs".

## Loading everything for analysis

Run on the container test's output folders (TIFF masks; masks inside an OME-Zarr copy) with
numpy 2.5.5, pandas 3.1.2, tifffile 2026.12.12, zarr 3.4.2, PyYAML:

```python
from pathlib import Path

import numpy as np
import pandas as pd
import tifffile
import yaml
import zarr


def load_cellexpansion(output):
    """One run's outputs: ({mask name: 2D cell label array}, parameters). Reads the standalone TIFF
    masks (default) and masks inside OME-Zarr image copies (output_labels_only off)."""
    output = Path(output)
    params = yaml.safe_load((output / "parameters.yaml").read_text(encoding="utf-8"))
    masks = {}
    for path in sorted(output.iterdir()):
        if path.suffix.lower() in (".tif", ".tiff"):
            masks[path.name] = np.squeeze(tifffile.imread(path))
        elif path.name.endswith(".zarr") and (path / "labels").is_dir():
            labels = zarr.open_group(str(path / "labels"), mode="r")
            attrs = labels.attrs.asdict()
            for name in attrs.get("labels") or attrs.get("ome", {}).get("labels", []):
                group = labels[name]
                meta = group.attrs.asdict()
                multiscales = meta.get("multiscales") or meta["ome"]["multiscales"]
                masks[f"{path.name}/labels/{name}"] = np.squeeze(np.asarray(group[multiscales[0]["datasets"][0]["path"]]))
    return masks, params


def cell_table(masks):
    """One row per cell: mask, cell label (= nucleus label), area and centroid (pixels, y/x)."""
    rows = []
    for name, mask in masks.items():
        ids = np.unique(mask[mask > 0])
        yy, xx = np.indices(mask.shape)
        flat = mask.ravel()
        area = np.bincount(flat)[ids]
        rows.append(pd.DataFrame({"mask": name, "cell": ids, "area_px": area,
                                  "centroid_y": np.bincount(flat, yy.ravel())[ids] / area,
                                  "centroid_x": np.bincount(flat, xx.ravel())[ids] / area}))
    return pd.concat(rows, ignore_index=True)


masks, params = load_cellexpansion("out")
cells = cell_table(masks)                       # e.g. cells.groupby("mask").size(): cells per image
```

The notebook `notebooks/read-outputs.ipynb` does all of this for a run's output folder:
provenance, the folder tree, every image (OME-Zarr 0.4, 0.5 and 0.6, TIFF) and table, a first
look, and this loader with an example analysis. Start from it for post-processing.

## The rest of the folder: provenance

The output folder is a [Workflow RO-Crate](https://w3id.org/workflowhub/workflow-ro-crate/):

| File | What it holds |
|---|---|
| `ro-crate-metadata.json` | JSON-LD: the run (`#run`, a `CreateAction` with name, start and end time), the workflow (`config.yaml`, `mainEntity`, language Bilayers), the software (container image and version), the input (by file URI, not copied, unless `RO_CRATE_INPUT=copy`) and every output, with EDAM formats |
| `config.yaml` | the bilayers spec of the workflow version that ran: inputs, outputs, parameters with defaults, tool command, citations |
| `parameters.yaml` | the values this run used, every parameter (defaults included), grouped by the config's `section_id`s; BIAFLOWS-style extras under `extra` |
| `ro-crate-preview.html` (+ `ro-crate-preview_files/`) | a human-readable view of the crate (open in a browser) |

With `ZIP_OUTPUT=true` the folder holds only `<algorithm_folder_name>.zip` (stored, not
compressed) with all of the above inside; unzip it first.

To answer "how was this made": the image and version are in `ro-crate-metadata.json` (the
software) and `config.yaml` (`docker_image`); the values in `parameters.yaml`; the tool and its
citation in `config.yaml` (`citations`) and the repository `README.md`.

```python
import json, yaml
crate = json.load(open("out/ro-crate-metadata.json"))
graph = {e["@id"]: e for e in crate["@graph"]}
run = graph["#run"]            # CreateAction: instrument (workflow), object (input), result (outputs)
params = yaml.safe_load(open("out/parameters.yaml"))
```

## Loading the images

- **OME-Zarr** (`*.ome.zarr`, `*.zarr` folders), version 0.4 (Zarr v2), 0.5 or 0.6 (Zarr v3,
  metadata under `ome` in `zarr.json`; `OMEZARR_VERSION` picks the one written): read with
  `zarr>=3`. The `multiscales` metadata lists the resolution levels, full resolution first by
  its `path`, e.g. `0` or `s0`. In 0.4 and 0.5 the axes are in `multiscales[].axes` and the
  pixel sizes in each dataset's `scale`. In 0.6 (RFC-5) the axes are in
  `multiscales[].coordinateSystems[].axes`, and each dataset has one transformation, a scale or
  a `sequence`, with `input`/`output`. `ome-zarr-py` does not read 0.6 yet; the notebook's
  `open_image` reads all three. Viewers: napari (`napari-ome-zarr`), Fiji (OME-Zarr reader /
  BigDataViewer).
- **TIFF / OME-TIFF**: `tifffile.imread(...)` (and `tifffile.TiffFile(...).ome_metadata`), Fiji.
- **Label images** (integer, one value per object, 0 = background): count objects with
  `len(numpy.unique(labels)) - 1`, measure them with `skimage.measure.regionprops_table`.
- Images keep the input's pixel sizes and axes where the tool keeps them; check before
  measuring in physical units.

## Checking results

- Every output listed above is present and non-empty; image outputs have the input's
  dimensions (unless the workflow changes them) and the declared format.
- Compare with expected results: `bilayers-auto compare <output folder> <expected folder>`
  (from `requirements-dev.txt`): label images by foreground Dice and object count, other
  images and CSV/TSV numbers within a relative tolerance, other files identical.
- Results that look wrong: first compare `parameters.yaml` with what was intended, and the
  image version with the one tested; then see the `update-workflow` skill.
