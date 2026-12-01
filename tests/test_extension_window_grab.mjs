// Exercise focus restoration after Mutter window grabs.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';

const source = readFileSync(new URL('../extension/extension.js', import.meta.url), 'utf8');
const methods = source.slice(source.indexOf('    _beginWindowGrab(window) {'), source.indexOf('    _area() {'));

function fixture() {
    const focused = [], window = {hud: true}, other = {hud: false};
    const global = {get_window_actors: () => [{meta_window: window, visible: true}]};
    const Main = {activateWindow: value => focused.push(value)};
    const instance = new (Function('global', 'Main', `return class {${methods}}`)(global, Main))();
    instance._isHud = value => value?.hud === true;
    return {instance, window, other, focused};
}

test('only the end of a Hud window grab restores focus', () => {
    const f = fixture();
    f.instance._beginWindowGrab(f.other);
    assert.equal(f.instance._windowGrab, undefined);
    f.instance._beginWindowGrab(f.window);
    f.instance._beginWindowGrab(f.window);
    f.instance._endWindowGrab(f.other);
    assert.deepEqual(f.focused, []);
    f.instance._endWindowGrab(f.window);
    assert.equal(f.instance._windowGrab, null);
    assert.deepEqual(f.focused, [f.window]);
});

test('disable clears a live grab without activating a window', () => {
    const f = fixture();
    f.instance._beginWindowGrab(f.window);
    f.instance._finishWindowGrab(false);
    assert.equal(f.instance._windowGrab, null);
    assert.deepEqual(f.focused, []);
});
