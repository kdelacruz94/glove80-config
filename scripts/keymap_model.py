"""Parse the ZMK keymap and model how its layers resolve.

The model follows ZMK: the highest active layer with a non-`&trans` binding wins,
`&to N` leaves only the default layer and N, and a combo fires only when its
`layers` list holds the highest active layer.
"""
import re

KEYMAP = "config/glove80.keymap"
LAYOUT = "layout/V52-Everforest-QWERTY.json"
POSITIONS = 80
MAX_HELD = 2  # momentary layers held at once while searching for a way out

HOME_ROW = ("LeftPinky", "LeftRingy", "LeftMiddy", "LeftIndex",
            "RightIndex", "RightMiddy", "RightRingy", "RightPinky")


class Unmodelled(ValueError):
    """A binding names a layer but the model does not know what it does."""


class Keymap:
    def __init__(self, text):
        self.text = text
        self.known_actions = {}
        self.layers = {}
        for name, index in re.findall(r"^#define LAYER_(\w+) (\d+)$", text, re.M):
            self.layers.setdefault(name, int(index))
        self.names = sorted(self.layers, key=self.layers.get)
        self.defines = {}
        for name, value in re.findall(r"^\s*#define (\w+)[ \t]+(.+)$", text.replace("\\\n", " "), re.M):
            self.defines.setdefault(name, value.split("//")[0].strip())
        keymap = text.split("/* Automatically generated keymap */", 1)[-1]
        self.bindings = {
            name: split_bindings(body)
            for name, body in re.findall(r"layer_(\w+) \{\s*bindings = <(.*?)>;", keymap, re.S)
        }
        nodes = re.findall(r"(\w+): \w+ \{([^{}]*)\}", text)
        self.hold_mo = {
            label for label, body in nodes
            if "zmk,behavior-hold-tap" in body and re.search(r"bindings = <&mo>", body)
        }
        self.choices = {  # a mod-morph or tap-dance acts as any one of its bindings
            label: re.findall(r"<([^<>]*)>", re.search(r"bindings = (.*?);", body, re.S)[1])
            for label, body in nodes
            if re.search(r"zmk,behavior-(mod-morph|tap-dance)", body)
        }
        for label, layer in re.findall(r"^\s*ZMK_TD_LAYER\((\w+), (LAYER_\w+)\)", text, re.M):
            self.choices[label] = [f"&mo {layer}", f"&to {layer}"]
        # The home-row macros press their helper layer only in this optional mode.
        self.bilateral = bool(re.search(r"^\s*#define ENFORCE_BILATERAL\b", text, re.M))
        self.macros = {
            name: [step for group in re.findall(r"<([^<>]*)>", body) for step in split_bindings(group)]
            for name, body in
            re.findall(r"^\s*ZMK_MACRO\((\w+),(?:(?!ZMK_MACRO).)*?\bbindings\s*= (<[^;]*>);", text, re.S | re.M)
        }
        self.combos = [Combo(self, *found) for found in combo_nodes(text)]

    def number(self, token):
        """An integer property or key position, through named defines."""
        value = self.expand([token])
        return int(value[0]) if len(value) == 1 and value[0].isdigit() else None

    def expand(self, tokens):
        """Replace object-like macros (such as named combo layer groups) by their tokens."""
        out = []
        for token in tokens:
            value = self.defines.get(token)
            out += self.expand(value.split()) if value and not token.startswith("LAYER_") else [token]
        return out

    def layer(self, token):
        token = self.defines.get(token, token) if token.startswith("LAY_") else token
        if token.isdigit():
            return int(token)
        if token.startswith("LAYER_") and token[6:] in self.layers:
            return self.layers[token[6:]]
        return None

    def actions(self, binding):
        """Layer actions of one binding: ("to"|"tog"|"mo", layer index).

        Raises Unmodelled for a behavior that names a layer in a way this model
        does not know, so a new layer key cannot be silently misread.
        """
        if binding not in self.known_actions:
            self.known_actions[binding] = self.read_actions(binding)
        return self.known_actions[binding]

    def read_actions(self, binding):
        name, *args = re.split(r"[\s(),]+", binding.strip().rstrip(")"))
        name = name[1:]
        first = self.layer(args[0]) if args else None
        if name in ("to", "tog") and first is not None:
            return [(name, first)]
        if name in self.choices and not args:
            return [a for inner in self.choices[name] for a in self.actions(inner)]
        if name in self.macros and not args:
            return [a for step in self.macros[name] for a in self.actions(step)]
        if name in HOME_ROW and name in self.layers:
            held = self.bilateral and self.layer(args[1]) == 0
            return [("mo", self.layers[name])] if held else []
        if (name in self.hold_mo or name in ("mo", "sl")) and first is not None:
            return [("mo", first)]
        if name == "mod_tab_chord":  # holds the layer given as its second argument
            return [("mo", self.layer(args[1]))]
        if any(arg.startswith(("LAYER_", "LAY_")) for arg in args):
            raise Unmodelled(name)
        return []


