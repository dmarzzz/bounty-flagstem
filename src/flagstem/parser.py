"""Read command-line options: flags, options that take a value, and the arguments left over."""

import os


class OptionError(Exception):
    """An option that cannot be defined, or a command line that cannot be read."""

    def __init__(self, message, suggestion=None):
        super().__init__(message)
        self.suggestion = suggestion


class Option:
    """One option. A flag is on or off; a value option takes one argument."""

    def __init__(
        self,
        name,
        short=None,
        value=False,
        default=None,
        help="",
        choices=None,
        type=None,
        multiple=False,
        negatable=False,
        env=None,
    ):
        if not name or name.startswith("-") or any(char in name for char in "= \t"):
            raise OptionError("invalid option name: %r" % (name,))
        if short is not None and (len(short) != 1 or short in "-= "):
            raise OptionError("invalid short name: %r" % (short,))
        if choices is not None:
            if not value:
                raise OptionError("option --%s takes no value: choices is for value options" % name)
            choices = tuple(choices)
            if not choices:
                raise OptionError("option --%s: choices must not be empty" % name)
        if type is not None and not value:
            raise OptionError("option --%s takes no value: type is for value options" % name)
        if multiple and default is not None:
            raise OptionError("option --%s: default cannot be combined with multiple" % name)
        if negatable and value:
            raise OptionError("option --%s takes a value: negatable is for flags" % name)
        self.name = name
        self.short = short
        self.value = value
        self.default = default if value else bool(default)
        self.help = help
        self.choices = choices
        self.type = type
        self.multiple = multiple
        self.negatable = negatable
        self.env = env

    @property
    def key(self):
        """The name the option's value is stored under: the long name with `-` as `_`."""
        return self.name.replace("-", "_")

    def metavar(self):
        """The placeholder for the value in usage text."""
        if self.choices is not None:
            return "{%s}" % ",".join(self.choices)
        return self.name.upper().replace("-", "_")

    def spelling(self):
        """The option as usage text shows it, for example `-o, --output OUTPUT`."""
        if self.negatable:
            text = "--[no-]" + self.name
        else:
            text = "--" + self.name
        if self.short:
            text = "-%s, %s" % (self.short, text)
        if self.value:
            text += " " + self.metavar()
        if self.multiple:
            text += " ..."
        return text

    def help_text(self):
        """The help column text, with the env hint appended when set."""
        text = self.help
        if self.env:
            hint = "[env: %s]" % self.env
            text = (text + " " + hint) if text else hint
        return text

    def initial(self):
        """The value before the command line is read (fresh for each parse)."""
        if self.multiple:
            return [] if self.value else 0
        if not self.value:
            return bool(self.default)
        return self.default


def _edit_distance(left, right):
    """Smallest number of single-character insertions, deletions and substitutions."""
    previous = list(range(len(right) + 1))
    for i, a in enumerate(left, 1):
        current = [i]
        for j, b in enumerate(right, 1):
            cost = 0 if a == b else 1
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost))
        previous = current
    return previous[-1]


def closest(name, names):
    """The entry of `names` with the smallest edit distance to `name` that is near, or None."""
    best = None
    best_distance = None
    for candidate in names:
        distance = _edit_distance(name, candidate)
        if distance <= 2 and distance < len(name):
            if best_distance is None or distance < best_distance:
                best = candidate
                best_distance = distance
    return best


def _flag_word(text):
    """Turn an environment variable word into a bool, or raise OptionError."""
    word = text.strip().lower()
    if word in ("1", "true", "yes", "on"):
        return True
    if word in ("0", "false", "no", "off"):
        return False
    raise OptionError("environment variable invalid value %r" % (text,))


