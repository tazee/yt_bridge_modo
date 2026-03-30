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

from turtle import position

import lx
import modo
import yt_xfrm

# Copy Modo item into clipboard
def copy(clip, obj_data):
    if clip.bake_keyframes:
        animation = export_samples(clip)
    else:
        animation = export_keyframes(clip)
    if animation:
        obj_data['animation'] = animation

# Export baked samples of animation
def export_samples(clip):
    try:
        frame_start, frame_end = clip.scene.sceneRange
        print(f"export_samples frame_start {frame_start} frame_end {frame_end}")
    except Exception as e:
        print(f"Error occurred while exporting samples: {e}")
        return None

    modo_item = modo.LocatorSuperType(clip.item)
    if is_animated(clip) == False:
        return None

    animation = {
        'fps': clip.scene.fps,
        'frame_start': frame_start,
        'frame_end': frame_end,
        'rotation_mode': clip.getRotOrder(),
        'location': [],
        'rotation_euler': [],
        'scale': [],
    }

    is_pos = position_is_animated(clip)
    is_rot = rotation_is_animated(clip)
    is_scl = scale_is_animated(clip)

    for frame in range(frame_start, frame_end + 1):
        time = frame / animation['fps']
        if is_pos:
            transform = modo_item.position
            vec = transform.get(time=time, action=lx.symbol.s_ACTIONLAYER_ANIM)
            key = {
                'frame': frame,
                'value': list(vec)
            }
            animation['location'].append(key)
        if is_rot:
            transform = modo_item.rotation
            vec = transform.get(time=time, action=lx.symbol.s_ACTIONLAYER_ANIM)
            key = {
                'frame': frame,
                'value': list(vec)
            }
            animation['rotation_euler'].append(key)
        if is_scl:
            transform = modo_item.scale
            vec = transform.get(time=time, action=lx.symbol.s_ACTIONLAYER_ANIM)
            key = {
                'frame': frame,
                'value': list(vec)
            }
            animation['scale'].append(key)
    return animation

# Export keyframes of animation
def export_keyframes(clip):
    try:
        frame_start, frame_end = clip.scene.sceneRange
        print(f"export_keyframes frame_start {frame_start} frame_end {frame_end}")
    except Exception as e:
        print(f"Error occurred while exporting keyframes: {e}")
        return None

    modo_item = modo.LocatorSuperType(clip.item)
    if is_animated(clip) == False:
        return None

    animation = {
        'fps': clip.scene.fps,
        'frame_start': frame_start,
        'frame_end': frame_end,
        'rotation_mode': clip.getRotOrder(),
    }

    # Export keyframes of position
    envelope = get_evenvelope(clip, modo_item.position.x)
    keyframes = get_keyframes(clip, envelope)
    if keyframes is not None:
        animation['location.x'] = keyframes

    envelope = get_evenvelope(clip, modo_item.position.y)
    keyframes = get_keyframes(clip, envelope)
    if keyframes is not None:
        animation['location.y'] = keyframes

    envelope = get_evenvelope(clip, modo_item.position.z)
    keyframes = get_keyframes(clip, envelope)
    if keyframes is not None:
        animation['location.z'] = keyframes

    # Export keyframes of rotation
    envelope = get_evenvelope(clip, modo_item.rotation.x)
    keyframes = get_keyframes(clip, envelope)
    if keyframes is not None:
        animation['rotation_euler.x'] = keyframes

    envelope = get_evenvelope(clip, modo_item.rotation.y)
    keyframes = get_keyframes(clip, envelope)
    if keyframes is not None:
        animation['rotation_euler.y'] = keyframes

    envelope = get_evenvelope(clip, modo_item.rotation.z)
    keyframes = get_keyframes(clip, envelope)
    if keyframes is not None:
        animation['rotation_euler.z'] = keyframes

    # Export keyframes of scale
    envelope = get_evenvelope(clip, modo_item.scale.x)
    keyframes = get_keyframes(clip, envelope)
    if keyframes is not None:
        animation['scale.x'] = keyframes

    envelope = get_evenvelope(clip, modo_item.scale.y)
    keyframes = get_keyframes(clip, envelope)
    if keyframes is not None:
        animation['scale.y'] = keyframes

    envelope = get_evenvelope(clip, modo_item.scale.z)
    keyframes = get_keyframes(clip, envelope)
    if keyframes is not None:
        animation['scale.z'] = keyframes

    return animation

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

def position_is_animated(clip):
    modo_item = modo.LocatorSuperType(clip.item)
    if modo_item.position.channel('pos.X').isAnimated:
        return True
    if modo_item.position.channel('pos.Y').isAnimated:
        return True
    if modo_item.position.channel('pos.Z').isAnimated:
        return True
    return False

def rotation_is_animated(clip):
    modo_item = modo.LocatorSuperType(clip.item)
    if modo_item.rotation.channel('rot.X').isAnimated:
        return True
    if modo_item.rotation.channel('rot.Y').isAnimated:
        return True
    if modo_item.rotation.channel('rot.Z').isAnimated:
        return True
    return False

def scale_is_animated(clip):
    modo_item = modo.LocatorSuperType(clip.item)
    if modo_item.scale.channel('scl.X').isAnimated:
        return True
    if modo_item.scale.channel('scl.Y').isAnimated:
        return True
    if modo_item.scale.channel('scl.Z').isAnimated:
        return True
    return False

def is_animated(clip):
    if scale_is_animated(clip) or \
        rotation_is_animated(clip) or \
        position_is_animated(clip):
        return True
    return False


