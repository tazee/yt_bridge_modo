'''
YT-Bridge for Modo

Copyright (C) 2026 Yoshiaki Tazaki All Rights Reserved

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <http://www.gnu.org/licenses/>.
'''

import lx
import lxu.command
import modo
import pathlib

import yt_clipboard
import yt_item

class BridgeExport(lxu.command.BasicCommand):

    def __init__(self):
        lx.out("YT-Bridge Export: initializing")
        lxu.command.BasicCommand.__init__(self)

    def cmd_Flags(self):
        return lx.symbol.fCMD_MODEL | lx.symbol.fCMD_UNDO

    def basic_Enable(self, msg):
        return True

    def cmd_Interact(self):
        pass

    def basic_Execute(self, msg, flags):
        outpath = modo.dialogs.customFile('fileSave', 'Export Scene', ('BINARY', 'TEXT',),
                                    ('Binary File (msgpack)', 'Text File (JSON)'), ext=('bin', 'json',))
        if outpath is None:
            return

        suffixes = [s.lower() for s in pathlib.Path(outpath).suffixes]
        if '.bin' in suffixes:
            format = 'BINARY'
        elif '.json' in suffixes:
            format = 'TEXT'
        else:
            format = lx.eval("yt_bridge.settings format:?")

        clip = yt_clipboard.Clipboard()

        push_objects = lx.eval("yt_bridge.settings push_objects:?")
        push_hidden = lx.eval("yt_bridge.settings push_hidden:?")
    
        sources = yt_item.get_instance_sources(clip)

        items = []
        for item in clip.scene.items():
            modo_item = modo.Item(item)
            if clip.itemTypeTest(modo_item, lx.symbol.sITYPE_LOCATOR) == False:
                continue
            if push_hidden == 0:
                ident = lx.object.Item(item).Ident()
                vis = lx.eval(f'layer.setVisibility {ident} ?')
                if vis == 0:
                    if item not in sources:
                        continue
            if push_objects == 'ALL_MESHES' or push_objects == 'SELECTED_FACES':
                if modo_item.type != lx.symbol.sITYPE_MESH:
                    continue
            if push_objects == 'SELECTED_OBJECTS' or push_objects == 'SELECTED_FACES':
                if not modo_item.selected:
                    continue
            items.append(modo_item)

        if push_objects == 'SELECTED_FACES':
            clip.selected_only = True

        clip.export_animation = lx.eval("yt_bridge.settings push_animation:?")
        clip.bake_keyframes = lx.eval("yt_bridge.settings push_bake_keyframes:?")

        clip.copy(items)
        clip.write(format=format, filename=outpath)
        lx.out(f"YT-Bridge: Export scene to clipboard file {clip.filename}")

    def cmd_Query(self, index, vaQuery):
        lx.notimpl()


lx.bless(BridgeExport, "yt_bridge.export")
