"""SQL Safety Validator enforcing read-only SELECT execution."""

import re
from typing import List, Tuple
try:
    import sqlglot
    from sqlglot import exp
    HAS_SQLGLOT = True
except ImportError:
    HAS_SQLGLOT = False


class QueryValidationError(Exception):
    """Raised when a query fails read-only safety validation."""
    pass


class SQLSafetyValidator:
    """Validates that SQL queries are strictly read-only SELECT statements."""

    FORBIDDEN_KEYWORDS = [
        r"\bDROP\b", r"\bDELETE\b", r"\bUPDATE\b", r"\bINSERT\b",
        r"\bALTER\b", r"\bTRUNCATE\b", r"\bCREATE\b", r"\bREPLACE\b",
        r"\bGRANT\b", r"\bREVOKE\b", r"\bEXEC\b", r"\bEXECUTE\b",
        r"\bCALL\b", r"\bMERGE\b"
    ]

    @classmethod
    def validate(cls, query: str) -> bool:
        """
        Validate that the query contains only SELECT operations.

        Raises:
            QueryValidationError: If any mutating SQL statement is detected.
        Returns:
            True if valid.
        """
        cleaned_query = query.strip()
        if not cleaned_query:
            raise QueryValidationError("Empty query provided.")

        # Regex pre-check for forbidden mutating keywords
        for pattern in cls.FORBIDDEN_KEYWORDS:
            if re.search(pattern, cleaned_query, re.IGNORECASE):
                raise QueryValidationError(
                    f"Forbidden operation detected matching pattern: '{pattern}' in query."
                )

        # AST analysis using sqlglot if available
        if HAS_SQLGLOT:
            try:
                parsed_statements = sqlglot.parse(cleaned_query)
                for stmt in parsed_statements:
                    if stmt is None:
                        continue
                    # Check statement type
                    if isinstance(stmt, (exp.Insert, exp.Delete, exp.Update, exp.Drop, exp.Create, exp.Alter)):
                        raise QueryValidationError(
                            f"AST validation failed: Forbidden statement type '{stmt.__class__.__name__}'."
                        )
                    
                    # Inspect for nested mutations
                    for node in stmt.walk():
                        if isinstance(node, (exp.Insert, exp.Delete, exp.Update, exp.Drop, exp.Create, exp.Alter)):
                            raise QueryValidationError(
                                f"AST validation failed: Nested mutation node '{node.__class__.__name__}' found."
                            )
            except sqlglot.errors.ParseError as e:
                # If sqlglot parsing fails, rely on strict keyword regex validation
                pass

        # Remove SQL comments to inspect first statement keyword
        uncommented = re.sub(r"--.*$", "", cleaned_query, flags=re.MULTILINE)
        uncommented = re.sub(r"/\*.*?\*/", "", uncommented, flags=re.DOTALL).strip()

        first_word = uncommented.lstrip().split()[0].upper() if uncommented.lstrip() else ""
        if first_word not in ("SELECT", "WITH", "EXPLAIN", "DESCRIBE", "SHOW"):
            raise QueryValidationError(
                f"Query must begin with SELECT, WITH, or DESCRIBE clause, got '{first_word}'."
            )

        return True
