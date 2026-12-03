"""Project the published XML for record 1177 into Hayabusa's JSON input format."""
import argparse
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("page", type=Path, help="saved HTML from Ultimate Windows Security's Sysmon event 28 page")
    args = parser.parse_args()
    page = args.page.read_text()
    start = page.index("&lt;Event xmlns")
    end_tag = "&lt;/Event&gt;"
    end = page.index(end_tag, start) + len(end_tag)
    xml = unescape(re.sub(r"<[^>]*>", "", page[start:end])).replace("\xa0", " ")
    if sha256(xml.encode()).hexdigest() != "f7e9c71ce66be40f607f919cc04a6094a79ffe6cfa188333d247234c5ecaddbb":
        parser.error("Published record differs from the archived XML")
    ns = {"e": "http://schemas.microsoft.com/win/2004/08/events/event"}
    event = ET.fromstring(xml)
    system = event.find("e:System", ns)
    record = {x.attrib["Name"]: x.text for x in event.findall("e:EventData/e:Data", ns)}
    record.update(Channel=system.findtext("e:Channel", namespaces=ns),
                  EventID=int(system.findtext("e:EventID", namespaces=ns)),
                  RecordNumber=int(system.findtext("e:EventRecordID", namespaces=ns)),
                  Hostname=system.findtext("e:Computer", namespaces=ns),
                  SourceName=system.find("e:Provider", ns).attrib["Name"])
    record["@timestamp"] = system.find("e:TimeCreated", ns).attrib["SystemTime"]
    print(json.dumps(record))


if __name__ == "__main__":
    main()
