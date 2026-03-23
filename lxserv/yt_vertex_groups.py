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

# Copy Modo item into clipboard
def copy(clip):
    if len(clip.vertex_ids) == 0:
        return None
    vertex_groups = []
    for vmap_id in clip.vmap_weight_ids:
        vmap = clip.VMap(vmap_id)
        vg_data = {
            'name': clip.vmap_name(vmap.Name()),
            'weights': []
        }
        for point_id in clip.vertex_ids:
            v = clip.Point(point_id)
            w = clip.getWeight(vmap, v)
            if w is not None and w[0] != 0.0:
                vg_data['weights'].append({'index': clip.index(v), 'weight': w[0]})
        vertex_groups.append(vg_data)
    if len(vertex_groups) == 0:
        return None
    return vertex_groups
    
# Paste object data of clipboard to Modo object
def paste(clip, vertex_groups):
    for vertex_group in vertex_groups:
        name = vertex_group.get('name', '')
        weights = vertex_group.get('weights', [])
        vmap = clip.lookupMap(lx.symbol.i_VMAP_WEIGHT, name)
        if not vmap:
            vmap = clip.addMap(lx.symbol.i_VMAP_WEIGHT, name)
        for w_data in weights:
            index = w_data.get('index')
            weight = w_data.get('weight', 0.0)
            v = clip.Point(clip.vertex_ids[index])
            clip.setWeight(vmap, v, weight)