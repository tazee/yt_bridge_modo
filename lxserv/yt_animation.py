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
        'rotation_mode': clip.getRotOrder(),
        'fcurves': [],
    }

    is_pos = position_is_animated(clip.item)
    is_rot = rotation_is_animated(clip.item)
    is_scl = scale_is_animated(clip.item)
    #print(f"copy: item {clip.item.name} is_pos {is_pos} is_rot {is_rot} is_scl {is_scl}")

    if is_pos:
        export_transform(clip, basis, animation, modo_item.position, 'location')
    if is_rot:
        export_transform(clip, basis, animation, modo_item.rotation, 'rotation_euler')
        #export_transform(clip, basis, animation, modo_item.rotation, 'rotation_quaternion')
    if is_scl:
        export_transform(clip, basis, animation, modo_item.scale, 'scale')

    if len(animation['fcurves']) == 0:
        return None

    obj_data['animation'] = animation

# Export transform keyframes to fcurves
def export_transform(clip, basis, animation, transform, channel):
    # Export keyframes per channels
    if basis is None and clip.bake_keyframes == False:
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
                animation['fcurves'].append(fcurve)

    # Export keyframes by baking them or per (x,y,z) channels without basis
    else:
        fcurve = {
            'channel': channel,
            'data_path': channel,
            'array_index': -1,
            'keyframes': []
        }
        frames = get_envelope_frames(clip, transform)
        #print(f"transform {dir(transform)} channel {dir(transform.channel)}")
        chanRead = lxu.object.ChannelRead(clip.scene.chanRead)
        modo_item = modo.LocatorSuperType(clip.item)
        print(f"transform {modo_item.name} num_transforms {len(modo_item.transforms)}")
        for trans in modo_item.transforms:
            print(f"-- transform {trans.name}")
        for frame in frames:
            time = frame / clip.scene.fps
            #lx.eval(f'select.time {time}')
            #vec = transform.get(time=time, action=lx.symbol.s_ACTIONLAYER_ANIM)
            chanRead.SetTime(time)
            vec = transform.get(time=time)
            if channel == 'rotation_quaternion':
                quat = modo.Quaternion()
                quat.fromMatrix4(modo.Matrix4().fromEuler(vec, clip.getRotOrder()))
                vec = [quat[3], quat[0], quat[1], quat[2]]
            if channel == 'location':
                valObj = chanRead.Value(modo_item, modo_item.ChannelLookup('wposMatrix'))
                M4 = lxu.object.Matrix(valObj)
                M = M4.Get4()
                m4 = modo.Matrix4(M)
                vec = m4.position
                if modo_item.parent is not None:
                    valObj = chanRead.Value(modo_item.parent, modo_item.parent.ChannelLookup('wposMatrix'))
                    M4 = lxu.object.Matrix(valObj)
                    M = M4.Get4()
                    m4Inv = modo.Matrix4(M).inverted()
                    vec = modo.Matrix4._matrix_vectorMultiply(m4Inv, vec)
            '''
            elif channel == 'rotation_euler':
                valObj = chanRead.Value(modo_item, modo_item.ChannelLookup('wrotMatrix'))
                M4 = lxu.object.Matrix(valObj)
                M = M4.Get4()
                m4 = modo.Matrix4(M)
                vec = m4.asEuler()
            elif channel == 'scale':
                valObj = chanRead.Value(modo_item, modo_item.ChannelLookup('wsclMatrix'))
                M4 = lxu.object.Matrix(valObj)
                M = M4.Get4()
                m4 = modo.Matrix4(M)
                #vec = (modo.Vector3(m4.m[i]).length() for i in range(3))
                vec = [1.0, 1.0, 1.0]
            '''
            key = {
                'frame': frame,
                'value': list(vec)
            }
            fcurve['keyframes'].append(key)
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
                    order = animation['rotation_mode']
                    transform = modo_item.rotation
                    for key in fcurve.get('keyframes', []):
                        frame = key.get('frame', 0)
                        val = key.get('value', [0.0, 0.0, 0.0])
                        val = yt_xfrm.convert_rotation_euler(clip, obj_data, val, order)
                        time = frame / fps
                        transform.set(val, time=time, key=True)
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

