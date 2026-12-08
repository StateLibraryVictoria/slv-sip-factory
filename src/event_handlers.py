from abc import ABC, abstractmethod
from pandas import DataFrame
import logging


class EventCreator(ABC):

    @abstractmethod
    def factory_method(self, uuid, df: DataFrame):
        pass

    def build_events(self, type, uuid, df: DataFrame) -> str:
        creator = self.factory_method(type, uuid, df)
        events = creator.parse_events()

        return events


class ConcreteEventCreator(EventCreator):
    def factory_method(self, type, uuid, df: DataFrame) -> DepositEvent:
        if type == "validation":
            return ValidationEvent(uuid, df)
        elif type == "transfer":
            return TransferEvent(uuid, df)
        elif type == "carrier":
            return CarrierImagingEvent(uuid, df)
        else:
            logging.error(f"Event type not implemented: {type}")


class DepositEvent(ABC):
    """Designed to be submitted to the eventList aspect of the Rosetta_Sip_Factory.
    A list of dictionaries. Allowed keys are
        'eventIdentifierType', 'eventIdentifierValue', 'eventType',
        'eventDescription', 'eventDateTime', 'eventOutcome1',
        'eventOutcomeDetail1', 'eventOutcomeDetailExtension1',
        'eventOutcome2', 'eventOutcomeDetail2',
        'eventOutcomeDetailExtension2', 'eventOutcome2',
        'eventOutcomeDetail2', 'eventOutcomeDetailExtension2',
        'linkingAgentIdentifierXMLID1',
        'linkingAgentIdentifierType1',
        'linkingAgentIdentifierValue1', 'linkingAgentRole1',
        'linkingAgentIdentifierXMLID2',
        'linkingAgentIdentifierType2',
        'linkingAgentIdentifierValue2', 'linkingAgentRole2',
        'linkingAgentIdentifierXMLID3',
        'linkingAgentIdentifierType3',
        'linkingAgentIdentifierValue3' and 'linkingAgentRole3'.
        Values must be strings. e.g.
        [{'eventType': 'PRE-DEPOSIT',
          'eventDescription': 'changed foo to bar',
          'eventDateTime': '2016-03-14 14:22:01',
          'eventOutcome1': 'SUCCESS'}]
        The list may contain any number of dictionaries. Each
        dictionary represents a separate event."""

    def __init__(
        self,
        uuid,
        df: DataFrame,
        bagit_agent="bagit.py <https://github.com/LibraryOfCongress/bagit-python>",
    ):
        self.uuid = uuid
        self.df = df
        self.bagit_agent = bagit_agent

    @abstractmethod
    def parse_events(self) -> list[dict]:
        pass

    def normalise_events(self) -> None:
        df = self.df
        col_names = df.columns
        if "Outcome" in col_names:
            df["Outcome"] = df["Outcome"].replace("Pass", "Success")
            df["Outcome"] = df["Outcome"].replace("Fail", "Failure")
        if "Errors" in col_names:
            df["Errors"] = df["Errors"].replace("", "No errors.")
            df["Errors"] = df["Errors"].fillna("No errors.")
        for id in ["TransferID", "OutcomeIdentifier", "PayloadOxum"]:
            if id in col_names:
                df[id] = df[id].astype(str)


