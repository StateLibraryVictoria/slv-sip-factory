import os
from lxml import etree as ET
import urllib.parse
import shutil
import logging
from pathlib import PurePath
import json
import pandas as pd
from rosetta_sip_factory import sip_builder
from pydnx import factory
from src.sip_json_factory import JsonInventory
from src.event_handlers import ConcreteEventCreator
import errno


def _move_files_from_json_fix(json_doc, streams_dir):
    """Bug in sip_builder._move_files_from_json means that files at the
    root of the SIP are lost due to behaviour of os.path.join when the final
    path part is '\\'"""
    if type(json_doc) == str:
        rep_dict = json.loads(json_doc)
    else:
        rep_dict = json_doc
    for item in rep_dict:
        origin = item["physical_path"]
        destination = item["fileOriginalPath"]
        # this is a horrible hack
        destination_dir = destination.split("\\")
        destination_dir = "\\".join(destination_dir[1:-1])
        if destination_dir == "\\":
            outpath = streams_dir
        else:
            destination_dir = os.path.normpath(destination_dir)
            outpath = os.path.join(streams_dir, destination_dir)
        if not os.path.exists(outpath):
            try:
                os.makedirs(outpath)
            except OSError as exc:  # Guard against race condition
                if exc.errno is not errno.EEXIST:
                    raise
        shutil.copy2(origin, outpath)


sip_builder._move_files_from_json = _move_files_from_json_fix


