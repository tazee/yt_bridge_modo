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
import lxifc
import lxu.command

format = [
    ('BINARY', 'Binary',),
    ('TEXT', 'Text',)
]

push_objects = [
    ('ALL', "All Objects"),
    ('ALL_MESHES', "All Mesh Objects"),
    ('SELECTED_OBJECTS', "Selected Objects"),
    ('SELECTED_FACES', "Selected Mesh Faces"),
]

pull_as = [
    ('NEW_OBJECTS', "New Objects"),
    ('REPLACE_OBJECTS', "Replace Objects"),
    ('DUPLICATE_REPLACE', "Duplicate and Replace"),
]

class FormatPopup(lxifc.UIValueHints):
    def __init__(self, items):
        self._items = items

    def uiv_Flags(self):
        return lx.symbol.fVALHINT_POPUPS

    def uiv_PopCount(self):
        return len(self._items)

    def uiv_PopUserName(self,index):
        return self._items[index][1]

    def uiv_PopInternalName(self,index):
        return self._items[index][0]

class BridgePersistData(object):
    def __init__(self):
        self.format = None
        self.format_val = 'BINARY'
        self.push_objects = None
        self.push_objects_val = 'ALL'
        self.push_animation = None
        self.push_animation_val = 0
        self.push_bake_keyframes = None
        self.push_bake_keyframes_val = 1
        self.push_hidden = None
        self.push_hidden_val = 0
        self.pull_as = None
        self.pull_as_val = 'NEW_OBJECTS'
        self.pull_mesh = None
        self.pull_mesh_val = 1
        self.pull_curve = None
        self.pull_curve_val = 1
        self.pull_light = None
        self.pull_light_val = 1
        self.pull_camera = None
        self.pull_camera_val = 1
        self.pull_armature = None
        self.pull_armature_val = 1
        self.pull_empty = None
        self.pull_empty_val = 1
        self.pull_material = None
        self.pull_material_val = 0
        self.pull_transform = None
        self.pull_transform_val = 1
        self.pull_skeleton_deformer = None
        self.pull_skeleton_deformer_val = 1
        self.pull_animation = None
        self.pull_animation_val = 0

    def get_format(self):
        try:
            return self.format_val.GetString(0)
        except:
            return 'BINARY'

    def set_format(self, format):
        self.format.Append()
        self.format_val.SetString(0, format)

    def get_push_objects(self):
        try:
            return self.push_objects_val.GetString(0)
        except:
            return 'ALL'

    def set_push_objects(self, push_objects):
        self.push_objects.Append()
        self.push_objects_val.SetString(0, push_objects)

    def get_push_animation(self):
        try:
            return self.push_animation_val.GetInt(0)
        except:
            return 0

    def set_push_animation(self, push_animation):
        self.push_animation.Append()
        self.push_animation_val.SetInt(0, push_animation)

    def get_push_hidden(self):
        try:
            return self.push_hidden_val.GetInt(0)
        except:
            return 0

    def set_push_hidden(self, push_hidden):
        self.push_hidden.Append()
        self.push_hidden_val.SetInt(0, push_hidden)

    def get_push_bake_keyframes(self):
        try:
            return self.push_bake_keyframes_val.GetInt(0)
        except:
            return 1

    def set_push_bake_keyframes(self, push_bake_keyframes):
        self.push_bake_keyframes.Append()
        self.push_bake_keyframes_val.SetInt(0, push_bake_keyframes)

    def get_push_hidden(self):
        try:
            return self.push_hidden_val.GetInt(0)
        except:
            return 0

    def set_push_hidden(self, push_hidden):
        self.push_hidden.Append()
        self.push_hidden_val.SetInt(0, push_hidden)

    def get_pull_as(self):
        try:
            return self.pull_as_val.GetString(0)
        except:
            return 'NEW_OBJECTS'

    def set_pull_as(self, pull_as):
        self.pull_as.Append()
        self.pull_as_val.SetString(0, pull_as)

    def get_pull_mesh(self):
        try:
            return self.pull_mesh_val.GetInt(0)
        except:
            return 1

    def set_pull_mesh(self, pull_mesh):
        self.pull_mesh.Append()
        self.pull_mesh_val.SetInt(0, pull_mesh)

    def get_pull_curve(self):
        try:
            return self.pull_curve_val.GetInt(0)
        except:
            return 1

    def set_pull_curve(self, pull_curve):
        self.pull_curve.Append()
        self.pull_curve_val.SetInt(0, pull_curve)

    def get_pull_light(self):
        try:
            return self.pull_light_val.GetInt(0)
        except:
            return 1

    def set_pull_light(self, pull_light):
        self.pull_light.Append()
        self.pull_light_val.SetInt(0, pull_light)

    def get_pull_camera(self):
        try:
            return self.pull_camera_val.GetInt(0)
        except:
            return 1

    def set_pull_camera(self, pull_camera):
        self.pull_camera.Append()
        self.pull_camera_val.SetInt(0, pull_camera)

    def get_pull_armature(self):
        try:
            return self.pull_armature_val.GetInt(0)
        except:
            return 1

    def set_pull_armature(self, pull_armature):
        self.pull_armature.Append()
        self.pull_armature_val.SetInt(0, pull_armature)

    def get_pull_empty(self):
        try:
            return self.pull_empty_val.GetInt(0)
        except:
            return 1

    def set_pull_empty(self, pull_empty):
        self.pull_empty.Append()
        self.pull_empty_val.SetInt(0, pull_empty)

    def get_pull_material(self):
        try:
            return self.pull_material_val.GetInt(0)
        except:
            return 0

    def set_pull_material(self, pull_material):
        self.pull_material.Append()
        self.pull_material_val.SetInt(0, pull_material)

    def get_pull_transform(self):
        try:
            return self.pull_transform_val.GetInt(0)
        except:
            return 1

    def set_pull_transform(self, pull_transform):
        self.pull_transform.Append()
        self.pull_transform_val.SetInt(0, pull_transform)

    def get_pull_skeleton_deformer(self):
        try:
            return self.pull_skeleton_deformer_val.GetInt(0)
        except:
            return 0

    def set_pull_skeleton_deformer(self, pull_skeleton_deformer):
        self.pull_skeleton_deformer.Append()
        self.pull_skeleton_deformer_val.SetInt(0, pull_skeleton_deformer)

    def get_pull_animation(self):
        try:
            return self.pull_animation_val.GetInt(0)
        except:
            return 0

    def set_pull_animation(self, pull_animation):
        self.pull_animation.Append()
        self.pull_animation_val.SetInt(0, pull_animation)



