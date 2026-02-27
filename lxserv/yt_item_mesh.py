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

from . import yt_material
from . import yt_vertices
from . import yt_edges
from . import yt_polygons
from . import yt_uv_sets
from . import yt_vertex_shapes
from . import yt_vertex_groups
from . import yt_edge_freestyle
from . import yt_face_freestyle
from . import yt_colors
from . import yt_selection_sets
from . import yt_xfrm

# Copy Modo item into clipboard
def copy(clip, item):
    layer_svc = lx.service.Layer()
    layer_scan = lx.object.LayerScan(layer_svc.ScanAllocate(lx.symbol.f_LAYERSCAN_ALL | lx.symbol.f_LAYERSCAN_MARKALL))
    if layer_scan.test() == False:
        return None

    # get the base mesh of the item
    layer_index = lookup_layer_index(clip.item, layer_scan)

    clip.mesh = lx.object.Mesh (layer_scan.MeshBase (layer_index))
    if clip.mesh == None:
        return None
    
    clip.edge_accessor = lx.object.Edge (clip.mesh.EdgeAccessor ())
    clip.point_accessor = lx.object.Point (clip.mesh.PointAccessor ())
    clip.polygon_accessor = lx.object.Polygon (clip.mesh.PolygonAccessor ())
    clip.map_accessor = lx.object.MeshMap (clip.mesh.MeshMapAccessor())
    
    # get the current selection type
    sel_svc = lx.service.Selection()
    types = lx.object.storage('i', 4)
    types.set((lx.symbol.iSEL_VERTEX, lx.symbol.iSEL_EDGE, lx.symbol.iSEL_POLYGON, 0))
    clip.selType = sel_svc.CurrentType(types)

    # selection mark for mesh element
    mesh_svc = lx.service.Mesh()
    clip.mark_select = mesh_svc.ModeCompose (lx.symbol.sMARK_SELECT, None)

    data = {}

    # Query Existing Materials
    materials = yt_material.copy(clip)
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

    # export morph maps
    shapekeys = yt_vertex_shapes.copy(clip)
    if shapekeys:
        data['shapekeys'] = shapekeys

    # export weight maps
    vertex_groups = yt_vertex_groups.copy(clip)
    if vertex_groups:
        data['vertex_groups'] = vertex_groups

    # export freestyle edges
    freestyle_edges = yt_edge_freestyle.copy(clip)
    if freestyle_edges:
        data['freestyle_edges'] = freestyle_edges

    # export freestyle faces
    freestyle_faces = yt_face_freestyle.copy(clip)
    if freestyle_faces:
        data['freestyle_faces'] = freestyle_faces

    # export RGBA maps
    colors = yt_colors.copy(clip)
    if colors:
        data['colors'] = colors

    # export selection sets
    selection_sets = yt_selection_sets.copy(clip)
    if selection_sets:
        data['selection_sets'] = selection_sets

    return data

