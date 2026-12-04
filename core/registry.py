"""
Ordered module registry for discovering and retrieving registered Case Studies.
"""

from __future__ import annotations

from typing import Dict, List

from core.base_module import CaseStudyModule


class ModuleRegistry:
    """Stores registered `CaseStudyModule` plugins in insertion order."""

    def __init__(self) -> None:
        self._modules: Dict[str, CaseStudyModule] = {}

    def register(self, module: CaseStudyModule) -> CaseStudyModule:
        """Registers a Case Study module, rejecting empty or duplicate IDs."""
        module_id = getattr(module, "module_id", "").strip()
        if not module_id:
            raise ValueError("CaseStudyModule must define a non-empty 'module_id'.")
        if module_id in self._modules:
            raise ValueError(f"Duplicate module_id '{module_id}' is already registered.")
        self._modules[module_id] = module
        return module

    def has(self, module_id: str) -> bool:
        """Returns True if a module with `module_id` is registered."""
        return module_id in self._modules

    def get(self, module_id: str) -> CaseStudyModule:
        """Retrieves a registered module by ID or raises KeyError."""
        if module_id not in self._modules:
            raise KeyError(f"Module '{module_id}' is not registered.")
        return self._modules[module_id]

    def get_all(self) -> List[CaseStudyModule]:
        """Returns all registered modules in registration order."""
        return list(self._modules.values())

    def __len__(self) -> int:
        return len(self._modules)

    def __contains__(self, module_id: object) -> bool:
        return module_id in self._modules
