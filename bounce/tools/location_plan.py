def resolve_beat(beat, locations):
    if "location" not in beat:
        return beat
    beat = dict(beat)
    room = locations[beat["location"]]
    if "set" in beat and beat["set"] != room["set"]:
        raise ValueError(f"Conflicting set for location {beat['location']}")
    beat["set"] = room["set"]
    beat["_location_solids"] = room.get("solids", {})
    if "look" in room:
        beat.setdefault("look", room["look"])
    beat["props"] = [*room.get("props", []), *beat.get("props", [])]
    beat["place"] = {role: room["marks"][pos] if isinstance(pos, str) else pos
                     for role, pos in beat.get("place", {}).items()}
    return beat