class Parser:
    """A set of options, and the code that reads a command line against them."""

    def __init__(self, prog, description="", environ=None, abbrev=True):
        self.prog = prog
        self.description = description
        self.options = []
        self.environ = environ
        self.abbrev = abbrev

    def add_option(self, name, short=None, **settings):
        """Define an option and return it. The settings are those of `Option`."""
        option = Option(name, short, **settings)
        for other in self.options:
            if other.key == option.key:
                raise OptionError("duplicate option: --%s" % option.name)
            if option.short and other.short == option.short:
                raise OptionError("duplicate option: -%s" % option.short)
            if option.negatable and other.name == "no-" + option.name:
                raise OptionError("duplicate option: --%s" % other.name)
            if other.negatable and option.name == "no-" + other.name:
                raise OptionError("duplicate option: --%s" % option.name)
        self.options.append(option)
        return option

    def _resolve_long(self, name):
        """Find the option a long name (or unique prefix) refers to."""
        for option in self.options:
            if option.name == name:
                return option
        matches = [option for option in self.options if option.name.startswith(name)]
        if len(matches) == 1 and name:
            return matches[0]
        if len(matches) > 1:
            listed = ", ".join("--" + option.name for option in matches)
            raise OptionError("ambiguous option: --%s (could be %s)" % (name, listed))
        suggestion = closest(name, [option.name for option in self.options])
        if suggestion is not None:
            raise OptionError(
                "unknown option: --%s (did you mean --%s?)" % (name, suggestion),
                suggestion="--" + suggestion,
            )
        raise OptionError("unknown option: --%s" % name)

    def find_long(self, name):
        for option in self.options:
            if option.name == name:
                return option
        if self.abbrev:
            return self._resolve_long(name)
        matches = [option for option in self.options if option.name == name]
        if matches:
            return matches[0]
        suggestion = closest(name, [option.name for option in self.options])
        if suggestion is not None:
            raise OptionError(
                "unknown option: --%s (did you mean --%s?)" % (name, suggestion),
                suggestion="--" + suggestion,
            )
        raise OptionError("unknown option: --%s" % name)

    def find_short(self, letter):
        for option in self.options:
            if option.short == letter:
                return option
        raise OptionError("unknown option: -%s" % letter)

    def _negation(self, name):
        """The negatable flag `--no-NAME` refers to, if any."""
        if not name.startswith("no-"):
            return None
        target = name[3:]
        for option in self.options:
            if option.negatable and option.name == target:
                return option
        return None

    def defaults(self):
        """The value of every option before the command line is read."""
        return {option.key: option.initial() for option in self.options}

    def store(self, values, option, value):
        if option.choices is not None and value not in option.choices:
            raise OptionError(
                "option --%s: invalid choice %r (choose from %s)"
                % (option.name, value, ", ".join(option.choices))
            )
        if option.type is not None:
            try:
                value = option.type(value)
            except (ValueError, TypeError):
                raise OptionError("option --%s: invalid value %r" % (option.name, value))
        if option.multiple:
            if option.value:
                values[option.key].append(value)
            else:
                values[option.key] += 1
            return
        values[option.key] = value

    def _env_value(self, option):
        if not option.env:
            return None
        source = self.environ if self.environ is not None else os.environ
        text = source.get(option.env)
        if text is None or text == "":
            return None
        if option.value:
            return text
        word = text.strip().lower()
        if word in ("1", "true", "yes", "on"):
            return True
        if word in ("0", "false", "no", "off"):
            return False
        raise OptionError("environment variable %s: invalid value %r" % (option.env, text))

    def parse(self, argv):
        """Read `argv` (without the program name).

        Returns `(values, rest)`: a dict with one entry per option, and the list
        of arguments that are not options. Raises OptionError for a command
        line that cannot be read.
        """
        values = self.defaults()
        rest = []
        args = list(argv)
        while args:
            arg = args.pop(0)
            if arg == "--":
                rest.extend(args)
                break
            if arg.startswith("--"):
                name, equals, text = arg[2:].partition("=")
                option = self._negation(name)
                if option is not None:
                    if equals:
                        raise OptionError("option --%s takes no value" % option.name)
                    values[option.key] = False
                    continue
                option = self.find_long(name)
                if not option.value:
                    if equals:
                        raise OptionError("option --%s takes no value" % option.name)
                    self.store(values, option, True)
                    continue
                if not equals:
                    if not args:
                        raise OptionError("option --%s needs a value" % option.name)
                    text = args.pop(0)
                self.store(values, option, text)
            elif arg.startswith("-") and len(arg) > 1:
                letters = arg[1:]
                index = 0
                while index < len(letters):
                    letter = letters[index]
                    if letter == "-":
                        if index == 0 and len(letters) > 1:
                            raise OptionError("unknown option: %s" % arg)
                        raise OptionError("unknown option: -%s" % letter)
                    option = self.find_short(letter)
                    if not option.value:
                        self.store(values, option, True)
                        index += 1
                        continue
                    tail = letters[index + 1:]
                    if tail:
                        self.store(values, option, tail)
                    else:
                        if not args:
                            raise OptionError("option -%s needs a value" % option.short)
                        self.store(values, option, args.pop(0))
                    break
            else:
                rest.append(arg)
        for option in self.options:
            if option.key in values and values[option.key] == option.initial():
                value = self._env_value(option)
                if value is not None:
                    values[option.key] = value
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
                lines.append(
                    ("  %-*s  %s" % (width, option.spelling(), option.help_text())).rstrip()
                )
        return "\n".join(lines) + "\n"
