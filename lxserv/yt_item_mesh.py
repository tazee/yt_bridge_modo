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
from re import sub

import lx
import lxifc
import modo

import yt_materials
import yt_vertices
import yt_edges
import yt_polygons
import yt_uv_sets
import yt_vertex_shapes
import yt_vertex_groups
import yt_edge_freestyle
import yt_face_freestyle
import yt_colors
import yt_selection_sets
import yt_xfrm
import yt_normals
import yt_subdivision

# Copy Modo item into clipboard
def copy(clip, obj_data):
    layer_svc = lx.service.Layer()
    layer_scan = lx.object.LayerScan(layer_svc.ScanAllocate(lx.symbol.f_LAYERSCAN_ALL | lx.symbol.f_LAYERSCAN_MARKALL))
    if layer_scan.test() == False:
        return False

    # get the base mesh of the item
    layer_index = lookup_layer_index(clip.item, layer_scan)

    clip.mesh = lx.object.Mesh (layer_scan.MeshBase (layer_index))
    if clip.mesh == None:
        return False
    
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

    # store all selected mesh elements
    selected = setup_mesh_elements(clip)
    if not selected:
        clip.selType = lx.symbol.iSEL_POLYGON

    if len(clip.polygon_ids) == 0:
        obj_data['type'] = 'MESH'
        obj_data['mesh'] = {}
        return True

    # store all vertex maps
    setup_vmap_ids(clip)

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

    # export vertex normals
    normals = yt_normals.copy(clip)
    if normals:
        data['normals'] = normals

    # export subdivision surface attributes
    subdivision = yt_subdivision.copy(clip)
    if subdivision:
        data['subdivision'] = subdivision

    obj_data['type'] = 'MESH'
    obj_data['mesh'] = data
    return True

# Paste object data of clipboard to Modo object
def paste(clip, obj_data):
    # setup the item to be pasted
    if setup_item(clip, obj_data) >= 0:
        return

    clip.coord = clip.data.get('metadata', {}).get('coordinate_system', '').lower()
    clip.unit_scale = float(clip.data.get('metadata', {}).get('unit_scale', 1.0))
    clip.base_dir = clip.data.get('metadata', {}).get('custom', {}).get('base_dir', None)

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
    normals = mesh_data.get('normals', [])
    subdivision = mesh_data.get('subdivision', [])

    if subdivision and len(subdivision) > 0:
        itype = lx.symbol.iPTYP_PSUB
    else:
        itype = lx.symbol.iPTYP_FACE

    layer_svc = lx.service.Layer()
    scan1 = layer_svc.ScanAllocate(lx.symbol.f_LAYERSCAN_EDIT | lx.symbol.f_LAYERSCAN_ACTIVE)
    if scan1.test() == False or scan1.Count() == 0:
        return

    layer_index = lookup_layer_index(clip.item, scan1)

    clip.mesh = lx.object.Mesh (scan1.MeshEdit (layer_index))
    clip.edge_accessor = lx.object.Edge (clip.mesh.EdgeAccessor ())
    clip.point_accessor = lx.object.Point (clip.mesh.PointAccessor ())
    clip.polygon_accessor = lx.object.Polygon (clip.mesh.PolygonAccessor ())
    clip.map_accessor = lx.object.MeshMap (clip.mesh.MeshMapAccessor ())

    # clear existing geometry
    if clip.new_obj == False:
        clip.mesh.Clear()

    # set object transform
    if clip.import_transform:
        yt_xfrm.set_object_transform(clip, obj_data)

    # store all vertex maps
    setup_vmap_ids(clip)

    # paste positions to geometry and apply unit scale
    if positions:
        yt_vertices.paste(clip, positions)

    # paste polygons data to geometry
    if polygons:
        yt_polygons.paste(clip, polygons, materials, itype)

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
        yt_vertex_shapes.paste(clip, shapekeys)

    # paste vertex shapekeys data to geometry
    if colors:
        yt_colors.paste(clip, colors)

    # paste freestyle data to geometry as polygon part
    if freestyle_faces:
        yt_face_freestyle.paste(clip, freestyle_faces)

    # paste vertex normals data to geometry
    if normals:
        yt_normals.paste(clip, normals)

    #scan1.Update()

    scan1.SetMeshChange(layer_index, lx.symbol.f_MESHEDIT_GEOMETRY)
    scan1.Apply()
    scan1 = None

    # paste subdivision data to geometry
    if subdivision:
        yt_subdivision.paste(clip, subdivision)

    # Apply edge vertex map values using layer scan since MeshGetPolyEdge 
    # was crashed at Endpoints method
    scan2 = layer_svc.ScanAllocate(lx.symbol.f_LAYERSCAN_EDIT | lx.symbol.f_LAYERSCAN_ACTIVE)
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

    inst_item = clip.get_indexed_item(linked_index)
    #print(f"setup_item: {name} new_obj {clip.new_obj} dup_obj {clip.dup_obj} source_item {clip.source_item} inst_item {inst_item}")
    print(f"setup_item: {name} type {lx.symbol.sITYPE_MESH} source_item {clip.source_item}")
    for item in clip.source_items:
        print(f"source item: {item.name} type {item.type}")
    if clip.new_obj == True or clip.source_item is None or inst_item is not None:
        if inst_item is not None:
            clip.item = clip.scene.duplicateItem(inst_item, instance=True)
        else:
            clip.item = clip.scene.addMesh(obj_data['name'])
    else:
        clip.item = clip.source_item
    clip.scene.select(clip.item)

    # オブジェクトリストに追加
    print(f"Add item {clip.item.Name()} {clip.item.name} to items list {len(clip.items)}")
    clip.items.append(clip.item)

    # トランスフォームデータを新しいオブジェクトにコピーする
    if clip.import_transform:
        yt_xfrm.set_object_transform(clip, obj_data)

    return linked_index


