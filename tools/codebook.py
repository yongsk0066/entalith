"""Independent question for byte maps, short codewords and masked observations."""
from __future__ import annotations

import re

from goals import CODEBOOK, DataGoal, fields, number


def _word(s, width, name):
    if (type(s) is not str or len(s) != 2 * width or not re.fullmatch("[0-9a-f]+", s)):
        raise ValueError(f"{name} requires exactly {width} bytes in lowercase hex")
    return int.from_bytes(bytes.fromhex(s), "little")


def _chunks(parts, stride, name):
    if type(parts) is not list or len(parts) != 16:
        raise ValueError(f"{name} requires 16 consecutive chunks")
    return [_word(part, 16 * stride, f"{name}[{i}]") for i, part in enumerate(parts)]


class CodebookGoal(DataGoal):
    __slots__ = ()

    def _model(self) -> dict:
        obj = self.description
        fields(obj, {"format", "epoch", "width", "mapping", "codes", "records",
                     "mask", "retained", "project", "answer"}, "codebook")
        if obj["format"] != CODEBOOK:
            raise ValueError(f"expected goal format {CODEBOOK}")
        epoch = number(obj["epoch"], "epoch")
        width = number(obj["width"], "width", 1, 7)
        table = dict(epoch=epoch, width=width, mapping=_chunks(obj["mapping"], 1, "mapping"),
                     codes=_chunks(obj["codes"], width, "codes"),
                     records=_chunks(obj["records"], width + 1, "records"))
        mask = _word(obj["mask"], width, "mask")
        retained = _word(obj["retained"], width, "retained")
        if mask & retained != retained:
            raise ValueError("retained bits outside mask")
        project = number(obj["project"], "project", high=255)
        answer = None if obj["answer"] == "conflict" else number(obj["answer"], "answer", high=255)
        return dict(table=table, query=dict(mask=mask, retained=retained, project=project, answer=answer))
