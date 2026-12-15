"""Checks for this workflow: the config, the arguments the Slurm client sends, the BIAFLOWS call the
tool hook makes, the Dockerfile, and (marker ``container``, needs Docker) the container itself on
the test data in tests/data, compared within margins (Dice, object counts) with a reference run of
the original W_CellExpansion v2.0.3 image (tests/data/README.md)."""
import json
import shutil
import sys
from pathlib import Path, PurePosixPath

import numpy as np
import pytest
import tifffile

from bilayers_auto import BilayersSpec, run
from bilayers_auto.cli import main as bilayers_auto_cli
from bilayers_auto.compare import compare_images, read_image
from bilayers_auto.contract import add_omero_metadata, slurm_argv

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config.yaml"
DATA = Path(__file__).resolve().parent / "data"
TEMPLATE_TAG = "v0.2.1"
# expected label image of each input (the original wrapper replaces "Nuclei" by "Cells" in the name)
EXPECTED = {"sample1_Nuclei": "sample1_Cells.tif", "sample2": "sample2.tif"}

sys.path.insert(0, str(ROOT))
import wrapper  # noqa: E402 - the container entrypoint, for its tool hook


def test_config_is_valid_for_bilayers_and_the_slurm_client():
    assert bilayers_auto_cli(["validate", str(CONFIG), "--slurm"]) == 0


def test_slurm_arguments_resolve(tmp_path):
    spec = BilayersSpec(CONFIG)
    values = spec.parse_args(slurm_argv(CONFIG, tmp_path))
    assert values.inputs["infolder"] == tmp_path / "data" / "in"
    assert values.outputs["outfolder"] == tmp_path / "data" / "out"
    assert values.params == {"max_pixels": 25, "discard_cells_without_cytoplasm": True, "output_labels_only": True}
    values = spec.parse_args(slurm_argv(CONFIG, PurePosixPath("/"), max_pixels=5,
                                        discard_cells_without_cytoplasm=False, output_labels_only=False))
    assert values.params == {"max_pixels": 5, "discard_cells_without_cytoplasm": False, "output_labels_only": False}


def _fake_biaflows_wrapper(tmp_path: Path) -> tuple[Path, Path]:
    record = tmp_path / "record.json"
    fake = tmp_path / "fake_wrapper.py"
    fake.write_text(
        "import json, os, pathlib, sys\n"
        "argv = sys.argv[1:]\n"
        "import tifffile\n"
        "descriptor = json.loads(pathlib.Path(argv[argv.index('--descriptor') + 1]).read_text())\n"
        "infolder = pathlib.Path(argv[argv.index('--infolder') + 1])\n"
        "shapes = {path.name: list(tifffile.imread(path).shape) for path in sorted(infolder.iterdir())}\n"
        f"pathlib.Path({str(record)!r}).write_text(json.dumps("
        "{'argv': argv, 'descriptor': descriptor, 'home': os.environ['HOME'], 'shapes': shapes}))\n"
        "out = pathlib.Path(argv[argv.index('--outfolder') + 1])\n"
        "(out / 'result.txt').write_text('done')\n"
    )
    return fake, record


