#python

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
import logging
import yt_clipboard

class BridgePull(lxu.command.BasicCommand):
    def __init__(self):
        lxu.command.BasicCommand.__init__(self)

    def cmd_Flags(self):
        return lx.symbol.fCMD_MODEL | lx.symbol.fCMD_UNDO

    def basic_Enable(self, msg):
        return True

    def cmd_Interact(self):
        pass

    def basic_Execute(self, msg, flags):
        format = lx.eval("yt_bridge.settings format:?")
        clip = yt_clipboard.Clipboard()
        clip.read(format=format)
        if clip.is_empty():
            logging.warning('Empty Clipbord')
            return

        pull_mesh = lx.eval("yt_bridge.settings pull_mesh:?")
        pull_curve = lx.eval("yt_bridge.settings pull_curve:?")
        pull_empty = lx.eval("yt_bridge.settings pull_empty:?")
        pull_light = lx.eval("yt_bridge.settings pull_light:?")
        pull_camera = lx.eval("yt_bridge.settings pull_camera:?")
        pull_armature = lx.eval("yt_bridge.settings pull_armature:?")
        clip.import_types = []
        if pull_mesh:
            clip.import_types.append('MESH')
        if pull_curve:
            clip.import_types.append('CURVE')
        if pull_empty:
            clip.import_types.append('EMPTY')
        if pull_light:
            clip.import_types.append('LIGHT')
        if pull_camera:
            clip.import_types.append('CAMERA')
        if pull_armature:
            clip.import_types.append('ARMATURE')

        clip.replace_material = lx.eval("yt_bridge.settings pull_material:?")
        clip.import_transform = lx.eval("yt_bridge.settings pull_transform:?")
        pull_as = lx.eval("yt_bridge.settings pull_as:?")
        clip.new_obj = pull_as == 'NEW_OBJECTS'
        clip.dup_obj = pull_as == 'DUPLICATE_REPLACE'
        clip.setup_skeleton_deformer = lx.eval("yt_bridge.settings pull_skeleton_deformer:?")
        clip.import_animation = lx.eval("yt_bridge.settings pull_animation:?")
    
        clip.paste()
        lx.out(f"YT-Bridge: Pull scene from clipboard")

    def cmd_Query(self, index, vaQuery):
        lx.notimpl()


lx.bless(BridgePull, "yt_bridge.pull")
