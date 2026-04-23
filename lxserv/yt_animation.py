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

from ast import mod
from math import pi

import lx
import lxu
import modo
import yt_xfrm

# Copy Modo item into clipboard
def copy(clip, obj_data):
    try:
        frame_start, frame_end = clip.scene.sceneRange
    except Exception as e:
        print(f"Error occurred while exporting samples: {e}")
        return None

    modo_item = modo.LocatorSuperType(clip.item)

    animation = {
        'fps': clip.scene.fps,
        'frame_start': frame_start,
        'frame_end': frame_end,
        'fcurves': [],
    }

    # don't export animation for armature object if the root is skeleton root
    if obj_data['type'] == 'ARMATURE' and clip.is_skeleton_root(clip.item):
        is_pos = False
        is_rot = False
        is_scl = False
    else:
        is_pos = position_is_animated(clip.item)
        is_rot = rotation_is_animated(clip.item)
        is_scl = scale_is_animated(clip.item)

    #print(f"copy: item {clip.item.name} is_pos {is_pos} is_rot {is_rot} is_scl {is_scl}")
    '''
    if 'mixa' in modo_item.name:
        for transform in modo_item.transforms:
            if transform.x.isAnimated or transform.y.isAnimated or transform.z.isAnimated:
                print(f"Item {modo_item.name}")
                print(f"-- transform {transform.name} {transform.type}")
                if transform.type == 'rotation':
                    chanRead = clip.scene.chanWrite
                    ix = transform.ChannelLookup('rot.X')
                    iy = transform.ChannelLookup('rot.Y')
                    iz = transform.ChannelLookup('rot.Z')
                    print(f"ix {ix} iy {iy} iz {iz} IsBaked {chanRead.IsBaked(transform, ix)} {chanRead.IsBaked(transform, iy)} {chanRead.IsBaked(transform, iz)}")
                    try:
                        print(f"rot.X {chanRead.BakedSamples(transform, ix)}")
                        print(f"rot.Y {chanRead.BakedSamples(transform, iy)}")
                        print(f"rot.Z {chanRead.BakedSamples(transform, iz)}")
                    except:
                        pass
                    #print(f"   {len(transform.x.envelope.keyframes)} {len(transform.y.envelope.keyframes)} {len(transform.z.envelope.keyframes)}") 
            return None
    '''

    if is_pos:
        export_keyframes(clip, animation, modo_item, 'location')
    if is_rot:
        export_keyframes(clip, animation, modo_item, 'rotation_euler')
        #export_keyframes(clip, basis, animation, modo_item, 'rotation_quaternion')
    if is_scl:
        export_keyframes(clip, animation, modo_item, 'scale')

    #if obj_data['type'] == 'ARMATURE':
    #    export_bones(clip, animation, modo_item)

    if len(animation['fcurves']) == 0:
        return None

    obj_data['animation'] = animation

def get_transform_item(clip, type, name):
    modo_item = modo.LocatorSuperType(clip.item)
    for transform in modo_item.transforms:
        if transform.type == type and name.lower() in transform.name.lower():
            return transform
    return None

def get_fcurve(animation, channel, array_index):
    for fcurve in animation.get('fcurves', []):
        if fcurve.get('channel', '') == channel and fcurve.get('array_index', -1) == array_index:
            return fcurve
    return None

def export_keyframes(clip, animation, item, channel):
    fcurve = get_fcurve(animation, channel, -1)
    if fcurve is None:
        fcurve = {
            'channel': channel,
            'data_path': channel,
            'array_index': -1,
            'keyframes': []
        }
        animation['fcurves'].append(fcurve)
    frames = get_envelope_frames(clip, item)
    for frame in frames:
        time = frame / clip.scene.fps
        if channel == 'rotation_euler':
            vec, order = yt_xfrm.get_item_rotation(clip, item, time=time)
            fcurve['rotation_order'] = order
        elif channel == 'rotation_quaternion':
            quat = yt_xfrm.get_item_quaternion(clip, item, time=time)
            vec = [quat[3], quat[0], quat[1], quat[2]]
        elif channel == 'scale':
            vec = yt_xfrm.get_item_scale(clip, item, time=time)
        else:
            vec = yt_xfrm.get_item_position(clip, item, time=time)
        key = {
            'frame': frame,
            'value': list(vec)
        }
        fcurve['keyframes'].append(key)