@pytest.mark.parametrize("user_params, expected", [
    ({}, ["--max_pixels", "25", "--discard_cells_without_cytoplasm", "true"]),
    ({"max_pixels": 5, "discard_cells_without_cytoplasm": False, "output_labels_only": False},
     ["--max_pixels", "5", "--discard_cells_without_cytoplasm", "false"]),
])
def test_tool_hook_calls_the_biaflows_wrapper(tmp_path, monkeypatch, user_params, expected):
    """wrapper.py calls the original BIAFLOWS wrapper with BIAFLOWS arguments, the descriptor
    biaflows_tool writes (parameter types) and HOME in the work folder; output_labels_only is not passed."""
    fake, record = _fake_biaflows_wrapper(tmp_path)
    monkeypatch.setattr(wrapper, "BIAFLOWS_WRAPPER", [sys.executable, str(fake)])
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    job = tmp_path / "job"
    shutil.copytree(DATA / "in", job / "data" / "in")
    argv = slurm_argv(CONFIG, job, **user_params)
    assert run(argv, spec=CONFIG, tool=wrapper.tool, ro_crate=False) == 0
    received = json.loads(record.read_text())
    argv = received["argv"]
    assert Path(argv[argv.index("--infolder") + 1]).parts[-2:] == ("plain", "infolder")
    assert received["shapes"] == {"sample1_Nuclei.tif": [128, 128], "sample2.tif": [128, 128]}
    assert argv[argv.index("--outfolder") + 1] == str(job / "data" / "out")
    assert "--local" in argv and "-nmc" in argv
    assert argv[-4:] == expected
    assert "--output_labels_only" not in argv
    types = {param["id"]: param["type"] for param in received["descriptor"]["inputs"]}
    assert types == {"max_pixels": "Number", "discard_cells_without_cytoplasm": "Boolean"}
    assert Path(received["home"]).name == "home"
    assert Path(received["home"]).parent.name.startswith("bilayers-work-")
    assert (job / "data" / "out" / "result.txt").read_text() == "done"


def test_tool_hook_gives_the_tool_2d_tiffs(tmp_path, monkeypatch):
    """(OME-)TIFF as the Slurm client provides it (TCZYX): the tool gets it without singleton axes."""
    from bilayers_auto.sample_data import Synthetic, write_synthetic

    fake, record = _fake_biaflows_wrapper(tmp_path)
    monkeypatch.setattr(wrapper, "BIAFLOWS_WRAPPER", [sys.executable, str(fake)])
    job = tmp_path / "job"
    [image] = write_synthetic(job / "data" / "in", spec=Synthetic(size=32), as_zarr=False, name="cells")
    assert tifffile.imread(image, squeeze=False).ndim > 2  # TCZYX(S)
    assert run(slurm_argv(CONFIG, job), spec=CONFIG, tool=wrapper.tool, ro_crate=False) == 0
    assert json.loads(record.read_text())["shapes"] == {"cells.tif": [32, 32]}


def _instructions(keyword: str) -> list[str]:
    lines = (ROOT / "Dockerfile").read_text().splitlines()
    return [line.split(None, 1)[1] for line in lines if line.upper().startswith(keyword + " ")]


def test_dockerfile_entrypoint_is_wrapper():
    assert _instructions("ENTRYPOINT")[-1] == '["/opt/bilayers/bin/python", "/app/wrapper.py"]'


def test_dockerfile_base_images_are_fully_qualified_and_no_user():
    for base in _instructions("FROM"):
        assert "." in base.split()[0].split("/")[0], base
    assert _instructions("USER") == []


def test_template_is_pinned_to_its_release_tag():
    pin = f"bilayers-auto-container.git@{TEMPLATE_TAG}"
    assert pin in (ROOT / "Dockerfile").read_text()
    assert pin in (ROOT / "requirements-dev.txt").read_text()


def test_no_descriptor_shadows_config():
    """The Slurm client reads descriptor.json/descriptor.yaml before config.yaml."""
    assert not [name for name in ("descriptor.json", "descriptor.yaml") if (ROOT / name).exists()]


# --- the container (needs Docker) ----------------------------------------------------------------

def _assert_labels_match(outputs: dict[str, Path]) -> None:
    """Each cell mask within the container test's margins of the reference (Dice, object count)."""
    for stem, name in EXPECTED.items():
        ok, detail = compare_images(read_image(outputs[stem]), tifffile.imread(DATA / "expected" / name), mode="labels")
        assert ok, f"{stem}: {detail}"


