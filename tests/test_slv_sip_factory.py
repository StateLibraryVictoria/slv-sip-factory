import os
from src.slv_sip_factory import SlvSipFactory
from conftest import COMMON_BAG_UUID
import pandas as pd
from shutil import copy


def test_slv_sip_factory_compiles_events(transfer_df, big_validation_df):
    factory = SlvSipFactory(validation_df=big_validation_df, transfer_df=transfer_df)
    events = factory.compile_events(COMMON_BAG_UUID)
    events = events.get("events")
    assert len(events) == 4


def test_slv_sip_factory_creates_sips_from_json_multi_ark(
    report_for_transfer_1_multiple_arks,
    SC_transfer_1,
    tmp_path,
    transfer_df,
    big_validation_df,
):
    uuid = "f4ac41a5-49ef-4cbb-9aa1-e3935efd8ec0"
    factory = SlvSipFactory(validation_df=big_validation_df, transfer_df=transfer_df)
    output_dir = tmp_path / "folder"
    output_dir.mkdir()
    print(output_dir)
    factory.build_sip_from_manifest(
        bag_uuid=uuid,
        input_dir=SC_transfer_1,
        output_dir=output_dir,
        sip_title="test-sip",
        transfer_manifest=report_for_transfer_1_multiple_arks,
    )
    transfer_count = len(os.listdir(output_dir))
    assert transfer_count == 4
    transfer_out = os.listdir(output_dir)[0]
    manifest = os.path.join(output_dir, transfer_out, "content", "mets.xml")
    assert os.path.exists(manifest)
    data_files = os.listdir(
        os.path.join(output_dir, transfer_out, "content", "streams")
    )
    assert len(data_files) == 1


# not working
def test_slv_sip_factory_creates_sips_from_json_multi_ark_as_one_transfer(
    report_for_transfer_1_multiple_arks,
    SC_transfer_1,
    tmp_path,
    transfer_df,
    big_validation_df,
):
    uuid = "f4ac41a5-49ef-4cbb-9aa1-e3935efd8ec0"
    factory = SlvSipFactory(validation_df=big_validation_df, transfer_df=transfer_df)
    output_dir = tmp_path / "folder"
    output_dir.mkdir()
    print(output_dir)
    factory.build_sip_from_manifest(
        bag_uuid=uuid,
        input_dir=SC_transfer_1,
        output_dir=output_dir,
        sip_title="test-sip",
        transfer_manifest=report_for_transfer_1_multiple_arks,
    )
    factory.pack_single_sip(output_dir, "packed_sip")
    sip_count = len(os.listdir(output_dir))
    assert sip_count == 1
    ie_count = len(
        os.listdir(os.path.join(output_dir, "packed_sip", "content", "streams"))
    )
    assert ie_count == 4
    manifest = os.path.join(output_dir, "packed_sip", "content", "packed_sip_0.xml")
    assert os.path.exists(manifest)
    data_files = os.listdir(
        os.path.join(output_dir, "packed_sip", "content", "streams", "packed_sip_0")
    )
    assert len(data_files) == 1


def test_slv_sip_factory_splits_files(
    report_for_transfer_1_one_ark,
    SC_transfer_1,
    tmp_path,
    transfer_df,
    big_validation_df,
):
    uuid = "f4ac41a5-49ef-4cbb-9aa1-e3935efd8ec0"
    factory = SlvSipFactory(validation_df=big_validation_df, transfer_df=transfer_df)
    output_dir = tmp_path / "folder"
    output_dir.mkdir()
    print(output_dir)
    factory.build_sip_from_manifest(
        bag_uuid=uuid,
        input_dir=SC_transfer_1,
        output_dir=output_dir,
        sip_title="test-sip",
        transfer_manifest=report_for_transfer_1_one_ark,
        split_ies=True,
    )
    transfer_count = len(os.listdir(output_dir))
    assert transfer_count == 4
    transfer_out = os.listdir(output_dir)[0]
    manifest = os.path.join(output_dir, transfer_out, "content", "mets.xml")
    assert os.path.exists(manifest)
    data_files = os.listdir(
        os.path.join(output_dir, transfer_out, "content", "streams")
    )
    assert len(data_files) == 1


