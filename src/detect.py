"""Junk that no fixed path can name in advance. Discovery only: engine.py measures, guards and deletes.

  * web caches of any Chromium / Electron / WebView2 app under AppData
  * superseded versions left behind by app updaters (Squirrel) and editor extension updates
"""
import json
import os
import re
import stat

import rules

# folder names that only browser engines create
CACHE_NAMES = {"code cache", "gpucache", "dawncache", "dawngraphitecache", "dawnwebgpucache", "grshadercache",
               "graphitedawncache", "shadercache", "component_crx_cache", "crashpad"}
VENDORS = {"microsoft", "google", "packages", "bravesoftware", "adobe"}
GENERIC = {"default", "user data", "ebwebview", "partitions", "service worker", "localcache", "roaming", "local",
           "data"}
PROCESS_ALIASES = {"edge": "msedge", "opera software": "opera", "opera gx stable": "opera"}
EDITORS = {".vscode": "code.exe", ".vscode-insiders": "code - insiders.exe", ".cursor": "cursor.exe",
           ".antigravity": "antigravity.exe"}
APP_VERSION = re.compile(r"^app-(\d+(?:\.\d+)+)$", re.I)
PACKAGE_VERSION = re.compile(r"-(\d+(?:\.\d+)+)-(?:full|delta)\.nupkg$", re.I)
EXTENSION = re.compile(r"^(.+?)-(\d+(?:\.\d+)+)(?:-[a-z][a-z0-9-]*)?$")


def is_web_cache(path):
    name = os.path.basename(path).lower()
    if name in CACHE_NAMES:
        return True
    if name == "cache":                                    # generic name: needs the browser-engine layout
        return os.path.isdir(os.path.join(path, "Cache_Data"))
    return name in ("cachestorage", "scriptcache") and \
        os.path.basename(os.path.dirname(path)).lower() == "service worker"


def _entries(path):
    """Entries that are not junctions or symlinks."""
    try:
        with os.scandir(path) as it:
            return [e for e in it if not e.stat(follow_symlinks=False).st_file_attributes
                    & stat.FILE_ATTRIBUTE_REPARSE_POINT]
    except OSError:
        return []


def _subdirs(path):
    return [e for e in _entries(path) if e.is_dir(follow_symlinks=False)]


def _version(text):
    return tuple(int(n) for n in text.split("."))


def web_caches(bases, claimed, cancel):
    """(rule, folders) per app. claimed: normcased folders a fixed rule already owns."""
    apps = {}                                              # name -> (folders, process names)
    stack = [(e.path, [e.name]) for base in bases for e in _subdirs(base)
             if e.name.lower() not in ("temp", "programs")]
    while stack and not cancel.is_set():
        path, parts = stack.pop()
        if os.path.normcase(path) in claimed:
            continue
        if len(parts) > 1 and is_web_cache(path):
            vendor = parts[0].lower() in VENDORS and len(parts) > 2
            folders, procs = apps.setdefault(parts[1 if vendor else 0].split("_")[0], ([], set()))
            folders.append(path)
            for part in parts[:-1]:
                stem = part.split("_")[0].lower()
                if stem not in GENERIC and stem not in VENDORS:
                    procs.update(f"{s}.exe" for s in (stem, stem.replace(" ", ""), PROCESS_ALIASES.get(stem, stem)))
            continue
        stack += [(e.path, parts + [e.name]) for e in _subdirs(path)
                  if e.name.lower() != "onedrive"]       # sync client state: leave it alone
    for app, (folders, procs) in sorted(apps.items()):
        yield rules.R("auto_webcache", "App caches (found automatically)", f"{app} caches", [], procs=sorted(procs),
                      note="Web caches the app rebuilds itself. Logins and settings are not touched."), sorted(folders)


def old_app_versions(local):
    """Apps updated by Squirrel keep old app-x.y.z folders and update packages."""
    for app in _subdirs(local):
        if not os.path.isfile(os.path.join(app.path, "Update.exe")):
            continue
        versions = {_version(m[1]): e.path for e in _subdirs(app.path) if (m := APP_VERSION.match(e.name))}
        if not versions:
            continue
        newest = max(versions)
        if not any(e.name.lower().endswith(".exe") for e in _entries(versions[newest])):
            continue                                       # half-installed update: touch nothing
        procs = [f"{app.name.lower()}.exe"]
        old = sorted(p for v, p in versions.items() if v != newest)
        if old:
            yield rules.R("auto_oldver", "Old versions left behind", f"{app.name}: previous versions", [],
                          action="tree", procs=procs, note="The newest version stays installed."), old
        packages = sorted(e.path for e in _entries(os.path.join(app.path, "packages"))
                          if (m := PACKAGE_VERSION.search(e.name)) and _version(m[1]) < newest)
        if packages:
            yield rules.R("auto_oldpkg", "Old versions left behind", f"{app.name}: old update packages", [],
                          action="files", procs=procs), packages


def old_extensions(home):
    """Extension folders the editor no longer lists, where a newer version of the same one is in use."""
    for editor, proc in EDITORS.items():
        base = os.path.join(home, editor, "extensions")
        try:
            with open(os.path.join(base, "extensions.json"), encoding="utf-8") as f:
                live = {(x.get("relativeLocation") or os.path.basename(x["location"]["path"])).lower()
                        for x in json.load(f)}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue                                       # no reliable list of what is in use
        folders = {e.name.lower(): e.path for e in _subdirs(base)}
        in_use = {}
        for name in live & folders.keys():
            if m := EXTENSION.match(name):
                in_use[m[1]] = max(_version(m[2]), in_use.get(m[1], ()))
        old = sorted(path for name, path in folders.items() if name not in live and (m := EXTENSION.match(name))
                     and m[1] in in_use and _version(m[2]) < in_use[m[1]])
        if old:
            yield rules.R("auto_oldext", "Old versions left behind", f"{editor[1:]}: old extension versions", [],
                          action="tree", procs=[proc], note="A newer version of each is installed."), old


def find(env, claimed, cancel):
    """All automatic findings for one account (env: the %VAR% folder map of its profile)."""
    yield from old_app_versions(env["%LOCALAPPDATA%"])
    yield from old_extensions(env["%USERPROFILE%"])
    yield from web_caches((env["%LOCALAPPDATA%"], env["%APPDATA%"]), claimed, cancel)
