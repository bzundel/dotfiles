import os
import subprocess
import shlex
from collections.abc import Callable
from pathlib import Path

import libqtile.resources
from libqtile import bar, layout, qtile, widget, hook
from libqtile.config import Click, Drag, Group, Key, Match, Output, Screen, ScratchPad, DropDown
from libqtile.lazy import lazy

from xcffib.xproto import xprotoExtension

if not hasattr(xprotoExtension, "UnmapWindowUnchecked"):
    xprotoExtension.UnmapWindowUnchecked = xprotoExtension.UnmapWindow

mod = "mod1"
terminal = "alacritty"

@hook.subscribe.startup_once
def autostart():
    subprocess.Popen(["sxhkd"])
    subprocess.Popen(["protonmail-bridge", "--no-window"])
    subprocess.Popen(["flameshot"])

@hook.subscribe.startup
def configure_keyboard():
    subprocess.run(["xset", "r", "rate", "200", "50"])
    subprocess.run(["setxkbmap", "eu"])

keys = [
    Key([mod], "h", lazy.layout.shrink_main(), desc="Move focus to left"),
    Key([mod], "l", lazy.layout.grow_main(), desc="Move focus to right"),
    Key([mod], "j", lazy.layout.down(), desc="Move focus down"),
    Key([mod], "k", lazy.layout.up(), desc="Move focus up"),
    Key([mod], "space", lazy.layout.next(), desc="Move window focus to other window"),
    Key([mod, "shift"], "h", lazy.layout.shuffle_left(), desc="Move window to the left"),
    Key([mod, "shift"], "l", lazy.layout.shuffle_right(), desc="Move window to the right"),
    Key([mod, "shift"], "j", lazy.layout.shuffle_down(), desc="Move window down"),
    Key([mod, "shift"], "k", lazy.layout.shuffle_up(), desc="Move window up"),
    Key([mod], "n", lazy.layout.reset(), desc="Reset all window sizes"),
    Key([mod], "Return", lazy.layout.swap_main(), desc="Maximize window"),
    Key([mod, "shift"], "Return", lazy.spawn(terminal), desc="Launch terminal"),
    Key([mod], "Tab", lazy.next_layout(), desc="Toggle between layouts"),
    Key([mod, "shift"], "q", lazy.window.kill(), desc="Kill focused window"),
    Key(
        [mod],
        "f",
        lazy.window.toggle_fullscreen(),
        desc="Toggle fullscreen on the focused window",
    ),
    Key([mod], "t", lazy.window.toggle_floating(), desc="Toggle floating on the focused window"),
    Key([mod], "q", lazy.reload_config(), desc="Reload the config"),
    Key([mod, "shift"], "e", lazy.shutdown(), desc="Shutdown Qtile"),

    #scratchpads
    Key([mod, "control"], "l", lazy.group["scratchpad"].dropdown_toggle("lyra"), desc="Toggle Lyra"),
    Key([mod, "control"], "b", lazy.group["scratchpad"].dropdown_toggle("btop"), desc="Toggle btop"),
    Key([mod, "control"], "n", lazy.group["scratchpad"].dropdown_toggle("notes"), desc="Toggle Joplin",
),
]

groups = list()
group_names = ["1", "2", "3", "4", "5", "6", "7", "8", "9"]
group_labels = ["term", "www", "dev", "rdp", "misc", "opt", "msg", "media", "mail"]

for i in range(len(group_names)):
    groups.append(Group(name=group_names[i], label=group_labels[i]))

for i in groups:
    keys.extend(
        [
            Key(
                [mod],
                i.name,
                lazy.group[i.name].toscreen(),
                desc=f"Switch to group {i.name}",
            ),
            Key(
                [mod, "shift"],
                i.name,
                lazy.window.togroup(i.name, switch_group=False),
                desc=f"Move focused window to group {i.name}",
            ),
        ]
    )

lyra_profile = shlex.quote(str(Path.home() / ".local/share/lyra-browser"))

