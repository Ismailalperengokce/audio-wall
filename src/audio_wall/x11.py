import glfw


def apply_x11_window_mode(window, mode: str) -> None:
    if mode == "window":
        return
    if not hasattr(glfw, "get_x11_window"):
        print("Uyarı: GLFW bu oturumda X11 pencere kimliğini sağlamıyor.")
        return

    xid = glfw.get_x11_window(window)
    if not xid:
        return

    from Xlib import X, Xatom, display
    from Xlib.ext import shape

    d = display.Display()
    try:
        win = d.create_resource_object("window", xid)
        wm_state = d.intern_atom("_NET_WM_STATE")
        wm_type = d.intern_atom("_NET_WM_WINDOW_TYPE")

        if mode == "desktop":
            win.change_property(wm_type, Xatom.ATOM, 32, [d.intern_atom("_NET_WM_WINDOW_TYPE_DESKTOP")])
            states = [
                d.intern_atom("_NET_WM_STATE_BELOW"),
                d.intern_atom("_NET_WM_STATE_STICKY"),
                d.intern_atom("_NET_WM_STATE_SKIP_TASKBAR"),
                d.intern_atom("_NET_WM_STATE_SKIP_PAGER"),
            ]
        else:
            states = [
                d.intern_atom("_NET_WM_STATE_ABOVE"),
                d.intern_atom("_NET_WM_STATE_STICKY"),
                d.intern_atom("_NET_WM_STATE_SKIP_TASKBAR"),
                d.intern_atom("_NET_WM_STATE_SKIP_PAGER"),
            ]
        win.change_property(wm_state, Xatom.ATOM, 32, states)

        if d.has_extension("SHAPE"):
            win.shape_rectangles(shape.SO.Set, shape.SK.Input, X.Unsorted, 0, 0, [])
        else:
            print("Uyarı: X11 SHAPE uzantısı yok; fare tıklamaları alta geçmeyebilir.")

        d.sync()
    finally:
        d.close()


def sync_x11_geometry(window, mode: str, x: int, y: int, width: int, height: int) -> None:
    if not hasattr(glfw, "get_x11_window"):
        return
    xid = glfw.get_x11_window(window)
    if not xid:
        return
    from Xlib import X, display

    d = display.Display()
    try:
        win = d.create_resource_object("window", xid)
        kwargs = {"x": x, "y": y, "width": width, "height": height}
        if mode == "desktop":
            kwargs["stack_mode"] = X.Below
        win.configure(**kwargs)
        d.sync()
    finally:
        d.close()
