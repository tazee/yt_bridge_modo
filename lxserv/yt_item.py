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

from . import yt_item_mesh
from . import yt_item_camera
from . import yt_item_light
from . import yt_item_locator

# Copy Modo item into clipboard
def copy(clip, item):
    order = clip.getRotOrder()

    modo_item = modo.Mesh(item)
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
        obj_data['type'] = 'MESH'
        obj_data['mesh'] = yt_item_mesh.copy(clip)
    elif clip.itemTypeTest(item, lx.symbol.sITYPE_CAMERA):
        obj_data['type'] = 'CAMERA'
        obj_data['camera'] = yt_item_camera.copy(clip)
    elif clip.itemTypeTest(item, lx.symbol.sITYPE_LIGHT):
        obj_data['type'] = 'LIGHT'
        obj_data['light'] = yt_item_light.copy(clip)
    elif clip.itemTypeTest(item, lx.symbol.sITYPE_LOCATOR):
        obj_data['type'] = 'EMPTY'
        obj_data['empty'] = yt_item_locator.copy(clip)

    return obj_data

# Paste object data of clipboard to Modo object
def paste(clip, obj_data):
    type = obj_data.get('type', '')
    if type not in clip.import_types:
        print(f"Skip importing {obj_data.get('type', '')} because it's not in import types {clip.import_types}")
        return None
    if type == 'MESH':
        yt_item_mesh.paste(clip, obj_data)
    elif type == 'CAMERA':
        yt_item_camera.paste(clip, obj_data)
    elif type == 'LIGHT':
        yt_item_light.paste(clip, obj_data)
    elif type == 'EMPTY':
        yt_item_locator.paste(clip, obj_data)

# Set parent index of object
def copy_parents(clip):
    for i, item in enumerate(clip.items):
        modo_item = modo.Item(item)
        if modo_item.parent == None:
            continue
        for j, ref in enumerate(clip.items):
            modo_ref = modo.Item(ref)
            if modo_ref.name == modo_item.parent.name:
                clip.data['objects'][i]['parent'] = j
                break

# Set parent object
def paste_parents(clip):
    for i, obj_data in enumerate(clip.data.get('objects', [])):
        parent_index = obj_data.get('parent', None)
        if parent_index != None:
            clip.items[i].setParent(newParent=clip.items[parent_index])
