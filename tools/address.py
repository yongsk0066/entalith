"""Independent host decoder for a selected relative-address request."""
from __future__ import annotations

import re

from goals import ADDRESS, DataGoal, _bits, fields, number


def _stamp(value, width, key):
    if (type(value) is not str or len(value) != width
            or not re.fullmatch(r"[0-9a-f]+", value)):
        raise ValueError(f"{key} requires {width} lowercase hex digits")
    return int("1" + value, 16)


def _rows(values, key, high, exact=True):
    if type(values) is not list or (len(values) != high if exact else len(values) > high):
        raise ValueError(f"invalid {key} size")
    return values


def _point(pair):
    x, y = _rows(pair, "point", 2)
    return dict(x=number(x, "x", -65535, 65535), y=number(y, "y", -65535, 65535))


def _row(row):
    tag, u, v, dx, dy, weight, fx, fy = _rows(row, "occurrence", 8)
    return dict(tag=number(tag, "tag", high=26), start=number(u, "start", high=24),
                finish=number(v, "finish", high=24), jump=_point([dx, dy]),
                weight=number(weight, "weight", high=65535), dual=_point([fx, fy]))


def _arc(row):
    u, k, a, b, p = _rows(row, "arc", 5)
    return dict(source=number(u, "source", high=24), slot=number(k, "slot", high=53),
                left=number(a, "left", high=2), right=number(b, "right", high=2),
                price=number(p, "price", high=64))


def _axis(obj):
    fields(obj, {"groups", "arcs", "mask"}, "axis")
    return dict(groups=[number(g, "group", high=2) for g in _rows(obj["groups"], "groups", 25)],
                arcs=[_arc(a) for a in _rows(obj["arcs"], "arcs", 54, exact=False)],
                mask=_bits(obj["mask"], "mask", 25))


class AddressGoal(DataGoal):
    __slots__ = ()

    def _model(self) -> dict:
        obj = self.description
        fields(obj, {"format", "revision", "build", "run", "anchor", "excess", "positions", "rows",
                     "x", "y", "both", "erasures", "vertex", "fixed"}, "address")
        if obj["format"] != ADDRESS or type(obj["fixed"]) is not bool:
            raise ValueError(f"expected {ADDRESS} and a boolean fixed status")
        request = dict(
            revision=_stamp(obj["revision"], 40, "revision"), build=_stamp(obj["build"], 64, "build"),
            run=number(obj["run"], "run", high=2), anchor=number(obj["anchor"], "anchor", high=24),
            excess=number(obj["excess"], "excess", high=63),
            positions=[_point(p) for p in _rows(obj["positions"], "positions", 25)],
            rows=[_row(row) for row in _rows(obj["rows"], "rows", 27)],
            x=_axis(obj["x"]), y=_axis(obj["y"]), both=_bits(obj["both"], "both", 25),
            erasures=[number(i, "cell", high=840) for i in
                      _rows(obj["erasures"], "erasures", 100, exact=False)])
        return dict(request=request, query=dict(vertex=number(obj["vertex"], "vertex", high=24),
                                                fixed=obj["fixed"]))
