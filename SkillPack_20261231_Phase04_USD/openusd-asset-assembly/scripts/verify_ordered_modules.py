"""Supplemental regression for the Phase03 Houdini module-placement acceptance.
A solved multiset is not a reviewed ordered placement. Original synthetic data.
"""
def place(approved):
    result = {}
    cursor = 0
    for ident, kind, length in approved:
        assert ident not in result and length > 0
        result[ident] = (kind, cursor, cursor + length)
        cursor += length
    return cursor, result

approved = [("door-1","Door",100),("wall-1","Wall",300),("wall-2","Wall",400)]
length, positions = place(approved)
assert length == 800
assert positions["door-1"] == ("Door",0,100)
assert positions["wall-1"] == ("Wall",100,400)
assert positions["wall-2"] == ("Wall",400,800)
_, changed = place([approved[1],approved[2],approved[0]])
assert changed["door-1"] == ("Door",700,800)
assert changed != positions
print("PASS ordered instance IDs and opening positions: rejects width-only acceptance")
