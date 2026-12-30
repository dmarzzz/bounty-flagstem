import unittest

from flagstem import Option, OptionError, Parser


def make():
    parser = Parser("tool", "Copy things.")
    parser.add_option("verbose", "v", help="say more")
    parser.add_option("output", "o", value=True, default="out.txt", help="where to write")
    parser.add_option("dry-run")
    parser.add_option("level", value=True)
    return parser


class Defining(unittest.TestCase):
    def test_add_option_returns_the_option(self):
        option = Parser("tool").add_option("output", "o", value=True, default="x")
        self.assertIsInstance(option, Option)
        self.assertEqual((option.name, option.short, option.value, option.default), ("output", "o", True, "x"))

    def test_key_uses_underscores(self):
        self.assertEqual(Option("dry-run").key, "dry_run")

    def test_flag_default_is_a_bool(self):
        self.assertIs(Option("force").default, False)
        self.assertIs(Option("force", default=1).default, True)

    def test_bad_names(self):
        for name in ("", "-x", "--long", "a=b", "two words"):
            with self.assertRaises(OptionError):
                Option(name)
        for short in ("", "ab", "-", "="):
            with self.assertRaises(OptionError):
                Option("name", short)

    def test_duplicate_long_name(self):
        parser = make()
        with self.assertRaises(OptionError):
            parser.add_option("verbose")
        with self.assertRaises(OptionError):
            parser.add_option("dry_run")

    def test_duplicate_short_name(self):
        parser = make()
        with self.assertRaises(OptionError):
            parser.add_option("version", "v")


class Parsing(unittest.TestCase):
    def test_defaults(self):
        values, rest = make().parse([])
        self.assertEqual(values, {"verbose": False, "output": "out.txt", "dry_run": False, "level": None})
        self.assertEqual(rest, [])

    def test_long_flag(self):
        values, _ = make().parse(["--verbose", "--dry-run"])
        self.assertIs(values["verbose"], True)
        self.assertIs(values["dry_run"], True)

    def test_long_value_as_next_argument(self):
        values, rest = make().parse(["--output", "a.txt", "b"])
        self.assertEqual(values["output"], "a.txt")
        self.assertEqual(rest, ["b"])

    def test_long_value_after_equals(self):
        values, _ = make().parse(["--output=a=b", "--level="])
        self.assertEqual(values["output"], "a=b")
        self.assertEqual(values["level"], "")

    def test_short_forms(self):
        values, rest = make().parse(["-v", "-o", "a.txt", "in"])
        self.assertIs(values["verbose"], True)
        self.assertEqual(values["output"], "a.txt")
        self.assertEqual(rest, ["in"])

    def test_last_one_wins(self):
        values, _ = make().parse(["--level", "1", "--level=2"])
        self.assertEqual(values["level"], "2")

    def test_options_and_arguments_mix(self):
        values, rest = make().parse(["a", "-v", "b", "--level", "3", "c"])
        self.assertEqual(rest, ["a", "b", "c"])
        self.assertEqual(values["level"], "3")

    def test_double_dash_ends_options(self):
        values, rest = make().parse(["-v", "--", "--level", "-o"])
        self.assertEqual(rest, ["--level", "-o"])
        self.assertIsNone(values["level"])

    def test_single_dash_is_an_argument(self):
        _, rest = make().parse(["-", "x"])
        self.assertEqual(rest, ["-", "x"])

    def test_a_value_may_start_with_a_dash(self):
        values, _ = make().parse(["--level", "-5", "-o", "-v"])
        self.assertEqual(values["level"], "-5")
        self.assertEqual(values["output"], "-v")
        self.assertIs(values["verbose"], False)

    def test_unknown_options(self):
        for argv in (["--nope"], ["--nope=1"], ["-x"], ["-xy"]):
            with self.assertRaises(OptionError):
                make().parse(argv)

    def test_unknown_long_option_message(self):
        with self.assertRaises(OptionError) as caught:
            make().parse(["--quiet"])
        self.assertTrue(str(caught.exception).startswith("unknown option: --quiet"))

    def test_missing_value(self):
        for argv in (["--output"], ["-o"], ["-v", "--level"]):
            with self.assertRaises(OptionError):
                make().parse(argv)

    def test_flag_takes_no_value(self):
        with self.assertRaises(OptionError):
            make().parse(["--verbose=yes"])

    def test_parse_does_not_change_argv(self):
        argv = ["-v", "x"]
        make().parse(argv)
        self.assertEqual(argv, ["-v", "x"])


class Types(unittest.TestCase):
    def test_values_are_converted(self):
        parser = Parser("tool")
        parser.add_option("count", "c", value=True, type=int)
        for argv in (["--count", "3"], ["--count=3"], ["-c", "3"]):
            self.assertEqual(parser.parse(argv)[0]["count"], 3)

    def test_bad_value_reports_the_long_name(self):
        parser = Parser("tool")
        parser.add_option("count", "c", value=True, type=int)
        with self.assertRaises(OptionError) as caught:
            parser.parse(["-c", "x"])
        self.assertEqual(str(caught.exception), "option --count: invalid value 'x'")

    def test_default_is_not_converted(self):
        parser = Parser("tool")
        parser.add_option("count", value=True, default="1", type=int)
        self.assertEqual(parser.parse([])[0]["count"], "1")

    def test_not_for_flags(self):
        with self.assertRaises(OptionError):
            Option("force", type=int)


class Usage(unittest.TestCase):
    def test_usage_text(self):
        self.assertEqual(make().usage(), (
            "usage: tool [options] [args]\n"
            "\n"
            "Copy things.\n"
            "\n"
            "options:\n"
            "  -v, --verbose        say more\n"
            "  -o, --output OUTPUT  where to write\n"
            "  --dry-run\n"
            "  --level LEVEL\n"))

    def test_usage_without_options_or_description(self):
        self.assertEqual(Parser("tool").usage(), "usage: tool [options] [args]\n")


if __name__ == "__main__":
    unittest.main()
