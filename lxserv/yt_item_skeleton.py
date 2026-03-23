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
import lxu
import modo
from math import cos, sin

import modo.constants as c

import yt_xfrm

# Copy Modo item into clipboard
def copy(clip, obj_data):
    chanRead = clip.scene.chanRead
    modo_item = modo.Locator(clip.item)

    chanRead = clip.scene.chanRead

    #locator = lx.object.Locator(clip.item)
    #print(f"modo_item {modo_item.name} locator {locator}")
    #M = locator.WorldTransform4(chanRead)
    valObj = chanRead.Value(modo_item, modo_item.ChannelLookup('wposMatrix'))
    M4 = lxu.object.Matrix(valObj)
    M = M4.Get4()
    m4 = modo.Matrix4(M)
    m4Inv = m4.inverted()

    if clip.is_joint_root(clip.item):
        obj_data['name'] = 'Armature_' + modo_item.name

    data = {}

    # armature header
    data['armature'] = {}
    data['armature']['name'] = obj_data['name']
    data['armature']['display_type'] = 'OCTAHEDRAL'
    data['armature']['use_mirror_x'] = False
    data['armature']['show_axes'] = False

    items = {}
    items[modo_item.name] = modo_item

    bones = {}

    # add root bone when the root item is root bone
    if clip.is_joint_root(clip.item):
        bone = {}
        bone['edit'] = {}
        bone['edit']['head'] = [0.0, 0.0, 0.0]
        bone['edit']['tail'] = [0.0, 0.0, 0.0]
        bone['edit']['roll'] = 0.0
        bone['edit']['use_connect'] = False
        #bone['edit']['head_radius'] = chanRead.Value(modo_item, modo_item.ChannelLookup('isRadius')) * 10.0
        #bone['edit']['tail_radius'] = bone['edit']['head_radius']
        bones[modo_item.name] = bone

    children = modo_item.children(recursive=True, itemType=c.LOCATOR_TYPE)
    for child in children:
        #locator = lx.object.Locator(child)
        #M = locator.WorldTransform4(chanRead)
        valObj = chanRead.Value(child, child.ChannelLookup('wposMatrix'))
        M4 = lxu.object.Matrix(valObj)
        M = M4.Get4()
        pos = modo.Matrix4._matrix_vectorMultiply(m4Inv, modo.Matrix4(M).position)
        #print(f"child {child.name} local {modo.Matrix4(M).position} world {pos}")
        bone = {}
        bone['edit'] = {}
        bone['edit']['head'] = [pos.x, pos.y, pos.z]
        bone['edit']['tail'] = [0.0, 0.0, 0.0]
        bone['edit']['roll'] = 0.0
        bone['edit']['use_connect'] = False
        #bone['edit']['head_radius'] = chanRead.Value(child, child.ChannelLookup('isRadius')) * 10.0
        #bone['edit']['tail_radius'] = bone['edit']['head_radius']
        bones[child.name] = bone
        items[child.name] = child

    child_table = {}
    for bone_name, item in items.items():
        parent = item.parent
        if parent is None:
            continue
        if parent.name not in child_table:
            child_table[parent.name] = []
        child_table[parent.name].append(bone_name)

    # add tail position
    for bone_name, bone_data in bones.items():
        if bone_name not in items:
            continue
        item = items[bone_name]
        edit = bone_data.get('edit', {})
        if item.parent is not None:
            parent_name = item.parent.name
            if clip.is_joint(item.parent):
                bone_data['parent'] = parent_name
        names = get_bone_weight(clip, item)
        if names is not None:
            bone_data['vertex_group'] = {}
            bone_data['vertex_group']['object'] = names[0]
            bone_data['vertex_group']['name'] = names[1]

        if bone_name in child_table:
            if len(child_table[bone_name]) == 1:
                child_name = child_table[bone_name][0]
                child_data = bones[child_name]
                child_edit = child_data.get('edit', {})
                child_edit['use_connect'] = True
                edit['tail'] = child_edit.get('head', [0.0, 0.0, 0.0])
            elif len(child_table[bone_name]) > 1:
                n = len(child_table[bone_name])
                #tail = modo.Vector3([0.0, 0.0, 0.0])
                for i in range(n):
                    child_name = child_table[bone_name][i]
                    child_data = bones[child_name]
                    child_edit = child_data.get('edit', {})
                    child_edit['use_connect'] = False
                    #head = modo.Vector3(child_edit.get('head', [0.0, 0.0, 0.0]))
                    #tail += head
                #edit['tail'] = [tail[0] / n, tail[1] / n, tail[2] / n]
                child_name = child_table[bone_name][n-1]
                child_data = bones[child_name]
                child_edit = child_data.get('edit', {})
                edit['tail'] = child_edit.get('head', [0.0, 0.0, 0.0])
            #print(f"bone_name {bone_name} tail {edit['tail']}")



    # remove tail bones
    for bone_name, item in items.items():
        if bone_is_tail(bones, bone_name):
            del bones[bone_name]

    data['bones'] = bones
    obj_data['type'] = 'ARMATURE'
    obj_data['armature'] = data
    return True

