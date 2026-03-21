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

import yt_xfrm

# Copy Modo item into clipboard
def copy(clip, obj_data):
    chanRead = clip.scene.chanRead
    modo_item = modo.Item(clip.item)

    data = {}

    # Camera Projection Type
    projType = chanRead.Value(modo_item, modo_item.ChannelLookup('projType'))
    data['type'] = 'ORTHO' if projType == 'ortho' else 'PERSP'
    # Focal Length
    data['lens'] = chanRead.Value(modo_item, modo_item.ChannelLookup('focalLen')) * 1000.0
    # Depth of Field
    dof = chanRead.Value(modo_item, modo_item.ChannelLookup('dof'))
    if dof:
        data['dof'] = {}
        data['dof']['use_dof'] = True if dof else False
        data['dof']['focus_distance'] = chanRead.Value(modo_item, modo_item.ChannelLookup('focusDist'))
    # Sensor Fit
    data['sensor_fit'] = 'VERTICAL'

    obj_data['type'] = 'CAMERA'
    obj_data['view_basis_matrix'] = [
      [ 1.0, 0.0,  0.0],
      [ 0.0, 0.0, 1.0],
      [ 0.0, -1.0,  0.0],
    ]
    obj_data['camera'] = data
    return True

# Paste object data of clipboard to Modo object
def paste(clip, obj_data):
    # setup the item to be pasted
    if setup_item(clip, obj_data) >= 0:
        return

    print(f"** paste item {clip.item.Name()} {clip.item.Type()} **")
    chanWrite = clip.scene.chanWrite
    modo_item = modo.Item(clip.item)
    print(f"projType {modo_item.ChannelLookup('projType')}")

    # Camera Projection Type
    if 'type' in obj_data:
        projType = obj_data.get('type', 'PERSP')
        value = 1 if projType == 'ORTHO' else 0
        chanWrite.Integer(modo_item, modo_item.ChannelLookup('projType'), value)
    # Focal Length (mm)
    if 'lens' in obj_data:
        value = obj_data.get('lens', 50.0) / 1000.0
        chanWrite.Double(modo_item, modo_item.ChannelLookup('focalLen'), value)
    # Depth of Field
    if 'dof' in obj_data:
        dof_data = obj_data.get('dof', {})
        value = dof_data.get('use_dof', False)
        chanWrite.Integer(modo_item, modo_item.ChannelLookup('dof'), value)
        value = dof_data.get('focus_distance', 10.0)
        chanWrite.Double(modo_item, modo_item.ChannelLookup('focusDist'), value)

# setup the item to be pasted
def setup_item(clip, obj_data):
    if clip.import_transform:
        yt_xfrm.set_matrix_world(clip, obj_data)

    linked_index = obj_data.get('linked_index', -1)
    name = obj_data.get('name', 'Camera')

    # コピー元のオブジェクトを検索する
    clip.source_item = clip.lookup_item(name, lx.symbol.sITYPE_CAMERA)

    inst_item = clip.get_indexed_item(linked_index)
    print(f"setup_item: {name} new_obj {clip.new_obj} dup_obj {clip.dup_obj} source_item {clip.source_item} inst_item {inst_item}")
    if clip.new_obj == True or clip.source_item is None or inst_item is not None:
        if inst_item is not None:
            clip.item = clip.scene.duplicateItem(inst_item, instance=True)
        else:
            clip.item = clip.scene.addCamera(name)
    else:
        clip.item = clip.source_item
    clip.scene.select(clip.item)

    # オブジェクトリストに追加
    print(f"Add item {clip.item.Name()} to items list {len(clip.items)}")
    clip.items.append(clip.item)

    # トランスフォームデータを新しいオブジェクトにコピーする
    if clip.import_transform:
        yt_xfrm.set_object_transform(clip, obj_data)

    return linked_index