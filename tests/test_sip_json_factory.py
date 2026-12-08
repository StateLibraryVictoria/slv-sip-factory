from src.sip_json_factory import JsonInventory
import json
import os
import pytest
import pandas as pd


@pytest.fixture
def json_inventory(report_for_transfer_1_multiple_arks, SC_transfer_1):
    j = JsonInventory(report_for_transfer_1_multiple_arks, root_dir=SC_transfer_1)
    return j


def test_load_bag_info(SC_transfer_1, report_for_transfer_1):
    j = JsonInventory(report_for_transfer_1, root_dir=SC_transfer_1)
    bag_info = j.load_bag_info()
    bag_uuid = bag_info.get("Internal-Sender-Identifier")
    assert bag_uuid == ["f4ac41a5-49ef-4cbb-9aa1-e3935efd8ec0"]


def test_load_file_hashes(SC_transfer_1, report_for_transfer_1):
    j = JsonInventory(report_for_transfer_1, root_dir=SC_transfer_1)
    files = j.load_file_checksums()
    print(files)
    example = files.get("\\😂😂😂.msg")
    assert example == "d41d8cd98f00b204e9800998ecf8427e"


def test_build_json_fails_with_no_system_info(SC_transfer_1, report_for_transfer_1):
    j = JsonInventory(report_for_transfer_1, root_dir=SC_transfer_1)
    with pytest.raises(ValueError) as e_info:
        j.build_rosetta_json()


def test_update_rosetta_paths_has_expected_columns(
    SC_transfer_1, report_for_transfer_1_one_ark
):
    j = JsonInventory(report_for_transfer_1_one_ark, root_dir=SC_transfer_1)
    df = j.update_rosetta_paths(j.df)
    df = j.get_file_information(df)
    expected_columns = [
        "physical_path",
        "fileOriginalName",
        "fileOriginalPath",
        "fileSizeBytes",
        "fileCreationDate",
        "fileModificationDate",
        "MD5",
        "SYSTEM",
        "SYSTEM_ID",
    ]
    columns = list(df.columns)
    for c in expected_columns:
        assert c in columns


def test_update_rosetta_paths_has_expected_original_paths(
    SC_transfer_2, report_for_transfer_2_one_id
):
    j = JsonInventory(report_for_transfer_2_one_id, root_dir=SC_transfer_2)
    df = j.update_rosetta_paths(j.df)
    paths = df["fileOriginalPath"].to_list()
    expected = [
        "\\multi_level_folder\\level_2\\یک نمونه فایل کامپیوتری.xlsx",
        "\\multi_level_folder\\level_2\\计算机文件示例.doc",
        "\\multi_level_folder\\קובץ מחשב לדוגמה.doc",
        "\\👪",
        "\\👪\\holiday2003.jpg",
        "\\👪\\😂😂😂.msg",
    ]
    for i in expected:
        assert i in paths


def test_update_rosetta_paths_with_carriers_has_expected_original_paths(
    SC_transfer_5, report_for_transfer_5_one_ark
):
    j = JsonInventory(report_for_transfer_5_one_ark, root_dir=SC_transfer_5)
    df = j.df.iloc[j.df["TYPE"] == "File"]
    df = j.update_rosetta_paths(df)
    paths = df["fileOriginalPath"].to_list()
    expected = [
        "\\OM-1\\ACCESS\\file01.txt",
        "\\OM-1\\ACCESS\\folder_1\\file02.txt",
    ]
    for i in expected:
        assert i in paths


def test_update_rosetta_paths_has_expected_physical_paths(
    SC_transfer_2, report_for_transfer_2_one_id
):
    j = JsonInventory(report_for_transfer_2_one_id, root_dir=SC_transfer_2)
    df = j.update_rosetta_paths(j.df)
    paths = df["physical_path"].to_list()
    print(paths)
    for p in paths:
        assert os.path.exists(p)


