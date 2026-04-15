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

from pydoc import cli

import lx
import lxu
import modo

import yt_item_mesh
import yt_materials
import yt_vertices
import yt_edges
import yt_polygons
import yt_uv_sets
import yt_vertex_groups
import yt_colors
import yt_normals

# Copy Static Mesh item into clipboard
def copy(clip, obj_data):
    mesh_svc = lx.service.Mesh()
    modo_item = modo.LocatorSuperType(clip.item)
    chanRead = clip.scene.chanRead
    chanWrite = clip.scene.chanWrite

    # get triangle group objecct
    try:
        valObj = chanRead.Value(modo_item, modo_item.ChannelLookup(lx.symbol.sICHAN_TRISURF_SURF))
        triGroup = lxu.object.TriangleGroup(valObj)
    except Exception:
        return False

    # create temp mesh by converting from triangle group
    try:
        temp_item = clip.scene.addMesh('_temp_mesh')
        meshObj = chanWrite.ValueObj(temp_item, temp_item.ChannelLookup(lx.symbol.sICHAN_MESH_MESH))
        mesh_svc.MeshFromTriGroup(meshObj,triGroup)
    except Exception:
        return False

    clip.mesh = lxu.object.Mesh(meshObj)
    
    clip.edge_accessor = lx.object.Edge (clip.mesh.EdgeAccessor ())
    clip.point_accessor = lx.object.Point (clip.mesh.PointAccessor ())
    clip.polygon_accessor = lx.object.Polygon (clip.mesh.PolygonAccessor ())
    clip.map_accessor = lx.object.MeshMap (clip.mesh.MeshMapAccessor())
    
    # get the current selection type
    clip.selType = lx.symbol.iSEL_POLYGON

    # selection mark for mesh element
    clip.mark_select = mesh_svc.ModeCompose (lx.symbol.sMARK_SELECT, None)

    # store all selected mesh elements
    yt_item_mesh.setup_mesh_elements(clip)

    if len(clip.polygon_ids) == 0:
        return False

    # store all vertex maps
    yt_item_mesh.setup_vmap_ids(clip)

    data = {}

    # Query Existing Materials
    materials = yt_materials.copy(clip)
    if materials:
        data['materials'] = materials

    # vertices
    positions = yt_vertices.copy(clip)
    if positions:
        data['positions'] = positions

    # edges
    edges = yt_edges.copy(clip)
    if edges:
        data['edges'] = edges

    # polygons
    polygons = yt_polygons.copy(clip)
    if polygons:
        data['polygons'] = polygons

    # export UV maps
    uv_sets = yt_uv_sets.copy(clip)
    if uv_sets:
        data['uv_sets'] = uv_sets

    # export weight maps
    vertex_groups = yt_vertex_groups.copy(clip)
    if vertex_groups:
        data['vertex_groups'] = vertex_groups

    # export RGBA maps
    colors = yt_colors.copy(clip)
    if colors:
        data['colors'] = colors

    # export vertex normals
    normals = yt_normals.copy(clip)
    if normals:
        data['normals'] = normals

    # remove temp mesh
    clip.scene.removeItems(temp_item)

    obj_data['type'] = 'MESH'
    obj_data['mesh'] = data
    return True