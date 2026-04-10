# Licensed under the GPL: https://www.gnu.org/licenses/old-licenses/gpl-2.0.html
# For details: https://github.com/pylint-dev/pylint/blob/main/LICENSE
# Copyright (c) https://github.com/pylint-dev/pylint/blob/main/CONTRIBUTORS.txt

"""Visitor doing some post-processing on the astroid tree.

Try to resolve definitions (namespace) dictionary, relationship...
"""

from __future__ import annotations

import os
import traceback
from abc import ABC, abstractmethod
from collections.abc import Callable, Sequence

import astroid
import astroid.exceptions
import astroid.modutils
from astroid import nodes
from astroid.typing import InferenceResult

from pylint import constants
from pylint.checkers.utils import safe_infer
from pylint.pyreverse import utils
from pylint.pyreverse.node_info import ClassInfo, FunctionInfo, InfoDict, ModuleInfo

_WrapperFuncT = Callable[
    [Callable[[str], nodes.Module], str, bool], nodes.Module | None
]


def _astroid_wrapper(
    func: Callable[[str], nodes.Module],
    modname: str,
    verbose: bool = False,
) -> nodes.Module | None:
    pass


class IdGeneratorMixIn:
    """Mixin adding the ability to generate integer uid."""

    def __init__(self, start_value: int = 0) -> None:
        self.id_count = start_value

    def init_counter(self, start_value: int = 0) -> None:
        """Init the id counter."""
        pass

    def generate_id(self) -> int:
        """Generate a new identifier."""
        pass


class Project:
    """A project handle a set of modules / packages."""

    def __init__(self, name: str = ""):
        self.name = name
        self.uid: int | None = None
        self.path: str = ""
        self.modules: list[nodes.Module] = []
        self.locals: dict[str, nodes.Module] = {}
        self.__getitem__ = self.locals.__getitem__
        self.__iter__ = self.locals.__iter__
        self.values = self.locals.values
        self.keys = self.locals.keys
        self.items = self.locals.items

    def add_module(self, node: nodes.Module) -> None:
        self.locals[node.name] = node
        self.modules.append(node)

    def get_module(self, name: str) -> nodes.Module:
        return self.locals[name]

    def get_children(self) -> list[nodes.Module]:
        return self.modules

    def __repr__(self) -> str:
        return f"<Project {self.name!r} at {id(self)} ({len(self.modules)} modules)>"


class Linker(IdGeneratorMixIn, utils.LocalsVisitor):
    """Walk on the project tree and resolve relationships.

    Analysis data is stored in info dictionaries (class_info, module_info,
    function_info). See node_info module for details
    on the stored attributes.

    If tag=True, unique identifiers are generated for visited nodes.
    """

    def __init__(self, project: Project, tag: bool = False) -> None:
        IdGeneratorMixIn.__init__(self)
        utils.LocalsVisitor.__init__(self)
        # tag nodes or not
        self.tag = tag
        # visited project
        self.project = project

        # Info storage (auto-creating dicts)
        self.class_info: InfoDict[nodes.ClassDef, ClassInfo] = InfoDict(ClassInfo)
        self.module_info: InfoDict[nodes.Module, ModuleInfo] = InfoDict(ModuleInfo)
        self.function_info: InfoDict[nodes.FunctionDef, FunctionInfo] = InfoDict(
            FunctionInfo
        )
        self._handled_assigns: set[nodes.AssignName] = set()

        # Chain: Composition → Aggregation → Association
        self.compositions_handler = CompositionsHandler()
        aggregation_handler = AggregationsHandler()
        association_handler = AssociationsHandler()

        self.compositions_handler.set_next(aggregation_handler)
        aggregation_handler.set_next(association_handler)

    def visit_project(self, node: Project) -> None:
        """Visit a pyreverse.utils.Project node and optionally assign a unique id."""
        pass

    def visit_module(self, node: nodes.Module) -> None:
        """Visit an nodes.Module node and optionally assign a unique id."""
        pass

    def visit_classdef(self, node: nodes.ClassDef) -> None:
        """Visit an nodes.Class node and optionally assign a unique id."""
        pass

    def visit_functiondef(self, node: nodes.FunctionDef) -> None:
        """Visit an nodes.Function node and optionally assign a unique id."""
        pass

    def visit_assignname(self, node: nodes.AssignName) -> None:
        """Visit an AssignName node and update locals_type for its frame."""
        pass

    @staticmethod
    def handle_assignattr_type(node: nodes.AssignAttr, info: ClassInfo) -> None:
        """Handle an astroid.assignattr node.

        handle instance_attrs_type
        """
        pass

    def visit_import(self, node: nodes.Import) -> None:
        """Visit an nodes.Import node.

        resolve module dependencies
        """
        pass

    def visit_importfrom(self, node: nodes.ImportFrom) -> None:
        """Visit an nodes.ImportFrom node.

        resolve module dependencies
        """
        pass

    def compute_module(self, context_name: str, mod_path: str) -> bool:
        """Should the module be added to dependencies ?"""
        pass

    def _imported_module(
        self, node: nodes.Import | nodes.ImportFrom, mod_path: str, relative: bool
    ) -> None:
        """Notify an imported module, used to analyze dependencies."""
        pass


