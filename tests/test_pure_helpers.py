import unittest

from duckdock_updater import ver_tuple
from duckdock_windows import parse_lhm
from duckdock_preview import _THUMBNAIL_PROPERTIES


class PureHelperTests(unittest.TestCase):
    def test_parse_lhm_prefers_cpu_package_temperature_and_fastest_fan(self):
        data = {
            "Text": "Computer",
            "Children": [
                {"Text": "CPU Package", "Value": "72.5 °C"},
                {"Text": "GPU", "Value": "48 °C"},
                {"Text": "Fan 1", "Value": "900 RPM"},
                {"Text": "Fan 2", "Value": "1200 RPM"},
            ],
        }

        self.assertEqual(parse_lhm(data), (72.5, 1200.0))

    def test_parse_lhm_returns_none_without_sensor_values(self):
        self.assertEqual(parse_lhm({"Text": "Computer", "Children": []}), (None, None))

    def test_ver_tuple_compares_numeric_release_components(self):
        self.assertEqual(ver_tuple("v1.2.3"), (1, 2, 3))
        self.assertGreater(ver_tuple("v1.10.0"), ver_tuple("v1.2.9"))

    def test_dwm_thumbnail_properties_follow_windows_field_order(self):
        names = [name for name, _ in _THUMBNAIL_PROPERTIES._fields_]
        self.assertEqual(names, [
            "dwFlags", "rcDestination", "rcSource", "opacity", "fVisible",
            "fSourceClientAreaOnly",
        ])


if __name__ == "__main__":
    unittest.main()