def test_slv_sip_factory_creates_sip_from_json(
    report_for_transfer_1_one_ark,
    SC_transfer_1,
    tmp_path,
    transfer_df,
    big_validation_df,
):
    uuid = "f4ac41a5-49ef-4cbb-9aa1-e3935efd8ec0"
    factory = SlvSipFactory(validation_df=big_validation_df, transfer_df=transfer_df)
    output_dir = tmp_path / "folder"
    output_dir.mkdir()
    factory.build_sip_from_manifest(
        bag_uuid=uuid,
        input_dir=SC_transfer_1,
        output_dir=output_dir,
        sip_title="test-sip",
        transfer_manifest=report_for_transfer_1_one_ark,
    )
    transfer_count = len(os.listdir(output_dir))
    assert transfer_count == 1
    transfer_out = os.listdir(output_dir)[0]
    manifest = os.path.join(output_dir, transfer_out, "content", "mets.xml")
    assert os.path.exists(manifest)
    data_files = os.listdir(
        os.path.join(output_dir, transfer_out, "content", "streams")
    )
    assert len(data_files) == 4


def test_slv_sip_factory_creates_sip_with_hierarchy(
    report_for_transfer_2_one_id,
    SC_transfer_2,
    tmp_path,
    transfer_df,
    big_validation_df,
):
    uuid = "7fc12852-05ff-4405-abef-459d24aaa6aa"
    factory = SlvSipFactory(validation_df=big_validation_df, transfer_df=transfer_df)
    output_dir = tmp_path / "folder"
    output_dir.mkdir()
    factory.build_sip_from_manifest(
        bag_uuid=uuid,
        input_dir=SC_transfer_2,
        output_dir=output_dir,
        sip_title="test-sip",
        transfer_manifest=report_for_transfer_2_one_id,
    )
    transfer_count = len(os.listdir(output_dir))
    assert transfer_count == 1
    transfer_out = os.listdir(output_dir)[0]
    manifest = os.path.join(output_dir, transfer_out, "content", "mets.xml")
    assert os.path.exists(manifest)
    streams = os.path.join(output_dir, transfer_out, "content", "streams")
    file_count = sum(len(files) for root, dir, files in os.walk(streams))
    assert file_count == 6

    # no access statement example

    # access statement example


def test_applies_test_access_policy(
    report_for_transfer_1_multiple_arks,
    SC_transfer_1,
    tmp_path,
    transfer_df,
    big_validation_df,
):
    uuid = "f4ac41a5-49ef-4cbb-9aa1-e3935efd8ec0"
    rosetta_map = {100: "TEST-POLICY", 200: "TEST-2"}
    factory = SlvSipFactory(
        validation_df=big_validation_df,
        transfer_df=transfer_df,
        rosetta_access_map=rosetta_map,
    )
    report_for_transfer_1_multiple_arks["ACCESS_CODE"] = "100"
    output_dir = tmp_path / "folder"
    output_dir.mkdir()
    print(output_dir)
    factory.build_sip_from_manifest(
        bag_uuid=uuid,
        input_dir=SC_transfer_1,
        output_dir=output_dir,
        sip_title="test-sip",
        transfer_manifest=report_for_transfer_1_multiple_arks,
    )
    transfer_out = os.listdir(output_dir)[0]
    manifest = os.path.join(output_dir, transfer_out, "content", "mets.xml")
    line_found = False
    with open(manifest, "r") as m:
        for line in m.readlines():
            print(line)
            if '<key id="policyId">TEST-POLICY</key>' in line:
                line_found = True
            elif "</mets:rightsMD>" in line:
                break
        assert line_found


