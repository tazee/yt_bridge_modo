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
    if len(clip.edge_ids) == 0:
        return None
    freestyle_edges = []
    for vmap_id in clip.vmap_ids:
        vmap = clip.VMap(vmap_id)
        if vmap.Type() != lx.symbol.i_VMAP_EPCK:
            continue
        if vmap.Name() != '_Freestyle':
            continue
        for edge_id in clip.edge_ids:
            e = clip.Edge(edge_id)
            storageBuffer = lx.object.storage('f', 1)
            if e.MapEvaluate(vmap_id, storageBuffer) == True:
                id0, id1 = e.Endpoints()
                freestyle_edges.append({'vertices': [clip.index(clip.Point(id0)), clip.index(clip.Point(id1))], 'use_freestyle_mark': 1})
    if len(freestyle_edges) == 0:
        return None
    return freestyle_edges
    
# Paste object data of clipboard to Modo object
def paste(clip, freestyle_edges):
    name = '_Freestyle'
    vmap = clip.lookupMap(lx.symbol.i_VMAP_EPCK, name)
    if not vmap:
        vmap = clip.addMap(lx.symbol.i_VMAP_EPCK, name)
    for data in freestyle_edges:
        vertices = data.get('vertices')
        use_freestyle_mark = data.get('use_freestyle_mark', True)
        if use_freestyle_mark:
            e = clip.select_edge(vertices)
            if e is None:
                continue
            clip.setEdgePick(vmap, e)