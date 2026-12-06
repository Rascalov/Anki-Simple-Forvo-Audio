from .AnkiAudioTools import configBool
from .bs4Scraper import forga_lookup, lookup_word_lingua_libre
from .normalize import clean, normalize
from .openrussian import openrussian_lookup

"""
Audio acquisition.

The forga CDN is the only real source. It matches exactly, so everything asked
of it goes through `normalize` first: Russian stress marks off, French accents
kept, glosses and edge punctuation gone.

When the CDN has nothing we fall back to lingua libre, but only with "Use
fallback sources" on.

Openrussian (Russian only) is a separate source with its own switches, not
one of the fallbacks. It always answers (synthesising audio where no recording
exists), so it is asked last:
- the manual search dialog uses it when the CDN and lingua libre found
  nothing, if "Use openrussian for manual search" is on;
- the automated deck run uses it as the resolver's gap filler when the
  dialog's checkbox is ticked (its default comes from "Use openrussian for
  automated audio insertion").

Splitting a phrase into words is not done here; `resolver` owns that decision.
"""


def cdn_lookup(value, language):
    """The primary source. `language` is 'Name_code', e.g. 'English_en'."""
    return forga_lookup(value, language)


def fallback_lookup(value, language):
    """Lingua libre, used only once the CDN has come up empty."""
    if not configBool("Use fallback sources"):
        return []
    return lookup_word_lingua_libre(value, language.split("_")[-1])


def manual_openrussian_lookup(value, language):
    """Openrussian for the manual search, behind its own config switch."""
    if not configBool("Use openrussian for manual search", True):
        return []
    return openrussian_lookup(value, language)


def getAudioSources(word, language):
    """Look up a single phrase: CDN, then lingua libre, then openrussian.

    This is the manual search path (the editor dialog), where the user typed or
    selected exactly what they want and every result is worth showing.
    Openrussian generates audio for anything, so it must never shadow a real
    recording and is asked only when nothing else matched.
    """
    value = clean(normalize(word, language)) or word.strip()
    for source in (cdn_lookup, fallback_lookup, manual_openrussian_lookup):
        results = source(value, language)
        if results:
            return results
    return []
