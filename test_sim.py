#!/usr/bin/env python3
"""Sim tests for marks-entry-tool (no server, no LLM).

Run: python3 test_sim.py
"""
import sys

import marks_engine

PASSED = 0
FAILED = []


def check(name, cond, extra=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append("%s %s" % (name, extra))


def sample():
    return {"students": [
        {"name": "Asha", "subjects": [
            {"name": "Maths", "obtained": 85, "max": 100},
            {"name": "English", "obtained": 70, "max": 100}]},
        {"name": "Rohan", "subjects": [
            {"name": "Maths", "obtained": 95, "max": 100},
            {"name": "English", "obtained": 92, "max": 100}]},
    ], "thresholds": {"A": 90, "B": 80, "C": 70, "D": 60, "E": 50}}


def main():
    r = marks_engine.build(marks_engine.parse_inputs(sample()))
    asha = [s for s in r["students"] if s["name"] == "Asha"][0]
    rohan = [s for s in r["students"] if s["name"] == "Rohan"][0]
    check("Asha total 155/200", asha["total_obtained"] == 155
          and asha["total_max"] == 200, str(asha))
    check("Asha pct 77.5", asha["percentage"] == 77.5, str(asha))
    check("Asha grade C", asha["grade"] == "C", asha["grade"])
    check("Rohan pct 93.5", rohan["percentage"] == 93.5)
    check("Rohan grade A", rohan["grade"] == "A")
    check("class avg 85.5", r["class_summary"]["average_percentage"] == 85.5,
          str(r["class_summary"]))
    check("topper Rohan", r["class_summary"]["topper"] == "Rohan")
    check("lowest Asha", r["class_summary"]["lowest"] == "Asha")
    # grade boundaries: exactly 90 -> A, 89.99 -> B
    check("boundary 90 = A", marks_engine.grade_for(
        90, {"A": 90, "B": 80, "C": 70, "D": 60, "E": 50}) == "A")
    check("boundary 89.99 = B", marks_engine.grade_for(
        89.99, {"A": 90, "B": 80, "C": 70, "D": 60, "E": 50}) == "B")
    check("boundary 49.99 = F", marks_engine.grade_for(
        49.99, {"A": 90, "B": 80, "C": 70, "D": 60, "E": 50}) == "F")
    # custom thresholds change grades
    p = sample()
    p["thresholds"] = {"A": 95, "B": 85, "C": 75, "D": 65, "E": 55}
    r = marks_engine.build(marks_engine.parse_inputs(p))
    rohan = [s for s in r["students"] if s["name"] == "Rohan"][0]
    check("custom thresholds: Rohan 93.5 -> B", rohan["grade"] == "B",
          rohan["grade"])
    # default thresholds when omitted
    p = {"students": sample()["students"]}
    r = marks_engine.build(marks_engine.parse_inputs(p))
    check("default thresholds used", r["inputs"]["thresholds"]["A"] == 90.0)
    # validation
    for bad, why in [
            ({"students": []}, "empty students"),
            ({"students": [{"name": "A", "subjects": []}]}, "no subjects"),
            ({"students": [{"name": "A", "subjects": [
                {"name": "M", "obtained": 110, "max": 100}]}]},
             "obtained > max"),
            ({"students": [{"name": "A", "subjects": [
                {"name": "M", "obtained": -5, "max": 100}]}]},
             "negative marks"),
            ({"students": [{"name": "A", "subjects": [
                {"name": "M", "obtained": 50, "max": 0}]}]},
             "max 0"),
            ({"students": [{"name": "", "subjects": [
                {"name": "M", "obtained": 50, "max": 100}]}]},
             "empty name"),
            ({"students": sample()["students"],
              "thresholds": {"A": 80, "B": 90, "C": 70, "D": 60, "E": 50}},
             "thresholds not descending"),
            ("not a dict", "non-dict payload"),
    ]:
        try:
            marks_engine.parse_inputs(bad)
            check("reject: " + why, False, "no ValueError")
        except ValueError:
            check("reject: " + why, True)
    # export renders
    r = marks_engine.build(marks_engine.parse_inputs(sample()))
    md = marks_engine.export_text(r, "md")
    check("export md has topper", "Rohan" in md and "93.5" in md, md[:200])
    txt = marks_engine.export_text(r, "txt")
    check("export txt has scale", "A>=90" in txt)
    print("%d passed, %d failed" % (PASSED, len(FAILED)))
    for f in FAILED:
        print("FAIL:", f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
