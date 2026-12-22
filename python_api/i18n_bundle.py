#!/usr/bin/env python3
import os
import re
import locale

API_DIR = os.path.dirname(os.path.abspath(__file__))
RES_DIR = os.path.abspath(os.path.join(API_DIR, "../resources"))

def _parse_strings_file(path: str) -> dict:
    res = {}
    if not os.path.exists(path):
        return res
    raw = open(path, encoding="utf-8").read()
    for m in re.finditer(r'"([^"]+)"\s*=\s*"((?:[^"\\]|\\.)*)"\s*;', raw):
        res[m.group(1)] = m.group(2).replace('\\"', '"').replace("\\n", "\n")
    return res

class LocalizableBundle:
    def __init__(self, res_dir: str = RES_DIR):
        self.res_dir = res_dir
        self._cache = {
            lang: _parse_strings_file(os.path.join(res_dir, f"{lang}.lproj", "Localizable.strings"))
            for lang in ("en", "ru", "zh")
        }
        sys_loc = (os.environ.get("THHF_LANG") or locale.getdefaultlocale()[0] or "en").lower()
        if sys_loc.startswith("ru"):
            self.default_lang = "ru"
        elif sys_loc.startswith("zh"):
            self.default_lang = "zh"
        else:
            self.default_lang = "en"

    def detect_lang(self, text: str) -> str:
        cyr = len(re.findall(r"[\u0400-\u04FF]", text))
        cjk = len(re.findall(r"[\u4e00-\u9fff]", text))
        lat = len(re.findall(r"[a-zA-Z]", text))
        if cjk > 0 and cjk >= cyr and cjk >= lat:
            return "zh"
        if lat > 0 and lat > cyr:
            return "en"
        if cyr > 0:
            return "ru"
        return self.default_lang

    def get(self, key: str, lang: str | None = None, **kwargs) -> str:
        l = (lang or self.default_lang).lower()
        tpl = self._cache.get(l, {}).get(key) or self._cache.get("en", {}).get(key) or key
        return tpl.format(**kwargs) if kwargs else tpl

_BUNDLE = LocalizableBundle()

def L(key: str, lang: str | None = None, **kwargs) -> str:
    return _BUNDLE.get(key, lang=lang, **kwargs)
