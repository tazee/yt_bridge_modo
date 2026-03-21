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
import math

import modo.constants as c

import yt_xfrm

# Copy Modo item into clipboard
def copy(clip, obj_data):
    chanRead = clip.scene.chanRead
    modo_item = modo.Light(clip.item)

    data = {}

    scene_svc = lx.service.Scene()
    type_id = scene_svc.ItemTypeLookup(modo_item.type)
    type_name = scene_svc.ItemTypeName(type_id)
    if type_name == lx.symbol.sITYPE_SPOTLIGHT:
        data['type'] = 'SPOT'
        cone = chanRead.Value(modo_item, modo_item.ChannelLookup(lx.symbol.sICHAN_SPOTLIGHT_CONE))
        data['spot_size'] = cone
        softEdge = chanRead.Value(modo_item, modo_item.ChannelLookup(lx.symbol.sICHAN_SPOTLIGHT_EDGE))
        data['spot_blend'] = 1.0 - softEdge / cone
    elif type_name == lx.symbol.sITYPE_POINTLIGHT:
        data['type'] = 'POINT'
        radius = chanRead.Value(modo_item, modo_item.ChannelLookup(lx.symbol.sICHAN_POINTLIGHT_RADIUS))
        data['shadow_soft_size'] = radius
    elif type_name == lx.symbol.sITYPE_SUNLIGHT:
        data['type'] = 'SUN'
        spread = chanRead.Value(modo_item, modo_item.ChannelLookup(lx.symbol.sICHAN_SUNLIGHT_SPREAD))
        data['angle'] = spread
        radius = chanRead.Value(modo_item, modo_item.ChannelLookup(lx.symbol.sICHAN_SUNLIGHT_RADIUS))
        data['shadow_soft_size'] = radius
    elif type_name == lx.symbol.sITYPE_AREALIGHT:
        data['type'] = 'AREA'
        shape = chanRead.Value(modo_item, modo_item.ChannelLookup('shape'))
        data['shape'] = 'ELLIPSE' if shape == 1 else 'RECTANGLE'
    else:
        data['type'] = 'SUN'

    material = modo_item.material
    if material is not None:
        color = material.lightCol
        data['color'] = color.get()

    intensity = chanRead.Value(modo_item, modo_item.ChannelLookup(lx.symbol.sICHAN_LIGHT_RADIANCE))
    # Blender energy range (0-200), Modo intensity range (0-5)
    data['energy'] = intensity * 40.0

    obj_data['type'] = 'LIGHT'
    obj_data['view_basis_matrix'] = [
      [ 1.0, 0.0,  0.0],
      [ 0.0, 0.0, 1.0],
      [ 0.0, -1.0,  0.0],
    ]
    obj_data['light'] = data
    return True

# Paste object data of clipboard to Modo object
def paste(clip, obj_data):
    # setup the item to be pasted
    if setup_item(clip, obj_data) >= 0:
        return

    print(f"** paste item {clip.item.Name()} {clip.item.Type()} **")
    chanWrite = clip.scene.chanWrite
    modo_item = modo.Item(clip.item)

    type = obj_data.get('type', 'SUN')

    # Light Color
    if 'color' in obj_data:
        r, g, b = obj_data.get('color')
        chanWrite.Double(modo_item, modo_item.ChannelLookup(lx.symbol.sICHAN_LIGHTMATERIAL_LIGHTCOL+".R"), r)
        chanWrite.Double(modo_item, modo_item.ChannelLookup(lx.symbol.sICHAN_LIGHTMATERIAL_LIGHTCOL+".G"), g)
        chanWrite.Double(modo_item, modo_item.ChannelLookup(lx.symbol.sICHAN_LIGHTMATERIAL_LIGHTCOL+".B"), b)
    # Spot Size
    if 'spot_size' in obj_data:
        cone = obj_data.get('spot_size')
        if type == 'SPOT':
            chanWrite.Double(modo_item, modo_item.ChannelLookup(lx.symbol.sICHAN_SPOTLIGHT_CONE), cone)
            if 'spot_blend' in obj_data:
                softEdge = (1.0 - obj_data.get('spot_blend')) * cone
                chanWrite.Double(modo_item, modo_item.ChannelLookup(lx.symbol.sICHAN_SPOTLIGHT_EDGE), softEdge)
    # Shadow Soft Size
    if 'shadow_soft_size' in obj_data:
        value = obj_data.get('shadow_soft_size')
        if type == 'POINT':
            chanWrite.Double(modo_item, modo_item.ChannelLookup(lx.symbol.sICHAN_POINTLIGHT_RADIUS), value)
        if type == 'SUN':
            chanWrite.Double(modo_item, modo_item.ChannelLookup(lx.symbol.sICHAN_SUNLIGHT_RADIUS), value)
    # Angle
    if 'angle' in obj_data:
        value = obj_data.get('angle')
        if type == 'SUN':
            chanWrite.Double(modo_item, modo_item.ChannelLookup(lx.symbol.sICHAN_SUNLIGHT_SPREAD), value)
    # Shape
    if 'shape' in obj_data:
        value = obj_data.get('shape')
        if type == 'AREA':
            shape = 1 if value == 'ELLIPSE' else 0
            chanWrite.Integer(modo_item, modo_item.ChannelLookup(lx.symbol.LXsICHAN_AREALIGHT_SHAPE), shape)
    # Energy
    if 'energy' in obj_data:
        value = obj_data.get('energy') / 40.0
        chanWrite.Double(modo_item, modo_item.ChannelLookup(lx.symbol.sICHAN_LIGHT_RADIANCE), value)


# setup the item to be pasted
def setup_item(clip, obj_data):
    if clip.import_transform:
        yt_xfrm.set_matrix_world(clip, obj_data)

    linked_index = obj_data.get('linked_index', -1)
    name = obj_data.get('name', 'Light')
    type = obj_data.get('type', 'SUN')
    if type == 'POINT':
        itype = c.POINTLIGHT_TYPE
    elif type == 'SPOT':
        itype = c.SPOTLIGHT_TYPE
    elif type == 'AREA':
        itype = c.AREALIGHT_TYPE
    else:
        itype = c.SUNLIGHT_TYPE

    # コピー元のオブジェクトを検索する
    clip.source_item = clip.lookup_item(name, lx.symbol.sITYPE_LIGHT)

    inst_item = clip.get_indexed_item(linked_index)
    print(f"setup_item: {name} new_obj {clip.new_obj} dup_obj {clip.dup_obj} source_item {clip.source_item} inst_item {inst_item}")
    if clip.new_obj == True or clip.source_item is None or inst_item is not None:
        if inst_item is not None:
            clip.item = clip.scene.duplicateItem(inst_item, instance=True)
        else:
            clip.item = clip.scene.addItem(itype, name=name)
    else:
        clip.item = clip.source_item
    clip.scene.select(clip.item)

    # オブジェクトリストに追加
    print(f"Add item {clip.item.name} to items list {len(clip.items)}")
    clip.items.append(clip.item)

    # トランスフォームデータを新しいオブジェクトにコピーする
    if clip.import_transform:
        yt_xfrm.set_object_transform(clip, obj_data)

    return linked_index