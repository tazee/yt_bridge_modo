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
import modo

import yt_item_mesh
import yt_item_curve
import yt_item_camera
import yt_item_light
import yt_item_locator
import yt_item_skeleton

# Copy Modo item into clipboard
def copy(clip, item):
    clip.item = item
    order = clip.getRotOrder()

    if clip.itemTypeTest(item, lx.symbol.sITYPE_MESH):
        modo_item = modo.Mesh(item)
    elif clip.itemTypeTest(item, lx.symbol.sITYPE_CAMERA):
        modo_item = modo.Camera(item)
    elif clip.itemTypeTest(item, lx.symbol.sITYPE_LIGHT):
        modo_item = modo.Light(item)
    elif clip.itemTypeTest(item, lx.symbol.sITYPE_LOCATOR):
        modo_item = modo.Locator(item)
        if clip.is_skeleton_child(item):
            return None
    else:
        print(f"Unsupported item type: {clip.itemType(item)}")
        return None

    pos = modo_item.position.get()
    scl = modo_item.scale.get()
    rot = modo_item.rotation.get()
    quat = modo.Quaternion()
    quat.fromMatrix4(modo.Matrix4().fromEuler(rot,order))

    obj_data = {
        'name': clip.item.UniqueName(),
        'type': '',
        'object_transform': {
            'translation': [pos[0], pos[1], pos[2]],
            'rotation_euler': [rot[0], rot[1], rot[2], order],
            'rotation_quat': [quat[3], quat[0], quat[1], quat[2]],
            'scale': [scl[0], scl[1], scl[2]]
        },
    }

    clip.item = item

    if clip.itemTypeTest(item, lx.symbol.sITYPE_MESH):
        yt_item_mesh.copy(clip, obj_data)
        yt_item_curve.copy(clip, obj_data)
    elif clip.itemTypeTest(item, lx.symbol.sITYPE_CAMERA):
        yt_item_camera.copy(clip, obj_data)
    elif clip.itemTypeTest(item, lx.symbol.sITYPE_LIGHT):
        yt_item_light.copy(clip, obj_data)
    elif clip.itemTypeTest(item, lx.symbol.sITYPE_LOCATOR):
        if clip.is_skeleton_root(item):
            yt_item_skeleton.copy(clip, obj_data)
        else:
            yt_item_locator.copy(clip, obj_data)

    return obj_data

# Paste object data of clipboard to Modo object
def paste(clip, obj_data):
    print(f"paste: to items list {len(clip.items)}")
    type = obj_data.get('type', '')
    if type not in clip.import_types:
        print(f"Skip importing {obj_data.get('type', '')} because it's not in import types {clip.import_types}")
        return None
    if type == 'MESH':
        yt_item_mesh.paste(clip, obj_data)
    elif type == 'CURVE':
        yt_item_curve.paste(clip, obj_data)
    elif type == 'CAMERA':
        yt_item_camera.paste(clip, obj_data)
    elif type == 'LIGHT':
        yt_item_light.paste(clip, obj_data)
    elif type == 'EMPTY':
        yt_item_locator.paste(clip, obj_data)
    elif type == 'ARMATURE':
        yt_item_skeleton.paste(clip, obj_data)

# Set parent index of object
def copy_parents(clip):
    for i, item in enumerate(clip.items):
        modo_item = modo.Item(item)
        if modo_item.parent is None:
            continue
        for j, ref in enumerate(clip.items):
            modo_ref = modo.Item(ref)
            if modo_ref.name == modo_item.parent.name:
                clip.data['objects'][i]['parent'] = j
                break

# Set parent object
def paste_parents(clip):
    print(f"paste_parents: {len(clip.items)} items {len(clip.data.get('objects', []))} data")
    for i, obj_data in enumerate(clip.data.get('objects', [])):
        parent_index = obj_data.get('parent', None)
        if parent_index is not None and parent_index != i:
            parent_data = clip.data['objects'][parent_index]
            parent_name = parent_data.get('name', '')
            for item in clip.items:
                modo_item = modo.Item(item)
                if modo_item.name == parent_name:
                    print(f"Set parent of {clip.items[i].UniqueName()} to {modo_item.name}")
                    clip.items[i].setParent(newParent=item)
                    break