groups.append(
        ScratchPad("scratchpad", [
            DropDown(
                "lyra",
                f"chromium --user-data-dir={lyra_profile} --class=lyra-scratchpad --app=https://lyra.net.bzun.de",
                x=0.1,
                y=0.1,
                width=0.8,
                height=0.8,
                opacity=1.0,
                on_focus_lost_hide=False,
            ),
            DropDown(
                "btop",
                "alacritty -e btop",
                x=0.15,
                y=0.1,
                width=0.7,
                height=0.8,
                opacity=1.0,
                on_focus_lost_hide=False,
            ),
            DropDown(
                "notes",
                "alacritty -e joplin",
                x=0.15,
                y=0.1,
                width=0.7,
                height=0.8,
                opacity=1.0,
                on_focus_lost_hide=False,
            ),
        ])
    )


layouts = [
    layout.TreeTab(font="terminus"),
    layout.MonadTall(ratio=0.6, border_focus="#800080", border_width=1),
]

def TunnelStatus(interface, label, **kwargs):
    def poll():
        try:
            flags = Path(f"/sys/class/net/{interface}/flags")
            up = bool(int(flags.read_text().strip(), 16) & 0x1)
        except OSError:
            up = False

        color = "#a6e3a1" if up else "#f38ba8"

        return f'<span foreground="{color}">{label}</span>'
    
    return widget.GenPollText(
            func=poll,
            update_interval=3,
            markup=True,
            **kwargs,
    )

widget_defaults = dict(
    font="terminus",
    fontsize=12,
    padding=3,
)
extension_defaults = widget_defaults.copy()

logo = os.path.join(os.path.dirname(libqtile.resources.__file__), "logo.png")
screens = [
    Screen(
        bottom=bar.Bar(
            [
                widget.CurrentLayout(),
                widget.GroupBox(),
                widget.WindowName(),
                widget.Chord(
                    chords_colors={
                        "launch": ("#ff0000", "#ffffff"),
                    },
                    name_transform=lambda name: name.upper(),
                ),
                TunnelStatus("wg-bzun", "BZUN"),
                TunnelStatus("wg-otter", "OTTER"),
                TunnelStatus("tun-ebs", "EBS"),
                TunnelStatus("tun-sb", "SB"),
                widget.Sep(),
                widget.CPU(format="CPU {load_percent}%"),
                widget.Memory(format="RAM {MemPercent}%"),
                widget.Sep(),
                widget.Wlan(interface="wlp3s0", format="{essid} {percent:2.0%}", disconnected_message="WIFI DOWN", update_interval=5),
                widget.Sep(),
                widget.Battery(
                    format="BAT {percent:2.0%} {char}",
                    charge_char="+",
                    discharge_char="-",
                    full_char="",
                    low_percentage=0.15,
                    low_foreground="#ff5555",
                ),
                widget.Sep(),
                widget.Volume(fmt="VOL {}"),
                widget.Sep(),
                widget.Systray(),
                widget.Sep(),
                widget.Clock(format="%a %Y-%m-%d %I:%M %p"),
            ],
            24,
        ),
        background="#000000",
    ),
]

fake_screens: list[Screen] | None = None

generate_screens: Callable[[list[Output]], list[Screen]] | None = None

mouse = [
    Drag([mod], "Button1", lazy.window.set_position_floating(), start=lazy.window.get_position()),
    Drag([mod], "Button3", lazy.window.set_size_floating(), start=lazy.window.get_size()),
    Click([mod], "Button2", lazy.window.bring_to_front()),
]

dgroups_key_binder = None
dgroups_app_rules = []
follow_mouse_focus = True
bring_front_click = False
floats_kept_above = True
cursor_warp = False
floating_layout = layout.Floating(
    float_rules=[
        *layout.Floating.default_float_rules,
        Match(wm_class="confirmreset"),
        Match(wm_class="makebranch"),
        Match(wm_class="maketag"),
        Match(wm_class="ssh-askpass"),
        Match(title="branchdialog"),
        Match(title="pinentry"),
    ]
)
auto_fullscreen = True
focus_on_window_activation = "smart"
focus_previous_on_window_remove = False
reconfigure_screens = True

screen_change_debounce_timeout = 1

auto_minimize = True

wl_input_rules = None

wl_xcursor_theme = None
wl_xcursor_size = 24

idle_timers = []
idle_inhibitors = []

wmname = "LG3D"
