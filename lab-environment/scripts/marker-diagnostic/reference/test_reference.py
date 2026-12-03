import unittest
from xml.etree import ElementTree as ET

from package import profile


class ReferencePolicyTests(unittest.TestCase):
    def test_only_the_shredding_filter_varies_between_arms(self):
        narrow, broad = [ET.fromstring(profile(v)) for v in (False, True)]
        marker = narrow.find("EventFiltering/FileBlockShredding")
        self.assertEqual(marker.attrib, {"onmatch": "include"})
        self.assertEqual(marker[0].attrib, {"condition": "is"})
        self.assertEqual(marker[0].text, r"C:\lab\blocking-probe\marker.txt")
        reference = broad.find("EventFiltering/FileBlockShredding")
        self.assertEqual(reference.attrib, {"onmatch": "exclude"})
        self.assertEqual(len(reference), 0)
        for root, filter_rule in ((narrow, marker), (broad, reference)):
            root.find("EventFiltering").remove(filter_rule)
        self.assertEqual(ET.tostring(narrow), ET.tostring(broad))
        self.assertEqual(broad.find(".//FileBlockExecutable/TargetFilename").text, "KnownRansomware.exe")


if __name__ == "__main__":
    unittest.main()