def test_generate_inventory_retains_correct_original_path(json_inventory):
    json_data = json_inventory.build_rosetta_json().get("json")
    json_data.sort()
    expected = "\\😂😂😂.msg"
    result = json.loads(json_data[3][0][1])[0]
    result = result.get("fileOriginalPath")
    assert result == expected


def test_normalise_physical_path_capitalises_location(json_inventory):
    p = os.getcwd()
    expected = p[0].capitalize() + p[1:]
    result = json_inventory._normalise_physical_path(p)
    assert result == expected


def test_noramlise_physical_path_is_path_that_exists(json_inventory):
    p = os.getcwd()
    result = json_inventory._normalise_physical_path(p)
    assert os.path.exists(result)


@pytest.mark.parametrize("filename", [("test.txt"), ("😂😂😂.msg")])
def test_normalise_physical_path_works_for_files(json_inventory, tmp_path, filename):
    f = tmp_path / filename
    f.write_text("test", encoding="utf-8")
    result = json_inventory._normalise_physical_path(f)
    assert os.path.exists(result)


def test_build_rosetta_json_multiark_sip_has_record_for_each_file(
    report_for_transfer_1_multiple_arks, SC_transfer_1
):
    report = report_for_transfer_1_multiple_arks
    j = JsonInventory(report, root_dir=SC_transfer_1)
    json = j.build_rosetta_json().get("json")
    files = report["TYPE"].loc[lambda x: x == "File"].to_list()
    expected = len(files)
    result = len(json)
    assert result == expected


def test_build_rosetta_json_single_ark_sip_has_one_record(
    report_for_transfer_1_one_ark, SC_transfer_1
):
    report = report_for_transfer_1_one_ark
    j = JsonInventory(report, root_dir=SC_transfer_1)
    json = j.build_rosetta_json().get("json")
    expected = 1
    result = len(json)
    assert result == expected


def test_get_access_policy_sets_policy(report_for_transfer_1_one_ark, SC_transfer_1):
    report_for_transfer_1_one_ark["ACCESS_CODE"] = [
        "100",
        "100",
        "100",
        "100",
        "100",
    ]
    rosetta_map = {100: "LOW-RISK", 200: "HIGH-RISK"}
    j = JsonInventory(
        report_for_transfer_1_one_ark, SC_transfer_1, rosetta_access_map=rosetta_map
    )
    policy = j.get_access_policy(report_for_transfer_1_one_ark)
    assert policy == "LOW-RISK"


def test_get_access_policy_sets_strictest_policy(
    report_for_transfer_1_one_ark, SC_transfer_1
):
    report_for_transfer_1_one_ark["ACCESS_CODE"] = [
        "100",
        "100",
        "100",
        "200",
        "200",
    ]
    rosetta_map = {100: "LOW-RISK", 200: "HIGH-RISK"}
    j = JsonInventory(
        report_for_transfer_1_one_ark, SC_transfer_1, rosetta_access_map=rosetta_map
    )
    policy = j.get_access_policy(report_for_transfer_1_one_ark)
    assert policy == "HIGH-RISK"


def test_get_access_policy_ignores_strings(
    report_for_transfer_1_one_ark, SC_transfer_1
):
    report_for_transfer_1_one_ark["ACCESS_CODE"] = [
        "",
        "",
        "weird",
        "200",
        "200",
    ]
    rosetta_map = {100: "LOW-RISK", 200: "HIGH-RISK"}
    j = JsonInventory(
        report_for_transfer_1_one_ark, SC_transfer_1, rosetta_access_map=rosetta_map
    )
    policy = j.get_access_policy(report_for_transfer_1_one_ark)
    assert policy == "HIGH-RISK"


