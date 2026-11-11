#!/usr/bin/env python3
"""Marks Entry Tool — 270 item #129.

Enter marks per student per subject; totals, percentage and grade.
The grade scale is NOT a law — it is a user-editable set of
thresholds (defaults: A>=90, B>=80, C>=70, D>=60, E>=50, F<50),
shown on every result and labelled as the user's own scale.
Class summary: class average %, topper (highest %), lowest %,
student count. No invented data — every number comes from the
marks the user entered.
"""
MAX_STUDENTS = 200
MAX_SUBJECTS = 30
MAX_NAME = 100
DEFAULT_THRESHOLDS = {"A": 90.0, "B": 80.0, "C": 70.0, "D": 60.0, "E": 50.0}


def _num(value, field, minimum=None, maximum=None):
    try:
        n = float(value)
    except (TypeError, ValueError):
        raise ValueError("%s must be a number" % field)
    if n != n or n in (float("inf"), float("-inf")):
        raise ValueError("%s must be a finite number" % field)
    if minimum is not None and n < minimum:
        raise ValueError("%s must be >= %s" % (field, minimum))
    if maximum is not None and n > maximum:
        raise ValueError("%s must be <= %s" % (field, maximum))
    return n


def _parse_thresholds(raw):
    if raw is None:
        return dict(DEFAULT_THRESHOLDS)
    if not isinstance(raw, dict):
        raise ValueError("thresholds must be an object")
    out = {}
    for grade in ("A", "B", "C", "D", "E"):
        v = raw.get(grade, DEFAULT_THRESHOLDS[grade])
        out[grade] = _num(v, "thresholds.%s" % grade,
                          minimum=0, maximum=100)
    if not (out["A"] >= out["B"] >= out["C"] >= out["D"] >= out["E"]):
        raise ValueError("thresholds must descend A >= B >= C >= D >= E")
    return out


def grade_for(pct, thresholds):
    for grade in ("A", "B", "C", "D", "E"):
        if pct >= thresholds[grade]:
            return grade
    return "F"


def parse_inputs(payload):
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")
    students = payload.get("students")
    if not isinstance(students, list) or not students:
        raise ValueError("students must be a non-empty list")
    if len(students) > MAX_STUDENTS:
        raise ValueError("at most %d students per summary" % MAX_STUDENTS)
    thresholds = _parse_thresholds(payload.get("thresholds"))
    parsed = []
    for i, s in enumerate(students):
        if not isinstance(s, dict):
            raise ValueError("students[%d] must be an object" % i)
        name = str(s.get("name", "")).strip()
        if not name:
            raise ValueError("students[%d].name is required" % i)
        if len(name) > MAX_NAME:
            raise ValueError("students[%d].name is too long" % i)
        subjects = s.get("subjects")
        if not isinstance(subjects, list) or not subjects:
            raise ValueError("students[%d].subjects must be a non-empty list" % i)
        if len(subjects) > MAX_SUBJECTS:
            raise ValueError("students[%d] has too many subjects" % i)
        subs = []
        for j, sub in enumerate(subjects):
            if not isinstance(sub, dict):
                raise ValueError("students[%d].subjects[%d] must be an object"
                                 % (i, j))
            sname = str(sub.get("name", "")).strip() or "Subject %d" % (j + 1)
            mx = _num(sub.get("max"), "students[%d].subjects[%d].max" % (i, j),
                      minimum=0.01)
            ob = _num(sub.get("obtained"),
                      "students[%d].subjects[%d].obtained" % (i, j),
                      minimum=0)
            if ob > mx:
                raise ValueError("students[%d].subjects[%d].obtained exceeds max"
                                 % (i, j))
            subs.append({"name": sname, "obtained": ob, "max": mx})
        parsed.append({"name": name, "subjects": subs})
    return {"students": parsed, "thresholds": thresholds}


def build(inp):
    thresholds = inp["thresholds"]
    results = []
    for s in inp["students"]:
        total_ob = sum(x["obtained"] for x in s["subjects"])
        total_mx = sum(x["max"] for x in s["subjects"])
        pct = round(total_ob / total_mx * 100, 2) if total_mx else 0.0
        results.append({
            "name": s["name"],
            "subjects": s["subjects"],
            "total_obtained": total_ob,
            "total_max": total_mx,
            "percentage": pct,
            "grade": grade_for(pct, thresholds),
        })
    pcts = [r["percentage"] for r in results]
    avg = round(sum(pcts) / len(pcts), 2)
    topper = max(results, key=lambda r: r["percentage"])
    lowest = min(results, key=lambda r: r["percentage"])
    scale = "A>=%g, B>=%g, C>=%g, D>=%g, E>=%g, F<%g" % (
        thresholds["A"], thresholds["B"], thresholds["C"],
        thresholds["D"], thresholds["E"], thresholds["E"])
    return {
        "title": "Marks summary — %d student(s), class avg %s%%, topper %s"
                 % (len(results), avg, topper["name"]),
        "inputs": {"student_count": len(results), "thresholds": thresholds,
                   "grade_scale": scale},
        "grade_scale": scale,
        "students": results,
        "class_summary": {
            "student_count": len(results),
            "average_percentage": avg,
            "topper": topper["name"],
            "topper_percentage": topper["percentage"],
            "lowest": lowest["name"],
            "lowest_percentage": lowest["percentage"],
        },
        "breakdown": [
            "%s: %s/%s = %s%%, grade %s"
            % (r["name"], _fmt(r["total_obtained"]), _fmt(r["total_max"]),
               r["percentage"], r["grade"])
            for r in sorted(results, key=lambda x: -x["percentage"])
        ],
        "footnotes": [
            "Grade scale used (your own, editable): %s." % scale,
            "This scale is a common school convention, not a law — "
            "change the thresholds to match your school/board.",
            "Percentage = total obtained / total maximum x 100.",
            "All marks are the ones you entered; nothing is invented.",
        ],
    }


def _fmt(n):
    return ("%g" % n)


def export_text(result, fmt):
    lines = []
    if fmt == "md":
        lines.append("# " + result["title"])
        lines.append("")
        lines.append("**Grade scale:** %s" % result["grade_scale"])
        lines.append("**Class average:** %s%%"
                     % result["class_summary"]["average_percentage"])
        lines.append("**Topper:** %s (%s%%)"
                     % (result["class_summary"]["topper"],
                        result["class_summary"]["topper_percentage"]))
        lines.append("")
        lines.append("## Students")
        for b in result["breakdown"]:
            lines.append("- " + b)
        lines.append("")
        lines.append("## Notes")
        for f in result["footnotes"]:
            lines.append("- " + f)
    else:
        lines.append(result["title"])
        lines.append("Grade scale: %s" % result["grade_scale"])
        lines.append("Class average: %s%%"
                     % result["class_summary"]["average_percentage"])
        lines.append("Topper: %s (%s%%)"
                     % (result["class_summary"]["topper"],
                        result["class_summary"]["topper_percentage"]))
        lines.append("")
        for b in result["breakdown"]:
            lines.append("- " + b)
        lines.append("")
        for f in result["footnotes"]:
            lines.append("- " + f)
    return "\n".join(lines) + "\n"
