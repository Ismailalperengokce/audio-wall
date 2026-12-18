def _decode_name(raw, fallback: str) -> str:
    if isinstance(raw, bytes):
        text = raw.decode("utf-8", errors="ignore").strip()
    elif isinstance(raw, str):
        text = raw.strip()
    else:
        text = ""
    return text or fallback


def list_monitors() -> list[dict]:
    import glfw

    if not glfw.init():
        return []
    try:
        primary = glfw.get_primary_monitor()
        p_name = _decode_name(glfw.get_monitor_name(primary), "") if primary else ""
        p_pos = glfw.get_monitor_pos(primary) if primary else None

        result: list[dict] = []
        for idx, mon in enumerate(glfw.get_monitors() or []):
            name = _decode_name(glfw.get_monitor_name(mon), f"Monitör {idx + 1}")
            mx, my = glfw.get_monitor_pos(mon)
            vid = glfw.get_video_mode(mon)
            width = int(vid.size.width) if vid else 0
            height = int(vid.size.height) if vid else 0
            is_primary = p_pos is not None and (mx, my) == p_pos and name == p_name
            result.append(
                {
                    "index": idx,
                    "name": name,
                    "width": width,
                    "height": height,
                    "x": int(mx),
                    "y": int(my),
                    "primary": bool(is_primary),
                }
            )
        return result
    finally:
        glfw.terminate()
