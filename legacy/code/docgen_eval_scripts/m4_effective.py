"""Legacy import/CLI compatibility. Canonical engine: docgen-m2-local/scripts/m4_effective.py."""
import importlib.util as _import_util
import sys as _sys
from pathlib import Path as _Path

_target = _Path(__file__).resolve().parents[3] / 'skills' / "docgen-m2-local" / "scripts" / "m4_effective.py"
_sys.path.insert(0, str(_target.parent))
_spec = _import_util.spec_from_file_location("_docgen_m4_effective_engine", _target)
_module = _import_util.module_from_spec(_spec)
_sys.modules[_spec.name] = _module
_spec.loader.exec_module(_module)
globals().update({k: v for k, v in vars(_module).items() if not k.startswith("__")})

if __name__ == "__main__":
    if hasattr(_module, "main"):
        _module.main()
