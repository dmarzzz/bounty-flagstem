"""Read command-line options: flags, options that take a value, and the arguments left over."""
import os


class OptionError(Exception):
    """An option that cannot be defined, or a command line that cannot be read."""


class Option:
    """One option. A flag is on or off; a value option takes one argument."""

    def __init__(self, name, short=None, value=False, default=None, help="", env=None):
        if not name or name.startswith("-") or any(char in name for char in "= \t"):
            raise OptionError("invalid option name: %r" % (name,))
        if short is not None and (len(short) != 1 or short in "-= "):
            raise OptionError("invalid short name: %r" % (short,))
        self.name = name
        self.short = short
        self.value = value
        self.default = default if value else bool(default)
        self.env = env
        self.help = help

    @property
    def key(self):
        """The name the option's value is stored under: the long name with `-` as `_`."""
        return self.name.replace("-", "_")

    def metavar(self):
        """The placeholder for the value in usage text."""
        return self.name.upper().replace("-", "_")

    def spelling(self):
        """The option as usage text shows it, for example `-o, --output OUTPUT`."""
        text = "--" + self.name
        if self.short:
            text = "-%s, %s" % (self.short, text)
        if self.value:
            text += " " + self.metavar()
        return text


class Parser:
    """A set of options, and the code that reads a command line against them."""

    def __init__(self, prog, description="", environ=None):
        self.prog = prog
        self.description = description
        self.environ = environ
        self.options = []

    def add_option(self, name, short=None, **settings):
        """Define an option and return it. The settings are those of `Option`."""
        option = Option(name, short, **settings)
        for other in self.options:
            if other.key == option.key:
                raise OptionError("duplicate option: --%s" % option.name)
            if option.short and other.short == option.short:
                raise OptionError("duplicate option: -%s" % option.short)
        self.options.append(option)
        return option

    def find_long(self, name):
        for option in self.options:
            if option.name == name:
                return option
        raise OptionError("unknown option: --%s" % name)

    def find_short(self, letter):
        for option in self.options:
            if option.short == letter:
                return option
        raise OptionError("unknown option: -%s" % letter)

    def defaults(self):
        """The value of every option before the command line is read."""
        return {option.key: option.default for option in self.options}

    def store(self, values, option, value):
        values[option.key] = value

    def parse(self, argv):
        """Read `argv` (without the program name).

        Returns `(values, rest)`: a dict with one entry per option, and the list
        of arguments that are not options. Raises OptionError for a command
        line that cannot be read.
        """
        values = self.defaults()
        rest = []
        args = list(argv)
        provided = set()

        def assign(option, value):
            provided.add(option.key)
            self.store(values, option, value)

        while args:
            arg = args.pop(0)
            if arg == "--":
                rest.extend(args)
                break
            if arg.startswith("--"):
                name, equals, text = arg[2:].partition("=")
                option = self.find_long(name)
                if not option.value:
                    if equals:
                        raise OptionError("option --%s takes no value" % option.name)
                    assign(option, True)
                    continue
                if not equals:
                    if not args:
                        raise OptionError("option --%s needs a value" % option.name)
                    text = args.pop(0)
                assign(option, text)
            elif arg.startswith("-") and len(arg) > 1:
                if len(arg) > 2:
                    raise OptionError("unknown option: %s" % arg)
                option = self.find_short(arg[1])
                if not option.value:
                    assign(option, True)
                    continue
                if not args:
                    raise OptionError("option -%s needs a value" % option.short)
                assign(option, args.pop(0))
            else:
                rest.append(arg)
        mapping = os.environ if self.environ is None else self.environ
        for option in self.options:
            if option.env is None or option.key in provided:
                continue
            raw = mapping.get(option.env)
            if raw is None or raw == "":
                continue
            if option.value:
                values[option.key] = raw
            else:
                word = raw.strip().lower()
                if word in ("1", "true", "yes", "on"):
                    values[option.key] = True
                elif word in ("0", "false", "no", "off"):
                    values[option.key] = False
                else:
                    raise OptionError(
                        "environment variable %s: invalid value %r" % (option.env, raw)
                    )
        return values, rest

    def usage(self):
        """The help text: a usage line, the description, and one line per option."""
        lines = ["usage: %s [options] [args]" % self.prog]
        if self.description:
            lines += ["", self.description]
        if self.options:
            width = max(len(option.spelling()) for option in self.options)
            lines += ["", "options:"]
            for option in self.options:
                text = option.help
                if option.env is not None:
                    env_note = "[env: %s]" % option.env
                    text = (text + " " + env_note) if text else env_note
                lines.append(("  %-*s  %s" % (width, option.spelling(), text)).rstrip())
        return "\n".join(lines) + "\n"
