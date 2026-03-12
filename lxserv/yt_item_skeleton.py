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

from operator import le
from pydoc import cli

import lx
import modo
from math import cos, sin

import modo.constants as c

import yt_xfrm

# Copy Modo item into clipboard
def copy(clip, obj_data):
    obj_data['type'] = 'ARMATURE'

# Paste object data of clipboard to Modo object
def paste(clip, obj_data):
    # setup the item to be pasted
    setup_item(clip, obj_data)

    chanWrite = clip.scene.chanWrite

    clip.coord = clip.data.get('metadata', {}).get('coordinate_system', '').lower()
    clip.unit_scale = float(clip.data.get('metadata', {}).get('unit_scale', 1.0))

    bone_items = {}
    armature = obj_data.get('armature', [])
    bones = armature.get('bones', [])
    print(f"bones {len(bones)}")
    if len(bones) == 0:
        return None

    # add joint locator items
    for bone_name, bone_data in bones.items():
        item = clip.scene.addJointLocator(bone_name)
        rad = get_head_radius(bone_data)
        chanWrite.Double(item, item.ChannelLookup('isRadius'), rad)
        bone_items[bone_name] = item

    # parenting joint locator items
    for bone_name, _ in bones.items():
        item = bone_items[bone_name]
        pos = get_head_position(clip, bones, bone_name)
        item.position.set(pos)
        parent_name = get_item_parent(bones, bone_name)
        if parent_name is not None:
            parent = bone_items[parent_name]
            item.setParent(newParent=parent)

    # add tail locator at the tail of chain
    for bone_name, _ in bones.items():
        if bone_is_tail(bones, bone_name):
            tail_name = bone_name + '_tail'
            item = clip.scene.addJointLocator(tail_name)
            pos = get_tail_position(clip, bones, bone_name)
            item.position.set(pos)
            rad = get_tail_radius(bone_data)
            chanWrite.Double(item, item.ChannelLookup('isRadius'), rad)
            parent = bone_items[bone_name]
            item.setParent(newParent=parent)

    # set item transform to the root joints
    if clip.import_transform:
        for bone_name, item in bone_items.items():
            if item.parent is None:
                item.setParent(newParent=clip.item)

# get the parent name of the given bone
def get_item_parent(bones, bone_name):
    bone_data = bones.get(bone_name, {})
    parent = bone_data.get('parent', None)
    return parent

# return True if the given bone is the tail of chain
def bone_is_tail(bones, bone_name):
    for name, data in bones.items():
        parent = data.get('parent', None)
        if parent == bone_name:
            return False
    return True

# get the relative head position of the given bone
def get_head_position(clip, bones, bone_name):
    bone_data = bones.get(bone_name, {})
    parent = bone_data.get('parent', None)
    edit = bone_data.get('edit', {})
    head = edit.get('head', [0.0, 0.0, 0.0])
    pos = yt_xfrm.convert_vector_from_coord(head, clip.coord)
    if parent is not None:
        parent_data = bones.get(parent, {})
        edit = parent_data.get('edit', {})
        head = edit.get('head', [0.0, 0.0, 0.0])
        parent_pos = yt_xfrm.convert_vector_from_coord(head, clip.coord)
        pos = pos - parent_pos
    return pos

# get the relative tail position of the tail bone
def get_tail_position(clip, bones, bone_name):
    bone_data = bones.get(bone_name, {})
    edit = bone_data.get('edit', {})
    head = edit.get('head', [0.0, 0.0, 0.0])
    tail = edit.get('tail', [0.0, 0.0, 0.0])
    head_pos = yt_xfrm.convert_vector_from_coord(head, clip.coord)
    tail_pos = yt_xfrm.convert_vector_from_coord(tail, clip.coord)
    return tail_pos - head_pos

def get_head_radius(bone_data):
    edit = bone_data.get('edit', {})
    if 'head_radius' in edit:
        return edit['head_radius'] * 0.1
    if 'head' in edit and 'tail' in edit:
        head = edit['head']
        tail = edit['tail']
        vec = modo.Vector3(tail) - modo.Vector3(head)
        return vec.length() * 0.05
    return 0.25

def get_tail_radius(bone_data):
    edit = bone_data.get('edit', {})
    if 'tail_radius' in edit:
        return edit['tail_radius'] * 0.1
    if 'head' in edit and 'tail' in edit:
        head = edit['head']
        tail = edit['tail']
        vec = modo.Vector3(tail) - modo.Vector3(head)
        return vec.length() * 0.05
    return 0.25

# setup the item to be pasted
def setup_item(clip, obj_data):
    if clip.import_transform:
        yt_xfrm.set_matrix_world(clip, obj_data)

    linked_index = obj_data.get('linked_index', -1)
    name = obj_data.get('name', 'Armature')

    # コピー元のオブジェクトを検索する
    clip.source_item = clip.lookup_item(name, lx.symbol.sITYPE_LOCATOR)

    if clip.new_obj == True or clip.source_item is None:
        clip.item = clip.scene.addItem(c.LOCATOR_TYPE, name=name)
        clip.setTag('ARMATURE', name)
        clip.scene.select(clip.item)
    else:
        clip.item = clip.source_item
        if clip.dup_obj:
            clip.scene.duplicateItem(clip.item)
            children = clip.item.children(recursive=True, itemType=c.LOCATOR_TYPE)
            for child in children:
                clip.scene.duplicateItem(child)

    # オブジェクトリストに追加
    clip.items.append(clip.item)

    # トランスフォームデータを新しいオブジェクトにコピーする
    if clip.import_transform:
        yt_xfrm.set_object_transform(clip, obj_data)

    return linked_index