def test_applies_strictest_access_policy(
    report_for_transfer_1_one_ark,
    SC_transfer_1,
    tmp_path,
    transfer_df,
    big_validation_df,
):
    uuid = "f4ac41a5-49ef-4cbb-9aa1-e3935efd8ec0"
    rosetta_map = {100: "LOW-RISK", 200: "HIGH-RISK"}
    factory = SlvSipFactory(
        validation_df=big_validation_df,
        transfer_df=transfer_df,
        rosetta_access_map=rosetta_map,
    )
    report_for_transfer_1_one_ark["ACCESS_CODE"] = [
        "100",
        "100",
        "100",
        "200",
        "200",
    ]
    output_dir = tmp_path / "folder"
    output_dir.mkdir()
    print(output_dir)
    factory.build_sip_from_manifest(
        bag_uuid=uuid,
        input_dir=SC_transfer_1,
        output_dir=output_dir,
        sip_title="test-sip",
        transfer_manifest=report_for_transfer_1_one_ark,
    )
    transfer_out = os.listdir(output_dir)[0]
    manifest = os.path.join(output_dir, transfer_out, "content", "mets.xml")
    line_found = False
    with open(manifest, "r") as m:
        for line in m.readlines():
            if '<key id="policyId">HIGH-RISK</key>' in line:
                line_found = True
            elif "</mets:rightsMD>" in line:
                break
        assert line_found


def test_applies_access_highest_policy_when_data_is_empty(
    report_for_transfer_1_multiple_arks,
    SC_transfer_1,
    tmp_path,
    transfer_df,
    big_validation_df,
):
    uuid = "f4ac41a5-49ef-4cbb-9aa1-e3935efd8ec0"
    rosetta_map = {100: "LOW-RISK", 200: "HIGH-RISK"}
    factory = SlvSipFactory(
        validation_df=big_validation_df,
        transfer_df=transfer_df,
        rosetta_access_map=rosetta_map,
    )
    report_for_transfer_1_multiple_arks["ACCESS_CODE"] = [
        "",
        "",
        "Weird",
        "200",
        "200",
    ]
    output_dir = tmp_path / "folder"
    output_dir.mkdir()
    print(output_dir)
    factory.build_sip_from_manifest(
        bag_uuid=uuid,
        input_dir=SC_transfer_1,
        output_dir=output_dir,
        sip_title="test-sip",
        transfer_manifest=report_for_transfer_1_multiple_arks,
    )
    transfer_out = os.listdir(output_dir)[1]
    manifest = os.path.join(output_dir, transfer_out, "content", "mets.xml")
    line_found = False
    with open(manifest, "r") as m:
        for line in m.readlines():
            if '<key id="policyId">HIGH-RISK</key>' in line:
                line_found = True
            elif "</mets:rightsMD>" in line:
                break
        assert line_found


def test_build_records_with_carriers(
    report_for_transfer_5_one_ark,
    SC_transfer_5,
    tmp_path,
    transfer_df,
    big_validation_df,
    carrier_transfer_df,
):
    uuid = "8be4df61-93ca-11d2-aa0d-00e098032b8cz"
    output_dir = tmp_path / "folder"
    output_dir.mkdir()
    factory = SlvSipFactory(
        validation_df=big_validation_df,
        transfer_df=transfer_df,
        carrier_imaging_df=carrier_transfer_df,
        rosetta_access_map={100: "LOW-RISK", 200: "HIGH-RISK"},
    )
    row_one = report_for_transfer_5_one_ark.iloc[[0]]
    root = row_one.FILE_PATH.to_list()[0]
    relative = os.path.join(root, "OM-2")
    om_2_df = report_for_transfer_5_one_ark.iloc[
        report_for_transfer_5_one_ark["FILE_PATH"].str.startswith(relative)
    ]
    om_2_df = pd.concat([row_one, om_2_df])
    factory.build_records(
        transfer_manifest=report_for_transfer_5_one_ark,
        input_dir=SC_transfer_5,
        split_ies=False,
        output_dir=output_dir,
        sip_title="test",
        events=None,
        carrier_id="OM-2",
    )
    transfer_two = os.listdir(output_dir)[0]
    manifest = os.path.join(output_dir, transfer_two, "content", "mets.xml")
    assert os.path.exists(manifest)
    om_2_dir = os.path.join(
        output_dir, transfer_two, "content", "streams", "OM-2", "PRESERVATION"
    )
    preservation_files = [
        os.path.join(
            om_2_dir,
            "my_disc.iso",
        ),
        os.path.join(
            om_2_dir,
            "my_disc.log",
        ),
    ]
    preservation_files_two = os.listdir(om_2_dir)
    assert len(preservation_files_two) == 2
    for file in preservation_files:
        assert os.path.exists(file)


