import unittest

from flagstem.parser import OptionError, Parser


def make_parser():
    parser = Parser("prog")
    parser.add_option(
        "format", short="f", value=True, default="json", choices=["json", "yaml"]
    )
    return parser


class ChoicesTest(unittest.TestCase):
    def test_valid_long_short_and_equals(self):
        parser = make_parser()
        self.assertEqual(parser.parse(["--format", "yaml"])[0]["format"], "yaml")
        self.assertEqual(parser.parse(["--format=json"])[0]["format"], "json")
        self.assertEqual(parser.parse(["-f", "yaml"])[0]["format"], "yaml")

    def test_default(self):
        self.assertEqual(make_parser().parse([])[0]["format"], "json")

    def test_invalid_choice_names_option_and_choices(self):
        with self.assertRaises(OptionError) as caught:
            make_parser().parse(["--format", "xml"])
        message = str(caught.exception)
        self.assertIn("--format", message)
        self.assertIn("xml", message)
        self.assertIn("json", message)
        self.assertIn("yaml", message)

    def test_usage_shows_choices(self):
        self.assertIn("-f, --format {json,yaml}", make_parser().usage())

    def test_choices_require_value_option(self):
        with self.assertRaises(OptionError):
            Parser("prog").add_option("verbose", choices=["yes", "no"])

    def test_empty_and_string_choices_rejected(self):
        with self.assertRaises(OptionError):
            Parser("prog").add_option("format", value=True, choices=[])
        with self.assertRaises(OptionError):
            Parser("prog").add_option("format", value=True, choices="json")

    def test_default_outside_choices_rejected(self):
        with self.assertRaises(OptionError):
            Parser("prog").add_option(
                "format", value=True, default="xml", choices=["json", "yaml"]
            )


if __name__ == "__main__":
    unittest.main()
