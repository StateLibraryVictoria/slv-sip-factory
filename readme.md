# Overview

A script that builds on National Library of New Zealand's [rosetta-sip-factory](https://github.com/NLNZDigitalPreservation/rosetta_sip_factory) to create Submission Information Packages for State Library Victoria's digital collections. See the diagrams section at the end of this guide for an overview of program logic.

## Dependencies

- [lxml](https://lxml.de/)
- [rosetta_sip_factory](https://github.com/StateLibraryVictoria/rosetta_sip_factory)
- [mets_dnx](https://github.com/StateLibraryVictoria/mets_dnx)
- [pymets](https://github.com/StateLibraryVictoria/pymets)
- [pydnx](https://github.com/StateLibraryVictoria/pydnx)
- [pydc](https://github.com/StateLibraryVictoria/pydc)


## Getting started

This project uses Pipenv to manage external libraries including dependencies that exist as repositories on Github only. 

- Basic setup: 
    - Create an empty repository.
    - Add this repository as origin using `git add remote origin <link to repo>`
    - install dependencies using `Pipenv install`. If testing on a virtual venv environment then use `pip install -r requirements.txt`

## Creating SIPS

Basic METS SIPs can be created using `create_sip.py` using the following steps:

- Add input, output, and data archive directories to the `.env` file. (See `env.example` for an example file.)
- Stage manifests to be processed in the input directory. Manifests should be DROID reports with URIs pointing to the files on network storage. Additional fields need to be populated based on the bag manifest format. 
- Launch Pipenv shell using `py -m pipenv shell` or similar.
- Run `py create_sip.py`.
- Check the log file `create_sip.log` for details regarding processing.

Current caveats and limitations:
- Maximum two representations (preservation master and access derivative) can be submitted. These are based on parsed filepath flags. 

### File renaming

Files are renamed during post-processing of the METS manifest to ensure the files can be located by Rosetta. The original filenames and folder paths are captured as metadata in the METS manifest, which is reapplied to the file upon download.

### dc.xml

The `dc.xml` file contains SIP metadata that can be searched in Rosetta. This file is created after the renaming process, using `<rosetta:externalSystem>` and `<rosetta:externalId>` tags to record the preliminary identifier and system where the material is registered. This is defined in Rosetta documentation for [Depositing Content Automatically](https://knowledge.exlibrisgroup.com/Rosetta/Product_Documentation/Rosetta_Producer%27s_Guide/004_Depositing_Content/004_Automated_Deposit#Depositing_Content_Automatically). 

## Diagrams

### Activity diagram

![activity diagram](docs/sip_file_renamer-Activity_diagram.drawio.svg)

### Program logic

![program logic diagram](docs/sip_builder_logic_diagram.drawio.svg)
