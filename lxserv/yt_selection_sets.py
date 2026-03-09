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
    if len(clip.polygon_ids) == 0:
        return None
    selection_sets = []
    for vmap_id in clip.vmap_ids:
        vmap = clip.VMap(vmap_id)
        # Vertex selection set
        if vmap.Type() == lx.symbol.i_VMAP_PICK:
            sset = {
                'name': vmap.Name(),
                'type': 'VERT',
                'indices': []
            }
            for i, vertex_id in enumerate(clip.vertex_ids):
                v = clip.Point(vertex_id)
                if clip.getPick(vmap, v) == True:
                    sset['indices'].append(i)
            selection_sets.append(sset)
        # Edge selection set
        elif vmap.Type() == lx.symbol.i_VMAP_EPCK:
            if vmap.Name() == '_Freestyle':
                continue
            sset = {
                'name': vmap.Name(),
                'type': 'EDGE',
                'indices': []
            }
            for edge_id in clip.edge_ids:
                e = clip.Edge(edge_id)
                if clip.getEdgePick(vmap, e) == True:
                    id0, id1 = e.Endpoints()
                    sset['indices'].append([clip.index(clip.Point(id0)), clip.index(clip.Point(id1))])
            selection_sets.append(sset)
    # Polygon selection set
    poly_sset = {}
    i = 0
    for poly_id in clip.polygon_ids:
        p = clip.Polygon(poly_id)
        if clip.is_keyhole(p):
            count = p.GenerateTriangles()
        else:
            count = 1
        tagString = clip.PickTag(p)
        if tagString is None:
            i += count
            continue
        tags = tagString.split(";")
        for j in range(count):
            for tag in tags:
                if tag not in poly_sset:
                    poly_sset[tag] = [i]
                else:
                    poly_sset[tag].append(i)
            i += 1
    for tag, indices in poly_sset.items():
        sset = {
            'name': tag,
            'type': 'FACE',
            'indices': indices
        }
        selection_sets.append(sset)
            
    if len(selection_sets) == 0:
        return None
    return selection_sets
    
# Paste object data of clipboard to Modo object
def paste(clip, selection_sets):
    for data in selection_sets:
        name = data.get('name')
        type = data.get('type')
        indices = data.get('indices')
        if type == 'VERT':
            vmap = clip.lookupMap(lx.symbol.i_VMAP_PICK, name)
            if not vmap:
                vmap = clip.addMap(lx.symbol.i_VMAP_PICK, name)
            for index in indices:
                v = clip.Point(clip.vertex_ids[index])
                clip.setVertexPick(vmap, v)
        elif type == 'EDGE':
            if name == '_Freestyle':
                continue
            vmap = clip.lookupMap(lx.symbol.i_VMAP_EPCK, name)
            if not vmap:
                vmap = clip.addMap(lx.symbol.i_VMAP_EPCK, name)
            for vertices in indices:
                e = clip.select_edge(vertices)
                if e is None:
                    continue
                clip.setEdgePick(vmap, e)
        elif type == 'FACE':
            for index in indices:
                p = clip.Polygon(clip.polygon_ids[index])
                clip.setPickTag(p, name)