# Paste object data of clipboard to Modo object
def paste(clip, obj_data):
    # setup the item to be pasted
    if setup_item(clip, obj_data) >= 0:
        return

    chanWrite = clip.scene.chanWrite

    clip.coord = clip.data.get('metadata', {}).get('coordinate_system', '').lower()
    clip.unit_scale = float(clip.data.get('metadata', {}).get('unit_scale', 1.0))

    bone_items = {}
    armature = obj_data.get('armature', [])
    bones = armature.get('bones', [])
    print(f"Armature {clip.item.name} bones {len(bones)}")
    if len(bones) == 0:
        return None

    # add joint locator items
    for bone_name, bone_data in bones.items():
        item = add_jointLocator(clip, bone_name)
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
            item = add_tailJointLocator(clip, bones, bone_name)
            pos = get_tail_position(clip, bones, bone_name)
            item.position.set(pos)
            rad = get_tail_radius(bone_data)
            chanWrite.Double(item, item.ChannelLookup('isRadius'), rad)
            parent = bone_items[bone_name]
            item.setParent(newParent=parent)

    # set item transform to the root joints
    if clip.import_transform:
        for bone_name, item in bone_items.items():
            if item == clip.item:
                continue
            if item.parent is None:
                item.setParent(newParent=clip.item)

# get the parent name of the given bone
def get_item_parent(bones, bone_name):
    bone_data = bones.get(bone_name, {})
    parent = bone_data.get('parent', None)
    return parent

# return True if the given bone is the tail of chain
def bone_is_tail(bones, bone_name):
    if bone_name not in bones:
        return False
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
    #if 'head_radius' in edit:
    #    return edit['head_radius'] * 0.1
    if 'head' in edit and 'tail' in edit:
        head = edit['head']
        tail = edit['tail']
        vec = modo.Vector3(tail) - modo.Vector3(head)
        return vec.length() * 0.05
    return 0.25

def get_tail_radius(bone_data):
    edit = bone_data.get('edit', {})
    #if 'tail_radius' in edit:
    #    return edit['tail_radius'] * 0.1
    if 'head' in edit and 'tail' in edit:
        head = edit['head']
        tail = edit['tail']
        vec = modo.Vector3(tail) - modo.Vector3(head)
        return vec.length() * 0.05
    return 0.25

def clear_item_xfrms(item):
    if item is not None:
        graph = item.itemGraph(lx.symbol.sGRAPH_XFRMCORE)
        for xfrm in graph.reverse():
            try:
                modo.TransformItem(xfrm).clear()
            except Exception:
                pass
        item.setParent(newParent=None)

def get_a_child_item(item):
    children = item.children(recursive=False, itemType=c.LOCATOR_TYPE)
    if len(children) > 0:
        return children[0]
    return None

def add_jointLocator(clip, name):
    item = None
    if clip.new_obj == False:
        item = clip.lookup_item(name, lx.symbol.sITYPE_LOCATOR)
        clear_item_xfrms(item)
    if item is None:
        item = clip.scene.addJointLocator(name)
    return item

def add_tailJointLocator(clip, bones, bone_name):
    item = None
    if clip.new_obj == False:
        parent = clip.lookup_item(bone_name, lx.symbol.sITYPE_LOCATOR)
        if parent is not None:
            item = get_a_child_item(parent)
            if item is not None:
                clear_item_xfrms(item)
    if item is None:
        item = clip.scene.addJointLocator(bone_name + '_tail')
    return item

# setup the item to be pasted
def setup_item(clip, obj_data):
    if clip.import_transform:
        yt_xfrm.set_matrix_world(clip, obj_data)

    linked_index = obj_data.get('linked_index', -1)
    name = obj_data.get('name', 'Armature')

    # コピー元のオブジェクトを検索する
    clip.source_item = clip.lookup_item(name, lx.symbol.sITYPE_LOCATOR)

    inst_item = clip.get_indexed_item(linked_index)
    print(f"setup_item: {name} new_obj {clip.new_obj} dup_obj {clip.dup_obj} source_item {clip.source_item} inst_item {inst_item}")
    if clip.new_obj == True or clip.source_item is None or inst_item is not None:
        if inst_item is not None:
            clip.item = clip.scene.duplicateItem(inst_item, instance=True)
        else:
            clip.item = clip.scene.addItem(c.LOCATOR_TYPE, name=name)
            clip.item.setTag('ARMA', name)
    else:
        clip.item = clip.source_item
    clip.scene.select(clip.item)

    # オブジェクトリストに追加
    clip.items.append(clip.item)

    # トランスフォームデータを新しいオブジェクトにコピーする
    if clip.import_transform:
        yt_xfrm.set_object_transform(clip, obj_data)

    return linked_index

def get_bone_weight(clip, bone_item):
    graph = bone_item.itemGraph(lx.symbol.sGRAPH_DEFORMERS)
    for deformer in graph.forward():
        if deformer.type != lx.symbol.sITYPE_GENINFLUENCE:
            continue
        if modo.Deformer(deformer).numMeshes > 0:
            meshes = modo.Deformer(deformer).meshes
            mesh_name = meshes[0].name
        else:
            return None
        chanRead = clip.scene.chanRead
        type = chanRead.Integer(deformer, deformer.ChannelLookup('type'))
        name = chanRead.String(deformer, deformer.ChannelLookup('name'))
        weight_name = clip.vmap_name(name)
        # Type: Weight Map = 1
        if type == 1:
            return mesh_name, weight_name
    return None