# Export transform keyframes to fcurves
def export_transform(clip, animation, transform, channel, gang):
    # Export keyframes by baking them or per (x,y,z) channels without basis
    if gang == True:
        fcurve = {
            'channel': channel,
            'data_path': channel,
            'array_index': -1,
            'keyframes': []
        }
        rotation_order = clip.getRotOrder()
        if transform.type == 'rotation':
            order = transform.channel('order')
            if order is not None:
                rotation_order = order.get().upper()
                fcurve['rotation_order'] = rotation_order
        frames = get_envelope_frames1(clip, transform)
        for frame in frames:
            time = frame / clip.scene.fps
            vec = transform.get(time=time)
            if channel == 'rotation_quaternion':
                quat = modo.Quaternion()
                quat.fromMatrix4(modo.Matrix4().fromEuler(vec, rotation_order))
                vec = [quat[3], quat[0], quat[1], quat[2]]
            key = {
                'frame': frame,
                'value': list(vec)
            }
            fcurve['keyframes'].append(key)
        animation['fcurves'].append(fcurve)

    # Export keyframes per channels
    else:
        xfrms = [transform.x, transform.y, transform.z]
        for i in range(3):
            keyframes = get_keyframes(clip, get_evenvelope(xfrms[i]))
            if keyframes is not None:
                fcurve = {
                    'channel': channel,
                    'data_path': channel,
                    'array_index': i,
                    'keyframes': keyframes
                }
                if transform.type == 'rotation':
                    order = transform.channel('order')
                    if order is not None:
                        rotation_order = order.get().upper()
                        fcurve['rotation_order'] = rotation_order
                animation['fcurves'].append(fcurve)

def is_joint_root(clip, obj_data):
    if obj_data['type'] != 'ARMATURE':
        return False
    if len(clip.bone_items) > 0:
        if clip.bone_items[0] == clip.item:
            return True
    return False

def get_bone_item(clip, bone_name):
    for item in clip.bone_items:
        if item.name == bone_name:
            return item
    return None

def get_envelope_frames(clip, items):
    if clip.bake_keyframes:
        frame_start, frame_end = clip.scene.sceneRange
        return [frame for frame in range(frame_start, frame_end + 1)]
    else:
        frames = set()
        if items is None:
            return []
        for item in items:
            for transform in item.transforms:
                try:
                    envelopes = [
                        get_evenvelope(transform.x),
                        get_evenvelope(transform.y),
                        get_evenvelope(transform.z)
                    ]
                except Exception as e:
                    pass
                for envelope in envelopes:
                    if envelope is not None:
                        for time, value in envelope.keyframes:
                            frames.add(int(time * clip.scene.fps))
        return sorted(list(frames))

def get_envelope_frames1(clip, transform):
    if clip.bake_keyframes:
        frame_start, frame_end = clip.scene.sceneRange
        return [frame for frame in range(frame_start, frame_end + 1)]
    else:
        frames = set()
        if transform is None:
            return []
        try:
            envelopes = [
                get_evenvelope(transform.x),
                get_evenvelope(transform.y),
                get_evenvelope(transform.z)
            ]
            for envelope in envelopes:
                if envelope is not None:
                    for time, value in envelope.keyframes:
                        frames.add(int(time * clip.scene.fps))
        except Exception as e:
            pass
        return sorted(list(frames))

def get_evenvelope(transform):
    if transform is None:
        return None
    if transform.isAnimated == False:
        return None
    try:
        envelope = transform.envelope
        return envelope
    except Exception as e:
        return None

def get_keyframes(clip, envelope):
    if envelope is None:
        return None
    keyframes = []
    for time, value in envelope.keyframes:
        frame = int(time * clip.scene.fps)
        key = {
            'frame': frame,
            'value': value
        }
        keyframes.append(key)
    if len(keyframes) == 0:
        return None
    return keyframes

def transform_is_animated(transform):
    return transform.isAnimated

def position_is_animated(item):
    modo_item = modo.LocatorSuperType(item)
    for transform in modo_item.transforms:
        if transform.type == 'translation':
            if transform_is_animated(transform.x):
                return True
            if transform_is_animated(transform.y):
                return True
            if transform_is_animated(transform.z):
                return True
    return False

def rotation_is_animated(item):
    modo_item = modo.LocatorSuperType(item)
    for transform in modo_item.transforms:
        if transform.type == 'rotation':
            if transform_is_animated(transform.x):
                return True
            if transform_is_animated(transform.y):
                return True
            if transform_is_animated(transform.z):
                return True
    return False

def scale_is_animated(item):
    modo_item = modo.LocatorSuperType(item)
    for transform in modo_item.transforms:
        if transform.type == 'scale':
            if transform_is_animated(transform.x):
                return True
            if transform_is_animated(transform.y):
                return True
            if transform_is_animated(transform.z):
                return True
    return False


