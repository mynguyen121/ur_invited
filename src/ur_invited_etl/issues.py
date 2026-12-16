"""Collection of data-quality findings produced by transform and validate."""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import asdict, dataclass

ERROR = "error"
WARNING = "warning"


@dataclass(frozen=True)
class Issue:
    severity: str
    table: str
    check: str
    message: str
    row: int | None = None  # 0-based data-row position in the source file
    column: str | None = None


class IssueLog:
    def __init__(self) -> None:
        self.issues: list[Issue] = []

    def add(
        self, severity: str, table: str, check: str, message: str, row: int | None = None, column: str | None = None
    ) -> None:
        self.issues.append(Issue(severity, table, check, message, row, column))

    def error(self, table: str, check: str, message: str, row: int | None = None, column: str | None = None) -> None:
        self.add(ERROR, table, check, message, row, column)

    def warn(self, table: str, check: str, message: str, row: int | None = None, column: str | None = None) -> None:
        self.add(WARNING, table, check, message, row, column)

    def extend(self, other: IssueLog) -> None:
        self.issues.extend(other.issues)

    @property
    def errors(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == ERROR]

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == WARNING]

    def has_errors(self) -> bool:
        return any(i.severity == ERROR for i in self.issues)

    def failed_cells(self, check: str) -> set[tuple[str, int, str | None]]:
        return {(i.table, i.row, i.column) for i in self.issues if i.check == check and i.row is not None}

    def grouped(self, examples: int = 3) -> list[dict]:
        groups: dict[tuple[str, str, str], list[Issue]] = defaultdict(list)
        for i in self.issues:
            groups[(i.severity, i.table, i.check)].append(i)
        out = []
        for (sev, table, check), items in sorted(groups.items(), key=lambda kv: (kv[0][0] != ERROR, kv[0])):
            out.append(
                {
                    "severity": sev,
                    "table": table,
                    "check": check,
                    "count": len(items),
                    "examples": [i.message for i in items[:examples]],
                }
            )
        return out

    def to_json(self) -> str:
        return json.dumps([asdict(i) for i in self.issues], indent=2)
