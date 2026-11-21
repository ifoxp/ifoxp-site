"""Object names are the contract with the world bundle (see the plan's role
table), so a name must land exactly: Blender silently appends .001 on a clash."""


def name(obj, role):
    obj.name = role
    assert obj.name == role, f"name clash: wanted {role}, got {obj.name}"
    return obj