# Paste object data of clipboard to Modo object
def paste(clip, obj_data):
    if 'animation' not in obj_data:
        return

    animation = obj_data.get('animation', {})
    modo_item = modo.LocatorSuperType(clip.item)
    fps = animation.get('fps', 24)
    fcurves = animation.get('fcurves', [])

    #print(f"PASTE animation {clip.item.name}")

    for fcurve in fcurves:
        channel = fcurve.get('channel', '')
        data_path = fcurve.get('data_path', '')
        index = fcurve.get('array_index', '')
        rotation_order = fcurve.get('rotation_order', clip.getRotOrder())
        #print(f"fcurve channel {channel} data_path {data_path} index {index} rotation_order {rotation_order}")

        # keyframe fcurves
        if channel == data_path:
            if index != -1:
                scale = 1.0
                if 'z_up_rh' in clip.coord.lower():
                    if index == 1:
                        index = 2
                        if channel == 'location':
                            scale = -1.0
                    elif index == 2:
                        index = 1
                elif 'y_up_lh' in clip.coord.lower():
                    if index == 2:
                        if channel == 'location':
                            scale = -1.0
                if channel == 'location':
                    transform = modo_item.position
                    xfrms = [transform.x, transform.y, transform.z]
                    for key in fcurve.get('keyframes', []):
                        frame = key.get('frame', 0)
                        val = key.get('value', 0.0) * scale
                        val *= clip.unit_scale
                        time = frame / fps
                        xfrms[index].set(val, time=time, key=True)
                elif channel == 'rotation_euler':
                    transform = modo_item.rotation
                    xfrms = [transform.x, transform.y, transform.z]
                    for key in fcurve.get('keyframes', []):
                        frame = key.get('frame', 0)
                        val = key.get('value', 0.0)
                        time = frame / fps
                        xfrms[index].set(val, time=time, key=True)
                    order = transform.channel('order')
                    order.set(rotation_order)
                elif channel == 'scale':
                    transform = modo_item.scale
                    xfrms = [transform.x, transform.y, transform.z]
                    for key in fcurve.get('keyframes', []):
                        frame = key.get('frame', 0)
                        val = key.get('value', 0.0)
                        time = frame / fps
                        xfrms[index].set(val, time=time, key=True)
                    
            else:
                if channel == 'location':
                    transform = modo_item.position
                    for key in fcurve.get('keyframes', []):
                        frame = key.get('frame', 0)
                        val = key.get('value', [0.0, 0.0, 0.0])
                        val = yt_xfrm.convert_vector_from_coord(val, clip.coord)
                        val *= clip.unit_scale
                        time = frame / fps
                        transform.set(val, time=time, key=True)
                elif channel == 'rotation_euler':
                    transform = modo_item.rotation
                    for key in fcurve.get('keyframes', []):
                        frame = key.get('frame', 0)
                        val = key.get('value', [0.0, 0.0, 0.0])
                        val = yt_xfrm.convert_rotation_euler(clip, obj_data, val, rotation_order)
                        time = frame / fps
                        transform.set(val, time=time, key=True)
                elif channel == 'rotation_quaternion':
                    transform = modo_item.rotation
                    for key in fcurve.get('keyframes', []):
                        frame = key.get('frame', 0)
                        val = key.get('value', [1.0, 0.0, 0.0, 0.0])
                        w, x, y, z = val
                        quat = modo.Quaternion((x, y, z, w))
                        quat = yt_xfrm.convert_rotation_quat(clip, obj_data, quat)
                        mat3 = quat.toMatrix3()
                        val = mat3.asEuler()
                        time = frame / fps
                        transform.set(val, time=time, key=True)
                elif channel == 'scale':
                    transform = modo_item.scale
                    for key in fcurve.get('keyframes', []):
                        frame = key.get('frame', 0)
                        val = key.get('value', [1.0, 1.0, 1.0])
                        time = frame / fps
                        val = yt_xfrm.convert_scale(clip, obj_data, val)
                        transform.set(val, time=time, key=True)
                elif channel == 'preRotation':
                    transform = get_transform_item(clip, 'rotation', "PreRotation")
                    if transform is None:
                        transform = modo_item.transforms.insert(xfrmType='rotation', placement='pre', name='PreRotation')
                    for key in fcurve.get('keyframes', []):
                        frame = key.get('frame', 0)
                        val = key.get('value', [0.0, 0.0, 0.0])
                        val = yt_xfrm.convert_rotation_euler(clip, obj_data, val, rotation_order)
                        time = frame / fps
                        transform.set(val, time=time, key=True)
                elif channel == 'postRotation':
                    transform = get_transform_item(clip, 'rotation', "PostRotation")
                    if transform is None:
                        transform = modo_item.transforms.insert(xfrmType='rotation', placement='post', name='PostRotation')
                    for key in fcurve.get('keyframes', []):
                        frame = key.get('frame', 0)
                        val = key.get('value', [0.0, 0.0, 0.0])
                        val = yt_xfrm.convert_rotation_euler(clip, obj_data, val, rotation_order)
                        time = frame / fps
                        transform.set(val, time=time, key=True)


