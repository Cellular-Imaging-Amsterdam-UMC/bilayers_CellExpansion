# Test data

The source (W_CellExpansion v2.0.3) has no test data, so the inputs are synthetic and the expected
outputs come from a reference run of the original workflow image.

- `in/`: two 128x128 uint16 nuclei label masks, the ground-truth labels of `bilayers-auto
  synthetic` (bilayers-auto-container v0.2.0):
  - `sample1_Nuclei.tif`: `bilayers-auto synthetic <tmp> --expected in --name sample1_Nuclei --format tiff --size 128 --objects 14 --radius 7 --seed 1` (14 nuclei)
  - `sample2.tif`: `bilayers-auto synthetic <tmp> --expected in --name sample2 --format tiff --size 128 --objects 10 --radius 6 --seed 2` (10 nuclei)
- `expected/`: the outputs of the original image `torecluik/w_cellexpansion:v2.0.3` (the
  published image of the pinned release) on `in/`, with the default parameters:

  ```
  docker run --rm -v <job>:/data torecluik/w_cellexpansion:v2.0.3 --infolder /data/in \
    --outfolder /data/out --gtfolder /data/gt --local -nmc --max_pixels 25 \
    --discard_cells_without_cytoplasm true
  ```

  `sample1_Cells.tif` (14 cells) and `sample2.tif` (10 cells). The container's outputs
  (`sample1_Cells_labels.tif`, `sample2_labels.tif`) have the same label values.

Generated data, no third-party license applies.