# Paste object data of clipboard to Modo object
def paste(clip, obj_data):
    # setup the item to be pasted
    setup_item(clip, obj_data)

    # Add a new mesh object to the scene and grab the geometry object
    mesh_data = obj_data.get('mesh', {})
    positions = mesh_data.get('positions', [])
    edges = mesh_data.get('edges', [])
    polygons = mesh_data.get('polygons', [])
    materials = mesh_data.get('materials', [])
    uv_sets = mesh_data.get('uv_sets', [])
    shapekeys = mesh_data.get('shapekeys', [])
    vertex_groups = mesh_data.get('vertex_groups', [])
    freestyle_edges = mesh_data.get('freestyle_edges', [])
    colors = mesh_data.get('colors', [])
    selection_sets = mesh_data.get('selection_sets', [])
    freestyle_faces = mesh_data.get('freestyle_faces', [])

    layer_svc = lx.service.Layer()
    scan1 = layer_svc.ScanAllocate(lx.symbol.f_LAYERSCAN_EDIT | lx.symbol.f_LAYERSCAN_ALL)
    if scan1.test() == False or scan1.Count() == 0:
        return

    layer_index = lookup_layer_index(clip.item, scan1)

    clip.mesh = lx.object.Mesh (scan1.MeshEdit (layer_index))
    clip.edge_accessor = lx.object.Edge (clip.mesh.EdgeAccessor ())
    clip.point_accessor = lx.object.Point (clip.mesh.PointAccessor ())
    clip.polygon_accessor = lx.object.Polygon (clip.mesh.PolygonAccessor ())
    clip.map_accessor = lx.object.MeshMap (clip.mesh.MeshMapAccessor ())

    # set object name if the current mesh is empty
    if clip.new_mesh == False:
        if clip.mesh.PointCount() == 0:
            name = obj_data['name']
            if name:
                clip.item.SetName(name)

    # set object transform
    if clip.import_transform:
        clip.set_object_transform(obj_data)

    # store all vertex maps
    clip.setup_vmap_ids()

    # paste positions to geometry and apply unit scale
    if positions:
        yt_vertices.paste(clip, positions)

    # paste polygons data to geometry
    if polygons:
        yt_polygons.paste(clip, polygons, materials)

    # paste materials data to geometry
    if materials:
        yt_materials.paste(clip, materials)

    # paste uv sets data to geometry
    if uv_sets:
        yt_uv_sets.paste(clip, uv_sets)

    # paste vertex groups data to geometry
    if vertex_groups:
        yt_vertex_groups.paste(clip, vertex_groups)

    # paste vertex shapekeys data to geometry
    if shapekeys:
        yt_vertex_shapekeys.paste(clip, shapekeys)

    # paste vertex shapekeys data to geometry
    if colors:
        yt_colors.paste(clip, colors)

    # paste freestyle data to geometry as polygon part
    if freestyle_faces:
        yt_face_freestyle.paste(clip, freestyle_faces)

    #scan1.Update()

    scan1.SetMeshChange(layer_index, lx.symbol.f_MESHEDIT_GEOMETRY)
    scan1.Apply()
    scan1 = None

    # Apply edge vertex map values using layer scan since MeshGetPolyEdge 
    # was crashed at Endpoints method
    scan2 = layer_svc.ScanAllocate(lx.symbol.f_LAYERSCAN_EDIT | lx.symbol.f_LAYERSCAN_ALL)
    if scan2.test() == False or scan2.Count() == 0:
        return

    clip.mesh = lx.object.Mesh (scan2.MeshEdit (layer_index))
    clip.edge_accessor = lx.object.Edge (clip.mesh.EdgeAccessor ())
    clip.point_accessor = lx.object.Point (clip.mesh.PointAccessor ())
    clip.polygon_accessor = lx.object.Polygon (clip.mesh.PolygonAccessor ())
    clip.map_accessor = lx.object.MeshMap (clip.mesh.MeshMapAccessor ())

    # paste edges data to geometry
    if edges:
        yt_edges.paste(clip, edges)

    # paste freestyle data to geometry as EdgePick map
    if freestyle_edges:
        yt_edge_freestyle.paste(clip, freestyle_edges)

    # paste selection sets
    if selection_sets:
        yt_selection_sets.paste(clip, selection_sets)

    scan2.SetMeshChange(layer_index, lx.symbol.f_MESHEDIT_MAP_OTHER|lx.symbol.f_MESHEDIT_POL_TAGS)
    scan2.Apply()
    scan2 = None

# setup the item to be pasted
def setup_item(clip, obj_data):
    if clip.import_transform:
        yt_xfrm.set_matrix_world(clip, obj_data)

    linked_index = obj_data.get('linked_index', -1)
    name = obj_data.get('name', 'Mesh')

    # コピー元のオブジェクトを検索する
    clip.source_item = clip.lookup_item(name, lx.symbol.sITYPE_MESH)

    if clip.new_obj == True or clip.source_item is None:
        mesh = clip.scene.addMesh(obj_data['name'])
        clip.scene.select(mesh)
    else:
        clip.item = clip.source_item
        if clip.dup_obj:
            clip.scene.duplicateItem(clip.item)

    # オブジェクトリストに追加
    clip.items.append(clip.item)

    # トランスフォームデータを新しいオブジェクトにコピーする
    if clip.import_transform:
        yt_xfrm.set_object_transform(clip, clip.item, obj_data)

    return linked_index


def lookup_layer_index(item, layer_scan):
    for layer_index in range(layer_scan.Count()):
        # setup the accessor
        if lx.object.Item (layer_scan.MeshItem (layer_index)) == item:
            return layer_index
    return 0
