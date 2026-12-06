# pyright: reportMissingImports=false
"""The manual search chain: CDN, then lingua libre, then openrussian.

Lingua libre is gated by "Use fallback sources" and openrussian by its own
"Use openrussian for manual search", independently of each other. The
aqt-dependent modules are stubbed for the import and the sources are swapped
on the module afterwards, so no network is touched.
"""

import sys
import types
import unittest

import _bootstrap  # noqa: F401  (registers the add-on as an importable package)

STUBBED = ("forvo_addon.AnkiAudioTools", "forvo_addon.bs4Scraper")
_previous = {name: sys.modules.get(name) for name in STUBBED}
_tools = types.ModuleType(STUBBED[0])
_tools.configBool = lambda key, default=False: default
_scraper = types.ModuleType(STUBBED[1])
_scraper.forga_lookup = _scraper.lookup_word_lingua_libre = lambda *a: []
sys.modules.update(dict(zip(STUBBED, (_tools, _scraper))))
try:
    from forvo_addon import ovrofCDN
finally:
    for name, module in _previous.items():
        if module is None:
            sys.modules.pop(name, None)
        else:
            sys.modules[name] = module

RU = "Russian_ru"


class ManualSearchTest(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.config = {}
        self.found = {}
        self.saved = {
            name: getattr(ovrofCDN, name)
            for name in ("configBool", "forga_lookup", "lookup_word_lingua_libre", "openrussian_lookup")
        }
        ovrofCDN.configBool = lambda key, default=False: self.config.get(key, default)
        ovrofCDN.forga_lookup = self.source("cdn")
        ovrofCDN.lookup_word_lingua_libre = self.source("lingualibre")
        ovrofCDN.openrussian_lookup = self.source("openrussian")

    def tearDown(self):
        for name, value in self.saved.items():
            setattr(ovrofCDN, name, value)

    def source(self, name):
        def lookup(value, language):
            self.calls.append(name)
            return self.found.get(name, [])
        return lookup

    def search(self, word="собака"):
        return ovrofCDN.getAudioSources(word, RU)

    def test_openrussian_is_used_with_fallbacks_off(self):
        self.config = {"Use fallback sources": False, "Use openrussian for manual search": True}
        self.found = {"openrussian": ["or"]}
        self.assertEqual(self.search(), ["or"])
        self.assertEqual(self.calls, ["cdn", "openrussian"])

    def test_openrussian_is_on_by_default(self):
        self.found = {"openrussian": ["or"]}
        self.assertEqual(self.search(), ["or"])

    def test_openrussian_switch_off_skips_it(self):
        self.config = {"Use fallback sources": True, "Use openrussian for manual search": False}
        self.assertEqual(self.search(), [])
        self.assertEqual(self.calls, ["cdn", "lingualibre"])

    def test_lingua_libre_comes_before_openrussian(self):
        self.config = {"Use fallback sources": True, "Use openrussian for manual search": True}
        self.found = {"lingualibre": ["ll"], "openrussian": ["or"]}
        self.assertEqual(self.search(), ["ll"])
        self.assertEqual(self.calls, ["cdn", "lingualibre"])

    def test_cdn_result_stops_the_chain(self):
        self.config = {"Use fallback sources": True, "Use openrussian for manual search": True}
        self.found = {"cdn": ["cdn"], "openrussian": ["or"]}
        self.assertEqual(self.search(), ["cdn"])
        self.assertEqual(self.calls, ["cdn"])


class AutomatedFallbackTest(unittest.TestCase):
    def test_deck_run_fallback_never_asks_openrussian(self):
        calls = []
        saved = (ovrofCDN.configBool, ovrofCDN.lookup_word_lingua_libre, ovrofCDN.openrussian_lookup)
        ovrofCDN.configBool = lambda key, default=False: True
        ovrofCDN.lookup_word_lingua_libre = lambda v, c: calls.append("lingualibre") or []
        ovrofCDN.openrussian_lookup = lambda v, l: calls.append("openrussian") or ["or"]
        try:
            self.assertEqual(ovrofCDN.fallback_lookup("собака", RU), [])
        finally:
            ovrofCDN.configBool, ovrofCDN.lookup_word_lingua_libre, ovrofCDN.openrussian_lookup = saved
        self.assertEqual(calls, ["lingualibre"])


if __name__ == "__main__":
    unittest.main()