class CarrierImagingEvent(DepositEvent):

    def parse_events(self):
        events = []
        event_df = self.df.loc[self.df["BAG_UUID"] == self.uuid]
        if event_df.size == 0:
            return None
        logging.info(f"Carriers in transfer: {len(event_df.index)}")
        event_df = event_df.astype(str)
        event_df["ERRORS"] = event_df["ERRORS"].fillna("No errors")
        event_df = event_df.fillna("")

        expected_cols = [
            "PRELIMINARY_ID",
            "ITEM_ID",
            "CAPTURE_TYPE",
            "DATE_IMAGED",
            "DISC_NAME",
            "LABEL_TRANSCRIPTION",
            "MEDIA_TYPE",
            "NOTES",
            "OUTCOME",
            "PHYSICAL_LOCATION",
            "SOFTWARE",
            "ERRORS",
            "FORMAT",
        ]
        carrier_ids = event_df["ITEM_ID"].to_list()
        preliminary_ids = event_df["PRELIMINARY_ID"].to_list()
        outcome = event_df["OUTCOME"].to_list()
        date = event_df["DATE_IMAGED"].to_list()
        errors = event_df["ERRORS"].to_list()
        compiled_errors = []
        normalised_outcomes = []
        event_ids = []

        for i in range(len(carrier_ids)):
            event_ids.append(f"{preliminary_ids[i]}.{carrier_ids[i]}")
            if outcome[i] == "Failed":
                normalised_outcomes.append("Failure")
                compiled_errors.append(f"Errors: {errors[i]}")
            else:
                normalised_outcomes.append("Success")
                compiled_errors.append(
                    f"Outcome detail: {outcome[i]}. Errors: {errors[i]}."
                )

        description = self._build_description(event_df)

        for i in range(len(carrier_ids)):
            events.append(
                {
                    "carrier_id": carrier_ids[i],
                    "record": {
                        "eventType": "PRE-DEPOSIT",
                        "eventIdentifierType": "carrierImagingActionId",
                        "eventIdentifierValue": event_ids[i],
                        "eventDescription": description[i],
                        "eventDateTime": date[i],
                        "eventOutcome1": normalised_outcomes[i],
                        "eventOutcomeDetail1": compiled_errors[i],
                    },
                }
            )
        return events

    def _build_description(
        self,
        df,
        columns=[
            "CAPTURE_TYPE",
            "DISC_NAME",
            "LABEL_TRANSCRIPTION",
            "MEDIA_TYPE",
            "NOTES",
            "PHYSICAL_LOCATION",
            "SOFTWARE",
            "FORMAT",
        ],
    ):
        for c in columns:
            if c not in df.columns:
                df[c] = ""
        df["description"] = (
            "Capture type: "
            + df["CAPTURE_TYPE"]
            + ", Software: "
            + df["SOFTWARE"]
            + ", Media type: "
            + df["MEDIA_TYPE"]
            + ", Format: "
            + df["FORMAT"]
            + ", Disc name: "
            + df["DISC_NAME"]
            + ", Label transcription: "
            + df["LABEL_TRANSCRIPTION"]
            + ", Physical location: "
            + df["PHYSICAL_LOCATION"]
            + ", Notes: "
            + df["NOTES"]
            + "."
        )
        replacable = [" Notes: .", " Physical location: ,", " Label transcription: ,"]
        for r in replacable:
            df["description"] = df["description"].str.replace(r, "")
        df["description"] = df["description"].str.replace(",$", ".", regex=True)
        description = df["description"].to_list()
        return description


class TransferEvent(DepositEvent):

    def parse_events(self):
        self.normalise_events()
        event_df = self.df.loc[self.df["BagUUID"] == self.uuid]
        action_ids = event_df["TransferID"].to_list()
        dates = event_df["EndTime"].to_list()
        outcome_folder = event_df["OutcomeFolderTitle"].to_list()
        collection_id = event_df["CollectionIdentifier"].to_list()
        contact = event_df["ContactName"].to_list()
        payload_oxum = event_df["PayloadOxum"].to_list()
        files = [x.split(".")[1] for x in payload_oxum]
        bytes = [x.split(".")[0] for x in payload_oxum]
        event_type = "PRE-DEPOSIT"
        events = []
        for i in range(len(action_ids)):
            events.append(
                {
                    "eventType": event_type,
                    "eventIdentifierType": "bagitWorkflowTransferOutcomeId",
                    "eventIdentifierValue": action_ids[i],
                    "eventDescription": f"Transferred to statecollectionstore.",
                    "eventDateTime": dates[i],
                    "eventOutcome1": "Success",
                    "eventOutcomeDetail1": f"Files: {files[i]}, bytes: {bytes[i]}, transferred by: {contact[i]}, with collection id: {collection_id[i]}. Resulted in folder: {outcome_folder[i]}. Transfer completed using: {self.bagit_agent}",
                }
            )
        events.append(
            {
                "eventType": event_type,
                "eventIdentifierType": "bagitWorkflowAssignBagUUID",
                "eventIdentifierValue": f"bagitWorkflow-{self.uuid}",
                "eventDescription": f"Assigned UUID to transfer.",
                "eventDateTime": dates[0],
                "eventOutcome1": "Success",
            }
        )
        return events


class ValidationEvent(DepositEvent):

    def parse_events(self):
        self.normalise_events()
        event_df = self.df.loc[self.df["BagUUID"] == self.uuid]
        action_ids = event_df["OutcomeIdentifier"].to_list()
        outcome = event_df["Outcome"].to_list()
        errors = event_df["Errors"].to_list()
        bag_path = event_df["BagPath"].to_list()
        start_time = event_df["StartTime"].to_list()
        end_time = event_df["EndTime"].to_list()
        event_type = "PRE-DEPOSIT"
        events = []
        for i in range(len(action_ids)):
            events.append(
                {
                    "eventType": event_type,
                    "eventIdentifierType": "bagitWorkflowValidationOutcomeId",
                    "eventIdentifierValue": action_ids[i],
                    "eventDescription": f"Bag integrity validated at path '{bag_path[i]}' by {self.bagit_agent}",
                    "eventDateTime": end_time[i],
                    "eventOutcome1": outcome[i],
                    "eventOutcomeDetail1": errors[i],
                }
            )
        return events
