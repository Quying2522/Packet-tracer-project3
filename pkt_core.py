"""Local compatibility adapter for the ``pkt_core`` library.

``build_lab.py`` was written against the ``pkt_core`` builder API
(``Lab()``, ``add_device()``, ``link()``, ``save()``, raw ``devs``/``net``
XML elements and ``modules`` templates) provided by the
``packet-tracer-pkt-format`` distribution.  That distribution exposes the
same builder as the ``pkt_core`` package, but this file sits next to
``build_lab.py`` and would shadow the installed package, so it loads the
installed package explicitly (temporarily removing this directory from
``sys.path``) and then patches two gaps the older script relied on:

* ``Lab()`` with no seed argument drops the bundled seed devices, so the
  names used by ``build_lab.py`` (R1, SW1, ...) are free immediately.
* ``device_count`` / ``link_count`` properties used in the final print.

Install the dependency with::

    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt
    .venv/bin/python build_lab.py
"""

from __future__ import annotations

import sys
from pathlib import Path

_here = Path(__file__).resolve().parent


def _norm(entry: str) -> str:
    try:
        return str(Path(entry or ".").resolve())
    except Exception:
        return entry


_saved_path = sys.path[:]
sys.path = [p for p in sys.path if _norm(p) != str(_here)]
# Drop this partially-initialised local module so the import below finds
# the installed package instead of recursing into this file.
sys.modules.pop("pkt_core", None)
try:
    import pkt_core as _pkg  # type: ignore[no-redef]
except ImportError as exc:  # pragma: no cover - handled at runtime
    sys.path = _saved_path
    raise ImportError(
        "pkt_core: the 'packet-tracer-pkt-format' distribution is not "
        "installed. Create a venv and install requirements.txt first:\n"
        "  python3 -m venv .venv\n"
        "  .venv/bin/pip install -r requirements.txt\n"
        "  .venv/bin/python build_lab.py"
    ) from exc
finally:
    sys.path = _saved_path

_BaseLab = _pkg.Lab


class Lab(_BaseLab):  # type: ignore[misc,valid-type]
    """Builder lab with the seed topology pruned by default."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not args and "seed" not in kwargs:
            # build_lab.py places its own R1/SW1/... devices right away;
            # the bundled seed would clash with those names.
            try:
                self.prune_seed_devices()
            except Exception:
                pass

    @property
    def device_count(self) -> int:
        return len(self.devs.findall("DEVICE"))

    @property
    def link_count(self) -> int:
        links = self.net.find("LINKS")
        return len(links.findall("LINK")) if links is not None else 0


# Make ``from pkt_core import Lab`` (already in sys.modules as the installed
# package) return the patched subclass.
_pkg.Lab = Lab  # type: ignore[misc]

__all__ = [name for name in dir(_pkg) if not name.startswith("__")] + ["Lab"]
__version__ = getattr(_pkg, "__version__", "0.0")