persist_data = None

#
# <atom format="BridgeSettings">
#    <atom format="format">BINARY</atom>
# </atom>
#
class VisBridgeSettings(lxifc.Visitor):
    def vis_Evaluate(self):
        global persist_data
        persist_svc = lx.service.Persistence()

        persist_svc.Start("format", lx.symbol.i_PERSIST_ATOM)
        persist_svc.AddValue(lx.symbol.sTYPE_STRING)
        persist_data.format = persist_svc.End()
        persist_data.format_val = lx.object.Attributes(persist_data.format)

        persist_svc.Start("push_objects", lx.symbol.i_PERSIST_ATOM)
        persist_svc.AddValue(lx.symbol.sTYPE_STRING)
        persist_data.push_objects = persist_svc.End()
        persist_data.push_objects_val = lx.object.Attributes(persist_data.push_objects)

        persist_svc.Start ("push_animation", lx.symbol.i_PERSIST_ATOM)
        persist_svc.AddValue (lx.symbol.sTYPE_BOOLEAN)
        persist_data.push_animation = persist_svc.End ()
        persist_data.push_animation_val = lx.object.Attributes (persist_data.push_animation)

        persist_svc.Start ("push_bake_keyframes", lx.symbol.i_PERSIST_ATOM)
        persist_svc.AddValue (lx.symbol.sTYPE_BOOLEAN)
        persist_data.push_bake_keyframes = persist_svc.End ()
        persist_data.push_bake_keyframes_val = lx.object.Attributes (persist_data.push_bake_keyframes)

        persist_svc.Start ("push_hidden", lx.symbol.i_PERSIST_ATOM)
        persist_svc.AddValue (lx.symbol.sTYPE_BOOLEAN)
        persist_data.push_hidden = persist_svc.End ()
        persist_data.push_hidden_val = lx.object.Attributes (persist_data.push_hidden)

        persist_svc.Start("pull_as", lx.symbol.i_PERSIST_ATOM)
        persist_svc.AddValue(lx.symbol.sTYPE_STRING)
        persist_data.pull_as = persist_svc.End()
        persist_data.pull_as_val = lx.object.Attributes(persist_data.pull_as)

        persist_svc.Start ("pull_mesh", lx.symbol.i_PERSIST_ATOM)
        persist_svc.AddValue (lx.symbol.sTYPE_BOOLEAN)
        persist_data.pull_mesh = persist_svc.End ()
        persist_data.pull_mesh_val = lx.object.Attributes (persist_data.pull_mesh)

        persist_svc.Start ("pull_curve", lx.symbol.i_PERSIST_ATOM)
        persist_svc.AddValue (lx.symbol.sTYPE_BOOLEAN)
        persist_data.pull_curve = persist_svc.End ()
        persist_data.pull_curve_val = lx.object.Attributes (persist_data.pull_curve)

        persist_svc.Start ("pull_light", lx.symbol.i_PERSIST_ATOM)
        persist_svc.AddValue (lx.symbol.sTYPE_BOOLEAN)
        persist_data.pull_light = persist_svc.End ()
        persist_data.pull_light_val = lx.object.Attributes (persist_data.pull_light)

        persist_svc.Start ("pull_camera", lx.symbol.i_PERSIST_ATOM)
        persist_svc.AddValue (lx.symbol.sTYPE_BOOLEAN)
        persist_data.pull_camera = persist_svc.End ()
        persist_data.pull_camera_val = lx.object.Attributes (persist_data.pull_camera)

        persist_svc.Start ("pull_armature", lx.symbol.i_PERSIST_ATOM)
        persist_svc.AddValue (lx.symbol.sTYPE_BOOLEAN)
        persist_data.pull_armature = persist_svc.End ()
        persist_data.pull_armature_val = lx.object.Attributes (persist_data.pull_armature)

        persist_svc.Start ("pull_empty", lx.symbol.i_PERSIST_ATOM)
        persist_svc.AddValue (lx.symbol.sTYPE_BOOLEAN)
        persist_data.pull_empty = persist_svc.End ()
        persist_data.pull_empty_val = lx.object.Attributes (persist_data.pull_empty)

        persist_svc.Start ("pull_material", lx.symbol.i_PERSIST_ATOM)
        persist_svc.AddValue (lx.symbol.sTYPE_BOOLEAN)
        persist_data.pull_material = persist_svc.End ()
        persist_data.pull_material_val = lx.object.Attributes (persist_data.pull_material)

        persist_svc.Start ("pull_transform", lx.symbol.i_PERSIST_ATOM)
        persist_svc.AddValue (lx.symbol.sTYPE_BOOLEAN)
        persist_data.pull_transform = persist_svc.End ()
        persist_data.pull_transform_val = lx.object.Attributes (persist_data.pull_transform)

        persist_svc.Start ("pull_skeleton_deformer", lx.symbol.i_PERSIST_ATOM)
        persist_svc.AddValue (lx.symbol.sTYPE_BOOLEAN)
        persist_data.pull_skeleton_deformer = persist_svc.End ()
        persist_data.pull_skeleton_deformer_val = lx.object.Attributes (persist_data.pull_skeleton_deformer)

        persist_svc.Start ("pull_animation", lx.symbol.i_PERSIST_ATOM)
        persist_svc.AddValue (lx.symbol.sTYPE_BOOLEAN)
        persist_data.pull_animation = persist_svc.End ()
        persist_data.pull_animation_val = lx.object.Attributes (persist_data.pull_animation)

        return lx.symbol.e_OK

