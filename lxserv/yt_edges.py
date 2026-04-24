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
import math

# Copy Modo item into clipboard
def copy(clip):
    if len(clip.polygon_ids) == 0:
        return None
    if len(clip.edge_ids) == 0:
        return None
    id_subdiv = None
    id_seam = None
    id_seam_any = None
    id_hard = None
    for id in clip.vmap_ids:
        vmap = clip.VMap(id)
        if vmap.Type() == lx.symbol.i_VMAP_SUBDIV:
            id_subdiv = id
        elif vmap.Type() == lx.symbol.i_VMAP_SEAM:
            if vmap.Name() == '_Seam':
                id_seam = id
            id_seam_any = id
        elif vmap.Type() == lx.symbol.i_VMAP_HARDEDGE:
            id_hard = id
    if id_seam is None:
        id_seam = id_seam_any
    # crease edges
    crease_edges = [0.0] * clip.mesh.EdgeCount()
    if id_subdiv is not None:
        storageBuffer = lx.object.storage('f', 1)
        for i in range(clip.mesh.EdgeCount()):
            e = clip.EdgeByIndex(i)
            if e.MapEvaluate(id_subdiv, storageBuffer) == True:
                w = storageBuffer.get()
                # Blender's edge crease = sqrt (w) (See Blender's FBX importer)
                if w[0] > 0.0:
                    crease_edges[i] = math.sqrt(w[0])
    # uv seam edges
    seam_edges = [False] * clip.mesh.EdgeCount()
    if id_seam is not None:
        storageBuffer = lx.object.storage('f', 1)
        for i in range(clip.mesh.EdgeCount()):
            e = clip.EdgeByIndex(i)
            if e.MapEvaluate(id_seam, storageBuffer) == True:
                seam_edges[i] = True
    # hard edges
    smooth_edges = [True] * clip.mesh.EdgeCount()
    if id_hard is not None:
        storageBuffer = lx.object.storage('f', 1)
        for i in range(clip.mesh.EdgeCount()):
            e = clip.EdgeByIndex(i)
            if e.MapEvaluate(id_hard, storageBuffer) == True:
                smooth_edges[i] = False
        
    # edges
    edges = []
    for i in range(clip.mesh.EdgeCount()):
        e = clip.EdgeByIndex(i)
        if crease_edges[i] == 0.0 and seam_edges[i] == False and smooth_edges[i] == True:
            continue
        id0, id1 = e.Endpoints()
        if clip.selected_point(id0) and clip.selected_point(id1):
            edges.append({
                'vertices': [clip.index(clip.Point(id0)), clip.index(clip.Point(id1))],
                'attributes': {
                    'crease_edge': crease_edges[i],
                    'seam': seam_edges[i],
                    'smooth': smooth_edges[i]
                }
            })
    if len(edges) == 0:
        return None
    return edges

# Paste object data of clipboard to Modo object
def paste(clip, edges):
    # Subdivision map
    vmap = clip.lookupMap(lx.symbol.i_VMAP_SUBDIV, "Subdivision")
    if vmap != None:
        for edge in edges:
            e = clip.select_edge(edge.get('vertices', []))
            if e is None:
                continue
            weight = edge.get('attributes', {}).get('crease_edge', 0.0)
            if weight > 0.0:
                # Blender's edge crease = sqrt (w) (See Blender's FBX importer)
                clip.setSubdivWeight(vmap, e, weight * weight)
    # UV Seam map
    vmap = clip.lookupMap(lx.symbol.i_VMAP_SEAM, "_Seam")
    for edge in edges:
        e = clip.select_edge(edge.get('vertices', []))
        if e is None:
            continue
        seam = edge.get('attributes', {}).get('seam', False)
        if seam is True:
            if vmap is None:
                vmap = clip.addMap(lx.symbol.i_VMAP_SEAM, "_Seam")
            clip.setEdgePick(vmap, e)
    # hard edge map
    vmap = clip.lookupMap(lx.symbol.i_VMAP_HARDEDGE, "Hard Edge")
    for edge in edges:
        e = clip.select_edge(edge.get('vertices', []))
        if e is None:
            continue
        smooth = edge.get('attributes', {}).get('smooth', True)
        if smooth is False:
            if vmap is None:
                vmap = clip.addMap(lx.symbol.i_VMAP_HARDEDGE, "Hard Edge")
            clip.setEdgePick(vmap, e)

