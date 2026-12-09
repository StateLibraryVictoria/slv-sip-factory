import logging
import pandas as pd
from src.bag_inventory import BagInventory
from urllib.parse import unquote
from datetime import datetime
import os
from pathlib import PurePath


class JsonInventory(BagInventory):
    def __init__(
        self,
        df: pd.DataFrame,
        root_dir="",
        allowed_systems=["alma", "archivesspace"],
        unquote=False,
        is_bag=True,
        rosetta_access_map=None,
        type_flag_list=None,
    ):
        self.manifest_dir = None
        if is_bag == True and not os.path.basename(root_dir) == "data":
            self.manifest_dir = root_dir
            root_dir = os.path.join(root_dir, "data")
        super().__init__(
            df,
            root_dir,
            allowed_systems,
            unquote,
        )
        self.is_bag = is_bag
        self.checksums = self.load_file_checksums()
        self.rosetta_access_map = rosetta_access_map
        self.type_flag_list = type_flag_list

    def build_rosetta_json(self, split_all_files=False, carrier_id=None) -> dict:
        """Returns lists of json and system information.

        Returns dict with keys 'json', 'record_ids', 'rights', and 'title' containing lists of respective values

        'json' contains a list of represnetations in the form [(representation_type, data)]

        split_all_files: bool - use to generate one IE per file. Otherwise splits by unique record id.
        """
        if not "SYSTEM" in self.df.columns and not "SYSTEM_ID" in self.df.columns:
            raise (ValueError("System metadata not present."))
        state_coll_df = self.df[self.df["DECISION"] == "retain-state-collection"]
        # drop things that aren't files as Rosetta can't handle them.
        state_coll_df = state_coll_df[state_coll_df["TYPE"] == "File"]
        split_setting = None
        if "IE_CODE" in state_coll_df.columns:
            split_setting = list(set(state_coll_df["IE_CODE"].to_list()))
        if carrier_id:
            rosetta_json = self.build_rosetta_json_carrier_IE(
                state_coll_df, carrier_id=carrier_id
            )
        elif split_setting == ["SPLIT"]:
            rosetta_json = self.build_rosetta_json_file_IEs(state_coll_df)
        elif not split_all_files:
            rosetta_json = self.build_rosetta_json_record_IEs(state_coll_df)
        else:
            rosetta_json = self.build_rosetta_json_file_IEs(state_coll_df)
        return rosetta_json

    def _get_title(self, df: pd.DataFrame) -> str:
        if "TITLE" not in df.columns:
            return None
        title = list(set(df["TITLE"].to_list()))
        if "" in title:
            title.remove("")
        if len(title) == 0:
            return None
        return "-".join(title)

    def build_rosetta_json_carrier_IE(self, df: pd.DataFrame, carrier_id) -> dict:
        ids = list(set(df["SYSTEM_ID"].to_list()))
        logging.debug("Building carrier IEs")
        logging.debug(ids)
        if len(ids) > 1:
            logging.error("Too many identifiers for carrier.")
            raise ValueError()
        working_df = df[df["SYSTEM_ID"] == ids[0]]
        data = self.build_representations(working_df, carrier_id=carrier_id)
        rights = self.build_rights(working_df)
        rosetta_data = {
            "json": [data],
            "record_ids": ids,
            "rights": [rights],
            "title": [self._get_title(working_df)],
        }
        logging.debug("Rosetta data:")
        logging.debug(rosetta_data)
        return rosetta_data

    def build_rosetta_json_file_IEs(self, df: pd.DataFrame) -> dict:
        json_list = []
        rights_list = []
        title_list = []
        ids = df["SYSTEM_ID"].to_list()
        for i in range(len(ids)):
            working_df = df.iloc[[i]]
            data = self.build_representations(working_df)
            json_list.append(data)
            rights = self.build_rights(working_df)
            rights_list.append(rights)
            title_list.append(self._get_title(working_df))
        rosetta_data = {
            "json": json_list,
            "record_ids": ids,
            "rights": rights_list,
            "title": title_list,
        }
        return rosetta_data

    def build_rosetta_json_record_IEs(self, df: pd.DataFrame) -> dict:
        """Returns lists of json and system information.

        Returns dict with keys 'json' and 'record_ids' containing lists of respective values
        """
        # one record per IE
        json_list = []
        rights_list = []
        state_coll_df = df
        title_list = []
        logging.info(f"Processing {state_coll_df.count} records")
        unique_ids = list(set(state_coll_df["SYSTEM_ID"].to_list()))
        logging.info(f"Processing {len(unique_ids)} records into individual IEs")
        for id in unique_ids:
            working_df = state_coll_df[state_coll_df["SYSTEM_ID"] == id]
            data = self.build_representations(working_df)
            json_list.append(data)
            rights = self.build_rights(working_df)
            rights_list.append(rights)
            title_list.append(self._get_title(working_df))
        rosetta_data = {
            "json": json_list,
            "record_ids": unique_ids,
            "rights": rights_list,
            "title": title_list,
        }
        return rosetta_data

    def build_rights(self, df: pd.DataFrame) -> dict:
        """- accessRightsPolicy -- A dictionary inside a list. Allowed keys
        are 'policyId' and 'policyDescription'. Values must be
        strings. e.g.
        [{'policyId': '100', 'policyDescription': 'Open Access'}]
        The list must be a maximum length of 1.
        """
        if "ACCESS_CODE" in df.columns:
            access_code = self.get_access_policy(df)
            return [{"policyId": access_code}]
        else:
            return None

    def build_representations(
        self, df: pd.DataFrame, update_paths=True, carrier_id=None
    ) -> list[tuple]:
        """
        Parses representation types and returns a list of representation types and record data
        in the form
        list[(type, data)]
        """
        if update_paths:
            logging.info(f"Updating paths for df with carrier id: {carrier_id}")
            df = self.update_rosetta_paths(df)
        df = self.process_type(df, carrier_id)
        flags = list(set(df["PRES_TYPE"].to_list()))
        logging.debug("Flags")
        logging.debug(flags)
        if "" in flags:
            flags.remove("")
        if len(flags) > 2:
            logging.error(
                f"Only two representations can be supplied but the transfer has: {', '.join(*flags)}"
            )
            return None
        else:
            pres_df = df.loc[df["PRES_TYPE"] == "PRESERVATION"]
            pres_json = self.build_representation(pres_df, update_paths=False)
            if "ACCESS" in flags:
                access_df = df.loc[df["PRES_TYPE"] == "ACCESS"]
                access_json = self.build_representation(access_df, update_paths=False)
            else:
                access_json = None

        return [("PRESERVATION", pres_json), ("ACCESS", access_json)]

    def build_representation(self, df: pd.DataFrame, update_paths=True) -> str:
        """
        from rosetta_sip_factory_requirements:
        - *physical_path (the actual location of the file on the filesystem)
        - *fileOriginalName
        - *fileOriginalPath (the filepath as it should display in the METS)
        - MD5 (not mandatory, but highly recommended)
        - fileSizeBytes
        - fileCreationDate
        - fileModificationDate
        - label
        - note
        """
        if update_paths:
            df = self.update_rosetta_paths(df)

        df = self.get_file_information(df)

        # drop unneeded columns
        required = [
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

        to_drop = []
        for c in df.columns:
            if c not in required:
                to_drop.append(c)
        df = df.drop(columns=to_drop)
        # convert to JSON
        output = df.to_json(orient="records", force_ascii=False)
        return output

    def _test_path(self, p: str):
        p = PurePath(p)
        p = list(p.parts)
        if len(p) == 0:
            return None
        if p[0] == os.sep:
            return p[1:]
        return p

    def process_type(self, df, carrier_id=None) -> pd.DataFrame:
        if self.type_flag_list is None:
            df["PRES_TYPE"] = "PRESERVATION"
            return df
        flags = self.type_flag_list
        flag_map = {}

        # handle access coded using REPRESENTATION field
        if "REPRESENTATION" in df.columns:
            current_pres_types = list(set(df["REPRESENTATION"].to_list()))
            current_pres_types = [x.upper() for x in current_pres_types]
            if flags[0] in current_pres_types:
                df["PRES_TYPE"] = df["REPRESENTATION"].str.upper()
                return df

        # handle access stored in folder staging
        path_list = df["fileOriginalPath"].to_list()
        logging.debug("Process type path list:")
        logging.debug(path_list)
        # first path could be empty
        if path_list[0] == "":
            path_list = path_list[1:]
            path_roots = [""]
        else:
            path_roots = []
        for p in path_list:
            p = self._test_path(p)
            logging.debug("Testing path")
            logging.debug(p)
            if p is None:
                df["PRES_TYPE"] = "PRESERVATION"
                return df
            matched_part = ""
            for f in flags:
                if p[0] == f:
                    matched_part = p[0]
                elif p[0] == carrier_id and p[1] == f:
                    matched_part = p[1]

            path_roots.append(matched_part)

        # each transfer providing data must at least have a PRESERVATION directory
        if flags[0] in path_roots:
            df["PRES_TYPE"] = path_roots
        else:
            logging.warning(
                f"Preservation directory flag not supplied. Processing all files as preservation masters."
            )
            df["PRES_TYPE"] = "PRESERVATION"

        return df

    def update_rosetta_paths(self, df: pd.DataFrame):
        logging.debug("Updating Rosetta paths")
        df["PATH"] = df["PATH"].apply(unquote)
        df["PATH"] = df["PATH"].apply(os.path.normpath)
        df["physical_path"] = df["PATH"].apply(self._tidy_path)
        df["fileOriginalName"] = df["PATH"].apply(self._normalise_file_original_name)
        df["fileOriginalPath"] = df["PATH"].str.replace(self.root_dir, "")
        return df

    def get_access_policy(self, df: pd.DataFrame) -> str:
        access_rights = list(set(df["ACCESS_CODE"]))
        access_rights = [int(x) for x in access_rights if x.isdigit()]
        access_rights.sort()
        logging.debug(access_rights)
        if len(access_rights) == 0:
            logging.warning(
                "No access rights supplied. Applying highest configured policy mapping."
            )
            key = max(self.rosetta_access_map.keys())
            return self.rosetta_access_map.get(key)
        highest_level = access_rights[-1]
        mapped_value = self.rosetta_access_map.get(highest_level)
        logging.info(
            f"Applying access rights code: {highest_level} and configured policy: {mapped_value}"
        )
        return mapped_value

    def get_file_information(self, df: pd.DataFrame):
        df["stat"] = df["physical_path"].apply(os.stat)
        df["fileCreationDate"] = df["stat"].apply(lambda x: x.st_birthtime)
        df["fileCreationDate"] = df["fileCreationDate"].apply(
            self._normalise_timestamp_date
        )
        df["fileModificationDate"] = df["stat"].apply(lambda x: x.st_mtime)
        df["fileModificationDate"] = df["fileModificationDate"].apply(
            self._normalise_timestamp_date
        )
        df["MD5"] = df["fileOriginalPath"].apply(self._get_md5)
        df["SIZE"] = df["SIZE"].fillna(0)
        df["fileSizeBytes"] = df["SIZE"].astype(int)
        df["fileSizeBytes"] = df["fileSizeBytes"].astype(str)
        return df

    def _normalise_physical_path(self, path: str) -> str:
        "Normalise and update volume letter to match DROID reports."
        return self._tidy_path(path)

    def _normalise_file_original_name(self, path: str) -> str:
        return os.path.basename(path)

    def _normalise_file_original_path(self, path: str, data_path: str) -> str:
        return path.replace(data_path, "")

    def _normalise_timestamp_date(self, date: str) -> str:
        return datetime.fromtimestamp(date).strftime("%Y-%m-%dT%H:%M:%S")

    def _get_md5(self, x: str) -> str:
        return self.checksums.get(x)

    def load_bag_info(self) -> dict:
        bag_info = {}
        with open(os.path.join(self.manifest_dir, "bag-info.txt"), "r") as f:
            for line in f:
                k, v = line.split(": ", 1)
                v = v.replace("\n", "")
                if k not in bag_info.keys():
                    bag_info.update({k: [v]})
                else:
                    current = bag_info.get(k)
                    current.append(v)
                    bag_info.update({k: current})
        return bag_info

    def load_file_checksums(self) -> dict:
        files = {}
        data_path = os.path.normpath("data")
        with open(os.path.join(self.manifest_dir, "manifest-md5.txt"), "r") as f:
            for line in f:
                v, k = line.split("  ", 1)
                k = k.replace("\n", "")
                k = k.replace(data_path, "", 1)
                k = os.path.normpath(k)
                files.update({k: v})
        return files
