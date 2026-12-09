"""Immutable domain values. No UI, filesystem, or dataframe dependency."""
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum


class FileRole(str, Enum):
    FILE1 = "file1"
    FILE2 = "file2"


class Category(str, Enum):
    MATCHED = "matched"
    AMOUNT_MISMATCH = "amount_mismatch"
    ONLY_FILE1 = "only_file1"
    ONLY_FILE2 = "only_file2"


CATEGORY_LABELS = {
    Category.MATCHED: "金额一致",
    Category.AMOUNT_MISMATCH: "金额不同",
    Category.ONLY_FILE1: "仅文件一",
    Category.ONLY_FILE2: "仅文件二",
}


@dataclass(frozen=True, slots=True)
class Source:
    role: FileRole
    filename: str
    size_bytes: int
    content_sha256: str


@dataclass(frozen=True, slots=True)
class RawRow:
    record_number: int
    cells: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ParsedCsv:
    source: Source
    headers: tuple[str, ...]
    rows: tuple[RawRow, ...]


@dataclass(frozen=True, slots=True)
class Selection:
    id_field: str
    amount_field: str


@dataclass(frozen=True, slots=True)
class ErrorIssue:
    code: str
    message: str
    role: FileRole | None = None
    filename: str | None = None
    record_numbers: tuple[int, ...] = ()
    field: str | None = None
    physical_line: int | None = None

    def __str__(self) -> str:
        location = []
        if self.role is not None:
            location.append("文件一" if self.role == FileRole.FILE1 else "文件二")
        if self.filename is not None:
            location.append(self.filename)
        if self.record_numbers:
            location.append("数据记录 " + ", ".join(map(str, self.record_numbers)))
        if self.field is not None:
            location.append("字段 " + self.field)
        if self.physical_line is not None:
            location.append(f"物理行 {self.physical_line}")
        prefix = " / ".join(location)
        return f"[{self.code}] {prefix + '：' if prefix else ''}{self.message}"


class InputValidationError(Exception):
    def __init__(self, issue: ErrorIssue):
        self.issue = issue
        super().__init__(str(issue))


class ExportError(Exception):
    def __init__(self, issue: ErrorIssue):
        self.issue = issue
        super().__init__(str(issue))


@dataclass(frozen=True, slots=True)
class ValidatedRecord:
    record_number: int
    key: str
    amount_raw: str
    amount_value: Decimal


@dataclass(frozen=True, slots=True)
class ValidatedFile:
    source: Source
    selection: Selection
    records: tuple[ValidatedRecord, ...]


@dataclass(frozen=True, slots=True)
class ResultRow:
    key: str
    category: Category
    file1_record: ValidatedRecord | None
    file2_record: ValidatedRecord | None


@dataclass(frozen=True, slots=True)
class Summary:
    matched: int
    amount_mismatch: int
    only_file1: int
    only_file2: int

    def __post_init__(self):
        if any(value < 0 for value in (
            self.matched, self.amount_mismatch, self.only_file1, self.only_file2
        )):
            raise ValueError("分类数量不得为负数")

    @property
    def total(self) -> int:
        return self.matched + self.amount_mismatch + self.only_file1 + self.only_file2


@dataclass(frozen=True, slots=True)
class ReconciliationResult:
    file1: ValidatedFile
    file2: ValidatedFile
    rows: tuple[ResultRow, ...]
    summary: Summary


# role, name, content digest, identity field, amount field for each side.
InputSignature = tuple[tuple[str, str, str, str, str], tuple[str, str, str, str, str]]


@dataclass(frozen=True, slots=True)
class AppState:
    parsed1: ParsedCsv | None = None
    parsed2: ParsedCsv | None = None
    selection1: Selection | None = None
    selection2: Selection | None = None
    current_signature: InputSignature | None = None
    result: ReconciliationResult | None = None
    result_signature: InputSignature | None = None
    export_bytes: bytes | None = None
    export_signature: InputSignature | None = None
    input_issue: ErrorIssue | None = None
    export_issue: ErrorIssue | None = None
