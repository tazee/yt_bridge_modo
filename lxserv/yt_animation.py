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
import yt_xfrm

# Copy Modo item into clipboard
def copy(clip, obj_data):
    try:
        frame_start, frame_end = clip.scene.sceneRange
    except Exception as e:
        print(f"Error occurred while exporting samples: {e}")
        return None

    modo_item = modo.LocatorSuperType(clip.item)

    basis = obj_data.get('view_basis_matrix', None)

    animation = {
        'fps': clip.scene.fps,
        'frame_start': frame_start,
        'frame_end': frame_end,
        'fcurves': [],
    }

    is_pos = position_is_animated(clip.item)
    is_rot = rotation_is_animated(clip.item)
    is_scl = scale_is_animated(clip.item)
    #print(f"copy: item {clip.item.name} is_pos {is_pos} is_rot {is_rot} is_scl {is_scl}")

    clip.preRot = get_transform_item(clip, 'rotation', "PreRotation")
    clip.postRot = get_transform_item(clip, 'rotation', "PostRotation")

    if clip.preRot is not None:
        export_keyframe(clip, animation, clip.preRot, 'preRotation')
    if clip.postRot is not None:
        export_keyframe(clip, animation, clip.postRot, 'postRotation')
    
    gang = clip.bake_keyframes

    if is_pos:
        export_transform(clip, animation, modo_item.position, 'location', gang)
    if is_rot:
        if basis is not None or clip.preRot is not None or clip.postRot is not None:
            gang = True
        export_transform(clip, animation, modo_item.rotation, 'rotation_euler', gang)
        #export_transform(clip, basis, animation, modo_item.rotation, 'rotation_quaternion', gang)
    if is_scl:
        export_transform(clip, animation, modo_item.scale, 'scale', gang)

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

def export_keyframe(clip, animation, transform, channel, frame=0):
    fcurve = get_fcurve(animation, channel, -1)
    if fcurve is None:
        fcurve = {
            'channel': channel,
            'data_path': channel,
            'array_index': -1,
            'keyframes': []
        }
        animation['fcurves'].append(fcurve)
    time = frame / clip.scene.fps
    vec = transform.get(time=time)
    key = {
        'frame': frame,
        'value': list(vec)
    }
    if transform.type == 'rotation':
        order = transform.channel('order')
        if order is not None:
            fcurve['rotation_order'] = order.get().upper()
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
        frames = get_envelope_frames(clip, transform)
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
            keyframes = get_keyframes(clip, get_evenvelope(clip, xfrms[i]))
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

def get_envelope_frames(clip, transform):
    if clip.bake_keyframes:
        frame_start, frame_end = clip.scene.sceneRange
        return [frame for frame in range(frame_start, frame_end + 1)]
    else:
        frames = set()
        if transform is None:
            return []
        try:
            envelopes = [
                get_evenvelope(clip, transform.x),
                get_evenvelope(clip, transform.y),
                get_evenvelope(clip, transform.z)
            ]
            for envelope in envelopes:
                if envelope is not None:
                    for time, value in envelope.keyframes:
                        frames.add(int(time * clip.scene.fps))
        except Exception as e:
            pass
        return sorted(list(frames))

def get_evenvelope(clip, transform):
    if transform is None:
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

def position_is_animated(item):
    modo_item = modo.LocatorSuperType(item)
    if modo_item.position.channel('pos.X').isAnimated:
        return True
    if modo_item.position.channel('pos.Y').isAnimated:
        return True
    if modo_item.position.channel('pos.Z').isAnimated:
        return True
    return False

def rotation_is_animated(item):
    modo_item = modo.LocatorSuperType(item)
    if modo_item.rotation.channel('rot.X').isAnimated:
        return True
    if modo_item.rotation.channel('rot.Y').isAnimated:
        return True
    if modo_item.rotation.channel('rot.Z').isAnimated:
        return True
    return False

def scale_is_animated(item):
    modo_item = modo.LocatorSuperType(item)
    if modo_item.scale.channel('scl.X').isAnimated:
        return True
    if modo_item.scale.channel('scl.Y').isAnimated:
        return True
    if modo_item.scale.channel('scl.Z').isAnimated:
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

    for fcurve in fcurves:
        channel = fcurve.get('channel', '')
        data_path = fcurve.get('data_path', '')
        index = fcurve.get('array_index', '')
        rotation_order = fcurve.get('rotation_order', clip.getRotOrder())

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
                    order = transform.channel('order')
                    order.set(rotation_order)
                elif channel == 'rotation_quaternion':
                    transform = modo_item.rotation
                    for key in fcurve.get('keyframes', []):
                        frame = key.get('frame', 0)
                        val = key.get('value', [1.0, 0.0, 0.0, 0.0])
                        w, x, y, z = val
                        quat = modo.Quaternion((x, y, z, w))
                        val = yt_xfrm.convert_rotation_quat(clip, obj_data, quat)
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
                    order = transform.channel('order')
                    order.set(rotation_order)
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
                    order = transform.channel('order')
                    order.set(rotation_order)

