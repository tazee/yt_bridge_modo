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

from . import yt_xfrm

# Copy Modo item into clipboard
def copy(clip):
    if len(clip.vmap_morph_ids) == 0:
        return None
    if len(clip.vertex_ids) == 0:
        return None
    shapekeys = []
    # Add Basis positions
    sk_data = {
        'name': 'Basis',
        'relative': True,
        'positions': []
    }
    for point_id in clip.vertex_ids:
        v = clip.Point(point_id)
        pos = v.Pos()
        sk_data['positions'].append({'index': clip.index(v), 'position':[pos[0], pos[1], pos[2]]})
    shapekeys.append(sk_data)
    # Add all morph and spot vertex maps
    for vmap_id in clip.vmap_morph_ids:
        vmap = clip.VMap(vmap_id)
        if vmap.Type() == lx.symbol.i_VMAP_SPOT:
            relative = False
        elif vmap.Type() == lx.symbol.i_VMAP_MORPH:
            relative = True
        else:
            continue
        sk_data = {
            'name': vmap.Name(),
            'relative': relative,
            'positions': []
        }
        for point_id in clip.vertex_ids:
            v = clip.Point(point_id)
            co = clip.getAbsolutePosition(vmap, v)
            if co is None:
                continue
            sk_data['positions'].append({'index': clip.index(v), 'position':[co[0], co[1], co[2]]})
        shapekeys.append(sk_data)
    if len(shapekeys) == 0:
        return None
    return shapekeys
    
# Paste object data of clipboard to Modo object
def paste(clip, shapekeys):
    coord = clip.data.get('metadata', {}).get('coordinate_system', '').lower()
    unit_scale = float(clip.data.get('metadata', {}).get('unit_scale', 1.0))
    base_positions = None
    for shapekey in shapekeys:
        name = shapekey.get('name')
        lx.out(f"shapekey {name} {name.lower()}")
        if name.lower() == 'basis':
            base_positions = shapekey.get('positions', [])
            continue
        use_relative = shapekey.get('relative', True)
        map_type = lx.symbol.i_VMAP_MORPH if use_relative else lx.symbol.i_VMAP_SPOT
        vmap = clip.lookupMap(lx.symbol.i_VMAP_WEIGHT, name)
        if not vmap:
            vmap = clip.addMap(map_type, name)
        for pos_data in shapekey.get('positions', []):
            index = pos_data.get('index')
            pos = modo.Vector3(pos_data.get('position'))
            pos = yt_xfrm.convert_vector_from_coord(pos, coord)
            pos *= unit_scale
            v = clip.Point(clip.vertex_ids[index])
            if use_relative:
                if base_positions is None:
                    pos -= v.Pos()
                else:
                    base_data = base_positions[index]
                    base_pos = modo.Vector3(base_data.get('position'))
                    base_pos = yt_xfrm.convert_vector_from_coord(base_pos, coord)
                    base_pos *= unit_scale
                    pos -= base_pos
            clip.setMorph(vmap, v, pos)