def persist_setup():
    global persist_data
    if persist_data:
        return
    persist_data = BridgePersistData()
    persist_svc = lx.service.Persistence()
    persist_vis = VisBridgeSettings()
    persist_svc.Configure('BridgeSettings', persist_vis)

class CmdBridgeSettings(lxu.command.BasicCommand):
    global persist_data
    def __init__(self):
        lx.out("YT-Bridge Settings: initializing")
        lxu.command.BasicCommand.__init__(self)
        persist_setup()
        self.dyna_Add('format', lx.symbol.sTYPE_STRING)
        self.basic_SetFlags(0, lx.symbol.fCMDARG_QUERY | lx.symbol.fCMDARG_OPTIONAL)
        self.dyna_Add('push_objects', lx.symbol.sTYPE_STRING)
        self.basic_SetFlags(1, lx.symbol.fCMDARG_QUERY | lx.symbol.fCMDARG_OPTIONAL)
        self.dyna_Add('push_animation', lx.symbol.sTYPE_BOOLEAN)
        self.basic_SetFlags(2, lx.symbol.fCMDARG_QUERY | lx.symbol.fCMDARG_OPTIONAL)
        self.dyna_Add('push_bake_keyframes', lx.symbol.sTYPE_BOOLEAN)
        self.basic_SetFlags(3, lx.symbol.fCMDARG_QUERY | lx.symbol.fCMDARG_OPTIONAL)
        self.dyna_Add('pull_as', lx.symbol.sTYPE_STRING)
        self.basic_SetFlags(4, lx.symbol.fCMDARG_QUERY | lx.symbol.fCMDARG_OPTIONAL)
        self.dyna_Add('pull_mesh', lx.symbol.sTYPE_BOOLEAN)
        self.basic_SetFlags(5, lx.symbol.fCMDARG_QUERY | lx.symbol.fCMDARG_OPTIONAL)
        self.dyna_Add('pull_curve', lx.symbol.sTYPE_BOOLEAN)
        self.basic_SetFlags(6, lx.symbol.fCMDARG_QUERY | lx.symbol.fCMDARG_OPTIONAL)
        self.dyna_Add('pull_light', lx.symbol.sTYPE_BOOLEAN)
        self.basic_SetFlags(7, lx.symbol.fCMDARG_QUERY | lx.symbol.fCMDARG_OPTIONAL)
        self.dyna_Add('pull_camera', lx.symbol.sTYPE_BOOLEAN)
        self.basic_SetFlags(8, lx.symbol.fCMDARG_QUERY | lx.symbol.fCMDARG_OPTIONAL)
        self.dyna_Add('pull_armature', lx.symbol.sTYPE_BOOLEAN)
        self.basic_SetFlags(9, lx.symbol.fCMDARG_QUERY | lx.symbol.fCMDARG_OPTIONAL)
        self.dyna_Add('pull_empty', lx.symbol.sTYPE_BOOLEAN)
        self.basic_SetFlags(10, lx.symbol.fCMDARG_QUERY | lx.symbol.fCMDARG_OPTIONAL)
        self.dyna_Add('pull_material', lx.symbol.sTYPE_BOOLEAN)
        self.basic_SetFlags(11, lx.symbol.fCMDARG_QUERY | lx.symbol.fCMDARG_OPTIONAL)
        self.dyna_Add('pull_transform', lx.symbol.sTYPE_BOOLEAN)
        self.basic_SetFlags(12, lx.symbol.fCMDARG_QUERY | lx.symbol.fCMDARG_OPTIONAL)
        self.dyna_Add('pull_skeleton_deformer', lx.symbol.sTYPE_BOOLEAN)
        self.basic_SetFlags(13, lx.symbol.fCMDARG_QUERY | lx.symbol.fCMDARG_OPTIONAL)
        self.dyna_Add('pull_animation', lx.symbol.sTYPE_BOOLEAN)
        self.basic_SetFlags(14, lx.symbol.fCMDARG_QUERY | lx.symbol.fCMDARG_OPTIONAL)
        self.dyna_Add('push_hidden', lx.symbol.sTYPE_BOOLEAN)
        self.basic_SetFlags(15, lx.symbol.fCMDARG_QUERY | lx.symbol.fCMDARG_OPTIONAL)

    def arg_UIHints(self, index, hints):
        if index == 0:
            hints.Label("Format")
        elif index == 1:
            hints.Label("Push Objects")
        elif index == 2:
            hints.Label("Export Animation")
        elif index == 3:
            hints.Label("Bake Keyframes")
        elif index == 4:
            hints.Label("Pull As")
        elif index == 5:
            hints.Label("Mesh")
        elif index == 6:
            hints.Label("Curve")
        elif index == 7:
            hints.Label("Light")
        elif index == 8:
            hints.Label("Camera")
        elif index == 9:
            hints.Label("Skeleton")
        elif index == 10:
            hints.Label("Empty")
        elif index == 11:
            hints.Label("Replace Materials")
        elif index == 12:
            hints.Label("Replace Transforms")
        elif index == 13:
            hints.Label("Setup Skeleton Deformers")
        elif index == 14:
            hints.Label("Import Animation")
        elif index == 15:
            hints.Label("Push Hidden Items")

    def arg_UIValueHints(self, index):
        if index == 0:
            return FormatPopup(format)
        elif index == 1:
            return FormatPopup(push_objects)
        elif index == 4:
            return FormatPopup(pull_as)

    def basic_Execute(self, msg, flags):
        lx.out("YT-Bridge Settings: executing")
        if self.dyna_IsSet(0):
            persist_data.set_format(self.dyna_String(0))
        if self.dyna_IsSet(1):
            persist_data.set_push_objects(self.dyna_String(1))
        if self.dyna_IsSet(2):
            persist_data.set_push_animation(self.dyna_Int(2))
        if self.dyna_IsSet(3):
            persist_data.set_push_bake_keyframes(self.dyna_Int(3))
        if self.dyna_IsSet(4):
            persist_data.set_pull_as(self.dyna_String(4))
        if self.dyna_IsSet(5):
            persist_data.set_pull_mesh(self.dyna_Int(5))
        if self.dyna_IsSet(6):
            persist_data.set_pull_curve(self.dyna_Int(6))
        if self.dyna_IsSet(7):
            persist_data.set_pull_light(self.dyna_Int(7))
        if self.dyna_IsSet(8):
            persist_data.set_pull_camera(self.dyna_Int(8))
        if self.dyna_IsSet(9):
            persist_data.set_pull_armature(self.dyna_Int(9))
        if self.dyna_IsSet(10):
            persist_data.set_pull_empty(self.dyna_Int(10))
        if self.dyna_IsSet(11):
            persist_data.set_pull_material(self.dyna_Int(11))
        if self.dyna_IsSet(12):
            persist_data.set_pull_transform(self.dyna_Int(12))
        if self.dyna_IsSet(13):
            persist_data.set_pull_skeleton_deformer(self.dyna_Int(13))
        if self.dyna_IsSet(14):
            persist_data.set_pull_animation(self.dyna_Int(14))
        if self.dyna_IsSet(15):
            persist_data.set_push_hidden(self.dyna_Int(15))
    def cmd_Query(self,index,vaQuery):
        lx.out("YT-Bridge Settings: querying index %d" % index)
        va = lx.object.ValueArray()
        va.set(vaQuery)
        if index == 0:
            va.AddString(persist_data.get_format())
        elif index == 1:
            va.AddString(persist_data.get_push_objects())
        elif index == 2:
            va.AddInt(persist_data.get_push_animation())
        elif index == 3:
            va.AddInt(persist_data.get_push_bake_keyframes())
        elif index == 4:
            va.AddString(persist_data.get_pull_as())
        elif index == 5:
            va.AddInt(persist_data.get_pull_mesh())
        elif index == 6:
            va.AddInt(persist_data.get_pull_curve())
        elif index == 7:
            va.AddInt(persist_data.get_pull_light())
        elif index == 8:
            va.AddInt(persist_data.get_pull_camera())
        elif index == 9:
            va.AddInt(persist_data.get_pull_armature())
        elif index == 10:
            va.AddInt(persist_data.get_pull_empty())
        elif index == 11:
            va.AddInt(persist_data.get_pull_material())
        elif index == 12:
            va.AddInt(persist_data.get_pull_transform())
        elif index == 13:
            va.AddInt(persist_data.get_pull_skeleton_deformer())
        elif index == 14:
            va.AddInt(persist_data.get_pull_animation())
        elif index == 15:
            va.AddInt(persist_data.get_push_hidden())
        return lx.result.OK

# bless the command to register it as a first class server (plugin)
lx.bless(CmdBridgeSettings, "yt_bridge.settings")