# Paste object data of clipboard to Modo object
def paste(clip, obj_data):
    animation = obj_data.get('animation', {})
    modo_item = modo.LocatorSuperType(clip.item)

    # insert baked keyframes
    if 'location' in animation:
        for key in animation.get('location', []):
            frame = key.get('frame', 0)
            val = key.get('value', [0.0, 0.0, 0.0])
            val = yt_xfrm.convert_vector_from_coord(val, clip.coord)
            val *= clip.unit_scale
            time = frame / animation['fps']
            transform = modo_item.position
            transform.set(val, time=time, key=True)

    if 'rotation_euler' in animation:
        #clip.setRotOrder(animation['rotation_mode'])
        for key in animation.get('rotation_euler', []):
            frame = key.get('frame', 0)
            val = key.get('value', [0.0, 0.0, 0.0])
            val = yt_xfrm.convert_rotation_euler(val, clip.coord)
            time = frame / animation['fps']
            transform = modo_item.rotation
            transform.set(val, time=time, key=True)

    elif 'rotation_quat' in animation:
        #clip.setRotOrder('ZYX')
        for key in animation.get('rotation_quat', []):
            frame = key.get('frame', 0)
            val = key.get('value', [1.0, 0.0, 0.0, 0.0])
            w, x, y, z = val
            quat = modo.Quaternion((x, y, z, w))
            mat3 = quat.toMatrix3()
            val = yt_xfrm.convert_rotation_euler(mat3.asEuler(), clip.coord)
            time = frame / animation['fps']
            transform = modo_item.rotation
            transform.set(val, time=time, key=True)

    if 'scale' in animation:
        for key in animation.get('scale', []):
            frame = key.get('frame', 0)
            val = key.get('value', [1.0, 1.0, 1.0])
            time = frame / animation['fps']
            val = yt_xfrm.convert_scale(val, clip.coord)
            transform = modo_item.scale
            transform.set(val, time=time, key=True)

    # insert channel keyframes
    if 'location.x' in animation:
        for key in animation.get('location.x', []):
            frame = key.get('frame', 0)
            val = key.get('value', 0.0)
            val *= clip.unit_scale
            time = frame / animation['fps']
            transform = modo_item.position
            transform.x.set(val, time=time, key=True)

    if 'location.y' in animation:
        for key in animation.get('location.y', []):
            frame = key.get('frame', 0)
            val = key.get('value', 0.0)
            val *= clip.unit_scale
            time = frame / animation['fps']
            transform = modo_item.position
            if "z_up_rh" in clip.coord.lower():
                val = -val
                transform.z.set(val, time=time, key=True)
            elif "y_up_lh" in clip.coord.lower():
                transform.y.set(val, time=time, key=True)
            else:
                transform.y.set(val, time=time, key=True)

    if 'location.z' in animation:
        for key in animation.get('location.z', []):
            frame = key.get('frame', 0)
            val = key.get('value', 0.0)
            val *= clip.unit_scale
            time = frame / animation['fps']
            transform = modo_item.position
            if "z_up_rh" in clip.coord.lower():
                transform.y.set(val, time=time, key=True)
            elif "y_up_lh" in clip.coord.lower():
                val = -val
                transform.z.set(val, time=time, key=True)
            else:
                transform.z.set(val, time=time, key=True)

    if 'rotation_euler.x' in animation:
        for key in animation.get('rotation_euler.x', []):
            frame = key.get('frame', 0)
            val = key.get('value', 0.0)
            time = frame / animation['fps']
            transform = modo_item.rotation
            transform.x.set(val, time=time, key=True)

    if 'rotation_euler.y' in animation:
        for key in animation.get('rotation_euler.y', []):
            frame = key.get('frame', 0)
            val = key.get('value', 0.0)
            time = frame / animation['fps']
            transform = modo_item.rotation
            if "z_up_rh" in clip.coord.lower():
                transform.z.set(val, time=time, key=True)
            elif "y_up_lh" in clip.coord.lower():
                transform.y.set(val, time=time, key=True)
            else:
                transform.y.set(val, time=time, key=True)

    if 'rotation_euler.z' in animation:
        for key in animation.get('rotation_euler.z', []):
            frame = key.get('frame', 0)
            val = key.get('value', 0.0)
            time = frame / animation['fps']
            transform = modo_item.rotation
            if "z_up_rh" in clip.coord.lower():
                transform.y.set(val, time=time, key=True)
            elif "y_up_lh" in clip.coord.lower():
                transform.z.set(val, time=time, key=True)
            else:
                transform.z.set(val, time=time, key=True)

    if 'scale.x' in animation:
        for key in animation.get('scale.x', []):
            frame = key.get('frame', 0)
            val = key.get('value', 0.0)
            time = frame / animation['fps']
            transform = modo_item.scale
            transform.x.set(val, time=time, key=True)

    if 'scale.y' in animation:
        for key in animation.get('scale.y', []):
            frame = key.get('frame', 0)
            val = key.get('value', 0.0)
            time = frame / animation['fps']
            transform = modo_item.scale
            if "z_up_rh" in clip.coord.lower():
                transform.z.set(val, time=time, key=True)
            elif "y_up_lh" in clip.coord.lower():
                transform.y.set(val, time=time, key=True)
            else:
                transform.y.set(val, time=time, key=True)

    if 'scale.z' in animation:
        for key in animation.get('scale.z', []):
            frame = key.get('frame', 0)
            val = key.get('value', 0.0)
            time = frame / animation['fps']
            transform = modo_item.scale
            if "z_up_rh" in clip.coord.lower():
                transform.y.set(val, time=time, key=True)
            elif "y_up_lh" in clip.coord.lower():
                transform.z.set(val, time=time, key=True)
            else:
                transform.z.set(val, time=time, key=True)