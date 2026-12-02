import unittest
from native.check_sensor import inspection


class ActivePolicyTests(unittest.TestCase):
    def test_reads_utf16_digest_from_named_field_only(self):
        digest = "ABCDEF01" * 8
        report = f"\r\n - Config file: C:\\{digest}\\config.xml\r\n - Config hash:    SHA256={digest}\r\n"
        self.assertEqual(inspection(report.encode("utf-16-le")), (report, digest.lower()))
        for invalid in (report.split(" - Config hash:")[0], report+report, report.replace("SHA256=", "MD5=")):
            with self.assertRaises(ValueError):
                inspection(invalid.encode("utf-16-le"))
