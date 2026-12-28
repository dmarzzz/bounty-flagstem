import unittest

from flagstem import Option, OptionError, Parser


class ValueChoicesEdgeCases(unittest.TestCase):
    def test_generator_and_list_mutation_do_not_affect_stored_tuple(self):
        raw = ["json", "text", "yaml"]
        opt = Option("format", "f", value=True, choices=raw)
        raw.append("xml")
        self.assertEqual(opt.choices, ("json", "text", "yaml"))
        opt_gen = Option("mode", value=True, choices=(x for x in ("fast", "safe")))
        self.assertEqual(opt_gen.choices, ("fast", "safe"))

    def test_flag_with_empty_or_nonempty_choices_raises(self):
        for bad in (["a"], (), []):
            with self.assertRaises(OptionError):
                Option("verbose", "v", value=False, choices=bad)

    def test_non_iterable_or_non_string_choice_raises(self):
        for bad in (123, [1, 2], ["ok", None]):
            with self.assertRaises(OptionError):
                Option("format", value=True, choices=bad)

    def test_repr_formatting_on_quotes_and_hyphenated_long_name(self):
        parser = Parser("tool")
        parser.add_option("log-level", "l", value=True, choices=["info", "warn", "error"])
        with self.assertRaises(OptionError) as ctx:
            parser.parse(["-l", "it's-bad"])
        self.assertEqual(
            str(ctx.exception),
            'option --log-level: invalid choice "it\'s-bad" (choose from info, warn, error)',
        )

    def test_earlier_invalid_choice_fails_before_later_valid_override(self):
        parser = Parser("tool")
        parser.add_option("format", "f", value=True, choices=["json", "text"])
        with self.assertRaises(OptionError):
            parser.parse(["--format", "bad", "--format", "json"])

    def test_empty_string_choice_when_explicitly_allowed(self):
        parser = Parser("tool")
        parser.add_option("sep", "s", value=True, choices=["", ",", "\t"])
        values, _ = parser.parse(["--sep="])
        self.assertEqual(values["sep"], "")
        self.assertIn("--sep {,,,\t}", parser.usage())

    def test_missing_value_still_reports_needs_a_value(self):
        parser = Parser("tool")
        parser.add_option("format", "f", value=True, choices=["json", "text"])
        with self.assertRaises(OptionError) as c1:
            parser.parse(["--format"])
        self.assertEqual(str(c1.exception), "option --format needs a value")
        with self.assertRaises(OptionError) as c2:
            parser.parse(["-f"])
        self.assertEqual(str(c2.exception), "option -f needs a value")


if __name__ == "__main__":
    unittest.main()
