"""The one place rule (geometry.md § 7): which place a built group is, read from what the geometry's
check observed of it, by the vocabulary of places it is handed as its `places` document — each
place's dimension in each geometry, and, for a face, how many bodies it touches and on which side.
The geometry stage's check runs with it and writes each group's place into `groups.json`; femkit
reads the place from there (`geometry/steps.py`, `places_of`) and never applies the rule again.

Standard library only: it lies beside the geometry's check in a job (framework.md § 1).
"""


def place(frame: int, dimension: int, pieces: list[dict], faces: list[dict], places: dict) -> str | None:
    """The place of a group of ``dimension`` in a geometry of ``frame``'s dimension whose pieces are
    ``pieces``, each face's bodies as ``faces`` holds them; None where its pieces are not all of one
    place, or no place of the vocabulary is of its dimension there."""
    candidates = {name: p for name, p in places.items() if p["dimension"].get(str(frame)) == dimension}
    if len(candidates) <= 1:
        return next(iter(candidates), None)
    by_tag = {f["tag"]: f for f in faces}
    found = set()
    for piece in pieces:
        face = by_tag.get(piece["tag"])
        if face is None:
            return None
        side = "inside" if face["embedded_in"] else "outside"
        touches = len(face["bodies"]) if face["bodies"] else len(face["embedded_in"])
        matching = [n for n, p in candidates.items()
                    if p.get("bodies") == touches and p.get("side") in (None, side)]
        if len(matching) != 1:
            return None
        found.add(matching[0])
    return found.pop() if len(found) == 1 else None
