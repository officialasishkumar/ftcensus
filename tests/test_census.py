from ftcensus.census import GIL_MOD_RX, blocker, classify_files, norm, wheel_tags


def test_wheel_tags_and_classify():
    assert wheel_tags("numpy-2.5.5-cp314-cp314t-manylinux_2_28_aarch64.whl") == ("cp314", "cp314t", "manylinux_2_28_aarch64")
    files = [{"filename": "x-1.0-cp314-cp314t-manylinux_2_28_aarch64.whl"},
             {"filename": "x-1.0-cp313-cp313-manylinux_2_28_aarch64.whl"},
             {"filename": "x-1.0.tar.gz"}]
    c = classify_files(files)
    assert c["has_cp314t"] and c["sdist"] and not c["pure"] and c["gil_abis"] == ["cp313"]
    assert classify_files([{"filename": "y-1-py3-none-any.whl"}])["pure"]


def test_blocker_from_uv_message():
    log = ("  x No solution found when resolving dependencies:\n  `-> Because grpcio==1.76.0 has no wheels with a "
           "matching Python ABI tag (e.g., `cp314t`) and you require grpcio==1.76.0, we can conclude ...")
    assert blocker(log) == "grpcio"
    assert blocker("nothing useful") is None
    uv = ("Because grpcio==1.86.0 has no usable wheels and only grpcio<=1.86.0 is\n available ...\n"
          "hint: Wheels are required for `grpcio` because building from source is disabled")
    assert blocker(uv) == "grpcio"


def test_gil_warning_regex():
    msg = ("The global interpreter lock (GIL) has been enabled to load module 'google._upb._message', which has not "
           "declared that it can run safely without the GIL.")
    assert GIL_MOD_RX.search(msg).group(1) == "google._upb._message"
    assert norm("Typing_Extensions") == "typing-extensions"
