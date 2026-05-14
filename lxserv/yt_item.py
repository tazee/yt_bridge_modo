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

import yt_item_mesh
import yt_item_curve
import yt_item_camera
import yt_item_light
import yt_item_locator
import yt_item_skeleton
import yt_item_trisurf
import yt_animation
import yt_xfrm

# Copy Modo item into clipboard
def copy(clip, item, curve=False):
    clip.item = item
    order = clip.getRotOrder()

    # check locator animation
    use_skeleton = True

    if item.isAnInstance:
        modo_item = modo.LocatorSuperType(item)
    elif clip.itemTypeTest(item, lx.symbol.sITYPE_MESH):
        modo_item = modo.Mesh(item)
    elif clip.itemTypeTest(item, lx.symbol.sITYPE_CAMERA):
        modo_item = modo.Camera(item)
    elif clip.itemTypeTest(item, lx.symbol.sITYPE_LIGHT):
        modo_item = modo.Light(item)
    elif clip.itemTypeTest(item, lx.symbol.sITYPE_GROUPLOCATOR):
        modo_item = modo.LocatorSuperType(item)
    elif clip.itemTypeTest(item, lx.symbol.sITYPE_LOCATOR):
        modo_item = modo.LocatorSuperType(item)
        if use_skeleton:
            if clip.is_skeleton_child(item):
                return None
    elif clip.itemTypeTest(item, lx.symbol.sITYPE_TRISURF):
        modo_item = modo.LocatorSuperType(item)
    else:
        print(f"Unsupported item type: {clip.itemType(item)}")
        return None

    pos, scl, rot, order = yt_xfrm.get_item_transform(clip, modo_item)
    quat = modo.Quaternion()
    quat.fromMatrix4(modo.Matrix4().fromEuler(rot,order))

    obj_data = {
        'name': clip.item.name,
        'type': '',
        'object_transform': {
            'translation': [pos[0], pos[1], pos[2]],
            'rotation_euler': [rot[0], rot[1], rot[2], order],
            'rotation_quat': [quat[3], quat[0], quat[1], quat[2]],
            'scale': [scl[0], scl[1], scl[2]]
        },
    }

    clip.item = item

    if item.isAnInstance:
        graph = item.itemGraph('source')
        inst_source = None
        for source in graph.forward():
            source = modo.Item(source)
            if clip.itemTypeTest(source, lx.symbol.sITYPE_MESH):
                obj_data['type'] = 'MESH'
            elif clip.itemTypeTest(source, lx.symbol.sITYPE_TRISURF):
                obj_data['type'] = 'MESH'
            elif clip.itemTypeTest(source, lx.symbol.sITYPE_CAMERA):
                obj_data['type'] = 'CAMERA'
            elif clip.itemTypeTest(source, lx.symbol.sITYPE_LIGHT):
                obj_data['type'] = 'LIGHT'
            elif clip.itemTypeTest(source, lx.symbol.sITYPE_LOCATOR) and clip.is_skeleton_root(source):
                obj_data['type'] = 'ARMATURE'
            else:
                obj_data['type'] = 'EMPTY'
            index = clip.items.index(source) if source in clip.items else -1
            print(f"Instance [{index}] source {source.name} item {item.name} {obj_data['type']}")
            if index >= 0:
                obj_data['linked_index'] = index
                return obj_data
            else:
                inst_source = source
                break
        if inst_source is None:
            return None
        else:
            clip.item = inst_source

    result = False

    if clip.itemTypeTest(clip.item, lx.symbol.sITYPE_MESH):
        if curve:
            result = yt_item_curve.copy(clip, obj_data)
        else:
            result = yt_item_mesh.copy(clip, obj_data)
    elif clip.itemTypeTest(clip.item, lx.symbol.sITYPE_TRISURF):
        result = yt_item_trisurf.copy(clip, obj_data)
    elif clip.itemTypeTest(clip.item, lx.symbol.sITYPE_CAMERA):
        result = yt_item_camera.copy(clip, obj_data)
    elif clip.itemTypeTest(clip.item, lx.symbol.sITYPE_LIGHT):
        result = yt_item_light.copy(clip, obj_data)
    elif clip.itemTypeTest(clip.item, lx.symbol.sITYPE_GROUPLOCATOR):
        result = yt_item_locator.copy(clip, obj_data)
    elif clip.itemTypeTest(clip.item, lx.symbol.sITYPE_LOCATOR):
        if use_skeleton:
            if clip.is_skeleton_root(clip.item):
                result = yt_item_skeleton.copy(clip, obj_data)
            else:
                result = yt_item_locator.copy(clip, obj_data)
        else:
            result = yt_item_locator.copy(clip, obj_data)

    clip.item = item

    if result == False:
        return None

    if obj_data['type'] == '':
        obj_data['type'] = 'EMPTY'

    if clip.export_animation:
        yt_animation.copy(clip, obj_data)

    return obj_data