def test_get_access_policy_defaults_to_highest_when_unreadable(
    report_for_transfer_1_one_ark, SC_transfer_1
):
    report_for_transfer_1_one_ark["ACCESS_CODE"] = [
        "",
        "",
        "weird",
        "weird",
        "weird",
    ]
    rosetta_map = {100: "LOW-RISK", 200: "HIGH-RISK"}
    j = JsonInventory(
        report_for_transfer_1_one_ark, SC_transfer_1, rosetta_access_map=rosetta_map
    )
    policy = j.get_access_policy(report_for_transfer_1_one_ark)
    assert policy == "HIGH-RISK"


def test_representation_type_defaults_to_PRESERVATION_when_list_not_supplied(
    report_for_transfer_1_one_ark, SC_transfer_1
):
    j = JsonInventory(report_for_transfer_1_one_ark, SC_transfer_1)
    df = j.process_type(j.df)
    type = list(set(df["PRES_TYPE"].to_list()))
    assert type == ["PRESERVATION"]


def test_representation_type_defaults_to_PRESERVATION_when_no_flags_present(
    report_for_transfer_1_one_ark, SC_transfer_1
):
    j = JsonInventory(
        report_for_transfer_1_one_ark,
        SC_transfer_1,
        type_flag_list=["PRESERVATION", "ACCESS"],
    )
    df = j.update_rosetta_paths(j.df)
    df = j.process_type(df)
    type = list(set(df["PRES_TYPE"].to_list()))
    assert type == ["PRESERVATION"]


def test_representation_type_flags_parsed_from_folders(
    report_for_transfer_4, SC_transfer_4
):
    j = JsonInventory(
        report_for_transfer_4,
        SC_transfer_4,
        type_flag_list=["PRESERVATION", "ACCESS"],
    )
    df = j.update_rosetta_paths(j.df)
    df = j.process_type(df)
    type = list(set(df["PRES_TYPE"].to_list()))
    print(df["fileOriginalPath"].head())
    print(df["fileOriginalPath"].tail())
    expected = ["", "ACCESS", "PRESERVATION"]
    type.sort()
    expected.sort()
    assert type == expected


def test_representation_type_flags_not_removed_from_fileOriginalPath(
    report_for_transfer_4, SC_transfer_4
):
    j = JsonInventory(
        report_for_transfer_4,
        SC_transfer_4,
        type_flag_list=["PRESERVATION", "ACCESS"],
    )
    df = j.update_rosetta_paths(j.df)
    df = j.process_type(df)
    paths = df["fileOriginalPath"].to_list()
    expected = "\\PRESERVATION\\multi_level_folder\\level_2\\计算机文件示例.doc"
    assert expected in paths


def test_representation_type_fileOriginalPath_unchanged_when_no_flags_present(
    report_for_transfer_1_one_ark, SC_transfer_1
):
    j = JsonInventory(
        report_for_transfer_1_one_ark,
        SC_transfer_1,
        type_flag_list=["PRESERVATION", "ACCESS"],
    )
    df = j.update_rosetta_paths(j.df)
    expected_paths = df["fileOriginalPath"].to_list()
    df = j.process_type(df)
    paths = df["fileOriginalPath"].to_list()
    assert expected_paths == paths


def test_representation_type_files_not_in_flag_dirs_are_ignored(
    report_for_transfer_4, SC_transfer_4
):
    j = JsonInventory(
        report_for_transfer_4,
        SC_transfer_4,
        type_flag_list=["PRESERVATION", "ACCESS"],
    )
    data = j.build_representations(j.df)
    json_data = [x[1] for x in data]
    json_data = ",".join(json_data)
    assert "example.msg" not in json_data


def test_build_representation_access_is_none_when_not_present(
    report_for_transfer_1, SC_transfer_1
):
    j = JsonInventory(
        report_for_transfer_1,
        SC_transfer_1,
        type_flag_list=["PRESERVATION", "ACCESS"],
    )
    data = j.build_representations(j.df)
    access = data[1][1]
    assert access is None


