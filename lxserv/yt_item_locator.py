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

import modo.constants as c

import yt_xfrm

# Copy Modo item into clipboard
def copy(clip, obj_data):
    obj_data['type'] = 'EMPTY'
    vec_min = modo.Vector3(clip.bounding_box[0])
    vec_max = modo.Vector3(clip.bounding_box[1])
    display_size = (vec_max - vec_min).length() * 0.01
    if display_size == 0.0:
        return
    data = {
        'empty_display_size': display_size
    }
    obj_data['empty'] = data

    return True

# Paste object data of clipboard to Modo object
def paste(clip, obj_data):
    # setup the item to be pasted
    setup_item(clip, obj_data)

# setup the item to be pasted
def setup_item(clip, obj_data):
    if clip.import_transform:
        yt_xfrm.set_matrix_world(clip, obj_data)

    linked_index = obj_data.get('linked_index', -1)
    name = obj_data.get('name', 'Empty')

    # コピー元のオブジェクトを検索する
    clip.source_item = clip.lookup_item(name, lx.symbol.sITYPE_LOCATOR)

    inst_item = clip.get_indexed_item(linked_index)
    print(f"setup_item: {name} new_obj {clip.new_obj} dup_obj {clip.dup_obj} source_item {clip.source_item} inst_item {inst_item}")
    if clip.new_obj == True or clip.source_item is None or inst_item is not None:
        if inst_item is not None:
            clip.item = clip.scene.duplicateItem(inst_item, instance=True)
        else:
            clip.item = clip.scene.addItem(c.LOCATOR_TYPE, name=name)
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