def split_bindings(body):
    body = re.sub(r"//.*|/\*.*?\*/", "", body)
    return [" ".join(b.split()) for b in re.split(r"(?=&)", body) if b.strip()]


def combo_blocks(text):
    """(offset, body) of each `combos` node, with #ifdef branches of never-defined macros removed."""
    defined = set(re.findall(r"^\s*#define (\w+)", text, re.M))
    for start in (m.start() for m in re.finditer(r"\bcombos \{", text)):
        depth, end = 0, start
        for end in range(start, len(text)):
            depth += {"{": 1, "}": -1}.get(text[end], 0)
            if depth == 0 and text[end] == "}":
                break
        out, stack = [], []
        for line in text[start:end].splitlines():
            directive = re.match(r"\s*#\s*(ifdef|ifndef|if|else|elif|endif)\b(.*)", line)
            if not directive:
                if all(stack):
                    out.append(line)
                continue
            kind, rest = directive.groups()
            if kind == "endif":
                stack.pop()
            elif kind == "else":
                stack[-1] = not stack[-1]
            elif kind in ("ifdef", "ifndef"):
                stack.append((rest.split()[0] in defined) == (kind == "ifdef"))
            elif kind == "if" and re.fullmatch(r"[\s()!&|]*(defined\(\w+\)[\s()!&|]*)+", rest):
                expr = re.sub(r"defined\((\w+)\)", lambda m: f" {m[1] in defined} ", rest)
                stack.append(eval(expr.replace("&&", " and ").replace("||", " or ").replace("!", " not ")))
            else:
                raise ValueError(f"unsupported conditional in combos: {line.strip()}")
        yield start, "\n".join(out)


def combo_nodes(text):
    """(section, name, properties) of every combo that is compiled in."""
    custom = text.find("/* Automatically generated combos definitions */")
    for start, block in combo_blocks(text):
        for name, body in re.findall(r"(\w+) \{([^{}]*key-positions[^{}]*)\}", block):
            properties = dict(re.findall(r"([\w-]+)\s*=\s*<([^>]*)>;", body))
            flags = set(re.findall(r"^\s*([\w-]+);", body, re.M))
            yield ("custom" if start < custom else "generated"), name, {**properties, **dict.fromkeys(flags)}


class Combo:
    def __init__(self, km, section, name, properties):
        self.generated, self.name, self.properties = section == "generated", name.removeprefix("combo_"), properties
        self.binding = properties["bindings"]
        tokens = km.expand(properties["key-positions"].split())
        self.positions = [km.number(token) for token in tokens]
        # ZMK's default is 50 ms; no `layers` property means every layer.
        self.timeout = km.number(properties.get("timeout-ms", "50"))
        layers = properties.get("layers")
        self.layers = {km.layer(token) for token in km.expand(layers.split())} if layers else set(km.layers.values())


def resolve(km, active, position):
    for layer in sorted(active, reverse=True):
        binding = km.bindings[km.names[layer]][position]
        if binding != "&trans":
            return layer, binding
    return 0, "&none"


def moves(km, persistent, held):
    """Every (persistent, held) state one key press or combo away."""
    active = persistent | held
    presses = [resolve(km, active, p)[1] for p in range(POSITIONS)]
    top = max(active)
    presses += [combo.binding for combo in km.combos if top in combo.layers]
    for binding in presses:
        for kind, layer in km.actions(binding):
            if kind == "to":
                yield frozenset({0, layer}), frozenset()
            elif kind == "tog" and layer != 0 and layer not in held:
                yield persistent ^ {layer}, held
            elif kind == "mo" and layer not in active and len(held) < MAX_HELD:
                yield persistent, held | {layer}
    if held:
        yield persistent, frozenset()


def explore(km):
    start = (frozenset({0}), frozenset())
    edges, todo = {}, [start]
    while todo:
        state = todo.pop()
        if state in edges:
            continue
        edges[state] = set(moves(km, *state))
        todo.extend(edges[state] - edges.keys())
    return edges


def render(node, layer_names):
    value = node["value"]
    if isinstance(value, int):
        return str(value)
    if value == "Custom":
        return node["params"][0]["value"]
    params = [render(p, layer_names) for p in node.get("params", [])]
    if value == "&magic":
        return f"&magic {layer_names.index('Magic')} 0"
    if value == "&reset":
        return "&sys_reset"
    if not value.startswith("&"):
        return f"{value}({','.join(params)})" if params else str(value)
    return " ".join([value, *params])


def normalize(binding, km):
    tokens = re.findall(r"LAYER_\w+|\w+|[^\w\s]", binding)
    return " ".join(str(km.layer(t)) if t.startswith("LAYER_") and km.layer(t) is not None else t
                    for t in tokens)


SECTIONS = {
    "custom_devicetree": ("/* Custom Device-tree */\n", "\n\n/* Input Listeners */"),
    "custom_defined_behaviors": ("/* Custom Defined Behaviors */\n/ {\n",
                                 "\n};\n\n/* Generated input processors */"),
}


def section(text, before, after):
    start = text.find(before)
    end = text.find(after, start)
    return text[start + len(before):end] if 0 <= start < end else None