def test_build_sip_with_carriers(
    report_for_transfer_5_one_ark,
    SC_transfer_5,
    tmp_path,
    transfer_df,
    big_validation_df,
    carrier_transfer_df,
):
    uuid = "8be4df61-93ca-11d2-aa0d-00e098032b8cz"
    factory = SlvSipFactory(
        validation_df=big_validation_df,
        transfer_df=transfer_df,
        carrier_imaging_df=carrier_transfer_df,
        rosetta_access_map={100: "LOW-RISK", 200: "HIGH-RISK"},
    )
    output_dir = tmp_path / "folder"
    output_dir.mkdir()
    factory.build_sip_from_manifest(
        bag_uuid=uuid,
        input_dir=SC_transfer_5,
        output_dir=output_dir,
        sip_title="test-sip",
        transfer_manifest=report_for_transfer_5_one_ark,
    )
    print(os.listdir(output_dir))
    transfer_count = len(os.listdir(output_dir))
    assert transfer_count == 2
    transfer_one = os.listdir(output_dir)[0]
    transfer_two = os.listdir(output_dir)[1]
    manifest = os.path.join(output_dir, transfer_one, "content", "mets.xml")
    assert os.path.exists(manifest)
    preservation_files_one = os.listdir(
        os.path.join(
            output_dir, transfer_one, "content", "streams", "OM-1", "PRESERVATION"
        )
    )
    om_1_dir = os.path.join(output_dir, transfer_one, "content", "streams", "OM-1")
    om_2_pres_dir = os.path.join(
        output_dir, transfer_two, "content", "streams", "OM-2", "PRESERVATION"
    )
    access_files = [
        os.path.join(om_1_dir, "ACCESS", "folder_1"),
        os.path.join(
            om_1_dir,
            "ACCESS",
            "folder_1",
            "file02.txt",
        ),
        os.path.join(
            om_1_dir,
            "ACCESS",
            "file01.txt",
        ),
    ]
    preservation_files_two = os.listdir(om_2_pres_dir)
    assert len(preservation_files_one) == 3
    assert len(preservation_files_two) == 2
    for file in access_files:
        assert os.path.exists(file)


# test update mets
def test_update_mets_removes_carriers_from_fileOriginalPath(
    transfer_df,
    tmp_path,
    big_validation_df,
):
    mets_file = os.path.join("tests", "test_data", "packed_sip_0.xml")
    copy(mets_file, tmp_path)
    mets_file = os.path.join(tmp_path, "packed_sip_0.xml")
    factory = SlvSipFactory(validation_df=big_validation_df, transfer_df=transfer_df)
    factory.update_mets("OM-1", mets_file)
    expected_strings = [
        '<key id="fileOriginalPath">file01.txt</key>',
        '<key id="fileOriginalPath">folder_1/file02.txt</key>',
    ]
    with open(mets_file, "r") as mets:
        text = mets.read()
        for s in expected_strings:
            assert s in text