class SlvSipFactory:
    def __init__(
        self,
        validation_df=None,
        transfer_df=None,
        carrier_imaging_df=None,
        rosetta_access_map=None,
    ):
        self.validation_df = validation_df
        self.transfer_df = transfer_df
        self.carrier_imaging_df = carrier_imaging_df
        self.rosetta_access_map = rosetta_access_map
        self.transfer_names = []
        self.is_carrier = []

    ## to do:
    # renaming
    # using existing factory functions
    def build_sip(
        self,
        bag_uuid,
        input_dir,
        output_dir,
        pres_master_dir,
        sip_title,
    ):
        events = self.compile_events(bag_uuid)
        events = events.get("events")
        identifier = [
            {
                "objectIdentifierType": "transferBagUUID",
                "objectIdentifierValue": bag_uuid,
            }
        ]
        sip_builder.build_sip(
            ie_dmd_dict=[{"dc:title": sip_title}],
            eventList=events,
            input_dir=input_dir,
            output_dir=output_dir,
            pres_master_dir=pres_master_dir,
            objectIdentifier=identifier,
            sip_title=sip_title,
        )

    def build_sip_from_manifest(
        self,
        bag_uuid,
        input_dir,
        output_dir,
        transfer_manifest,
        sip_title=None,
        split_ies=False,
    ):

        events = self.compile_events(bag_uuid)
        carrier_events = events.get("carrier_events")
        events = events.get("events")
        ie_codes = None
        if "IE_CODE" in transfer_manifest.columns:
            ie_codes = list(set(transfer_manifest["IE_CODE"].to_list()))
            if "" in ie_codes:
                ie_codes.remove("")
            if len(ie_codes) < 2:
                ie_codes = None

        if carrier_events:
            print("Carrier events")
            row_one = transfer_manifest.iloc[[0]]
            root = row_one.FILE_PATH.to_list()[0]
            for i in range(len(carrier_events)):
                c_id = carrier_events[i].get("carrier_id")
                c_record = carrier_events[i].get("record")
                c_events = [c_record]
                c_events.extend(events)
                c_input_dir = os.path.join(root, c_id)
                logging.debug(f"Carrier input directory: {c_input_dir}")
                logging.debug(f"Transfer manifest root directory: {root}")
                c_manifest = transfer_manifest.iloc[
                    transfer_manifest["FILE_PATH"].str.startswith(c_input_dir)
                ]
                logging.debug("Carrier manifest filepath list:")
                logging.debug(c_manifest.FILE_PATH.to_list())
                c_manifest = pd.concat([row_one, c_manifest])
                logging.debug(c_manifest.head())
                logging.debug(transfer_manifest.size)
                logging.debug(c_manifest.size)
                this_sip_title = f"{c_record.get('eventIdentifierValue')}"
                self.build_records(
                    transfer_manifest=c_manifest,
                    input_dir=input_dir,
                    split_ies=False,
                    output_dir=output_dir,
                    sip_title=this_sip_title,
                    events=c_events,
                    carrier_id=c_id,
                )
        elif ie_codes:
            logging.info(f"Processing {len(ie_codes)} coded IEs")
            row_one = transfer_manifest.iloc[[0]]
            for code in ie_codes:
                ie_df = transfer_manifest.iloc[transfer_manifest["IE_CODE"] == code]
                manifest = pd.concat([row_one, ie_df])
                if sip_title:
                    this_sip_title = f"{sip_title}_IE_{code}"
                else:
                    this_sip_title = f"transfer_IE_{code}"
                self.build_records(
                    transfer_manifest=manifest,
                    input_dir=input_dir,
                    split_ies=False,
                    output_dir=output_dir,
                    sip_title=this_sip_title,
                    events=events,
                )

        else:
            self.build_records(
                transfer_manifest,
                input_dir,
                split_ies,
                output_dir,
                sip_title,
                events,
            )

    def build_records(
        self,
        transfer_manifest,
        input_dir,
        split_ies,
        output_dir,
        sip_title,
        events,
        carrier_id=None,
    ):
        j = JsonInventory(
            transfer_manifest,
            input_dir,
            rosetta_access_map=self.rosetta_access_map,
            type_flag_list=["PRESERVATION", "ACCESS"],
        )

        json_dict = j.build_rosetta_json(
            split_all_files=split_ies, carrier_id=carrier_id
        )
        json_list = json_dict.get("json")
        logging.debug("Json list")
        logging.debug(json_list)
        id_list = json_dict.get("record_ids")
        rights_list = json_dict.get("rights")
        title_list = json_dict.get("title")
        bag_info = j.load_bag_info()
        description = bag_info.get("External-Description")[0]
        date_submitted = bag_info.get("Bagging-Date")[0]
        is_part_of = bag_info.get("Internal-Sender-Identifier")[0]
        base_dc = {
            "dc:description": description,
            "dc:dateSubmitted": date_submitted,
            "dc:isPartOf": is_part_of,
        }
        for i in range(len(json_list)):
            safe_id = id_list[i].replace(":", "").replace("/", "-")
            title = title_list[i]
            transfer_name = f"transfer_{safe_id}_{i+1}"
            if carrier_id:
                transfer_name = f"{transfer_name}_{carrier_id}"
            transfer_dir = os.path.join(output_dir, transfer_name)
            if os.path.exists(transfer_dir):
                existing = os.listdir(output_dir)
                transfer_name = f"{transfer_name}_{len(existing)}"
                transfer_dir = os.path.join(output_dir, transfer_name)
            os.mkdir(transfer_dir)
            dc = base_dc.copy()
            dc.update({"dc:relation": id_list[i]})
            if title is not None:
                dc.update({"dc:title": title})
            record_data = json_list[i]
            access_rights = rights_list[i]
            pres_master = record_data[0][1]
            logging.debug("PRESERVATION MASTER JSON")
            logging.debug(pres_master)
            access_rep = record_data[1][1]
            logging.debug("ACCESS REP JSON")
            logging.debug(access_rep)
            if sip_title is not None and len(json_list) > 1:
                sip_title = f"{sip_title}_{i+1}"

            sip_builder.build_sip_from_json(
                ie_dmd_dict=[dc],
                pres_master_json=pres_master,
                access_derivative_json=access_rep,
                eventList=events,
                output_dir=transfer_dir,
                sip_title=sip_title,
                accessRightsPolicy=access_rights,
            )
            self.transfer_names.append(transfer_name)
            self.is_carrier.append(carrier_id)
            mets_filename = os.path.join(transfer_dir, "content", "mets.xml")
            self.update_mets(carrier_id, mets_filepath=mets_filename)

    def update_mets(self, carrier_id, mets_filepath):
        mets = ET.parse(mets_filepath)
        ns = {"mets": "http://www.loc.gov/METS/"}

        for original_path in mets.findall(
            './/{http://www.exlibrisgroup.com/dps/dnx}key[@id="fileOriginalPath"]'
        ):
            p = PurePath(original_path.text).parts
            if p[0] == "\\":
                p = p[1:]
            if carrier_id:
                if p[0] == carrier_id:
                    p = p[1:]
            if p[0] == "ACCESS" or p[0] == "PRESERVATION":
                p = p[1:]
            p = PurePath(*p).as_posix()
            original_path.text = p
        # remove carrier ids from originalFilePath
        # remove PRESERVATION / ACCESS directories from originalFilePath
        # update structmap
        with open(mets_filepath, "wb") as mf:
            mf.write(ET.tostring(mets, xml_declaration=True, encoding="utf-8"))

    def compile_events(self, bag_uuid):
        creator = ConcreteEventCreator()
        events = []
        carrier_imaging_events = []
        if self.validation_df is not None:
            validation_events = creator.build_events(
                "validation", bag_uuid, self.validation_df
            )
            events.extend(validation_events)

        if self.transfer_df is not None:
            transfer_events = creator.build_events(
                "transfer", bag_uuid, self.transfer_df
            )
            events.extend(transfer_events)

        if self.carrier_imaging_df is not None:
            carrier_imaging_events = creator.build_events(
                "carrier", bag_uuid, self.carrier_imaging_df
            )

        return {"events": events, "carrier_events": carrier_imaging_events}

    def update_filenames(self, transfer_dir, mets_filename="mets.xml"):
        for transfer in self.transfer_names:
            transfer_path = os.path.join(transfer_dir, transfer)
            logging.debug(transfer_path)
            if os.path.isdir(transfer_path):
                logging.info(f"Updating filenames for transfer: {transfer}")
                self.move_rename_files(transfer_path, mets_filename=mets_filename)

    def pack_single_sip(self, transfer_dir, sip_title):
        logging.info(f"Packing {len(self.transfer_names)} transfers")
        multipack = os.path.join(transfer_dir, sip_title)
        for i in range(len(self.transfer_names)):
            transfer = self.transfer_names[i]
            this_part_title = f"{sip_title}_{i}"
            transfer_path = os.path.join(transfer_dir, transfer)
            if os.path.isdir(transfer_path):
                logging.info(f"Packing transfer: {transfer}")
                self.pack_ie_into_sip(transfer_path, this_part_title, multipack)

    def pack_ie_into_sip(self, transfer_path, sip_part_title, output_path):
        source_mets_file = os.path.join(transfer_path, "content", "mets.xml")
        source_streams = os.path.join(transfer_path, "content", "streams")
        output_content_path = os.path.join(output_path, "content")
        output_streams = os.path.join(output_content_path, "streams")
        output_sip_files = os.path.join(output_streams, sip_part_title)
        for path in [
            output_path,
            output_content_path,
            output_streams,
        ]:
            if not os.path.exists(path):
                os.mkdir(path)
        output_mets = os.path.join(output_content_path, f"{sip_part_title}.xml")
        logging.debug(sip_part_title)

        mets = ET.parse(source_mets_file)
        for fl in mets.findall(".//{http://www.loc.gov/METS/}FLocat"):
            current_path = fl.attrib["{http://www.w3.org/1999/xlink}href"]
            if current_path.startswith("/") or current_path.startswith("\\"):
                current_path = current_path[1:]
            current_path = PurePath(current_path)
            logging.debug(f"Current FLOCAT href: {current_path}")
            new_path = PurePath(sip_part_title, current_path).as_posix()
            logging.debug(f"New FLOCAT href: {new_path}")
            fl.attrib["{http://www.w3.org/1999/xlink}href"] = new_path
        with open(output_mets, "wb") as mf:
            mf.write(ET.tostring(mets, xml_declaration=True, encoding="utf-8"))

        shutil.move(source_streams, output_sip_files)
        output_dc_path = os.path.join(output_content_path, "dc.xml")
        if not os.path.exists(output_dc_path):
            shutil.move(
                os.path.join(transfer_path, "content", "dc.xml"), output_dc_path
            )
        shutil.rmtree(transfer_path)

    def move_rename_files(self, root_directory, mets_filename="mets.xml"):
        """A function that takes an existing SIP, checks for non-ascii filenames, creates a renamed
        copy of those files in a renamed/ directory in streams and updates the href tag in the FLocat
        area of the METS manifest.

        Args:
            root_directory (path/str) : The location of the SIP.
            mets_filename (str) : Defaults to "mets.xml", but can be used to specify filename if one has been used.
        """
        # Parse the mets from the file location.
        mets_file = os.path.join(root_directory, "content", mets_filename)
        logging.debug(mets_file)
        mets = ET.parse(mets_file)

        # Set the directory for renamed files.
        rename_dir = os.path.join(root_directory, "content", "streams", "renamed")
        if os.path.exists(rename_dir):
            rename_dir = os.path.join(rename_dir, "slv_rosetta_sip_preparation")

        # Iterate through files and rename them if they are not ASCII.
        ## Update the href so that the file can be resolved.
        for fl in mets.findall(".//{http://www.loc.gov/METS/}FLocat"):
            fl_id = fl.getparent().attrib["ID"]
            root, ext = os.path.splitext(
                fl.attrib["{http://www.w3.org/1999/xlink}href"]
            )
            if not root.isascii():
                logging.info(
                    f"File: {root + ext} with file id {fl_id} contains non-ascii characters. File will be renamed."
                )
                fl.attrib["{http://www.w3.org/1999/xlink}href"] = PurePath(
                    os.path.join("renamed", fl_id + ext)
                ).as_posix()
                logging.debug(f"METS updated for file {root+ext}")
                if not os.path.exists(rename_dir):
                    os.mkdir(rename_dir)
                logging.info("Copying file to new location...")
                try:
                    shutil.copy2(
                        os.path.join(root_directory, "content", "streams", root + ext),
                        os.path.join(rename_dir, fl_id + ext),
                    )
                    logging.info("File copied.")
                except Exception as e:
                    logging.error(f"Error copying file: {root+ext}. Error message: {e}")
            else:  # Percent encodes all other refs.
                fl.attrib["{http://www.w3.org/1999/xlink}href"] = urllib.parse.quote(
                    fl.attrib["{http://www.w3.org/1999/xlink}href"], encoding="utf-8"
                )
        with open(mets_file, "wb") as mf:
            mf.write(ET.tostring(mets, xml_declaration=True, encoding="utf-8"))
        return None