# Bone Animation
def export_bones(clip, obj_data, animation, item):
    bone_nodes = {}
    bone_items = []
    for bone_name, tail_name in clip.bone_pairs.items():
        bone_item = get_bone_item(clip, bone_name)
        if bone_item is None:
            continue
        tail_item = get_bone_item(clip, tail_name)
        if tail_item is None:
            continue
        if bone_item not in bone_items:
            bone_items.append(bone_item)
        if tail_item not in bone_items:
            bone_items.append(tail_item)
        rest_local_matrix = yt_xfrm.get_item_local_matrix(clip, bone_item, time=0.0)
        loc, quat, length = yt_xfrm.get_bone_transform(clip, bone_item, tail_item, time=0.0)
        vec = yt_xfrm.get_bone_vector(clip, bone_item, tail_item, time=0.0)
        connected = use_connect(obj_data, bone_name)
        bone_nodes[bone_name] = (bone_item, tail_item, loc, quat, length, rest_local_matrix, connected, vec)
        #print(f"REST   BONE {bone_name} VEC {vec} QUAT {quat} LENGTH {length} connected {connected}")

    frames = get_envelope_frames(clip, bone_items)
    for bone_name, bone_node in bone_nodes.items():
        bone_item, tail_item, rest_position, rest_quat, rest_length, rest_local_matrix, connected, vec = bone_node
        rest_local_inverted = rest_local_matrix.inverted()
        bone_rest_inverted = rest_quat.toMatrix4().asRotateMatrix().inverted()
        rest_length = vec.length()
        rest_vector = vec.normal()
        fcurve_loc = {
            'channel': 'location',
            'data_path': f"pose.bones[\"{bone_name}\"].location",
            'array_index': -1,
            'keyframes': []
        }
        fcurve_rot = {
            'channel': 'rotation_quaternion',
            'data_path': f"pose.bones[\"{bone_name}\"].rotation_quaternion",
            'array_index': -1,
            'keyframes': []
        }
        fcurve_scl = {
            'channel': 'scale',
            'data_path': f"pose.bones[\"{bone_name}\"].scale",
            'array_index': -1,
            'keyframes': []
        }
        for frame in frames:
            time = frame / clip.scene.fps
            #time = 0.0
            loc, quat, length = yt_xfrm.get_bone_transform(clip, bone_item, tail_item, time=time)
            vec = yt_xfrm.get_bone_vector(clip, bone_item, tail_item, time=time)
            target_length = vec.length()
            target_vector = vec.normal()
            print(f"[{frame}] TARGET BONE {bone_name} VEC {vec} REST_VEC {rest_vector} LENGTH {length}")
            target_local_matrix = yt_xfrm.get_item_local_matrix(clip, bone_item, time=time)

            pose = rest_local_inverted * target_local_matrix

            if connected:
                quat = yt_xfrm.vector_rotation(rest_vector, target_vector)
                print(f"quaternion {quat} from pose {pose}")
                key = {
                    'frame': frame,
                    'value': [quat[3], quat[0], quat[1], quat[2]]
                }
                fcurve_rot['keyframes'].append(key.copy())

                scale = target_length / rest_length if rest_length != 0.0 else 1.0
                key = {
                    'frame': frame,
                    'value': [1.0, 1.0, scale]
                }
                #fcurve_scl['keyframes'].append(key.copy())
            else:
                loc = yt_xfrm.mat3_mul_vec3(bone_rest_inverted, pose.position)
                key = {
                    'frame': frame,
                    'value': list(loc)
                }
                fcurve_loc['keyframes'].append(key.copy())
        if len(fcurve_loc['keyframes']) > 0:
            animation['fcurves'].append(fcurve_loc)
        if len(fcurve_rot['keyframes']) > 0:
            animation['fcurves'].append(fcurve_rot)
        if len(fcurve_scl['keyframes']) > 0:
            animation['fcurves'].append(fcurve_scl)
    return animation

def use_connect(obj_data, bone_name):
    armature = obj_data.get('armature', None)
    if armature is None:
        return False
    bones = armature.get('bones', {})
    bone = bones.get(bone_name, None)
    if bone is None:
        return False
    edit = bone.get('edit', None)
    if edit is None:
        return False
    return edit.get('use_connect', False)


def make_bone_matrix(head, tail):
    z = (head - tail).normal()

    tmp = modo.Vector3((1, 0, 0))
    if abs(z.dot(tmp)) > 0.999:
        tmp = modo.Vector3((0, 1, 0))

    y = z.cross(tmp).normal()
    x = y.cross(z).normal()

    mat = modo.Matrix4((
        (x.x, y.x, z.x, head.x),
        (x.y, y.y, z.y, head.y),
        (x.z, y.z, z.z, head.z),
        (0,   0,   0,   1)
    ))

    return mat