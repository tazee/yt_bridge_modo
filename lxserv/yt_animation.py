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
    animation = export_samples(clip)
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
            key_loc = {
                'frame': frame,
                'value': list(vec)
            }
            print(f"frame [{frame}] name ({transform.name}) type ({transform.type}) vec {vec}")
            animation['location'].append(key_loc)
        if is_rot:
            transform = modo_item.rotation
            vec = transform.get(time=time, action=lx.symbol.s_ACTIONLAYER_ANIM)
            key_rot = {
                'frame': frame,
                'value': list(vec)
            }
            print(f"frame [{frame}] name ({transform.name}) type ({transform.type}) vec {vec}")
            animation['rotation_euler'].append(key_rot)
        if is_scl:
            transform = modo_item.scale
            vec = transform.get(time=time, action=lx.symbol.s_ACTIONLAYER_ANIM)
            key_scl = {
                'frame': frame,
                'value': list(vec)
            }
            print(f"frame [{frame}] name ({transform.name}) type ({transform.type}) vec {vec}")
            animation['scale'].append(key_scl)
    return animation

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
def paste(clip, animation):
    if animation is None:
        return False
    if len(animation) == 0:
        return False
    if len(clip.channel_time_ids) == 0:
        return False
    time_channel = clip.ChannelTime(clip.channel_time_ids[0])
    if time_channel is None:
        return False
    for key in animation:
        time_channel.addKey(key['time'], key['value'])
    return True