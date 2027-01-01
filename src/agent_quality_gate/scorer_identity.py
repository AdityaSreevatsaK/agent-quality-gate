"""Source fingerprints of custom scorers, so strict comparison notices edited scorer code."""

import hashlib
import importlib
import inspect
from functools import partial
from pathlib import Path

from agent_quality_gate.adapters import load_factory


def scorer_sha256(ref: str) -> str:
    """Hash the referenced module's source file and the file that defines the scorer, which can be the same one.

    Both count because a re-export or a wrapper can keep part of the logic in either file. Other modules
    that they import are not covered. Line endings are normalized as in dataset_sha256.
    """
    factory = load_factory(ref)
    module = importlib.import_module(ref.partition(":")[0])
    try:
        digests = [_source_digest(module), _source_digest(_definition(factory))]
    except (OSError, TypeError, ValueError):
        # The cause can hold a local path, and strict evidence must not quietly go without a fingerprint.
        raise ValueError(
            f"strict evaluation cannot read the Python source of scorer {ref}, so a later change would go unnoticed"
        ) from None
    return hashlib.sha256(b"".join(digests)).hexdigest()


def _definition(factory: object) -> object:
    """The function or class behind functools.wraps decorators, partials and callable instances."""
    target = inspect.unwrap(factory)  # type: ignore[arg-type]
    while isinstance(target, partial):
        target = inspect.unwrap(target.func)
    return target if inspect.isclass(target) or inspect.isroutine(target) else type(target)


def _source_digest(target: object) -> bytes:
    source = inspect.getsourcefile(target)  # type: ignore[arg-type]
    if source is None:
        raise OSError("no source file")
    return hashlib.sha256(Path(source).read_bytes().replace(b"\r\n", b"\n")).digest()
