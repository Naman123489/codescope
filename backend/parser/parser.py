"""
parser.py

Tree-sitter based parser for Python source files.
Extracts functions, classes, imports, decorators, docstrings, and base classes.
"""

from __future__ import annotations

from pathlib import Path
import tree_sitter_language_pack as tslp
from tree_sitter import Parser as TSParser, Node

from backend.models.function_node import FunctionNode
from backend.models.class_node import ClassNode
from backend.models.import_node import ImportNode
from backend.models.parse_result import ParseResult


class Parser:
    """
    Parses Python source files using tree-sitter to extract code structures.
    """

    __slots__ = ("_parser",)

    def __init__(self) -> None:
        self._parser = TSParser(tslp.get_language("python"))

    def parse_file(self, file_path: Path, sha256: str) -> ParseResult:
        """
        Parse a Python source file and extract nodes.
        """
        file_path = Path(file_path)
        with file_path.open("r", encoding="utf-8", errors="ignore") as f:
            code = f.read()

        tree = self._parser.parse(code.encode("utf-8"))
        root_node = tree.root_node

        functions: list[FunctionNode] = []
        classes: list[ClassNode] = []
        imports: list[ImportNode] = []

        self._traverse(root_node, functions, classes, imports, is_inside_class=False)

        return ParseResult(
            file_path=file_path.resolve(),
            language="python",
            functions=functions,
            classes=classes,
            imports=imports,
            sha256=sha256,
        )

    def _traverse(
        self,
        node: Node,
        functions: list[FunctionNode],
        classes: list[ClassNode],
        imports: list[ImportNode],
        is_inside_class: bool,
    ) -> None:
        """
        Recursively traverse the tree-sitter nodes.
        """
        node_type = node.type

        if node_type == "import_statement":
            names = []
            for child in node.children:
                if child.type == "dotted_name":
                    names.append(child.text.decode("utf-8").strip())
                elif child.type == "aliased_import":
                    # e.g., import pandas as pd -> first child is dotted_name
                    dotted_child = child.child_by_field_name("name") or child.children[0]
                    names.append(dotted_child.text.decode("utf-8").strip())
            
            # Fallback if parsing children didn't work
            if not names:
                name_str = node.text.decode("utf-8").strip()
                if name_str.startswith("import "):
                    name_str = name_str[7:].strip()
                names = [name_str]

            for name in names:
                imports.append(
                    ImportNode(
                        name=name,
                        source=node.text.decode("utf-8").strip(),
                        line_number=node.start_point.row + 1,
                    )
                )
        elif node_type == "import_from_statement":
            module_name = ""
            module_node = node.child_by_field_name("module_name")
            if module_node:
                module_name = module_node.text.decode("utf-8")
            else:
                module_name = node.text.decode("utf-8").strip()
            
            imports.append(
                ImportNode(
                    name=module_name,
                    source=node.text.decode("utf-8").strip(),
                    line_number=node.start_point.row + 1,
                )
            )
        elif node_type == "class_definition":
            name_node = node.child_by_field_name("name")
            name = name_node.text.decode("utf-8") if name_node else "UnknownClass"
            decorators = self._get_decorators(node)
            docstring = self._get_docstring(node)
            bases = self._get_base_classes(node)

            classes.append(
                ClassNode(
                    name=name,
                    docstring=docstring,
                    decorators=decorators,
                    base_classes=bases,
                    start_line=node.start_point.row + 1,
                    end_line=node.end_point.row + 1,
                    source_code=node.text.decode("utf-8"),
                )
            )
            # Traverse class body
            body_node = node.child_by_field_name("body")
            if body_node:
                self._traverse(
                    body_node, functions, classes, imports, is_inside_class=True
                )
            return  # Prevent double traversing of children

        elif node_type == "function_definition":
            name_node = node.child_by_field_name("name")
            name = name_node.text.decode("utf-8") if name_node else "UnknownFunction"
            decorators = self._get_decorators(node)
            docstring = self._get_docstring(node)

            functions.append(
                FunctionNode(
                    name=name,
                    docstring=docstring,
                    decorators=decorators,
                    start_line=node.start_point.row + 1,
                    end_line=node.end_point.row + 1,
                    source_code=node.text.decode("utf-8"),
                    is_method=is_inside_class,
                )
            )

        for child in node.children:
            self._traverse(child, functions, classes, imports, is_inside_class)

    def _get_decorators(self, node: Node) -> list[str]:
        """Extract decorator names for a class or function definition."""
        decorators = []
        if node.parent and node.parent.type == "decorated_definition":
            for child in node.parent.children:
                if child.type == "decorator":
                    dec_text = child.text.decode("utf-8").strip()
                    if dec_text.startswith("@"):
                        dec_text = dec_text[1:]
                    decorators.append(dec_text)
        return decorators

    def _get_docstring(self, node: Node) -> str | None:
        """Extract docstring for a class or function definition."""
        body_node = node.child_by_field_name("body")
        if not body_node:
            return None
        for child in body_node.children:
            if child.type == "string":
                doc_text = child.text.decode("utf-8").strip()
                if doc_text.startswith('"""') and doc_text.endswith('"""'):
                    return doc_text[3:-3].strip()
                elif doc_text.startswith("'''") and doc_text.endswith("'''"):
                    return doc_text[3:-3].strip()
                elif doc_text.startswith('"') and doc_text.endswith('"'):
                    return doc_text[1:-1].strip()
                elif doc_text.startswith("'") and doc_text.endswith("'"):
                    return doc_text[1:-1].strip()
                return doc_text
            elif child.type == "comment":
                continue
            else:
                break
        return None

    def _get_base_classes(self, class_node: Node) -> list[str]:
        """Extract base classes for a class definition."""
        superclasses = []
        for child in class_node.children:
            if child.type == "argument_list":
                for arg in child.children:
                    if arg.type in ("identifier", "attribute"):
                        superclasses.append(arg.text.decode("utf-8"))
        return superclasses