class RelationshipHandlerInterface(ABC):
    @abstractmethod
    def set_next(
        self, handler: RelationshipHandlerInterface
    ) -> RelationshipHandlerInterface:
        raise NotImplementedError()

    @abstractmethod
    def handle(
        self,
        node: nodes.AssignAttr | nodes.AssignName,
        parent: nodes.ClassDef,
        info: ClassInfo,
    ) -> None:
        raise NotImplementedError()


class AbstractRelationshipHandler(RelationshipHandlerInterface):
    """
    Chain of Responsibility for handling types of relationships, useful
    to expand in the future if we want to add more distinct relationships.

    Every link of the chain checks if it's a certain type of relationship.
    If no relationship is found it's set as a generic relationship in `relationships_type`.

    The default chaining behavior is implemented inside the base handler
    class.
    """

    _next_handler: RelationshipHandlerInterface

    def set_next(
        self, handler: RelationshipHandlerInterface
    ) -> RelationshipHandlerInterface:
        self._next_handler = handler
        return handler

    @abstractmethod
    def handle(
        self,
        node: nodes.AssignAttr | nodes.AssignName,
        parent: nodes.ClassDef,
        info: ClassInfo,
    ) -> None:
        if self._next_handler:
            self._next_handler.handle(node, parent, info)


class CompositionsHandler(AbstractRelationshipHandler):
    """Handle composition relationships where parent creates child objects."""

    def handle(
        self,
        node: nodes.AssignAttr | nodes.AssignName,
        parent: nodes.ClassDef,
        info: ClassInfo,
    ) -> None:
        # If the node is not part of an assignment, pass to next handler
        pass


class AggregationsHandler(AbstractRelationshipHandler):
    """Handle aggregation relationships where parent receives child objects."""

    def handle(
        self,
        node: nodes.AssignAttr | nodes.AssignName,
        parent: nodes.ClassDef,
        info: ClassInfo,
    ) -> None:
        # If the node is not part of an assignment, pass to next handler
        pass


class AssociationsHandler(AbstractRelationshipHandler):
    """Handle regular association relationships."""

    def handle(
        self,
        node: nodes.AssignAttr | nodes.AssignName,
        parent: nodes.ClassDef,
        info: ClassInfo,
    ) -> None:
        # Extract the name to handle both AssignAttr and AssignName nodes
        pass


def resolve_to_class_def(types: set[nodes.NodeNG]) -> set[nodes.ClassDef]:
    """Resolve a set of nodes to ClassDef nodes."""
    pass


def extract_element_types(inferred_types: set[InferenceResult]) -> set[nodes.NodeNG]:
    """Extract element types in case the inferred type is a container.

    This function checks if the inferred type is a container type (like list, dict, etc.)
    and extracts the element type(s) from it. If the inferred type is a direct type (like a class),
    it adds that type directly to the set of element types it returns.
    """
    pass


def project_from_files(
    files: Sequence[str],
    func_wrapper: _WrapperFuncT = _astroid_wrapper,
    project_name: str = "no name",
    black_list: tuple[str, ...] = constants.DEFAULT_IGNORE_LIST,
    verbose: bool = False,
) -> Project:
    """Return a Project from a list of files or modules."""
    # build the project representation
    astroid_manager = astroid.MANAGER
    project = Project(project_name)
    for something in files:
        if not os.path.exists(something):
            fpath = astroid.modutils.file_from_modpath(something.split("."))
        elif os.path.isdir(something):
            fpath = os.path.join(something, "__init__.py")
        else:
            fpath = something
        ast = func_wrapper(astroid_manager.ast_from_file, fpath, verbose)
        if ast is None:
            continue
        project.path = project.path or ast.file
        project.add_module(ast)
        base_name = ast.name
        # recurse in package except if __init__ was explicitly given
        if ast.package and something.find("__init__") == -1:
            # recurse on others packages / modules if this is a package
            for fpath in astroid.modutils.get_module_files(
                os.path.dirname(ast.file), black_list
            ):
                ast = func_wrapper(astroid_manager.ast_from_file, fpath, verbose)
                if ast is None or ast.name == base_name:
                    continue
                project.add_module(ast)
    return project