def lookup_layer_index(item, layer_scan):
    for layer_index in range(layer_scan.Count()):
        # setup the accessor
        if lx.object.Item (layer_scan.MeshItem (layer_index)) == item:
            return layer_index
    return 0

def setup_mesh_elements(clip):
    # store selected vertices
    clip.vertex_indices = {}
    clip.vertex_ids = []
    index = 0
    for i in range(clip.mesh.PointCount()):
        v = clip.PointByIndex(i)
        if clip.selected(v) or clip.selected_only == False:
            clip.vertex_indices[i] = index
            clip.vertex_ids.append(v.ID())
            index += 1

    # store selected edges
    clip.edge_ids = []
    for i in range(clip.mesh.EdgeCount()):
        e = clip.EdgeByIndex(i)
        id0, id1 = e.Endpoints()
        if (clip.selected_point(id0) and clip.selected_point(id1)) or clip.selected_only == False:
            clip.edge_ids.append(e.ID())

    # store selected polygons
    clip.polygon_ids = []
    for i in range(clip.mesh.PolygonCount()):
        p = clip.PolygonByIndex(i)
        ptype = p.Type()
        if ptype != lx.symbol.iPTYP_FACE and \
            ptype != lx.symbol.iPTYP_SUBD and \
            ptype != lx.symbol.iPTYP_PSUB:
            continue
        if clip.selected(p) or clip.selected_only == False:
            clip.polygon_ids.append(p.ID())

    if clip.selType == lx.symbol.iSEL_VERTEX:
        return True if len(clip.vertex_ids) > 0 else False
    elif clip.selType == lx.symbol.iSEL_EDGE:
        return True if len(clip.edge_ids) > 0 else False
    else:
        return True if len(clip.polygon_ids) > 0 else False

def setup_vmap_ids(clip):
    # store all vertex maps
    class QueryMapsVisitor(lxifc.Visitor):
        def __init__(clip, meshmap, vmap_ids):
            clip.meshmap = meshmap
            clip.msv = lx.service.Mesh()
            clip.vmap_ids = vmap_ids

        def vis_Evaluate(clip):
            try:
                id = clip.meshmap.ID()
                clip.vmap_ids.append(id)
            except Exception:
                return

    clip.vmap_ids = []
    clip.vmap_uv_ids = []
    clip.vmap_morph_ids = []
    clip.vmap_weight_ids = []
    clip.vmap_color_ids = []
    clip.vmap_normal_ids = []
    visitor = QueryMapsVisitor(clip.map_accessor, clip.vmap_ids)
    clip.map_accessor.Enumerate(lx.symbol.iMARK_ANY, visitor, 0)

    for vmap_id in clip.vmap_ids:
        vmap = clip.VMap(vmap_id)
        if vmap.Type() == lx.symbol.i_VMAP_TEXTUREUV:
            clip.vmap_uv_ids.append(vmap_id)
        elif vmap.Type() == lx.symbol.i_VMAP_MORPH:
            clip.vmap_morph_ids.append(vmap_id)
        elif vmap.Type() == lx.symbol.i_VMAP_SPOT:
            clip.vmap_morph_ids.append(vmap_id)
        elif vmap.Type() == lx.symbol.i_VMAP_WEIGHT:
            clip.vmap_weight_ids.append(vmap_id)
        elif vmap.Type() == lx.symbol.i_VMAP_RGB:
            clip.vmap_color_ids.append(vmap_id)
        elif vmap.Type() == lx.symbol.i_VMAP_RGBA:
            clip.vmap_color_ids.append(vmap_id)
        elif vmap.Type() == lx.symbol.i_VMAP_NORMAL:
            clip.vmap_normal_ids.append(vmap_id)
        else:
            continue