def test_build_representation_builds_pres_and_access(
    report_for_transfer_4, SC_transfer_4
):
    j = JsonInventory(
        report_for_transfer_4,
        SC_transfer_4,
        type_flag_list=["PRESERVATION", "ACCESS"],
    )
    data = j.build_representations(j.df)
    contents = [x[1] for x in data]
    for content in contents:
        assert content is not None


def test_build_representation_tags_reps_in_order(report_for_transfer_4, SC_transfer_4):
    j = JsonInventory(
        report_for_transfer_4,
        SC_transfer_4,
        type_flag_list=["PRESERVATION", "ACCESS"],
    )
    data = j.build_representations(j.df)
    labels = [x[0] for x in data]
    expected = ["PRESERVATION", "ACCESS"]
    assert labels == expected


def test_build_representation_parses_carrier_with_pres_and_access(
    report_for_transfer_5_one_ark, SC_transfer_5
):
    j = JsonInventory(
        report_for_transfer_5_one_ark,
        SC_transfer_5,
        type_flag_list=["PRESERVATION", "ACCESS"],
    )
    row_one = j.df.iloc[[0]]
    filter = os.path.join(SC_transfer_5, "data", "OM-1")
    filter = filter[0].upper() + filter[1:]
    print(filter)
    df = j.df.iloc[j.df.FILE_PATH.str.startswith(filter)]
    df = df.iloc[df.TYPE == "File"]
    df = pd.concat([row_one, df])
    data = j.build_representations(df, carrier_id="OM-1")
    print(data)
    labels = [x[0] for x in data]
    expected = ["PRESERVATION", "ACCESS"]
    contents = [x[1] for x in data]

    assert labels == expected
    for c in contents:
        assert c is not None
    files = json.loads(contents[0])
    filenames = [x.get("fileOriginalName") for x in files]
    filenames.sort()
    expected = ["disc_image.bin", "disc_image.cue", "disc_image.log"]
    expected.sort()
    assert expected == filenames
    files = json.loads(contents[1])
    filenames = [x.get("fileOriginalName") for x in files]
    filenames.sort()
    expected = ["file01.txt", "file02.txt"]
    expected.sort()
    assert expected == filenames


def test_build_representation_parses_carrier_with_pres_only(
    report_for_transfer_5_one_ark, SC_transfer_5
):
    j = JsonInventory(
        report_for_transfer_5_one_ark,
        SC_transfer_5,
        type_flag_list=["PRESERVATION", "ACCESS"],
    )
    row_one = j.df.iloc[[0]]
    filter = os.path.join(SC_transfer_5, "data", "OM-2")
    filter = filter[0].upper() + filter[1:]
    print(filter)
    df = j.df.iloc[j.df.FILE_PATH.str.startswith(filter)]
    df = df.iloc[df.TYPE == "File"]
    df = pd.concat([row_one, df])
    data = j.build_representations(df, carrier_id="OM-2")
    print(data)
    labels = [x[0] for x in data]
    expected = ["PRESERVATION", "ACCESS"]
    contents = [x[1] for x in data]

    assert labels == expected
    assert contents[0] is not None
    assert contents[1] is None
    files = json.loads(contents[0])
    filenames = [x.get("fileOriginalName") for x in files]
    filenames.sort()
    expected = ["my_disc.iso", "my_disc.log"]
    expected.sort()
    assert expected == filenames


def test_build_rosetta_json_parses_carriers_with_pres_only(
    report_for_transfer_5_one_ark, SC_transfer_5
):
    j = JsonInventory(
        report_for_transfer_5_one_ark,
        SC_transfer_5,
        type_flag_list=["PRESERVATION", "ACCESS"],
    )
    data = j.build_rosetta_json(False, "OM-2")
    data = data.get("json")
    pres = data[0][0][1]
    # json string contains both files
    assert '"fileOriginalName":"my_disc.iso"' in pres
    assert '"fileOriginalName":"my_disc.log"' in pres
    # no access copy
    assert data[0][1][1] is None