def _ome_zarr_sample(folder: Path, pixel_size: float | None = None) -> Path:
    """The test inputs as OME-Zarr, as the Slurm client exports them (omero block), optionally with
    a pixel size in Y and X."""
    from bilayers_auto.conversion import ZARR, convert

    for tiff in sorted((DATA / "in").glob("*.tif")):
        for store in convert(tiff, folder, ZARR):
            add_omero_metadata(store)
            if pixel_size:
                document, multiscale = _multiscale(store)
                axes = [axis["name"] if isinstance(axis, dict) else axis for axis in multiscale["axes"]]
                for dataset in multiscale["datasets"]:
                    for transform in dataset["coordinateTransformations"]:
                        if transform["type"] == "scale":
                            transform["scale"] = [value * pixel_size if axis in "yx" else value
                                                  for axis, value in zip(axes, transform["scale"])]
                _attributes_file(store).write_text(json.dumps(document), encoding="utf-8")
    return folder


def _attributes_file(store: Path) -> Path:
    return store / "zarr.json" if (store / "zarr.json").exists() else store / ".zattrs"


def _multiscale(store: Path) -> tuple[dict, dict]:
    """(attributes document, first multiscale) of an OME-Zarr image (zarr v2 or v3)."""
    document = json.loads(_attributes_file(store).read_text(encoding="utf-8"))
    attrs = document.get("attributes", {}).get("ome", document)
    return document, attrs["multiscales"][0]


def _yx_scale(store: Path) -> list[float]:
    _, multiscale = _multiscale(store)
    axes = [axis["name"] if isinstance(axis, dict) else axis for axis in multiscale["axes"]]
    [scale] = [transform["scale"] for transform in multiscale["datasets"][0]["coordinateTransformations"]
               if transform["type"] == "scale"]
    return [value for axis, value in zip(axes, scale) if axis in "yx"]


@pytest.mark.container
def test_container_on_tiff_input(tmp_path):
    from bilayers_auto.container_test import container_test

    container_test(CONFIG, sample=DATA / "in", expected=DATA / "expected", keep=tmp_path / "job")
    out = tmp_path / "job" / "data" / "out"
    _assert_labels_match({"sample1_Nuclei": out / "sample1_Cells_labels.tif", "sample2": out / "sample2_labels.tif"})
    assert (out / "ro-crate-metadata.json").exists()


@pytest.mark.container
def test_container_on_export_like_ome_zarr(tmp_path):
    """OME-Zarr as the Slurm client exports it: converted to TIFF for the tool, same results."""
    from bilayers_auto.container_test import container_test

    sample = _ome_zarr_sample(tmp_path / "in")
    container_test(CONFIG, sample=sample, expected=DATA / "expected", keep=tmp_path / "job")
    out = tmp_path / "job" / "data" / "out"
    labels = {path.name: path for path in out.iterdir() if "_labels" in path.name}
    _assert_labels_match({stem: next(path for name, path in labels.items() if name.startswith(EXPECTED[stem][:-4]))
                          for stem in EXPECTED})


@pytest.mark.container
def test_container_labels_inside_image_copies(tmp_path):
    """output_labels_only off: each cell mask goes into an OME-Zarr copy of its input, also the one
    the tool renamed (sample1_Nuclei -> sample1_Cells, matched by the name up to the last "_"), with
    the input's pixel size."""
    from bilayers_auto.container_test import container_test

    sample = _ome_zarr_sample(tmp_path / "in", pixel_size=0.65)
    container_test(CONFIG, sample=sample, keep=tmp_path / "job", params={"output_labels_only": False})
    out = tmp_path / "job" / "data" / "out"
    copies = {"sample1_Nuclei": ("sample1_Nuclei.ome.zarr", "sample1_Cells"), "sample2": ("sample2.ome.zarr", "sample2")}
    assert sorted(path.name for path in out.iterdir() if path.name.endswith(".zarr")) == sorted(
        image for image, _ in copies.values())
    assert not [path.name for path in out.iterdir() if path.suffix == ".tif"]  # no standalone label image
    _assert_labels_match({stem: out / image / "labels" / label for stem, (image, label) in copies.items()})
    for stem, (image, label) in copies.items():
        assert _yx_scale(out / image / "labels" / label) == pytest.approx(_yx_scale(out / image)), stem
        assert _yx_scale(out / image) == pytest.approx([0.65, 0.65]), stem
        assert np.array_equal(read_image(out / image), tifffile.imread(DATA / "in" / f"{stem}.tif"))