# Paste object data of clipboard to Modo object
def paste(clip, obj_data):
    clip.coord = clip.data.get('metadata', {}).get('coordinate_system', '').lower()
    clip.unit_scale = float(clip.data.get('metadata', {}).get('unit_scale', 1.0))
    clip.base_dir = clip.data.get('metadata', {}).get('custom', {}).get('base_dir', None)
    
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

    if clip.import_animation:
        yt_animation.paste(clip, obj_data)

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
    for i, obj_data in enumerate(clip.data.get('objects', [])):
        parent_index = obj_data.get('parent', None)
        if parent_index is not None and parent_index != i:
            parent_data = clip.data['objects'][parent_index]
            parent_name = parent_data.get('name', '')
            for item in clip.items:
                modo_item = modo.Item(item)
                if modo_item.name == parent_name:
                    clip.items[i].setParent(newParent=item)
                    break

def get_armature_source(clip, obj_data, name):
    source_item = clip.lookup_item(name, lx.symbol.sITYPE_LOCATOR)
    if source_item is not None:
        return source_item
    bones = obj_data.get('armature', {}).get('bones', {})
    for bone_name, bone_data in bones.items():
        parent = bone_data.get('parent', None)
        if parent is None:
            return clip.lookup_item(bone_name, lx.symbol.sITYPE_LOCATOR)
    return None

# Duplicate objects
def duplicate(clip, objects):
    items = {}
    for obj_data in objects:
        type = obj_data.get('type', '')
        name = obj_data.get('name', '')
        if type not in clip.import_types:
            continue
        source_item = None
        if type == 'MESH':
            source_item = clip.lookup_item(name, lx.symbol.sITYPE_MESH)
        elif type == 'CURVE':
            source_item = clip.lookup_item(name, lx.symbol.sITYPE_MESH)
        elif type == 'CAMERA':
            source_item = clip.lookup_item(name, lx.symbol.sITYPE_CAMERA)
        elif type == 'LIGHT':
            source_item = clip.lookup_item(name, lx.symbol.sITYPE_LIGHT)
        elif type == 'EMPTY':
            source_item = clip.lookup_item(name, lx.symbol.sITYPE_LOCATOR)
        elif type == 'ARMATURE':
            source_item = get_armature_source(clip, obj_data, name)
            if source_item is not None:
                name = source_item.name
        else:
            continue
        if source_item is None:
            continue
        dupl_item = clip.scene.duplicateItem(source_item)
        items[name] = (source_item, dupl_item)
        if type == 'ARMATURE':
            children = source_item.children(recursive=True, itemType=c.LOCATOR_TYPE)
            for child in children:
                name = child.name
                dupl_item = clip.scene.duplicateItem(child)
                items[name] = (child, dupl_item)

    for name, (source_item, dupl_item) in items.items():
        if source_item.parent is not None:
            parent_name = source_item.parent.name
            if parent_name in items:
                dupl_parent_item = items[parent_name][1]
                dupl_item.setParent(newParent=dupl_parent_item)
            else:
                dupl_item.setParent(newParent=source_item.parent)

    for _, (source_item, dupl_item) in items.items():
        if dupl_item.parent is None:
            lx.eval('layer.setVisibility %s 0' % dupl_item.Ident())

def get_instance_sources(clip):
    sources = []
    for item in clip.scene.items():
        modo_item = modo.Item(item)
        if modo_item.isAnInstance:
            graph = item.itemGraph(lx.symbol.sGRAPH_SOURCE)
            for source in graph.forward():
                source = modo.Item(source)
                sources.append(source)
        if clip.itemTypeTest(modo_item, lx.symbol.sITYPE_REPLICATOR):
            get_replicator_sources(clip, item, sources)
    sources = list(set(sources))
    for i in range(len(sources)):
        item = sources[i]
        while item.parent is not None:
            item = item.parent
            sources.append(item)
    sources = list(set(sources))
    return sources

def get_replicator_sources(clip, replicatorItem, sources):
    chanRead = clip.scene.chanRead
    items = []
    graph = replicatorItem.itemGraph(lx.symbol.sGRAPH_PARTICLE)
    for proto in graph.forward():
        items.append(modo.Item(proto))
    hierarchy = chanRead.Value(replicatorItem, replicatorItem.ChannelLookup('hierarchy'))
    while True:
        if len(items) == 0:
            break
        item = modo.Item(items.pop(0))
        if item in sources:
            continue
        if item.type == lx.symbol.sITYPE_GROUP:
            group_items = modo.Group(item).items
            items.extend(group_items)
        else:
            sources.append(item)
            if hierarchy == True:
                children = item.children(recursive=False)
                items.extend(children)