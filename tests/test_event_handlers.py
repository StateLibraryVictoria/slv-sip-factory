from src.event_handlers import ConcreteEventCreator
from conftest import COMMON_BAG_UUID


def test_validation_event_creator(validation_df):
    creator = ConcreteEventCreator()
    events = creator.build_events("validation", COMMON_BAG_UUID, validation_df)
    event = events[0]
    assert event.get("eventType") == "PRE-DEPOSIT"
    assert event.get("eventIdentifierValue") == "1"
    assert (
        event.get("eventDescription")
        == "Bag integrity validated at path '\\\\path.location\\identifier\\t1' by bagit.py <https://github.com/LibraryOfCongress/bagit-python>"
    )
    assert event.get("eventDateTime") == "2025-07-08 10:21:38.380232"
    assert event.get("eventOutcome1") == "Success"


def test_validation_event_creator_two_events(big_validation_df):
    creator = ConcreteEventCreator()
    events = creator.build_events("validation", COMMON_BAG_UUID, big_validation_df)
    assert len(events) == 2
    event = events[1]
    assert event.get("eventType") == "PRE-DEPOSIT"
    assert event.get("eventIdentifierValue") == "2"
    assert (
        event.get("eventDescription")
        == "Bag integrity validated at path '\\\\path.location\\identifier\\t1' by bagit.py <https://github.com/LibraryOfCongress/bagit-python>"
    )
    assert event.get("eventDateTime") == "2025-07-09 10:21:38.380232"


def test_transfer_event_creator(transfer_df):
    creator = ConcreteEventCreator()
    events = creator.build_events("transfer", COMMON_BAG_UUID, transfer_df)
    event = events[0]
    assert event.get("eventType") == "PRE-DEPOSIT"
    assert event.get("eventIdentifierValue") == "603"
    assert event.get("eventDescription") == "Transferred to statecollectionstore."
    assert event.get("eventDateTime") == "2026-09-10 08:59:46.733274"
    assert (
        event.get("eventOutcomeDetail1")
        == r"Files: 207, bytes: 22517139535, transferred by: JDoe, with collection id: ID-999-999. Resulted in folder: ID-999-999\t2. Transfer completed using: bagit.py <https://github.com/LibraryOfCongress/bagit-python>"
    )


### Carrier imaging events
def test_carrier_event_creator(carrier_transfer_df):
    creator = ConcreteEventCreator()
    print(carrier_transfer_df.ITEM_ID.to_list())
    events = creator.build_events(
        "carrier", "8be4df61-93ca-11d2-aa0d-00e098032b8cz", carrier_transfer_df
    )
    event = events[0]
    assert event.get("carrier_id") == "OM-1"
    assert event.get("record").get("eventType") == "PRE-DEPOSIT"
    assert event.get("record").get("eventIdentifierValue") == "SC99999.OM-1"
    assert event.get("record").get("eventDateTime") == "2026-11-11"


def test_carrier_event_creator_builds_description(carrier_transfer_df):
    creator = ConcreteEventCreator()
    events = creator.build_events(
        "carrier", "8be4df61-93ca-11d2-aa0d-00e098032b8cz", carrier_transfer_df
    )
    event = events[0]
    expected = "Capture type: Bin/Cue, Software: Isobuster, Media type: CD-R, Format: CD-XA Mode 2 Form 1, Disc name: TEST DISC 1, Label transcription: a disc in a collection, Physical location: BOX 12."
    description = event.get("record").get("eventDescription")
    assert description == expected


def test_carrier_event_creator_handles_outcome_statements(carrier_transfer_df):
    creator = ConcreteEventCreator()
    events = creator.build_events(
        "carrier", "8be4df61-93ca-11d2-aa0d-00e098032b8cz", carrier_transfer_df
    )
    event = events[1]
    expected = "Outcome detail: Incomplete with errors. Errors: Read errors."
    description = event.get("record").get("eventOutcomeDetail1")
    assert description == expected


def test_carrier_event_creator_handles_outcome_statements_no_errors(
    carrier_transfer_df,
):
    creator = ConcreteEventCreator()
    events = creator.build_events(
        "carrier", "8be4df61-93ca-11d2-aa0d-00e098032b8cz", carrier_transfer_df
    )
    event = events[0]
    expected = "Outcome detail: Success. Errors: No errors."
    description = event.get("record").get("eventOutcomeDetail1")
    assert description == expected
