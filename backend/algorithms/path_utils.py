def get_full_path(node: object) -> str:
    """Build a virtual path by following parent links from a node to its root.

    The traversal takes O(H) time and O(H) temporary space, where H is the
    number of nodes from ``node`` to the root.
    """
    if node is None:
        raise ValueError("node must not be None")

    names: list[str] = []
    visited: set[int] = set()
    current: object | None = node

    while current is not None:
        current_id = id(current)
        if current_id in visited:
            raise ValueError("cycle detected in parent references")
        visited.add(current_id)

        try:
            name = getattr(current, "name")
            parent = getattr(current, "parent")
        except AttributeError as exc:
            raise TypeError(
                "each node in the parent chain must provide "
                "'name' and 'parent' attributes"
            ) from exc

        if not isinstance(name, str):
            raise TypeError("node name must be a string")
        if not name:
            raise ValueError("node name must not be empty")

        names.append(name)
        current = parent

    if len(names) == 1 and names[0] == "C:":
        return "C:/"

    return "/".join(reversed(names))