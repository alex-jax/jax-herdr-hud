#!/usr/bin/python3
"""GTK window visibility and legacy preferences; no Herdr servers or agents."""
import os
import sys
import tempfile
import time
import json
from pathlib import Path
os.environ.setdefault('GDK_BACKEND', 'x11')
sys.path.insert(0, os.environ.get('HUD_TEST_SOURCE', str(Path(__file__).resolve().parents[1])))
import hud
from hud import Gtk

class NoMonitor:
    def __init__(self, *args): pass
    def start(self): pass
    def stop(self): pass

hud.Monitor = hud.UpdateMonitor = NoMonitor
hud.Hud.shell_call = lambda *args: None
hud.resolve_herdr = lambda: '/test/herdr'

def pump(seconds=.3):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)
        time.sleep(.005)

def until(condition):
    for _ in range(30):
        pump(.1)
        if condition():
            return
    raise AssertionError('Focus/window state did not settle: ' + repr([
        (w.get_title(), w.is_active(), w.get_visible(), w.get_transient_for())
        for w in Gtk.Window.list_toplevels()]))

with tempfile.TemporaryDirectory(prefix='hud-visibility-') as tmp:
    hud.CONFIG = Path(tmp)
    settings_file = hud.CONFIG / 'settings.json'
    settings_file.write_text(json.dumps({'hide_on_focus_loss': True, 'theme': 'light'}))
    app = hud.Hud()
    app.set_application_id('io.github.herdr.Hud.VisibilityTest')
    app.register(None)
    app.show()
    outside = Gtk.Window(title='Outside Hud')
    try:
        until(lambda: app.window.is_active())
        outside.show_all()
        outside.present()
        until(lambda: outside.is_active() and not app.window.is_active())
        pump(.5)
        assert app.window.get_visible(), 'Losing focus hid Hud'
        assert 'outside-click' not in app.list_actions()
        app.show()
        until(lambda: app.window.is_active())
        header = app.window.get_titlebar()
        hide_button = next(button for button in header.get_children()
                           if button.get_tooltip_text() == 'Hide Hud')
        hide_button.clicked()
        assert not app.window.get_visible() and not app.closing, 'Header button did not hide Hud'
        app.activate_action('show', None)
        until(lambda: app.window.is_active())
        app.activate_action('hide', None)
        assert not app.window.get_visible() and not app.closing, 'Hide action did not hide Hud'
        app.activate_action('show', None)
        assert app.window.get_visible(), 'Show action did not restore Hud'
        saved = json.loads(settings_file.read_text())
        assert 'hide_on_focus_loss' not in saved and saved['theme'] == 'light', saved
        print('PASS: focus loss keeps Hud visible; header and Shell actions hide/show; preferences preserved')
    finally:
        outside.destroy()
        app.exit_hud()
